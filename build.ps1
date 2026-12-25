$ErrorActionPreference = 'Stop'
uv sync --locked
if ($LASTEXITCODE) {throw 'Sync failed'}
uv run --locked pyinstaller --noconfirm --windowed --onedir --name JarvisMini --paths src --add-data 'src/jarvis_mini/Main.qml:jarvis_mini' --add-data 'src/jarvis_mini/buddy.png:jarvis_mini' --hidden-import PySide6.QtQuickControls2 --hidden-import PySide6.QtQuick --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineQuick run.py
if ($LASTEXITCODE) {throw 'Build failed'}
foreach ($folder in 'llama.cpp','whisper.cpp\Release') {
    $target="dist\JarvisMini\runtime\$folder"
    New-Item -ItemType Directory -Force $target | Out-Null
    Copy-Item "runtime\$folder\*.dll" -Destination $target
}
Copy-Item runtime\llama.cpp\llama-server.exe dist\JarvisMini\runtime\llama.cpp
Copy-Item runtime\whisper.cpp\Release\whisper-cli.exe dist\JarvisMini\runtime\whisper.cpp\Release
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QUICK_BACKEND="software"
$smoke=Start-Process -FilePath .\dist\JarvisMini\JarvisMini.exe -WindowStyle Hidden -ArgumentList '--smoke' -PassThru
if (-not $smoke.WaitForExit(30000) -or $smoke.ExitCode -ne 0) {throw "Packaged smoke failed"}
Write-Output "Packaged smoke passed"
