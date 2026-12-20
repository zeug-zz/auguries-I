# Live role reconstruction and runtime bootstrap

This is a portable, owner-operated guide to reconstructing the Euterpe Live
roles and preparing the local runtime. It is based on
`docs/dissolution-set.json`, `docs/dissolution-allowlist.json`, the local
runtime parsers, and the conducting scripts. It does not provide or require a
native Live set (`.als`): construct the roles in a new blank set by hand. No
generator currently creates the Live set, snapshot, dated routing projection,
`config.json`, `mode.json`, or operator tempo configuration.

The owner retains authority over Live, Max, the audio interface, transport, and
physical mixer. Runtime MCP actions are limited to validator-accepted moves
described below. These steps do not verify a particular machine, Live session,
audio route, or hardware safety control.

## Prerequisites and safety boundary

- Work from the root of a locally prepared, reviewed Euterpe release. Follow
  [OpenCode and Ableton MCP setup](OPENCODE.md) for local OpenCode setup. This
  guide neither installs dependencies nor supplies credentials.
- Ableton Live 12 Suite is required. The local runtime also requires Python 3,
  `zsh`, SoX (`sox`), and macOS `/usr/bin/say` with an owner-approved installed
  voice. Check availability without installing anything:
  `command -v python3`, `command -v zsh`, `command -v sox`, and
  `/usr/bin/say -v '?'` (to list installed voices). If a required tool or voice
  is absent, stop and arrange authorized local setup; do not substitute an
  unreviewed voice or audio destination.
- The project pin is `ableton-studio-mcp@2.6.1`; the Live
  **AbletonStudioMCP Remote Script must have the same major.minor version**
  (2.6.x for that pin). Before connecting, run
  `uvx ableton-studio-mcp doctor`. After connecting, the owner can also call
  the MCP tool `get_remote_script_info`. If versions do not match, do not
  control Live. After installing or updating the Remote Script, restart Live
  and check again. In Live, select the AbletonStudioMCP control surface with
  Input and Output set to **None**. Use one Ableton MCP client at a time; do
  not use the legacy `AbletonMCP` Remote Script.
- Max 9 is required by the patch's `v8` JavaScript object, and `sigmund~` must
  resolve in Max. The required patch is `max/euterpe-listen.maxpat`. Install or
  enable only locally authorized audio devices and assets. The edition does
  not include voice renders, choir or slice samples, recordings, or runtime
  state; leave any role that depends on unavailable or uncleared media resting.
- The reference audio route requires the **BlackHole 16ch** device. It is not
  included or installed by this release. If it is unavailable, stop and do not
  substitute another loopback device; keep any dependent route or layer
  disabled until the owner has reviewed a replacement configuration.
- In Audio MIDI Setup › MIDI Studio › IAC Driver, create or select a dedicated
  bus named **Euterpe**. This release's Max patch uses `IAC Driver Euterpe`;
  Live displays the bus as `IAC Driver (Euterpe)`. In Live › Settings ›
  Link/Tempo/MIDI, enable the IAC bus as an **Input** with **Track** and
  **Remote** on. Keep Live's **Output** to IAC off to prevent a MIDI loop.
- Construct in a new, isolated blank Live set with transport stopped, all clips
  stopped, Max's master/IAC gate closed, and Max DSP off. Keep external output
  muted or otherwise inert under the owner's control while building. Do not
  trigger clips or make sound as part of reconstruction. Do not copy a private
  set or runtime, change a gate to make a route pass, or replace a missing
  device/sample with an unreviewed substitute.
- The Max `MASTER` starts off. It controls DSP and scoring, enables Max's monitor
  controls, then opens the IAC output gate; it does not start or stop the Python
  meso process. Leave it off throughout silent construction and do not open the
  gate until the owner has checked the set identity, routing, Live I/O, and
  physical monitoring path.
- Keep Lottery In monitoring off and its sends at zero; the owner also verifies
  that the interface/mixer does not directly monitor the room microphone to the
  PA. The software route check cannot establish external hardware monitoring.
  Raw room audio stays local to analysis/capture; only bounded numeric features
  and performance state are used by the conductor. Do not send raw audio,
  recordings, or voice renders to the language model.

## Prepare Max and the audio device (owner-only, silent)

Do these steps without starting transport, enabling Max DSP, or producing
sound:

1. In the local audio-device manager, create or verify a multichannel aggregate
   that combines the chosen audio interface and **BlackHole 16ch**. Set both
   applications and the aggregate to 48 kHz, use the interface as clock source,
   and enable drift correction only for BlackHole 16ch. The reference
   configuration uses a 24-bit interface/capture path; Live and Max process
   internally in floating point. Confirm the device names and each channel
   against the actual local configuration.
2. In Live 12 Suite's Audio settings, select the local aggregate. In Max's Audio
   Status, select the same aggregate as the input device. Confirm the expected
   channel lists against the local device configuration; the reference map is
   28 aggregate inputs and 26 outputs. Do not assume this map or any physical
   connection is present on another machine.
3. In Max, use **File → Open** to open this release's
   `max/euterpe-listen.maxpat`. Limit Max's project search path to this release's
   `max/` directory only; do not add the repository root, private checkout, or
   archive paths. Confirm the patch opens without missing-object errors and
   that `sigmund~` resolves. If it does not, stop rather than substituting an
   object or path. Leave Max DSP off until the owner has completed the later
   set, route, and physical-monitoring checks.

## Reconstruct the set manually

Use the track names, order, kinds, devices, and displayed values in
`docs/dissolution-set.json` as the source of truth. The abbreviated role table
below is not a substitute for those device/settings rows. The exact role names
must also match `docs/dissolution-allowlist.json`; do not edit the allowlist to
fit a different set.

Create the 23 tracks in this order (indices are Live/MCP zero-based indices):

| Index | Track name | Allowlist role (if any) |
|---:|---|---|
| 0 | `Auguries · Mnemosyne` | `auguries_mnemosyne` |
| 1 | `Auguries · Program Bus` | `program_bus` |
| 2 | `Auguries · Cues` | `auguries_cues` |
| 3 | `Auguries · Voice` | `auguries_voice` |
| 4 | `Auguries · Lottery In` | `lottery_in` |
| 5 | `Auguries · Choir` | `auguries_choir` |
| 6 | `Euterpe · Karen` | `karen` |
| 7 | `Euterpe · Vocaliser` | `voice` |
| 8 | `Dissolve · Drone` | `drone` |
| 9 | `Dissolve · Choir` | `choir` |
| 10 | `Dissolve · Choir Rhythm` | `choir_rhythm` |
| 11 | `Dissolve · Resonator MIDI` | `resonator_midi` |
| 12 | `Dissolve · Slices A` | `slices_a` |
| 13 | `Dissolve · Slices B` | `slices_b` |
| 14 | `Dissolve · Gate` | `gate_mod` |
| 15 | `Dissolve · Grain` | `grain` |
| 16 | `Dissolve · Mnemosyne ring` | `mnemosyne_ring` |
| 17 | `Dissolve · Output tap` | `output_tap` |
| 18 | `Bus · Voice` | — |
| 19 | `Bus · Memory` | — |
| 20 | `Stem · Voice` | — |
| 21 | `Stem · Memory` | — |
| 22 | `Dissolve · Slices` | `slices_audio` |

Add the `A-Reverb` and `B-Delay` return tracks. Route both to
`Auguries · Program Bus`; use their exact device rows in the set description.
Add scenes named `AON 1 · Kleros`, `AON 2 · Mnemosyne`,
`AON 3 · Auguries`, `AON 4 · Fearful Symmetry`,
`AON 5 · A Grain of Sand`, `EUT capture`, and the exact set-identity marker
`EUT SET · dissolution-studio`. The allowlist additionally names the gesture
scene `EUT gestures`, which is absent from the set description's `scenes`
array: create that scene manually if gestures are to be used, and do not propose
gesture moves until the current snapshot confirms it. No scene generator exists.

Preserve these safety-critical routes while applying the remaining per-track
settings from the set description:

- `Auguries · Lottery In`: Ext. In 1/2, monitoring off, muted, output
  `Sends Only`, and all sends zero. No other Live track may take input from
  Lottery In or Ext. In 1/2.
- `Dissolve · Slices`: Ext. In 17/18, monitoring In, output to `Bus · Memory`.
  The owner enables Live Input Config 17/18 for BlackHole 16ch channels 5–6
  (`dac~ 15 16`). Never route a Live track to Ext. Out 15/16; that would feed
  the sampler output back into its input.
- `Euterpe · Vocaliser`: use the set-description Ext. In 13/14 and route to
  `Bus · Voice`. The voice stream, when locally available and authorized, uses
  BlackHole 16ch output channels 1–2. Voice is not a raw-microphone feed.
- `Dissolve · Output tap`: take `Auguries · Program Bus` Post Mixer and route
  to Ext. Out 13/14. The documented tap is Ext. Out 13/14 → BlackHole 16ch
  channels 3/4 → aggregate inputs 15/16 → Max `adc~ 15 16`; it is
  analysis-only and must never be routed back to a Live input. The owner
  enables Live Output Config 13/14 and verifies the channel assignment and
  no-return path locally.
- `Bus · Voice` and `Bus · Memory` feed the Program Bus. Stem · Voice and
  Stem · Memory are Post Mixer taps to Ext. Out 3/4 and 5/6 respectively; Main
  uses Ext. Out 1/2 → physical Tascam Model 12 channels 9/10, as recorded in
  `docs/dissolution-set.json:908`. This is the documented intended patch, not
  proof of the local hardware route: the owner must verify the USB return and
  physical Tascam Model 12 connection locally, never assume it from the
  channel name. Keep stem returns out of the PA mix.

Apply these UI-only settings after constructing the rows; no generator exists:

1. Set the Vocaliser Vocoder carrier to External from `Dissolve · Drone`.
2. Set Spectral Resonator Mode to MIDI and its MIDI From source to
   `Dissolve · Resonator MIDI` on the Vocaliser and Mnemosyne ring.
3. Configure the Live input/output channel settings above, the IAC input with
   Track/Remote enabled and IAC output disabled.
4. Map CC 107 directly to its documented chain parameters; do not add or use
   Dissolve racks as a workaround.
5. Keep the operator's limiters in the signal path. Make the initial routing
   only by manual Live UI while the set is isolated. Never use conductor code,
   MCP runtime moves, or automation to alter input gain, monitoring,
   routing, mute/solo, master, Program Bus, Output tap, kill, or arm controls.

The Live API does not expose a set file name or path. The exact scene
`EUT SET · dissolution-studio` is the identity marker used by the allowlist and
mode file; a different `.als` filename is not a substitute. If the marker,
role names, routing, or required limiter/device checks do not match, stop and
correct the owner-built set rather than changing the identity or bypassing a
check.

## Local inputs: create and refresh in dependency order

Runtime files belong under the project-local `tmp/` directory. Create the
working directories from the project root, after confirming they are local
directories rather than symlinks:

```sh
mkdir -p tmp/conduct tmp/dissolution/logs tmp/live-analysis/logs
```

There is no command that exports the Live snapshot or routing projection. Both
are manual MCP capture and local file-save steps. `scripts/conduct/tick.sh`
consumes the saved snapshot; despite its refresh comment, it does not call Live
or refresh the file.

| Input | Create/refresh action | Expected result and next validation |
|---|---|---|
| `tmp/conduct/snapshot.json` | After manual set construction, the owner calls the Ableton MCP tool `get_session_snapshot` with `include_params: true`. Decode the snapshot JSON returned by the tool and save that JSON document itself at this path; do not save the outer MCP response/tool-result wrapper. Refresh it before every tick and after any set change. There is no snapshot-export command. | JSON schema `ableton_studio_mcp.snapshot/1`, with `session`, `tracks`, `return_tracks`, and `scenes`; preserve all MCP-provided indices and returned parameter data. The rebuilt set has 23 tracks and two returns. Confirm transport is stopped during construction and that the exact identity-marker scene is present. The conducting scripts use this path; the standalone `macro_tick` default is `tmp/dissolution/snapshot.json`, so pass `--snapshot tmp/conduct/snapshot.json` when using it directly. |
| `tmp/dissolution/ring-live-2026-12-15-routing.json` | After the snapshot is final, call `get_track_routing` once for every row in `snapshot.tracks`, using that row's zero-based MCP index. Save each raw result under that index in one manually assembled JSON file. Do not transform the MCP results. There is no routing-projection generator. | Exact envelope: `{"schema":"euterpe.track-routing/1","tracks":{"<track_index>":<raw result>}}`. Keys are canonical zero-based index strings; every snapshot track needs a row whose `name` equals that snapshot track. A route result needs `input`/`output` objects and a string `monitoring` value. Recapture all rows after a track list, name, or routing change. This dated path is hard-coded by `tick.sh` and `commit.sh`; do not substitute the generic `tmp/dissolution/routing.json` default or add a fallback. |
| `tmp/dissolution/config.json` | For a reproducible, explicit layer selection, the owner authors strict JSON manually before starting meso. There is no config generator. Use schema `euterpe.dissolution-config/1`; the optional fields are `seed`, `max_state_age_seconds`, and booleans `drone`, `choir`, `resonator`, `slices`, `gate`, `grain`, `ccs`. Keep it within 4 KiB and under `tmp/`. | `parse_dissolution_config` in `euterpe.meso_protocol` accepts only these keys; the seed must be a non-empty string of at most 128 characters and `max_state_age_seconds` must be finite and greater than zero. Omitted flags default to **true**; if the file or seed is omitted, meso uses defaults and generates a random seed at startup, so the run is not reproducible. Explicitly select only intended, locally cleared layers. A malformed file can leave meso on defaults and sets `config-invalid` in state/status; treat that as a stop condition, not as permission to continue. |
| `tmp/dissolution/mode.json` | The owner authors this file manually only after checking the actual set and isolation. There is no mode-file generator. Do not copy a private runtime file or use an example as evidence of current safety. | `euterpe.macro-mode/1` requires exactly: `schema`, `mode`, `set_name`, `scratch_authorized`, `isolated`, `verified`, `owner_armed`, `armed_set_name`, `current_state`, `allowlisted_actions`, `rehearsed_actions`, and `kill_latched`. Keep it within 4 KiB. `schema`, `mode`, and `set_name` are strings; the five `scratch_authorized`/`isolated`/`verified`/`owner_armed`/`kill_latched` fields are booleans; `armed_set_name` is a string or null; `allowlisted_actions` and `rehearsed_actions` are arrays of supported action-name strings. `set_name` must equal `EUT SET · dissolution-studio`. `mode` is `development`, `rehearsal`, or `performance`; `current_state` is `active`, `held`, or `listening`; the only supported action names are `play_rehearsed_clip` and `set_musical_parameter`. For development/rehearsal, the parser requires `owner_armed: false` and `armed_set_name: null`; the write gate permits only an owner-authorized, isolated scratch set. An isolated rehearsal therefore needs `mode: rehearsal`, `scratch_authorized: true`, `isolated: true`, and `kill_latched: false`. Performance writes additionally require `verified: true`, `owner_armed: true`, `armed_set_name` equal to `set_name`, `current_state: active`, and the action both allowlisted and rehearsed. Missing/invalid mode rejects Live writes. This file is a fail-closed policy input, not authentication or a physical interlock; the owner must independently verify isolation and safety. |
| `tmp/live-analysis/operator.json` (optional tempo input) | If an operator tempo source is needed, the owner authors this file manually before starting the analysis service. There is no config generator. The conducting scripts use this default path. | Strict schema `euterpe.operator/1`, max 4 KiB; optional keys are `tempo_source`, `manual_bpm`, `band_percent`, and `band_confidence`. Source is `manual`, `measured`, or `measured-within-band`; if unset, it resolves to `manual` when a BPM is given and otherwise `measured`. BPM is 20–999, band is greater than 0 through 20 percent, and confidence is 0–1 (default 0.25). Manual requires a BPM; measured-within-band requires both BPM and band. Invalid configuration appears as `tempo_source.config_error`; do not infer a tempo or bypass the owner setting. |

The snapshot and routing projection must describe the same current Live state.
`set_check` rejects incomplete/mismatched routing and disables affected layers;
the macro validator rejects Live writes when its routing/set checks fail. The
Python checker does not connect to Live. The offline software checks
`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_set_check tests.test_dissolution_set_doc -q`
exercise code and fixtures only; they do not verify the current set or
hardware.

## Start and validate an isolated rehearsal

Only after the owner has completed the manual/UI steps, saved the local inputs,
confirmed an isolated scratch set, and kept the Max master/IAC gate closed during
construction, start the required local processes from the project root. These
are existing commands, not commands run by this edition author:

```sh
nohup python3 -m euterpe.analysis_service \
  > tmp/live-analysis/logs/analysis-service.log 2>&1 < /dev/null &
nohup python3 -m euterpe.meso \
  > tmp/dissolution/logs/meso.log 2>&1 < /dev/null &
```

After meso has published current state, check the freshness gate:

```sh
python3 -m euterpe.runctl status
```

Do not launch the voice engine unless this reports `meso` as `fresh`. If meso is
missing or stale, stop here and diagnose it; do not launch voice against stale
meso state.

Only after that gate passes, start the voice engine if the authorized local
corpus/voice material and the voice engine's required local output are available:

```sh
nohup python3 -m euterpe.voice_engine \
  > tmp/dissolution/logs/voice.log 2>&1 < /dev/null &
```

Then check all intended services:

```sh
python3 -m euterpe.runctl status
```

Expected output names `meso`, `voice_engine`, and `analysis_service` as
`fresh` or `stale`. Meso must be fresh before conducting; require fresh
analysis-service state when using measured features. An omitted voice engine
may show stale because it was not started. If voice is intended, require the
voice engine to start and update state; do not waive a stale in-use service.
`runctl status` checks file freshness only; it does not inspect Live, the set
identity, routing, audio, or the physical kill.

Once services have produced current state, the owner may inspect the live set
check with the existing command:

```sh
python3 -m euterpe.macro_tick brief \
  --snapshot tmp/conduct/snapshot.json \
  --allowlist docs/dissolution-allowlist.json \
  --routing tmp/dissolution/ring-live-2026-12-15-routing.json
```

Read `set_identity_ok`, `set_check.performance_ok`,
`set_check.failing_codes`, `set_check.disabled_layers`, and the resolved/missing
roles. Require the exact identity marker and passing checks for every intended
layer. Treat disabled layers as unavailable; do not remove or bypass a check.
This is a runtime check, **not read-only**: `brief` records ledger entries.
Python only validates and prints; the conductor executes only calls explicitly
returned as accepted by `macro_tick validate` through the one authorized MCP
client. Do not issue a Live call for a rejected move.

Before any soundcheck, the owner verifies the physical output/monitoring path
and limiter positions. With Live transport stopped and the set still isolated,
the owner may enable Max `MASTER` for the conducting guide's brief route
soundcheck; this starts DSP and opens IAC only after enabling Max's monitor
controls. Keep all clips stopped during reconstruction. If an unexpected route
or sound appears, switch `MASTER` off and stop. Follow
[Public-safe conducting prompts](conducting-prompts.md) for the route
soundcheck and readiness checks; the owner alone decides when to start
transport.

For a rehearsal, start exactly one watcher through OpenCode Shell in
background mode and retain its shell ID. Use the same run name in the
conducting commands:

```sh
python3 -m euterpe.rehearsal_watch start --name auguries-rehearsal-01
```

Use [Public-safe conducting prompts](conducting-prompts.md) for the one-tick
cycle, fresh snapshot, validated MCP calls, results, commit, and wait steps.
The owner alone confirms readiness and controls transport. Neither snapshot nor
routing is refreshed by the tick/commit scripts.

## Stop and troubleshoot

- If `uvx ableton-studio-mcp doctor` or `get_remote_script_info` reports a
  missing/mismatched Remote Script, or Live is connected to the legacy script,
  stop. Have the owner correct the version/setup, restart Live, and check again.
  Do not try another MCP client against the same Live port.
- If `set_identity_ok` is false, the exact marker scene is missing, or a
  required `set_check` route/limiter/IAC check fails, issue no moves. Refresh
  the snapshot and every routing row after owner corrections; never change the
  marker, allowlist, or validator to make the result pass.
- If the mode file is missing, malformed, names another set, claims isolation
  that the owner cannot confirm, or has `kill_latched: true`, do not issue
  writes. If state reports `config-invalid` or the operator config reports a
  `config_error`, correct the owner-authored file before continuing.
- If a service is stale, inspect its project-local log and do not start a
  second copy blindly. `runctl status` does not identify processes or signal
  them.
- For the normal coda, the operator issues END, lets the sound tail, fades the
  physical mixer by hand, then issues SILENCE. The owner then stops playing
  clips and Live transport. Do not use a process stop or watcher STOP as a
  substitute for that sequence. The physical Tascam Model 12 kill remains
  operator-only and is not tested by this guide.
- To request graceful shutdown of the Python runners after the performance,
  use the file-based stop controls, then check freshness:

  ```sh
  python3 -m euterpe.runctl stop meso
  python3 -m euterpe.runctl stop analysis_service
  python3 -m euterpe.runctl stop voice_engine
  python3 -m euterpe.runctl status
  ```

  These commands create stop markers under project `tmp/`; they do not signal
  processes, control Live, stop transport, or operate the physical mixer. The
  separate `python3 -m euterpe.rehearsal_watch stop --name auguries-rehearsal-01` command
  is for an explicit operator STOP request, not normal END/tail/SILENCE closure.

No live or hardware verification was performed to write this guide.
