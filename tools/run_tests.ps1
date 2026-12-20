# Runs every check. Nothing here touches your real Blender profile or ~/.blender-macro-tab:
# Blender gets BLENDER_USER_RESOURCES / MACRO_TAB_CONFIG pointing into a temp folder.
#
#   powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Python C:\...\python.exe -Blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
#   add -Gui to also open the real UI once and save screenshots (needs a display)
param(
    [string]$Python = "python",
    [string[]]$Blender = @(),
    [switch]$Gui
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$failed = $false
# `powershell -File` passes "a","b" as one comma-separated string
$Blender = @($Blender | ForEach-Object { $_ -split "," } | Where-Object { $_ })

function Step($name, [scriptblock]$body) {
    Write-Host "== $name"
    & $body
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $name" -ForegroundColor Red; $script:failed = $true }
}

Step "unit tests (plain Python)" { Push-Location tests; & $Python -I -m unittest discover -s . -p "test_*.py"; $code = $LASTEXITCODE; Pop-Location; $global:LASTEXITCODE = $code }
Step "default config check" { & $Python tools\check_config.py }
Step "build zip" { & $Python tools\build.py }

$temp = Join-Path ([IO.Path]::GetTempPath()) ("macro_tab_run_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Path $temp | Out-Null
$env:BLENDER_USER_RESOURCES = Join-Path $temp "profile"
$env:MACRO_TAB_CONFIG = Join-Path $temp "home\MacroTab.json"
foreach ($exe in $Blender) {
    Step "Blender tests: $exe" { & $exe -b --factory-startup --python tests\blender\run_blender_tests.py; }
}
if ($Gui -and $Blender.Count -gt 0) {
    $exe = $Blender[0]
    $zip = Get-ChildItem dist\macro_tab-*.zip | Sort-Object LastWriteTime | Select-Object -Last 1
    Step "build with Blender's builder (validates the manifest)" { & $Python tools\build.py --blender $exe }
    Step "install into the temp profile" { & $exe --command extension install-file -r user_default --enable $zip.FullName }
    $env:MACRO_TAB_SHOTS = Join-Path $temp "shots"
    # Blender leaves a session-recovery file in %TEMP% on quit; remove it if this run created it
    $quit = Join-Path ([IO.Path]::GetTempPath()) "quit.blend"
    $quitExisted = Test-Path $quit
    Step "GUI check" { & $exe --no-window-focus --enable-event-simulate --python tests\blender\gui_check.py }
    if (-not $quitExisted -and (Test-Path $quit)) { Remove-Item $quit }
    $result = Get-Content (Join-Path $env:MACRO_TAB_SHOTS "gui_result.txt") -Raw
    Write-Host ("GUI result: " + $result)
    if ($result.Trim() -ne "OK") { Write-Host "FAILED: GUI check" -ForegroundColor Red; $failed = $true }
    Write-Host "screenshots: $env:MACRO_TAB_SHOTS"
}
else {
    Write-Host "(temp files: $temp)"
}
if ($failed) { exit 1 }
Write-Host "ALL OK" -ForegroundColor Green
