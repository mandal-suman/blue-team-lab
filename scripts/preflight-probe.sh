#!/usr/bin/env bash
set -euo pipefail

LAB_REPO_DIR="${LAB_REPO_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
LAB_DATA_DIR="${LAB_DATA_DIR:-${HOME}/Documents/Lab}"

echo "=== OS & KERNEL ==="
grep -E '^(PRETTY_NAME|VERSION_CODENAME)=' /etc/os-release
uname -r

echo -e "\n=== CPU TOPOLOGY & VT-x ==="
echo "VT-x/SVM count: $(grep -cE '(vmx|svm)' /proc/cpuinfo)"
lscpu -e=CPU,CORE,SOCKET,NODE,MAXMHZ,MINMHZ

echo -e "\n=== MEMORY BASELINE (MiB) ==="
free -m

echo -e "\n=== NVME FILESYSTEM & SPACE ==="
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT
df -Th "$LAB_REPO_DIR" "$LAB_DATA_DIR"

echo -e "\n=== NETWORK INTERFACES & ROUTES ==="
ip -br link
ip route

echo -e "\n=== SUBNET COLLISION CHECK (10.10.10-50.0/24) ==="
ip route | grep -E '10\.10\.(10|20|30|40|50)\.' || echo "CLEAN: No route collision detected"

echo -e "\n=== APT PACKAGE AVAILABILITY ==="
apt-cache policy qemu-kvm libvirt-daemon-system libvirt-clients virt-manager openvswitch-switch python3-libvirt docker.io | grep -E '^[^ ]|Candidate:'
