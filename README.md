# Personal SOC Lab (`blue-team-lab`)

<p align="left">
  <img src="https://img.shields.io/badge/Host-Ubuntu_26.04-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Ubuntu 26.04" />
  <img src="https://img.shields.io/badge/Hypervisor-KVM_%2F_libvirt-FF6600?style=for-the-badge&logo=linux&logoColor=white" alt="KVM/libvirt" />
  <img src="https://img.shields.io/badge/Switching-Open_vSwitch-1A73E8?style=for-the-badge&logo=openvswitch&logoColor=white" alt="Open vSwitch" />
  <img src="https://img.shields.io/badge/Firewall-OPNsense_26.7-D94F00?style=for-the-badge&logo=opnsense&logoColor=white" alt="OPNsense 26.7" />
  <img src="https://img.shields.io/badge/SIEM-Wazuh_4.14-00A9E0?style=for-the-badge&logo=wazuh&logoColor=white" alt="Wazuh 4.14" />
  <img src="https://img.shields.io/badge/Security-Gitleaks_%2B_Pre--Commit-000000?style=for-the-badge&logo=pre-commit&logoColor=FAB040" alt="Pre-commit and Gitleaks" />
  <img src="https://img.shields.io/badge/Status-Phase_4_Complete-2EA44F?style=for-the-badge" alt="Phase 4 Complete" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="MIT License" />
</p>

A reproducible, segmented Defensive Cybersecurity and DFIR lab engineered on a single bare-metal Linux host using KVM/libvirt, Open vSwitch, OPNsense, and Wazuh. Governed by strict architectural decisions, secret-scanning hooks, and an append-only execution ledger.

## Host Constraints & Virtualization Baseline
- **Host:** Bare-metal Ubuntu 26.04 (16 GB RAM, 1 TB NVMe ext4)
- **Guest Memory Ceiling:** 13 GB total allocation across active VMs
- **Hypervisor:** KVM / QEMU / `libvirt` with P-core (`0-3`) vs. LP-E core (`4-7`) CPU pinning
- **Storage Pool:** `soc-lab` (runtime VM disks and artifacts strictly excluded from Git)

## Network Topology
Segmentation is enforced via `libvirt` virtual networks and an Open vSwitch (`br-lab`) trunk into `opnsense01`.

| Network / VLAN | Interface / Device | Subnet | Gateway | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `lab-wan` | `vtnet0` (`opn-wan0`) | `192.168.120.0/24` | `192.168.120.1` | NAT internet uplink |
| `br-mgmt` (LAN) | `vtnet1` (`opn-mgmt0`) | `10.10.10.0/24` | `10.10.10.2` | Static host-to-firewall management |
| VLAN 20 (`OPT1`) | `vtnet2_vlan20` | `10.10.20.0/24` | `10.10.20.1` | SOC / SIEM / Monitoring (`soc-siem01`: `10.10.20.10`) |
| VLAN 30 (`OPT2`) | `vtnet2_vlan30` | `10.10.30.0/24` | `10.10.30.1` | Monitored Endpoints (`ep-linux01`: `10.10.30.10`) |
| VLAN 40 (`OPT3`) | `vtnet2_vlan40` | `10.10.40.0/24` | `10.10.40.1` | Internal Servers |
| VLAN 50 (`OPT4`) | `vtnet2_vlan50` | `10.10.50.0/24` | `10.10.50.1` | Isolated Attack / Adversary Emulation (`atk-01`: `10.10.50.10`) |

## Repository Structure & Documentation
- `docs/architecture/phase4-telemetry-pipeline.md`: End-to-end firewall and endpoint ingestion topology plus MITRE ATT&CK rule matrix (`100101`–`100105`).
- `docs/adr/0001-wazuh-native-decoders.md`: Architectural decision record deprecating custom `local_decoder.xml` in favor of Wazuh 4.14 native `pf` and `sshd` decoders.
- `docs/runbooks/phase4-telemetry-detection.md`: Step-by-step execution, verification, and cleanup runbook for Phase 4 kill-chain emulation.
- `detections/wazuh/local_rules.xml`: Production Wazuh detection rules mapped to MITRE ATT&CK (`T1046`, `T1059.004`, `T1003.008`, `T1548.003`, `T1110.001`).
- `simulations/phase4/run_killchain.sh`: Reproducible four-stage adversary emulation harness (`atk-01` -> `ep-linux01`).
- `CHANGELOG.md`: Versioned milestone history (`v0.1.0` through `v0.4.0`).

## Repository Governance
- **Code vs. Runtime:** Only declarative configs, scripts, ADRs, and metadata live in this repository. Disk images, ISOs, and runtime artifacts remain in untracked local storage.
- **Security Hooks:** `pre-commit` and `gitleaks` block accidental credential or key commits.
- **Execution Ledger:** All infrastructure and detection milestones are appended to `ledger/execution-log.jsonl`.

## Build Progress
- **Phase 0 (Complete):** Host probe, directory structure, `pre-commit`/`gitleaks` hooks, `Makefile` (`labctl` foundation).
- **Phase 1 (Complete):** KVM/libvirt/OVS installation, CPU pinning baseline, `soc-lab` storage pool.
- **Phase 2 (Complete):**
  - `opnsense01` (OPNsense 26.7, UFS, 2 vCPU LP-E `4-7`, 2 GB RAM, UTC) deployed.
  - VLANs 20–50, Kea DHCPv4 (`.100–.200` pools), Unbound DNS, and NTP active; Dnsmasq disabled.
  - Web GUI and SSH locked to `LAN` (`br-mgmt`) only; `LAB_SUBNETS` default-deny inter-VLAN matrix enforced.
- **Phase 3 (Complete):**
  - Provisioned `soc-siem01` (Wazuh 4.14 All-in-One, 4 vCPU P-cores `0-3`, 6 GB RAM, JVM heap capped at 2 GB), `ep-linux01` (Ubuntu 24.04 + Wazuh Agent `001`), and `atk-01` (Kali Linux, 2 vCPU LP-E `4-7`, 2 GB RAM).
  - Captured `p3-baseline` libvirt snapshots across all lab VMs.
- **Phase 4 (Complete):**
  - Configured OPNsense UDP/514 `filterlog` forwarding to `soc-siem01` and native `systemd-journald` + noise-scoped `auditd` (`auid!=4294967295`) ingestion on `ep-linux01`.
  - Engineered and deployed custom Wazuh rules `100101`–`100105` (`detections/wazuh/local_rules.xml`) chained onto native rules `87701`, `80792`, `80784`, `80781`, and `5710`.
  - Validated end-to-end correlation across all four MITRE ATT&CK kill-chain stages (`T1046`, `T1110.001`, `T1059.004`, `T1003.008`) via `simulations/phase4/run_killchain.sh`.

## License
Distributed under the MIT License. See `LICENSE` for details.
