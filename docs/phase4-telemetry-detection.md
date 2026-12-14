# Phase 4: Telemetry Ingestion, Detection Engineering & Adversary Emulation

## Telemetry Pipeline
- **Firewall (`OPNsense01` -> `soc-siem01`):** `filterlog` forwarded over UDP/514 (`local0.info`), decoded natively via Wazuh `pf` decoder (parent SID `87701`).
- **Endpoint (`ep-linux01` -> `soc-siem01`):**
  - `auditd` (`/var/log/audit/audit.log`): Scoped `execve` auditing (`auid!=4294967295`) plus file integrity watches on `/etc/passwd`, `/etc/shadow`, and `/etc/sudoers`.
  - `systemd-journald` (`<log_format>journald</log_format>`): Native OpenSSH (`sshd-session`) authentication telemetry.

## Custom Detection Rules (`detections/wazuh/local_rules.xml`)
| Rule ID | Parent SID | Level | MITRE ATT&CK | Detection Logic |
| :--- | :--- | :--- | :--- | :--- |
| `100101` | `87701` | 10 | `T1046` | OPNsense firewall drop from adversary host (`10.10.50.10`) |
| `100102` | `80792` | 10 | `T1059.004` | Endpoint execution of `/usr/bin/nc.openbsd`, `/usr/bin/nmap`, or `/usr/bin/curl` |
| `100103` | `80784` | 12 | `T1003.008` | `/etc/shadow` read access excluding `cron`, `unix_chkpwd`, and `sshd` |
| `100104` | `80781` | 12 | `T1548.003` | Write/attribute modification to `/etc/sudoers` |
| `100105` | `5710` | 10 | `T1110.001` | Invalid-user SSH authentication attempts from `10.10.50.10` |

## Emulation Harness
- `simulations/phase4/run_killchain.sh`: Executes sequential reconnaissance (`nmap`), credential brute-force (`ssh`), utility execution (`curl`/`nc.openbsd`), and credential access (`head /etc/shadow`) stages and validates correlated JSON alerts in `alerts.json`.
