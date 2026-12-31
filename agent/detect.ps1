# Reads hardware models only. No serial numbers, computer name, account name or files.
$ErrorActionPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$cpu = @(Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed)
$class = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
$sizes = @{}
Get-ChildItem $class | Where-Object PSChildName -match '^\d{4}$' | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath
  $bytes = $p.'HardwareInformation.qwMemorySize'
  if ($p.DriverDesc -and $bytes -is [ValueType]) { $sizes[$p.DriverDesc] = [double]$bytes }
}
$gpu = @(Get-CimInstance Win32_VideoController | ForEach-Object {
  [pscustomobject]@{ name = $_.Name; driver = $_.DriverVersion; bytes = $sizes[$_.Name]; active = [bool]$_.CurrentHorizontalResolution }
})
$ram = @(Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity, SMBIOSMemoryType, Speed, ConfiguredClockSpeed)
$disk = @(Get-PhysicalDisk | ForEach-Object {
  [pscustomobject]@{ name = $_.FriendlyName; media = "$($_.MediaType)"; bus = "$($_.BusType)"; bytes = [double]$_.Size }
})
$board = Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer, Product
$bios = Get-CimInstance Win32_BIOS | Select-Object SMBIOSBIOSVersion
$os = Get-CimInstance Win32_OperatingSystem | Select-Object Caption, BuildNumber
$laptop = [bool]@(Get-CimInstance Win32_Battery).Count
[pscustomobject]@{ cpu = $cpu; gpu = $gpu; ram = $ram; disk = $disk; board = $board; bios = $bios; os = $os; laptop = $laptop } | ConvertTo-Json -Depth 4 -Compress
