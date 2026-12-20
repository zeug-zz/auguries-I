# Auguries of Noise (Kleromancy I)

*A structured improvisation for room, collaborators, and Euterpe*

**Malcolm Riddoch & Euterpe LLM**  
**Duration:** approximately 30 minutes  
**Premiere:** Noise Lottery, Darkroom, Christchurch · 17 December 2026  
**With four collaborators**

## Performance notes for collaborators

Play as you would. You are the dice.

The room listens to you.

Whatever you play may return to you: displaced, repeated, slowed, multiplied, or gradually rendered unrecognisable.

Answer it. Ignore it. Feed it.

A sustained pitch may draw a choir out of the electronics. A breath may become a rhythm. A sound you have forgotten may return long after you have stopped playing.

Listen for the point at which you can no longer distinguish your contribution from that of the room.

Silence is material.

Allow the work to emerge from the room and, eventually, to disappear into it.

## Programme note

*Kleromancy* is divination by lot. A tick is one conducting turn; continuous processes keep playing between turns. The room is heard locally: a measured room frame can supply a chance draw, while Euterpe’s language-model conductor makes separate, considered choices. A lot is not a judgement, and neither guarantees a particular sound.

The five movements prescribe an order, character, and territory—not a playback script. Within each, conduct in phrases of three to five ticks. Make one surprise each tick, then spend the card’s licence no more than once in a phrase: borrow another movement’s voice or gesture, reverse direction, or leave a deliberate hole. On entering a movement, bring a new lead forward and retire one that has had its say. On PREV, return to that movement’s character and cast in a different scene, carrying one trace from the movement just left.

Let each layer travel at its own pace: a pitch can widen; memory can return altered, then break into grains; rhythm can lengthen its rotations; space can move from near and dry to suspended. Keep a soft drone’s excursions returning home. Follow a confident room pitch when it is present; when it is absent or uncertain, recast the seed: only when there is no prior pitch does the first pitch class in Euterpe’s chosen recast start the drone, for the choir to follow. Surprise and recasting are conducting choices, not automatic events.

William Blake is the music’s text. Natural voices may read whole lines at any point in the arc; robotic voices can answer with syllables, phonemes, cut-ups, and noise. Let them answer across time rather than fuse them into one gesture. A pitch-following choir and its clip-playing twin can bloom in sustained vowels or break into syllables; they are distinct roles, and their presence depends on the realised setup. Erasure, scattering, and phonetic reduction are musical transformations, not an invitation for collaborators to recite Blake. Euterpe’s spoken dialogue is not the musical text.

## Five movements

Times are guides for a total duration of about 30 minutes. Bands describe the intended territory of the index, from 0 (theme) to 1 (dissolved); the index glides rather than jumping at a transition. The operator alone chooses NEXT or PREV. Room lots and conductor judgement shape events inside the prescribed movement; neither promises a fixed sequence.

### 1. Kleros — the lot · 0–3 minutes · band 0.70–0.95

Begin near silence. Let room tone, breath, isolated attacks, and short captures establish a pointillist threshold. A fragment may glint once and leave the room listening. Keep the drone barely present, if used; allow space for the first room-derived possibilities rather than building a pulse.

### 2. Mnemosyne — memory · 3–10 minutes · band 0.25–0.75

Let memory answer the room. Fragments return displaced or altered, moving from listening to answer to echo; do not treat them as archival playback. A soft, room-following pitch may gather around them, and sustained vowels may bloom. The index may fall towards recognisable material and rise again as each return loses its edges.

### 3. Auguries · 10–17 minutes · band 0.05–0.60

Bring text and voice into focus. Whole Blake lines can meet robotic syllables and a choral field; allow them to answer across time rather than forcing them into unison. Erasure removes words while preserving their order; cut-up and phonetic fragments can follow. Ruptures—an unexpected silence, reversal, register leap, or returning fragment—are possibilities for the conductor, not guaranteed cues.

### 4. Fearful Symmetry · 17–25 minutes · band 0.40–0.90

Gather pressure through density, friction, and a controlled peak. Short gestures, collisions, and quasi-periodic rotations may press against the earlier stillness. Rotation rhythms distribute hits according to a turning phase and density threshold: simple ratios repeat; increasingly incommensurate rotations lengthen the cycle towards non-repetition. This is a way to shape pulse, not a requirement for a rigid beat. Keep the sound forceful but bounded.

### 5. A Grain of Sand · 25–30 minutes · band 0.80–1.00

Thin the texture one voice at a time. Sustained vowels and a narrowing drone can leave room for a final grain or a single line to surface, then recede. Do not force a grand climax or fill the last quiet. END begins the coda: it stops new attacks, but existing sound may continue as a tail. The operator then makes the physical mixer fade and calls the final SILENCE.

![Monochrome band chart: five proportionally timed movement blocks across the 0-to-1 dissolution index, each showing its intended index range; the bands guide the score rather than prescribe a trajectory.](figures/dissolution-field.svg)

## Layers and listening

The set map grounds the realised roles: drone, pitch-following choir, clip-playing choir rhythm, Blake voice, memory ring, slices, and grain. Other layer descriptions above are score possibilities, not proof that a role is active or audible in every setup. Listen for the room as a participant, not a source to overpower. A fragment’s return is no demand to repeat its original gesture; keep the uncertainty between a room lot, a conductor’s choice, and their encounter.

![Four monochrome lanes show pitch widening into a cluster, rhythm spacing out, memory breaking into fragments, and abstract voice units erased from left to right before cut-up and breath-like residue.](figures/orchestration-erasure.svg)

## Operator, system, and safety

The operator owns the form and the physical controls. NEXT advances; PREV revisits the earlier movement transformed, with its character and cast intact, a new scene, and one trace carried from the movement just left. Euterpe chooses the surprises and recasts. Only the operator changes movement. The operator owns input gain, monitoring, routing, mixer, and the physical Tascam Model 12 kill. Keep the operator’s limiter in the signal path. Safety outranks musical continuity.

For the coda, the operator presses END: new attacks stop, while already sounding material and effects are allowed to tail. The operator listens, fades the physical mixer by hand, then presses SILENCE. END does not fade the mixer or issue SILENCE.

The stereo room-mic pair feeds local analysis and capture only: no direct feed enters the PA, and mic monitoring is off. Audio runs locally at 48 kHz; the interface and captures are 24-bit, and internal processing is floating point. Max sends local MIDI control to Live over `IAC Driver Euterpe`. Raw room audio stays local; Euterpe’s choices use numeric analysis and performance state, not audio sent to the language model. The score describes materials and gestures; the set map and reports establish which instruments were actually implemented or heard.

![Signal-flow diagram: collaborators and audience form the room mix; microphone audio branches only to local analysis and captured memory; Euterpe receives numeric state, and memory playback enters Live, the operator mix, and PA speakers that return sound acoustically to the room. No mic-through path is shown.](figures/acoustic-circuit.svg)

---

[Decision notes, acknowledgments, citations, and version history](references.md).

[Blake text sources and rights scope](BLAKE-RIGHTS.md).

[License grants and third-party rights exceptions](LICENSE.md). These scoped
notices do not authorize publication of this local review stage.

[Print score (PDF)](score.pdf) · [Standalone collaborator part (PDF)](collaborator.pdf)

[OpenCode and Ableton MCP setup](OPENCODE.md)

[Public-safe conducting prompts](conducting-prompts.md)

[Live role reconstruction and runtime bootstrap](LIVE-BOOTSTRAP.md)

[Sound design, channels, and CC control](SOUND-CONTROL.md)
