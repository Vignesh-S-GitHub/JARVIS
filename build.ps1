$ErrorActionPreference = 'Stop'
uv sync --locked
if ($LASTEXITCODE) {throw 'Sync failed'}
$destination = if (Get-Process Jarvis -ErrorAction SilentlyContinue) { 'dist/preview' } else { 'dist' }
$package = Join-Path $destination 'Jarvis'
if (Get-Process Jarvis -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq [IO.Path]::GetFullPath((Join-Path $package 'Jarvis.exe')) }) { throw 'Close the preview before rebuilding it.' }
# Always regenerate the Python archive, even if a previous build finished
# after a source edit and its cache now has a newer timestamp.
$archiveIndex = Join-Path $PSScriptRoot 'build\Jarvis\PYZ-00.toc'
if (Test-Path -LiteralPath $archiveIndex -PathType Leaf) {
    Move-Item -LiteralPath $archiveIndex -Destination "$archiveIndex.previous" -Force
}
uv run --locked python -c "from comtypes.client import GetModule; GetModule('UIAutomationCore.dll')"
if ($LASTEXITCODE) {throw 'UI Automation bindings failed'}
uv run --locked pyinstaller --hidden-import comtypes.gen.UIAutomationClient --distpath $destination --noconfirm --windowed --onedir --name Jarvis --paths src --add-data 'src/jarvis/Main.qml:jarvis' --add-data 'src/jarvis/Pet.qml:jarvis' --add-data 'src/jarvis/Robot.js:jarvis' --icon src/jarvis/jarvis.ico --add-data 'src/jarvis/jarvis.ico:jarvis' --add-data 'src/jarvis/armor.png:jarvis' --hidden-import PySide6.QtQuickControls2 --hidden-import PySide6.QtQuick --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineQuick run.py
if ($LASTEXITCODE) {throw 'Build failed'}
foreach ($folder in 'whisper.cpp\Release','llama.cpp') {
    $target="$package\runtime\$folder"
    New-Item -ItemType Directory -Force $target | Out-Null
    Copy-Item "runtime\$folder\*.dll" -Destination $target
}
Copy-Item runtime\whisper.cpp\Release\whisper-cli.exe $package\runtime\whisper.cpp\Release
Copy-Item runtime\llama.cpp\llama-cli.exe $package\runtime\llama.cpp
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QUICK_BACKEND="software"
$smoke=Start-Process -FilePath $package\Jarvis.exe -WindowStyle Hidden -ArgumentList '--smoke' -PassThru
if (-not $smoke.WaitForExit(30000) -or $smoke.ExitCode -ne 0) {throw "Packaged smoke failed"}
Write-Output "Packaged smoke passed"
