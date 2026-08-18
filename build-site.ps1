# Builds index.html at the repo root, referencing img/ and media/ directly.
# GitHub Pages (or any static host) can serve this folder as-is.
#
#   powershell -ExecutionPolicy Bypass -File build-site.ps1

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# token -> path relative to the page
$assets = [ordered]@{
  "__IMG_HERO__"        = "img/drill_rig_hero.jpg"
  "__IMG_DECK__"        = "img/drill_rig_deck.jpg"
  "__IMG_AUGER__"       = "img/drill_rig_auger.jpg"
  "__IMG_ROVER__"       = "img/roverDrill.jpg"
  "__IMG_TRIPOD__"      = "img/minemachine2_rebuilt.jpg"
  "__IMG_D1__"          = "img/drill1.jpg"
  "__IMG_D3__"          = "img/drill3.jpg"
  "__IMG_D4__"          = "img/drill4.jpg"
  "__IMG_D5__"          = "img/drill5.jpg"
  "__IMG_D7__"          = "img/drill7.jpg"
  "__IMG_FURNACE__"     = "img/Untitled.jpg"
  "__IMG_SM1__"         = "img/smelter1.jpg"
  "__IMG_SM2__"         = "img/smelter2.jpg"
  "__IMG_SMELTER__"     = "img/smelter.jpg"
  "__IMG_BASE__"        = "img/base.jpg"
  "__ORE_AMETHYST__"    = "img/ore_amethyst.jpg"
  "__ORE_EMERALD__"     = "img/ore_emrald.jpg"
  "__ORE_SAPPHIRE__"    = "img/ore_saphirefbx.jpg"
  "__ORE_NEONITE__"     = "img/ore_neonite.jpg"
  "__ORE_MYTHRIL__"     = "img/ore_mythril.jpg"
  "__ORE_ALEXANDRITE__" = "img/ore_alexandrite.jpg"
  "__ORE_VOID__"        = "img/ore_voidcrystal.jpg"
  "__ORE_TREX__"        = "img/ore_trex.jpg"
  "__POSTER1__"         = "img/poster1.jpg"
  "__POSTER2__"         = "img/poster2.jpg"
  "__VID1__"            = "media/clip1.mp4"
  "__VID2__"            = "media/clip2.mp4"
}

$html = [System.IO.File]::ReadAllText((Join-Path $here "portfolio.template.html"))

foreach ($t in $assets.Keys) {
  $file = Join-Path $here ($assets[$t] -replace '/', '\')
  if (-not (Test-Path $file)) { Write-Warning "missing asset: $file" }
  $html = $html.Replace($t, $assets[$t])
}

# The template is written for an embedding host, so it has no doctype or head
# of its own: everything before the first <nav> is head material.
$split = $html.IndexOf('<nav class="rail"')
if ($split -lt 0) { throw "could not find <nav class=`"rail`"> to split head from body" }
$headBits = $html.Substring(0, $split).TrimEnd()
$bodyBits = $html.Substring($split)

$desc = "Tactic - Roblox game developer. Core game systems and scripting in Luau, plus hard-surface modelling in Blender."

$doc = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="$desc">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#121417">

<meta property="og:type" content="website">
<meta property="og:title" content="Tactic">
<meta property="og:description" content="$desc">
<meta property="og:image" content="img/drill_rig_hero.jpg">
<meta name="twitter:card" content="summary_large_image">

<link rel="icon" href="favicon.svg" type="image/svg+xml">
$headBits
</head>
<body>
$bodyBits
</body>
</html>
"@

[System.IO.File]::WriteAllText((Join-Path $here "index.html"), $doc, (New-Object System.Text.UTF8Encoding($false)))

# serve the files as-is rather than running Jekyll over them
New-Item -ItemType File -Force (Join-Path $here ".nojekyll") | Out-Null

$left = [regex]::Matches($doc, '__(IMG|ORE|VID|POSTER)[A-Z0-9_]*__').Count
"built    : $(Join-Path $here 'index.html')"
"size     : $([int]((Get-Item (Join-Path $here 'index.html')).Length / 1KB)) KB"
"assets   : $((Get-ChildItem (Join-Path $here 'img') -File).Count) images, $((Get-ChildItem (Join-Path $here 'media') -File).Count) clips"
"unfilled : $left"
if ($left -gt 0) { Write-Warning "$left placeholder token(s) were not replaced" }
