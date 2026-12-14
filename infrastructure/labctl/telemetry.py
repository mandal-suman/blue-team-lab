"""Record measured_memory_gb stack telemetry into ledger/hardware-baselines.yaml."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .config import REPO_ROOT
from .guardrails import read_host_meminfo


def record_stack_telemetry(
    profile: dict[str, Any],
    domains: dict[str, dict[str, Any]],
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    path = repo_root / "ledger" / "hardware-baselines.yaml"
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    stacks = data.setdefault("stacks", {})
    mem = read_host_meminfo()

    profile_vms = [v["name"] for v in profile.get("vms", []) if not v.get("planned", False)]
    running_in_profile = [
        domains[n] for n in profile_vms if n in domains and domains[n]["state"] == "running"
    ]
    allocated_gb = round(sum(d["ram_gb"] for d in running_in_profile), 2)
    measured_rss_gb = round(sum(d["rss_mb"] for d in running_in_profile) / 1024.0, 2)

    entry = {
        "stage": profile.get("stage", "UNKNOWN"),
        "measured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "running_vms": [d["name"] for d in running_in_profile],
        "allocated_guest_gb": allocated_gb,
        "measured_memory_gb": measured_rss_gb,
        "host_mem_available_mb": mem.mem_available_mb,
        "host_swap_used_mb": mem.swap_used_mb,
    }
    stacks[profile["name"]] = entry

    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, sort_keys=False)
    return entry
