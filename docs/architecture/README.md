# Personal SOC Lab — Architecture Documentation

This directory documents both the **actual built state** (Phases 0–4) and the **staged operational model** (ADR-17) of `blue-team-lab` using dedicated, focused Mermaid diagrams that render natively on GitHub.

## Diagram Index

| # | Document | Scope |
| :--- | :--- | :--- |
| 01 | [Host, Compute & Storage Topology](01-host-and-compute-topology.md) | Bare-metal Ubuntu 26.04 host, Intel Core Ultra 5 226V P-core (`0-3`) vs. LP-E (`4-7`) pinning, KVM/libvirt VM inventory, and split Git/Data storage layout |
| 02 | [Network, OVS & Firewall Topology](02-network-and-firewall-topology.md) | `wlp0s20f3` uplink isolation, `lab-wan` NAT, `br-mgmt`, OVS `br-lab` VLANs 20–50, OPNsense services, and exported inter-zone firewall rules |
| 03 | [Telemetry & Detection Pipeline (Phase 4)](03-telemetry-and-detection-pipeline.md) | End-to-end log ingestion (`filterlog`, `auditd`, `journald`), native Wazuh 4.14 decoders, custom MITRE rules `100101–100105`, and 4-stage kill chain |
| 04 | [Staged Operations & Task Division (ADR-17)](04-staged-operations-and-roadmap.md) | Task-divided scenario profiles, 3-stage full investigation workflow (Capture -> Offline NSM -> Casework), and Phase 5–11 build roadmap |
