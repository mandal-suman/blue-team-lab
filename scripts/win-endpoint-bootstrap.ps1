#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Phase 5C bootstrap for ep-win01: VM optimization, static VLAN 30 IP,
    PowerShell Script Block Logging, Sysmon64 (SwiftOnSecurity), and Wazuh Agent 4.14.0.
#>

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Write-Host "=== 1. Optimizing Windows 10 for 4 GB Lab VM ===" -ForegroundColor Cyan
powercfg /h off
powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c 2>$null

$disableServices = @(
    "WSearch",
    "SysMain",
    "DiagTrack",
    "dmwappushservice",
    "MapsBroker",
    "XblAuthManager",
    "XblGameSave",
    "XboxNetApiSvc",
    "XboxGipSvc"
)
foreach ($svc in $disableServices) {
    if (Get-Service -Name $svc -ErrorAction SilentlyContinue) {
        Stop-Service -Name $svc -Force -ErrorAction SilentlyContinue
        Set-Service -Name $svc -StartupType Disabled -ErrorAction SilentlyContinue
    }
}
if (Get-Service -Name "wuauserv" -ErrorAction SilentlyContinue) {
    Stop-Service -Name "wuauserv" -Force -ErrorAction SilentlyContinue
    Set-Service -Name "wuauserv" -StartupType Manual -ErrorAction SilentlyContinue
}

Write-Host "=== 2. Enabling PowerShell Script Block Logging (Event ID 4104) ===" -ForegroundColor Cyan
$psLogKey = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging"
New-Item -Path $psLogKey -Force | Out-Null
Set-ItemProperty -Path $psLogKey -Name "EnableScriptBlockLogging" -Value 1 -Type DWord

Write-Host "=== 3. Configuring Static IP 10.10.30.11/24 (VLAN 30) ===" -ForegroundColor Cyan
$nic = Get-NetAdapter | Where-Object { $_.Status -eq "Up" } | Select-Object -First 1
if (-not $nic) {
    throw "No active network adapter found!"
}
$existingIp = Get-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -eq "10.10.30.11" }
if (-not $existingIp) {
    Get-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue
    Get-NetRoute -InterfaceIndex $nic.ifIndex -DestinationPrefix "0.0.0.0/0" -ErrorAction SilentlyContinue |
        Remove-NetRoute -Confirm:$false -ErrorAction SilentlyContinue
    New-NetIPAddress -InterfaceIndex $nic.ifIndex -IPAddress "10.10.30.11" -PrefixLength 24 -DefaultGateway "10.10.30.1" | Out-Null
}
Set-DnsClientServerAddress -InterfaceIndex $nic.ifIndex -ServerAddresses @("10.10.30.1")
Start-Sleep -Seconds 3

Write-Host "=== 4. Installing Sysmon64 + SwiftOnSecurity Config ===" -ForegroundColor Cyan
$sysmonDir = "C:\ProgramData\Sysmon"
New-Item -ItemType Directory -Path $sysmonDir -Force | Out-Null
$sysmonZip = Join-Path $sysmonDir "Sysmon.zip"
$sysmonCfg = Join-Path $sysmonDir "sysmonconfig-export.xml"

Invoke-WebRequest -Uri "https://download.sysinternals.com/files/Sysmon.zip" -OutFile $sysmonZip
Expand-Archive -Path $sysmonZip -DestinationPath $sysmonDir -Force
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/SwiftOnSecurity/sysmon-config/master/sysmonconfig-export.xml" -OutFile $sysmonCfg

$sysmonExe = Join-Path $sysmonDir "Sysmon64.exe"
if (Get-Service -Name "Sysmon64" -ErrorAction SilentlyContinue) {
    & $sysmonExe -c $sysmonCfg
} else {
    & $sysmonExe -accepteula -i $sysmonCfg
}

Write-Host "=== 5. Installing & Enrolling Wazuh Agent 4.14.0-1 ===" -ForegroundColor Cyan
$wazuhMsi = "$env:TEMP\wazuh-agent-4.14.0-1.msi"
Invoke-WebRequest -Uri "https://packages.wazuh.com/4.x/windows/wazuh-agent-4.14.0-1.msi" -OutFile $wazuhMsi
$msiArgs = "/i `"$wazuhMsi`" /q WAZUH_MANAGER=`"10.10.20.10`" WAZUH_AGENT_NAME=`"ep-win01`""
Start-Process msiexec.exe -ArgumentList $msiArgs -Wait -NoNewWindow

Write-Host "=== 6. Configuring Sysmon & PowerShell Event Channels in ossec.conf ===" -ForegroundColor Cyan
$ossecConf = "C:\Program Files (x86)\ossec-agent\ossec.conf"
$confText = Get-Content -Path $ossecConf -Raw
if ($confText -notmatch "Microsoft-Windows-Sysmon/Operational") {
    $channels = @"
  <!-- Phase 5C Sysmon & PowerShell Collectors -->
  <localfile>
    <location>Microsoft-Windows-Sysmon/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
  <localfile>
    <location>Microsoft-Windows-PowerShell/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
</ossec_config>
"@
    $confText = $confText -replace "</ossec_config>", $channels
    Set-Content -Path $ossecConf -Value $confText -Encoding UTF8
}

Start-Service -Name "WazuhSvc"
Restart-Service -Name "WazuhSvc"

Write-Host "=== 7. Checking Hostname & Service Health ===" -ForegroundColor Cyan
Get-Service -Name "Sysmon64", "WazuhSvc" | Format-Table Name, Status, StartType
Get-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 | Select-Object InterfaceAlias, IPAddress, PrefixLength

if ($env:COMPUTERNAME -ne "ep-win01") {
    Write-Host "Renaming computer to ep-win01 (will apply on next reboot)..." -ForegroundColor Yellow
    Rename-Computer -NewName "ep-win01" -Force
}

Write-Host "`nBootstrap complete! Ready to verify Agent 003 on soc-siem01." -ForegroundColor Green
