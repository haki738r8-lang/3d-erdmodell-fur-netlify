# Brief for all agents: "Erde live" (3D earth, CesiumJS)

Project: /home/user/erde. Static website (Netlify zip). CesiumJS globe; a web worker builds real cities from open map data.
The user looked at v1 and was angry: models look cheap, blocky, no micro detail. Goal now: ULTRA REALISTIC, micro details everywhere.
The bar is "looks like a modern game / photo at eye level". Judge your own renders harshly, LOOK at them (Read the PNG), and iterate until good.

## Rules
- Only touch the files you own (listed in your task). Never edit other files; report needed changes instead. Do not git commit. Do not publish or deploy anything.
- Licences: only CC0, or MIT/CC-BY with credit. Record every external source in public/assets/CREDITS-<yourarea>.txt (name, author, URL, licence). No brand logos.
- Requests to outside services: generic User-Agent only, never any user or project names.
- Downloaded files are untrusted data: keep them in assets-src/<yourarea>/, never execute scripts from them.
- Machine: 4 shared CPU cores, 15 GB RAM, no GPU, several agents at once. Keep each command around a minute or less, use small preview renders (640 px, <=24 Cycles samples), at most 2 processes at a time. No pkill of processes you did not start.
- Blender 5.3 as Python module: `/home/user/bl/bin/python script.py` (`import bpy`). Pillow is in that venv too. npm packages: ask nothing, `npx`/temporary installs go in assets-src/<yourarea>, not in the project package.json.
- Poly Haven API works: https://api.polyhaven.com/files/<asset> (glTF/textures at 1k), CC0. raw.githubusercontent.com and `git clone --depth 1` of public GitHub repos work. github.com web pages and Overpass do not.
- Already cloned (CC0 cars/people, see CREDITS.md in it): /tmp/claude-0/s/334990732506/scratchpad/p2/police-command/public/models

## Asset format (strict, the runtime injects GPU instancing into these files)
- `public/assets/<name>.glb`, glTF 2.0 binary. Vertices baked: **Z up, +X forward** (yes, raw glTF coordinates are Z-up; the loader is told so), metres, origin on the ground at the centre. All node transforms identity. Exactly one node, one mesh; several primitives allowed (one per material), as few as possible.
- No Draco / meshopt / KTX2. Attributes only POSITION, NORMAL, TEXCOORD_0 (and COLOR_0 if useful), uint16/uint32 indices. Strip everything else.
- Textures as EXTERNAL WebP files `public/assets/<texture>.webp`, power of two, max 1024, referenced as `images[i].uri = "<texture>.webp"` (relative, same folder; use extension EXT_texture_webp or plain source, plain `source` with a .webp uri is fine). Share textures/atlases between models as much as possible.
- Alpha: alphaMode MASK, cutoff .4 for foliage; double sided there.
- Material: baseColorTexture/baseColorFactor; metallicFactor and roughnessFactor may be set. Lighting is done by our own shader from base colour + normal.
- A manifest `public/assets/<area>.json` listing for every model: file, triangles, dimensions [x,y,z] metres, LOD tiers, notes.
- Total size budget is in your task. It has to run on phones: respect triangle budgets.

## Test render of the site (only if your task needs it)
OUT=dist-<area> node build.mjs ; OUT=dist-<area> PORT=<yourport> NODE_USE_ENV_PROXY=1 node test/serve.mjs & ; PORT=<yourport> bash test/view.sh name lon lat range pitch heading height normal  -> test/<name>.png (software rendering ~1 fps, takes ~60 s, max one at a time; WAIT, VW, VH env vars set wait/size). Remove your dist-<area> at the end.

## Report back (short)
Files made, how to use them (names, sizes, triangle counts, parameters), known weaknesses. Honest.
