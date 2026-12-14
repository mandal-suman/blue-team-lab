"""Environment, hardware baseline, and YAML profile loader."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
VAR_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def _expand_vars(value: str, env: dict[str, str], max_depth: int = 5) -> str:
    result = value
    for _ in range(max_depth):
        updated = VAR_PATTERN.sub(lambda m: env.get(m.group(1), m.group(0)), result)
        if updated == result:
            break
        result = updated
    return os.path.expanduser(result)


def load_env(repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Load effective environment from .env.example < .env < process env."""
    merged: dict[str, str] = {"HOME": str(Path.home())}
    merged.update(_parse_env_file(repo_root / ".env.example"))
    merged.update(_parse_env_file(repo_root / ".env"))
    merged.update(os.environ)
    merged.setdefault("LAB_REPO_DIR", str(repo_root))
    merged.setdefault("LAB_DATA_DIR", str(Path.home() / "Documents" / "Lab"))
    merged.setdefault("BASE_IMAGE_DIR", "${LAB_DATA_DIR}/virtual-machines/linux/base")
    merged.setdefault("OVERLAY_DIR", "/var/lib/libvirt/images")
    merged.setdefault("LIBVIRT_URI", "qemu:///system")

    resolved: dict[str, str] = {}
    for k, v in merged.items():
        resolved[k] = _expand_vars(v, merged)
    # Second pass for chained variables like BASE_IMAGE_DIR -> LAB_DATA_DIR -> HOME
    for k, v in list(resolved.items()):
        resolved[k] = _expand_vars(v, resolved)
    return resolved


def load_hardware_baseline(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    path = repo_root / "ledger" / "hardware-baselines.yaml"
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _expand_profile_paths(obj: Any, env: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return _expand_vars(obj, env)
    if isinstance(obj, list):
        return [_expand_profile_paths(item, env) for item in obj]
    if isinstance(obj, dict):
        return {k: _expand_profile_paths(v, env) for k, v in obj.items()}
    return obj


def load_profiles(env: dict[str, str], repo_root: Path = REPO_ROOT) -> dict[str, dict[str, Any]]:
    profiles_dir = repo_root / "infrastructure" / "profiles"
    profiles: dict[str, dict[str, Any]] = {}
    for path in sorted(profiles_dir.glob("*.yaml")):
        with path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        if not raw or "name" not in raw:
            continue
        profile = _expand_profile_paths(raw, env)
        profile["_source_file"] = str(path.relative_to(repo_root))
        profiles[profile["name"]] = profile
    return profiles


def find_vm_spec(vm_name: str, profiles: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    for profile in profiles.values():
        for vm in profile.get("vms", []):
            if vm["name"] == vm_name:
                return vm
    return None
