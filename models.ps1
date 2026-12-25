[CmdletBinding(SupportsShouldProcess)]
param([ValidateSet('Both','Chat','Voice')][string]$Model='Both')

$ErrorActionPreference='Stop'
$folder=Join-Path $env:LOCALAPPDATA 'JarvisMini\models'
function Get-JarvisModel($Repo,$Revision,$Name,$Hash){
    $file=Join-Path $folder $Name
    if (-not $PSCmdlet.ShouldProcess($file,'Download and verify model from Hugging Face')) {return}
    New-Item -ItemType Directory -Force $folder | Out-Null
    if (Test-Path -LiteralPath $file) {
        if ((Get-FileHash $file -Algorithm SHA256).Hash -ne $Hash){throw "A different file exists at $file"}
        Write-Output "Verified $file"
        return
    }
    $temp="$file.partial"
    & curl.exe --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 20 --max-time 3600 --continue-at - --output $temp "https://huggingface.co/$Repo/resolve/$Revision/$Name"
    if ($LASTEXITCODE) {throw "Download interrupted. Re-run to resume $Name"}
    if ((Get-FileHash $temp -Algorithm SHA256).Hash -ne $Hash) {throw "Verification failed. Inspect $temp before retrying."}
    Move-Item -LiteralPath $temp -Destination $file
    Write-Output "Verified $file"
}
if ($Model -ne 'Voice'){
    Get-JarvisModel Qwen/Qwen3-4B-GGUF bc640142c66e1fdd12af0bd68f40445458f3869b Qwen3-4B-Q4_K_M.gguf 7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5
}
if ($Model -ne 'Chat'){
    Get-JarvisModel ggerganov/whisper.cpp 5359861c739e955e79d9a303bcbc70fb988958b1 ggml-small.bin 1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b
}
