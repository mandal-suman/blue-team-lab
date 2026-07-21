# BLUE TEAM LAB

<div align="center">

![Elastic Stack](https://img.shields.io/badge/Elastic%20Stack-9.4.1-005571?style=for-the-badge&logo=elasticsearch)
![Ubuntu Server](https://img.shields.io/badge/Ubuntu%20Server-26.04%20LTS-E95420?style=for-the-badge&logo=ubuntu)
![OPNsense](https://img.shields.io/badge/OPNsense-24.1-FF7D00?style=for-the-badge)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-2496ED?style=for-the-badge&logo=docker)
![Sysmon](https://img.shields.io/badge/Sysmon-15.x-blue?style=for-the-badge)
![Winlogbeat](https://img.shields.io/badge/Winlogbeat-9.4.1-green?style=for-the-badge)

<br>

![Architecture](https://img.shields.io/badge/Architecture-Isolated-success?style=flat-square)
![Telemetry](https://img.shields.io/badge/Telemetry-TLS%20Secured-success?style=flat-square)
![Detection](https://img.shields.io/badge/Detection-Engineering-orange?style=flat-square)
![MITRE ATT&CK](https://img.shields.io/badge/MITRE%20ATT%26CK-Aligned-red?style=flat-square)
![Status](https://img.shields.io/badge/Status-Operational-success?style=flat-square)

<br>

**An isolated malware detonation, telemetry engineering, and detection development laboratory built on VMware, OPNsense, Elastic Stack, Sysmon, and Winlogbeat.**

Designed to study the complete defensive security lifecycle:<br>
Attack Simulation → Telemetry Collection → Log Ingestion → Detection Engineering → Threat Hunting

</div>
<br>

## LAB SUMMARY

This repository serves as the engineering blueprint and operational ledger for a strictly isolated Defensive Cybersecurity Detonation Laboratory. Built to facilitate end-to-end security operations, the infrastructure enforces strict Layer-2 and Layer-3 network segmentation. This isolates active malware execution within a deterministic blast radius while maintaining a cryptographically secured, asynchronous telemetry pipeline into a localized Elastic SIEM.

This project was engineered to solve the "black box" problem in endpoint security analysis. By constructing the ingestion pipelines, routing constraints, and analytics engine from scratch, operators gain an absolute understanding of how raw kernel telemetry translates into actionable SIEM detections. It functions both as a functional testing ground for detection engineers and a documented ledger of deep-level system architecture resolutions.

## WHAT WAS BUILT

This project implements a fully isolated malware detonation and detection engineering environment built on VMware Workstation, OPNsense, Ubuntu Server, Windows 10, and Elastic Stack.

**Implemented capabilities include:**

- Dual-segment virtual network architecture
- OPNsense-based traffic segmentation
- TLS-secured Elastic Stack deployment
- Logstash Beats ingestion pipeline
- Winlogbeat endpoint telemetry forwarding
- Sysmon telemetry collection and enrichment
- ECS-normalized event storage
- Kibana investigation workflows
- KQL-based detection engineering
- MITRE ATT&CK-aligned validation testing

The environment was designed to provide end-to-end visibility from attack execution to detection generation while maintaining strict containment boundaries.

## WHY THIS LAB EXISTS

Many security labs focus exclusively on deploying tools.

This project focuses on understanding the entire telemetry lifecycle:

Attack Execution
→ Telemetry Generation
→ Log Collection
→ Data Transport
→ Data Normalization
→ Detection Development
→ Threat Hunting

Every component was intentionally deployed, configured, broken, rebuilt, validated, and documented to develop operational understanding rather than procedural familiarity.

## LAB OBJECTIVES

* **Malware Detonation:** Execute malicious payloads in a highly controlled, strictly isolated segment to observe execution chains without risking hypervisor cross-contamination.
* **Telemetry Engineering:** Configure and optimize kernel-level endpoint sensors to capture high-fidelity execution context, avoiding standard OS logging limitations.
* **SIEM Engineering:** Deploy and manage a zero-waste, decoupled Elastic Stack infrastructure handling log ingestion, data normalization, and indexing.
* **Detection Engineering:** Translate raw telemetry into structured, high-signal alerts that definitively identify adversarial behavior.
* **Threat Hunting:** Query historical data interactively to uncover latent persistence mechanisms and secondary payload indicators.
* **ATT&CK Mapping:** Align all generated telemetry and constructed detections strictly against the MITRE ATT&CK framework for standardized tactical analysis.

## ARCHITECTURE OVERVIEW

The laboratory is constructed on a Type-2 Hypervisor foundation, routed entirely through a virtualized packet filter to enforce isolation.

* **VMware Workstation:** Serves as the hypervisor plane, providing localized virtual switch fabrics (`VMnet2` and `VMnet3`).
* **OPNsense (Core Gateway):** Acts as the central routing and firewall engine, explicitly governing traffic flow between the host, the ingestion plane, and the attack plane.
* **Ubuntu 26.04 LTS (SIEM Node):** Hosts the Docker-containerized Elastic Stack, bound to the ingestion plane with static addressing to guarantee pipeline stability.
* **Windows 10 Pro (Victimbox):** The dual-homed detonation target. It receives attacks via the offensive interface and spools Ring-0 telemetry out via the defensive interface.
* **Kali Linux (Attackbox):** The adversarial simulation node, strictly isolated on the attack plane to prevent lateral movement back into the telemetry or host infrastructure.

## NETWORK TOPOLOGY

```mermaid
flowchart TD
    classDef attack fill:#3b0000,stroke:#ff4444,stroke-width:2px,color:#fff;
    classDef ingest fill:#00263b,stroke:#00aaff,stroke-width:2px,color:#fff;
    classDef infra fill:#1c1c1c,stroke:#888888,stroke-width:2px,color:#fff;
    classDef gateway fill:#4a2500,stroke:#ff8c00,stroke-width:2px,color:#fff;

    Internet(((Internet))):::infra
    
    subgraph Physical["Physical Infrastructure"]
        Host[Windows 11 Host]:::infra
        VMware[VMware Workstation Pro]:::infra
    end

    Internet <--> Host
    Host <--> VMware

    subgraph Virtual["Virtual Network Architecture"]
        OPN{{OPNsense Gateway<br/>WAN + LAN + OPT1}}:::gateway

        subgraph VMNET3["VMnet3 - Attack Plane (192.168.60.0/24)"]
            Kali[Kali Linux<br/>192.168.60.20]:::attack
            VictimAtk[Windows Victim NIC-2<br/>192.168.60.10]:::attack
        end

        subgraph VMNET2["VMnet2 - Ingestion Plane (192.168.50.0/24)"]
            VictimDef[Windows Victim NIC-1<br/>192.168.50.10]:::ingest
            SIEM[Ubuntu Server 26.04<br/>Elastic Stack<br/>192.168.50.50]:::ingest
        end
    end

    VMware <--> OPN
    OPN <--> Kali
    OPN <--> VictimAtk
    OPN <--> VictimDef
    OPN <--> SIEM

    Kali == "Exploit / Lateral Movement" ==> VictimAtk

    %% Internal SIEM / Pipeline Flow Overlaid
    VictimDef -. "Sysmon Logs" .-> Winlogbeat([Winlogbeat]):::ingest
    Winlogbeat -. "Beats TLS 5044" .-> Logstash([Logstash]):::ingest
    Logstash -. "ECS Events" .-> Elasticsearch[(Elasticsearch)]:::ingest
    Elasticsearch -. "Queries" .-> Kibana([Kibana]):::ingest
    Kibana -. "Detection Rules" .-> Alerts>Alerts]:::attack
```

## TELEMETRY FLOW

```mermaid
flowchart LR
    classDef attack fill:#3b0000,stroke:#ff4444,stroke-width:2px,color:#fff;
    classDef windows fill:#003366,stroke:#0088cc,stroke-width:2px,color:#fff;
    classDef sensor fill:#004d40,stroke:#00bfa5,stroke-width:2px,color:#fff;
    classDef siem fill:#00263b,stroke:#00aaff,stroke-width:2px,color:#fff;
    classDef alert fill:#5c0000,stroke:#ff0000,stroke-width:2px,color:#fff;

    subgraph Adversary ["Attack Simulation"]
        Attack((Kali Linux)):::attack
    end

    subgraph Endpoint ["Victim Endpoint (Windows 10)"]
        Victim[OS Execution Context]:::windows
        Sysmon[[Sysmon Driver]]:::sensor
        EventLog[[Windows Event Log]]:::sensor
        Winlogbeat([Winlogbeat + Disk Queue]):::sensor
    end

    subgraph SIEM_Pipeline ["Elastic SIEM Pipeline"]
        Logstash([Logstash Node<br/>TLS 5044]):::siem
        Elastic[(Elasticsearch Cluster)]:::siem
        Kibana([Kibana Interface]):::siem
    end

    subgraph SOC ["Detection & Response"]
        Detection{Detection Rules}:::alert
        Alert((Alert Generation)):::alert
    end

    Attack == "Malicious Payloads" ==> Victim

    Victim -- "Kernel Telemetry" --> Sysmon
    Victim -- "OS Telemetry" --> EventLog

    Sysmon -- "Event ID 1, 3, etc." --> Winlogbeat
    EventLog -- "Security/System Logs" --> Winlogbeat

    Winlogbeat == "Asynchronous Forwarding" ==> Logstash

    Logstash -- "Data Normalization / ECS" --> Elastic

    Elastic -- "KQL Search" --> Kibana

    Kibana -. "Continuous Evaluation" .-> Detection

    Detection == "Rule Triggered" ==> Alert
```

## TECHNOLOGY STACK

| Layer | Technology | Version | Purpose |
| --- | --- | --- | --- |
| **Hypervisor** | VMware Workstation | 17.x Pro | Hardware virtualization and virtual switch fabric provisioning. |
| **Gateway / FW** | OPNsense | 24.1 | Layer-3/Layer-4 boundary enforcement and blast radius containment. |
| **Ingestion OS** | Ubuntu Server LTS | 26.04 | Stable, headless Linux environment for Docker daemon execution. |
| **Target OS** | Windows 10 Pro | 22H2 | Primary detonation target and Windows subsystem telemetry source. |
| **Offensive OS** | Kali Linux | 2024.x | Execution node for adversarial simulation and payload delivery. |
| **Analytics Engine** | Elasticsearch | 9.4.1 | Distributed search, storage, and data querying via REST APIs. |
| **Visualization** | Kibana | 9.4.1 | Web-based interface for data exploration, KQL execution, and dashboards. |
| **Ingestion Pipeline** | Logstash | 9.4.1 | Server-side data processing, ECS normalization, and SSL termination. |
| **Agent Management** | Fleet Server | 9.4.1 | Centralized administration for future Elastic Agent integrations. |
| **Endpoint Shipper** | Winlogbeat | 9.4.1 | Lightweight Windows event forwarder with asynchronous disk spooling. |
| **Kernel Sensor** | Sysmon | 15.x | System Monitor providing advanced event tracing for process and network activity. | 

## VERIFIED CAPABILITIES

| Capability | Status |
|------------|---------|
| VMware Network Segmentation | Verified |
| OPNsense Routing & Firewalling | Verified |
| Dockerized Elastic Deployment | Verified |
| TLS-secured Beats Ingestion | Verified |
| Winlogbeat Telemetry Collection | Verified |
| Sysmon Event Collection | Verified |
| ECS Data Normalization | Verified |
| Kibana Investigation Workflows | Verified |
| KQL Detection Development | Verified |
| ATT&CK Technique Validation | Verified |

## PLATFORM PREVIEW

### Elastic Security Overview

TODO: Screenshot

### Kibana Dashboards

TODO: Screenshot

### Sysmon Telemetry

TODO: Screenshot

### Detection Rules

TODO: Screenshot

## ARCHITECTURE PRINCIPLES

### Isolation First

Attack infrastructure must never directly communicate with analytics infrastructure.

### Telemetry Before Detection

Detection quality is constrained by telemetry quality.

### Explicit Routing

All traffic paths are intentionally defined through OPNsense.

### Version Parity

Elastic Stack and telemetry agents maintain version alignment to prevent schema drift.

### Failure Documentation

Failures are treated as engineering assets and documented with root cause analysis and remediation procedures.

## CORE ENGINEERING DECISIONS

* **VMware Workstation over WSL2:** Initial iterations attempted a WSL2 Mirrored Networking configuration. This was abandoned due to irreconcilable host-level kernel port collisions (e.g., host `svchost.exe` locking Port 9200) and limitations in enforcing strict Layer-2 isolation. VMware allows absolute strict separation of subnets.
* **OPNsense for Core Routing:** Adopted to prevent dynamic hypervisor routing variables. It provides top-down, explicit control over the blast radius, ensuring that while the Victimbox can communicate with the SIEM, the Attackbox remains entirely black-holed from the ingestion infrastructure.
* **Elastic Stack for Analytics:** Chosen for its industry-standard query language (KQL), highly flexible Elastic Common Schema (ECS), and robust Detection Engine which perfectly aligns with modern SOC operations and MITRE ATT&CK mapping.
* **Sysmon for Telemetry:** Standard Windows Event Logs lack the deep execution context required for advanced detection. Sysmon was integrated to capture Ring-0 process genealogies, memory injections, and deterministic process-to-network callback mappings.

## LAB CAPABILITIES

* **Malware Detonation:** Safe execution of live binaries and scripts within a contained state.
* **Telemetry Collection:** End-to-end routing of endpoint data to a centralized data lake.
* **Sysmon Monitoring:** Deep-level observation of kernel callbacks and process creation.
* **Detection Development:** Iterative creation of logical rules to catch specific malicious techniques.
* **Threat Hunting:** Proactive querying of raw data streams to validate assumptions.
* **KQL Development:** Practical application of Kibana Query Language for data extraction.
* **Sigma Development:** Agnostic detection rule compilation targeting the Elastic backend.
* **ATT&CK Mapping:** Contextualizing raw data against known adversary playbooks.
* **Security Event Analysis:** Correlating distinct events into a cohesive incident timeline. 

## ASYNCHRONOUS OPERATIONAL STATES (RESOURCE OPTIMIZATION)

This architecture is engineered to execute sequentially. To bypass hardware constraints (e.g., 16GB RAM limits), the lab operates in three distinct, isolated phases. The telemetry pipeline utilizes `queue.disk` buffering to guarantee zero data loss between state transitions.

**State 1: Detonation & Containment**

* **Active Nodes:** OPNsense, Windows 10 (Victimbox), Kali Linux.
* **Offline Nodes:** Ubuntu 26.04 (SIEM).
* **Objective:** Execute payloads. Winlogbeat spools all ECS telemetry to physical disk locally on the Victimbox.

**State 2: Ingestion & Synchronization**

* **Active Nodes:** OPNsense, Windows 10 (Victimbox), Ubuntu 26.04 (SIEM).
* **Offline Nodes:** Kali Linux.
* **Objective:** Telemetry flush. The Victimbox establishes a TLS session with Logstash and drains the physical disk queue into Elasticsearch. 

**State 3: Detection Engineering & Analytics**
* **Active Nodes:** OPNsense, Ubuntu 26.04 (SIEM).
* **Offline Nodes:** Windows 10 (Victimbox), Kali Linux.
* **Objective:** KQL development, threat hunting, and validation via Kibana UI. Minimum resource footprint utilized.

## CURRENT STATUS

| Component | Status |
|------------|---------|
| Network Segmentation | Operational |
| OPNsense Routing | Operational |
| Docker Infrastructure | Operational |
| Elasticsearch | Operational |
| Kibana | Operational |
| Logstash | Operational |
| Winlogbeat | Operational |
| Sysmon | Operational |
| TLS Pipeline | Operational |
| Detection Engineering | Active Development |
| Threat Hunting Workflows | Active Development |
| Zeek Integration | Planned |
| Suricata Integration | Planned |

## REPOSITORY STRUCTURE

```text
blue-team-lab/
├── README.md
├── LICENSE
├── .gitignore
├── configs/
|   ├── network/
|   │   ├── kali-static-binding.sh
|   │   ├── opnsense-pf-rulesets.md
|   │   └── ubuntu-00-installer-config.yaml
|   ├── siem/
|   │   ├── .env.example
|   │   ├── beats-input.conf
|   │   ├── docker-compose.setup.yml
|   │   ├── docker-compose.yml
|   │   └── logstash-pipeline.conf
|   └── telemetry/
|       ├── sysmonconfig.xml
|       └── winlogbeat.yml
├── docs/
│   ├── 00-prerequisites.md
│   ├── 01-network-architecture-segmentation.md
│   ├── 02-siem-infrastructure-deployment.md
│   ├── 03-endpoint-telemetry-engineering.md
│   └── 04-validation-detection-engineering.md
└── scripts/
    ├── host_network_override.ps1
    ├── start_elastic.sh
    └── teardown_elastic.sh
```

## CONFIGURATION REFERENCES

### Network

- [Ubuntu Netplan](configs/network/ubuntu-00-installer-config.yaml)
- [OPNsense Rules](configs/network/opnsense-pf-rulesets.md)

### SIEM

- [docker-compose.yml](configs/siem/docker-compose.yml)
- [docker-compose.setup.yml](configs/siem/docker-compose.setup.yml)
- [logstash-pipeline.conf](configs/siem/logstash-pipeline.conf)
- [.env.example](configs/siem/.env.example)

### Telemetry

- [winlogbeat.yml](configs/telemetry/winlogbeat.yml)
- [sysmonconfig.xml](configs/telemetry/sysmonconfig.xml)

## BUILD PHASES

The laboratory is deployed through four major engineering phases. Each phase establishes a foundational capability required by subsequent phases.

### Foundation — Prerequisites

Before deployment begins, all required software, operating systems, installation media, and platform dependencies are verified.

Key Deliverables:

* Hardware validation
* VMware Workstation installation
* OPNsense acquisition
* Ubuntu Server acquisition
* Windows 10 acquisition
* Kali Linux acquisition
* Elastic Stack artifact verification

Documentation:

* `docs/00-prerequisites.md`

### Phase 1 — Network Architecture & Segmentation

This phase establishes the isolated network architecture that separates attack traffic from telemetry infrastructure.

Key Deliverables:

* VMnet2 Ingestion Plane
* VMnet3 Attack Plane
* OPNsense Deployment
* Firewall Policy Enforcement
* Static Network Configuration
* Routing Validation
* Inter-Segment Connectivity Testing

Documentation:

* `docs/01-network-architecture-segmentation.md`

### Phase 2 — SIEM Infrastructure Deployment

This phase deploys the centralized analytics platform responsible for collecting, storing, and visualizing telemetry.

Key Deliverables:

* Ubuntu Server Preparation
* Docker Installation
* TLS Certificate Generation
* Elasticsearch Deployment
* Kibana Deployment
* Logstash Deployment
* Platform Validation

Documentation:

* `docs/02-siem-infrastructure-deployment.md`

### Phase 3 — Endpoint Telemetry Engineering

This phase connects the Windows endpoint to the analytics platform and enables high-fidelity telemetry collection.

Key Deliverables:

* Sysmon Installation
* Sysmon Configuration
* Winlogbeat Deployment
* TLS Connectivity Validation
* Index Creation
* Kibana Data Views
* Telemetry Verification

Documentation:

* `docs/03-endpoint-telemetry-engineering.md`

### Phase 4 — Validation & Detection Engineering

This phase validates telemetry visibility through controlled attack simulations and detection development.

Key Deliverables:

* Attack Simulation
* Telemetry Validation
* KQL Development
* Detection Rule Creation
* ATT&CK Mapping
* Alert Validation

Documentation:

* `docs/04-validation-detection-engineering.md`

## DETECTION ENGINEERING EXAMPLES

**Local Account Creation**

* **MITRE Technique:** T1136.001 (Persistence)
* **KQL Query:** `event.code: "4720" and winlog.event_data.TargetUserName: *`

**Service Installation**

* **MITRE Technique:** T1543.003 (Privilege Escalation / Persistence)
* **KQL Query:** `event.code: "7045" and winlog.event_data.ServiceName: *`

**PowerShell Script Execution**

* **MITRE Technique:** T1059.001 (Execution)
* **KQL Query:** `event.code: "4104"`

## ENGINEERING CHALLENGES & RESOLUTIONS

* **WSL2 Port Collisions:**
    * *Root Cause:* Windows host services locked critical ingestion ports needed by the SIEM.
    * *Resolution:* Deprecated WSL2; migrated to VMware Type-2 hypervisor for absolute hardware abstraction.

* **Hypervisor Kernel Deadlock:**
    * *Root Cause:* Windows Network Location Awareness (NLA) and identical interface metrics caused routing loops and `vmnet.sys` driver failures.
    * *Resolution:* Executed PowerShell overrides to enforce Interface Metric 10 and explicitly disable NLA filtering on the ingestion adapter.

* **Physical-to-Virtual MAC Alignment Inversion:**
    * *Root Cause:* VMware PCI enumeration cross-wired FreeBSD `em1` and `em2` interfaces.
    * *Resolution:* Manually inverted interface assignments in the OPNsense console to restore Layer-2 integrity.

* **TLS SAN Mismatch in Ingestion Pipeline:**
    * *Root Cause:* Logstash generated a certificate for loopback, but Winlogbeat required validation against the LAN gateway IP.
    * *Resolution:* Injected `ssl.verification_mode: certificate` to mandate CA validation while bypassing the explicit hostname restriction.

* **Logstash Compilation Paradox:**
    * *Root Cause:* Utilizing legacy 8.x syntax in a strict 9.4.1 environment while simultaneously declaring one-way TLS constraints.
    * *Resolution:* Stripped contradictory parameters and utilized `ssl_client_authentication => "none"`.

* **Telemetry Destruction via Volatile Memory:**
    * *Root Cause:* Default Beats configurations drop local queues when the target SIEM is offline.
    * *Resolution:* Engineered an asynchronous disk spooling pipeline (`queue.disk: 1GB`) to buffer ECS events on the endpoint until SIEM restoration.

## KEY LEARNINGS

**Technical Skills Developed**
- Hypervisor networking and virtual switch design
- OPNsense packet filtering and segmentation
- Docker-based Elastic Stack deployment
- Winlogbeat and Sysmon integration
- TLS-secured telemetry pipelines
- ECS normalization and KQL development
- Detection engineering and ATT&CK mapping

**Engineering Lessons Learned**
- Telemetry quality directly impacts detection quality.
- Most SIEM deployment failures originate from networking, TLS, or schema mismatches rather than the analytics platform itself.
- Strict version parity across Elastic components significantly reduces ingestion and mapping issues.
- Endpoint-side buffering is critical when analytics infrastructure becomes unavailable.
- Network isolation is more important than malware sophistication when building a safe detonation environment.
- Understanding failure states provides more value than following deployment instructions blindly.

## CURRENT LIMITATIONS

- Single-node Elastic deployment
- No endpoint prevention capability
- No memory forensics integration
- No automated malware sandboxing
- No network packet capture platform
- No threat intelligence enrichment
- No centralized case management system

These limitations are intentional and represent future expansion opportunities.

## FUTURE ENHANCEMENTS

* **Elastic Agent & Fleet Integration:** Transitioning from legacy Beats to unified agent management.
* **Zeek / Suricata NSM:** Deploying Network Security Monitoring at the OPNsense core for deep L7 packet inspection.
* **Atomic Red Team:** Automating localized MITRE ATT&CK technique execution.
* **Sigma Automation:** Creating CI/CD pipelines to compile YAML logic into Elastic rules dynamically.
* **Threat Intelligence Integration:** Ingesting external MISP feeds to correlate file hashes and domains.
* **Malware Analysis Expansion:** Incorporating dynamic memory scanning via YARA integrations on the endpoint.

## SECURITY NOTICE

This repository is strictly a structural ledger. All infrastructure states have been sanitized. No active credentials, private cryptographic keys, or sensitive host data are published within these configurations. Operators replicating this architecture are explicitly required to generate their own Certificate Authorities and application passwords via the provided `.env` templates.

## LICENSE

This project is licensed under the MIT License - see the ```/LICENSE``` file for details.

## AUTHOR

[Suman Mandal](https://linkedin.com/in/mandal-suman)

Cybersecurity Student focused on:

- Detection Engineering
- SIEM Engineering
- Linux Systems
- Digital Forensics
- Security Operations
- Defensive Security Research

This repository documents the engineering decisions, deployment process, failures, troubleshooting methodology, and operational lessons learned while building a practical detection engineering environment from the ground up.