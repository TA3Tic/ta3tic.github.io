# Rebuilds the portfolio page from portfolio.template.html + img\*.jpg
#
# The template carries __IMG_*__ / __ORE_*__ placeholder tokens; this script
# swaps each one for a base64 data URI and writes portfolio.html, which is the
# file to publish as the Artifact. Everything is inlined because the Artifact
# CSP blocks external hosts.
#
#   powershell -ExecutionPolicy Bypass -File build.ps1

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$img  = Join-Path $here "img"

$map = [ordered]@{
  "__IMG_HERO__"        = "drill_rig_hero.jpg"
  "__IMG_DECK__"        = "drill_rig_deck.jpg"
  "__IMG_AUGER__"       = "drill_rig_auger.jpg"
  "__IMG_ROVER__"       = "roverDrill.jpg"
  "__IMG_TRIPOD__"      = "minemachine2_rebuilt.jpg"
  "__IMG_D1__"          = "drill1.jpg"
  "__IMG_D3__"          = "drill3.jpg"
  "__IMG_D4__"          = "drill4.jpg"
  "__IMG_D5__"          = "drill5.jpg"
  "__IMG_D7__"          = "drill7.jpg"
  "__IMG_FURNACE__"     = "Untitled.jpg"
  "__IMG_SM1__"         = "smelter1.jpg"
  "__IMG_SM2__"         = "smelter2.jpg"
  "__IMG_SMELTER__"     = "smelter.jpg"
  "__IMG_BASE__"        = "base.jpg"
  "__ORE_AMETHYST__"    = "ore_amethyst.jpg"
  "__ORE_EMERALD__"     = "ore_emrald.jpg"
  "__ORE_SAPPHIRE__"    = "ore_saphirefbx.jpg"
  "__ORE_NEONITE__"     = "ore_neonite.jpg"
  "__ORE_MYTHRIL__"     = "ore_mythril.jpg"
  "__ORE_ALEXANDRITE__" = "ore_alexandrite.jpg"
  "__ORE_VOID__"        = "ore_voidcrystal.jpg"
  "__ORE_TREX__"        = "ore_trex.jpg"
  "__POSTER1__"         = "poster1.jpg"
  "__POSTER2__"         = "poster2.jpg"
}

# Videos live in media\ and need their own MIME type
$videos = [ordered]@{
  "__VID1__" = "clip1.mp4"
  "__VID2__" = "clip2.mp4"
}

$html = [System.IO.File]::ReadAllText((Join-Path $here "portfolio.template.html"))

foreach ($token in $map.Keys) {
  $file = Join-Path $img $map[$token]
  if (-not (Test-Path $file)) { Write-Warning "missing image for ${token}: $file"; continue }
  $b64 = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($file))
  $html = $html.Replace($token, "data:image/jpeg;base64,$b64")
}

$media = Join-Path $here "media"
foreach ($token in $videos.Keys) {
  $file = Join-Path $media $videos[$token]
  if (-not (Test-Path $file)) { Write-Warning "missing video for ${token}: $file"; continue }
  $b64 = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($file))
  $html = $html.Replace($token, "data:video/mp4;base64,$b64")
}

$out = Join-Path $here "portfolio.html"
[System.IO.File]::WriteAllText($out, $html, (New-Object System.Text.UTF8Encoding($false)))

$left = [regex]::Matches($html, '__(IMG|ORE|VID|POSTER)[A-Z0-9_]*__').Count
"built    : $out"
"size     : $([int]((Get-Item $out).Length / 1KB)) KB"
"images   : $([regex]::Matches($html, '<img ').Count)"
"unfilled : $left"
if ($left -gt 0) { Write-Warning "$left placeholder token(s) were not replaced" }
