# Phase 4 Telemetry & Detection Architecture

## Ingestion Topology
- **Perimeter Firewall (`OPNsense01` -> `soc-siem01`):** `filterlog` forwarded over UDP/514 (`local0.info`) to `wazuh-remoted` (`10.10.20.10:514`). Decoded natively by Wazuh `pf` decoder into parent rule `87701`.
- **Linux Endpoint (`ep-linux01` -> `soc-siem01`):**
  - `auditd` (`/var/log/audit/audit.log`): Scoped `execve` syscall auditing (`auid!=4294967295`) plus file watches on `/etc/passwd`, `/etc/shadow`, and `/etc/sudoers`.
  - `systemd-journald` (`<log_format>journald</log_format>`): Native ingestion of Ubuntu 24.04 OpenSSH (`sshd-session`) pre-authentication events.

## Custom Detection Rules (`detections/wazuh/local_rules.xml`)
| Rule ID | Parent SID | Level | MITRE ATT&CK | Detection Scope |
| :--- | :--- | :--- | :--- | :--- |
| `100101` | `87701` | 10 | `T1046` | OPNsense `filterlog` drop from adversary host (`10.10.50.10`) |
| `100102` | `80792` | 10 | `T1059.004` | Interactive execution of `/usr/bin/nc.openbsd`, `/usr/bin/nmap`, or `/usr/bin/curl` |
| `100103` | `80784` | 12 | `T1003.008` | `/etc/shadow` read access excluding `^/usr/sbin/cron$`, `^/usr/sbin/unix_chkpwd$`, and `^/usr/sbin/sshd$` |
| `100104` | `80781` | 12 | `T1548.003` | Write or attribute modification on `/etc/sudoers` |
| `100105` | `5710` | 10 | `T1110.001` | Invalid-user SSH authentication attempts (`$(srcuser)`) from `10.10.50.10` |
