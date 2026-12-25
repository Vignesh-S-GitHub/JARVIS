param([string[]]$Only=@(),[int]$Size=256,[switch]$Sheet)
$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$folder='src/jarvis_mini/clips'
New-Item -ItemType Directory -Path build,$folder -Force | Out-Null
Add-Type -TypeDefinition ((Get-Content -Raw art/Studio.cs)+(Get-Content -Raw art/Armor.cs)+(Get-Content -Raw art/Motion.cs)+(Get-Content -Raw art/Texture.cs)) -CompilerOptions '/optimize'
ffmpeg -y -loglevel error -i src/jarvis_mini/buddy.png -pix_fmt rgba -f rawvideo build/atlas.rgba
if ($LASTEXITCODE) {throw 'Could not decode the texture atlas'}
[Studio]::Load("$PWD/build/atlas.rgba")
foreach($line in Get-Content art/clips.txt){
    $name,$frames=$line.Split(' ')
    if($Only.Count -and $name -notin $Only){continue}
    $temp="$PWD/build/$name.rgba"
    if($Sheet){$frames=2}
    [Studio]::Bake($name,[int]$frames,$Size,$temp)
    $inputArgs=@('-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-video_size',"$Size`x$Size",'-framerate','24','-i',$temp)
    if($Sheet){
        ffmpeg @inputArgs -vf 'select=eq(n\,1)' -frames:v 1 "build/$name.png"
    } else {
        ffmpeg @inputArgs -c:v libwebp_anim -quality 89 -compression_level 3 -loop 0 "$folder/$name.webp"
    }
    if ($LASTEXITCODE) {throw "Could not encode $name"}
    Remove-Item -LiteralPath $temp
    Write-Output "$name $frames"
}
