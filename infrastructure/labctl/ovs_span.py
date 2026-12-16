"""Open vSwitch SPAN mirror management using dynamic libvirt XML NIC resolution."""

from __future__ import annotations

import subprocess
from typing import Any

from .libvirt_ops import LibvirtManager


def _resolve_nic_dev(mgr: LibvirtManager, vm_name: str, expected_dev: str) -> str:
    nics = mgr.get_nic_targets(vm_name)
    for nic in nics:
        if nic["dev"] == expected_dev:
            return nic["dev"]
    available = [n["dev"] for n in nics]
    raise RuntimeError(
        f"Expected NIC target '{expected_dev}' not found on {vm_name} (found: {available})"
    )


def enable_span(
    mgr: LibvirtManager,
    bridge: str = "br-lab",
    source_vm: str = "opnsense01",
    source_nic: str = "opn-lan0",
    target_vm: str = "nsm01",
    target_nic: str = "nsm-span0",
    mirror_name: str = "lab-span",
) -> dict[str, str]:
    src_dev = _resolve_nic_dev(mgr, source_vm, source_nic)
    dst_dev = _resolve_nic_dev(mgr, target_vm, target_nic)

    # Clear existing mirrors first for idempotency
    subprocess.run(
        ["sudo", "ovs-vsctl", "clear", "Bridge", bridge, "mirrors"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    subprocess.run(
        [
            "sudo", "ovs-vsctl",
            "--", f"--id=@src", "get", "Port", src_dev,
            "--", f"--id=@dst", "get", "Port", dst_dev,
            "--", "--id=@m", "create", "Mirror",
            f"name={mirror_name}",
            "select-src-port=@src",
            "select-dst-port=@src",
            "output-port=@dst",
            "--", "set", "Bridge", bridge, "mirrors=@m",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    return {
        "bridge": bridge,
        "mirror": mirror_name,
        "source": f"{source_vm}:{src_dev}",
        "target": f"{target_vm}:{dst_dev}",
    }


def disable_span(bridge: str = "br-lab") -> None:
    subprocess.run(
        ["sudo", "ovs-vsctl", "clear", "Bridge", bridge, "mirrors"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )


def span_status(bridge: str = "br-lab") -> dict[str, Any]:
    mirrors = subprocess.run(
        ["sudo", "ovs-vsctl", "list", "Mirror"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    ports = subprocess.run(
        ["sudo", "ovs-vsctl", "list-ports", bridge],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip().splitlines()
    return {
        "bridge": bridge,
        "ports": ports,
        "mirrors_raw": mirrors or "(no active mirrors)",
    }
