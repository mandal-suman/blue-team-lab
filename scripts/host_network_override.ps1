# =====================================================================
# host_network_override.ps1

# Purpose:
# Enforce deterministic routing between the Windows host and the
# Ingestion Plane (VMnet2).

# Architecture:
# VMnet2 (Ingestion Plane) : 192.168.50.0/24
# Host                     : 192.168.50.100
# SIEM                     : 192.168.50.50

# Notes:
# Run as Administrator.
# =====================================================================

# -----------------------------
# Configuration
# -----------------------------

$VMNET2 = "VMware Network Adapter VMnet2"
$VMNET3 = "VMware Network Adapter VMnet3"

$IngestionSubnet = "192.168.50.0"
$SubnetMask      = "255.255.255.0"

$HostIP          = "192.168.50.100"
$PreferredMetric = 10

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host " Defensive Lab Host Network Override "
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# -----------------------------
# Administrator Validation
# -----------------------------

$currentUser = New-Object Security.Principal.WindowsPrincipal(
[Security.Principal.WindowsIdentity]::GetCurrent()
)

if (-not $currentUser.IsInRole(
[Security.Principal.WindowsBuiltInRole]::Administrator))
{
Write-Error "This script must be executed as Administrator."
exit 1
}

# -----------------------------
# Verify VMnet2 Exists
# -----------------------------

$vmnet2Adapter = Get-NetAdapter -Name $VMNET2 -ErrorAction SilentlyContinue

if (-not $vmnet2Adapter)
{
Write-Error "Unable to locate $VMNET2"
exit 1
}

Write-Host "[+] Found $VMNET2"

# -----------------------------
# Disable Host Access To Attack Plane
# -----------------------------

$vmnet3Adapter = Get-NetAdapter -Name $VMNET3 -ErrorAction SilentlyContinue

if ($vmnet3Adapter)
{
Write-Host "[+] Disabling VMnet3 host adapter"

```
Disable-NetAdapter `
    -Name $VMNET3 `
    -Confirm:$false `
    -ErrorAction SilentlyContinue
```

}

# -----------------------------
# Enforce Interface Metric
# -----------------------------

Write-Host "[+] Setting Interface Metric to $PreferredMetric"

Set-NetIPInterface `    -InterfaceAlias $VMNET2`
-AddressFamily IPv4 `
-InterfaceMetric $PreferredMetric

# -----------------------------
# Remove Existing Route
# -----------------------------

$routeExists = Get-NetRoute `    -DestinationPrefix "192.168.50.0/24"`
-ErrorAction SilentlyContinue

if ($routeExists)
{
Write-Host "[+] Existing route detected"

```
$routeExists | Remove-NetRoute `
    -Confirm:$false `
    -ErrorAction SilentlyContinue
```
}

# -----------------------------
# Add Persistent Route
# -----------------------------

$ifIndex = (Get-NetAdapter -Name $VMNET2).ifIndex

Write-Host "[+] Creating static route"

New-NetRoute `    -DestinationPrefix "192.168.50.0/24"`
-InterfaceIndex $ifIndex `    -NextHop 0.0.0.0`
-RouteMetric 1 `
-PolicyStore PersistentStore

# -----------------------------
# Validation
# -----------------------------

Write-Host ""
Write-Host "========== VALIDATION ==========" -ForegroundColor Green
Write-Host ""

Get-NetIPInterface `    -InterfaceAlias $VMNET2`
-AddressFamily IPv4

Write-Host ""

Get-NetRoute `
-DestinationPrefix "192.168.50.0/24"

Write-Host ""

Write-Host "[+] Testing SIEM Reachability"

Test-NetConnection `    -ComputerName 192.168.50.50`
-InformationLevel Detailed

Write-Host ""
Write-Host "[+] Network override complete." -ForegroundColor Green
Write-Host ""
