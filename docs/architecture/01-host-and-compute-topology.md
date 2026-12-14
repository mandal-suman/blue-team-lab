# 01 — Host, Compute & Storage Topology

This diagram reflects the **verified physical host** and **active Phase 0–4 virtual machines**, including CPU core pinning and the split repository/runtime storage layout.

```mermaid
flowchart TB
    subgraph HOST["Bare-Metal Host: Lenovo Yoga Slim 7 (Ubuntu 26.04 LTS / KVM-QEMU-libvirt)"]
        direction TB

        subgraph CPU["Intel Core Ultra 5 226V (8 Physical Cores, No SMT)"]
            direction LR
            PCORES["P-Cores: CPUs 0, 1, 2, 3 (4.5 GHz)\nTemplate: cputune-pcores.xml"]
            LPECORES["LP-E Cores: CPUs 4, 5, 6, 7 (3.5 GHz)\nTemplate: cputune-lpe.xml"]
        end

        subgraph VMS["Active KVM / QEMU Guests (host-passthrough)"]
            direction LR
            SIEM["soc-siem01 (VLAN 20)\nUbuntu 24.04 CloudImg\n4 vCPU (0-3) | 6 GB RAM | 60 GB qcow2\nWazuh 4.14 All-in-One (2 GB JVM Heap)"]
            EP["ep-linux01 (VLAN 30)\nUbuntu 24.04 CloudImg\n2 vCPU (0-3 -> Target 4-7) | 2 GB RAM | 20 GB qcow2\nWazuh Agent 001 + auditd + journald"]
            OPN["opnsense01 (Router/FW)\nOPNsense 26.7 amd64 UFS\n2 vCPU (4-7) | 2 GB RAM | UTC\nKea DHCP + Unbound DNS + NTP"]
            ATK["atk-01 (VLAN 50)\nUbuntu 24.04 CloudImg\n2 vCPU (4-7) | 2 GB RAM | 20 GB qcow2\nnmap, netcat-openbsd, curl, python3"]
        end

        subgraph STORAGE["1 TB PCIe NVMe SSD (/dev/nvme0n1p3, ext4)"]
            direction LR
            REPO["LAB_REPO_DIR (Git Tracked)\n/home/suman/Documents/Projects/blue-team-lab\nIaC, Detections, Simulations, Docs, Ledger"]
            DATA["LAB_DATA_DIR (Runtime & Artifacts)\n/home/suman/Documents/Lab\nBase Cloud Images, ISOs, Evidence Vault"]
            LIBVIRT["libvirt Default Pool\n/var/lib/libvirt/images/\nActive VM qcow2 Overlays"]
        end
    end

    PCORES --> SIEM
    PCORES -. "Planned move to LP-E 4-7" .-> EP
    LPECORES --> OPN
    LPECORES --> ATK

    SIEM --- LIBVIRT
    EP --- LIBVIRT
    OPN --- LIBVIRT
    ATK --- LIBVIRT
    DATA -. "Backing cloudimg / ISOs" .-> LIBVIRT
    REPO -. "Makefile & Provisioning Specs" .-> VMS
```

## Active VM Inventory (Verified State)

| VM Name | Role | OS Image | vCPU / Pinning | RAM | Disk | Static IP (VLAN) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `opnsense01` | Perimeter Firewall / Router | OPNsense 26.7 (UFS) | 2 vCPU (`4-7`) | 2 GB | UFS | `.10.2` (MGMT), `.20/.30/.40/.50.1` |
| `soc-siem01` | SIEM Manager / Indexer / Dashboard | Ubuntu 24.04 CloudImg | 4 vCPU (`0-3`) | 6 GB | 60 GB | `10.10.20.10/24` (VLAN 20) |
| `ep-linux01` | Monitored Linux Endpoint | Ubuntu 24.04 CloudImg | 2 vCPU (`0-3`)* | 2 GB | 20 GB | `10.10.30.10/24` (VLAN 30) |
| `atk-01` | Adversary Emulation Node | Ubuntu 24.04 CloudImg | 2 vCPU (`4-7`) | 2 GB | 20 GB | `10.10.50.10/24` (VLAN 50) |

\* `ep-linux01` is currently pinned to `0-3` in `infrastructure/vm-configs/ep-linux01-baseline.yaml`; moving it to LP-E cores `4-7` aligns it with the P-core reservation for SIEM/NSM workloads.
