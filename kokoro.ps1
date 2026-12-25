$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$name = 'kokoro-int8-multi-lang-v1_0'
$root = Join-Path $PSScriptRoot 'runtime'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$archive = Join-Path $root "$name.tar.bz2"
$digest = '72c347230107ef8a31098ec4d468a605244beef5f1ed00db97efa13518800653'
if (!(Test-Path -LiteralPath $archive) -or (Get-FileHash $archive).Hash -ne $digest) {
    Invoke-WebRequest "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/$name.tar.bz2" -OutFile $archive -TimeoutSec 360
}
if ((Get-FileHash $archive).Hash -ne $digest) { throw 'Kokoro model checksum mismatch' }
tar.exe -xjf $archive -C $root
if ($LASTEXITCODE) { throw 'Kokoro extraction failed' }
Get-ChildItem -LiteralPath (Join-Path $root $name) -Name
