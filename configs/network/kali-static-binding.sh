#!/usr/bin/env bash

# ============================================================================
# kali-static-binding.sh

# Purpose:
# Configure a persistent static network profile for the Kali Linux Attackbox
# in the Attack Plane (192.168.60.0/24).

# Target Architecture:
# OPNsense Gateway : 192.168.60.1
# Kali Attackbox   : 192.168.60.20

# Usage:
# chmod +x kali-static-binding.sh
# sudo ./kali-static-binding.sh
# ============================================================================

set -euo pipefail

PROFILE_NAME="AttackPlane"
IP_ADDRESS="192.168.60.20/24"
GATEWAY="192.168.60.1"
DNS_SERVERS="192.168.60.1,8.8.8.8"

echo "[+] Detecting primary network interface..."

INTERFACE=$(ip -o link show 
| awk -F': ' '{print $2}' 
| grep -Ev '^(lo|docker|virbr|br-|veth)' 
| head -n1)

if [[ -z "${INTERFACE}" ]]; then
echo "[!] Unable to identify a network interface."
exit 1
fi

echo "[+] Interface detected: ${INTERFACE}"

echo "[+] Removing conflicting NetworkManager profiles..."

nmcli -t -f NAME connection show | while read -r profile; do
if [[ "${profile}" != "${PROFILE_NAME}" ]]; then
nmcli connection delete "${profile}" >/dev/null 2>&1 || true
fi
done

if nmcli connection show "${PROFILE_NAME}" >/dev/null 2>&1; then

```
echo "[+] Existing profile found. Updating configuration..."

nmcli connection modify "${PROFILE_NAME}" \
    connection.interface-name "${INTERFACE}" \
    ipv4.method manual \
    ipv4.addresses "${IP_ADDRESS}" \
    ipv4.gateway "${GATEWAY}" \
    ipv4.dns "${DNS_SERVERS}" \
    ipv6.method ignore \
    connection.autoconnect yes
```

else

```
echo "[+] Creating AttackPlane profile..."

nmcli connection add \
    con-name "${PROFILE_NAME}" \
    ifname "${INTERFACE}" \
    type ethernet \
    ipv4.method manual \
    ipv4.addresses "${IP_ADDRESS}" \
    ipv4.gateway "${GATEWAY}" \
    ipv4.dns "${DNS_SERVERS}" \
    ipv6.method ignore \
    connection.autoconnect yes
```

fi

echo "[+] Restarting connection..."

nmcli connection down "${PROFILE_NAME}" >/dev/null 2>&1 || true
nmcli connection up "${PROFILE_NAME}"

sleep 3

echo
echo "=============================="
echo " Attack Plane Configuration"
echo "=============================="
echo

ip addr show "${INTERFACE}"
echo
ip route
echo

echo "[+] Connectivity Validation"

ping -c 4 "${GATEWAY}"

echo
echo "[+] Static binding successfully configured."
echo "[+] Profile      : ${PROFILE_NAME}"
echo "[+] Interface    : ${INTERFACE}"
echo "[+] IP Address   : ${IP_ADDRESS}"
echo "[+] Gateway      : ${GATEWAY}"
echo
