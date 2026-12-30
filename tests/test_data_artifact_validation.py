import os
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.validate_data_artifact import check_retained_history, validate_data_artifact

REQUIRED = [
    "latest.json",
    "history_oos.csv",
    "history_oos_runs.csv",
    "source_health.json",
    "history_reduction_signals.csv",
    "indicator_overlap.json",
    "sell_rule_validation.json",
    "buy_signal_validation.json",
    "rule_recalibration.json",
]


class DataArtifactValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "data"
        self.root.mkdir()
        for name in REQUIRED:
            (self.root / name).write_text("{}", encoding="utf-8")
        (self.root / "latest.json").write_bytes((Path(__file__).resolve().parents[1] / "docs/data/latest.json").read_bytes())
        (self.root / "history_oos_old_20261015044347_1.csv").write_text("archive", encoding="utf-8")
        (self.root / "history_oos_v5-baa-credit-2026-10-31.csv").write_text("archive", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_known_data_and_archive_files_pass(self):
        names = validate_data_artifact(self.root)
        self.assertIn("source_health.json", names)
        self.assertIn("history_reduction_signals.csv", names)
        self.assertIn("history_oos_old_20261015044347_1.csv", names)

    def test_only_diagnostics_can_omit_evidence(self):
        (self.root / "latest.json").write_text("{}")
        with self.assertRaises(ValueError):
            validate_data_artifact(self.root)
        validate_data_artifact(self.root, diagnostics_only=True)

    def test_unexpected_file_rejected(self):
        (self.root / "run.py").write_text("print('bad')", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected artifact file"):
            validate_data_artifact(self.root)

    def test_missing_required_auxiliary_file_rejected(self):
        (self.root / "source_health.json").unlink()
        with self.assertRaisesRegex(ValueError, "missing required"):
            validate_data_artifact(self.root)

    def test_symlink_rejected(self):
        target = self.root / "latest.json"
        target.unlink()
        target.symlink_to(self.root / "history_oos.csv")
        with self.assertRaisesRegex(ValueError, "non-regular"):
            validate_data_artifact(self.root)

    def test_archives_and_reduction_prefix_survive_full_replacement(self):
        old = self.root.parent / "old"
        shutil.copytree(self.root, old)
        archive = self.root / "history_oos_old_20261015044347_1.csv"
        reduction = self.root / "history_reduction_signals.csv"
        reduction.write_text("{}\nnext row\n")
        check_retained_history(old, self.root)
        for path in (archive, reduction):
            with self.subTest(name=path.name):
                path.write_text("changed")
                with self.assertRaises(ValueError):
                    check_retained_history(old, self.root)
                path.unlink()
                with self.assertRaises(ValueError):
                    check_retained_history(old, self.root)
                shutil.copyfile(old / path.name, path)
                check_retained_history(old, self.root)

    def test_executable_data_file_rejected(self):
        path = self.root / "source_health.json"
        path.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "executable data artifact"):
            validate_data_artifact(self.root)


if __name__ == "__main__":
    unittest.main()
