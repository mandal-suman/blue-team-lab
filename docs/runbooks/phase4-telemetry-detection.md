# Runbook: Phase 4 Kill-Chain Emulation & Verification

## Prerequisites
1. `soc-siem01` (`10.10.20.10`) and `ep-linux01` (`10.10.30.10`) running `p4-baseline` state.
2. Temporary OPNsense `OPT4` pass rule (`10.10.50.10/32` -> `10.10.30.10/32`, `TCP/22`, logging enabled) active only during emulation.

## Execution
Run the four-stage simulation harness from the repository root:

    ./simulations/phase4/run_killchain.sh

## Verification Criteria
- **Stage 1 (`T1046`):** Rule `100101` fires on `soc-siem01` for blocked `nmap` probes (`21, 80, 443, 445`).
- **Stage 2 (`T1110.001`):** Rule `100105` fires on `ep-linux01` for invalid SSH login attempts (`admin`, `root`, `oracle`, `deploy`, `testuser`).
- **Stage 3 (`T1059.004`):** Rule `100102` fires on `ep-linux01` for `curl` and `nc.openbsd` execution.
- **Stage 4 (`T1003.008`):** Rule `100103` fires on `ep-linux01` for `/etc/shadow` read (`head`) with zero `cron`, `sshd`, or `unix_chkpwd` false positives.

## Post-Simulation Cleanup
Disable the temporary `OPT4` SSH pass rule in OPNsense (`Firewall -> Rules -> OPT4` -> **Apply**) and revert `atk-01` to `p3-baseline`.
