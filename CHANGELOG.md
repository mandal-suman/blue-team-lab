# Changelog

All notable infrastructure, telemetry, and detection engineering milestones for `blue-team-lab` are documented in this file.

## [0.4.0] - 2026-12-14 (Phase 4: Telemetry & Detection Engineering)
### Added
- UDP/514 syslog ingestion on `soc-siem01` for OPNsense `filterlog` perimeter telemetry.
- Native `systemd-journald` log collection and noise-filtered `auditd` rules (`auid!=4294967295`) on `ep-linux01`.
- Custom MITRE ATT&CK-mapped Wazuh rules `100101`–`100105` in `detections/wazuh/local_rules.xml`.
- Four-stage adversary emulation harness (`simulations/phase4/run_killchain.sh`) covering `T1046`, `T1110.001`, `T1059.004`, and `T1003.008`.
- Structured documentation across `docs/architecture/`, `docs/adr/`, and `docs/runbooks/`.

### Removed
- Deprecated `detections/wazuh/local_decoder.xml` in favor of Wazuh 4.14 native `pf` (`87701`) and `sshd` (`5710`) decoders.

## [0.3.0] - Phase 3: Core VMs & Wazuh Agent Enrollment
### Added
- Provisioned `soc-siem01` (Wazuh 4.14), `ep-linux01` (Ubuntu 24.04 + Wazuh Agent), and `atk-01` (Kali Linux).
- Captured `p3-baseline` hypervisor snapshots across all lab VMs.

## [0.2.0] - Phase 2: Network Segmentation & OPNsense Firewall
### Added
- Configured Open vSwitch VLAN bridges (`OPT1`–`OPT4`) and deployed `OPNsense01` with default-deny inter-VLAN isolation.

## [0.1.0] - Phase 1: KVM Host & CPU Pinning Baseline
### Added
- Configured KVM/libvirt hypervisor host, CPU pinning profiles (`cputune-pcores.xml`, `cputune-lpe.xml`), and host optimization scripts.
