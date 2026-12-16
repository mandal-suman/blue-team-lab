# Changelog

All notable changes to `blue-team-lab` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.0] - 2026-12-16

### Added
- **Phase 5A (`labctl` Orchestrator):** Modular Python CLI (`scripts/labctl`, `infrastructure/labctl/`) with YAML stage profiles (`core-siem`, `stage-a-capture`, `stage-a-windows`, `stage-b-nsm`, `stage-c-dfir`), hard 13 GB guest RAM ceiling, calibrated `MemAvailable` preflight floor, Stage A/B/C mutual exclusion, `opnsense01`-first readiness ordering, hybrid reset (offline snapshots for core VMs, ADR-14 disposable `qcow2` overlays for workloads), dynamic `<target dev>` XML resolution (`labctl nics`), and automatic `measured_memory_gb` telemetry logging into `ledger/hardware-baselines.yaml`.
- **Phase 5B (`nsm01` Sensor, OVS SPAN & PCAP Replay):** Provisioned dual-NIC `nsm01` (`10.10.20.11`, LP-E `4–7`, `nsm-mgmt0` + promiscuous `nsm-span0`) with Suricata 7.0.3 (ET Open ruleset, `checksum-validation: no`), Zeek LTS 9.0.2 (JSON logs), `tcpreplay`, and Wazuh Agent `4.14.0` (Agent `002`) backed by immutable `nsm01-base.qcow2`. Added `labctl span` (`opn-lan0 -> nsm-span0` on `br-lab`) and `labctl replay` (SHA-256 Evidence Vault + `tcpreplay`).
- **Phase 5C (`ep-win01` Windows 10 Endpoint & Sysmon):** Provisioned `ep-win01` (`10.10.30.11`, P-cores `0–3`, `ep-win0`), automated VM optimization, PowerShell Script Block Logging (`4104`), Sysmon v15.31 (SwiftOnSecurity), and Wazuh Agent `4.14.0` (Agent `003`) via `scripts/win-endpoint-bootstrap.ps1` backed by immutable `ep-win01-base.qcow2`. Added Windows Sysmon Wazuh detection rules `100201`–`100203` (`T1059.001`, `T1218`, `T1003.001`).

### Changed
- Pinned deterministic libvirt `<target dev>` NIC names across all VMs (`soc-siem0`, `ep-lin0`, `atk-0`, `nsm-mgmt0`, `nsm-span0`, `ep-win0`) and moved `ep-linux01` to LP-E cores `4–7`.
- Replaced bloated live (`running`) VM snapshots with clean offline (`shutoff`) snapshots (`opnsense01: p5a-clean`, `soc-siem01: p5c-clean`) and promoted `ep-linux01`, `atk-01`, `nsm01`, and `ep-win01` to immutable ADR-14 golden bases with thin disposable overlays.
- Updated `.env.example` with portable `BASE_IMAGE_DIR`, `OVERLAY_DIR`, and `LIBVIRT_URI` defaults.

## [0.4.3] - 2026-12-14

### Changed
- Redesigned `README.md` into a user-friendly, interactive hub featuring live CI, Ask DeepWiki, release, commit, license, and tech-stack badges, a complete clickable Mermaid architecture diagram, quick-start walkthrough, and collapsible `<details>` explorers.
- Synced `dev` and `main` branches cleanly after `v0.4.2`.

## [0.4.2] - 2026-12-14

### Changed
- Replaced hardcoded `/home/suman` paths across `Makefile`, `.env.example`, `scripts/preflight-probe.sh`, `infrastructure/vm-configs/setup-kvm-host.sh`, `infrastructure/vm-configs/optimize-host.sh`, and `docs/architecture/01-host-and-compute-topology.md` with portable `$(CURDIR)` / `${HOME}` defaults.

## [0.4.1] - 2026-12-14

### Added
- Multi-diagram Mermaid architecture documentation suite under `docs/architecture/` covering Host/Compute, Network/OVS/Firewall, Phase 4 Telemetry/Detection Pipeline, and ADR-17 Staged Operations.
- Exported Phase 4 OPNsense firewall policy baseline (`infrastructure/networking/opnsense-rules.csv`), including the toggleable `opt4 -> opt2` SSH emulation corridor (`seq 1811`).
- `scripts/run-logged.sh` wrapper to fulfill `Makefile` (`make exec` and `make probe`) ledger logging.
- `.pre-commit-config.yaml` and `.github/workflows/ci.yml` for automated ShellCheck, XML/YAML/JSONL validation, and Gitleaks secret scanning.
- `docs/adr/README.md` clarifying pre-build design baseline ADRs (`ADR-01`–`ADR-22`) vs. implementation ADRs (`0001+`).

### Changed
- Standardized repository branching model to `main` + `dev` (retiring phase-named `infra/p*` branches) and pure semantic version tags (`v0.4.1+`).
- Reconciled `README.md` and `CHANGELOG.md` with actual built state: corrected `atk-01` OS description (`Ubuntu 24.04 LTS CloudImg` with `nmap`/`netcat-openbsd`/`curl`, not Kali Linux) and documented actual libvirt `default` pool overlay storage.

## [0.4.0] - 2026-12-14

### Added
- OPNsense `filterlog` UDP/514 forwarding (`local0.info`) to `soc-siem01`.
- `systemd-journald` ingestion and noise-scoped `auditd` (`auid!=4294967295`) on `ep-linux01`.
- Custom MITRE ATT&CK Wazuh rules `100101–100105` in `detections/wazuh/local_rules.xml`.
- 4-stage kill-chain emulation script (`simulations/phase4/run_killchain.sh`) validating `T1046`, `T1110.001`, `T1059.004`, and `T1003.008`.
- `docs/adr/0001-wazuh-native-decoders.md` and `docs/runbooks/phase4-telemetry-detection.md`.

### Removed
- Deprecated custom `detections/wazuh/local_decoder.xml` in favor of Wazuh 4.14 native `pf` (`87701`) and `sshd` (`5710`) decoders.

## [0.3.0] - 2026-12-13

### Added
- Provisioned `soc-siem01` (Ubuntu 24.04 CloudImg, native Wazuh 4.14 All-in-One, 2 GB JVM heap cap).
- Provisioned `ep-linux01` (Ubuntu 24.04 CloudImg, Wazuh Agent 4.14.0 ID `001`, `auditd`).
- Provisioned `atk-01` (Ubuntu 24.04 CloudImg on VLAN 50 with `nmap`, `netcat-openbsd`, `curl`, `python3-pip`).
- Baseline YAML specs in `infrastructure/vm-configs/` and `p3-baseline` snapshots.

## [0.2.0] - 2026-12-12

### Added
- Open vSwitch bridge `br-lab`, Linux management bridge `br-mgmt` (`10.10.10.0/24`), and libvirt NAT `lab-wan` (`192.168.120.0/24`).
- `opnsense01` (OPNsense 26.7 amd64 UFS, VLANs 20–50, Kea DHCPv4, Unbound DNS, NTP UTC, default-deny inter-VLAN firewall matrix).

## [0.1.0] - 2026-12-10

### Added
- Bare-metal Ubuntu 26.04 KVM/QEMU/libvirt/OVS host setup, CPU pinning XML templates (`cputune-pcores.xml`, `cputune-lpe.xml`), and verified `ledger/hardware-baselines.yaml`.
