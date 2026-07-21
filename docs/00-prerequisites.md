# Engineering Ledger 00: Infrastructure Prerequisites & Resource Allocation

## 00. THE BASELINE IMPERATIVE

This document establishes the absolute baseline required to reproduce the **Blue Team Lab**. Infrastructure engineering does not tolerate environmental uncertainty. Failure to provision the required hardware, explicitly match component versions, or secure the exact installation media outlined below will result in terminal architecture failure, kernel deadlocks, or ingestion pipeline ruptures.

Proceed only when all prerequisites are strictly satisfied.

---

## 01. BARE-METAL HARDWARE REQUIREMENTS

The deployment executes a Type-2 hypervisor running four concurrent operating systems alongside a heavy Java Virtual Machine (JVM) instance for Elasticsearch. Resource exhaustion will result in immediate `Out-Of-Memory (OOM)` crash loops.

| Resource | Minimum Capacity | Recommended Engineering Standard | Justification |
| --- | --- | --- | --- |
| **CPU Architecture** | 8 Physical Cores | 12+ Physical Cores | Simultaneous execution of Elastic ingestion parsing (Logstash) and intensive malware detonation. |
| **System RAM** | 16 GB | 32 GB | Elasticsearch requires significant JVM heap allocation to prevent pipeline saturation. |
| **Storage Subsystem** | 250 GB SSD | 500 GB+ NVMe SSD | High IOPS required for asynchronous disk spooling and SIEM index writing. Mechanical HDDs are unsupported. |
| **Virtualization** | VT-x / AMD-V | VT-x / AMD-V Enabled in BIOS | Mandatory for x64 Type-2 hypervisor execution. |

---

## 02. HOST & HYPERVISOR ENGINE

The hypervisor acts as the fundamental boundary between the physical host and the execution zones.

| Component | Required Version | Strategic Justification |
| --- | --- | --- |
| **Host OS** | Windows 11 Pro / Win 10 22H2 | Primary execution platform. |
| **Hypervisor** | VMware Workstation Pro 17.x | **Mandatory.** Provides the Virtual Network Editor required to construct strict, mathematically isolated `VMnet` switch fabrics. VirtualBox and WSL2 are unsupported due to unpredictable NAT handling and kernel port collisions. |

---

## 03. ACQUISITION: INSTALLATION MEDIA & ARTIFACTS

Do not rely on web installers or arbitrary latest versions. Download the exact architectures and variants listed below to local staging storage prior to deployment.

### 031. Network & Infrastructure ISOs

| Asset | Target Variant / Architecture | Authoritative Source |
| --- | --- | --- |
| **OPNsense** | `OPNsense-24.1-OpenSSL-dvd-amd64.iso` | [OPNsense Mirrors](https://opnsense.org/download) (Select `amd64`, `dvd`, OpenSSL) |
| **Ubuntu Server** | `ubuntu-26.04-live-server-amd64.iso` | [Ubuntu Release Archive](https://ubuntu.com/download/server) |
| **Windows 10 Pro** | `Win10_22H2_English_x64.iso` | [Microsoft Media Creation Tool](https://www.microsoft.com/software-download/windows10) |
| **Kali Linux** | `kali-linux-2024.x-installer-amd64.iso` | [Kali Official Downloads](https://www.kali.org/get-kali) (Select Pre-built Virtual Machines) |

### 032. Analytics Plane & Telemetry Agents

| Asset | Target Variant / Architecture | Authoritative Source |
| --- | --- | --- |
| **Elastic Stack Engine** | Docker Compose Definitions | Pulled dynamically via `configs/siem/docker-compose.yml` |
| **Winlogbeat** | `winlogbeat-9.4.1-windows-x86_64.zip` | [Elastic Beats Archive](https://www.elastic.co/downloads/past-releases/winlogbeat-9-4-1) (Extract manually; do not use the MSI installer) |
| **Sysmon** | `Sysmon.zip` (Contains `Sysmon64.exe` v15.x) | [Microsoft Sysinternals](https://learn.microsoft.com/sysinternals/downloads/sysmon) |
| **Sysmon XML Baseline** | `sysmonconfig-export.xml` | [SwiftOnSecurity GitHub Repository](https://github.com/SwiftOnSecurity/sysmon-config) |

---

## 04. VERSION PARITY ENFORCEMENT

**CRITICAL DIRECTIVE:** All Elastic components (Elasticsearch, Kibana, Logstash, and Winlogbeat) **must** execute on version `9.4.1`.

Deploying mismatched versions (e.g., Logstash 9.4.1 with Winlogbeat 9.5.0) guarantees systemic failure due to:

1. **Schema Drift:** Forward-incompatible Elastic Common Schema (ECS) mappings.
2. **Pipeline Compilation Paradoxes:** TLS parameter deprecations in Beats input plugins.
3. **Index Lifecycle Management (ILM) Rupture:** Inability to rotate active write indices.

---

## 05. RESOURCE PROVISIONING TOPOLOGY

Virtual hardware must be strictly allocated to prevent host starvation. Configure the virtual machines precisely as outlined below.

| Target Node | Functional Role | vCPU | RAM | Disk | NIC Count | Virtual Switch Bindings |
| --- | --- | --- | --- | --- | --- | --- |
| **OPNsense** | Core Gateway / Packet Filter | 2 | 1 GB | 20 GB | 3 | `Bridged (WAN)`, `VMnet2 (LAN)`, `VMnet3 (OPT1)` |
| **Ubuntu 26.04** | SIEM / Docker Engine | 4 | 8 GB | 100 GB | 2 | `Bridged (WAN)`, `VMnet2 (LAN)` |
| **Windows 10** | Victimbox / Telemetry Source | 2 | 4 GB | 60 GB | 2 | `VMnet2 (Defensive)`, `VMnet3 (Offensive)` |
| **Kali Linux** | Attackbox / Adversary Node | 2 | 2 GB | 40 GB | 1 | `Bridged (WAN)`,`VMnet3 (OPT1)` |

**Aggregate Commitment:** 12 vCPU | 24 GB RAM | 220 GB Disk

## 06. ASYNCHRONOUS RESOURCE PROVISIONING

While the aggregate commitment is 24 GB RAM, the architecture is engineered for asynchronous execution. Operators with constrained hardware (16 GB RAM) must execute the lab in operational states:

| Operational State | Active Nodes | Peak RAM Consumption |
| :--- | :--- | :--- |
| **State 1: Detonation** | OPNsense (4GB) + Victimbox (8GB) + Kali (4GB) | **16 GB** |
| **State 2: Ingestion** | OPNsense (4GB) + Victimbox (8GB) + SIEM (8GB) | **20 GB** *(Requires 32GB Host or dynamic memory scaling)* |
| **State 3: Analytics** | OPNsense (4GB) + SIEM (8GB) | **12 GB** |

*Note: If constrained to absolute minimums, scale the Victimbox to 4GB RAM during State 2 to fit within a strict 16GB hypervisor limit.*

---

## 07. PRE-FLIGHT VALIDATION CHECKLIST

Execute the following binary checklist. Do not proceed to `01-infrastructure-routing.md` until all states evaluate to `TRUE`.

* [ ] VT-x / AMD-V Virtualization confirmed active via Host BIOS/UEFI.
* [ ] VMware Workstation Pro 17.x installed and licensed.
* [ ] `OPNsense-24.1-OpenSSL-dvd-amd64.iso` cryptographically verified and locally staged.
* [ ] `ubuntu-26.04-live-server-amd64.iso` locally staged.
* [ ] `Win10_22H2_English_x64.iso` locally staged.
* [ ] `kali-linux-2024.x-installer-amd64.iso` locally staged.
* [ ] `winlogbeat-9.4.1-windows-x86_64.zip` locally staged.
* [ ] `Sysmon.zip` and SwiftOnSecurity XML locally staged.
* [ ] Target host storage possesses >250 GB of contiguous, unallocated SSD capacity.