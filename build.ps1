$ErrorActionPreference = 'Stop'
uv sync --locked
if ($LASTEXITCODE) {throw 'Sync failed'}
$destination = if (Get-Process JarvisMini -ErrorAction SilentlyContinue) { 'dist/preview' } else { 'dist' }
$package = Join-Path $destination 'JarvisMini'
if (Get-Process JarvisMini -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq [IO.Path]::GetFullPath((Join-Path $package 'JarvisMini.exe')) }) { throw 'Close the preview before rebuilding it.' }
uv run --locked pyinstaller --distpath $destination --noconfirm --windowed --onedir --name JarvisMini --paths src --add-data 'src/jarvis_mini/Main.qml:jarvis_mini' --add-data 'src/jarvis_mini/Pet.qml:jarvis_mini' --add-data 'src/jarvis_mini/Robot.js:jarvis_mini' --add-data 'src/jarvis_mini/clips:jarvis_mini/clips' --add-data 'src/jarvis_mini/buddy.png:jarvis_mini' --hidden-import PySide6.QtQuickControls2 --hidden-import PySide6.QtQuick --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineQuick run.py
if ($LASTEXITCODE) {throw 'Build failed'}
foreach ($folder in 'llama.cpp','whisper.cpp\Release') {
    $target="$package\runtime\$folder"
    New-Item -ItemType Directory -Force $target | Out-Null
    Copy-Item "runtime\$folder\*.dll" -Destination $target
}
Copy-Item runtime\llama.cpp\llama-server.exe $package\runtime\llama.cpp
Copy-Item runtime\whisper.cpp\Release\whisper-cli.exe $package\runtime\whisper.cpp\Release
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QUICK_BACKEND="software"
$smoke=Start-Process -FilePath $package\JarvisMini.exe -WindowStyle Hidden -ArgumentList '--smoke' -PassThru
if (-not $smoke.WaitForExit(30000) -or $smoke.ExitCode -ne 0) {throw "Packaged smoke failed"}
Write-Output "Packaged smoke passed"
