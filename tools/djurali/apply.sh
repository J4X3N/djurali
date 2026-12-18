#!/bin/bash
# Regenerate Djurali data from dexdata.py + sprites.json and copy it into the game.
set -e
cd "$(dirname "$0")/../.."
python3 tools/djurali/gen.py . /tmp/djurali_out >/dev/null
cp /tmp/djurali_out/djurali_families.h src/data/pokemon/species_info/
cp /tmp/djurali_out/djurali_learnsets.h src/data/pokemon/
cp /tmp/djurali_out/DJURALI_DEX.md tools/djurali/
python3 - <<'PY'
p='src/data/graphics/pokemon.h'; t=open(p).read()
d=open('/tmp/djurali_out/djurali_graphics.h').read()
S,E="// ---- DJURALI GRAPHICS START ----\n","// ---- DJURALI GRAPHICS END ----\n"
t=t[:t.index(S)]+S+d+E+t[t.index(E)+len(E):]
open(p,'w').write(t)
PY
echo applied
