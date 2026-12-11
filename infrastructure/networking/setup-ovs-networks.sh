#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

sudo apt-get update
sudo apt-get install -y openvswitch-switch
sudo systemctl enable --now openvswitch-switch

sudo ovs-vsctl --may-exist add-br br-lab
sudo ip link set br-lab up

for net in lab-wan br-mgmt ovs-br-lab; do
  if ! virsh net-info "${net}" >/dev/null 2>&1; then
    virsh net-define "${SCRIPT_DIR}/net-${net}.xml"
  fi
  if [ "$(virsh net-info "${net}" | awk '/Active:/ {print $2}')" != "yes" ]; then
    virsh net-start "${net}"
  fi
  virsh net-autostart "${net}"
done

# Host static routes to lab VLANs via OPNsense MGMT interface
for subnet in 20 30 40 50; do
  sudo ip route replace "10.10.${subnet}.0/24" via 10.10.10.2 dev br-mgmt
done
