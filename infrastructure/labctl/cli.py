"""CLI entrypoint for labctl."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .config import find_vm_spec, load_env, load_hardware_baseline, load_profiles
from .evidence import stage_and_replay_pcap
from .guardrails import evaluate_preflight, find_conflicting_vms, read_host_meminfo
from .libvirt_ops import LibvirtManager
from .ovs_span import disable_span, enable_span, span_status
from .telemetry import record_stack_telemetry


def cmd_profiles(profiles: dict[str, dict[str, Any]]) -> int:
    print(f"{'PROFILE':<18} {'STAGE':<6} {'BUDGET':<8} {'VMS':<42} {'DESCRIPTION'}")
    for name, prof in profiles.items():
        vm_list = ", ".join(
            f"{v['name']}*" if v.get("planned") else v["name"]
            for v in prof.get("vms", [])
        )
        print(
            f"{name:<18} {str(prof.get('stage', '-')):<6} "
            f"{str(prof.get('ram_budget_gb', 0)) + ' GB':<8} {vm_list:<42} {prof.get('description', '')}"
        )
    print("\n* planned (provisioned in later phases)")
    return 0


def cmd_status(uri: str, profiles: dict[str, dict[str, Any]], hardware: dict[str, Any]) -> int:
    mem = read_host_meminfo()
    ceiling = hardware.get("host", {}).get("guest_ram_ceiling_gb", 13)
    with LibvirtManager(uri) as mgr:
        domains = mgr.list_domains()

    running_gb = sum(d["ram_gb"] for d in domains.values() if d["state"] == "running")
    running_rss_gb = sum(d["rss_mb"] for d in domains.values() if d["state"] == "running") / 1024.0
    print(
        f"Host Memory: {mem.mem_available_mb} MiB available / {mem.mem_total_mb} MiB total "
        f"(Swap used: {mem.swap_used_mb} MiB)"
    )
    print(
        f"Guest RAM:   {running_gb:.1f} GB allocated / {ceiling} GB ceiling "
        f"(Measured RSS: {running_rss_gb:.2f} GB)\n"
    )
    print(f"{'VM':<14} {'STATE':<11} {'RAM':<7} {'RSS':<9} {'RESET':<10} {'NIC TARGETS'}")
    for name in sorted(domains):
        d = domains[name]
        spec = find_vm_spec(name, profiles) or {}
        reset_mode = spec.get("reset_mode", "-")
        nics = ", ".join(n["dev"] for n in d["nics"])
        rss_str = f"{d['rss_mb']:.0f} MiB" if d["state"] == "running" else "-"
        ram_str = f"{d['ram_gb']:.0f} GB"
        print(
            f"{name:<14} {d['state']:<11} {ram_str:<7} "
            f"{rss_str:<9} {reset_mode:<10} {nics}"
        )
    return 0


def cmd_nics(uri: str, vm_name: str | None) -> int:
    with LibvirtManager(uri) as mgr:
        domains = mgr.list_domains()
        targets = [vm_name] if vm_name else sorted(domains)
        print(f"{'VM':<14} {'TARGET DEV':<14} {'NETWORK':<14} {'PORTGROUP':<12} {'MAC'}")
        for name in targets:
            if name not in domains:
                print(f"Error: domain '{name}' not found.", file=sys.stderr)
                return 1
            for nic in mgr.get_nic_targets(name):
                print(
                    f"{name:<14} {nic['dev']:<14} {nic['source']:<14} "
                    f"{nic['portgroup']:<12} {nic['mac']}"
                )
    return 0


def cmd_up(
    uri: str,
    profile_name: str,
    profiles: dict[str, dict[str, Any]],
    hardware: dict[str, Any],
    dry_run: bool,
    switch: bool,
    skip_ready: bool,
    strict_mem: bool,
) -> int:
    if profile_name not in profiles:
        print(f"Error: unknown profile '{profile_name}'.", file=sys.stderr)
        return 1
    profile = profiles[profile_name]

    with LibvirtManager(uri) as mgr:
        domains = mgr.list_domains()
        running_names = {n for n, d in domains.items() if d["state"] == "running"}
        conflicts = find_conflicting_vms(profile, profiles, running_names)

        if conflicts and not switch:
            conflict_desc = ", ".join(f"{vm} (Stage {st})" for vm, st in conflicts)
            print(
                f"Blocked by Stage {profile.get('stage')} mutual exclusion: {conflict_desc} running. "
                "Re-run with --switch to gracefully stop conflicting VMs first.",
                file=sys.stderr,
            )
            return 2

        vms_to_stop = {vm for vm, _ in conflicts}
        preflight = evaluate_preflight(
            profile, domains, hardware, vms_to_stop, strict_mem=strict_mem
        )
        print(
            f"Preflight [{profile_name}]: projected_guest={preflight['projected_guest_gb']:.1f}GB/"
            f"{preflight['ceiling_gb']:.0f}GB, host_avail={preflight['mem_available_mb']}MiB "
            f"(floor {preflight['min_available_mb']}MiB)"
        )
        for warn in preflight["warnings"]:
            print(f"WARN: {warn}")
        if not preflight["ok"]:
            for err in preflight["errors"]:
                print(f"ERROR: {err}", file=sys.stderr)
            return 3

        ordered_vms = sorted(profile.get("vms", []), key=lambda v: v.get("startup_order", 99))
        active_vms = [v for v in ordered_vms if not v.get("planned", False)]
        planned_vms = [v for v in ordered_vms if v.get("planned", False)]
        planned_containers = [c for c in profile.get("host_containers", []) if c.get("planned", False)]
        span_cfg = profile.get("ovs_span", {})

        if dry_run:
            if vms_to_stop:
                print(f"[dry-run] Would stop conflicting VMs: {sorted(vms_to_stop)}")
            for vm in active_vms:
                print(
                    f"[dry-run] Would pin {vm['name']} ({vm['cpu_tier']}) and boot "
                    f"(order={vm.get('startup_order')}, ram={vm['ram_gb']}GB)"
                )
            if span_cfg.get("enabled"):
                print(
                    f"[dry-run] Would enable OVS SPAN on {span_cfg.get('bridge', 'br-lab')}: "
                    f"{span_cfg.get('source_vm')}:{span_cfg.get('source_nic')} -> "
                    f"{span_cfg.get('target_vm')}:{span_cfg.get('target_nic')}"
                )
            for vm in planned_vms:
                print(f"[dry-run] Skipping planned VM: {vm['name']}")
            for ctr in planned_containers:
                print(f"[dry-run] Skipping planned ADR-22 container: {ctr['name']} ({ctr.get('vlan_ip')})")
            return 0

        for vm_name in sorted(vms_to_stop):
            print(f"Stopping conflicting VM {vm_name}...")
            print(f"  {vm_name}: {mgr.shutdown_domain(vm_name)}")

        for vm in active_vms:
            name = vm["name"]
            if name not in domains:
                print(f"ERROR: VM '{name}' is not defined in libvirt.", file=sys.stderr)
                return 4
            cpulist = mgr.enforce_cputune(name, vm.get("cpu_tier", "lpe"), hardware)
            print(f"Starting {name} (order={vm.get('startup_order')}, cpus={cpulist})...")
            mgr.start_domain(name, ready_check=vm.get("ready_check"), skip_ready=skip_ready)
            print(f"  {name}: ready")

        if span_cfg.get("enabled"):
            span_res = enable_span(
                mgr,
                bridge=span_cfg.get("bridge", "br-lab"),
                source_vm=span_cfg.get("source_vm", "opnsense01"),
                source_nic=span_cfg.get("source_nic", "opn-lan0"),
                target_vm=span_cfg.get("target_vm", "nsm01"),
                target_nic=span_cfg.get("target_nic", "nsm-span0"),
            )
            print(
                f"OVS SPAN enabled on {span_res['bridge']}: "
                f"{span_res['source']} -> {span_res['target']}"
            )

        if planned_vms:
            print(f"Note: skipped planned VMs not yet provisioned: {[v['name'] for v in planned_vms]}")
        if planned_containers:
            print(
                f"Note: skipped planned ADR-22 containers on soc-host0: "
                f"{[c['name'] for c in planned_containers]}"
            )

        updated = mgr.list_domains()
        entry = record_stack_telemetry(profile, updated)
        print(
            f"Telemetry recorded in ledger/hardware-baselines.yaml: "
            f"measured_memory_gb={entry['measured_memory_gb']} GB "
            f"(host_mem_available_mb={entry['host_mem_available_mb']} MiB)"
        )
    return 0


def cmd_down(
    uri: str,
    profile_name: str | None,
    all_vms: bool,
    profiles: dict[str, dict[str, Any]],
    force: bool,
) -> int:
    with LibvirtManager(uri) as mgr:
        domains = mgr.list_domains()
        if all_vms:
            ordered = sorted(domains.keys(), key=lambda n: (n == "opnsense01", n))
        else:
            if not profile_name or profile_name not in profiles:
                print("Error: specify a valid profile name or --all.", file=sys.stderr)
                return 1
            vms = [v for v in profiles[profile_name].get("vms", []) if not v.get("planned", False)]
            ordered = [v["name"] for v in sorted(vms, key=lambda v: v.get("startup_order", 99), reverse=True)]

        if all_vms or (profile_name and profiles[profile_name].get("ovs_span", {}).get("enabled")):
            try:
                disable_span("br-lab")
                print("Cleared OVS SPAN mirrors on br-lab.")
            except Exception:
                pass

        for name in ordered:
            if name in domains and domains[name]["state"] != "shut off":
                print(f"Stopping {name}...")
                print(f"  {name}: {mgr.shutdown_domain(name, force=force)}")
    return 0


def cmd_reset(
    uri: str,
    vm_name: str | None,
    profile_name: str | None,
    profiles: dict[str, dict[str, Any]],
    stop: bool,
    yes: bool,
) -> int:
    targets: list[dict[str, Any]] = []
    if profile_name:
        if profile_name not in profiles:
            print(f"Error: unknown profile '{profile_name}'.", file=sys.stderr)
            return 1
        targets = [v for v in profiles[profile_name].get("vms", []) if not v.get("planned", False)]
    elif vm_name:
        spec = find_vm_spec(vm_name, profiles)
        if not spec:
            print(f"Error: VM '{vm_name}' not found in any profile.", file=sys.stderr)
            return 1
        targets = [spec]
    else:
        print("Error: specify a VM name or --profile <name>.", file=sys.stderr)
        return 1

    if not yes:
        names = ", ".join(f"{t['name']} ({t['reset_mode']})" for t in targets)
        reply = input(f"Reset {names}? [y/N]: ").strip().lower()
        if reply != "y":
            print("Aborted.")
            return 0

    with LibvirtManager(uri) as mgr:
        for spec in targets:
            outcome = mgr.reset_domain(spec, stop_if_running=stop)
            print(f"Reset {spec['name']}: {outcome}")
    return 0


def cmd_measure(uri: str, profile_name: str, profiles: dict[str, dict[str, Any]]) -> int:
    if profile_name not in profiles:
        print(f"Error: unknown profile '{profile_name}'.", file=sys.stderr)
        return 1
    with LibvirtManager(uri) as mgr:
        domains = mgr.list_domains()
    entry = record_stack_telemetry(profiles[profile_name], domains)
    print(f"Recorded stacks.{profile_name} in ledger/hardware-baselines.yaml:")
    for k, v in entry.items():
        print(f"  {k}: {v}")
    return 0


def cmd_span(
    uri: str,
    action: str,
    bridge: str,
    src_vm: str,
    src_nic: str,
    dst_vm: str,
    dst_nic: str,
) -> int:
    if action == "status":
        info = span_status(bridge)
        print(f"OVS Bridge: {info['bridge']} (ports: {', '.join(info['ports'])})")
        print(info["mirrors_raw"])
        return 0
    if action == "off":
        disable_span(bridge)
        print(f"Cleared OVS SPAN mirrors on {bridge}.")
        return 0
    with LibvirtManager(uri) as mgr:
        res = enable_span(mgr, bridge, src_vm, src_nic, dst_vm, dst_nic)
    print(f"OVS SPAN enabled on {res['bridge']}: {res['source']} -> {res['target']}")
    return 0


def cmd_replay(
    pcap: str,
    lab_data_dir: str,
    host: str,
    user: str,
    iface: str,
    mbps: float,
) -> int:
    res = stage_and_replay_pcap(Path(pcap), Path(lab_data_dir), host, user, iface, mbps)
    m = res["manifest"]
    print(f"Archived to Evidence Vault: {m['vault_path']}")
    print(f"SHA-256: {m['sha256']}")
    print(res["tcpreplay_output"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="labctl", description="Personal SOC Lab Orchestrator")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("profiles", help="List available YAML lab profiles")
    sub.add_parser("status", help="Show host RAM, guest ceiling, VM states, and NIC targets")

    p_nics = sub.add_parser("nics", help="Resolve live/inactive <target dev> NIC names from libvirt XML")
    p_nics.add_argument("vm", nargs="?", help="Optional single VM name")

    p_up = sub.add_parser("up", help="Start a lab profile with guardrails and dependency ordering")
    p_up.add_argument("profile", help="Profile name (e.g. core-siem, stage-a-capture, stage-b-nsm)")
    p_up.add_argument("--dry-run", action="store_true", help="Run preflight checks without starting VMs")
    p_up.add_argument("--switch", action="store_true", help="Stop conflicting stage VMs before starting")
    p_up.add_argument("--skip-ready-check", action="store_true", help="Do not wait for TCP readiness probes")
    p_up.add_argument("--strict-mem", action="store_true", help="Require full nominal guest RAM + reserve in MemAvailable")

    p_down = sub.add_parser("down", help="Gracefully shut down a profile or all VMs")
    p_down.add_argument("profile", nargs="?", help="Profile name to shut down")
    p_down.add_argument("--all", action="store_true", help="Shut down all running lab VMs")
    p_down.add_argument("--force", action="store_true", help="Force-destroy if graceful ACPI shutdown times out")

    p_reset = sub.add_parser("reset", help="Hybrid reset (offline snapshot for core VMs, ADR-14 overlay for workloads)")
    p_reset.add_argument("vm", nargs="?", help="Single VM name to reset")
    p_reset.add_argument("--profile", help="Reset all active VMs in a profile")
    p_reset.add_argument("--stop", action="store_true", help="Shut down VM first if running")
    p_reset.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")

    p_meas = sub.add_parser("measure", help="Measure running stack RSS and log to ledger/hardware-baselines.yaml")
    p_meas.add_argument("profile", help="Profile name to measure")

    p_span = sub.add_parser("span", help="Manage OVS SPAN mirroring on br-lab")
    p_span.add_argument("action", choices=["on", "off", "status"], help="Mirror action")
    p_span.add_argument("--bridge", default="br-lab")
    p_span.add_argument("--source-vm", default="opnsense01")
    p_span.add_argument("--source-nic", default="opn-lan0")
    p_span.add_argument("--target-vm", default="nsm01")
    p_span.add_argument("--target-nic", default="nsm-span0")

    p_rep = sub.add_parser("replay", help="Archive a PCAP to Evidence Vault and replay onto nsm01 span0")
    p_rep.add_argument("pcap", help="Path to local PCAP file")
    p_rep.add_argument("--host", default="10.10.20.11")
    p_rep.add_argument("--user", default="nsmadmin")
    p_rep.add_argument("--interface", default="span0")
    p_rep.add_argument("--mbps", type=float, default=10.0)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    env = load_env()
    hardware = load_hardware_baseline()
    profiles = load_profiles(env)
    uri = env["LIBVIRT_URI"]

    if args.command == "profiles":
        return cmd_profiles(profiles)
    if args.command == "status":
        return cmd_status(uri, profiles, hardware)
    if args.command == "nics":
        return cmd_nics(uri, args.vm)
    if args.command == "up":
        return cmd_up(
            uri,
            args.profile,
            profiles,
            hardware,
            args.dry_run,
            args.switch,
            args.skip_ready_check,
            args.strict_mem,
        )
    if args.command == "down":
        return cmd_down(uri, args.profile, args.all, profiles, args.force)
    if args.command == "reset":
        return cmd_reset(uri, args.vm, args.profile, profiles, args.stop, args.yes)
    if args.command == "measure":
        return cmd_measure(uri, args.profile, profiles)
    if args.command == "span":
        return cmd_span(
            uri,
            args.action,
            args.bridge,
            args.source_vm,
            args.source_nic,
            args.target_vm,
            args.target_nic,
        )
    if args.command == "replay":
        return cmd_replay(
            args.pcap,
            env["LAB_DATA_DIR"],
            args.host,
            args.user,
            args.interface,
            args.mbps,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
