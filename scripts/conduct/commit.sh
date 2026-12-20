#!/bin/zsh
set -e
cd "$(dirname "$0")/../.."
S=tmp/conduct/snapshot.json; L=docs/dissolution-allowlist.json; R=tmp/dissolution/ring-live-2026-12-15-routing.json
B="tmp/dissolution/$1-$2"
python3 -m euterpe.macro_tick commit --snapshot "$S" --allowlist "$L" --routing "$R" --moves "$B-moves.json" --results "$B-results.json"
