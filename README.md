# Portfolio — Tactic

Personal portfolio site. Roblox core game systems and scripting in Luau, plus
hard-surface modelling in Blender.

**Live:** https://ta3tic.github.io/

## Layout

```
portfolio.template.html   the page source — edit this
img/                      web-sized renders
media/                    gameplay clips
favicon.svg
build-site.ps1            builds site/ — the deployable static site
build.ps1                 builds a single self-contained HTML file
tools/                    Blender render + video pipeline
site/                     build output (this is what gets published)
```

`portfolio.template.html` carries `__IMG_*__`, `__ORE_*__`, `__VID*__` and
`__POSTER*__ ` placeholder tokens. Neither build script edits the page — they
only swap the tokens for real paths, so there is one source of truth.

## Build

```powershell
powershell -ExecutionPolicy Bypass -File build-site.ps1
```

Output lands in `site/`: `index.html` plus `assets/`. Serve that folder from
anywhere — GitHub Pages, Netlify, Cloudflare Pages, or a plain web host.

To preview locally:

```powershell
cd site
python -m http.server 8000
# then open http://localhost:8000
```

`build.ps1` is the alternative: it base64-inlines every asset and produces one
`portfolio.html` you can email or open straight off disk. That file is ~10 MB
and is gitignored.

## Assets

Renders are produced headlessly so nothing depends on an open Blender session:

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"

# .blend
& $blender -b model.blend --factory-startup -P tools\shot.py -- out\name 1000

# .fbx (trailing argument is the file to import)
& $blender -b --factory-startup -P tools\shot.py -- out\name 1000 model.fbx
```

Renders come out as transparent PNG; crop to the alpha bounds and composite on
`#2E3238` before adding to `img/`.

Three things `tools/shot.py` works around, all real:

- Blender 5.1's bundled FBX importer **crashes on any embedded light** —
  `CyclesLightSettings` no longer has `cast_shadow`. It wraps `blen_read_light`.
- The importer leaves every material at **default grey**, so `tools/fbxcolor.py`
  reads the diffuse colours straight out of the binary FBX and reapplies them.
- Several source files ship **palette swatch strips** that dominate the framing.
  They are dropped, along with any flat plane covering most of the scene.

`tools/transcode.py` crops the editor chrome off a screen recording and
re-encodes it small enough to serve, using the FFmpeg that ships inside Blender.
H.264 rejects odd dimensions, so the output size is rounded to even and the
strip is scaled to it.

## Design

Single-theme dark, deliberately. The palette is sampled from the renders:
`#121417` ground, `#191D23` surface, `#E07C3C` amber, `#9FC7DA` ice,
`#E6DFD3` bone. Type is Archivo — expanded widths for headings — with IBM Plex
Mono for labels, spec tables and code. The layout is built like a technical
drawing sheet: hairline section rules with the label set into the rule, corner
tick marks, and field/value spec tables.
