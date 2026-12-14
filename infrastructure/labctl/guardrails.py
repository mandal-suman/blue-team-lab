"""Host memory preflight gates, 13 GB ceiling, and Stage A/B/C mutual exclusion."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class HostMemInfo:
    mem_total_mb: int
    mem_available_mb: int
    swap_total_mb: int
    swap_free_mb: int

    @property
    def swap_used_mb(self) -> int:
        return max(0, self.swap_total_mb - self.swap_free_mb)


def read_host_meminfo() -> HostMemInfo:
    raw: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            key = parts[0].rstrip(":")
            if key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                raw[key] = int(parts[1]) // 1024
    return HostMemInfo(
        mem_total_mb=raw.get("MemTotal", 0),
        mem_available_mb=raw.get("MemAvailable", 0),
        swap_total_mb=raw.get("SwapTotal", 0),
        swap_free_mb=raw.get("SwapFree", 0),
    )


def find_conflicting_vms(
    target_profile: dict[str, Any],
    all_profiles: dict[str, dict[str, Any]],
    running_vms: set[str],
) -> list[tuple[str, str]]:
    """Return list of (vm_name, conflicting_stage) currently running in mutually exclusive stages."""
    target_vms = {v["name"] for v in target_profile.get("vms", [])}
    excluded_stages = set(target_profile.get("mutually_exclusive_with", []))
    if not excluded_stages:
        return []

    conflicts: dict[str, str] = {}
    for prof in all_profiles.values():
        stage = prof.get("stage")
        if stage in excluded_stages:
            for vm in prof.get("vms", []):
                name = vm["name"]
                if name in running_vms and name not in target_vms:
                    conflicts[name] = str(stage)
    return sorted(conflicts.items())


def evaluate_preflight(
    target_profile: dict[str, Any],
    running_domains: dict[str, dict[str, Any]],
    hardware: dict[str, Any],
    vms_to_stop: set[str],
    strict_mem: bool = False,
    mem: HostMemInfo | None = None,
) -> dict[str, Any]:
    """Validate 13 GB guest ceiling and host MemAvailable preflight floor."""
    mem = mem or read_host_meminfo()
    ceiling_gb = float(hardware.get("host", {}).get("guest_ram_ceiling_gb", 13))
    min_available_mb = int(target_profile.get("min_host_available_mb", 4096))
    min_reserve_mb = int(target_profile.get("min_host_reserve_mb", 2048))

    target_vms = [v for v in target_profile.get("vms", []) if not v.get("planned", False)]
    target_names = {v["name"] for v in target_vms}

    retained_gb = sum(
        info["ram_gb"]
        for name, info in running_domains.items()
        if info["state"] == "running" and name not in vms_to_stop
    )
    reclaimed_mb = int(
        sum(
            info["ram_gb"] * 1024
            for name, info in running_domains.items()
            if info["state"] == "running" and name in vms_to_stop
        )
    )

    new_vms = [
        v for v in target_vms
        if running_domains.get(v["name"], {}).get("state") != "running"
    ]
    new_guest_gb = sum(float(v["ram_gb"]) for v in new_vms)
    projected_guest_gb = retained_gb + new_guest_gb

    effective_available_mb = mem.mem_available_mb + reclaimed_mb
    required_new_mb = int(new_guest_gb * 1024)
    projected_headroom_mb = effective_available_mb - required_new_mb

    errors: list[str] = []
    warnings: list[str] = []

    if projected_guest_gb > ceiling_gb:
        errors.append(
            f"Guest RAM ceiling exceeded: projected {projected_guest_gb:.1f} GB > "
            f"{ceiling_gb:.1f} GB hard limit."
        )

    if new_vms and effective_available_mb < min_available_mb:
        errors.append(
            f"Host MemAvailable floor failed: effective available={effective_available_mb} MiB "
            f"< {min_available_mb} MiB minimum required before booting {target_profile['name']}."
        )

    if new_vms and projected_headroom_mb < min_reserve_mb:
        msg = (
            f"Nominal guest RAM ({required_new_mb} MiB) + {min_reserve_mb} MiB reserve exceeds "
            f"current MemAvailable ({effective_available_mb} MiB); KVM demand-paging/swap may be used."
        )
        if strict_mem:
            errors.append(f"[--strict-mem] {msg}")
        else:
            warnings.append(msg)

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "ceiling_gb": ceiling_gb,
        "projected_guest_gb": projected_guest_gb,
        "mem_available_mb": mem.mem_available_mb,
        "min_available_mb": min_available_mb,
        "projected_headroom_mb": projected_headroom_mb,
        "min_reserve_mb": min_reserve_mb,
        "new_vms": [v["name"] for v in new_vms],
        "target_names": sorted(target_names),
    }
