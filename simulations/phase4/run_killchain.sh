#!/usr/bin/env bash
set -euo pipefail

ATK_HOST="reduser@10.10.50.10"
TARGET_IP="10.10.30.10"
EP_HOST="labuser@10.10.30.10"
SIEM_HOST="socadmin@10.10.20.10"

echo "[1/4] T1046 - Network Service Discovery (nmap connect scan from atk-01)"
ssh -o StrictHostKeyChecking=no "${ATK_HOST}" \
  "nmap -Pn -sT -p 21,22,80,443,445 --max-retries 1 --host-timeout 10s ${TARGET_IP} >/dev/null 2>&1 || true"

echo "[2/4] T1110 - Brute Force (invalid SSH auth attempts from atk-01)"
ssh -o StrictHostKeyChecking=no "${ATK_HOST}" \
  "for u in admin root oracle deploy testuser; do
     ssh -o BatchMode=yes -o ConnectTimeout=2 -o StrictHostKeyChecking=no \${u}@${TARGET_IP} exit 2>/dev/null || true
   done"

echo "[3/4] T1059.004 - Suspicious Recon Binary Execution on ep-linux01"
ssh -o StrictHostKeyChecking=no "${EP_HOST}" \
  "curl -s --version >/dev/null && nc.openbsd -h >/dev/null 2>&1 || true"

echo "[4/4] T1003.008 - OS Credential Dumping (/etc/shadow read on ep-linux01)"
ssh -o StrictHostKeyChecking=no "${EP_HOST}" \
  "sudo head -n 1 /etc/shadow >/dev/null"

echo "[*] Waiting 5s for Wazuh analysisd pipeline..."
sleep 5

echo "[*] Correlated alerts in alerts.json:"
ssh -o StrictHostKeyChecking=no "${SIEM_HOST}" \
  "sudo tail -n 1000 /var/ossec/logs/alerts/alerts.json | jq -Rc 'fromjson? | select((.rule.id | tonumber) >= 100100 or (.rule.groups != null and (.rule.groups | index(\"authentication_failed\") or index(\"invalid_login\")))) | {timestamp, agent: .agent.name, rule_id: .rule.id, level: .rule.level, mitre: .rule.mitre.id, desc: .rule.description, srcip: .data.srcip, dstport: .data.dstport}'"
