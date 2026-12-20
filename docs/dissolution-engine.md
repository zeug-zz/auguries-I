# Dissolution engine

One dissolution index, from 0 (theme) to 1 (dissolved), governs every layer. Three tiers run at different speeds: micro in Max, meso in Python, and macro in Euterpe through the single Ableton MCP client. Shared state lives in files under `tmp/dissolution/`.

Meso atomically checkpoints score state and restores a valid `state.json` for up to `max_state_age_seconds` (default 1800 s, configurable in `config.json`). It rebases elapsed times from `updated_at_unix`, sends all-notes-off at startup, and never resumes held notes or the prior Max cue-sequence epoch.

## Studio set

The live roles resolve to Dissolve · Drone, Dissolve · Choir, Dissolve · Choir Rhythm, Euterpe · Vocaliser, Dissolve · Slices (audio sampler), Dissolve · Mnemosyne ring, Auguries · Lottery In, Dissolve · Gate, Dissolve · Resonator MIDI, Auguries · Program Bus and Dissolve · Output tap. Choir Rhythm is a monitoring-off duplicate for clips; Choir remains meso's pitch-following role. Slices A/B and Grain are active rhythm tracks. The reproducible set description is [docs/dissolution-set.json](dissolution-set.json); the real bounded macro allowlist is [docs/dissolution-allowlist.json](dissolution-allowlist.json). After rebuilding, the owner must apply the UI-only Vocoder carrier, Spectral Resonator MIDI side-chain, Live output configuration, IAC input/output and direct CC 107 mapping steps recorded in the set description.

`Dissolve · Slices` is Live API track index 22. The owner enables Ext. In 17/18
in Live's Input Config for BlackHole 5–6, the output of Max's sampler
(`dac~ 15 16`); the track monitors In and routes through its processing rack to
Bus · Memory → Program Bus. No Live track may target Ext. Out 15/16, which would
feed BlackHole 5–6 back into the sampler.

Voice and memory sources feed Bus · Voice and Bus · Memory, with Stem · Voice and Stem · Memory taps limited before their Ext. Out 3/4 and 5/6 feeds. Both return tracks feed the Auguries · Program Bus. The owner-patched Tascam takes USB returns 3/4 and 5/6 on channels 3/4 and 5/6, kept out of the PA mix; Main routes through Ext. Out 1/2 to Tascam 9/10.

## Score and chance ledger

Each region has an index band and tendency:

| Region | Band | Tendency |
|---|---|---|
| Kleros | 0.70–0.95 | Holds high |
| Mnemosyne | 0.25–0.75 | Down, then up |
| Auguries | 0.05–0.60 | Rises |
| Fearful Symmetry | 0.40–0.90 | Rises to a peak |
| A Grain of Sand | 0.80–1.00 | Rises to 1 |

The index glides at no more than 0.02 per second; a region-change glide uses at least 10 seconds. Cues are `next`, `prev`, `freeze`, `silence`, `denser`, `sparser` and `end`; `next`/`prev` execute only from accepted Mira operator cues. Macro state is stale after 120 seconds without a macro tick.

Lots are deterministic: SHA-256 of `seed|tick|quantised frame`, with frame values quantised to three decimal places. Without a frame, the lot is seed-only. Augury rates per tick are Kleros 0.02, Mnemosyne 0.04, Auguries 0.06, Fearful Symmetry 0.08 and A Grain of Sand 0; auguries have a 120-second minimum gap. The rupture set is `silence`, `reveal_line`, `reverse_index`, `lone_fragment` and `register_leap`. Ledger kinds are `lot`, `considered`, `index`, `region`, `action`, `augury`, `rejected`, `tempo`, `capture` and `status`. Ledger write failures are reported but never stop the score.

On a successful lot, `macro_tick brief` supplies concrete `augury.prescribed_moves`; each carries `mode: "cast"` and its `augury_tick`, and the conductor must include every prescribed move in that same tick's moves file before validation and commit. The mappings are: `silence` → the `silence` cue (with a 10-second pause and `sparser` resume hint); `reveal_line` → `speak` (which advances `speak_seq` and renders one whole line); `reverse_index` → a maximum-size index nudge opposite the regional tendency (Mnemosyne reverses its sign halfway through its down-then-up arc); `lone_fragment` → the most recent state-checked fragment in the next empty configured Mnemosyne ring slot; and `register_leap` → the current allowed pitch set, or drone pitch class, shifted by 5 or 7 semitones deterministically from the lot. A missing checked fragment, unavailable ring/capture route, frozen or silenced state, or END coda yields no prescription with an `unavailable_reason`. Commit records each successful rupture once as `executed` or `skipped`, including the rupture and tick.

### Advisory pacing and operator transitions

The 20- and 30-minute marks are rehearsal pacing guideposts, not a show clock or
duration requirement. Crossing either mark does not transition the region, cut
off music, or issue a Live transport command; the existing within-region score
and index trajectory continues unchanged. Normal tempo follow remains
independent and does not take a landmark as input. No elapsed-time transition
or cutoff timer is added.

Mira `NEXT` and `PREV` are the only executable region transitions. A macro may
mention a suggested transition in its chat, but `next`/`prev` are not in its
executable cue vocabulary and are rejected if they arrive in an older or direct
macro inbox. To follow a suggestion, the operator presses the matching Mira
button; the operator may instead press either button at any time to steer the
form. An accepted Mira transition wins a same-loop conflict, and a rejected
macro suggestion is consumed rather than deferred to a later tick. There is no
model-writable confirmation flag.

A 10 Dec owner record notes approval for a choir layer, but the exact asset revision and distribution rights remain unresolved; approval does not automatically start playback. The live performer decides
whether to use the choir via its explicit `choir` layer flag. Pacing landmarks
do not change that flag or trigger channel-2 choir returns. Record the actual
20/30-minute and operator-transition outcomes in the rehearsal report after the
isolated live rehearsal; software tests are not live verification.

## Rotations and erosion

The rotation palette is golden, Cedra (approximately 0.617006), silver, or a free value in [0.600, 0.636] or its mirror [0.364, 0.400], cast from lots. Erosion uses continued-fraction convergents; golden's sequence is 1/2, 2/3, 3/5, 5/8, 8/13, 13/21, 21/34, 34/55 and 55/89, followed by the irrational target. Cedra near-period denominators are 2, 3, 5, 8, 13, 47, 1376 and 1423.

Below the 0.3 erosion threshold, use a simple fraction with exact period q. Above it, advance one convergent level at a time, at least 30 seconds apart, up to the irrational target. Gates follow `{nθ+φ} < density`; fractions use exact integer arithmetic. Velocity follows x, the rotation value. No two layers share `(θ, φ)`.

Musically, the theme is a short periodic pulse; as dissolution rises, its period stretches toward infinity.

## Tempo follow

In manual mode the target is `manual_bpm`; otherwise it is the verified tempo. Each macro tick may change Live's current tempo by at most 2%. Following stops within the 0.5 BPM deadband. The operator range defaults to 40–200 BPM. Tempo is frozen during capture; with no target, it does not change. The tempo source is operator-owned and is never chosen by the model.

Tempo ledger records contain `t`, `source`, `target`, `previous`, `new` and `action`.

## IAC MIDI map v1

The owner renames IAC Bus 1 to **Euterpe** in Audio MIDI Setup › MIDI Studio › IAC Driver. Max uses the port `IAC Driver Euterpe`. Enable that port in Live › Settings › Link/Tempo/MIDI as an Input with **Track** and **Remote** ON. Live's **Output** to the IAC bus MUST stay OFF to prevent a MIDI loop.

### Note channels

| Ch | Role | Suggested Live target |
|---|---|---|
| 1 | drone | Drone instrument (also the Vocoder carrier) |
| 2 | choir | Max sampler over meso OSC; optional manually loaded Live Sampler |
| 3 | resonator | Resonator MIDI track feeding Spectral Resonator MIDI side-chains (Voice, Mnemosyne) |
| 4 | slices | Max sampler over meso OSC |
| 5 | gate | Gate/mod track envelope triggers |
| 6 | grain | Max sampler over meso OSC |

Channels 2, 4 and 6 are logical Max sampler roles, not MIDI notes for Live's
Simpler devices. Channel 5 remains the Live side-chain gate source.

### Control CCs (channel 16)

| CC | Meaning | Source | Suggested Live target |
|---|---|---|---|
| 8 | `send_a` | meso | Send A |
| 9 | `send_b` | meso | Send B |
| 10 | `send_c` | meso | Send C |
| 11 | `send_d` | meso | Send D |
| 15 | `region_kleros` | meso | Kleros region marker/macro |
| 16 | `region_mnemosyne` | meso | Mnemosyne region marker/macro |
| 17 | `region_auguries` | meso | Auguries region marker/macro |
| 18 | `region_fearful_symmetry` | meso | Fearful Symmetry region marker/macro |
| 19 | `region_a_grain_of_sand` | meso | A Grain of Sand region marker/macro |
| 102 | `loudness` | Max | Loudness feature monitor |
| 103 | `brightness` | Max | Brightness feature monitor |
| 104 | `density` | Max | Density feature monitor |
| 105 | `onset` | Max | Onset feature monitor |
| 106 | `salience` | Max | Pitch salience feature monitor |
| 107 | `dissolution` | meso | Every role's Dissolve rack Macro 1 |
| 108 | `damping` | meso | Room damping control |
| 109 | `self_echo` | meso | Self-echo control |
| 110 | `lot_pulse` | meso | Lot pulse control |
| 111 | `rotation_phase` | meso | Rotation phase control |
| 112 | `drone_shade` | meso | Dissolve · Drone EQ Eight band 4 gain (drone shade) |

Slews are {1, 1.5, 2, 3, 5} s; the default is 2 s. Max rate limit is ≤20 msg/s per CC. The gate is closed on load. On heartbeat loss (3 s), gate close or `/eu/alloff` releases all notes (CC 123 on channels 1–6).

## MIDI-learn (task 5.4)

The generated `/eu/learn` mode proved unreliable in practice because Live
grabs the first incoming CC while feature CCs are streamed; use the owner's
standalone `ctlout` stream patch for CC mapping instead. The recommended
method is a standalone stream patch on IAC Driver Euterpe channel 16 with the
main patch's IAC output closed.

Check the note channels one at a time by confirming each expected Live target
receives a one-second note. For example:

```sh
python3 -m euterpe.midi_learn note 1 --pitch 55
```

Repeat for channels 1–6, choosing `--pitch` if a different test note is more
appropriate. These are note checks, not MIDI control mappings. Exit MIDI Map
Mode with **⌘M** when finished. Record each target, date and PASS/FAIL result in
the existing Owner mapping record table below; after the map has been verified,
set **Recorded map version: 1**.

### Owner mapping record (task 5.4)

| Mapping | Live target | Mapped by/date | PASS/FAIL |
|---|---|---|---|
| Ch 1 | Dissolve · Drone | Owner / 2026-12-08 | PASS (0.65) |
| Ch 2 | Choir | Owner / 2026-12-08 | UNVERIFIED (empty Sampler; recheck after 6.4) |
| Ch 3 | Dissolve · Resonator MIDI | Owner / 2026-12-08 | PASS (MIDI meter 0.79) |
| Ch 4 | Max sampler via meso OSC; Slices A/B optional/unused | Owner / 2026-12-08 | UNVERIFIED (meso sampler route is task 7.6) |
| Ch 5 | Dissolve · Gate | Owner / 2026-12-08 | PASS (0.74) |
| Ch 6 | Max sampler via meso OSC; Grain MIDI optional/unused | Owner / 2026-12-08 | UNVERIFIED (meso sampler route is task 7.6) |
| CC 8 | Send A on Dissolve · Drone, Dissolve · Choir, Euterpe · Vocaliser, Dissolve · Mnemosyne ring (max ≈ −12 dB) | Owner / 2026-12-08 | PASS |
| CC 9 | Send B on Dissolve · Drone, Dissolve · Choir, Euterpe · Vocaliser, Dissolve · Mnemosyne ring (max ≈ −12 dB) | Owner / 2026-12-08 | PASS |
| CC 10 | not mapped (optional) | — | not mapped |
| CC 11 | not mapped (optional) | — | not mapped |
| CC 15 | not mapped (optional) | — | not mapped |
| CC 16 | not mapped (optional) | — | not mapped |
| CC 17 | not mapped (optional) | — | not mapped |
| CC 18 | not mapped (optional) | — | not mapped |
| CC 19 | not mapped (optional) | — | not mapped |
| CC 102 | Dissolve · Mnemosyne ring Spectral Resonator Decay | Owner / 2026-12-08 | PASS |
| CC 103 | Dissolve · Drone pad filter | Owner / 2026-12-08 | PASS |
| CC 104 | Dissolve · Mnemosyne ring Grain Delay Spray | Owner / 2026-12-08 | PASS |
| CC 105 | not mapped (optional) | — | not mapped |
| CC 106 | Euterpe · Vocaliser Spectral Resonator Dry Wet | Owner / 2026-12-08 | PASS |
| CC 107 | Euterpe · Vocaliser Spectral Time Dry Wet and Hybrid Reverb Decay; Dissolve · Mnemosyne ring Grain Delay Feedback and Spectral Time Dry Wet | Owner / 2026-12-08 | PASS |
| CC 108 | Euterpe · Vocaliser Hybrid Reverb damping/tone | Owner / 2026-12-08 | PASS |
| CC 109 | Dissolve · Mnemosyne ring Grain Delay Random Pitch | Owner / 2026-12-08 | PASS |
| CC 110 | not mapped (optional) | — | not mapped |
| CC 111 | Spectral Resonator Mod Rate (Euterpe · Vocaliser and Dissolve · Mnemosyne ring) | Owner / 2026-12-08 | PASS |
| CC 112 | Dissolve · Drone EQ Eight band 4 gain (drone shade) | Owner to map | PENDING |

Recorded map version: 1

## Mira controls and cue/status OSC

The generated presentation preserves Mira's owner-authored front panel:

| Control | Cue |
|---|---|
| PREV / NEXT | `prev` / `next` |
| SPARSER / DENSER | `sparser` / `denser` |
| SPEAK / CAPTURE / END | `speak` / `capture` / `end` |
| FREEZE / SILENCE toggles | `freeze` / `silence` on the on press |
| MASTER ON/OFF | Start or stop DSP, meso scoring and the IAC output gate |

The master starts off. Turning it on starts DSP, enables the Max master and
monitor controls, then opens the IAC gate. Turning it off closes IAC first,
disables those controls, then stops DSP. It does not launch or stop the Python
meso process. Live's emergency `kill` remains separate and is never exposed as
a Mira cue.

Mira sends OSC `/euterpe/cue` with tags `,si` (cue name string, positive
32-bit sequence) to `127.0.0.1:9003`. Meso binds that port on loopback only,
checks packet shape, source address, cue identity/order and policy through
`cue_events`, and applies at most one datagram in each 50 ms loop. Each cue
decision is appended to `ledger.jsonl`; rejected cues, including `kill`, are
logged as rejected and do not change the score. Because this wire message has
no session, issue-time or state-revision fields, meso creates a process-local
session and stamps receipt time/current revision when it constructs the
`CueEvent`. Freshness therefore bounds local gate processing, not the age of a
packet before it reached the loopback socket.

Meso sends OSC `/eu/status ,ifiiiiiii` to Max on `127.0.0.1:9002`, alongside
the existing score receiver. Its fixed arguments are region index (0–4),
dissolution index (0–1), then integer flags in this order: frozen, silenced,
ending, macro-stale, runaway-alert, self-echo-active, followed by the sustained
drone pitch class (0–11, or -1 when none is held/accepted).

| Position | Field | Type | Values |
|---:|---|---|---|
| 1 | region index | int | 0–4 |
| 2 | dissolution index | float | 0–1 |
| 3–8 | frozen, silenced, ending, macro-stale, runaway-alert, self-echo-active | int | 0 or 1 |
| 9 | sustained drone pitch class | int | 0–11, or -1 when none |

The `p iac` status outlet (outlet 2; index 1 on its parent) carries all nine
arguments for future Mira display wiring. Accepted and rejected cue summaries
also appear as a compact `state.status` entry, which the next macro brief
already includes.

Cue sequence numbers increase within the Max/Meso run and are not reset by a
silence cue. Max starts its counter at 1 after a patch reload; if it reloads
while the same meso process is running, those lower sequence numbers are
rejected as out of order. Restart meso with Max or otherwise preserve a
monotonically increasing Max counter. The current wire contract has no
cross-process session negotiation.

## Fragment capture

The recorder uses the `v8` JavaScript object and therefore requires Max 9.
The owner confirmed Max 9.2.0 for this patch.

The recorder in `p euterpe-capture` taps Lottery In's stereo input (channels
1/2) into a continuously looping 12-second `buffer~`; it does not read or
control Live's transport or playhead. Meso sends `/eu/capture ,f <seconds>` to
Max on the loopback score port (9002). The normal request is 6 seconds, and
Max rejects durations outside `(0, 9]`; when the ring has not yet filled, it
exports only the audio currently available. The exported WAV is stereo,
24-bit PCM at the running `dspstate~` sample rate, no longer than the requested
duration or 9 seconds, and is capped at 4 MiB. The rate is sent to both capture
buffers and to the recorder script; each buffer is resized in milliseconds
after its rate is set, and the script uses that DSP rate for frame and duration
math and sets the export buffer's WAV header rate to match. The recorder does
not hard-code 44.1 or 48 kHz. At the normal 48 kHz rate, 9 seconds of stereo
24-bit audio is 2,592,000 data bytes before the WAV header, below the 4 MiB cap.

Max derives the project root from the saved patch's containing `max/` folder,
then writes only to `tmp/dissolution/fragments/`. Meso creates that
project-local directory before requesting a capture. Max generates
`frag-<timestamp-ms>-<counter>.wav` itself;
the capture OSC message carries only a duration, never a file path. A completed
write is acknowledged to Meso as `/eu/captured ,sf <filename> <seconds>` on
loopback port 9004. The patch prefixes the payload with `prepend /eu/captured`;
`udpsend` serializes the Max message as an OSC-compatible packet. Max reports a
busy recorder as `/eu/captured ,s busy`. Meso accepts success seconds encoded
as either OSC `f` or `i` (`/eu/captured ,sf` or `,si`); rejected typetags are
recorded in the capture ledger for diagnosis.
Meso accepts acknowledgements only from loopback, checks that the named file
is inside the fragment directory, and validates the WAV's stereo channels,
duration (including the requested-duration bound), and 4 MiB size before it
registers the fragment. Accepted files appear in `state.json` as
`fragments_ready`; `capture_active` is true from request until a valid success,
rejection, busy response, or the five-second acknowledgement timeout. The
active flag is published immediately so macro tempo follow can remain frozen
for the capture/check interval. Capture outcomes are appended to
`ledger.jsonl`. Audio is kept local and is not sent to the model or any
service.

The Max patch must be saved at `max/euterpe-listen.maxpat` within the project
layout for its local output-directory derivation to succeed. The owner must
approve local file writing before enabling the patch in a performance. The
arrangement-recording procedure remains a separately authorised fallback; it
is not used by the primary capture path.

## Max slice sampler

The Max patch receives score OSC on `udpreceive 9002`, feeding the existing
`route /eu/...` address routing (including the sampler's load and slice
addresses). `udpreceive` listens on all interfaces and has no documented
interface-binding option. Meso sends only to `127.0.0.1`; **OWNER CHECK:** the
operator must restrict external access to port 9002 with the macOS firewall.
The sampler's V8 script does pure-JavaScript argument/path validation and uses
Max's `Buffer` and `File` APIs; it does not open network sockets or use Node.js
modules.

The fixed sampler inventory and limits are:

| Slot IDs | Project-relative path | File cap | Duration cap |
|---|---|---:|---:|
| `blake-a`, `blake-b` | one AIFF/WAV file directly in `tmp/dissolution/renders/` | 16 MiB | 60 s |
| `fragment-0` … `fragment-5` | one WAV directly in `tmp/dissolution/fragments/` | 4 MiB | 9 s |
| `choir-ah`, `choir-ee`, `choir-oo` | the corresponding exact file in `assets/choir/` | 4 MiB | 10 s |

The choir WAVs are local 48 kHz, 24-bit mono PCM renders, currently 5 seconds
each. Re-render with `python3 scripts/choir/render_choir.py`. The accepted
inventory has a hard 3–10 s duration bound; the render script targets 3–8 s.
`assets/choir/choir.json` records each vowel's voice
layers, `pbas` and measured fundamental, plus the reference MIDI pitch,
duration, render date and macOS version. The documented render reference is
MIDI 60 (C4, 261.626 Hz), matching the voice engine's idle `pbas` reference.

Paths are ASCII, project-relative, single-file paths; traversal, absolute
paths, nested files, alternate choir filenames, and slot/root mismatches are
rejected. Max derives the project root from the saved patch's containing
`max/` directory, preflights the file size, clears the target buffer, and
reports readiness only after the bounded `buffer~` read completes and its
metadata passes. A timed-out asynchronous read quarantines the slot until its
late completion is drained, so a stale completion cannot mark a later file
ready. A rejected load or a trigger for a not-ready slot reports status 0 and
produces no playback.

Meso sends:

```text
/eu/sampler/load ,ss <slot> <project-relative-path>
/eu/sampler/slice ,isfffif <channel> <slot> <start> <length> <transpose-semitones> <reverse> <gain>
```

Load results are `/eu/sampler/loaded ,si <slot> <status>` to
`127.0.0.1:9004`, the existing capture-ack listener; 9003 remains the Mira cue
listener. Status is 1 only after a successful bounded load, otherwise 0.
Slices accept only logical channels 2, 4 or 6, normalized `start` and positive
`length` whose sum is at most 1, transpose −24…+24 semitones, reverse 0/1, and
gain 0…1. Playback rate is `2^(transpose/12)`. Each of the eleven fixed slots
has one monophonic `groove~` voice, so the maximum is eleven voices; each slice
fades in and out over at most 5 ms. The summed audio is master-gated, attenuated
for eleven simultaneous full-scale voices, and hard-limited to ±1 before
BlackHole output. Master off, `/eu/alloff`, and the existing 3-second heartbeat watchdog silence
the sampler. Its only audio output is `dac~ 15 16` (configured aggregate device
outputs / BlackHole 5–6); no analysis input is connected to this path.

The expanded choir WAVs and manifest contain sustained text-mode vowel sounds
from installed non-host voices; they are acoustic textures, not Blake corpus
words or spoken queue entries. The owner approved their use on 10 Dec, but the
performer still decides in the moment whether the choir layer is enabled in
`tmp/dissolution/config.json`. This explicit layer flag is not changed by
pacing landmarks or region elapsed time.

### Meso discovery, readiness and triggering

Meso validates files before proposing a load. Blake outputs must be regular,
bounded WAV/AIFF files with readable metadata and complete PCM data when WAV;
fragments must pass the fragment manager's stereo, duration and size checks
and contain their complete PCM payload; the choir inventory is accepted only
when all three exact local phoneme WAVs and `choir.json` pass
`resolve_choir_assets`. The WAV format, duration, peak and file-size manifest
fields must agree; the 3–4 non-Karen voice layers must record valid `pbas` and
fundamentals within two semitones of the manifest's reference pitch. Symlinks,
unrecognized paths, invalid audio and slot/root mismatches are ineligible.
Blake renders are assigned to the two bounded A/B slots, new renders rotate
into a free non-playing slot, and checked fragments occupy the six fragment
slots.

A load request is not readiness. Meso records a per-slot pending load and
triggers only after a loopback `/eu/sampler/loaded` response reports status 1
for that slot and the file still matches the validated path and signature.
Because the acknowledgement has no path or request ID, Meso serializes loads
per slot, treats an acknowledgement without a pending request as stale, and
quarantines a timed-out slot for Max's five-second read-timeout window before
retrying. Failed loads use bounded backoff. Load, acknowledgement, timeout and
invalidation outcomes go to the chance ledger; sent and suppressed trigger
counts are persisted in state without adding per-trigger ledger rows.

Rotation gates remain the deterministic gate for logical channels 4 (slices)
and 6 (grain/micro-slices); channel 2 selects only a ready phoneme slot while
retaining its existing IAC MIDI note stream. Choir transposition uses the
manifest reference MIDI pitch and chooses the matching drone pitch class in
the nearest octave (always within ±12 semitones). The choir layer is not
automatically enabled by elapsed time; its performer-controlled layer flag
remains the playback gate.
Channel 5 continues to emit MIDI gate pulses for Live side-chain use. Slot
choice and normalized start, length, reversal and gain derive from the current
index, gate phase and deterministic lots; choir pitch transposition is the
reference-pitch exception. Fragment processing depth is
`min(1, index + 0.1 × generation)`: lower depth favors ordered, longer,
unreversed returns; higher depth shortens and transforms the slices. Every
message is checked against the protocol's normalized bounds before sending.
Freeze, silence, disabled layers and all-off states produce no new sampler
triggers; if Meso stops heartbeating, Max's watchdog silences playback.

`state.json` stores each slot's project-relative path, local generation and
readiness plus bounded trigger/suppression counters. On restart, paths and files
are revalidated and every restored slot starts not-ready; Max must acknowledge a
fresh load before it can be selected. The `sampler` record is operational
metadata, not evidence that Max retained a buffer across a Meso restart.

### Max edit and generator workflow

Treat `max/euterpe-listen.maxpat` as generated output. Preserve the owner's
saved baseline at `tests/fixtures/euterpe-listen.owner-2026-12-08.maxpat`;
compare presentation edits against it rather than replacing it with generated
output. When the owner makes a new Max edit, save a dated fixture before
regenerating, then port the stable controls/patch cords into
`scripts/max/gen_euterpe_listen.py`. Regenerate and verify with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/max/gen_euterpe_listen.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_euterpe_listen_patch -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_score_osc -q
```

The patch test checks the owner-control projection, canonical Max classes and
port metadata, default `loadmess` values, cue/status routing, and equality
between generator output and the committed `.maxpat`. Do not hand-edit the
generated `.maxpat` without porting that change back into the generator.

## Tests

These software tests need no Max, Live, MCP or audio hardware:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_dissolution_score tests.test_chance_ledger tests.test_rotations tests.test_tempo_follow -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_meso tests.test_meso_sampler tests.test_score_osc -q
```

## Process control

Start the long-running runners detached with `nohup` and project-local logs:

```sh
mkdir -p tmp/dissolution/logs tmp/live-analysis/logs
nohup python3 -m euterpe.meso > tmp/dissolution/logs/meso.log 2>&1 < /dev/null &
nohup python3 -m euterpe.voice_engine > tmp/dissolution/logs/voice.log 2>&1 < /dev/null &
nohup python3 -m euterpe.analysis_service > tmp/live-analysis/logs/analysis.log 2>&1 < /dev/null &
```

Request a clean stop without signalling across sandbox boundaries:

```sh
python3 -m euterpe.runctl stop meso
python3 -m euterpe.runctl stop voice_engine
python3 -m euterpe.runctl stop analysis_service
python3 -m euterpe.runctl status
```

Stop requests are regular files in `tmp/dissolution/control/` (one
`<runner>.stop` file per runner). A runner removes a stale request on startup;
while running, it consumes a new request and follows its normal shutdown path.
The status command reports `fresh` only when the meso state timestamp or the
voice-engine/analysis output file mtime is less than three seconds old. It
never signals a process.

## Macro tick

The macro tier is an OpenCode/Euterpe workflow using the existing single Ableton
MCP client. Python never connects to Live: it reads files, validates proposed
moves, prints call specifications, and records Euterpe's execution results.
The order is `brief` → choose/lot → `validate` → execute exactly the emitted
calls through MCP → `commit`.

```sh
python3 -m euterpe.macro_tick brief \
  --snapshot tmp/dissolution/snapshot.json \
  --routing tmp/dissolution/routing.json \
  --allowlist docs/dissolution-allowlist.example.json
python3 -m euterpe.macro_tick lot --tick 12
python3 -m euterpe.macro_tick validate \
  --moves tmp/dissolution/moves.json \
  --routing tmp/dissolution/routing.json \
  --allowlist docs/dissolution-allowlist.example.json
# Euterpe executes only accepted[].calls through MCP, then saves result rows
# {move_index, ok, detail} in tmp/dissolution/results.json.
python3 -m euterpe.macro_tick commit \
  --moves tmp/dissolution/moves.json \
  --results tmp/dissolution/results.json \
  --allowlist docs/dissolution-allowlist.example.json
```

Save the `get_session_snapshot` result verbatim to `snapshot.json`; the macro
commands consume the raw `ableton_studio_mcp.snapshot/1` shape (up to 8 MiB).
Tempo comes from `session.tempo`. Tracks, devices, sends and clip slots expose
their MCP-provided zero-based `index` fields; device parameters match by exact
name. Send index 0 is A, 1 is B, 2 is C and 3 is D. Roles resolve only by exact
track name; a missing or duplicated name disables its moves.

The Live API does not expose the set name or file path. Instead, the owner must
create a scene whose name exactly matches the allowlist's `set_identity`
(the example marker is `EUT SET · dissolution-studio`). `brief` reports
`set_identity_ok: false` if that scene is absent. Every Live-writing move is
then rejected as `set_identity_mismatch`; non-Live inbox moves remain usable.
The `set_name` in the operator-authored write-gate file must also use this
marker identity, not a Live set name.

Runtime files live under `tmp/dissolution/`: `state.json`, `snapshot.json`,
`mode.json`, `moves.json`, `results.json`, `macro.json`, `text-queue.json`,
`ledger.jsonl`, and `fragments/`. The feature summary and operator tempo source
remain `tmp/live-analysis/feature-summary.json` and
`tmp/live-analysis/operator.json`. `brief` is compact JSON capped at 8 KiB;
it omits the raw snapshot, retains accepted values/confidence and the output
summary, and drops the oldest fragment inventory entries only if needed to fit.
It reports set identity, resolved roles, missing roles, current allowlisted
values, tempo decision, runaway state, rotation state, sampler readiness and
counters from `state.json` when present, fragment files, augury, and move bounds.
`lot --tick N` logs a deterministic lot using the configured
seed (`tmp/dissolution/config.json`, then `state.json`) and a fresh quantised
analysis frame, or seed-only when the frame is stale.
If an older meso state and config both lack a seed, the brief remains available
but reports its augury preview as unavailable; it does not invent or log a lot.

`docs/dissolution-allowlist.example.json` is a conservative, non-auto-loaded
`euterpe.macro-allowlist/2` example; pass its path explicitly and create its
identity marker scene in the intended set. It assigns track names to roles,
per-device parameter ranges and maximum steps, named sends A–D, fader ceilings
and upward steps, clip/rhythm roles, the six-slot ring, tempo range, fragment
directory, and nudge limit. A legacy top-level `slices` section is optional and
ignored by parsing, the brief and validation. Device, send and fader moves
require a known current snapshot value. Faders may descend to zero without a
step limit, but can rise only by `max_up_step` and never above `ceiling`.
`euterpe.macro-moves/1` is strict JSON, has at most 12 moves, and marks each as
`considered` or `cast`; a `tempo_follow` move has no BPM field. The only tempo
call is the value computed by `tempo_follow.decide`. Cedra rhythm
`length_steps` must be a reported near-period no greater than 2000; humanize
rhythm MCP roles are MIDI note strings (defaults: gate_mod/choir/resonator_midi/slices_a/slices_b 60, drone 48), with an optional validated 0–127 `note` override; named rotations stay named and free rotations are decimal strings.
uses fixed conservative strengths (timing 0.15, velocity 0.10, duration 0.05,
drift 0.15), with `drift_bars` in 8–47. Fragment files resolve inside the
fragment directory and are capped at 4 MiB. `fragment_ring` accepts `Texture`
or `Tones` and maps these to the MCP's `texture` or `tones` warp modes. Text
entries are opaque until the text-validation task, but each is at most 300
serialized JSON bytes, each move at most 8 entries; commit keeps the last 32
queue entries.

The installed AbletonStudioMCP 2.6.0 API cannot load a file with
`simpler_sample` (`SimplerDevice.replace_sample` is unavailable). Therefore
`fragment_slices` and `cutup_slices` are rejected as
`unsupported_live_action`; Max sampler loads and slice triggers remain on
meso's loopback OSC path. The brief does not advertise either move (a
`cutups_ready` inventory, if present, is informational only).

The operator-authored `tmp/dissolution/mode.json` uses
`euterpe.macro-mode/1` and supplies `mode` (`development`, `rehearsal`, or
`performance`), `set_name`, scratch authorization/isolation, show verification,
owner arm state and armed set name, current performance state, allowlisted and
rehearsed write actions, and `kill_latched`. Development/rehearsal permit only
an owner-authorized isolated scratch set. Performance writes require the exact
verified set to be owner-armed and the action both allowlisted and rehearsed.
The file is mapped to the existing `write_gate` fixture evaluator; it is a
fail-closed policy input, not an authentication mechanism or physical safety
interlock. A missing mode file rejects every Live write.
For tempo freeze, `capture_active: true` at the state top level or in `flags`
is sufficient; a conflicting `false` cannot unfreeze it.

`validate` emits `{accepted:[{move_index,calls:[{tool,args}]}],inbox:{...},
rejected:[{move_index,code}]}` and logs accepted proposals plus each rejection
with the analysis frame they used before returning any calls. Call specs use
only the approved MCP tools and zero-based indexes. Sends map A–D to indexes
0–3.
`delete_clip` is emitted only to replace an occupied allowlisted Mnemosyne ring
slot while loading a fragment. `commit` revalidates, requires one
`{move_index,ok,detail}` result for every accepted move with MCP calls, logs
execution results and computed tempo, then atomically writes a
`euterpe.macro-inbox/1` document accepted by `meso_protocol.parse_macro_inbox`;
its sequence increments from the prior inbox and cue IDs are `macro-<seq>`.
Text entries are atomically appended to `text-queue.json`.

`brief` and `validate` accept `--routing` (default
`tmp/dissolution/routing.json`). Save one `get_track_routing` raw result for
every snapshot track under its zero-based index:
`{"schema":"euterpe.track-routing/1","tracks":{"<track_index>":<raw result>}}`.
The compact `set_check` reports `performance_ok`, `disabled_layers`,
`failing_codes` and check IDs/status. Missing or invalid routing rejects every
Live-writing move as `set_check_failed`; fragment and text moves also require
their capture and voice layers to pass.

Never allowlist or propose input gain, Lottery In, the Program Bus, Output tap,
the Program Bus limiter, kill, arm, routing, monitoring, mute, solo, master,
main, or return-track writes. There is no delete-clip move. These restrictions
are enforced both while parsing the allowlist and again at validation.

## Blake voice

The Mira SPEAK pad is an explicit request for one corpus-selected whole Blake line, regardless of the current dissolution ladder band. Meso publishes each accepted press as an increasing `speak_seq` in `state.json`; the voice engine renders the line ahead of queued material and plays it after any current utterance. A request observed while frozen or silenced is logged as suppressed rather than played.

The macro text queue is `euterpe.text-queue/1`. Each entry is at most 300
compact-JSON bytes, and a macro tick may append at most eight entries; the
queue retains the latest 32. Its exact entry shape is:

```json
{
  "id": "blake-001",
  "level": "auto",
  "passage": "the-tyger",
  "line": 0,
  "tokens": ["Tyger", "bright"],
  "voice": "Fred",
  "texture": "spelled",
  "mode": "considered"
}
```

`id`, `level`, `passage`, and `mode` are required. `line` is an optional
zero-based line in the named passage; `tokens`, `voice`, and `texture` are
optional. `texture` currently accepts only `"spelled"`; omission uses the
text-mode realisation. At phoneme and breath levels, a lot chooses the
deliberate spelled texture with probability 0.15 when `texture` is omitted.
Change that probability with `--spelled-texture-probability` when starting
`python3 -m euterpe.voice_engine`; values are bounded to 0–1. An explicit
`"spelled"` selection also enables the historical phoneme-markup drone. Tokens
are plain lexical words, not `say` markup. Each is checked with the corpus
validator; an invented word rejects the whole text move as
`text_not_in_corpus` and is recorded as rejected. `tokens` permits corpus-word
cut-ups/fold-ins, and a passage reference without a line lets the engine cast a
line from that passage.

The index is divided into eight equal bands in ladder order:
`whole_line`, `erasure`, `cut_up`, `scatter`, `syllable`, `phoneme`,
`vowel_drone`, `breath`. The band is `min(7, floor(index × 8))`; explicit
levels must be in that band or at most two steps below it. `auto` casts a lot
uniformly among those allowed levels. The lowest band also admits adjacent
`erasure`, so low-index voice can alternate between whole lines and light
erasures. The rate/volume pairs by level are:

| Level | `rate` | `volm` |
|---|---:|---:|
| whole line | 150 | 0.34 |
| erasure | 165 | 0.32 |
| cut-up | 185 | 0.30 |
| scatter | 210 | 0.28 |
| syllable | 235 | 0.27 |
| phoneme | 120 | 0.25 |
| vowel drone | 60 | 0.23 |
| breath | 180 | 0.12 |

Erasure is keyed by passage and source line. Each pass uses the golden rotation
gate (density 0.35) to delete words from the remaining sequence. A lot-driven
single deletion guarantees progress if the gate selects none; if it selects
every word, one is retained until the next pass. Thus every pass is a strict,
order-preserving subset, ending at one word or none before the source cycle
restarts.

Syllables use simple vowel-run boundaries and are spoken as corpus-word chunks,
separated by `[[slnc 80]]`. Default phonemes are text-mode fragments built from
the source word. Greedy digraph mappings are `ch`→`chhh`, `sh`→`shhh`,
`th`→`thhh`, `ng`→`nggg`, `ph`→`fff`, `wh`→`whhh`, `ck`→`kkk`,
`qu`→`quhh`, `ee`→`eeee`, `ea`→`eea`, `ie`→`ieee`, `oo`→`oooo`,
`ou`→`ouu`, `ow`→`oww`, `oi`→`oii`, `oy`→`oyy`, `ai`→`aai`, and
`ay`→`ayy`. Otherwise single consonants are repeated three times (`s`→`sss`,
`f`→`fff`, with `c` using `sss` before `e/i/y` and `kkk` otherwise); single
vowels map `a`→`aaaah`, `e`→`eeeh`, `i`→`iiii`, `o`→`oooooh`,
`u`→`uuuuuuuh`, and `y`→`eeee`. These are deliberate text-mode approximations,
not linguistic transcriptions; each realised fragment records its source word.
Vowel drones select the longest written vowel run from a lot-selected corpus
word and speak one elongated text vowel at very low rate, with `pbas` following
the Drone MIDI note. Breath maps source spelling to low-volume text tokens such
as `hhh`, `shhh`, `sss`, and `fff`.

On macOS 26.6, `/usr/bin/say` does not honour `[[inpt PHON]]` or
`[[inpt TEXT]]`: it speaks those commands and spells phoneme symbols aloud.
That sound is retained intentionally as the optional `"spelled"` ("machine
reading its score") texture, not used by default. Only that texture uses the
historical Apple phoneme tokens and is checked against `APPLE_PHONEMES`.
`[[rate]]`, `[[slnc]]`, `[[pbas]]`, and `[[volm]]` are verified by local
renders. `split_cmds` expands semicolon-combined markup so every `[[...]]`
contains exactly one `say` command.

Smoke renders used `/usr/bin/say -o` and `afinfo` on both Fred and Cellos.
For the vowel drone, `uuuuuuuh` was the longest sustained spelling tested at
`[[rate 60]]`: 1.255 s (Fred) and 1.719 s (Cellos), with no internal low-energy
gap in 10 ms RMS windows; it is the `u` mapping. `[[pbas 30]]` versus
`[[pbas 90]]` on the same Fred `aaah` render changed measured zero-crossing rate
from 383 to 461 crossings/s. At `[[volm 0.1]]` versus `[[volm 1.0]]`, the
same render's peak sample changed from 1,680 to 17,201 (about 10.2×).

The palette is a fixed instrument-only allowlist (`Fred`, `Zarvox`, `Albert`,
`Whisper`, `Ralph`, `Trinoids`, `Kathy`, `Junior`, `Bad News`, `Cellos`,
`Organ`, `Bells`, and selected other synthetic voices). At runtime it is
intersected with `/usr/bin/say -v ?`; the host voice `Karen` and voices outside
the palette are never selected. A queue entry may name an installed palette
voice; otherwise a lot chooses from the installed subset.

`pbas` follows the sustained Drone note in `state.json`: the engine uses the
median held MIDI note on channel 1 (or an explicit `drone_pitch` MIDI note) as
the base. If no Drone note is held, it uses MIDI 60 (C4) as the neutral base.
This preserves the Drone's pitch class and register instead of mapping only
the pitch class to an arbitrary octave.

Run the local render queue with:

```sh
python3 -m euterpe.voice_engine
```

It consumes valid queue IDs in order, retaining at most the latest 512 consumed
IDs in `tmp/dissolution/voice-engine-state.json`; the persisted engine state is
capped at 64 KiB. A legacy oversized or malformed engine-state file is reset
and noted in the ledger rather than preventing startup. The engine keeps no
more than two ready renders ahead in `tmp/dissolution/renders/`. At most eight
generated AIFFs are retained; oldest unclaimed files are removed first. If no
valid text entry has arrived for 90 seconds, it casts lots over the corpus at
the current index band and continues rendering fragments. Each render and its
lot are recorded in `ledger.jsonl`, including the passage, selected level,
considered/cast mode, and a bounded snapshot of analysis features. The
renderer uses fixed
`/usr/bin/say` arguments, no shell, bounded stdin input and a timeout; a render
is published only after successful completion. The live runner claims one
render at a time with `next_render_for_playback()` and `finish_playback(id)`.

### Performance stream and cut-ups

The stream path is `say` render → supervised SoX playback → CoreAudio device
`BlackHole 16ch` (voice on channels 1–2 only) → the `Voice` track's Ext. In
13/14 input → its Vocoder, Spectral Resonator, Grain Delay, Spectral Time,
Hybrid Reverb and Program Bus chain. The only accepted player device is exactly
`BlackHole 16ch`; `--device` rejects any other name as `device_not_allowed`.
SoX is discovered with `shutil.which("sox")` or
`/opt/homebrew/bin/sox`. If unavailable, the engine records
`status: "stream-unavailable"` in `tmp/dissolution/voice-state.json` and does
not play or fall back to another output. Playback uses fixed argv with no
shell, a timeout derived from the AIFF duration plus a two-second margin, and
checks `state.json` flags at 50 ms intervals. `frozen`, `silenced` or `stop`
terminates the current SoX process. `ending` prevents another render or
playback start but does not interrupt a line already playing. The
inter-utterance gap is selected by ladder level (from 120 ms for phonemes to
600 ms for whole lines).
The player always opens CoreAudio as a 16-channel stream and explicitly remixes
the mono or stereo voice into channels 1–2 while zeroing channels 3–16. This
prevents CoreAudio from also routing voice into BlackHole 5–6, reserved for the
Max slice sampler.

#### Operator-owned END coda runbook

If a final whole line is wanted, press SPEAK and wait until that line has
started before pressing END. END latches `flags.ending`: meso stops fresh
automatic note attacks and sampler returns, macro validation rejects new
musical writes, and the voice engine starts no additional queued item. A line
already playing, existing notes and clips, scheduled note-offs, sampler
material already sounding, and effect tails are left to finish or decay; END
does not issue all-notes-off, SILENCE, or a mixer fade.

After listening for the material and tails to decay, the operator fades the
physical mixer and then sends the final iPad SILENCE. SILENCE retains its
existing immediate stream-interruption and note-release behavior. Live's kill
and watchdog remain independent throughout. Record the hardware exercise as
PASS, FAIL, or UNVERIFIED in the rehearsal report; this software/runbook change
is not live verification.

#### Isolated rehearsal journal

From the repository root, start one watchdog per unique run name:

```sh
python3 -m euterpe.rehearsal_watch start --name dec-15-room
python3 -m euterpe.rehearsal_watch status --name dec-15-room
python3 -m euterpe.rehearsal_watch stop --name dec-15-room
```

`start` requires `tmp/dissolution/mode.json` to authorize an isolated
`rehearsal` scratch set with Live's kill unlatched. It writes a run record,
one JSON observation per second, and a summary under `tmp/dissolution/`.
`status` prints one compact JSON line, including score, room/tap freshness,
sampler counters and the last augury. The stop command requests a graceful
watchdog stop; it does not signal runner processes.

The watchdog has no duration, region, or macro/conductor lease cutoff. A
120-second macro-stale period is handled by meso and is recorded, not stopped.
It stops only for an operator stop, rehearsal-mode/kill safety change, stale
score or analysis state (>3 s), or a runaway alert persisting for 12 s. On a
stop it requests `freeze`, retries once if meso does not report it, then sends
`/eu/alloff` as a fallback. Existing freeze, silence or END states are left
alone. END is journaled while its operator-owned coda continues; after END,
SILENCE held for 30 seconds closes the journal quietly without sending OSC.
Operator freeze/silence alone never ends the journal.

Cut-up, scatter and syllable renders, plus a deterministic 8% lot selection of
other levels, are copied as AIFF into `tmp/dissolution/cutups/`. The directory
is limited to eight files, 4 MiB total and nine seconds per file; oldest files
are evicted first. `voice-state.json` lists the retained relative paths in
`cutups_ready`. AIFF duration is read from the standard FORM/COMM chunks using
a small standard-library AIFF-header parser (no `aifc` dependency); macro
validation also accepts WAV and checks it with `wave`.

The macro brief may expose `cutups_ready` as an informational render inventory,
but it does not offer a Live slice-loading move. Meso loads checked renders and
fragments into Max's bounded sampler over loopback OSC; the sampler's audio
returns through `Dissolve · Slices`. Longer returns continue to use the
Mnemosyne ring's Live audio-clip path.

Run the rehearsal processes from the repository root. Keep the single Ableton
MCP client in the OpenCode performance session. For a long rehearsal, `nohup`
and explicit project-local log files keep the Python processes detached from
the launching shell and preserve both stdout and stderr:

```sh
mkdir -p tmp/dissolution/logs tmp/live-analysis/logs

nohup python3 -m euterpe.analysis_service \
  > tmp/live-analysis/logs/analysis-service.log 2>&1 < /dev/null &
echo $! > tmp/live-analysis/logs/analysis-service.pid

nohup python3 -m euterpe.meso \
  > tmp/dissolution/logs/meso.log 2>&1 < /dev/null &
echo $! > tmp/dissolution/logs/meso.pid

nohup python3 -m euterpe.voice_engine --device "BlackHole 16ch" \
  > tmp/dissolution/logs/voice.log 2>&1 < /dev/null &
echo $! > tmp/dissolution/logs/voice.pid
```

The analysis summary still goes to `tmp/live-analysis/feature-summary.json`;
meso and voice state/ledgers remain under `tmp/dissolution/`. The combined logs
are `tmp/live-analysis/logs/analysis-service.log`,
`tmp/dissolution/logs/meso.log`, and `tmp/dissolution/logs/voice.log`.
The voice engine's rendered-item JSON records are on stdout; its final
`{"event":"exit","reason":"..."}` record and unexpected-exception tracebacks
are on stderr, so the combined voice log retains both. Check the corresponding
PID file before starting a second copy; only one voice engine should own the
shared queue and state files.

Alternatively, run one command in each dedicated Terminal tab with the same
redirections above and leave those tabs open for the rehearsal. Do not launch
these through a short-lived backgrounded subshell without `nohup`: shell exit
can deliver SIGHUP to its children. Review the logs after a rehearsal, and
keep logs and runtime files project-local under `tmp/`.

The rehearsal-only `scripts/rehearsal/vocalise.py` and
`scripts/rehearsal/conduct.sh` must not run in performance mode: their legacy
vocaliser includes a direct Model 12 output path.

## Room response

The schema-v4 analysis summary adds a top-level `room` object. It is fresh only
when the Lottery In mic's accepted loudness and brightness are non-null and
fresh, both sides' loudness are above the −60 dB silence gate, the output tap
is fresh, and all accepted/current loudness/brightness confidences are at least
0.5. Otherwise `fresh` is false and both derived values are null.
`loudness_ratio_db` is mic loudness minus output
loudness. `damping` is `1 - clamp(mic_brightness_hz / output_brightness_hz,
0, 1)`, so a falling mic brightness with steady output brightness raises the
estimate. Its confidence is the minimum of the accepted and current mic
loudness/brightness confidences and the current output-tap loudness/brightness
confidences. All must be at least 0.5. A zero or missing output brightness
cannot produce a room estimate.

Damping is smoothed as a trailing mean of the latest three fresh room windows;
the window is cleared whenever either side is stale, silent, or unconfident.
This limits single-window jumps without carrying stale measurements across a
gap. Meso emits `CC 108 = round(damping * 127)` only while the room object is
fresh. The normal per-CC rate limit applies. Meso emits `CC 109` as a binary
self-echo gate (`127` active, `0` inactive); it does not emit feature monitor
CCs 102–106.

Meso reports the currently sustained drone root as `drone_pitch_class` in
`state.json`; its `self_echo` object contains `active`, elapsed `seconds`, and
`confidence`. Echo requires a fresh accepted mic pitch class with confidence
≥0.5 equal to that sustained root, a fresh room estimate, and
`loudness_ratio_db <= -3 dB` (the output dominates). The 20-second lock timer
starts at the first qualifying meso tick and clears when any condition stops
being true. Once a continuous lock lasts **more than 20 seconds**, meso emits
one `status` ledger event:

```json
{"event":"lock-escape","pitch_class":4,"seconds":20.1}
```

The event also carries its normal ledger timestamp. Escape forces the widest
six-note voicing bucket (including neighboring semitones). With no pitch-set
restriction, the drone root shifts up one semitone modulo 12. With an allowed
set containing other classes, it shifts clockwise to the next allowed class;
with a singleton set it retains that allowed root but uses the widest cluster.
The escaped voicing is held until the accepted mic class changes or a macro
recast arrives. The escape latch re-arms only after the echo condition clears.

The macro brief exposes top-level `room` (`fresh`, `damping`,
`loudness_ratio`) and `self_echo`. On a region's first brief and subsequent
region changes, it records that region's default `damping-mode` in the
`status` ledger:

| Region | `damping_mode` |
|---|---|
| Kleros | `embrace` |
| Mnemosyne | `compensate` |
| Auguries | `compensate` |
| Fearful Symmetry | `embrace` |
| A Grain of Sand | `embrace` |

An escape recorded since `last_macro_tick_monotonic` adds
`"suggest":"recast_pitch_set"` to the brief. The macro can answer with a
non-Live `pitch_recast` move, for example:

```json
{"kind":"pitch_recast","mode":"considered","reason":"recast after lock",
 "pitch_classes":[2,5,9]}
```

It is validated to contain 1–6 unique integer pitch classes in 0–11 and is
written into the additive inbox field
`"pitch_recast":{"pitch_classes":[2,5,9]}`. Older inboxes remain valid. Meso
uses the set for the drone root; an accepted class outside it maps to the
nearest class by circular semitone distance, with the lower class breaking a
tie. These are advisory analysis/state changes only; no Live mapping or write
is performed by this room-response path.
