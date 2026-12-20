import json
import os
from contextlib import contextmanager
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import euterpe.analysis_service as analysis_service
from euterpe.analysis_mapper import AnalysisMapper
from euterpe.analysis_service import (
    AnalysisService,
    AnalysisServiceError,
    read_summary,
)
from euterpe.tempo_source import OPERATOR_CONFIG_SCHEMA


REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_SCRATCH_DIR = REPO_ROOT / "tmp" / "test-tempo-source-service"


def operator_document(**fields):
    return {"schema": OPERATOR_CONFIG_SCHEMA, **fields}


class TempoSourceServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def temporary_directory(self):
        with tempfile.TemporaryDirectory(
            prefix="test_tempo_source_",
            dir=TEST_SCRATCH_DIR,
        ) as temporary:
            sandbox_root = Path(temporary)
            live_analysis_dir = sandbox_root / "tmp" / "live-analysis"
            live_analysis_dir.mkdir(parents=True)
            with patch.object(analysis_service, "_REPO_ROOT", sandbox_root):
                yield sandbox_root

    @staticmethod
    def write_config(path, value, mtime_ns):
        path.write_text(json.dumps(value), encoding="utf-8")
        os.utime(path, ns=(mtime_ns, mtime_ns))

    def test_manual_source_is_in_summary_without_replacing_raw_or_mapper_tempo(self):
        with self.temporary_directory() as temporary:
            sandbox_root = Path(temporary)
            directory = sandbox_root / "tmp" / "live-analysis"
            operator_path = directory / "operator.json"
            self.write_config(
                operator_path,
                operator_document(manual_bpm=130.9),
                1_700_000_000_000_000_000,
            )
            mapper = AnalysisMapper()
            state = mapper.evaluate(0.0)
            service = AnalysisService(
                mapper=mapper,
                summary_path=directory / "summary.json",
                operator_config_path=operator_path,
                repo_root=sandbox_root,
                monotonic_clock=lambda: 1.0,
                unix_clock=lambda: 100.0,
            )

            service._publish(state, 0.0)
            summary = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=sandbox_root,
            )

            self.assertIsNotNone(summary)
            self.assertEqual(
                summary["tempo_source"],
                {
                    "mode": "manual",
                    "manual_bpm": 130.9,
                    "band_percent": None,
                    "verified_bpm": 130.9,
                    "raw_bpm": None,
                    "raw_confidence": 0.0,
                    "config_error": None,
                },
            )
            self.assertIsNone(summary["raw"]["tempo"]["value"])
            self.assertIsNone(summary["accepted"]["tempo"]["value"])

    def test_config_reloads_on_mtime_change_and_invalid_file_keeps_last_valid(self):
        with self.temporary_directory() as temporary:
            sandbox_root = Path(temporary)
            directory = sandbox_root / "tmp" / "live-analysis"
            operator_path = directory / "operator.json"
            base_mtime = 1_700_000_000_000_000_000
            self.write_config(
                operator_path,
                operator_document(
                    tempo_source="manual",
                    manual_bpm=130.9,
                ),
                base_mtime,
            )
            mapper = AnalysisMapper()
            state = mapper.evaluate(0.0)
            service = AnalysisService(
                mapper=mapper,
                summary_path=directory / "summary.json",
                operator_config_path=operator_path,
                repo_root=sandbox_root,
                monotonic_clock=lambda: 1.0,
                unix_clock=lambda: 100.0,
            )

            service._publish(state, 0.0)
            first = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=sandbox_root,
            )
            self.assertEqual(first["tempo_source"]["mode"], "manual")
            self.assertEqual(first["tempo_source"]["verified_bpm"], 130.9)

            self.write_config(
                operator_path,
                operator_document(
                    tempo_source="measured",
                    manual_bpm=130.9,
                ),
                base_mtime + 1_000_000_000,
            )
            service._publish(state, 0.5)
            reloaded = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=sandbox_root,
            )
            self.assertEqual(reloaded["tempo_source"]["mode"], "measured")
            self.assertIsNone(reloaded["tempo_source"]["verified_bpm"])
            self.assertIsNone(reloaded["tempo_source"]["config_error"])

            self.write_config(
                operator_path,
                operator_document(tempo_source="manual"),
                base_mtime + 2_000_000_000,
            )
            service._publish(state, 1.0)
            invalid = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=sandbox_root,
            )
            self.assertEqual(invalid["tempo_source"]["mode"], "measured")
            self.assertEqual(
                invalid["tempo_source"]["manual_bpm"],
                130.9,
            )
            self.assertEqual(
                invalid["tempo_source"]["config_error"],
                "manual_tempo_requires_bpm",
            )

            self.write_config(
                operator_path,
                operator_document(
                    tempo_source="measured-within-band",
                    manual_bpm=130.9,
                    band_percent=5,
                    band_confidence=0.3,
                ),
                base_mtime + 3_000_000_000,
            )
            service._publish(state, 1.5)
            recovered = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=sandbox_root,
            )
            self.assertEqual(
                recovered["tempo_source"]["mode"],
                "measured-within-band",
            )
            self.assertEqual(recovered["tempo_source"]["verified_bpm"], 130.9)
            self.assertIsNone(recovered["tempo_source"]["config_error"])

    def test_cli_fields_override_operator_file_fields(self):
        with self.temporary_directory() as temporary:
            root = Path(temporary)
            config_dir = root / "tmp" / "live-analysis"
            config_dir.mkdir(parents=True, exist_ok=True)
            self.write_config(
                config_dir / "operator.json",
                operator_document(
                    tempo_source="manual",
                    manual_bpm=120,
                    band_percent=5,
                    band_confidence=0.4,
                ),
                1_700_000_000_000_000_000,
            )
            captured = []

            def capture_run(service, **_kwargs):
                service._operator_tempo_config.refresh()
                captured.append(service._operator_tempo_config.config)

            with patch.object(analysis_service, "_REPO_ROOT", root), patch.object(
                AnalysisService,
                "run",
                capture_run,
            ):
                result = analysis_service.main(
                    [
                        "--summary",
                        str(config_dir / "summary.json"),
                        "--operator-config",
                        str(config_dir / "operator.json"),
                        "--tempo-source",
                        "measured-within-band",
                        "--manual-bpm",
                        "130.9",
                        "--band-confidence",
                        "0.3",
                    ]
                )

            self.assertEqual(result, 0)
            self.assertEqual(len(captured), 1)
            self.assertEqual(captured[0].mode, "measured-within-band")
            self.assertEqual(captured[0].manual_bpm, 130.9)
            self.assertEqual(captured[0].band_percent, 5.0)
            self.assertEqual(captured[0].band_confidence, 0.3)

    def test_explicit_operator_path_overrides_present_runtime_default(self):
        with self.temporary_directory() as temporary:
            root = Path(temporary)
            config_dir = root / "tmp" / "live-analysis"
            config_dir.mkdir(parents=True, exist_ok=True)
            runtime_path = config_dir / "operator.json"
            explicit_path = config_dir / "test-operator.json"
            self.write_config(
                runtime_path,
                operator_document(
                    tempo_source="measured-within-band",
                    manual_bpm=130.9,
                    band_percent=5,
                    band_confidence=0.0,
                ),
                1_700_000_000_000_000_000,
            )
            self.write_config(
                explicit_path,
                operator_document(
                    tempo_source="manual",
                    manual_bpm=147.25,
                ),
                1_700_000_001_000_000_000,
            )
            mapper = AnalysisMapper()
            state = mapper.evaluate(0.0)
            service = AnalysisService(
                mapper=mapper,
                summary_path=config_dir / "summary.json",
                operator_config_path=explicit_path,
                repo_root=root,
                monotonic_clock=lambda: 1.0,
                unix_clock=lambda: 100.0,
            )

            service._publish(state, 0.0)
            summary = read_summary(
                config_dir / "summary.json",
                now_unix=101.0,
                repo_root=root,
            )

            self.assertEqual(summary["tempo_source"]["mode"], "manual")
            self.assertEqual(
                summary["tempo_source"]["verified_bpm"],
                147.25,
            )
            self.assertEqual(
                json.loads(runtime_path.read_text(encoding="utf-8"))[
                    "manual_bpm"
                ],
                130.9,
            )

    def test_operator_config_path_rejects_outside_paths_and_symlinks(self):
        with self.temporary_directory() as temporary:
            sandbox_root = Path(temporary)
            directory = sandbox_root / "tmp" / "live-analysis"
            link = directory / "operator-link.json"
            target = directory / "operator.json"
            target.write_text(
                json.dumps(operator_document(manual_bpm=130.9)),
                encoding="utf-8",
            )
            link.symlink_to(target)

            with self.assertRaises(AnalysisServiceError):
                AnalysisService(
                    operator_config_path=REPO_ROOT / "euterpe" / "analysis_mapper.py",
                    repo_root=sandbox_root,
                )
            with self.assertRaises(AnalysisServiceError):
                AnalysisService(
                    operator_config_path=link,
                    repo_root=sandbox_root,
                )


if __name__ == "__main__":
    unittest.main()
