import math
import random
import unittest

from euterpe.analysis_features import FeatureFrame
from euterpe.analysis_mapper import (
    AnalysisMapper,
    AnalysisMapperError,
    MapperConfig,
)
from euterpe.pitch_sets import EONTA_ARCHIVED_NOTE_LIST


def frame(
    sequence,
    at,
    *,
    source=0,
    onset=0,
    pitch_midi=-1.0,
    pitch_salience=0.0,
    loudness_db=-24.0,
    brightness_hz=1200.0,
):
    return FeatureFrame(
        sequence=sequence,
        source=source,
        loudness_db=float(loudness_db),
        brightness_hz=float(brightness_hz),
        onset=onset,
        pitch_midi=float(pitch_midi),
        pitch_salience=float(pitch_salience),
        received_at=float(at),
    )


def pulse_onset(tick, period_ticks=5):
    return int(tick % period_ticks == 0)


def onset_ticks_for_period(period_seconds, frame_count):
    onset_ticks = set()
    beat_index = 0
    while True:
        tick = math.ceil(beat_index * period_seconds * 10.0 - 1e-12)
        if tick >= frame_count:
            return onset_ticks
        onset_ticks.add(tick)
        beat_index += 1


def state_for_onsets(onset_times, *, end_time, config=None):
    config = config or MapperConfig()
    onsets = set(onset_times)
    frame_times = {tick / 10.0 for tick in range(int(end_time * 10) + 1)}
    frame_times.update(onsets)
    mapper = AnalysisMapper(config)
    for sequence, at in enumerate(sorted(frame_times)):
        mapper.observe(frame(sequence, at, onset=int(at in onsets)))
    return mapper.evaluate(end_time)


def jittered_pulse_ticks(bpm, seed, frame_count=450):
    rng = random.Random(seed + 9000)
    beat_period = 60.0 / bpm
    beat_time = 0.0
    onset_ticks = set()
    while beat_time < frame_count / 10.0:
        if rng.random() >= 0.2:
            tick = math.ceil(beat_time * 10.0 - 1e-12)
            if tick < frame_count:
                onset_ticks.add(tick)
        beat_time += beat_period * (1.0 + rng.uniform(-0.04, 0.04))
    return onset_ticks


class AnalysisMapperTests(unittest.TestCase):
    def test_density_uses_inter_onset_span_and_silence_is_zero(self):
        fixtures = (
            (120, 2.0, 41, 0.1, 2.0),
            (100, 2.0, 41, 0.1, 1.67),
            (72, 2.0, 43, 0.15, 1.2),
            (30, 10.0, 101, 0.1, 0.5),
        )
        for bpm, window, frame_count, tolerance, expected in fixtures:
            config = MapperConfig(window_seconds=window)
            mapper = AnalysisMapper(config)
            onset_ticks = onset_ticks_for_period(60.0 / bpm, frame_count)
            for tick in range(frame_count):
                at = tick * 0.1
                mapper.observe(
                    frame(
                        tick,
                        at,
                        onset=int(tick in onset_ticks),
                    )
                )
            state = mapper.evaluate((frame_count - 1) * 0.1)

            with self.subTest(bpm=bpm):
                self.assertAlmostEqual(
                    state.raw.density.value,
                    expected,
                    delta=tolerance,
                )
                self.assertAlmostEqual(
                    state.accepted.density_per_second,
                    expected,
                    delta=tolerance,
                )

        mapper = AnalysisMapper()
        for tick in range(21):
            mapper.observe(frame(tick, tick * 0.1))
        silence = mapper.evaluate(2.0)
        self.assertEqual(silence.raw.density.value, 0.0)
        self.assertLess(silence.raw.density.confidence, 0.45)
        self.assertIsNone(silence.accepted.density_per_second)

    def test_density_rejects_short_bursts_and_uses_configured_thresholds(self):
        close_onsets = state_for_onsets(
            (0.5, 0.625),
            end_time=1.5,
        )
        self.assertEqual(close_onsets.raw.density.value, 0.0)
        self.assertLess(close_onsets.raw.density.confidence, 0.45)

        qualifying_onsets = state_for_onsets(
            (0.1, 0.6, 1.1),
            end_time=2.0,
        )
        self.assertEqual(qualifying_onsets.raw.density.value, 2.0)
        self.assertGreaterEqual(qualifying_onsets.raw.density.confidence, 0.70)

        three_close_onsets = state_for_onsets(
            (0.1, 0.6, 1.0),
            end_time=2.0,
        )
        self.assertEqual(three_close_onsets.raw.density.value, 0.0)
        self.assertLess(three_close_onsets.raw.density.confidence, 0.45)

        stricter_count = state_for_onsets(
            (0.1, 0.6, 1.2),
            end_time=2.0,
            config=MapperConfig(min_density_onsets=4),
        )
        self.assertEqual(stricter_count.raw.density.value, 0.0)
        self.assertLess(stricter_count.raw.density.confidence, 0.45)

        stricter_span = state_for_onsets(
            (0.1, 0.6, 1.2),
            end_time=2.0,
            config=MapperConfig(min_density_span_seconds=1.2),
        )
        self.assertEqual(stricter_span.raw.density.value, 0.0)
        self.assertLess(stricter_span.raw.density.confidence, 0.45)

    def test_stable_120_bpm_and_pitch_class_pass_three_window_gate(self):
        mapper = AnalysisMapper()
        states = {}

        for tick in range(46):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    onset=pulse_onset(tick),
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                )
            )
            if tick in {5, 10, 15, 20, 25, 30, 35, 40, 45}:
                states[at] = mapper.evaluate(at)

        self.assertIsNone(states[2.5].raw.tempo.value)
        self.assertIsNone(states[3.5].accepted.tempo_bpm)
        self.assertIsNone(states[4.0].accepted.tempo_bpm)
        self.assertAlmostEqual(states[4.5].accepted.tempo_bpm, 120.0)
        self.assertNotIn("tempo", states[3.5].changed)
        self.assertNotIn("tempo", states[4.0].changed)
        self.assertIn("tempo", states[4.5].changed)
        self.assertEqual(states[1.5].accepted.pitch_class, 9)
        self.assertAlmostEqual(states[4.5].raw.tempo.value, 120.0)
        self.assertGreaterEqual(states[4.5].raw.tempo.confidence, 0.70)
        self.assertEqual(states[4.5].raw.density.value, 2.0)

    def test_tempo_change_waits_for_three_stable_windows_then_switches(self):
        mapper = AnalysisMapper()
        states = {}

        for tick in range(221):
            at = tick / 10
            onset = (
                pulse_onset(tick, 5)
                if tick < 80
                else pulse_onset(tick - 80, 6)
            )
            mapper.observe(frame(tick, at, onset=onset))
            if tick % 5 == 0 and tick >= 5:
                states[at] = mapper.evaluate(at)

        self.assertAlmostEqual(states[4.5].accepted.tempo_bpm, 120.0)
        self.assertAlmostEqual(states[10.5].accepted.tempo_bpm, 120.0)
        self.assertAlmostEqual(states[14.0].accepted.tempo_bpm, 120.0)
        self.assertAlmostEqual(states[21.0].accepted.tempo_bpm, 120.0)
        self.assertAlmostEqual(states[21.5].accepted.tempo_bpm, 120.0)
        self.assertAlmostEqual(states[22.0].raw.tempo.value, 100.0, delta=3.0)
        self.assertAlmostEqual(states[22.0].accepted.tempo_bpm, 100.0, delta=3.0)
        self.assertIn("tempo", states[22.0].changed)

    def test_measured_mode_does_not_snap_pitch_class_2(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(16):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    pitch_midi=62.0,
                    pitch_salience=1.0,
                )
            )
            if tick in {5, 10, 15}:
                state = mapper.evaluate(at)

        self.assertEqual(state.raw.pitch_class.top_pc, 2)
        self.assertEqual(state.raw.pitch_class.estimate.value, 2)
        self.assertEqual(state.raw.pitch_class.histogram[2], 16.0)
        self.assertEqual(state.accepted.pitch_class, 2)
        self.assertEqual(state.pitch_mode, "measured")
        self.assertIsNone(state.pitch_set_id)

    def test_measured_default_accepts_g_string_as_pitch_class_7(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(16):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    pitch_midi=67.0,
                    pitch_salience=0.9,
                )
            )
            if tick in {5, 10, 15}:
                state = mapper.evaluate(at)

        self.assertEqual(state.raw.pitch_class.estimate.value, 7)
        self.assertEqual(state.raw.pitch_class.top_pc, 7)
        self.assertEqual(state.accepted.pitch_class, 7)
        self.assertEqual(state.pitch_mode, "measured")
        self.assertIsNone(state.pitch_set_id)

    def test_constructed_eonta_set_snaps_only_after_raw_pitch_gate(self):
        for measured_class, expected_accepted in ((7, 8), (2, 0)):
            mapper = AnalysisMapper(
                MapperConfig(
                    pitch_mode="constructed",
                    pitch_set_id=EONTA_ARCHIVED_NOTE_LIST.set_id,
                )
            )
            states = []
            for tick in range(16):
                at = tick / 10
                mapper.observe(
                    frame(
                        tick,
                        at,
                        pitch_midi=60.0 + measured_class,
                        pitch_salience=0.9,
                    )
                )
                if tick in {5, 10, 15}:
                    states.append(mapper.evaluate(at))

            with self.subTest(measured_class=measured_class):
                self.assertIsNone(states[0].accepted.pitch_class)
                self.assertIsNone(states[1].accepted.pitch_class)
                state = states[2]
                self.assertEqual(state.raw.pitch_class.estimate.value, measured_class)
                self.assertEqual(state.raw.pitch_class.top_pc, measured_class)
                self.assertEqual(state.accepted.pitch_class, expected_accepted)
                self.assertEqual(state.pitch_mode, "constructed")
                self.assertEqual(
                    state.pitch_set_id,
                    EONTA_ARCHIVED_NOTE_LIST.set_id,
                )
                self.assertEqual(
                    state.pitch_set_provenance,
                    EONTA_ARCHIVED_NOTE_LIST.provenance,
                )

    def test_silence_does_not_invent_tempo_or_pitch(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(31):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    loudness_db=-120.0,
                    brightness_hz=0.0,
                )
            )
            if tick % 5 == 0:
                state = mapper.evaluate(at)

        self.assertIsNone(state.raw.tempo.value)
        self.assertEqual(state.raw.tempo.confidence, 0.0)
        self.assertIsNone(state.raw.pitch_class.top_pc)
        self.assertEqual(state.raw.pitch_class.estimate.confidence, 0.0)
        self.assertIsNone(state.accepted.tempo_bpm)
        self.assertIsNone(state.accepted.pitch_class)

    def test_deterministic_noise_never_passes_tempo_or_pitch_gate(self):
        mapper = AnalysisMapper()
        # Fixed irregular onset locations and a repeating pseudo-random class
        # order avoid an unseeded random dependency in this fixture.
        onset_ticks = {
            0, 1, 4, 6, 7, 11, 13, 16, 17, 21, 23, 24, 28, 31, 32,
            36, 37, 41, 43, 46, 47, 51, 54, 55, 58, 62, 64, 67, 68,
            72, 74, 75, 79, 82, 83, 87, 89, 92, 93, 97, 99, 100,
        }
        classes = (0, 7, 1, 9, 4, 11, 2, 8, 5, 3, 10, 6)
        last = None
        for tick in range(121):
            at = tick / 10
            pc = classes[(tick * 7 + tick // 3) % len(classes)]
            mapper.observe(
                frame(
                    tick,
                    at,
                    onset=int(tick in onset_ticks),
                    pitch_midi=60.0 + pc,
                    pitch_salience=0.8,
                )
            )
            if tick % 5 == 0:
                last = mapper.evaluate(at)

        self.assertLess(last.raw.tempo.confidence, 0.70)
        self.assertLess(last.raw.pitch_class.estimate.confidence, 0.70)
        self.assertIsNone(last.accepted.tempo_bpm)
        self.assertIsNone(last.accepted.pitch_class)

    def test_seeded_bernoulli_noise_does_not_pass_tempo_gate(self):
        # This deliberately mirrors the reported 400-frame stress fixture.
        # The allowance is at most 2 false accepts per 200 seeds for each
        # onset rate; current deterministic results are zero for all rates.
        for onset_probability in (0.15, 0.2, 0.35, 0.5, 0.6):
            accepted_seeds = []
            for seed in range(200):
                rng = random.Random(seed)
                mapper = AnalysisMapper()
                state = None
                for tick in range(400):
                    loudness = rng.uniform(-40.0, -10.0)
                    brightness = rng.uniform(500.0, 8000.0)
                    onset = int(rng.random() < onset_probability)
                    pitch_midi = rng.choice(
                        (-1.0, rng.uniform(30.0, 90.0))
                    )
                    salience = rng.uniform(0.0, 1.0)
                    at = tick * 0.1
                    mapper.observe(
                        FeatureFrame(
                            sequence=tick,
                            source=0,
                            loudness_db=loudness,
                            brightness_hz=brightness,
                            onset=onset,
                            pitch_midi=pitch_midi,
                            pitch_salience=salience,
                            received_at=at,
                        )
                    )
                    if tick % 5 == 0:
                        state = mapper.evaluate(at)

                if state.accepted.tempo_bpm is not None:
                    accepted_seeds.append(seed)

            with self.subTest(onset_probability=onset_probability):
                self.assertLessEqual(
                    len(accepted_seeds),
                    2,
                    msg=(
                    f"false tempo accepts at p={onset_probability}: "
                    f"{accepted_seeds}"
                ),
            )

    def test_seeded_bursty_noise_does_not_pass_tempo_gate(self):
        accepted_seeds = []
        for seed in range(200):
            rng = random.Random(seed)
            mapper = AnalysisMapper()
            state = None
            for tick in range(40):
                at = tick * 0.1
                onset_probability = 0.8 if tick < 20 else 0.05
                mapper.observe(
                    frame(
                        tick,
                        at,
                        onset=int(rng.random() < onset_probability),
                    )
                )
                if tick % 5 == 0:
                    state = mapper.evaluate(at)

            if state.accepted.tempo_bpm is not None:
                accepted_seeds.append(seed)

        self.assertLessEqual(
            len(accepted_seeds),
            2,
            msg=f"false tempo accepts for bursty noise: {accepted_seeds}",
        )

    def test_jittered_off_grid_tempos_lock_within_four_percent(self):
        lock_counts = {}
        for bpm in (72, 96, 120, 140, 165):
            locked = 0
            for seed in range(30):
                onset_ticks = jittered_pulse_ticks(bpm, seed)
                mapper = AnalysisMapper()
                state = None
                for tick in range(450):
                    at = tick * 0.1
                    mapper.observe(
                        frame(
                            tick,
                            at,
                            onset=int(tick in onset_ticks),
                        )
                    )
                    if tick % 5 == 0:
                        state = mapper.evaluate(at)

                estimate = state.accepted.tempo_bpm
                if (
                    estimate is not None
                    and abs(estimate - bpm) / bpm <= 0.04
                ):
                    locked += 1

            lock_counts[bpm] = locked
            with self.subTest(bpm=bpm):
                self.assertGreaterEqual(
                    locked,
                    27,
                    msg=f"{bpm} BPM locked in {locked}/30 seeds",
                )

    def test_tempo_fit_accepts_jittered_and_missing_pulses(self):
        fixtures = {}
        jittered_onsets = set()
        for beat_index in range(80):
            tick = beat_index * 5
            if beat_index % 5 == 0:
                offset = 1 if (beat_index // 5) % 2 == 0 else -1
                tick += offset
            jittered_onsets.add(tick)
        fixtures["20_percent_jitter"] = jittered_onsets

        missing_onsets = {
            beat_index * 5
            for beat_index in range(80)
            if beat_index % 4 != 1
        }
        fixtures["25_percent_missing"] = missing_onsets

        for fixture_name, onset_ticks in fixtures.items():
            mapper = AnalysisMapper()
            state = None
            for tick in range(401):
                at = tick * 0.1
                mapper.observe(
                    frame(
                        tick,
                        at,
                        onset=int(tick in onset_ticks),
                    )
                )
                if tick % 5 == 0:
                    state = mapper.evaluate(at)

            with self.subTest(fixture=fixture_name):
                self.assertIsNotNone(state.accepted.tempo_bpm)
                self.assertLessEqual(
                    abs(state.accepted.tempo_bpm - 120.0) / 120.0,
                    0.03,
                )

    def test_ambiguous_uniform_pitch_histogram_stays_low_confidence(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(61):
            at = tick / 10
            pc = tick % 12
            mapper.observe(
                frame(
                    tick,
                    at,
                    pitch_midi=60.0 + pc,
                    pitch_salience=1.0,
                )
            )
            if tick % 5 == 0:
                state = mapper.evaluate(at)

        self.assertAlmostEqual(sum(state.raw.pitch_class.histogram), 20.0)
        self.assertLess(state.raw.pitch_class.estimate.confidence, 0.70)
        self.assertIsNone(state.accepted.pitch_class)

    def test_stale_frames_hold_accepted_values_and_emit_no_changes(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(41):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    onset=pulse_onset(tick),
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                )
            )
            if tick % 5 == 0:
                state = mapper.evaluate(at)

        before = state.accepted
        stale = mapper.evaluate(5.1)
        self.assertTrue(stale.stale)
        self.assertFalse(stale.raw.fresh)
        self.assertEqual(stale.raw.tempo.confidence, 0.0)
        self.assertEqual(stale.raw.pitch_class.estimate.confidence, 0.0)
        self.assertEqual(stale.accepted, before)
        self.assertEqual(stale.changed, frozenset())
        self.assertEqual(
            stale.held,
            frozenset(
                {"tempo", "pitch_class", "loudness", "brightness", "density"}
            ),
        )

    def test_below_drop_threshold_holds_instead_of_clearing_pitch(self):
        mapper = AnalysisMapper(
            MapperConfig(
                pitch_mode="constructed",
                pitch_set_id=EONTA_ARCHIVED_NOTE_LIST.set_id,
            )
        )
        state = None
        for tick in range(16):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    pitch_midi=67.0,
                    pitch_salience=0.9,
                )
            )
            if tick in {5, 10, 15}:
                state = mapper.evaluate(at)
        self.assertEqual(state.raw.pitch_class.estimate.value, 7)
        self.assertEqual(state.accepted.pitch_class, 8)

        for tick in range(16, 41):
            at = tick / 10
            pc = (tick - 16) % 12
            mapper.observe(
                frame(
                    tick,
                    at,
                    pitch_midi=60.0 + pc,
                    pitch_salience=1.0,
                )
            )
            if tick % 5 == 0:
                state = mapper.evaluate(at)

        self.assertLess(state.raw.pitch_class.estimate.confidence, 0.45)
        self.assertEqual(state.accepted.pitch_class, 8)
        self.assertIn("pitch_class", state.held)
        self.assertNotIn("pitch_class", state.changed)

    def test_sources_remain_separate_and_combined_measures_use_the_mic(self):
        mapper = AnalysisMapper()
        state = None
        for tick in range(21):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=0,
                    onset=pulse_onset(tick, 5),
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                )
            )
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=1,
                    onset=pulse_onset(tick, 6),
                    pitch_midi=72.0,
                    pitch_salience=0.9,
                )
            )
            if tick in {5, 10, 15, 20}:
                state = mapper.evaluate(at)

        self.assertEqual(state.sources[0].pitch_class.top_pc, 9)
        self.assertEqual(state.sources[1].pitch_class.top_pc, 0)
        self.assertEqual(state.raw.pitch_class.top_pc, 9)
        self.assertEqual(state.accepted.pitch_class, 9)

    def test_active_mic_remains_combined_with_confident_silent_output_tap(self):
        mapper = AnalysisMapper()
        for tick in range(51):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=0,
                    onset=pulse_onset(tick, 5),
                    pitch_midi=69.0,
                    pitch_salience=0.8,
                    loudness_db=-45.0,
                    brightness_hz=1500.0,
                )
            )
            mapper.observe(
                frame(
                    tick,
                    at + 0.01,
                    source=1,
                    onset=pulse_onset(tick, 6),
                    pitch_midi=72.0,
                    pitch_salience=1.0,
                    loudness_db=-100.0,
                    brightness_hz=7000.0,
                )
            )

        state = mapper.evaluate(5.01)
        self.assertGreaterEqual(
            state.sources[1].loudness.confidence,
            state.sources[0].loudness.confidence,
        )
        self.assertGreaterEqual(
            state.sources[1].pitch_class.estimate.confidence,
            0.70,
        )
        self.assertGreaterEqual(state.sources[1].tempo.confidence, 0.70)
        for measure in ("tempo", "loudness", "brightness", "density"):
            self.assertEqual(
                getattr(state.raw, measure),
                getattr(state.sources[0], measure),
            )
        self.assertEqual(state.raw.pitch_class, state.sources[0].pitch_class)
        self.assertEqual(state.raw.loudness.value, -45.0)
        self.assertEqual(state.raw.pitch_class.top_pc, 9)
        self.assertAlmostEqual(state.raw.tempo.value, 120.0)

    def test_output_tap_never_replaces_silent_mic_measurements(self):
        mapper = AnalysisMapper()
        for tick in range(31):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=0,
                    loudness_db=-100.0,
                    brightness_hz=700.0,
                )
            )
            mapper.observe(
                frame(
                    tick,
                    at + 0.02,
                    source=1,
                    loudness_db=-110.0,
                    brightness_hz=2500.0,
                )
            )

        state = mapper.evaluate(3.02)
        self.assertTrue(state.raw.fresh)
        self.assertEqual(state.raw.loudness, state.sources[0].loudness)
        self.assertEqual(state.raw.brightness, state.sources[0].brightness)
        self.assertEqual(state.raw.loudness.value, -100.0)
        self.assertEqual(state.sources[1].loudness.value, -110.0)
        self.assertEqual(state.raw.density.value, 0.0)
        self.assertIsNone(state.raw.tempo.value)
        self.assertEqual(state.raw.tempo.confidence, 0.0)
        self.assertIsNone(state.raw.pitch_class.top_pc)
        self.assertEqual(state.raw.pitch_class.estimate.confidence, 0.0)

    def test_loud_confident_output_tap_pitch_and_tempo_never_change_mic_acceptance(self):
        combined = AnalysisMapper()
        mic_only = AnalysisMapper()
        for tick in range(71):
            at = tick / 10
            mic = frame(
                tick,
                at,
                source=0,
                onset=pulse_onset(tick, 5),
                pitch_midi=69.0,
                pitch_salience=0.9,
                loudness_db=-30.0,
                brightness_hz=1500.0,
            )
            mic_only.observe(mic)
            combined.observe(mic)
            combined.observe(
                frame(
                    tick,
                    at,
                    source=1,
                    onset=pulse_onset(tick, 6),
                    pitch_midi=72.0,
                    pitch_salience=1.0,
                    loudness_db=-10.0,
                    brightness_hz=9000.0,
                )
            )
            if tick in {50, 55, 60, 65, 70}:
                mic_only.evaluate(at)
                combined.evaluate(at)

        expected = mic_only.evaluate(7.0)
        state = combined.evaluate(7.0)
        self.assertGreaterEqual(state.sources[1].pitch_class.estimate.confidence, 0.70)
        self.assertGreaterEqual(state.sources[1].tempo.confidence, 0.70)
        self.assertGreater(state.sources[1].loudness.value, state.sources[0].loudness.value)
        self.assertEqual(state.sources[1].pitch_class.top_pc, 0)
        self.assertAlmostEqual(state.sources[1].tempo.value, 100.0, delta=0.1)
        self.assertEqual(state.raw, state.sources[0])
        self.assertEqual(state.accepted, expected.accepted)
        self.assertEqual(state.accepted.pitch_class, 9)
        self.assertAlmostEqual(state.accepted.tempo_bpm, 120.0, delta=0.1)
        self.assertEqual(state.accepted.loudness_db, -30.0)
        self.assertEqual(state.accepted.brightness_hz, 1500.0)

    def test_fresh_output_tap_does_not_make_stale_mic_combined_state_fresh(self):
        mapper = AnalysisMapper()
        mapper.observe(frame(1, 0.0, source=0, pitch_midi=69.0, pitch_salience=1.0))
        mapper.observe(
            frame(
                1,
                1.0,
                source=1,
                pitch_midi=72.0,
                pitch_salience=1.0,
                loudness_db=-10.0,
            )
        )
        state = mapper.evaluate(1.0)
        self.assertFalse(state.raw.fresh)
        self.assertTrue(state.sources[1].fresh)
        self.assertIsNone(state.accepted.pitch_class)
        self.assertIsNone(state.accepted.tempo_bpm)

    def test_active_loudness_floor_is_configurable_for_mic_only(self):
        mapper = AnalysisMapper(
            MapperConfig(active_loudness_floor_db=-90.0)
        )
        for tick in range(51):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=0,
                    loudness_db=-100.0,
                )
            )
            mapper.observe(
                frame(
                    tick,
                    at + 0.01,
                    source=1,
                    onset=pulse_onset(tick, 5),
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                    loudness_db=-85.0,
                )
            )

        state = mapper.evaluate(5.01)
        self.assertEqual(state.raw.loudness.value, -100.0)
        self.assertIsNone(state.raw.pitch_class.top_pc)
        self.assertIsNone(state.raw.tempo.value)
        self.assertEqual(state.sources[1].loudness.value, -85.0)

    def test_output_tap_never_falls_back_when_mic_is_below_activity_floor(self):
        mapper = AnalysisMapper()
        for tick in range(51):
            at = tick / 10
            mapper.observe(
                frame(tick, at, source=0, loudness_db=-100.0)
            )
            mapper.observe(
                frame(
                    tick,
                    at + 0.01,
                    source=1,
                    onset=pulse_onset(tick, 5),
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                    loudness_db=-20.0,
                    brightness_hz=9000.0,
                )
            )

        state = mapper.evaluate(5.01)
        self.assertEqual(state.raw.loudness.value, -100.0)
        self.assertEqual(state.raw.brightness.value, 1200.0)
        self.assertIsNone(state.raw.pitch_class.top_pc)
        self.assertIsNone(state.raw.tempo.value)

    def test_loudness_at_activity_floor_is_active(self):
        mapper = AnalysisMapper()
        for tick in range(51):
            at = tick / 10
            mapper.observe(
                frame(
                    tick,
                    at,
                    source=0,
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                    loudness_db=-80.0,
                )
            )
            mapper.observe(
                frame(
                    tick,
                    at + 0.01,
                    source=1,
                    pitch_midi=72.0,
                    pitch_salience=1.0,
                    loudness_db=-80.01,
                )
            )

        state = mapper.evaluate(5.01)
        self.assertEqual(state.sources[0].loudness.value, -80.0)
        self.assertGreaterEqual(state.sources[0].loudness.confidence, 0.70)
        self.assertEqual(state.raw.pitch_class, state.sources[0].pitch_class)
        self.assertEqual(state.raw.pitch_class.top_pc, 9)

    def test_input_and_evaluation_time_validation(self):
        mapper = AnalysisMapper()
        with self.assertRaises(AnalysisMapperError):
            mapper.observe(frame(0, 0.0, source=2))

        mapper.observe(frame(1, 1.0))
        with self.assertRaises(AnalysisMapperError):
            mapper.observe(frame(2, 0.9))
        mapper.evaluate(1.0)
        with self.assertRaises(AnalysisMapperError):
            mapper.evaluate(0.5)

    def test_internal_histories_remain_capped_after_ten_thousand_frames(self):
        config = MapperConfig(max_frames_per_source=128)
        mapper = AnalysisMapper(config)
        for sequence in range(10_000):
            at = sequence / 10
            mapper.observe(
                frame(
                    sequence,
                    at,
                    onset=1,
                    pitch_midi=60.0 + sequence % 12,
                    pitch_salience=0.5,
                )
            )

        self.assertEqual(mapper.buffered_frame_counts[0], 128)
        self.assertLessEqual(mapper.buffered_frame_counts[1], 128)
        self.assertEqual(
            mapper.buffered_onset_counts[0],
            config.max_ioi_intervals + 1,
        )
        self.assertLessEqual(
            mapper.buffered_onset_counts[1],
            config.max_ioi_intervals + 1,
        )
        state = mapper.evaluate(1001.0)
        self.assertTrue(state.stale)

    def test_config_and_returned_snapshots_are_immutable(self):
        mapper = AnalysisMapper()
        for tick in range(6):
            mapper.observe(
                frame(
                    tick,
                    tick / 10,
                    pitch_midi=69.0,
                    pitch_salience=0.9,
                )
            )
        state = mapper.evaluate(0.5)

        with self.assertRaises((AttributeError, TypeError)):
            state.raw.pitch_class.histogram[0] = 4.0
        with self.assertRaises(TypeError):
            state.sources[0] = state.raw
        with self.assertRaises(TypeError):
            mapper.buffered_frame_counts[0] = 0
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(min_onsets=2)
        self.assertEqual(MapperConfig().frame_quantum_seconds, 0.1)
        self.assertEqual(
            MapperConfig(frame_quantum_seconds=0.05).frame_quantum_seconds,
            0.05,
        )
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(frame_quantum_seconds=0.0)
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(min_density_onsets=2)
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(min_density_span_seconds=0.0)
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(active_loudness_floor_db=-121.0)
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(pitch_mode="unknown")
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(pitch_mode="measured", pitch_set_id="eonta-archived-note-list")
        with self.assertRaises(AnalysisMapperError):
            MapperConfig(pitch_mode="constructed", pitch_set_id="unknown-set")


if __name__ == "__main__":
    unittest.main()
