# Engineering Ledger 01: Infrastructure & Routing Architecture

Network isolation is the mathematical foundation of any detonation laboratory. Without deterministic boundaries, executing malicious payloads is a liability. This phase establishes a highly segmented, dual-homed virtual architecture designed to explicitly contain active malware within a defined blast radius while permitting asynchronous telemetry extraction.

## COMPONENT VERSION MATRIX

Strict version parity is enforced across the architecture. Divergence in hypervisor or operating system versions introduces unpredictable kernel behaviors and breaks automated ingestion schemas.

| Component | Version | Role |
| --- | --- | --- |
| **VMware Workstation** | 17.x Pro | Type-2 Hypervisor |
| **OPNsense** | 24.1 | Core Routing & Packet Filter |
| **Ubuntu Server** | 26.04 LTS | SIEM Ingestion Node |
| **Windows 10 Pro** | 22H2 | Detonation Target / Telemetry Source |
| **Kali Linux** | 2024.x | Adversarial Simulation Engine |

## ARCHITECTURAL PIVOT: WSL2 DEPRECATION

### Objective

Establish an execution environment completely decoupled from the physical host's network stack.

### Architecture

The initial iteration of this laboratory utilized Windows Subsystem for Linux 2 (WSL2) with Mirrored Networking.

### Failure Notes: Port Collisions

The WSL2 deployment was fundamentally flawed. Windows mirrored networking shares the host’s TCP/IP stack. Windows native services—specifically the IP Helper service (`svchost.exe`)—aggressively bound to ports required by the SIEM (e.g., `9200` for Elasticsearch, `5601` for Kibana).

* **Root Cause:** WSL2 cannot enforce absolute Layer-2 network isolation. The Windows kernel dynamically reallocates port bindings, creating race conditions during container deployment.
* **Impact:** The SIEM ingestion plane suffered continuous fatal crash loops. Telemetry pipelines were permanently severed.
* **Resolution:** WSL2 architecture was deprecated entirely.
* **Final Decision:** Migrated to VMware Workstation 17 Pro. A Type-2 hypervisor provisions dedicated virtual switch fabrics (VMnets), mathematically separating the lab infrastructure from the physical host's kernel and routing tables.

## NETWORK DESIGN

The architecture is bifurcated into two independent broadcast domains, routed exclusively through the OPNsense core gateway.

### Ingestion Plane (VMnet2)

* **Subnet:** `192.168.50.0/24`
* **Purpose:** A secure network segment dedicated strictly to SIEM operations and telemetry extraction.
* **Component Allocations:**
* `192.168.50.1`: OPNsense LAN Gateway
* `192.168.50.50`: Ubuntu 26.04 (SIEM Node)
* `192.168.50.10`: Windows 10 Victimbox (Defensive Interface)



### Attack Plane (VMnet3)

* **Subnet:** `192.168.60.0/24`
* **Purpose:** A contained detonation zone. Traffic originates here but is algorithmically prevented from traversing back into the host or ingestion networks.
* **Component Allocations:**
* `192.168.60.1`: OPNsense OPT1 Gateway
* `192.168.60.20`: Kali Linux (Attackbox)
* `192.168.60.10`: Windows 10 Victimbox (Offensive Interface)



## NETWORK TOPOLOGY DIAGRAM

```mermaid
graph TD
    subgraph Physical Infrastructure
        Host[Windows Physical Host]
    end

    subgraph Hypervisor Switch Fabric
        VMware[VMware Workstation Engine]
    end

    subgraph Core Gateway
        OPN[OPNsense Firewall]
    end

    subgraph VMnet2: Ingestion Plane 192.168.50.0/24
        SIEM[Ubuntu 26.04 SIEM - 192.168.50.50]
        VicDef[Win 10 Defensive Interface - 192.168.50.10]
    end

    subgraph VMnet3: Attack Plane 192.168.60.0/24
        Kali[Kali Linux Attackbox - 192.168.60.20]
        VicOff[Win 10 Offensive Interface - 192.168.60.10]
    end

    Host --> VMware
    VMware --> OPN
    OPN -- em2/LAN --> SIEM
    OPN -- em2/LAN --> VicDef
    OPN -- em1/OPT1 --> Kali
    OPN -- em1/OPT1 --> VicOff

    classDef host fill:#1e1e1e,stroke:#fff,stroke-width:2px;
    classDef secure fill:#003366,stroke:#00a2ff,stroke-width:2px;
    classDef attack fill:#4d0000,stroke:#ff3333,stroke-width:2px;
    class Host,VMware,OPN host;
    class SIEM,VicDef secure;
    class Kali,VicOff attack;

```

## INCIDENT REPORT: INTERFACE INVERSION

### Fault State

Following deployment, the Physical Host successfully reached the Attack Plane gateway (`192.168.60.1`) but experienced a "Destination Host Unreachable" failure when attempting to ping the Ingestion Plane gateway (`192.168.50.1`).

### Root Cause

VMware virtual PCI enumeration logic did not align with FreeBSD's interface assignment sequence. The virtual network adapters for VMnet2 and VMnet3 were cross-wired at the kernel level; OPNsense bound LAN to `em1` and OPT1 to `em2`.

### Implementation & Verification

1. Accessed the OPNsense hypervisor console (Option 1: Assign Interfaces).
2. Explicitly inverted the mapping: bound LAN to `em2` and OPT1 to `em1`.
3. Validated via `ping -n 1 192.168.50.1`. ICMP echo succeeded, confirming physical-to-virtual MAC alignment.

## INCIDENT REPORT: VMNET DEADLOCK

### Fault State

Despite interface correction, Host-to-Firewall communication deteriorated to 100% packet loss. OPNsense diagnostics revealed `(incomplete)` ARP entries for the physical host. Attempting to restart hypervisor services via PowerShell yielded terminal deadlock errors.

### Root Cause

1. **NLA Lock:** Windows Network Location Awareness categorized the isolated `VMnet2` as an "Unidentified Network," silently dropping traffic via the Public firewall profile.
2. **Metric Collision:** Execution of `route print` revealed the Host's physical Wi-Fi adapter and the virtual `VMnet2` adapter possessed identical interface metrics (35). Windows load-balanced the hypervisor ICMP requests out to the physical internet.
3. **Driver Instability:** The continuous routing conflict caused the `vmnet.sys` virtual switch driver to crash, destroying the ARP tables.

### Resolution & Verification

The deadlock required a hard physical reboot to flush the locked `vmnet.sys` driver. Following the reboot, explicit kernel overrides were applied to the Windows host (see *Host Network Override*). Ping tests (`ping 192.168.50.1`) verified the restoration of the hypervisor switch fabric.

## HOST NETWORK OVERRIDE

**Reference File:** `scripts/host_network_override.ps1`

To prevent recurrence of the VMnet deadlock, the host OS must be algorithmically forced to respect the hypervisor boundaries.

### Implementation

```powershell
# 1. Isolate the Physical Host from the Attack Plane
Disable-NetAdapter -Name "VMware Network Adapter VMnet3" -Confirm:$False

# 2. Bypass NLA Firewall constraints on the Ingestion Plane
Set-NetFirewallProfile -Profile Domain,Public,Private -DisabledInterfaceAliases "VMware Network Adapter VMnet2"

# 3. Enforce kernel routing priority to override physical network adapters
Set-NetIPInterface -InterfaceAlias "VMware Network Adapter VMnet2" -InterfaceMetric 10

# 4. Inject a persistent static route directly to the virtual interface
route -p add 192.168.50.0 mask 255.255.255.0 192.168.50.100 metric 1 IF 3

```

* **`Disable-NetAdapter`**: Mathematically guarantees no routing leakage occurs between the host and the detonation zone.
* **`Set-NetFirewallProfile`**: Strips Windows Defender filtering exclusively from `VMnet2`, restoring ICMP and TCP pipelines.
* **`Set-NetIPInterface`**: Lowering the metric to 10 forces the Windows kernel to prioritize this adapter over the default Wi-Fi (metric 35).
* **`route -p add`**: Binds the ingestion subnet explicitly to Interface Index 3, eliminating dynamic routing ambiguity.

## OPNsense FIREWALL ENFORCEMENT

**Reference File:** `configs/network/opnsense-pf-rulesets.md`

Default OPNsense logic allows outbound traffic across unconfigured interfaces. In a detonation lab, default routing is a critical vulnerability. Strict Layer-3 segmentation was implemented to dictate flow.

### Implementation

**OPT1 (Attack Plane) Ruleset:**

1. `Block IPv4 * to This Firewall`: Prevents the Kali node from attacking the gateway interface.
2. `Block IPv4 * to LAN net`: Enforces the blast radius; malware cannot traverse into the SIEM infrastructure.
3. `Block IPv4 * to 192.168.0.0/16`: Contains the detonation, preventing external physical network scanning.
4. `Pass IPv4 * to Any`: Permits external internet access for payload delivery/updates.

**LAN (Ingestion Plane) Ruleset:**

1. `Block IPv4 * to OPT1 net`: Prevents reverse traversal. The SIEM has no operational need to initiate connections to the attack box.
2. `Pass IPv4 * to Any`: Permits passthrough internet access for Elastic package updates and outbound telemetry mapping.

## STATIC ADDRESSING STRATEGY

Dynamic Host Configuration Protocol (DHCP) introduces unacceptable volatility into a SIEM infrastructure. Logstash listeners and Fleet-Server pipelines require mathematical permanence. DHCP leases expire, resulting in broken ingestion pipelines. All nodes in this environment are enforced via static IP bindings configured directly in their respective operating systems, bypassing hypervisor-level allocation.

## UBUNTU CONFIGURATION

**Reference File:** `configs/network/ubuntu-00-installer-config.yaml`

### Objective

Lock the SIEM node to `192.168.50.50` and prevent `cloud-init` from overwriting configurations upon reboot.

### Implementation

```bash
sudo nano /etc/netplan/00-installer-config.yaml

```

```yaml
network:
  version: 2
  ethernets:
    ens33:
      dhcp4: false
      addresses: [192.168.50.50/24]
      nameservers:
        addresses: [192.168.50.1, 8.8.8.8]

```

*Note: A default gateway (`routes: - to: default`) was intentionally omitted on the `ens33` interface to prevent inner-VM packet routing collisions if a secondary NAT interface is temporarily attached for updates.*

```bash
sudo netplan apply

```

### Verification

```bash
ip addr show ens33
ip route
ping -c 4 192.168.50.1

```

## UBUNTU FAILURE NOTE: APT GHOST REPOSITORY

### Fault State

Execution of `sudo apt update` resulted in an immediate `InRelease` fatal error, blocking all package retrieval.

### Root Cause

The Ubuntu 26.04 installer cached a rogue `deb822` stanza file pointing to the disconnected installation ISO. The package manager attempted to fetch dependencies from a nonexistent local CD-ROM rather than external repositories.

### Resolution

```bash
sudo rm -f /etc/apt/sources.list.d/cdrom.sources
sudo rm -rf /var/lib/apt/lists/*
sudo apt update

```

Purging the rogue source list and clearing the `apt` cache forcibly reoriented the package manager to public internet mirrors.

## KALI CONFIGURATION

**Reference File:** `scripts/kali_static_binding.sh`

### Objective

Destroy Kali Linux's default dynamic network profile and engineer a persistent configuration bound to the OPT1 gateway.

### Implementation

GUI-based network managers are prone to state failures during hypervisor sleep cycles. `nmcli` was utilized to enforce the connection directly into the Linux NetworkManager backend.

```bash
sudo nmcli connection add con-name "AttackPlane" ifname eth0 type ethernet ipv4.method manual ipv4.addresses 192.168.60.20/24 ipv4.gateway 192.168.60.1 ipv4.dns "192.168.60.1,8.8.8.8"
sudo nmcli connection up "AttackPlane"

```

* **`ipv4.method manual`**: Disables DHCP polling on interface initialization.
* **`ipv4.gateway`**: Instructs the node to push all non-local traffic to the OPNsense OPT1 interface.

### Verification

```bash
ping -c 4 192.168.60.1
ping -c 4 google.com

```

## VALIDATION MATRIX

| Validation Vector | Expected Result | Status |
| --- | --- | --- |
| **Ubuntu SIEM → OPNsense LAN** | ICMP Echo Reply | Success |
| **Physical Host → Ubuntu SIEM** | Port 5601 TCP Handshake | Success |
| **Kali Attackbox → OPNsense OPT1** | ICMP Echo Reply | Success |
| **Physical Host → Attack Plane** | Destination Net Unreachable | Success |
| **Kali Attackbox → Ingestion Plane** | 100% Packet Loss (PF Drop) | Success |

## LESSONS LEARNED

* **Isolation is Binary:** Relying on OS-level routing (WSL2) for isolation is structurally unsound. True isolation requires hypervisor-level physical-to-virtual boundaries.
* **Metrics Matter:** Virtual networking components are subject to the same kernel routing logic as physical hardware. Metric enforcement prevents the host from misdirecting critical telemetry.
* **Deterministic Configuration:** Eliminating dynamic variables (DHCP, NLA logic, automatic interfaces) reduces troubleshooting scope during pipeline failures.
* **Documentation as an Engineering Tool:** Mapping failures—such as the `vmnet.sys` deadlock and the interface inversion—transforms arbitrary troubleshooting into a repeatable, systemic remediation protocol.