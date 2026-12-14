#!/usr/bin/env bash
set -euo pipefail

LAB_REPO_DIR="${LAB_REPO_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
VM_CFG_DIR="${LAB_REPO_DIR}/infrastructure/vm-configs"
BASELINE_FILE="${LAB_REPO_DIR}/ledger/hardware-baselines.yaml"

echo "[1/3] Setting CPU scaling governor to 'performance'..."
for gov in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
  if [ -w "$gov" ] || sudo test -w "$gov"; then
    echo performance | sudo tee "$gov" >/dev/null
  fi
done

echo "[2/3] Detecting P-core vs LP-E core topology and generating cputune templates..."
python3 - "${VM_CFG_DIR}" "${BASELINE_FILE}" << 'PYEOF'
import subprocess, sys, pathlib

vm_cfg_dir = pathlib.Path(sys.argv[1])
baseline_file = pathlib.Path(sys.argv[2])

out = subprocess.check_output(["lscpu", "-e=CPU,MAXMHZ"], text=True).strip().splitlines()[1:]
cpus = []
for line in out:
    parts = line.split()
    cpu_id = int(parts[0])
    max_mhz = float(parts[1].replace(",", ".")) if len(parts) > 1 and parts[1] != "-" else 0.0
    cpus.append((cpu_id, max_mhz))

# Sort by MAXMHZ descending, then CPU ID ascending; top 4 = P-cores, remainder = LP-E cores
cpus_sorted = sorted(cpus, key=lambda x: (-x[1], x[0]))
p_cores = sorted([c[0] for c in cpus_sorted[:4]])
lpe_cores = sorted([c[0] for c in cpus_sorted[4:]])

p_set = ",".join(map(str, p_cores))
lpe_set = ",".join(map(str, lpe_cores))

(vm_cfg_dir / "cputune-pcores.xml").write_text(
    f"<!-- Pin latency-sensitive guests (SOC Server, NSM Sensor) to P-cores -->\n"
    f"<vcpu placement='static' cpuset='{p_set}'>4</vcpu>\n",
    encoding="utf-8",
)

(vm_cfg_dir / "cputune-lpe.xml").write_text(
    f"<!-- Pin light/idle guests (OPNsense, Endpoints, Kali) to LP-E cores -->\n"
    f"<vcpu placement='static' cpuset='{lpe_set}'>2</vcpu>\n",
    encoding="utf-8",
)

mem_total_mb = int(subprocess.check_output(["awk", "/MemTotal:/ {print int($2/1024)}", "/proc/meminfo"], text=True).strip())
mem_avail_mb = int(subprocess.check_output(["awk", "/MemAvailable:/ {print int($2/1024)}", "/proc/meminfo"], text=True).strip())

baseline_file.write_text(
    f"host:\n"
    f"  total_ram_mb: {mem_total_mb}\n"
    f"  idle_mem_available_mb: {mem_avail_mb}\n"
    f"  guest_ram_ceiling_gb: 13\n"
    f"  p_core_cpus: [{p_set}]\n"
    f"  lpe_core_cpus: [{lpe_set}]\n"
    f"stacks: {{}}\n",
    encoding="utf-8",
)
print(f"P-cores: {p_set} | LP-E cores: {lpe_set} | Idle MemAvailable: {mem_avail_mb} MiB")
PYEOF

echo "[3/3] Verifying KVM hardware acceleration..."
sudo kvm-ok || true
