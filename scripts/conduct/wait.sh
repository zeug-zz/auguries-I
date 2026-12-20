#!/bin/zsh
set -u
seconds=${1:-40}
seq=$(python3 -c 'import json; from pathlib import Path; p=Path("tmp/dissolution/state.json"); print(json.loads(p.read_text()).get("cue", {}).get("seq", "") if p.exists() else "")' 2>/dev/null || print '')
elapsed=0
while (( elapsed < seconds )); do
  sleep 1
  elapsed=$((elapsed + 1))
  current=$(python3 -c 'import json; from pathlib import Path; p=Path("tmp/dissolution/state.json"); print(json.loads(p.read_text()).get("cue", {}).get("seq", "") if p.exists() else "")' 2>/dev/null || print '')
  if [[ -n "$current" && "$current" != "$seq" ]]; then
    name=$(python3 -c 'import json; from pathlib import Path; d=json.loads(Path("tmp/dissolution/state.json").read_text()); print(d.get("cue", {}).get("name", ""))' 2>/dev/null || print '')
    print "cue $name seq $current"
    exit 0
  fi
done
print timeout
