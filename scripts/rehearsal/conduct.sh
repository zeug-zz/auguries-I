#!/bin/zsh
# Rotates vocaliser presets every 25 s. Touch tmp/euterpe-voc/hold to take manual control. Cap 60 min.
dir=${0:A:h}; repo_root=${dir:h:h}; end=$(( $(date +%s) + 3600 ))
analysis_steer=${EUTERPE_ANALYSIS_STEER:-0}
presets=(
'voice=Fred mode=sprech pbas_lo=30 pbas_hi=76 rate_lo=80 rate_hi=260 pmod=100 volm=0.3 gap_ms=700 words=4'
'voice=Zarvox mode=vowel pbas_lo=28 pbas_hi=50 rate_lo=45 rate_hi=60 pmod=0 volm=0.3 gap_ms=400 words=3'
'voice=Albert mode=sprech pbas_lo=40 pbas_hi=90 rate_lo=60 rate_hi=320 pmod=180 volm=0.3 gap_ms=500 words=3'
'voice=Whisper mode=noise pbas_lo=30 pbas_hi=60 rate_lo=120 rate_hi=440 pmod=0 volm=0.3 gap_ms=900 words=3'
'voice=Ralph mode=sprech pbas_lo=20 pbas_hi=45 rate_lo=60 rate_hi=140 pmod=60 volm=0.3 gap_ms=900 words=2'
'voice=Trinoids mode=sprech pbas_lo=35 pbas_hi=80 rate_lo=90 rate_hi=300 pmod=120 volm=0.3 gap_ms=600 words=3'
'voice=Kathy mode=vowel pbas_lo=50 pbas_hi=80 rate_lo=40 rate_hi=55 pmod=0 volm=0.3 gap_ms=300 words=2'
'voice=Junior mode=noise pbas_lo=60 pbas_hi=90 rate_lo=200 rate_hi=480 pmod=0 volm=0.3 gap_ms=700 words=4'
'voice=Fiona mode=sprech pbas_lo=30 pbas_hi=60 rate_lo=70 rate_hi=130 pmod=40 volm=0.3 gap_ms=900 words=4'
'voice=Stephanie mode=sprech pbas_lo=35 pbas_hi=65 rate_lo=60 rate_hi=120 pmod=40 volm=0.3 gap_ms=1000 words=3'
'voice=Zoe mode=sprech pbas_lo=40 pbas_hi=70 rate_lo=65 rate_hi=125 pmod=40 volm=0.3 gap_ms=900 words=4'
)
texts=('Tyger Tyger burning bright in the forests of the night' 'What immortal hand or eye could frame thy fearful symmetry' 'In what distant deeps or skies burnt the fire of thine eyes' 'When the stars threw down their spears and watered heaven with their tears')
i=0
while (( $(date +%s) < end )); do
  grep -q '^state=stop' $dir/steer.txt 2>/dev/null && break
  if [[ ! -e $dir/hold ]]; then
    p=${presets[$(( i % ${#presets} + 1 ))]}; t=${texts[$(( (i / 2) % ${#texts} + 1 ))]}
    analysis_note=disabled
    if { print state=run; print "out=blackhole"; for kv in ${=p}; print $kv; print "text=$t"; } > "$dir/steer.tmp"; then
      if [[ $analysis_steer == 1 && -f "$repo_root/tmp/live-analysis/feature-summary.json" ]]; then
        analysis_note=unchanged
        if [[ ! -e "$dir/steer.tmp2" && ! -L "$dir/steer.tmp2" ]]; then
          analysis_note=$(cd "$repo_root" && PYTHONDONTWRITEBYTECODE=1 python3 -m euterpe.steering_overlay --preset "$dir/steer.tmp" --summary "$repo_root/tmp/live-analysis/feature-summary.json" --out "$dir/steer.tmp2" 2>/dev/null)
          if [[ -f "$dir/steer.tmp2" ]]; then
            mv "$dir/steer.tmp2" "$dir/steer.tmp"
          else
            analysis_note=unavailable
          fi
        else
          analysis_note=temp-in-use
        fi
      elif [[ $analysis_steer == 1 ]]; then
        analysis_note=no-summary
      fi
      mv "$dir/steer.tmp" "$dir/steer.txt"
    fi
    print "$(date +%T) preset $(( i % ${#presets} + 1 )): ${p%% mode*} analysis=$analysis_note" > "$dir/conductor.txt"
    (( i++ ))
  fi
  sleep 25
done
