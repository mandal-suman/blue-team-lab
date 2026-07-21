# Engineering Ledger 03: Telemetry Pipeline & Endpoint Instrumentation

A SIEM without endpoint visibility is an empty vessel. Network perimeter logs cannot determine process genealogy, in-memory payload execution, or localized persistence mechanisms. This phase establishes a high-fidelity endpoint telemetry pipeline, instrumenting the Windows 10 target to capture Ring-0 execution context and reliably transmit it to the analytics plane. Telemetry design dictates detection capability; this pipeline guarantees that adversarial actions trigger actionable artifacts.

---

## TELEMETRY PIPELINE OVERVIEW

The telemetry architecture operates linearly from the kernel driver to the centralized index.

```mermaid
graph TD
    subgraph Windows 10 Endpoint (Victimbox)
        OS[Windows Kernel / NTOSKRNL]
        WEL[Windows Event Logs]
        SYS[Sysmon 15.x]
        
        OS -->|Native Tracing| WEL
        OS -->|Ring-0 Callbacks| SYS
        
        WB[Winlogbeat 9.4.1]
        
        WEL -->|Channel: Security / System| WB
        SYS -->|ETW: Sysmon/Operational| WB
    end

    subgraph Analytics Plane (Ubuntu SIEM)
        LS[Logstash 9.4.1]
        ES[(Elasticsearch 9.4.1)]
        KIB[Kibana 9.4.1]
    end

    WB ==>|TLS 1.2 / Port 5044 / ECS Spool| LS
    LS ==>|JSON / HTTPS / Port 9200| ES
    ES <-->|Data Views / KQL| KIB

    classDef endpoint fill:#4d0000,stroke:#ff3333,stroke-width:2px;
    classDef siem fill:#003366,stroke:#00a2ff,stroke-width:2px;
    classDef core fill:#1e1e1e,stroke:#fff,stroke-width:2px;
    
    class OS,WEL,SYS,WB endpoint;
    class LS,ES,KIB siem;

```

---

## TELEMETRY OBJECTIVES

To support MITRE ATT&CK-aligned detection engineering, the telemetry pipeline must answer specific, deterministic questions regarding adversarial behavior:

* **Which process executed?** Requires command-line arguments and cryptographic hashes to identify payloads.
* **Which parent launched it?** Essential for detecting anomalous execution chains (e.g., `winword.exe` spawning `powershell.exe`).
* **Which network connection was initiated?** Correlating 5-tuple network data directly to the originating process PID.
* **Which account was created?** Detecting localized persistence and lateral movement preparation.
* **Which persistence mechanism was installed?** Identifying malicious service creations, scheduled tasks, and WMI consumers.

---

## WINLOGBEAT DEPLOYMENT

**Reference:** `configs/telemetry/winlogbeat.yml`

### Objective

Deploy a lightweight shipper to extract, format, and forward Windows Event Tracing (ETW) channels to Logstash.

### Architecture

Winlogbeat was selected for its native integration with the Elastic Common Schema (ECS) and its ability to read directly from the Windows Event Log API.

**Targeted Logs:**

* `Security`: Captures authentication events (4624/4625), privilege escalation, and account modifications (4720).
* `System`: Captures service installations (7045) and driver loads.
* `Microsoft-Windows-Sysmon/Operational`: Captures deep execution context.

---

## WINLOGBEAT INSTALLATION

### Implementation

By default, Windows blocks the execution of unassigned PowerShell scripts. This restriction must be bypassed to install the daemon.

```powershell
# Temporarily bypass execution policy for the current process
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force

# Navigate to the staging directory and execute the installation script
cd C:\SOC\Winlogbeat-9.4.1
.\install-service-winlogbeat.ps1

```

### Verification

`Get-Service winlogbeat` confirmed the service was installed and awaiting configuration.

---

## TLS TRUST ESTABLISHMENT

**Reference:** `configs/telemetry/winlogbeat.yml`

### Objective

Ensure Winlogbeat mathematically verifies the identity of the Logstash receiver before transmitting telemetry.

### Architecture

The Logstash endpoint (`192.168.50.50:5044`) utilizes a certificate signed by the custom lab CA. Winlogbeat inherently mistrusts this self-signed chain.

### Implementation

1. Extracted `ca.crt` from the Ubuntu SIEM node.
2. Transferred the artifact to the Windows Victimbox via SCP.
3. Mapped the certificate inside `winlogbeat.yml`:
```yaml
output.logstash:
  hosts: ["192.168.50.50:5044"]
  ssl.certificate_authorities: ["C:/SOC/Winlogbeat-9.4.1/ca.crt"]

```



---

## INCIDENT REPORT: TLS SAN MISMATCH

### Fault State

Following configuration, the Winlogbeat service started but queued events indefinitely. The Logstash TCP socket (`5044`) remained idle.

### Symptoms

Winlogbeat logs explicitly reported a connection severance due to a Subject Alternative Name (SAN) mismatch.

### Root Cause

The custom CA generated the Logstash certificate strictly for the loopback address (`127.0.0.1`), omitting the ingestion plane gateway IP (`192.168.50.50`). Winlogbeat correctly interpreted this discrepancy as a potential Man-in-the-Middle (MitM) routing attack and refused the connection.

### Resolution

Tearing down the SIEM PKI to regenerate certificates was deemed inefficient. Instead, the endpoint validation logic was altered.

```yaml
# In winlogbeat.yml
ssl.verification_mode: certificate

```

### Reasoning

This command mandates Root CA signature verification (ensuring the certificate was minted by the lab CA) but mathematically bypasses the explicit hostname/IP restriction. It accepts the security tradeoff of localized IP spoofing to guarantee pipeline stability.

### Validation

Restarted the Winlogbeat service. The queue immediately drained `25,600` events into Logstash.

---

## ASYNCHRONOUS TELEMETRY ENGINEERING

**Reference:** `configs/telemetry/winlogbeat.yml`

### Objective

Ensure zero telemetry loss during SIEM downtime or hypervisor hardware constraints.

### Architecture

Default Winlogbeat configurations utilize `queue.mem`, a volatile memory buffer. If the Victimbox detonates malware and is subsequently rebooted while the SIEM node is offline, all telemetry residing in RAM is permanently destroyed.

### Implementation

Engineered an asynchronous disk spooling pipeline.

```yaml
queue.disk:
  max_size: 1GB
  path: "C:/SOC/Winlogbeat-9.4.1/data/diskqueue"

```

*Note: Initial compilation failed when declaring `100mbs`. The Go-based parser requires strict uppercase `MB` formatting.*

### Reasoning

This guarantees fault tolerance. The endpoint can spool up to 500,000 ECS-formatted events to physical disk during an isolated attack phase. Upon SIEM restoration, the buffer drains instantly, preserving perfect chronological timestamps.

---

## SYSMON DEPLOYMENT

**Reference:** `configs/telemetry/sysmonconfig.xml`

### Objective

Inject a kernel filter driver to observe execution events invisible to standard Windows Event Logs.

### Architecture

Sysmon operates synchronously at Ring-0. It captures:

* Complete command-line arguments and cryptographic hashes for process creation.
* Process-to-network callback mappings.
* Deterministic parent-child execution chains via Process GUIDs.
* Advanced persistence mechanisms, specifically WMI filters and consumers.

---

## SYSMON INSTALLATION

### Implementation

```powershell
# Construct staging directory
mkdir C:\Sysmon
cd C:\Sysmon

# Inject filter driver and user-mode daemon with baseline configuration
.\Sysmon64.exe -accepteula -i .\sysmonconfig.xml

```

*(Note: Sysmon resides in `C:\Windows`. The staging folder is only utilized for pushing subsequent configuration updates via `.\Sysmon64.exe -c`).*

---

## SWIFTONSECURITY BASELINE

### Objective

Manage the signal-to-noise ratio.

### Architecture

Without filtering, Sysmon generates catastrophic log volumes, rapidly exhausting SIEM storage quotas. The authoritative `SwiftOnSecurity` baseline was selected because it aggressively drops known-good system noise (e.g., standard SVCHOST activity) while explicitly capturing high-fidelity indicators of compromise.

---

## SYSMON EVENT MAPPING

The following events provide the highest strategic value for detection engineering:

| Event ID | Description | Detection Value |
| --- | --- | --- |
| **1** | Process Creation | Exposes command-line execution, parent processes, and payload hashes. |
| **3** | Network Connection | Maps outbound/inbound connections to the specific initiating PID. |
| **7** | Image Load | Detects suspicious DLLs loaded into memory. |
| **8** | CreateRemoteThread | Exposes code injection and credential dumping techniques. |
| **10** | Process Access | Identifies unauthorized handles (e.g., accessing `lsass.exe` for memory dumping). |
| **11** | File Creation | Detects payload drops and timestomping operations. |
| **13** | Registry Modification | Identifies persistence mechanisms (Run keys, services). |
| **19** | WMI Filter | Detects advanced, fileless persistence mechanisms. |
| **20** | WMI Consumer | Exposes the action triggered by the WMI filter. |
| **21** | WMI Binding | Links the filter to the consumer. |
| **22** | DNS Query | Captures C2 resolution attempts regardless of browser usage. |

---

## ETW CHANNEL INTEGRATION

**Reference:** `configs/telemetry/winlogbeat.yml`

Sysmon does not write to standard Application or System logs. It utilizes Event Tracing for Windows (ETW). Winlogbeat must be explicitly configured to subscribe to the `Microsoft-Windows-Sysmon/Operational` channel to route these events into the pipeline.

---

## TELEMETRY VALIDATION

### Objective

Verify end-to-end telemetry flow from execution to index.

### Implementation

Generated localized persistence (MITRE T1136.001) via an administrative command prompt:

```cmd
net user attacker Password123! /add

```

### Verification

1. **Expected Event:** Windows Security Event ID 4720 (A user account was created).
2. **Expected Flow:** Spooled to disk -> Transmitted via TLS -> Parsed by Logstash -> Indexed by Elasticsearch.
3. **Expected Visibility:** Queried the `winlogbeat-*` Data View in Kibana. The event successfully populated, confirming architecture synchronization.

---

## ECS NORMALIZATION

### Objective

Standardize data structures for universal querying.

### Architecture

Raw Windows XML is highly irregular. The Elastic Common Schema (ECS) normalizes disparate logs into predictable key-value pairs.

* `Event ID 4720` maps to `event.code: "4720"`.
* Forensic artifacts within the XML payload are mapped into the nested `winlog.event_data` object.
* The newly created username maps to `winlog.event_data.TargetUserName`.

This uniformity allows detection engineers to write single rules that apply across the entire fleet.

---

## DETECTION READINESS

With the pipeline operational, the laboratory is capable of mapping raw data to the MITRE ATT&CK framework.

* **Persistence:** KQL query `event.code: "4720" and winlog.event_data.TargetUserName: *` detects account creation.
* **Execution:** Sysmon Event 1 captures obfuscated PowerShell invocations.
* **Defense Evasion:** Sysmon Event 10 identifies unauthorized access to LSASS.

---

## VALIDATION MATRIX

| Validation Vector | Expected Result | Status |
| --- | --- | --- |
| **Winlogbeat Service** | `Running` state in `services.msc` | Success |
| **TLS Session** | Port `5044` ESTABLISHED with SIEM | Success |
| **Disk Queueing** | `data/diskqueue` actively buffering | Success |
| **Sysmon Injection** | `SysmonDrv` altitude loaded in kernel | Success |
| **Event 1 Indexing** | Process Creation visible in Kibana | Success |
| **Event 3 Indexing** | Network Connections mapped in Kibana | Success |
| **KQL Execution** | Event 4720 query returned validation payload | Success |

---

## LESSONS LEARNED

Telemetry collection is an engineering discipline, not a deployment script. Native OS logging is insufficient for modern adversarial detection. Integrating kernel-level observation tools (Sysmon) provides the necessary context, but requires strict pipeline management to handle volume. Engineering asynchronous fault tolerance (queue.disk) ensures data integrity regardless of hypervisor constraints. By understanding how raw XML translates into ECS normalization, engineers can construct highly deterministic detection logic.