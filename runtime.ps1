$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Install-JarvisEngine($repo,$tag,$file,$sha){
    $dest=Join-Path $PSScriptRoot "runtime\$repo"
    $zip=Join-Path $PSScriptRoot "runtime\$file"
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Invoke-WebRequest "https://github.com/ggml-org/$repo/releases/download/$tag/$file" -OutFile $zip -TimeoutSec 240
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $sha){throw "Checksum mismatch for $repo"}
    Expand-Archive -LiteralPath $zip -DestinationPath $dest -Force
}
Install-JarvisEngine whisper.cpp b5907 whisper-bin-x64.zip ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b
