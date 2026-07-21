# Engineering Ledger 02: Cryptographic SIEM Deployment

A centralized analytics plane is the foundational prerequisite for detection engineering. Without a deterministic engine to ingest, parse, normalize, and index endpoint telemetry, offensive artifacts remain volatile and isolated on the target. This phase documents the architectural deployment of a cryptographically hardened Elastic Stack, serving as the central nervous system for the detonation lab.

---

## VERSION PARITY ENFORCEMENT

Strict version parity across the analytics and ingestion planes is a non-negotiable architectural requirement.

| Component | Version | Role |
| --- | --- | --- |
| Elasticsearch | 9.4.1 | Analytics & Data Storage |
| Kibana | 9.4.1 | Visualization & Detection Engine |
| Logstash | 9.4.1 | Ingestion & Normalization Pipeline |
| Winlogbeat | 9.4.1 | Endpoint Telemetry Shipper |

### Objective

Prevent systemic failure across the data ingestion lifecycle.

### Architecture & Reasoning

Version mismatches between Beats agents and the Elastic backend introduce critical structural flaws.

* **Schema Drift:** Older shippers may lack modern Elastic Common Schema (ECS) mappings, corrupting data normalization.
* **Template Incompatibilities:** Index templates dictate field types. Mismatched templates cause mapping exceptions and dropped logs.
* **ILM Failures:** Index Lifecycle Management policies fail if version-specific alias definitions conflict.
* **Pipeline Failures:** Deprecated logstash plugins or API endpoints will sever the connection from the endpoint.

---

## ANALYTICS PLANE ARCHITECTURE

### Objective

Establish an isolated, containerized telemetry platform.

### Architecture

The SIEM resides on an Ubuntu 26.04 LTS host. Execution relies entirely on Docker Compose. This engine ensures the Elastic Stack runs in mathematically isolated namespaces, decoupled from the underlying host OS.

* **Elasticsearch:** Binds to `0.0.0.0:9200` for REST API indexing.
* **Kibana:** Binds to `0.0.0.0:5601` for UI access.
* **Logstash:** Binds to `192.168.50.50:5044` to receive endpoint telemetry.
* **Custom CA:** Provisions unique TLS certificates to all nodes prior to daemon execution.

```mermaid
graph TD
    subgraph Ubuntu 26.04 LTS Ingestion Node
        Docker[Docker Engine]
        
        subgraph Elastic Stack Compose
            CA[Custom Certificate Authority]
            ES[(Elasticsearch 9.4.1)]
            KIB[Kibana 9.4.1]
            LS[Logstash 9.4.1]
        end
    end

    subgraph Telemetry Plane
        WB[Winlogbeat 9.4.1]
    end

    CA -.->|Provisions TLS| ES
    CA -.->|Provisions TLS| KIB
    CA -.->|Provisions TLS| LS
    CA -.->|Root Cert Installed| WB
    
    WB ==>|TLS 1.2 / Port 5044| LS
    LS ==>|ECS JSON / Port 9200| ES
    KIB <-->|KQL Queries / Port 9200| ES

    classDef core fill:#003366,stroke:#00a2ff,stroke-width:2px;
    classDef ca fill:#333333,stroke:#ffffff,stroke-width:2px;
    classDef endpoint fill:#4d0000,stroke:#ff3333,stroke-width:2px;
    
    class ES,KIB,LS core;
    class CA ca;
    class WB endpoint;

```

---

## DOCKER ENGINE PREPARATION

**Reference:** `scripts/start_elastic.sh`

### Objective

Initialize the container runtime and optimize the Linux kernel for heavy JVM execution.

### Architecture

Docker was selected to eliminate package dependency conflicts on the host. It provides absolute deployment reproducibility, strict container isolation, and a rapid rebuild capability in the event of database corruption.

### Implementation

```bash
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-compose-plugin

```

Elasticsearch uses `mmapfs` directories to store its indices. The default operating system limits on mmap counts are too low, resulting in immediate Out-Of-Memory (OOM) crash loops upon container execution.

```bash
# Satisfy Elasticsearch virtual memory requirements
sudo sysctl -w vm.max_map_count=262144
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf

```

### Verification

```bash
docker version
docker compose version
cat /proc/sys/vm/max_map_count

```

---

## TLS DESIGN

### Objective

Enforce cryptographic integrity across the entire SIEM architecture.

### Architecture

Plaintext ingestion is an unacceptable operational risk. Without TLS, telemetry streams can be intercepted, altered, or spoofed by adversarial nodes within the lab.

* **Certificate Authority (CA):** A dedicated, ephemeral setup container generates a single Root CA.
* **Node Certificates:** The CA mints individual, signed certificates for Elasticsearch, Kibana, and Logstash.
* **Trust Relationships:** The public Root CA artifact is extracted and propagated to the Windows Victimbox, ensuring Winlogbeat explicitly trusts the Logstash receiver.

---

## CERTIFICATE GENERATION PHASE

**Reference:** `configs/siem/docker-compose.setup.yml`

### Objective

Scaffold the cryptographic material prior to engine deployment.

### Implementation

Certificate generation is isolated into a transient `setup` container. This enforces a separation of duties; the active database nodes do not possess the authority to generate their own certificates.

```bash
# Execute transient setup container
docker compose up setup

```

### Verification

The container writes `ca.crt`, `elasticsearch.crt`, and `logstash.key` into a protected local bind mount (`./certs`). The setup container must return an `Exit 0` code before proceeding.

---

## ELASTICSEARCH DEPLOYMENT

**Reference:** `configs/siem/docker-compose.yml`

### Objective

Deploy the primary search and analytics datastore.

### Architecture

Elasticsearch acts as the centralized NoSQL document store. It handles index mapping, shard allocation, and executing raw queries derived from Kibana.

### Implementation

```bash
# Initialize Elastic Stack core logic
docker compose up -d

```

### Verification

```bash
docker ps | grep elasticsearch
curl --cacert ./certs/ca/ca.crt -u elastic:${ELASTIC_PASSWORD} https://127.0.0.1:9200

```

---

## KIBANA DEPLOYMENT

### Objective

Establish the human-machine interface for detection engineering.

### Architecture

Kibana provides the graphical interface for querying Elasticsearch via KQL, managing index lifecycles, and constructing threshold/behavioral detection rules. It communicates exclusively with Elasticsearch over port `9200`.

### Verification

Access the web GUI from the physical host browser:
`http://192.168.50.50:5601`.

---

## LOGSTASH DEPLOYMENT

**Reference:** `configs/siem/logstash-pipeline.conf`

### Objective

Deploy a dedicated ingestion and processing gateway.

### Architecture

Direct Elasticsearch ingestion via Winlogbeat was rejected. Logstash introduces an essential buffering and processing layer. It receives the TLS-encrypted stream on `192.168.50.50:5044`, applies necessary mutations, drops noisy event IDs, and formats the output cleanly for Elasticsearch.

### Pipeline Flow

`Winlogbeat (Endpoint)` -> `Logstash Input (Port 5044/TLS)` -> `Filter Plugins (Parsing)` -> `Logstash Output (Port 9200/HTTPS)` -> `Elasticsearch`.

---

## INCIDENT REPORT: KIBANA AUTHENTICATION FAILURE

### Fault State

Kibana container reported healthy, but the UI was offline.

### Symptoms

Logs indicated Elasticsearch was actively rejecting Kibana's internal authentication attempts.

### Root Cause

Environment variables (`.env`) injected during the `docker compose` execution do not automatically synchronize to the internal, proprietary `.security` index running inside the active Elasticsearch node.

### Impact

Total loss of analytics GUI.

### Resolution

Executed a manual REST API payload via `curl` directly inside the Elasticsearch container namespace to mathematically force the sync of the `kibana_system` password.

### Validation

Restarted the Kibana container. UI loaded successfully at `http://192.168.50.50:5601`.

---

## INCIDENT REPORT: LOGSTASH CONTAINER CRASH LOOP

### Fault State

Logstash container crashed immediately upon deployment.

### Symptoms

`docker compose ps` showed `Exit 1`. Container logs repeatedly output: `Setting "http.host" doesn't exist`.

### Root Cause

Configuration syntax error. `http.host` is a parameter exclusive to Elasticsearch configurations. Logstash requires the specific `api.http.host` directive to bind its internal diagnostics metrics API.

### Impact

Zero telemetry ingestion. Winlogbeat queues on endpoints would saturate.

### Resolution

Executed a `sed` substitution on the `logstash.yml` configuration manifest to correct the string, then executed a container restart.

### Validation

```bash
docker logs logstash -f
# Expected output: "Successfully started Logstash API endpoint {:port=>9600}"

```

---

## INCIDENT REPORT: TLS CONFIGURATION PARADOX

### Fault State

Logstash JVM crashed during pipeline compilation, refusing to bind port 5044.

### Root Cause

A compilation paradox within the Beats input plugin. The configuration defined a CA authority array while simultaneously issuing a legacy command to disable client verification.

* **Legacy Syntax:** `ssl_verify_mode => "none"`
* **Modern Syntax:** `ssl_client_authentication => "none"`

### Impact

Fatal pipeline failure.

### Resolution

Stripped contradictory legacy parameters from the input block. Enforced `ssl_client_authentication => "none"`.

**Why?** The architecture requires *one-way TLS validation*. The Windows endpoint must cryptographically verify the Logstash server to prevent MitM routing attacks, but Logstash does *not* require the Windows endpoint to present a signed client certificate in return.

---

## INCIDENT REPORT: CERTIFICATE AUTHORITY MAPPING

### Fault State

Following the input fix, the Logstash output block failed to authenticate to Elasticsearch.

### Root Cause

Legacy 8.x schema definitions utilized the `cacert` parameter to define the certificate authority. Elastic 9.x explicitly rejects this.

### Resolution

Replaced the deprecated `cacert` parameter with `ssl_certificate_authorities` inside the Logstash output block.

---

## CLUSTER HEALTH VALIDATION

Cluster health indices evaluate to three states:

* **Green:** All primary and replica shards active.
* **Yellow:** All primary shards active; one or more replicas unassigned.
* **Red:** One or more primary shards missing (Data loss).

### Fault State

Upon successful ingestion, Kibana reported `winlogbeat-*` index health as **Yellow**.

### Root Cause

The architecture is a single-node deployment. Elasticsearch operates on a strict high-availability constraint: it will never allocate a replica shard to the identical physical node hosting the primary shard. Default templates request `1` replica, leaving it permanently unassigned.

### Resolution

Executed a dynamic API call via Dev Tools to drop replica requirements.

```json
PUT /winlogbeat-*/_settings
{
  "index": {
    "number_of_replicas": 0
  }
}

```

**Reasoning:** Acceptable in a detonation lab where hardware resources are heavily constrained. Completely unacceptable in a production enterprise environment where zero-replica architecture ensures catastrophic data loss upon hardware failure.

---

## SECURITY DECISIONS

* **TLS Everywhere:** Explicit cryptographic boundaries enforced on all internal node-to-node communication.
* **Custom CA:** Ensures full control over the PKI chain.
* **No Plaintext:** Telemetry traversing the virtual switch fabrics cannot be sniffed by adversarial VMs.
* **No Hardcoded Secrets:** Docker compose files rely entirely on an external `.env` file for credentials.
* **Sanitized Repository:** All public commits mask the `$ELASTIC_PASSWORD` and private `.key` artifacts.

---

## VALIDATION MATRIX

| Validation Vector | Expected Result | Status |
| --- | --- | --- |
| **Docker Engine** | `active (running)` | Success |
| **Elasticsearch API** | HTTP 200 via `curl` | Success |
| **Kibana UI** | Reachable on Host via port 5601 | Success |
| **TLS Certificates** | `.crt` and `.key` present in `certs/` | Success |
| **Logstash Listener** | TCP Socket `192.168.50.50:5044` ESTABLISHED | Success |
| **Cluster Health** | State `green` | Success |

---

## LESSONS LEARNED

SIEM deployment extends far beyond executing a container startup script. Absolute strictness regarding configuration syntax, version parity, and TLS logic is mandatory. Cryptographic paradoxes within Logstash pipelines demonstrate that failure to migrate from legacy configurations will result in terminal ingestion drops. Methodical validation at each step—from kernel `max_map_count` allocation to API credential synchronization—is required to engineer a fault-tolerant analytics plane.