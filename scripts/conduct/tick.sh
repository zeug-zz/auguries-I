#!/bin/zsh
# Refresh tmp/conduct/snapshot.json from Live via Ableton MCP before each tick.
# usage: tick.sh <run> <tick-label> <moves-list.json>
set -e
cd "$(dirname "$0")/../.."
S=tmp/conduct/snapshot.json; L=docs/dissolution-allowlist.json; R=tmp/dissolution/ring-live-2026-12-15-routing.json
B="tmp/dissolution/$1-$2"
python3 -m euterpe.macro_tick brief --snapshot "$S" --allowlist "$L" --routing "$R" > "$B-brief.json"
python3 - "$B" "$3" <<'PY'
import json,subprocess,sys
from pathlib import Path
b,mf=sys.argv[1],sys.argv[2]
br=json.load(open(b+'-brief.json'))
moves=json.load(open(mf))
moves += br['augury'].get('prescribed_moves') or []
Path(b+'-moves.json').write_text(json.dumps({'schema':'euterpe.macro-moves/1','tick':br['tick'],'moves':moves}))
Path(b+'-results.json').write_text('[]')
region = str(br['state']['region'])
line = ['tick', str(br['tick']), 'augury', str(br['augury'].get('outcome')), str(br['augury'].get('rupture')), 'tempo', str(br['tempo'].get('action')), str(br['tempo'].get('new_bpm')), 'index', str(round(br['state']['index'],3)), 'region', region]
if 'mic_stalled' in br:
    line += ['mic_stalled', str(br['mic_stalled'])]
print(' '.join(line), flush=True)
subprocess.run([sys.executable, '-m', 'euterpe.movement_cards', region], check=False)
PY
python3 -m euterpe.macro_tick validate --snapshot "$S" --allowlist "$L" --routing "$R" --moves "$B-moves.json" > "$B-validation.json"
cat "$B-validation.json"; echo
