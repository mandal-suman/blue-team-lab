"""Stage B Evidence Vault manifest helper and offline PCAP replay via nsm01."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_and_replay_pcap(
    pcap_path: Path,
    lab_data_dir: Path,
    nsm_host: str = "10.10.20.11",
    nsm_user: str = "nsmadmin",
    interface: str = "span0",
    mbps: float = 10.0,
) -> dict[str, Any]:
    if not pcap_path.is_file():
        raise FileNotFoundError(f"PCAP file not found: {pcap_path}")

    digest = sha256_file(pcap_path)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    vault_dir = lab_data_dir / "evidence" / f"{ts}-{pcap_path.stem}"
    vault_dir.mkdir(parents=True, exist_ok=True)

    archived_pcap = vault_dir / pcap_path.name
    if pcap_path.resolve() != archived_pcap.resolve():
        shutil.copy2(pcap_path, archived_pcap)

    remote_path = f"/var/lab-evidence/{pcap_path.name}"
    subprocess.run(
        ["scp", "-q", str(archived_pcap), f"{nsm_user}@{nsm_host}:{remote_path}"],
        check=True,
    )
    replay_out = subprocess.run(
        [
            "ssh", f"{nsm_user}@{nsm_host}",
            f"sudo tcpreplay -i {interface} --mbps={mbps} {remote_path}",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    manifest = {
        "replayed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pcap_filename": pcap_path.name,
        "sha256": digest,
        "vault_path": str(archived_pcap),
        "nsm_target": f"{nsm_user}@{nsm_host}:{interface}",
        "mbps": mbps,
    }
    (vault_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"manifest": manifest, "tcpreplay_output": replay_out}
