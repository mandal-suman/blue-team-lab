#!/usr/bin/env bash
set -euo pipefail

LAB_DATA_DIR="${LAB_DATA_DIR:-/home/${SUDO_USER:-$USER}/Documents/Lab}"
VM_DIR="${LAB_DATA_DIR}/virtual-machines"
POOL_NAME="soc-lab"
TARGET_USER="${SUDO_USER:-$USER}"

sudo apt-get update
sudo apt-get install -y \
  qemu-system-x86 \
  libvirt-daemon-system \
  libvirt-clients \
  virt-manager \
  virt-top \
  python3-libvirt \
  cpu-checker \
  acl

sudo systemctl enable --now libvirtd
sudo usermod -aG libvirt,kvm "${TARGET_USER}"

mkdir -p "${VM_DIR}"
sudo setfacl -m u:libvirt-qemu:rx "/home/${TARGET_USER}"
sudo setfacl -m u:libvirt-qemu:rx "/home/${TARGET_USER}/Documents"
sudo setfacl -m u:libvirt-qemu:rx "${LAB_DATA_DIR}"
sudo setfacl -R -m u:libvirt-qemu:rwx "${VM_DIR}"
sudo setfacl -d -m u:libvirt-qemu:rwx "${VM_DIR}"

if ! sudo virsh pool-info "${POOL_NAME}" >/dev/null 2>&1; then
  sudo virsh pool-define-as --name "${POOL_NAME}" --type dir --target "${VM_DIR}"
  sudo virsh pool-build "${POOL_NAME}" || true
fi
if [ "$(sudo virsh pool-info "${POOL_NAME}" | awk '/State:/ {print $2}')" != "running" ]; then
  sudo virsh pool-start "${POOL_NAME}"
fi
sudo virsh pool-autostart "${POOL_NAME}"

echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null
sudo kvm-ok
