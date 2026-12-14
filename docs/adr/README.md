# Architecture Decision Records (ADRs)

This directory tracks implementation-level Architecture Decision Records made during the live build of `blue-team-lab`.

## Numbering Convention

- **Pre-Build Design Baseline (`ADR-01` – `ADR-22`):** Captured in the original v1.1 design specification (bare-metal Ubuntu host, OVS `br-lab` isolation, OPNsense perimeter, CPU pinning, staged task division per ADR-17, dual-mode SPAN per ADR-21, bare-metal Docker fallback per ADR-22).
- **Implementation ADRs (`0001+`):** Version-controlled in `docs/adr/` whenever live host behavior, software versions, or operational testing drives a concrete implementation decision.

## Index

| ADR | Title | Status | Phase |
| :--- | :--- | :--- | :--- |
| [0001](0001-wazuh-native-decoders.md) | Deprecate Custom `local_decoder.xml` in Favor of Wazuh 4.14 Native `pf` and `sshd` Decoders | Accepted | Phase 4 |
