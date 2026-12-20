# Sound design, channels, and CC control

This is a source-grounded guide to the intended sound roles and control ranges,
not a report that a particular Live set, sample, voice, or hardware route was
audibly tested. The set description defines the reconstruction; the allowlist
defines macro moves; the engine and Max sources define emitted notes, CCs, and
sampler triggers. A MIDI mapping recorded in the docs is not proof that the
same mapping is present in a current Live set. Sources reviewed include
`euterpe/score_osc.py`, `euterpe/meso_core.py`, `euterpe/meso_protocol.py`,
`euterpe/voice_engine.py`, `euterpe/blake_voice.py`,
`scripts/max/gen_euterpe_listen.py`, generated `max/euterpe-listen.maxpat`,
`max/euterpe_sampler.js`, `docs/dissolution-set.json`,
`docs/dissolution-allowlist.json`, `docs/dissolution-engine.md`,
`docs/midi-learn.md`, `goals/rehearsal.md`, the choir README/manifest,
the 10 December choir-jam note, and `docs/audio-material-readiness.md`.

## Three different kinds of number

- The `index` in `docs/dissolution-set.json` is a zero-based Live/MCP **track
  index**. It is not a MIDI channel or a CC number.
- **MIDI note channels** 1–6 carry the note map. This release's Max IAC output
  is `IAC Driver Euterpe`; Live displays that locally named bus as
  `IAC Driver (Euterpe)`.
- **CCs** are emitted on MIDI channel 16. The Max listener loads channel 16 for
  `ctlout`; feature CCs 102–106 originate in Max, while Meso emits the other
  score CCs.
- The reference audio device is **BlackHole 16ch**. It is an audio loopback
  device, separate from the IAC MIDI bus.

The role table below follows the exact role IDs and names in the set and
allowlist. `—` means the set does not assign that role a note channel. Returns
are resolved as return tracks by name, not by an index in the `tracks` array.

| Allowlist role | Set track index and name | Sound / signal role | Note channel or route |
|---|---|---|---|
| `auguries_mnemosyne` | 0 · Auguries · Mnemosyne | Audio memory layer; Grain Delay and Spectral Resonator; feeds Bus · Memory. | —; clip role |
| `program_bus` | 1 · Auguries · Program Bus | Main program sum and limiter. Protected; not a conductor target. | — |
| `auguries_cues` | 2 · Auguries · Cues | MIDI helper/cue track; All Ins, no output. | No IAC channel specified |
| `auguries_voice` | 3 · Auguries · Voice | Audio voice layer with EQ and Vocoder; feeds Bus · Voice. | —; clip role |
| `lottery_in` | 4 · Auguries · Lottery In | Room input, muted, monitoring off, Sends Only. Protected; never map or move. | — |
| `auguries_choir` | 5 · Auguries · Choir | Audio layer with Hybrid Reverb; feeds Bus · Voice. | —; clip role |
| `karen` | 6 · Euterpe · Karen | Dialogue-only voice track in the rehearsal instructions; do not fire or move in performance. | — |
| `voice` | 7 · Euterpe · Vocaliser | Local voice stream through Vocoder, Spectral Resonator, Grain Delay, Spectral Time, and Hybrid Reverb; feeds Bus · Voice. | —; IAC channel 3 is a Spectral Resonator side-chain, not voice audio |
| `drone` | 8 · Dissolve · Drone | Sustained pitch-following pad and Vocoder carrier. | 1 |
| `choir` | 9 · Dissolve · Choir | Meso's pitch-following choir sampler, with a Live note stream and a logical Max sampler trigger. | 2 |
| `choir_rhythm` | 10 · Dissolve · Choir Rhythm | Monitoring-off clip-playing twin of the choir sampler/reverb. | No IAC channel specified; clip/rhythm role |
| `resonator_midi` | 11 · Dissolve · Resonator MIDI | MIDI source for Spectral Resonator side-chains on Vocaliser and Mnemosyne ring; no direct audio output. | 3 |
| `slices_a` | 12 · Dissolve · Slices A | Set row has Simpler; current Meso sampler role is logical channel 4 over OSC to Max. | 4 (logical Max sampler, not a Meso Live-note stream) |
| `slices_b` | 13 · Dissolve · Slices B | Set row has Simpler; current Meso sampler role is logical channel 4 over OSC to Max. | 4 (logical Max sampler, not a Meso Live-note stream) |
| `gate_mod` | 14 · Dissolve · Gate | MIDI gate pulse for side-chain use; Sends Only, silent by design as a sound source. | 5 |
| `grain` | 15 · Dissolve · Grain | Set row has Simpler; current Meso sampler role is logical channel 6 over OSC to Max. | 6 (logical Max sampler, not a Meso Live-note stream) |
| `mnemosyne_ring` | 16 · Dissolve · Mnemosyne ring | Audio clip/ring return into Bus · Memory; may take channel-3 resonator side-chain MIDI. | — |
| `output_tap` | 17 · Dissolve · Output tap | Program Bus post-mixer analysis tap. Protected; not a conductor target. | — |
| `return_reverb` | A-Reverb · return track | Reverb return into Auguries · Program Bus. | — |
| `return_delay` | B-Delay · return track | Delay return into Auguries · Program Bus. | — |
| `slices_audio` | 22 · Dissolve · Slices | Audio return from Max sampler into Bus · Memory; owner enables Live Ext. In 17/18. | Audio input, not MIDI channel 4 |

`Bus · Voice`, `Bus · Memory`, `Stem · Voice`, and `Stem · Memory` are
supporting audio tracks (indices 18–21), not allowlist roles. The documented
stem outputs are 3/4 and 5/6; Main uses 1/2. Those names describe intended
routes, not verified physical connections.

### Important channel-4/channel-6 distinction

`score_osc.py` names channels 4 and 6 as `slices` and `grain`, and the set map
labels the corresponding MIDI tracks Ch. 4 and Ch. 6. Current `MesoCore` does
not send note events on those channels: it sends bounded `/eu/sampler/slice`
OSC triggers to Max. The Live Simplers named in the set map are not the
runtime sample source. Max returns sampler audio on BlackHole 16ch channels
5–6 to the separate `slices_audio` track (index 22, Ext. In 17/18). Do not
treat BlackHole/Live audio channel numbers as MIDI channels.

## Sound recipes by family

These are performance recipes using documented roles, not claims that a
particular instrument or sound is loaded.

- **Drone and resonator:** Let channel 1 hold the accepted pitch as a quiet
  anchor. For a wider or more unstable phrase, move the allowlisted pad
  `Spread`, `Detune`, `Filter Freq`, `Filt < LFO`, `L 1 Rate`, or `Shaper Amt`
  in bounded steps; use a long 64–128 beat gesture only on Drone or Choir and
  only when the `EUT gestures` scene is present. Channel 3 supplies MIDI
  side-chain notes to the Vocaliser and ring resonators; it is not an
  independent audio voice. Return to a narrower/softer Drone for the coda.
- **Natural and robotic voice:** The voice engine's natural instrument voices
  are Fiona, Stephanie, and Zoe; they force whole-line delivery and use the
  engine's 0.7 rate scale. Its synthetic instrument palette is Fred, Zarvox,
  Albert, Whisper, Ralph, Trinoids, Kathy, Junior, Bad News, Cellos, Organ,
  Bells, Boing, Bubbles, Deranged, Good News, Hysterical, Pipe Organ,
  Princess, Superstar, and Bahh. Availability is the locally installed subset,
  not a portable promise. Use whole lines on `Euterpe · Vocaliser`; let
  `Auguries · Voice` answer with robotic syllables, phonemes, cut-ups, or noise.
  `Euterpe · Karen` is dialogue-only in the rehearsal instructions.
- **Choir:** When the exact local vowel assets are cleared and the performer
  enables the choir layer, use sustained vowels as a bed beneath voice or
  memory. The clip-playing `choir_rhythm` twin uses Sample Selector 0–63 for
  sustained vowels and 64–127 for short syllables, as documented in the
  rehearsal guide. Use the twin for clips; keep the pitch-following `choir`
  role for meso notes, filters, and gestures.
- **Memory and grains:** Use the Mnemosyne ring for a longer checked fragment,
  then let Slices A/B or Grain return shorter excerpts as rhythmic answers.
  Slices (logical channel 4) select ordered chunks below index 0.3 and
  lot-selected material at/above it; Grain (channel 6) favors fragment slots.
  Meso chooses normalized start, duration, reversal, transpose, and gain. The
  current Meso slice lengths are 0.06–0.30 of a source for channel 4 and
  0.03–0.08 for channel 6; maximum generated gains are 0.60 and 0.51
  respectively. Max fades each slice over at most 5 ms. Keep the ring short
  enough to avoid a build-up when clips loop.
- **Space and decay:** Send a source to A-Reverb for a bloom or B-Delay for a
  repeat; shape the return device directly only within its allowlist. Keep
  delay feedback at or below the rehearsal limit and do not use the returns as
  clip tracks. Do not change Program Bus, input, routing, monitoring, mute,
  master, or output-tap controls.

### Bounded macro controls

These are the `dissolution-allowlist.json` move bounds, not saved MIDI-map
endpoints. The broad fader ceiling is 0.8 with upward moves limited to 0.1 per
move for each allowlisted fader role: `drone`, `choir`, `choir_rhythm`,
`slices_a`, `slices_b`, `voice`, `mnemosyne_ring`, `gate_mod`,
`resonator_midi`, `auguries_choir`, `auguries_mnemosyne`, `auguries_voice`,
`auguries_cues`, and `grain`. The rehearsal guide imposes the stricter
Mnemosyne-ring fader ceiling of 0.5. Roles absent from that fader list have no
allowlisted fader move.

Allowlisted source sends have maximum 0.8 and maximum step 0.15. Send A roles
are `voice`, `drone`, `choir`, `choir_rhythm`, `slices_a`, `slices_b`,
`mnemosyne_ring`, `auguries_choir`, `auguries_mnemosyne`, `auguries_voice`,
and `grain`. Send B roles are the same except `choir` is absent. A source send
is not the same as a CC destination mapping: the older CC 9 owner record
includes Choir Send B despite its absence from the allowlist. Do not infer that
a MIDI assignment is allowed by the macro validator. For rehearsal, keep
Mnemosyne-ring sends and source sends into B-Delay at or below 0.7, ring Grain
Delay Feedback at or below 0.5, and return-delay Feedback at or below 0.3.

Useful device ranges for recipes (minimum–maximum; maximum step):

| Role / device | Allowed parameter ranges |
|---|---|
| `drone` · Fat Heavy Drone Pad | Filter Freq 0–0.6 (0.08); Filter Res 0–0.5 (0.1); Filter Drive 0–4 (1); Spread 0–40 (10); Detune −10–10 (4); Filt < LFO 0–20 (5); L 1 Rate 0.05–0.6 (0.15); Shaper Amt 0–20 (5); Pitch < LFO 0–0.25 (0.08); Ve Attack 0–0.8 (0.15); Ve Release 0–0.9 (0.15). |
| `mnemosyne_ring` · Grain Delay / Spectral Resonator / Hybrid Reverb | DryWet 0–1 (0.15), Pitch −12–12 (3), Spray 0–1 (0.15), Feedback 0–0.5 (0.1); Resonator Decay 0–0.6 (0.15), Transpose −12–12 (3); Hybrid Decay 0–0.6 (0.15), Size 0–1 (0.15). |
| `auguries_mnemosyne` · Grain Delay / Spectral Resonator | DryWet 0–1 (0.15), Spray 0–1 (0.15), Pitch −12–12 (3), Feedback 0–0.5 (0.1); Resonator Decay 0–0.6 (0.15). |
| `auguries_choir` · Hybrid Reverb | Decay 0–0.6 (0.15). |
| `voice` · Grain Delay / Spectral Time / Hybrid Reverb | Feedback 0–0.7 (0.05); Spectral Time Frozen 0–1 (1); Hybrid Decay 0–1 (0.15). |
| `choir` | Sampler Sample Selector 0–127 (127); Filter Freq 0.2–1 (0.1); Filter Res 0–0.8 (0.1); Ve Attack 0–0.8 (0.15); Ve Release 0–0.9 (0.15). |
| `choir_rhythm` | Sampler Sample Selector 0–127 (127); Filter Freq 0.2–1 (0.1); Ve Attack 0–0.8 (0.15); Ve Release 0–0.9 (0.15). |
| `slices_a`, `slices_b`, `grain` · set-map Simpler parameters | Filter Freq 0.2–1 (0.1); Filter Res 0–0.8 (0.1); Ve Attack 0–0.6 (0.15); Ve Release 0–0.8 (0.15); S Start 0–0.9 (0.3); S Length 0.1–1 (0.3); Transpose −12–12 (7). These are Live device bounds only, not the actual Max OSC slice bounds above. |
| `return_reverb` · Reverb | Decay Time 0–0.5 (0.1); Room Size 0–0.8 (0.1); Dry/Wet 0–0.8 (0.15). |
| `return_delay` · Delay | Feedback 0–0.5 (0.1), further limited to 0.3 in rehearsal; Dry/Wet 0–0.7 (0.15). |

For every parameter, the first number pair is the allowlisted range and the
number in parentheses is `max_step`. The JSON is authoritative for omitted
parameters. In particular, the `drone` allowlist contains EQ Eight
`4 Frequency A` 0.53–0.78 (step 0.08) and `4 Gain A` −15–0 dB (step 5), but
the set description lists only Fat Heavy Drone Pad on the Drone track.

## Note channels

| Ch. | Engine role | Current behavior and Live target |
|---:|---|---|
| 1 | `drone` | Drone notes to Dissolve · Drone (track index 8); also the documented Vocoder carrier. |
| 2 | `choir` | Pitch-following note events plus a Max sample trigger when a ready choir slot exists; Dissolve · Choir is track index 9. |
| 3 | `resonator` | Note source for the Vocaliser and Mnemosyne-ring Spectral Resonator MIDI side-chains; target track index 11. |
| 4 | `slices` | Logical Max sampler channel, sent over OSC; not a Meso note stream for the Live Simplers. |
| 5 | `gate` | Live side-chain gate note pulses; trigger pitch is MIDI 36. |
| 6 | `grain` | Logical Max sampler channel, sent over OSC; not a Meso note stream for the Live Simpler. |

The older owner mapping record (8 December) records Ch. 1, 3, and 5 as PASS;
Ch. 2 as UNVERIFIED; and Ch. 4 and 6 as UNVERIFIED. Those are dated records,
not fresh playback checks. The current engine implements sampler triggers on
2/4/6, but readiness and audible output still depend on local assets and
owner-verified routing.

## CC map (all on channel 16)

Current raw CC output is shown below. “Owner record” refers to the historical
mapping table in `docs/dissolution-engine.md`; it is not a claim about a current
Live set. Max feature CC inputs are reserved from Meso's generic CC encoder.

| CC | Meaning / source | Current engine output | Documented Live target / status |
|---:|---|---|---|
| 8 | `send_a` · Meso | `round((1 − index) × 127)`, after runaway scaling; raw ceiling 127. | Owner record: Send A on Drone, Choir, Vocaliser, and Mnemosyne ring; historical PASS. |
| 9 | `send_b` · Meso | `round(4 × index × (1 − index) × 127)`, after runaway scaling; actual ceiling 90. | Same four Send B targets in owner record; historical PASS. The broad send allowlist max is 0.8; the old MIDI guide suggests 0–60%, and rehearsal notes the CC 9 code cap of 90. Saved Live endpoints are not present here. |
| 10 | `send_c` · Meso | `round(index × 127)`, after runaway scaling; ceiling 127. | Optional/unmapped in owner record; the set/allowlist do not establish a Send C destination. |
| 11 | `send_d` · Meso | `round(index² × 127)`, after runaway scaling; ceiling 127. | Optional/unmapped in owner record; the set/allowlist do not establish a Send D destination. |
| 15 | `region_kleros` · Meso | One-hot region marker: 127 when active, otherwise 0. | Optional/unmapped; no Live target verified. |
| 16 | `region_mnemosyne` · Meso | One-hot region marker: 127 when active, otherwise 0. | Optional/unmapped; no Live target verified. |
| 17 | `region_auguries` · Meso | One-hot region marker: 127 when active, otherwise 0. | Optional/unmapped; no Live target verified. |
| 18 | `region_fearful_symmetry` · Meso | One-hot region marker: 127 when active, otherwise 0. | Optional/unmapped; no Live target verified. |
| 19 | `region_a_grain_of_sand` · Meso | One-hot region marker: 127 when active, otherwise 0. | Optional/unmapped; no Live target verified. |
| 102 | `loudness` · Max feature | Loudness −120…6 dBFS scaled to 0–127. | Owner record: Mnemosyne-ring Spectral Resonator Decay; historical PASS. |
| 103 | `brightness` · Max feature | Brightness 0…24,000 Hz scaled to 0–127. | Owner record: Drone pad filter; historical PASS. Exact current Live mapping is not exposed. |
| 104 | `density` · Max feature | Density 0…20 onsets/s scaled to 0–127. | Owner record: Mnemosyne-ring Grain Delay Spray; historical PASS. |
| 105 | `onset` · Max feature | Onset 0–1 scaled to 0–127. | Optional/unmapped in owner record. |
| 106 | `salience` · Max feature | Pitch salience 0–1 scaled to 0–127. | Owner record: Vocaliser Spectral Resonator Dry/Wet; historical PASS. This exact parameter is not a macro-allowlist entry. |
| 107 | `dissolution` · Meso | `min(95, round(index × 127))`; **actual raw output ceiling 95**, not 127. | Owner record lists direct Vocaliser Spectral Time Dry/Wet + Hybrid Reverb Decay and ring Grain Delay Feedback + Spectral Time Dry/Wet; historical PASS only. Saved Live ranges remain unverified. |
| 108 | `damping` · Meso | `round(room_damping × 127)` only outside cleaned-evidence mode while a raw room response is fresh; otherwise no new value. | Owner record: Vocaliser Hybrid Reverb damping/tone; historical PASS, exact parameter/endpoints not specified. |
| 109 | `self_echo` · Meso | 127 while the guarded self-echo condition is active, otherwise 0. | Owner record: ring Grain Delay Random Pitch; historical PASS. |
| 110 | `lot_pulse` · Meso | A 127 then 0 pulse for a deterministic lot. | Optional/unmapped in owner record. |
| 111 | `rotation_phase` · Meso | Rotation phase ramp, capped at **70**. | Owner record: Spectral Resonator Mod Rate on Vocaliser and ring; historical PASS. This is not a Drone EQ frequency CC. |
| 112 | `drone_shade` · Meso | Emitted on region entry from Kleros 30, Mnemosyne 50, Auguries 80, Fearful Symmetry 127, A Grain of Sand 15, multiplied by the runaway factor. No separate CC 112 ceiling is configured; the MIDI value domain is 0–127. | Intended target is Drone EQ Eight band-4 Gain, but the owner mapping record is PENDING and the set description has no Drone EQ Eight. Do not treat the target or −15–0 dB mapping endpoints as verified. |

The `CC 107` row in the high-level MIDI table of `docs/dissolution-engine.md`
says “every role's Dissolve rack Macro 1.” The set description explicitly says
Dissolve racks are not used and CC 107 is mapped directly to chain parameters;
the owner record also names direct chain parameters. This guide follows the
set-specific direct-mapping instruction, not the rack row. The 40–90% and
20–60% figures in `docs/midi-learn.md` are suggested Live mapping ranges; they
do not change the engine's CC 107 ceiling of 95 or establish current Live
endpoints.

`docs/midi-learn.md` describes saying “learn 107” and using the generated
`/eu/learn` sweep. The engine guide says that generated learn mode was
unreliable while feature CCs stream and recommends the owner's standalone
`ctlout` stream patch with the main patch's IAC output closed. Follow that
documented method for owner mapping; do not infer a mapping from these tables.
The direct MIDI map is separate from macro allowlist checks, so leave faders,
gains, Program Bus, input, monitoring, routing, and kill unmapped.

## Samples, rights, and unresolved source status

The Max sampler source defines two Blake-render slots, six fragment slots, and
three exact vowel slots. Its limits are 16 MiB/60 seconds per Blake render,
4 MiB/9 seconds per fragment, and 4 MiB/10 seconds per vowel; a slot plays
only after a successful readiness acknowledgement. The fixed sampler inventory
does not mean those files are included, cleared, loaded, or audible. The edition
contains no voice renders, choir WAVs, room recordings, or sample pack.

There is a choir revision/approval conflict that must not be collapsed into a
single claim: the 10 December jam note says the owner approved the choir and
describes auditioned ~7.5-second 48 kHz/24-bit vowels; the current
`choir.json` records 5-second 48 kHz/24-bit renders dated 9 December, while
`assets/choir/README.md` says those assets are still pending audible approval
and the audio-readiness note leaves playback disabled. That readiness note
also describes an older 22.05 kHz/16-bit, roughly 0.3-second candidate set,
which does not match the current manifest. The exact approved audio revision
and distribution rights are unresolved. Keep the choir assets out of the
edition and leave the choir layer resting until the owner reconciles that
identity and grants the required rights.

Use only owner-created or individually rights-cleared local sources, with
performer consent where applicable. Local rendering, local availability, or
approval to use a sound in one performance is not publication permission. No
replacement sample or voice is cleared by this guide; if a local source's
identity, consent, or rights are unknown, leave that sample layer inactive
rather than substituting third-party material.

Two further source differences remain visible: `docs/dissolution-engine.md`
describes choir transposition as within ±12 semitones, while current
`MesoCore` chooses the shortest pitch-class offset (−6 through +5); and its
sampler route is implemented in code but does not verify a Live audio path.
`docs/audio-material-readiness.md` also says local voice playback was not
audibly tested, so the voice recipe describes the implemented local voice
engine, not a verified route to performers or PA.
