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
<a href="https://suricata.io/"><img src="https://img.shields.io/badge/Suricata_7\_%2B_Zeek_LTS-0F766E?style=flat-square" alt="Suricata 7 + Zeek LTS" /></a>
<a href="https://attack.mitre.org/"><img src="https://img.shields.io/badge/MITRE_ATT%26CK-7F1D1D?style=flat-square&logo=mitre&logoColor=white" alt="MITRE ATT&CK" /></a>
</p>

<p>
<a href="#start-here--build-your-own-lab"><strong>Quick Start &amp; labctl</strong></a> &nbsp;·&nbsp;
<a href="#documentation-hub"><strong>Docs Index</strong></a> &nbsp;·&nbsp;
<a href="#network--compute-explorer"><strong>Network &amp; VMs</strong></a> &nbsp;·&nbsp;
<a href="#detection--kill-chain-lab"><strong>Detections</strong></a> &nbsp;·&nbsp;
<a href="#roadmap"><strong>Roadmap</strong></a>
</p>

</div>

## Why This Lab?

Most home labs put everything on a single flat subnet or rely on heavyweight cloud clusters. **`blue-team-lab`** is engineered on a single 16 GB bare-metal Linux machine (with a hard **13 GB guest RAM ceiling**) using **production-style network segmentation**, **version-controlled firewall and SIEM detections**, **ADR-14 disposable overlays**, and **task-divided operations (ADR-17)**—so you can run realistic attack-to-detection workflows without noise or cross-contamination.

> \[!NOTE\]
> **How Task Division Works (ADR-17):** Instead of running every tool at once, `labctl` enforces three mutually exclusive operational stages—**Stage A (Live Capture: Linux or Windows)** → **Stage B (Offline NSM with Zeek/Suricata & OVS SPAN)** → **Stage C (DFIR Casework)**—connected by a persistent Evidence Vault.

> \[!IMPORTANT\]
> **Strict Host Isolation:** Your host Wi-Fi interface (`wlp0s20f3`) is never bridged to the lab switch (`br-lab`). All lab traffic routes through `opnsense01` with default-deny inter-VLAN rules and out-of-band management locked to `br-mgmt`.

## Start Here — Build Your Own Lab

All paths are portable—`LAB_REPO_DIR` resolves automatically to your cloned folder and `LAB_DATA_DIR` defaults to `${HOME}/Documents/Lab`.

```
# 1. Clone the repository
git clone https://github.com/mandal-suman/blue-team-lab.git
cd blue-team-lab

# 2. (Optional) Customize your runtime/VM data paths
cp .env.example .env

# 3. Run host preflight probe & static checks
make probe    # Captures CPU, RAM, storage, and network baseline into ledger/
make check    # Runs pre-commit: YAML, XML, JSON, ShellCheck, Gitleaks

```

### Daily Operations with `labctl`

```
./scripts/labctl profiles                      # List YAML stage profiles and RAM budgets
./scripts/labctl status                        # Show host RAM, guest ceiling, VM states, and pinned NICs
./scripts/labctl up core-siem                  # Boot OPNsense + Wazuh SIEM (8 GB)
./scripts/labctl up stage-b-nsm --switch       # Switch to Stage B NSM + auto OVS SPAN (12 GB)
./scripts/labctl up stage-a-windows --switch   # Switch to Stage A Windows + Sysmon (12 GB)
./scripts/labctl replay /path/to/cap.pcap      # Archive PCAP (SHA-256) & replay onto nsm01:span0
./scripts/labctl reset ep-win01 --yes          # Instant ADR-14 disposable overlay reset
./scripts/labctl down --all                    # Clear OVS SPAN mirrors & shut down cleanly

```

<details>
<summary><strong>Step-by-Step Build Walkthrough (Phases 0 → 5)</strong></summary>

<br />

| Step | Phase | What You Build | Key Files to Run / Reference | 
| ----- | ----- | ----- | ----- | 
| `1` | **Host & KVM** | Install `qemu-system-x86`, libvirt, OVS, and apply host tuning | [setup-kvm-host.sh](https://www.google.com/search?q=infrastructure%2Fvm-configs%2Fsetup-kvm-host.sh) · [optimize-host.sh](https://www.google.com/search?q=infrastructure%2Fvm-configs%2Foptimize-host.sh) | 
| `2` | **Networks & OPNsense** | Create `br-lab`, `br-mgmt`, `lab-wan`, deploy OPNsense 26.7 & VLANs 20–50 | [setup-ovs-networks.sh](https://www.google.com/search?q=infrastructure%2Fnetworking%2Fsetup-ovs-networks.sh) · [opnsense-rules.csv](https://www.google.com/search?q=infrastructure%2Fnetworking%2Fopnsense-rules.csv) | 
| `3` | **Core VMs** | Provision `soc-siem01` (Wazuh 4.14), `ep-linux01` (Agent 001), and `atk-01` | [infrastructure/vm-configs/](https://www.google.com/search?q=infrastructure%2Fvm-configs%2F) | 
| `4` | **Detections & Kill Chain** | Enable `filterlog` + `auditd`/`journald`, load rules `100101–100105`, run emulation | [phase4-telemetry-detection.md](https://www.google.com/search?q=docs%2Frunbooks%2Fphase4-telemetry-detection.md) · [run_killchain.sh](https://www.google.com/search?q=simulations%2Fphase4%2Frun_killchain.sh) | 
| `5A` | **`labctl` Orchestrator** | Stage YAML profiles, 13 GB RAM guardrails, hybrid reset, telemetry ledger | [scripts/labctl](https://www.google.com/search?q=scripts%2Flabctl) · [infrastructure/labctl/](https://www.google.com/search?q=infrastructure%2Flabctl%2F) · [infrastructure/profiles/](https://www.google.com/search?q=infrastructure%2Fprofiles%2F) | 
| `5B` | **NSM Sensor & OVS SPAN** | Provision `nsm01` (Suricata 7 + Zeek LTS + Agent `002`), OVS SPAN, PCAP replay | [ovs_span.py](https://www.google.com/search?q=infrastructure%2Flabctl%2Fovs_span.py) · [evidence.py](https://www.google.com/search?q=infrastructure%2Flabctl%2Fevidence.py) · [stage-b-nsm.yaml](https://www.google.com/search?q=infrastructure%2Fprofiles%2Fstage-b-nsm.yaml) | 
| `5C` | **Windows Endpoint** | Provision `ep-win01` (Win10 + Sysmon v15.31 + Agent `003`) & rules `100201–100203` | [win-endpoint-bootstrap.ps1](https://www.google.com/search?q=scripts%2Fwin-endpoint-bootstrap.ps1) · [stage-a-windows.yaml](https://www.google.com/search?q=infrastructure%2Fprofiles%2Fstage-a-windows.yaml) | 

Run any script with automatic audit logging to `ledger/execution-log.jsonl`:

```
make exec PHASE=Phase-5 SLICE=S1 SCRIPT=./scripts/preflight-probe.sh

```

</details>

## Documentation Hub

| \# | Deep-Dive Document | What's Inside | 
| ----- | ----- | ----- | 
| `01` | [Host, Compute & Storage Topology](https://www.google.com/search?q=docs%2Farchitecture%2F01-host-and-compute-topology.md) | Hardware baseline, P-core vs. LP-E pinning, VM specs, split repo/data storage | 
| `02` | [Network, OVS & Firewall Topology](https://www.google.com/search?q=docs%2Farchitecture%2F02-network-and-firewall-topology.md) | VLAN 20–50 trunking, OPNsense services, full exported firewall policy table | 
| `03` | [Telemetry & Detection Pipeline](https://www.google.com/search?q=docs%2Farchitecture%2F03-telemetry-and-detection-pipeline.md) | End-to-end log flow, native Wazuh 4.14 decoders, rule tuning & kill chain | 
| `04` | [Staged Operations & Roadmap](https://www.google.com/search?q=docs%2Farchitecture%2F04-staged-operations-and-roadmap.md) | ADR-17 scenario profiles, Capture → NSM → Casework stages, Phase 6+ plan | 
| `05` | [Architecture Decision Records](https://www.google.com/search?q=docs%2Fadr%2FREADME.md) | Baseline ADR-01–22 mapping & implementation ADRs ([0001](https://www.google.com/search?q=docs%2Fadr%2F0001-wazuh-native-decoders.md)) | 
| `06` | [Phase 4 Validation Runbook](https://www.google.com/search?q=docs%2Frunbooks%2Fphase4-telemetry-detection.md) | Exact operator commands to verify ingestion, rules, and kill-chain alerts | 

## Network & Compute Explorer

<details open>
<summary><strong>Network Zones & Firewall Baseline (Click to Collapse)</strong></summary>

<br />

| Zone / Interface | Subnet | Purpose | Active Nodes | 
| ----- | ----- | ----- | ----- | 
| `lab-wan` (libvirt NAT) | `192.168.120.0/24` | Isolated WAN uplink | `opnsense01` (`opn-wan0`) | 
| `br-mgmt` (Linux Bridge) | `10.10.10.0/24` | Out-of-band management (GUI/SSH locked) | Host (`.1`), `opnsense01` (`.2`) | 
| `VLAN 20` (`OPT1` / SOC) | `10.10.20.0/24` | SIEM, NSM sensor & future ADR-22 `soc-host0` (`.20`) | `soc-siem01` (`.10`), `nsm01` (`.11`) | 
| `VLAN 30` (`OPT2` / Endpoints) | `10.10.30.0/24` | Monitored Linux & Windows workstations | `ep-linux01` (`.10`), `ep-win01` (`.11`) | 
| `VLAN 40` (`OPT3` / Servers) | `10.10.40.0/24` | Internal servers & reserved AD DC (`.10`) | Planned | 
| `VLAN 50` (`OPT4` / Attack) | `10.10.50.0/24` | Adversary emulation | `atk-01` (`.10`) | 

All 20 exported OPNsense rules live in [infrastructure/networking/opnsense-rules.csv](https://www.google.com/search?q=infrastructure%2Fnetworking%2Fopnsense-rules.csv), including the toggleable `opt4 -> opt2` SSH emulation corridor (`seq 1811`, disabled at rest).

</details>

<details>
<summary><strong>Active Virtual Machine Inventory (6 VMs)</strong></summary>

<br />

| Node | OS / Platform | vCPU / Pinning | RAM | Disk | Pinned NICs | Reset Mode | 
| ----- | ----- | ----- | ----- | ----- | ----- | ----- | 
| `opnsense01` | OPNsense 26.7 amd64 (UFS) | 2 vCPU (`4-7`) | 2 GB | 20 GB | `opn-wan0`, `opn-mgmt0`, `opn-lan0` | Offline snapshot (`p5a-clean`) | 
| `soc-siem01` | Ubuntu 24.04 (Wazuh 4.14 Server) | 4 vCPU (`0-3`) | 6 GB | 60 GB | `soc-siem0` | Offline snapshot (`p5c-clean`) | 
| `nsm01` | Ubuntu 24.04 (Suricata 7 + Zeek LTS + Agent `002`) | 2 vCPU (`4-7`) | 4 GB | 30 GB | `nsm-mgmt0`, `nsm-span0` | ADR-14 overlay (`nsm01-base`) | 
| `ep-linux01` | Ubuntu 24.04 (Agent `001` + `auditd`) | 2 vCPU (`4-7`) | 2 GB | 20 GB | `ep-lin0` | ADR-14 overlay (`ep-linux01-base`) | 
| `ep-win01` | Windows 10 Pro 22H2 (Sysmon v15.31 + Agent `003`) | 2 vCPU (`0-3`) | 4 GB | 50 GB | `ep-win0` | ADR-14 overlay (`ep-win01-base`) | 
| `atk-01` | Ubuntu 24.04 (`nmap`/`nc`/`curl`) | 2 vCPU (`4-7`) | 2 GB | 20 GB | `atk-0` | ADR-14 overlay (`atk-01-base`) | 

</details>

## Detection & Kill-Chain Lab

<details open>
<summary><strong>Validated MITRE ATT&CK Coverage (Linux, NSM & Windows Sysmon)</strong></summary>

<br />

Custom rules in [detections/wazuh/local_rules.xml](https://www.google.com/search?q=detections%2Fwazuh%2Flocal_rules.xml) build on Wazuh 4.14 native `pf`, `sshd`, `auditd`, `suricata`, and `sysmon` decoders ([ADR-0001](https://www.google.com/search?q=docs%2Fadr%2F0001-wazuh-native-decoders.md)):

| Domain | Rule ID | Parent / Group | Level | MITRE ATT&CK | Source | What Triggers It | 
| ----- | ----- | ----- | ----- | ----- | ----- | ----- | 
| **Perimeter** | `100101` | `87701` | `10` | `T1046` | OPNsense `filterlog` | Blocked port scan / probe from `10.10.50.10` | 
| **Linux** | `100105` | `5710` | `10` | `T1110.001` | `ep-linux01` `journald` | Invalid-user SSH attempt (`$(srcuser)`) from `10.10.50.10` | 
| **Linux** | `100102` | `80792` | `10` | `T1059.004` | `ep-linux01` `auditd` | Interactive `nc.openbsd`, `nmap`, or `curl` execution | 
| **Linux** | `100103` | `80784` | `12` | `T1003.008` | `ep-linux01` `auditd` | `/etc/shadow` read (excludes `cron`, `unix_chkpwd`, `sshd`) | 
| **Linux** | `100104` | `80781` | `12` | `T1548.003` | `ep-linux01` `auditd` | `/etc/sudoers` write or attribute modification | 
| **NSM** | `86601` | Native Suricata | `3+` | Various | `nsm01` `eve.json` (SPAN) | ET Open IDS alerts (verified live via `sid:2008983`) | 
| **Windows** | `100201` | `sysmon_event1` | `10` | `T1059.001` | `ep-win01` Sysmon ID 1 | Encoded PowerShell (`-enc` / `-EncodedCommand`) | 
| **Windows** | `100202` | `61603` | `10` | `T1218` | `ep-win01` Sysmon ID 1 | Suspicious LOLBins (`certutil`, `mshta`, `regsvr32`, `rundll32`, `wmic`) | 
| **Windows** | `100203` | `61612` | `12` | `T1003.001` | `ep-win01` Sysmon ID 10 | Process accessing `lsass.exe` memory | 

</details>

## Roadmap

* \[x\] **Phase 0 — Bootstrap & Governance:** Preflight probe, portable `.env` / `Makefile`, `run-logged.sh`, pre-commit hooks, and GitHub Actions CI.

* \[x\] **Phase 1 — Hypervisor Baseline:** Bare-metal Ubuntu 26.04 KVM/QEMU (`qemu-system-x86`), libvirt, OVS, `cputune` pinning, and [ledger/hardware-baselines.yaml](https://www.google.com/search?q=ledger%2Fhardware-baselines.yaml).

* \[x\] **Phase 2 — Perimeter & Segmentation:** `opnsense01` (OPNsense 26.7), OVS `br-lab` VLANs 20–50, Kea DHCPv4, Unbound DNS, NTP UTC, and exported firewall rules.

* \[x\] **Phase 3 — Core Virtual Machines:** `soc-siem01` (Wazuh 4.14, 2 GB JVM heap), `ep-linux01` (Agent 001 + `auditd`), and `atk-01` (Ubuntu 24.04 adversary node).

* \[x\] **Phase 4 — Telemetry & Detection Engineering:** OPNsense UDP/514 forwarding, `journald` + scoped `auditd`, native decoders, rules `100101–100105`, and 4-stage kill chain.

* \[x\] **Phase 5 — `labctl`, NSM Sensor & Windows Endpoint:** `labctl` stage orchestrator with hybrid reset, `nsm01` (Suricata 7 + Zeek LTS + OVS SPAN + PCAP replay), and `ep-win01` (Windows 10 + Sysmon v15.31 + Wazuh rules `100201–100203`).

* \[ \] **Next — Phase 6 (Stage C DFIR & SOAR):** ADR-22 Host Docker on OVS VLAN 20 (`soc-host0` `10.10.20.20/24`) for DFIR-IRIS, Velociraptor, Shuffle SOAR, and Threat Intel enrichment.

<details>
<summary><strong>Repository Map & Git Workflow (Click to Expand)</strong></summary>

<br />

```
blue-team-lab/
├── .github/workflows/       # CI: ShellCheck, XML/YAML/JSONL lint, Gitleaks
├── detections/wazuh/        # Custom MITRE-mapped Wazuh rules (local_rules.xml)
├── docs/
│   ├── adr/                 # Architecture Decision Records (0001+)
│   ├── architecture/        # Modular architecture specifications (01–04)
│   └── runbooks/            # Operational & validation runbooks
├── infrastructure/
│   ├── labctl/              # Python orchestrator (guardrails, libvirt, OVS SPAN, replay)
│   ├── networking/          # Libvirt XMLs, OVS setup, OPNsense baseline & rules CSV
│   ├── profiles/            # YAML stage profiles (core-siem, stage-a/b/c)
│   └── vm-configs/          # CPU pinning XMLs, host scripts, VM baseline YAMLs
├── ledger/                  # Verified hardware baselines & JSONL execution log
├── scripts/                 # labctl CLI, win-endpoint-bootstrap.ps1, preflight & logging
├── simulations/phase4/      # 4-stage MITRE ATT&CK kill-chain emulation
├── .env.example             # Portable environment & image/overlay path template
├── .pre-commit-config.yaml  # Local lint & secret-scanning hooks
├── CHANGELOG.md
├── LICENSE
└── Makefile                 # Unified entrypoints (make check / exec / probe / lab-status)

```

* **`main`:** Verified milestone releases tagged with semantic versions (`v0.4.1`, `v0.4.2`, `v0.4.3`, `v0.5.0`).

* **`dev`:** Active integration branch for ongoing phase work.

* **Topic branches (`feat/*`, `fix/*`, `docs/*`):** Short-lived branches merged into `dev`, then promoted to `main`.

</details>