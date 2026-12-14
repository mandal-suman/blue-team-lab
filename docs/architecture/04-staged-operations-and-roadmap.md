# 04 — Staged Operations & Task Division (ADR-17)

Rather than running every SOC component simultaneously, `blue-team-lab` divides investigations into **task-scoped stages** and **scenario profiles** (ADR-17). Only the VMs required for the active task run at any given time, while captured artifacts persist in the Evidence Vault between stages.

```mermaid
flowchart LR
    subgraph STAGE_A["Stage A — Live Emulation & Capture"]
        A1["Active VMs:\nopnsense01 + atk-01 + Target + soc-siem01"]
        A2["Host / SPAN Capture:\ntcpdump -> Evidence Vault (pcaps/)"]
        A3["Live Telemetry:\nWazuh Alerts Persisted on Disk"]
        A1 --> A2
        A1 --> A3
    end

    VAULT[("Evidence Vault\nLAB_DATA_DIR/evidence/\npcaps/ | logs/ | forensic-artifacts/")]

    subgraph STAGE_B["Stage B — Offline NSM Analysis"]
        B1["Stop atk-01 & Target VMs"]
        B2["Run nsm01 (Zeek -r & Suricata -r)\nReplay Stored PCAPs with Zero Contention"]
        B1 --> B2
    end

    subgraph STAGE_C["Stage C — DFIR & Casework"]
        C1["Stop NSM Sensor"]
        C2["DFIR-IRIS + Persisted SIEM Alerts\nHost Autopsy / Volatility 3"]
        C1 --> C2
    end

    STAGE_A --> VAULT
    VAULT --> STAGE_B
    STAGE_B --> VAULT
    STAGE_C --> VAULT
```

## Scenario Profiles (Task-Divided Operating Modes)

| Profile | Active Workloads (with `opnsense01`) | Primary Objective |
| :--- | :--- | :--- |
| **Attack Simulation** | `atk-01` + Target (`ep-linux01` or `ep-win01`) | Emulation & PCAP capture |
| **Wazuh / Detection** | `soc-siem01` + Endpoint (`ep-linux01` / `ep-win01`) | Rule engineering & alert tuning |
| **Network Monitoring** | `nsm01` (Zeek + Suricata) + `atk-01` | Live SPAN / offline PCAP analysis |
| **Incident Response** | `DFIR-IRIS` + Host DFIR tools (Autopsy, Volatility 3) | Timeline & forensic casework |
| **SOAR / Threat Intel** | Shuffle + DFIR-IRIS or MISP | Enrichment & playbook testing |

## Build Roadmap (Completed vs. Upcoming)

```mermaid
flowchart LR
    P0["Phase 0–1 (Done)\nHost, KVM, OVS, Pinning"]
    P2["Phase 2 (Done)\nOPNsense & VLANs 20–50"]
    P3["Phase 3 (Done)\nsoc-siem01, ep-linux01, atk-01"]
    P4["Phase 4 (Done)\nWazuh Pipeline & Kill Chain"]
    P45["Repo Hardening (Current)\nCI, Diagrams, Rules Export, main/dev"]
    P5["Next: labctl & NSM\nOrchestrator, Fixed NICs, Zeek/Suricata"]
    P6["Later: Windows, DFIR, SOAR\nep-win01, Sysmon, Velociraptor, IRIS, Shuffle"]

    P0 --> P2 --> P3 --> P4 --> P45 --> P5 --> P6
```
