# 02 — Network, Open vSwitch & Firewall Topology

All lab traffic is strictly isolated from the host Wi-Fi interface (`wlp0s20f3`). `opnsense01` is the sole Layer-3 gateway and policy enforcement point between `lab-wan`, `br-mgmt`, and all four VLANs on Open vSwitch `br-lab`.

The exported OPNsense rule baseline is version-controlled in [`infrastructure/networking/opnsense-rules.csv`](../../infrastructure/networking/opnsense-rules.csv).

```mermaid
flowchart TB
    INET["External Internet"]
    WIFI["Host Wi-Fi Uplink (wlp0s20f3)\nNever bridged to br-lab"]
    NAT["libvirt NAT Network: lab-wan\n192.168.120.0/24 (Host GW: .1)"]

    subgraph MGMT["Management Plane: Linux Bridge br-mgmt (10.10.10.0/24)"]
        HOST_MGMT["Ubuntu Host (10.10.10.1)\nSSH / Web GUI / Admin"]
    end

    OPN["opnsense01 (OPNsense 26.7)\nWAN: opn-wan0 (DHCP on lab-wan)\nLAN/MGMT: opn-mgmt0 (10.10.10.2)\nTRUNK: opn-lan0 (802.1Q VLANs 20,30,40,50)\nServices: Kea DHCPv4 | Unbound DNS | NTP (UTC)"]

    subgraph OVS["Open vSwitch Bridge: br-lab (Internal Only, No Physical Uplink)"]
        direction LR
        V20["VLAN 20 — SOC (OPT1)\n10.10.20.0/24 (GW .1)\nsoc-siem01: 10.10.20.10\nFuture: nsm01 (SPAN)"]
        V30["VLAN 30 — Endpoints (OPT2)\n10.10.30.0/24 (GW .1)\nep-linux01: 10.10.30.10\nFuture: ep-win01"]
        V40["VLAN 40 — Servers (OPT3)\n10.10.40.0/24 (GW .1)\nReserved: srv-win01 / AD DC (.10)"]
        V50["VLAN 50 — Attack (OPT4)\n10.10.50.0/24 (GW .1)\natk-01: 10.10.50.10"]
    end

    SPAN["Planned OVS SPAN Mirror (ADR-21)\nMode A: select-src-port -> nsm-span0\nMode B: Host tcpdump on lab-wan / br-lab"]

    INET <--> WIFI
    WIFI <--> NAT
    NAT <-->|"opn-wan0"| OPN
    HOST_MGMT <-->|"opn-mgmt0 (GUI/SSH Locked Here)"| OPN
    OPN <-->|"opn-lan0 (802.1Q Trunk)"| OVS
    OVS -. "Future Phase 6 Mirror" .-> SPAN
```

## Exported OPNsense Firewall Policy Matrix (Phase 4 Verified)

**Default Baseline:** Implicit **DENY** between all internal `LAB_SUBNETS` (`10.10.0.0/16`).

| Seq | Interface | Action | Source -> Destination | Port / Proto | Log | Status & Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `1`, `11` | `lan` (`br-mgmt`) | **PASS** | `lan` -> `any` (IPv4/IPv6) | `any` | No | Enabled — Full admin access from management plane |
| `111`, `511`, `911`, `1311` | `opt1–opt4` | **PASS** | `optN` -> `(self)` | `domain` (TCP/UDP) | No | Enabled — Local Unbound DNS per VLAN |
| `211`, `611`, `1011`, `1411` | `opt1–opt4` | **PASS** | `optN` -> `(self)` | `ntp` (UDP) | No | Enabled — Local NTP UTC sync per VLAN |
| `311`, `711`, `1111`, `1511` | `opt1–opt4` | **BLOCK** | `any` -> `(self)` | `any` | **Yes** | Enabled — Block VLANs from OPNsense GUI/SSH/services |
| `411`, `811`, `1211`, `1611` | `opt1–opt4` | **PASS** | `optN` -> `!LAB_SUBNETS` | `any` | No | Enabled — Internet egress via `lab-wan` while blocking inter-VLAN |
| `1711` | `opt2` (VLAN 30) | **PASS** | `opt2` -> `10.10.20.10/32` | `WAZUH_AGENT_PORTS` (TCP) | No | Enabled — Wazuh agent telemetry (`1514`/`1515`) to `soc-siem01` |
| `1811` | `opt4` (VLAN 50) | **PASS** | `10.10.50.10/32` -> `10.10.30.10/32` | `ssh` (TCP) | **Yes** | **Disabled at rest** — Emulation corridor toggled on for kill-chain runs |

> Note: `opt4` (Attack, seq `1611`) currently permits `!LAB_SUBNETS` egress for package updates during build; toggle off when running untrusted payloads.
