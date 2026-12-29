# Records what else the machine is doing. Read-only.
"time (UTC): " + (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd HH:mm:ss")
$load = 1..5 | ForEach-Object { (Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime; Start-Sleep 1 }
"CPU load, five samples (%): " + ($load -join ", ")
"available memory (MB): " + [int]((Get-CimInstance Win32_PerfRawData_PerfOS_Memory).AvailableBytes / 1MB)
"power plan: " + ((powercfg /getactivescheme) -replace '.*\((.*)\).*', '$1')
$b = Get-CimInstance Win32_Battery
"on mains power: " + $(if ($b) { [bool](Get-CimInstance -Namespace root/wmi BatteryStatus).PowerOnline } else { "no battery" }) + ", battery " + $b.EstimatedChargeRemaining + "%"
"busiest processes (CPU % of one core): " + ((Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.Name -notin "_Total", "Idle" } | Sort-Object PercentProcessorTime -Descending | Select-Object -First 5 | ForEach-Object { "$($_.Name) $($_.PercentProcessorTime)" }) -join ", ")
