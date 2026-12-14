# 03 — Telemetry & Detection Pipeline (Phase 4 Built State)

This diagram details the **live, validated Phase 4 detection pipeline** spanning adversary emulation (`atk-01`), perimeter firewall logging (`opnsense01`), host auditing (`ep-linux01`), and SIEM correlation (`soc-siem01`).

```mermaid
flowchart LR
    subgraph ATK["Adversary Node: atk-01 (10.10.50.10)"]
        KC["simulations/phase4/run_killchain.sh\nStage 1: Port Scan (T1046)\nStage 2: SSH Invalid User (T1110.001)\nStage 3: Tool Exec nc/nmap/curl (T1059.004)\nStage 4: /etc/shadow Read (T1003.008)"]
    end

    subgraph SOURCES["Telemetry Producers"]
        direction TB
        OPN_LOG["opnsense01 (Firewall)\nfilterlog (local0.info)\nUDP/514 Syslog Forward"]
        EP_AUD["ep-linux01 (Wazuh Agent 001)\nauditd (/var/log/audit/audit.log)\nScoped: auid!=4294967295\nWatches: /etc/passwd, /etc/shadow, /etc/sudoers"]
        EP_JRN["ep-linux01 (Wazuh Agent 001)\nsystemd-journald\nOpenSSH (sshd-session) pre-auth"]
    end

    subgraph SIEM["soc-siem01 (10.10.20.10) — Wazuh 4.14 All-in-One"]
        direction TB
        ING["wazuh-remoted\nUDP 514 (Syslog) | TCP 1514/1515 (Agents)"]
        DEC["Native Wazuh 4.14 Decoders (ADR-0001)\npf decoder -> Parent SID 87701\nsshd decoder -> Parent SID 5710\nauditd decoder -> Parent SIDs 80781/80784/80792"]
        RULES["Custom Rules: detections/wazuh/local_rules.xml\n100101 (L10, T1046) — OPNsense drop from atk-01\n100102 (L10, T1059.004) — nc/nmap/curl exec\n100103 (L12, T1003.008) — /etc/shadow read (tuned)\n100104 (L12, T1548.003) — /etc/sudoers mod\n100105 (L10, T1110.001) — SSH invalid user"]
        OUT["Wazuh Indexer (2 GB JVM Heap)\nalerts.json & Wazuh Dashboard"]
    end

    KC -->|"Blocked Probe"| OPN_LOG
    KC -->|"SSH Brute (Seq 1811 Corridor)"| EP_JRN
    KC -->|"Interactive Exec + File Read"| EP_AUD

    OPN_LOG -->|"UDP/514"| ING
    EP_AUD -->|"TCP/1514"| ING
    EP_JRN -->|"TCP/1514"| ING

    ING --> DEC
    DEC --> RULES
    RULES --> OUT
```

## Validated Kill-Chain Coverage (`simulations/phase4/run_killchain.sh`)

| Stage | Technique (MITRE) | Source | Parent SID | Custom Rule ID | Severity | Key Tuning / Noise Reduction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Network Service Discovery (`T1046`) | OPNsense `filterlog` | `87701` | `100101` | 10 | Native `pf` decoder; scoped to `srcip` `10.10.50.10` |
| 2 | Password Guessing (`T1110.001`) | `journald` (`sshd-session`) | `5710` | `100105` | 10 | Native `sshd` decoder; parses `$(srcuser)` |
| 3 | Unix Shell / Tool Exec (`T1059.004`) | `auditd` `execve` | `80792` | `100102` | 10 | `auid!=4294967295` drops system daemon noise |
| 4 | OS Credential Dumping (`T1003.008`) | `auditd` file watch | `80784` | `100103` | 12 | Excludes `cron`, `unix_chkpwd`, `sshd` |
| — | Sudo & Sudo Caching (`T1548.003`) | `auditd` file watch | `80781` | `100104` | 12 | Monitors `/etc/sudoers` write/attr changes |
