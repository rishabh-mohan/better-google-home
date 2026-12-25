# One-time setup (needs administrator). Undo: setup.ps1 -Undo
param([switch]$Undo)
$ErrorActionPreference='Stop'; $src=$PSScriptRoot; $log="$src\setup.log"; $dir='C:\ProgramData\KitchenDisplay'
function Note($m){ Add-Content $log "$(Get-Date -f HH:mm:ss) $m" }
if($Undo){
  Unregister-ScheduledTask -TaskName 'Kitchen display - follow PC network' -Confirm:$false -ErrorAction Ignore
  Connect-VMNetworkAdapter -VMName 'Home Assistant' -SwitchName 'Home LAN'
  Remove-VMSwitch -Name 'Home WiFi' -Force -ErrorAction Ignore; Note 'undone'; exit }
$made=$false
try {
  Note 'start'
  $wifi=Get-NetAdapter -Name 'Wi-Fi'
  if($wifi.Status -ne 'Up'){ throw 'Wi-Fi is not connected' }
  if(-not (Get-VMSwitch -Name 'Home WiFi' -ErrorAction Ignore)){
    $made=$true
    New-VMSwitch -Name 'Home WiFi' -NetAdapterName 'Wi-Fi' -AllowManagementOS $true | Out-Null; Note 'bridge made'
    $ok=$false
    foreach($i in 1..45){ Start-Sleep 2
      $c=Get-NetIPConfiguration -InterfaceAlias 'vEthernet (Home WiFi)' -ErrorAction Ignore
      $gw=$c.IPv4DefaultGateway | Select-Object -First 1
      if($gw -and (Test-Connection -ComputerName $gw.NextHop -Count 1 -Quiet)){ $ok=$true; break } }
    if(-not $ok){ throw 'the PC did not get back online through the bridge' }
    Note "PC online: $($c.IPv4Address.IPAddress)"
  }
  New-Item -ItemType Directory -Force $dir | Out-Null
  icacls $dir /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-32-545:(OI)(CI)RX' | Out-Null
  Copy-Item "$src\follow.ps1" "$dir\follow.ps1" -Force
  icacls "$dir\follow.ps1" /reset | Out-Null
  $act=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File $dir\follow.ps1"
  $cls=Get-CimClass -Namespace Root/Microsoft/Windows/TaskScheduler -ClassName MSFT_TaskEventTrigger
  $ev=New-CimInstance -CimClass $cls -ClientOnly
  $ev.Enabled=$true
  $ev.Subscription='<QueryList><Query Id="0" Path="Microsoft-Windows-NetworkProfile/Operational"><Select Path="Microsoft-Windows-NetworkProfile/Operational">*[System[(EventID=10000)]]</Select></Query></QueryList>'
  $boot=New-ScheduledTaskTrigger -AtStartup; $boot.Delay='PT1M'
  $set=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances Queue -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
  $who=New-ScheduledTaskPrincipal -UserId 'SYSTEM' -RunLevel Highest
  Register-ScheduledTask -TaskName 'Kitchen display - follow PC network' -Action $act -Trigger $ev,$boot -Settings $set -Principal $who -Force | Out-Null
  Note 'task made'; $made=$false
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$dir\follow.ps1"
  $ip=$null
  foreach($i in 1..40){ Start-Sleep 3; $n=Get-VMNetworkAdapter -VMName 'Home Assistant'
    $ip=$n.IPAddresses | Where-Object { $_ -match '^\d+\.' }; if($ip){ break } }
  Note "VM on $($n.SwitchName) address $($ip -join ',')"
} catch { Note "ERROR $_"; if($made){ Remove-VMSwitch -Name 'Home WiFi' -Force -ErrorAction Ignore; Note 'bridge removed, PC network as before' } }
Note 'end'
