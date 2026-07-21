# OPNsense Packet Filter Rule Reference

Firewall policy in a detonation environment is not designed to prevent infection; it is designed to mathematically contain it. This reference documents the exact OPNsense packet filter (PF) configuration utilized in Project Three-Axis, enforcing strict Layer-3 isolation between the offensive execution zone and the defensive telemetry infrastructure.

## SECURITY OBJECTIVES

The firewall architecture guarantees containment through deterministic drop rules. The specific operational objectives are:

* **Prevent Attack Plane → SIEM Access:** Ensure detonated malware cannot traverse the virtual switch fabric and corrupt or delete the centralized Elastic datastore.
* **Prevent Attack Plane → Physical Infrastructure Access:** Eliminate the risk of lateral movement from the hypervisor environment into the host operating system or the wider physical local area network.
* **Permit Controlled Outbound Connectivity:** Allow offensive nodes to reach external C2 servers and permit the SIEM to pull external package updates.
* **Prevent Lateral Movement into the Analytics Plane:** Isolate the ingestion interfaces from the detonation interfaces.
* **Preserve Telemetry Integrity:** Guarantee that the logging pipeline remains uncompromised regardless of the infection state of the target endpoint.

## NETWORK SEGMENTS

The topology is divided into two distinct, non-routable broadcast domains.

| Segment | Subnet | Purpose | Enclosed Systems |
| --- | --- | --- | --- |
| **LAN** | `192.168.50.0/24` | Ingestion Plane | Ubuntu SIEM (`.50`), Windows Victim - Def (`.10`) |
| **OPT1** | `192.168.60.0/24` | Attack Plane | Kali Attackbox (`.20`), Windows Victim - Off (`.10`) |

## FIREWALL STRATEGY

By default, FreeBSD/OPNsense allows implicit routing between all configured internal interfaces. In a malware analysis laboratory, this default state is catastrophically dangerous. Segmentation is required to physically decouple the execution environment from the monitoring environment. Containment is required to ensure the blast radius has a mathematical ceiling. The telemetry infrastructure must be protected by explicit, drop-by-default logic to ensure forensic data survives destructive wiper operations.

## RULE PROCESSING MODEL

OPNsense evaluates firewall rules deterministically:

* **Top → Bottom:** Rules are processed in descending order.
* **First Match Wins:** Once a packet matches a rule's criteria, the action (Pass/Block) is immediately executed, and subsequent rules are ignored.

Rule ordering dictates security. Placing a broad "Pass Any" rule above a specific "Block" rule nullifies the block.

```mermaid
graph TD
    A[Incoming Packet] --> B{Matches Rule 1?}
    B -- Yes --> C[Execute Action: Block/Pass]
    B -- No --> D{Matches Rule 2?}
    D -- Yes --> C
    D -- No --> E{...}
    E --> F[Default Deny / Drop]
    
    classDef core fill:#1e1e1e,stroke:#fff,stroke-width:2px;
    class A,B,C,D,E,F core;

```

## OPT1 POLICY

**Interface:** OPT1
**Purpose:** Attack Plane Containment

This interface houses live adversarial simulation tools and malware targets. The ruleset is aggressively restrictive, enforcing containment while permitting necessary external internet routing.

### Rule 1

* **Action:** Block
* **Protocol:** IPv4 *
* **Source:** OPT1 net
* **Destination:** This Firewall
* **Description:** Prevent attack systems from directly interacting with firewall management services.
* **Reasoning:** Prevents an adversary or automated malware from brute-forcing the OPNsense WebGUI or SSH daemons on the gateway IP.

### Rule 2

* **Action:** Block
* **Protocol:** IPv4 *
* **Source:** OPT1 net
* **Destination:** LAN net
* **Description:** Prevent malware from reaching SIEM infrastructure.
* **Reasoning:** Severing Layer-3 routing ensures that a ransomware payload detonated on the Victimbox (`.60.10`) cannot pivot to encrypt the Elasticsearch indices residing on `192.168.50.50`.

### Rule 3

* **Action:** Block
* **Protocol:** IPv4 *
* **Source:** OPT1 net
* **Destination:** `192.168.0.0/16`
* **Description:** Prevent traversal into physical infrastructure.
* **Reasoning:** Blocks access to the physical host network and personal routers. Utilizing the broad RFC1918 `/16` CIDR ensures containment even if the physical local subnet changes dynamically.

### Rule 4

* **Action:** Pass
* **Protocol:** IPv4 *
* **Source:** OPT1 net
* **Destination:** Any
* **Description:** Permit internet access for offensive tooling.
* **Reasoning:** Attackboxes require the ability to pull payloads (e.g., GitHub, reverse shells, external C2). Because rules 1-3 explicitly block internal targets, "Any" safely translates exclusively to the external WAN.

### OPT1 POLICY TABLE

| Rule # | Action | Source | Destination | Purpose |
| --- | --- | --- | --- | --- |
| **1** | Block | OPT1 net | This Firewall | Anti-Tamper / Management Isolation |
| **2** | Block | OPT1 net | LAN net | SIEM / Ingestion Plane Protection |
| **3** | Block | OPT1 net | `192.168.0.0/16` | Physical Host / LAN Containment |
| **4** | Pass | OPT1 net | Any | Internet Connectivity for Payload Delivery |

## LAN POLICY

**Interface:** LAN
**Purpose:** Telemetry Plane Protection

This interface houses the Elastic Stack and the endpoint ingestion interfaces. The ruleset prevents accidental exposure to the detonation zone.

### Rule 1

* **Action:** Block
* **Protocol:** IPv4 *
* **Source:** LAN net
* **Destination:** OPT1 net
* **Description:** Prevent accidental reverse traversal.
* **Reasoning:** The SIEM has zero operational mandate to initiate connections into the Attack Plane. Blocking this path prevents misconfigurations or compromised SIEM packages from interacting with the malware environment.

### Rule 2

* **Action:** Pass
* **Protocol:** IPv4 *
* **Source:** LAN net
* **Destination:** Any
* **Description:** Permit normal operation.
* **Reasoning:** Allows the SIEM to access the internet for Docker image pulls, Elastic package updates, and permits internal routing to the physical host interface.

### LAN POLICY TABLE

| Rule # | Action | Source | Destination | Purpose |
| --- | --- | --- | --- | --- |
| **1** | Block | LAN net | OPT1 net | Reverse Traversal Prevention |
| **2** | Pass | LAN net | Any | Core Operations / Internet Passthrough |

## MANAGEMENT ACCESS

Management of the OPNsense core gateway is strictly compartmentalized.

* **Allowed:** The Physical Host PC (via hypervisor access to `192.168.50.1`) and the Ubuntu SIEM node.
* **Denied:** All nodes residing in `192.168.60.0/24`.
Administrative access requires SSH or HTTPS over the LAN interface only. The WebGUI anti-lockout rule ensures the LAN interface cannot be fully severed from management access.

## VALIDATION PROCEDURE

Validation ensures the configured logic translates correctly to the kernel packet filter.

### Validation Matrix

| Source Node | Target Node | Expected Result | Status |
| --- | --- | --- | --- |
| **Host PC** | OPNsense (`192.168.50.1`) | HTTP 200 (GUI Load) | Validated |
| **Ubuntu SIEM** | OPNsense (`192.168.50.1`) | ICMP Echo Reply | Validated |
| **Kali Attackbox** | OPNsense (`192.168.60.1`) | 100% Packet Loss | Validated |
| **Kali Attackbox** | Ubuntu SIEM (`192.168.50.50`) | 100% Packet Loss | Validated |
| **Windows VicOff** | Ubuntu SIEM (`192.168.50.50`) | 100% Packet Loss | Validated |
| **Kali Attackbox** | `8.8.8.8` (Internet) | ICMP Echo Reply | Validated |

## TROUBLESHOOTING

When resolving connectivity failures, utilize the following diagnostic sequence:

* **Cannot reach firewall:** Execute `arp -a`. If the gateway MAC is incomplete, the issue is at Layer-2 (VMware virtual switch configuration), not Layer-3 (OPNsense rules).
* **Cannot reach internet:** Execute `traceroute 8.8.8.8`. If the trace dies at the gateway, verify the "Pass Any" rule is at the bottom of the stack and NAT is functioning.
* **Rules not applied:** OPNsense requires rules to be explicitly "Applied" after saving. Unapplied states sit in the configuration cache but are not loaded into `pf`.
* **Wrong interface assignment:** Verify MAC addresses. VMware may assign `em0`/`em1` differently than anticipated by the FreeBSD kernel.
* **OPNsense Live View:** Navigate to `Firewall > Log Files > Live View`. Filter by the blocked IP to determine exactly which rule index is dropping the packet.

## SECURITY CONSIDERATIONS

This explicit configuration is designed exclusively for an isolated detonation laboratory.

* **Lab Suitability:** It prioritizes absolute containment via static drop rules. It assumes the Attack Plane is hostile by default.
* **Production Discrepancy:** In a production enterprise, internal LANs require deep packet inspection (IDS/IPS via Suricata) rather than blunt drop rules. Production environments also necessitate multi-zone DMZs, stateful application tracking, and High Availability (HA) CARP synchronization, which are intentionally omitted here to preserve hardware resources.

## LESSONS LEARNED

* **Containment over Prevention:** Security in a detonation lab is defined by what you contain, not what you block. Assume the malware will execute; engineer the network so it cannot spread.
* **Segmentation Reduces Risk:** Decoupling the ingestion plane from the execution plane mathematically nullifies the risk of SIEM corruption.
* **Rule Ordering is Absolute:** A misordered rule completely compromises the blast radius. Top-down execution requires careful planning.
* **Validation is Mandatory:** A firewall policy is theoretical until tested with live packets. Ping and traceroute are the final arbiters of truth.