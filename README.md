<div align="center">

# Personal SOC Lab (`blue-team-lab`)

**A bare-metal, segmented Defensive Security, Detection Engineering & DFIR Laboratory built for real-world Blue Team operations.**

<p>
  <a href="https://github.com/mandal-suman/blue-team-lab/actions/workflows/ci.yml">
    <img src="https://github.com/mandal-suman/blue-team-lab/actions/workflows/ci.yml/badge.svg" alt="Repo Lint & Secret Scan" />
  </a>
  <a href="https://deepwiki.com/mandal-suman/blue-team-lab">
    <img src="https://img.shields.io/badge/DeepWiki-Ask_AI-0f172a?style=flat-square&logo=gitbook&logoColor=38bdf8" alt="Ask DeepWiki" />
  </a>
  <a href="https://github.com/mandal-suman/blue-team-lab/tags">
    <img src="https://img.shields.io/github/v/tag/mandal-suman/blue-team-lab?style=flat-square&logo=github&label=release&color=0f172a" alt="Release Tag" />
  </a>
  <a href="https://github.com/mandal-suman/blue-team-lab/commits/main">
    <img src="https://img.shields.io/github/last-commit/mandal-suman/blue-team-lab?style=flat-square&logo=git&logoColor=white&color=1e293b" alt="Last Commit" />
  </a>
  <a href="https://github.com/mandal-suman/blue-team-lab">
    <img src="https://img.shields.io/github/repo-size/mandal-suman/blue-team-lab?style=flat-square&color=1e293b" alt="Repo Size" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/mandal-suman/blue-team-lab?style=flat-square&color=334155" alt="License" />
  </a>
</p>

<p>
  <a href="https://ubuntu.com/"><img src="https://img.shields.io/badge/Ubuntu_26.04_KVM-E95420?style=flat-square&logo=ubuntu&logoColor=white" alt="Ubuntu 26.04 KVM" /></a>
  <a href="https://opnsense.org/"><img src="https://img.shields.io/badge/OPNsense_26.7-D94F00?style=flat-square&logo=opnsense&logoColor=white" alt="OPNsense 26.7" /></a>
  <a href="https://www.openvswitch.org/"><img src="https://img.shields.io/badge/Open_vSwitch-1B365D?style=flat-square&logo=openvswitch&logoColor=white" alt="Open vSwitch" /></a>
  <a href="https://wazuh.com/"><img src="https://img.shields.io/badge/Wazuh_4.14_SIEM-00A9E0?style=flat-square&logo=wazuh&logoColor=white" alt="Wazuh 4.14" /></a>
  <a href="https://attack.mitre.org/"><img src="https://img.shields.io/badge/MITRE_ATT%26CK-7F1D1D?style=flat-square&logo=mitre&logoColor=white" alt="MITRE ATT&CK" /></a>
</p>

<p>
  <a href="#complete-interactive-architecture"><strong>Architecture Diagram</strong></a> &nbsp;·&nbsp;
  <a href="#start-here--build-your-own-lab"><strong>Quick Start</strong></a> &nbsp;·&nbsp;
  <a href="#documentation-hub"><strong>Docs Index</strong></a> &nbsp;·&nbsp;
  <a href="#network--compute-explorer"><strong>Network & VMs</strong></a> &nbsp;·&nbsp;
  <a href="#detection--kill-chain-lab"><strong>Detections</strong></a> &nbsp;·&nbsp;
  <a href="#roadmap"><strong>Roadmap</strong></a>
</p>

</div>

---

## Why This Lab?

Most home labs put everything on a single flat subnet or rely on heavyweight cloud clusters. **`blue-team-lab`** is engineered on a single bare-metal Linux machine with **production-style network segmentation**, **version-controlled firewall and SIEM detections**, and **task-divided operations (ADR-17)**—so you can run realistic attack-to-detection workflows without noise or cross-contamination.

> [!NOTE]
> **How Task Division Works (ADR-17):** Instead of running every tool at once, investigations run in three clean stages—**Stage A (Live Capture)** → **Stage B (Offline NSM with Zeek/Suricata)** → **Stage C (DFIR Casework)**—connected by a persistent Evidence Vault.

> [!IMPORTANT]
> **Strict Host Isolation:** Your host Wi-Fi interface (`wlp0s20f3`) is never bridged to the lab switch (`br-lab`). All lab traffic routes through `opnsense01` with default-deny inter-VLAN rules and out-of-band management locked to `br-mgmt`.

---

## Complete Interactive Architecture

> [!TIP]
> **Interactive Diagram:** Use GitHub's built-in **pan/zoom** controls in the top-right corner of the diagram, and **click highlighted nodes** to jump straight to their detailed architecture specs, firewall rules, Wazuh detections, or kill-chain scripts.

```mermaid
flowchart TB
    %% Styling
    classDef host fill:#0f172a,stroke:#475569,color:#f8fafc,stroke-width:1.5px
    classDef net fill:#1e3a5f,stroke:#38bdf8,color:#f0f9ff,stroke-width:1.5px
    classDef soc fill:#0c4a6e,stroke:#0ea5e9,color:#f0f9ff,stroke-width:1.5px
    classDef ep fill:#14532d,stroke:#22c55e,color:#f0fdf4,stroke-width:1.5px
    classDef srv fill:#3b0764,stroke:#a855f7,color:#faf5ff,stroke-width:1.5px
    classDef atk fill:#7f1d1d,stroke:#ef4444,color:#fef2f2,stroke-width:1.5px
    classDef stage fill:#451a03,stroke:#f59e0b,color:#fffbeb,stroke-width:1.5px
    classDef planned fill:#1e293b,stroke:#94a3b8,color:#cbd5e1,stroke-dasharray: 5 4

    %% Layer 1: Physical Host & Uplink
    subgraph L1["1 · Bare-Metal Host (Ubuntu 26.04 LTS · KVM/QEMU/libvirt · 8 Cores)"]
        direction LR
        WIFI["Host Wi-Fi Uplink (wlp0s20f3)\nNever Bridged to br-lab"]:::host
        MGMT["Management Plane (br-mgmt)\n10.10.10.1/24 · Admin SSH/GUI"]:::host
        CPU["CPU Pinning Policy\nP-Cores 0-3 (SIEM/NSM) · LP-E 4-7 (FW/EP/Atk)"]:::host
    end

    %% Layer 2: Perimeter & Segmentation
    subgraph L2["2 · Perimeter Firewall & Isolated Virtual Switching"]
        direction LR
        WAN["libvirt NAT (lab-wan)\n192.168.120.0/24"]:::net
        OPN["opnsense01 (OPNsense 26.7)\nKea DHCP · Unbound DNS · NTP UTC\nDefault-Deny Inter-VLAN Matrix"]:::net
        OVS["Open vSwitch Bridge (br-lab)\n802.1Q Trunk: VLANs 20, 30, 40, 50"]:::net
    end

    %% Layer 3: Segmented Lab Zones
    subgraph L3["3 · Segmented Compute Zones (10.10.0.0/16)"]
        direction LR
        subgraph Z20["VLAN 20 · SOC (10.10.20.0/24)"]
            SIEM["soc-siem01 (10.10.20.10)\nWazuh 4.14 All-in-One\nNative pf/sshd/auditd Decoders\nRules 100101–100105"]:::soc
            NSM["nsm01 (10.10.20.11)\nZeek + Suricata (SPAN)"]:::soc
        end
        subgraph Z30["VLAN 30 · Endpoints (10.10.30.0/24)"]
            EP_LIN["ep-linux01 (10.10.30.10)\nWazuh Agent 001\nauditd + systemd-journald"]:::ep
            EP_WIN["ep-win01 (10.10.30.11)\nWindows 10 + Sysmon"]:::endpoint
        end
        subgraph Z40["VLAN 40 · Servers (10.10.40.0/24)"]
            SRV["srv-win01 / AD DC (Reserved .10)"]:::planned
        end
        subgraph Z50["VLAN 50 · Attack (10.10.50.0/24)"]
            ATK["atk-01 (10.10.50.10)\nUbuntu 24.04 (nmap · nc · curl)\n4-Stage Kill Chain Script"]:::atk
        end
    end

    %% Layer 4: Staged Operations & Evidence
    subgraph L4["4 · Staged Operations & Evidence Vault (ADR-17)"]
        direction LR
        VAULT[("Evidence Vault (LAB_DATA_DIR)\npcaps/ · logs/ · artifacts/")]:::stage
        STAGES["Stage A: Live Capture  -->  Stage B: Offline NSM  -->  Stage C: DFIR Casework"]:::stage
    end

    %% Connections
    WIFI --> WAN
    WAN -->|"opn-wan0"| OPN
    MGMT <-->|"opn-mgmt0 (GUI/SSH Locked)"| OPN
    OPN <-->|"opn-lan0 (802.1Q Trunk)"| OVS

    OVS --- Z20
    OVS --- Z30
    OVS --- Z40
    OVS --- Z50

    %% Live Telemetry & Emulation Flows
    OPN -->|"filterlog UDP 514"| SIEM
    EP_LIN -->|"Agent TCP 1514/1515"| SIEM
    ATK -. "Emulation Corridor (Seq 1811, Toggleable)" .-> EP_LIN
    SIEM --> VAULT
    VAULT <--> STAGES

    %% Interactive Clickable Links (GitHub Native Mermaid)
    click CPU "docs/architecture/01-host-and-compute-topology.md" "Open Host, CPU Pinning & Storage Spec"
    click OPN "infrastructure/networking/opnsense-rules.csv" "Inspect Exported OPNsense Firewall Rules (CSV)"
    click OVS "docs/architecture/02-network-and-firewall-topology.md" "Open Network & Firewall Topology"
    click SIEM "detections/wazuh/local_rules.xml" "Inspect Custom Wazuh Rules 100101–100105"
    click EP_LIN "docs/architecture/03-telemetry-and-detection-pipeline.md" "Open Phase 4 Telemetry & Detection Pipeline"
    click ATK "simulations/phase4/run_killchain.sh" "Inspect 4-Stage MITRE Kill-Chain Script"
    click STAGES "docs/architecture/04-staged-operations-and-roadmap.md" "Open ADR-17 Staged Operations & Roadmap"
```

---

## Start Here — Build Your Own Lab

Follow these four steps to clone and validate the lab on your own Ubuntu KVM host. All paths are portable—`LAB_REPO_DIR` resolves automatically to your cloned folder and `LAB_DATA_DIR` defaults to `${HOME}/Documents/Lab`.

```bash
# 1. Clone the repository
git clone https://github.com/mandal-suman/blue-team-lab.git
cd blue-team-lab

# 2. (Optional) Customize your runtime/VM data directory
cp .env.example .env

# 3. Run host preflight probe & static checks
make probe    # Captures CPU, RAM, storage, and network baseline into ledger/
make check    # Runs pre-commit: YAML, XML, JSON, ShellCheck, Gitleaks
```

<details>
<summary><strong>Step-by-Step Build Walkthrough (Phases 0 → 4)</strong></summary>

<br />

| Step | Phase | What You Build | Key Files to Run / Reference |
| :-: | :--- | :--- | :--- |
| `1` | **Host & KVM** | Install `qemu-system-x86`, libvirt, OVS, and apply host tuning | [`setup-kvm-host.sh`](infrastructure/vm-configs/setup-kvm-host.sh) · [`optimize-host.sh`](infrastructure/vm-configs/optimize-host.sh) |
| `2` | **Networks & OPNsense** | Create `br-lab`, `br-mgmt`, `lab-wan`, deploy OPNsense 26.7 & VLANs 20–50 | [`setup-ovs-networks.sh`](infrastructure/networking/setup-ovs-networks.sh) · [`opnsense-rules.csv`](infrastructure/networking/opnsense-rules.csv) |
| `3` | **Core VMs** | Provision `soc-siem01` (Wazuh 4.14), `ep-linux01` (Agent 001), and `atk-01` | [`infrastructure/vm-configs/`](infrastructure/vm-configs/) |
| `4` | **Detections & Kill Chain** | Enable `filterlog` + `auditd`/`journald`, load rules `100101–100105`, run emulation | [`phase4-telemetry-detection.md`](docs/runbooks/phase4-telemetry-detection.md) · [`run_killchain.sh`](simulations/phase4/run_killchain.sh) |

Run any script with automatic audit logging to `ledger/execution-log.jsonl`:

```bash
make exec PHASE=Phase-4 SLICE=S1 SCRIPT=./scripts/preflight-probe.sh
```

</details>

---

## Documentation Hub

| # | Deep-Dive Document | What's Inside |
| :-: | :--- | :--- |
| `01` | [**Host, Compute & Storage Topology**](docs/architecture/01-host-and-compute-topology.md) | Hardware baseline, P-core vs. LP-E pinning, VM specs, split repo/data storage |
| `02` | [**Network, OVS & Firewall Topology**](docs/architecture/02-network-and-firewall-topology.md) | VLAN 20–50 trunking, OPNsense services, full exported firewall policy table |
| `03` | [**Telemetry & Detection Pipeline**](docs/architecture/03-telemetry-and-detection-pipeline.md) | End-to-end log flow, native Wazuh 4.14 decoders, rule tuning & kill chain |
| `04` | [**Staged Operations & Roadmap**](docs/architecture/04-staged-operations-and-roadmap.md) | ADR-17 scenario profiles, Capture → NSM → Casework stages, Phase 5+ plan |
| `05` | [**Architecture Decision Records**](docs/adr/README.md) | Baseline ADR-01–22 mapping & implementation ADRs ([`0001`](docs/adr/0001-wazuh-native-decoders.md)) |
| `06` | [**Phase 4 Validation Runbook**](docs/runbooks/phase4-telemetry-detection.md) | Exact operator commands to verify ingestion, rules, and kill-chain alerts |

---

## Network & Compute Explorer

<details open>
<summary><strong>Network Zones & Firewall Baseline (Click to Collapse)</strong></summary>

<br />

| Zone / Interface | Subnet | Purpose | Active Nodes |
| :--- | :--- | :--- | :--- |
| `lab-wan` (libvirt NAT) | `192.168.120.0/24` | Isolated WAN uplink | `opnsense01` (`opn-wan0`) |
| `br-mgmt` (Linux Bridge) | `10.10.10.0/24` | Out-of-band management (GUI/SSH locked) | Host (`.1`), `opnsense01` (`.2`) |
| `VLAN 20` (`OPT1` / SOC) | `10.10.20.0/24` | SIEM & future NSM sensor | `soc-siem01` (`10.10.20.10`) |
| `VLAN 30` (`OPT2` / Endpoints) | `10.10.30.0/24` | Monitored workstations | `ep-linux01` (`10.10.30.10`) |
| `VLAN 40` (`OPT3` / Servers) | `10.10.40.0/24` | Internal servers & reserved AD DC (`.10`) | Planned |
| `VLAN 50` (`OPT4` / Attack) | `10.10.50.0/24` | Adversary emulation | `atk-01` (`10.10.50.10`) |

All 20 exported OPNsense rules live in [`infrastructure/networking/opnsense-rules.csv`](infrastructure/networking/opnsense-rules.csv), including the toggleable `opt4 -> opt2` SSH emulation corridor (`seq 1811`, disabled at rest).

</details>

<details>
<summary><strong>Active Virtual Machine Inventory (4 VMs)</strong></summary>

<br />

| Node | OS / Platform | vCPU / Pinning | RAM | Disk | Baseline YAML |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `opnsense01` | OPNsense 26.7 amd64 (UFS) | 2 vCPU (`4-7`) | 2 GB | UFS | [`opnsense01-baseline.yaml`](infrastructure/networking/opnsense01-baseline.yaml) |
| `soc-siem01` | Ubuntu 24.04 CloudImg (Wazuh 4.14) | 4 vCPU (`0-3`) | 6 GB | 60 GB | [`soc-siem01-baseline.yaml`](infrastructure/vm-configs/soc-siem01-baseline.yaml) |
| `ep-linux01` | Ubuntu 24.04 CloudImg (Agent `001`) | 2 vCPU (`0-3`) | 2 GB | 20 GB | [`ep-linux01-baseline.yaml`](infrastructure/vm-configs/ep-linux01-baseline.yaml) |
| `atk-01` | Ubuntu 24.04 CloudImg (`nmap`/`nc`/`curl`) | 2 vCPU (`4-7`) | 2 GB | 20 GB | [`atk-01-baseline.yaml`](infrastructure/vm-configs/atk-01-baseline.yaml) |

</details>

---

## Detection & Kill-Chain Lab

<details open>
<summary><strong>Validated MITRE ATT&CK Coverage (Rules 100101–100105)</strong></summary>

<br />

Custom rules in [`detections/wazuh/local_rules.xml`](detections/wazuh/local_rules.xml) build on Wazuh 4.14 native `pf`, `sshd`, and `auditd` decoders ([ADR-0001](docs/adr/0001-wazuh-native-decoders.md)) and are verified end-to-end by [`simulations/phase4/run_killchain.sh`](simulations/phase4/run_killchain.sh):

| Stage | Rule ID | Parent SID | Level | MITRE ATT&CK | Source | What Triggers It |
| :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `1` | `100101` | `87701` | `10` | `T1046` | OPNsense `filterlog` | Blocked port scan / probe from `10.10.50.10` |
| `2` | `100105` | `5710` | `10` | `T1110.001` | `ep-linux01` `journald` | Invalid-user SSH attempt (`$(srcuser)`) from `10.10.50.10` |
| `3` | `100102` | `80792` | `10` | `T1059.004` | `ep-linux01` `auditd` | Interactive `nc.openbsd`, `nmap`, or `curl` execution |
| `4` | `100103` | `80784` | `12` | `T1003.008` | `ep-linux01` `auditd` | `/etc/shadow` read (excludes `cron`, `unix_chkpwd`, `sshd`) |
| `—` | `100104` | `80781` | `12` | `T1548.003` | `ep-linux01` `auditd` | `/etc/sudoers` write or attribute modification |

</details>

---

## Roadmap

- [x] **Phase 0 — Bootstrap & Governance:** Preflight probe, portable `.env` / `Makefile`, `run-logged.sh`, pre-commit hooks, and GitHub Actions CI.
- [x] **Phase 1 — Hypervisor Baseline:** Bare-metal Ubuntu 26.04 KVM/QEMU (`qemu-system-x86`), libvirt, OVS, `cputune` pinning, and [`ledger/hardware-baselines.yaml`](ledger/hardware-baselines.yaml).
- [x] **Phase 2 — Perimeter & Segmentation:** `opnsense01` (OPNsense 26.7), OVS `br-lab` VLANs 20–50, Kea DHCPv4, Unbound DNS, NTP UTC, and exported firewall rules.
- [x] **Phase 3 — Core Virtual Machines:** `soc-siem01` (Wazuh 4.14, 2 GB JVM heap), `ep-linux01` (Agent 001 + `auditd`), and `atk-01` (Ubuntu 24.04 adversary node).
- [x] **Phase 4 — Telemetry & Detection Engineering:** OPNsense UDP/514 forwarding, `journald` + scoped `auditd`, native decoders, rules `100101–100105`, and 4-stage kill chain.
- [x] **Phase 5 — `labctl`, NSM Sensor & Windows Endpoint:** `labctl` stage orchestrator with hybrid reset, `nsm01` (Zeek/Suricata + OVS SPAN + PCAP replay), and `ep-win01` (Windows 10 + Sysmon + Wazuh rules `100201`–`100203`).
- [ ] **Next — Phase 6 (Stage C DFIR & SOAR):** ADR-22 Host Docker on OVS VLAN 20 (`soc-host0` `10.10.20.20/24`) for DFIR-IRIS, Velociraptor, Shuffle SOAR, and Threat Intel enrichment.

---

<details>
<summary><strong>Repository Map & Git Workflow (Click to Expand)</strong></summary>

<br />

```text
blue-team-lab/
├── .github/workflows/       # CI: ShellCheck, XML/YAML/JSONL lint, Gitleaks
├── detections/wazuh/        # Custom MITRE-mapped Wazuh rules (local_rules.xml)
├── docs/
│   ├── adr/                 # Architecture Decision Records (0001+)
│   ├── architecture/        # Modular Mermaid architecture specifications (01–04)
│   └── runbooks/            # Operational & validation runbooks
├── infrastructure/
│   ├── networking/          # Libvirt XMLs, OVS setup, OPNsense baseline & rules CSV
│   └── vm-configs/          # CPU pinning XMLs, host scripts, VM baseline YAMLs
├── ledger/                  # Verified hardware baselines & JSONL execution log
├── scripts/                 # Preflight probe & logged execution wrapper
├── simulations/phase4/      # 4-stage MITRE ATT&CK kill-chain emulation
├── .env.example             # Portable environment template
├── .pre-commit-config.yaml  # Local lint & secret-scanning hooks
├── CHANGELOG.md
├── LICENSE
└── Makefile                 # Unified entrypoints (make check / exec / probe)
```

- **`main`:** Verified milestone releases tagged with semantic versions (`v0.4.1`, `v0.4.2`, `v0.4.3`).
- **`dev`:** Active integration branch for ongoing phase work.
- **Topic branches (`feat/*`, `fix/*`, `docs/*`):** Short-lived branches merged into `dev`, then promoted to `main`.

</details>
