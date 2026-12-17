# Deh Card Don't Lie for the streaming PC. In PowerShell:   irm https://raw.githubusercontent.com/tinymana/TPN-psychic/main/install.ps1 | iex
# Run it again any time to get the newest version. Your settings, key and recordings are kept.
$ErrorActionPreference = "Stop"; $ProgressPreference = "SilentlyContinue"; [Net.ServicePointManager]::SecurityProtocol = "Tls12"
$Dir = Join-Path $HOME "tpn-psychic"; $Tmp = Join-Path $env:TEMP "tpn-psychic-new"
Write-Host ""; Write-Host "=== Deh Card Don't Lie setup ===" -ForegroundColor Cyan
$Weather = @((Join-Path $HOME "yourweather-voice"), "D:\yourweather-voice") | Where-Object { Test-Path (Join-Path $_ ".venv\Scripts\python.exe") } | Select-Object -First 1
if (-not $Weather) { Write-Host "Your Weather Live's voices aren't on this PC yet, and Miss Linda shares them. Install those first, then run this again." -ForegroundColor Red; return }
$Py = Join-Path $Weather ".venv\Scripts\python.exe"
Write-Host "Downloading the show..."
Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory -Force $Tmp | Out-Null
Invoke-WebRequest "https://github.com/tinymana/TPN-psychic/archive/refs/heads/main.zip" -OutFile "$Tmp\linda.zip" -UseBasicParsing
Expand-Archive "$Tmp\linda.zip" $Tmp -Force; $New = Get-ChildItem $Tmp -Directory | Select-Object -First 1
if (-not (Test-Path (Join-Path $New.FullName "parlour\server.py"))) { throw "The download didn't arrive whole. Run this again." }
# stop the copy that's running, and only that one
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*parlour.server*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force $Dir | Out-Null
$Mine = Join-Path $Dir "settings.json"; $Had = Test-Path $Mine; if ($Had) { Copy-Item $Mine "$Tmp\settings.json" -Force }
Copy-Item (Join-Path $New.FullName "*") $Dir -Recurse -Force
if ($Had) { Copy-Item "$Tmp\settings.json" $Mine -Force }
$Env1 = Join-Path $Dir ".env"
if (-not (Test-Path $Env1)) {
  $Key = $null
  foreach ($p in (Join-Path $HOME "redacted\.env"), "D:\redacted\.env") { if (-not $Key -and (Test-Path $p)) { $m = Select-String -Path $p -Pattern '^ANTHROPIC_API_KEY=(\S+)' | Select-Object -First 1; if ($m) { $Key = $m.Matches[0].Groups[1].Value } } }
  $Use = "n"
  if ($Key) { Write-Host ""; Write-Host "Miss Linda is free to run on her deck, her scripts and her own stock of lines."; Write-Host "With your REDACTED Claude key she also gets readings written for each viewer, for at most 2 dollars a day."; $Use = Read-Host "Use that key for Miss Linda too? (y/n)" }
  if ($Use -match '^[yY]') { Set-Content $Env1 "ANTHROPIC_API_KEY=$Key" -Encoding ascii } else { Set-Content $Env1 "ANTHROPIC_API_KEY=" -Encoding ascii }
}
# the voice model Weather already downloaded
$Models = Join-Path $Weather "models"; $Hf = if (Test-Path $Models) { "set HF_HOME=$Models`r`n" } else { "" }
$Bat = "@echo off`r`ntitle Miss Linda`r`n$($Hf)set PYTHONUTF8=1`r`ncd /d `"$Dir`"`r`n:again`r`n`"$Py`" -m parlour.server`r`necho.`r`necho Miss Linda stopped. Starting it again in 15 seconds. Close this window to stop it for good.`r`ntimeout /t 15`r`ngoto again`r`n"
Set-Content (Join-Path $Dir "START_LINDA.bat") $Bat -Encoding ascii
$Desk = [Environment]::GetFolderPath("Desktop"); Copy-Item (Join-Path $Dir "START_LINDA.bat") (Join-Path $Desk "Start Miss Linda.bat") -Force
Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
Write-Host ""; Write-Host "Done. Starting the show. Next time, use 'Start Miss Linda' on your desktop." -ForegroundColor Green
Write-Host "In OBS, add a Browser source, 1920 x 1080, with this address:  http://127.0.0.1:8012/studio/?obs"
Start-Process (Join-Path $Desk "Start Miss Linda.bat")
Start-Sleep 4; Start-Process "http://127.0.0.1:8012/"
