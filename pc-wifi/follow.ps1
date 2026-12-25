# Runs as SYSTEM when the PC's network changes: keeps the Home Assistant machine on the PC's
# Wi-Fi (or its cable when Wi-Fi is off) and makes it ask for a new address on a new network.
$ErrorActionPreference='Stop'
$dir='C:\ProgramData\KitchenDisplay'; $log="$dir\follow.log"; $state="$dir\last.txt"
function Note($m){ Add-Content $log "$(Get-Date -f 'MM-dd HH:mm:ss') $m" }
if((Test-Path $log) -and (Get-Item $log).Length -gt 200kb){ Remove-Item $log }
function Place {
  foreach($p in @(@('Wi-Fi','Home WiFi'),@('Ethernet','Home LAN'))){
    $nic=Get-NetAdapter -Name $p[0] -ErrorAction Ignore
    if(-not $nic -or $nic.Status -ne 'Up'){ continue }
    if(-not (Get-VMSwitch -Name $p[1] -ErrorAction Ignore)){ continue }
    foreach($i in 1..15){
      $gw=(Get-NetRoute -DestinationPrefix '0.0.0.0/0' -InterfaceAlias "vEthernet ($($p[1]))" -ErrorAction Ignore | Select-Object -First 1).NextHop
      if($gw -and $gw -ne '0.0.0.0'){
        Test-Connection -ComputerName $gw -Count 1 -Quiet | Out-Null
        $mac=(Get-NetNeighbor -IPAddress $gw -ErrorAction Ignore | Where-Object LinkLayerAddress | Select-Object -First 1).LinkLayerAddress
        return @{ Switch=$p[1]; Key="$($p[1])|$gw|$mac" }
      }
      Start-Sleep 2
    }
  }
}
try {
  Start-Sleep 5
  $at=Place
  if(-not $at){ return }
  $vm=Get-VMNetworkAdapter -VMName 'Home Assistant'
  $last=if(Test-Path $state){ (Get-Content $state -Raw).Trim() } else { '' }
  if($vm.SwitchName -eq $at.Switch -and $last -eq $at.Key){ return }
  Disconnect-VMNetworkAdapter -VMName 'Home Assistant'; Start-Sleep 4
  Connect-VMNetworkAdapter -VMName 'Home Assistant' -SwitchName $at.Switch
  Set-Content $state $at.Key
  Note "moved to $($at.Key)"
} catch { Note "ERROR $_" }
