
Your steps, once that's in
1. In Max, switch your ON/OFF toggle on. That turns on DSP, the master and IAC.
2. In Live, press ⌘M (MIDI Map mode) and click a target. I've repeated the suggestions from earlier below.
3. Tell me "learn 107", or whichever CC. I trigger the sweep, and Live assigns it.
4. Set the Min/Max range in Live's mapping browser on the left. You can map one CC to several targets: just repeat with the next target.
5. Press ⌘M again to leave, then save the set. The mappings live in the set file.
6. Note check: I send test notes on channels 1–6 and you say what you hear. Drone (ch 1) and the resonators (ch 3) should respond now. Choir (ch 2) stays silent until its phonemes are loaded in task 6.4. Slices and Grain (ch 4 and 6) stay silent until fragments or cut-ups load. Gate (ch 5) is silent by design, because it only feeds side-chains.
7. Tell me what you mapped. A builder fills in the mapping record with "Recorded map version: 1", and I re-run the set check. That should clear the last failure, map_version.
Suggested targets (ranges are suggestions):

CC 107	dissolution	
Vocaliser: Spectral Time Dry Wet (40–90%), 
Hybrid Reverb Decay. Ring: Grain Delay Feedback (20–60%), 
Spectral Time Dry Wet

CC 8 / 9	sends A/B	
Send A / B on Drone, Choir, Vocaliser and Ring (0–60%)

CC 102	loudness	
Ring Spectral Resonator Decay

CC 103	brightness	
Drone pad filter cutoff

CC 104	density	
Ring Grain Delay Spray

CC 106	salience	
Vocaliser Spectral Resonator Dry Wet

CC 108	damping	
Vocaliser Hybrid Reverb damping or tone

CC 109	self-echo	
Ring Grain Delay Random Pitch

CC 111	rotation phase	
Spectral Resonator Mod Rate

Leave all faders, gains and the Program Bus unmapped. CCs 10–11 (sends C–D), 105 (onset), 110 (lot pulse) and 15–19 (region markers) are optional; skip them unless something specific occurs to you.