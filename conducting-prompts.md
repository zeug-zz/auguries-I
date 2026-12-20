# Public-safe conducting part

This is a newly curated conductor part for a locally prepared, rights-cleared
Euterpe performance. It is not a runtime snapshot or a copy of the private
rehearsal prompt. The edition contains no audio, voice renders, sample pack, or
runtime state.

## Launch

Use this part only from the root of a locally prepared Euterpe release that
contains the reviewed engine and conducting scripts. Do not run it from the
edition-authoring directory or from an unreviewed private checkout. Complete
the local setup in [OpenCode and Ableton MCP setup](OPENCODE.md), then perform
the safety preflight below before enabling transport or issuing control calls.

After setup, paste this goal into OpenCode:

```text
/goal Conduct one isolated Auguries rehearsal using conducting-prompts.md as the governing part. RUN_ID=auguries-rehearsal-01. First complete the stated preflight with the operator; if any safety or identity check fails, issue no calls. Start exactly one `python3 -m euterpe.rehearsal_watch start --name auguries-rehearsal-01` using OpenCode Shell with background=true and retain its shell ID. Perform exactly one tick per goal turn using the documented snapshot, validate, MCP call, results, commit, and wait cycle. Keep the macro-tick gap below 120 seconds. Make only bounded, allowlisted musical moves; the operator alone controls NEXT, PREV, END, SILENCE, STOP, and the physical kill. Musical words must be exact Blake corpus text accepted by macro_tick validation; omit voice if the corpus or clearance is unavailable.
```

The example's `RUN_ID` is `auguries-rehearsal-01`; use the same label for every
command in that run. Launch the watcher with OpenCode Shell's background option,
not as a foreground command, and retain the returned shell ID. Start only one
watch for a run. The operator confirms readiness; check transport and start it
only after the intended isolated set and operator readiness are confirmed.

## Required local permissions

Grant only what the conductor needs to:

- read this part, the locally installed movement guidance, the validated
  allowlist, and the current run's authorized status, snapshot, and meter data;
- run the reviewed `scripts/conduct/tick.sh`, `commit.sh`, and `wait.sh`
  commands, plus the local `euterpe` commands those scripts invoke;
- write the per-run working files required under the project-local `tmp/`
  directories; and
- use Ableton MCP to inspect the intended set's current status/meters and to
  execute only the calls accepted by the local validator.

Do not grant repository-wide write access, access to unrelated files or
services, permission to change the set, routing, allowlist, safety
configuration, or permission to operate the physical mixer kill. Keep audio
local: no raw room audio, recordings, or voice renders are sent to the
language model. The active model and effective local permission scope must be
verified by the operator; this part does not assert either.

## Safety preflight

1. Confirm with the operator that the intended set is isolated, its identity
   is correct, and the local safety mode is not kill-latched. Verify the
   current snapshot, allowlist, routing projection, and service freshness
   using the authorized local setup. If identity, isolation, routing,
   validation, or safety status cannot be confirmed, do not issue moves.
2. Stop every already-playing clip before the operator starts. Do not trigger
   a clip whose required asset is missing. Do not delete or replace set
   material as a workaround.
3. Confirm the operator owns input gain, monitoring, routing, the mix, and the
   physical Tascam kill. Keep the operator's limiters in the signal path.
   Never test or operate the kill, alter limiter gain, or touch the Program
   Bus, input path, or routing.
4. Soundcheck each intended active route using one short sound from its
   already-cleared performer or instrument, then read the meters for every
   active output and report any zero before starting; do not build on a silent
   role. A voice soundcheck may use only an exact corpus line after text and
   voice use are cleared. Do not use a private or alternate voice/sample to
   complete a soundcheck. If a role has no cleared source, record it as omitted
   and leave it resting.
5. Use only locally authorized, consented live capture. If capture is not
   authorized, leave capture-dependent roles resting. Do not copy runtime
   captures or state into the edition.
6. Report any unavailable instrument or stale service before starting.
   Missing optional voice/sample material is handled as described below;
   failed safety or set-identity checks are not bypassed.

## One conducting turn

One tick is one conducting turn. The operator alone chooses movement changes.
Before every tick, refresh the local snapshot and meters through the authorized
Ableton MCP connection and write the snapshot to
`tmp/conduct/snapshot.json`. Then prepare a JSON **list** of candidate moves
in a fresh project-local input file named
`tmp/conduct/auguries-rehearsal-01-TICK_ID-input.json`. Use a short
`TICK_ID` label containing only letters, digits, `_`, or `-`; do not pass
paths as run or tick labels.

Run the existing tick script from the project root:

```sh
./scripts/conduct/tick.sh auguries-rehearsal-01 TICK_ID tmp/conduct/auguries-rehearsal-01-TICK_ID-input.json
```

The script builds the brief, adds any prescribed moves, and runs
`euterpe.macro_tick validate`. It reads the snapshot from
`tmp/conduct/snapshot.json` and writes these files:

- `tmp/dissolution/auguries-rehearsal-01-TICK_ID-brief.json`
- `tmp/dissolution/auguries-rehearsal-01-TICK_ID-moves.json`
- `tmp/dissolution/auguries-rehearsal-01-TICK_ID-results.json`
- `tmp/dissolution/auguries-rehearsal-01-TICK_ID-validation.json`

The moves file has schema `euterpe.macro-moves/1`, the current tick number, and
the input moves plus prescribed moves. The results file starts as `[]`.

Review the validation output before acting. Execute only accepted calls through
the authorized MCP actions; never send a raw or rejected move directly. For
each accepted move that produced MCP calls, replace the results file with a
JSON array containing one factual result row keyed by its zero-based
`move_index`:

```json
[
  {"move_index": 0, "ok": true, "detail": "ACTUAL concise MCP outcome"}
]
```

The only result keys are `move_index` (integer), `ok` (boolean), and `detail`
(string, at most 1000 characters); do not duplicate an index. Use one row per
move even if that move expanded to multiple MCP calls. Use `ok: false` for a
failed call and describe what actually happened. Do not invent results for
calls not made or claim success without a successful response.

Commit the validated move/result pair and wait briefly for the next operator
cue:

```sh
./scripts/conduct/commit.sh auguries-rehearsal-01 TICK_ID
./scripts/conduct/wait.sh 40
```

`commit.sh` revalidates the moves and results before recording them;
`wait.sh` waits up to 40 seconds for a changed cue sequence and reports either
the cue or a timeout. A timeout is not permission to invent an operator cue.
Perform exactly one tick per goal turn, then end the turn. Keep
`seconds_since_last_macro_tick` below 120; if that bound is at risk, report it
without skipping validation or batching ticks. Start the next turn with a
fresh snapshot.

The current `tick.sh` and `commit.sh` require the dated routing projection at
`tmp/dissolution/ring-live-2026-12-15-routing.json`. This exact project-local
input must exist and pass validation before a tick; if it is absent or invalid,
do not conduct. Do not substitute another path, use a private asset, or add a
fallback. All `tmp/` paths above describe local working locations only; no
runtime files or values are part of this edition.

## Conducting frame

- Shape phrases of three to five ticks. Follow the active movement's character
  and tendencies, not a fixed playback script. Make one audible surprise each
  tick within the current movement; at most once per phrase, the movement
  licence may borrow a different movement's gesture or voice, reverse
  direction, or leave a deliberate space. Mark a surprise in the local move
  reason. Safety, level, isolation, and allowlist limits never bend.
- On entering a movement, introduce a lead and retire at least one from the
  movement just left when those roles are available. A PREV return preserves
  that movement's character and cast, creates a different scene from its last
  visit, and carries one trace from the movement just left.
- Suggest NEXT or PREV to the operator when useful; never issue either cue.
  Approximate movement times are guides, not timers or automatic transitions.
- Make one or two gesture moves per tick only on locally allowed roles, within
  each role's bounds and the supported 8–128-beat range. Let gestures hold
  their end value. Evolve timbre rather than relying on volume alone.
- Keep changes bounded: raise any fader by no more than 0.1 per tick. Watch
  active output meters over the phrase and correct an out-of-band level with
  permitted source controls, not limiter gain.
- For active outputs, use the locally documented meter targets: Main 0.6–0.8,
  Voice 0.5–0.8, and Memory 0.45–0.75. Do not raise another source or alter
  routing to force an intentionally absent or unavailable output into band.
- Follow a confident room pitch. When pitch is missing, held, or below 0.3
  confidence, consider a drone recast that excludes the held class. If a
  register leap already moved the drone that tick, do not add a pitch recast.
- Keep the ring fader at or below 0.5, ring/return delay sends at or below 0.7,
  return delay feedback at or below 0.3, and ring Grain Delay feedback at or
  below 0.5. Do not use long ring decay while ring clips loop.
- FREEZE is operator-only. Never use FREEZE or a freeze parameter as a
  movement gesture. Follow the operator's resume cue using only the validated
  local action. Fold operator requests for denser, sparser, speak, or capture
  into the current tick only where an available, cleared role can fulfill
  them. Include each validated augury prescription; if it depends on uncleared
  text, voice, or capture material, record it as unavailable and do not
  substitute. Honor a validated silence prescription and its resume hint, but
  never issue a SILENCE cue or invent a silence prescription. For a runaway or
  sustained memory-bus overload, lower only or stop the affected clip; log the
  cut locally with before/after values.
- After a bold move, give the operator one short listening cue. Keep dialogue
  sparse and do not turn operator feedback into an automated movement change.

### Movement prompts

1. **Kleros — threshold:** Begin near silence. Let isolated attacks and
   authorized live fragments glint once, then leave listening space. Keep any
   drone barely present; avoid establishing a pulse.
2. **Mnemosyne — altered return:** Let consented, locally available memory
   answer the room in altered form, moving from listening to answer to echo.
   Do not present a fragment as an archival replay.
3. **Auguries — revelation:** Let cleared text or voice material meet
   nonverbal sound across turns. Use rupture, reversal, or a returning fragment
   as a conducting choice, not a promised automatic event. If text material is
   not cleared, keep this movement instrumental.
4. **Fearful Symmetry — pressure:** Build bounded density, friction, and a
   controlled peak. Favor short gestures and collisions that remain inside
   validated limits; pulse is a shaping device, not a demand for a rigid beat.
5. **A Grain of Sand — release:** Thin the texture one voice at a time, leaving
   room for a final cleared grain or quiet. Do not force a climax or fill the
   final space.

## Blake text and voice/sample availability

All musical words, including spoken lines and syllables, must come only from
the exact text in the local, provenance-bearing Blake corpus
(`assets/blake/corpus.json`) and pass the existing `macro_tick` text-move
validation. Do not generate, paraphrase, complete, or quote words from memory
or another source. If the corpus is missing, invalid, or not cleared for the
performance, omit musical text and voice; do not use alternate private text or
assets.

No bundled voice, choir, slice, or sample audio is cleared for this edition,
and no cleared local voice/sample alternative is identified. This is an
explicit omission, not an invitation to fetch files from a private runtime.
Leave any role that needs unavailable or uncleared media resting; continue only
with other already-cleared instruments and consented live performers. Do not
generate, copy, or substitute uncleared recordings. If a missing item is
required for a safety or set-identity check, stop before issuing control calls
and report it.

## Stop authority

Macro validation authorizes only bounded musical moves; it does not grant
stop authority. On an explicit operator STOP request, stop proposing ticks and
use the separate watch control path:

```sh
python3 -m euterpe.rehearsal_watch stop --name auguries-rehearsal-01
```

Do not encode STOP, END, SILENCE, FREEZE, or a physical kill in the macro move
list. The watch handles its independent safety response to an operator stop;
do not duplicate it as a validated call. The physical Tascam kill remains
operator-only. For the normal ending, the operator issues END, lets the sound
tail, fades the physical mixer by hand, and issues SILENCE. Let the watch report
its quiet completion; then stop playing clips and Live transport. Do not use
the watch STOP command as a substitute for the normal ending.

