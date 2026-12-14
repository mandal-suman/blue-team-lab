"""Libvirt domain lifecycle, dynamic NIC target resolution, CPU pinning, and hybrid reset."""

from __future__ import annotations

import os
import socket
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import libvirt

STATE_MAP = {
    libvirt.VIR_DOMAIN_NOSTATE: "nostate",
    libvirt.VIR_DOMAIN_RUNNING: "running",
    libvirt.VIR_DOMAIN_BLOCKED: "blocked",
    libvirt.VIR_DOMAIN_PAUSED: "paused",
    libvirt.VIR_DOMAIN_SHUTDOWN: "shutting down",
    libvirt.VIR_DOMAIN_SHUTOFF: "shut off",
    libvirt.VIR_DOMAIN_CRASHED: "crashed",
    libvirt.VIR_DOMAIN_PMSUSPENDED: "suspended",
}


class LibvirtManager:
    def __init__(self, uri: str = "qemu:///system") -> None:
        self.uri = uri
        self._conn: libvirt.virConnect | None = None

    def __enter__(self) -> "LibvirtManager":
        self._conn = libvirt.open(self.uri)
        if self._conn is None:
            raise RuntimeError(f"Failed to connect to libvirt at {self.uri}")
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    @property
    def conn(self) -> libvirt.virConnect:
        if self._conn is None:
            raise RuntimeError("LibvirtManager is not connected")
        return self._conn

    def list_domains(self) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for dom in self.conn.listAllDomains(0):
            name = dom.name()
            state_code, _ = dom.state()
            info = dom.info()  # [state, maxMemKiB, memKiB, nrVirtCpu, cpuTime]
            ram_gb = round(info[1] / (1024 * 1024), 2)
            nics = self._extract_nics(dom, state_code == libvirt.VIR_DOMAIN_RUNNING)
            rss_mb = 0.0
            if state_code == libvirt.VIR_DOMAIN_RUNNING:
                try:
                    stats = dom.memoryStats()
                    rss_mb = round(stats.get("rss", 0) / 1024.0, 1)
                except libvirt.libvirtError:
                    rss_mb = 0.0
            result[name] = {
                "name": name,
                "state": STATE_MAP.get(state_code, f"unknown({state_code})"),
                "ram_gb": ram_gb,
                "vcpus": info[3],
                "nics": nics,
                "rss_mb": rss_mb,
            }
        return result

    @staticmethod
    def _extract_nics(dom: libvirt.virDomain, is_running: bool) -> list[dict[str, str]]:
        flags = 0 if is_running else libvirt.VIR_DOMAIN_XML_INACTIVE
        xml_str = dom.XMLDesc(flags)
        root = ET.fromstring(xml_str)
        nics: list[dict[str, str]] = []
        for iface in root.findall("./devices/interface"):
            target = iface.find("target")
            source = iface.find("source")
            mac = iface.find("mac")
            nics.append(
                {
                    "dev": target.get("dev", "<unpinned>") if target is not None else "<unpinned>",
                    "source": (
                        source.get("network") or source.get("bridge") or "-"
                        if source is not None
                        else "-"
                    ),
                    "portgroup": source.get("portgroup", "-") if source is not None else "-",
                    "mac": mac.get("address", "-") if mac is not None else "-",
                }
            )
        return nics

    def get_nic_targets(self, vm_name: str) -> list[dict[str, str]]:
        dom = self.conn.lookupByName(vm_name)
        state_code, _ = dom.state()
        return self._extract_nics(dom, state_code == libvirt.VIR_DOMAIN_RUNNING)

    def enforce_cputune(self, vm_name: str, cpu_tier: str, hardware: dict[str, Any]) -> str:
        host_cfg = hardware.get("host", {})
        cpus = (
            host_cfg.get("p_core_cpus", [0, 1, 2, 3])
            if cpu_tier == "pcore"
            else host_cfg.get("lpe_core_cpus", [4, 5, 6, 7])
        )
        cpulist = f"{min(cpus)}-{max(cpus)}"
        dom = self.conn.lookupByName(vm_name)
        state_code, _ = dom.state()
        vcpus = dom.info()[3]
        for idx in range(vcpus):
            subprocess.run(
                ["virsh", "--connect", self.uri, "vcpupin", vm_name, "--vcpu", str(idx), cpulist, "--config"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            if state_code == libvirt.VIR_DOMAIN_RUNNING:
                subprocess.run(
                    ["virsh", "--connect", self.uri, "vcpupin", vm_name, "--vcpu", str(idx), cpulist, "--live"],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
        return cpulist

    def start_domain(self, vm_name: str, ready_check: dict[str, Any] | None = None, skip_ready: bool = False) -> None:
        dom = self.conn.lookupByName(vm_name)
        state_code, _ = dom.state()
        if state_code != libvirt.VIR_DOMAIN_RUNNING:
            dom.create()
        if ready_check and not skip_ready:
            host = str(ready_check["host"])
            port = int(ready_check["port"])
            timeout_sec = int(ready_check.get("timeout_sec", 90))
            deadline = time.monotonic() + timeout_sec
            while time.monotonic() < deadline:
                try:
                    with socket.create_connection((host, port), timeout=2):
                        return
                except OSError:
                    time.sleep(2)
            raise TimeoutError(f"{vm_name} did not become reachable at {host}:{port} within {timeout_sec}s")

    def shutdown_domain(self, vm_name: str, timeout_sec: int = 45, force: bool = False) -> str:
        dom = self.conn.lookupByName(vm_name)
        state_code, _ = dom.state()
        if state_code == libvirt.VIR_DOMAIN_SHUTOFF:
            return "already shut off"
        dom.shutdown()
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            code, _ = dom.state()
            if code == libvirt.VIR_DOMAIN_SHUTOFF:
                return "shut off cleanly"
            time.sleep(2)
        if force:
            dom.destroy()
            return "force-destroyed after timeout"
        raise TimeoutError(f"{vm_name} did not shut down within {timeout_sec}s (re-run with --force)")

    def reset_domain(self, vm_spec: dict[str, Any], stop_if_running: bool = False) -> str:
        vm_name = vm_spec["name"]
        dom = self.conn.lookupByName(vm_name)
        state_code, _ = dom.state()
        if state_code != libvirt.VIR_DOMAIN_SHUTOFF:
            if not stop_if_running:
                raise RuntimeError(f"{vm_name} is currently running; shut it down first or pass --stop.")
            self.shutdown_domain(vm_name, force=False)

        mode = vm_spec.get("reset_mode")
        if mode == "snapshot":
            snap = vm_spec.get("snapshot_name")
            if not snap:
                raise ValueError(f"{vm_name} has reset_mode=snapshot but no snapshot_name configured.")
            subprocess.run(
                ["virsh", "--connect", self.uri, "snapshot-revert", vm_name, snap],
                check=True,
                text=True,
            )
            return f"reverted offline snapshot '{snap}'"

        if mode == "overlay":
            base_image = Path(vm_spec["base_image"])
            overlay_path = Path(vm_spec["overlay_path"])
            if not base_image.is_file():
                raise FileNotFoundError(f"Immutable golden base missing: {base_image}")
            need_sudo = not os.access(overlay_path.parent, os.W_OK)
            prefix = ["sudo"] if need_sudo else []
            subprocess.run(prefix + ["rm", "-f", str(overlay_path)], check=True)
            subprocess.run(
                prefix + [
                    "qemu-img", "create", "-f", "qcow2", "-F", "qcow2",
                    "-b", str(base_image), str(overlay_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            subprocess.run(prefix + ["chown", "libvirt-qemu:kvm", str(overlay_path)], check=True)
            return f"recreated clean ADR-14 overlay from {base_image.name}"

        raise ValueError(f"Unsupported reset_mode '{mode}' for {vm_name}")
