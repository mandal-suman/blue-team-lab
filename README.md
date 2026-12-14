# Personal SOC Lab (`blue-team-lab`)

[[https://deepwiki.com/badge.svg]](https://deepwiki.com/mandal-suman/blue-team-lab)

A segmented, bare-metal **Defensive Cybersecurity, Detection Engineering, and DFIR Home Lab** built on Ubuntu 26.04 LTS with KVM/QEMU/libvirt, Open vSwitch (`br-lab`), OPNsense, and Wazuh 4.14. Workloads are orchestrated through task-divided scenario profiles and staged investigations (ADR-17).

## Architecture Overview

Detailed, modular architecture diagrams live in [`docs/architecture/`](docs/architecture/README.md):

1. [**Host, Compute & Storage Topology**](docs/architecture/01-host-and-compute-topology.md) — Bare-metal Ubuntu 26.04 host, Intel Core Ultra 5 226V P-core (`0-3`) vs. LP-E (`4-7`) pinning, VM specs, and split Git/Data directories.
2. [**Network, OVS & Firewall Topology**](docs/architecture/02-network-and-firewall-topology.md) — Wi-Fi isolation, `lab-wan` NAT (`192.168.120.0/24`), `br-mgmt` (`10.10.10.0/24`), OVS `br-lab` VLANs 20–50, and exported OPNsense firewall rules.
3. [**Telemetry & Detection Pipeline (Phase 4)**](docs/architecture/03-telemetry-and-detection-pipeline.md) — OPNsense `filterlog`, `ep-linux01` `auditd`/`journald`, native Wazuh 4.14 decoders, rules `100101–100105`, and 4-stage kill chain.
4. [**Staged Operations & Task Division (ADR-17)**](docs/architecture/04-staged-operations-and-roadmap.md) — Scenario profiles, 3-stage investigation flow (Capture -> Offline NSM -> Casework), and roadmap.

## Network Zones

| Zone / Interface | Subnet | Purpose | Active Nodes |
| :--- | :--- | :--- | :--- |
| `lab-wan` (libvirt NAT) | `192.168.120.0/24` | Isolated WAN uplink (host Wi-Fi never bridged) | `opnsense01` WAN |
| `br-mgmt` (Linux Bridge) | `10.10.10.0/24` | Out-of-band host management (GUI/SSH locked here) | Host (`.1`), `opnsense01` (`.2`) |
| `VLAN 20` (`OPT1` / SOC) | `10.10.20.0/24` | SIEM & future NSM sensor | `soc-siem01` (`10.10.20.10`) |
| `VLAN 30` (`OPT2` / Endpoints) | `10.10.30.0/24` | Monitored Linux/Windows workstations | `ep-linux01` (`10.10.30.10`) |
| `VLAN 40` (`OPT3` / Servers) | `10.10.40.0/24` | Internal servers & reserved AD DC (`.10`) | Planned |
| `VLAN 50` (`OPT4` / Attack) | `10.10.50.0/24` | Adversary emulation | `atk-01` (`10.10.50.10`) |

## Build Progress

- **Phase 0 (Complete):** Host preflight probe (`scripts/preflight-probe.sh`), split repo/data directory layout (`LAB_REPO_DIR` vs. `LAB_DATA_DIR`), `Makefile`, `scripts/run-logged.sh`, `.pre-commit-config.yaml`, and GitHub Actions CI.
- **Phase 1 (Complete):** Bare-metal Ubuntu 26.04 KVM/QEMU (`qemu-system-x86`), libvirt, Open vSwitch, `cputune` XML templates (`0-3` P-cores, `4-7` LP-E cores), and verified hardware baselines (`ledger/hardware-baselines.yaml`). VM overlays are stored in libvirt's `default` pool (`/var/lib/libvirt/images/`) backed by base images in `LAB_DATA_DIR`.
- **Phase 2 (Complete):** `opnsense01` (OPNsense 26.7 amd64 UFS, 2 vCPU LP-E `4-7`, 2 GB RAM, UTC), OVS `br-lab` VLANs 20–50, Kea DHCPv4, Unbound DNS, NTP, Dnsmasq disabled, Web GUI/SSH locked to `br-mgmt`, and version-controlled OPNsense firewall baseline (`infrastructure/networking/opnsense-rules.csv`).
- **Phase 3 (Complete):**
  - `soc-siem01`: Ubuntu 24.04 CloudImg, 4 vCPU P-cores (`0-3`), 6 GB RAM, native Wazuh 4.14 All-in-One (Indexer JVM heap capped at 2 GB).
  - `ep-linux01`: Ubuntu 24.04 CloudImg, 2 vCPU, 2 GB RAM, Wazuh Agent 4.14.0 (`ID 001`), `auditd`.
  - `atk-01`: Ubuntu 24.04 CloudImg, 2 vCPU LP-E (`4-7`), 2 GB RAM, adversary tooling (`nmap`, `netcat-openbsd`, `curl`, `python3-pip`).
- **Phase 4 (Complete):** OPNsense `filterlog` UDP/514 forwarding, `systemd-journald` + noise-scoped `auditd` (`auid!=4294967295`) on `ep-linux01`, native Wazuh 4.14 `pf`/`sshd` decoders ([ADR-0001](docs/adr/0001-wazuh-native-decoders.md)), MITRE-mapped rules `100101–100105` (`detections/wazuh/local_rules.xml`), `OPT4 -> OPT2` toggleable SSH emulation corridor (`seq 1811`), and 4-stage kill-chain validation (`simulations/phase4/run_killchain.sh`).

## Repository Structure

```text
blue-team-lab/
├── .github/workflows/       # Automated CI (ShellCheck, XML/YAML lint, Gitleaks)
├── detections/wazuh/        # Custom MITRE-mapped Wazuh rules (local_rules.xml)
├── docs/
│   ├── adr/                 # Architecture Decision Records
│   ├── architecture/        # Multi-diagram Mermaid architecture documentation
│   └── runbooks/            # Operational & validation runbooks
├── infrastructure/
│   ├── networking/          # Libvirt XMLs, OVS setup script, OPNsense baseline & rules CSV
│   └── vm-configs/          # CPU pinning XMLs, host scripts, VM baseline YAMLs
├── ledger/                  # Verified hardware baselines & JSONL execution log
├── scripts/                 # Preflight probe & logged execution wrapper
├── simulations/phase4/      # 4-stage MITRE ATT&CK kill-chain emulation script
├── .pre-commit-config.yaml  # Local lint & secret-scanning hooks
├── CHANGELOG.md
└── Makefile                 # Unified entrypoints (make check / exec / probe)
```

## Git Branching & Release Workflow

- **`main`**: Stable, verified lab milestones tagged with semantic versions (`v0.2.0`, `v0.3.0`, `v0.4.0`, `v0.4.1`).
- **`dev`**: Active integration branch for ongoing work.
- **Topic branches (`feat/*`, `fix/*`, `docs/*`)**: Short-lived branches merged into `dev` via pull request, then promoted to `main` on milestone completion.

## Quick Commands

```bash
make check                                                   # Run pre-commit (YAML/XML/ShellCheck/Gitleaks)
make probe                                                   # Run host preflight probe and log to ledger
make exec PHASE=Phase-4 SLICE=S1 SCRIPT=./scripts/my-job.sh  # Execute any script with ledger logging
```
