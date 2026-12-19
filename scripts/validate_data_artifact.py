#!/usr/bin/env python3
"""Fail-closed allowlist for inert docs/data artifacts crossing runner boundaries."""
import argparse
import csv
import re
import stat
from pathlib import Path

EXACT_FILES = {
    "latest.json",
    "history_oos.csv",
    "history_oos_runs.csv",
    "source_health.json",
    "history_reduction_signals.csv",
    "indicator_overlap.json",
    "sell_rule_validation.json",
    "buy_signal_validation.json",
    "rule_recalibration.json",
    "sell_rule_validation_error.json",
    "buy_signal_validation_error.json",
    "rule_recalibration_error.json",
    "history_legacy_pre-v3.csv",
}
ARCHIVE_PATTERNS = (
    re.compile(r"^history_oos_old_\d{14}(?:_\d+)?\.csv$"),
    re.compile(r"^history_oos_runs_old_\d{14}(?:_\d+)?\.csv$"),
    re.compile(r"^history_oos_v\d+[-A-Za-z0-9_-]*\.csv$"),
    re.compile(r"^history_oos_runs_v\d+[-A-Za-z0-9_-]*\.csv$"),
)
REQUIRED_FILES = {
    "latest.json",
    "history_oos.csv",
    "history_oos_runs.csv",
    "source_health.json",
    "history_reduction_signals.csv",
    "indicator_overlap.json",
    "sell_rule_validation.json",
    "buy_signal_validation.json",
    "rule_recalibration.json",
}


def allowed_name(name):
    return name in EXACT_FILES or any(pattern.fullmatch(name) for pattern in ARCHIVE_PATTERNS)


def validate_data_artifact(data_dir):
    root = Path(data_dir)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("data artifact root must be a regular directory")
    entries = list(root.iterdir())
    if not entries:
        raise ValueError("data artifact is empty")

    names = set()
    for path in entries:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"non-regular artifact entry: {path.name}")
        if path.suffix.lower() not in {".csv", ".json"} or not allowed_name(path.name):
            raise ValueError(f"unexpected artifact file: {path.name}")
        if path.stat().st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH):
            raise ValueError(f"executable data artifact is forbidden: {path.name}")
        names.add(path.name)

    missing = sorted(REQUIRED_FILES - names)
    if missing:
        raise ValueError(f"missing required data artifacts: {missing}")
    return sorted(names)


def check_run_append(previous, incoming):
    """Do not replace history with a truncated, reordered or rewritten artifact."""
    def rows(root):
        with (root / "history_oos_runs.csv").open(encoding="utf-8-sig", newline="") as f:
            return list(csv.reader(f))
    old, new = rows(previous), rows(incoming)
    if not old or new[:len(old)] != old or len(new) != len(old) + 1:
        raise ValueError("Expected exactly one new run and all previous rows intact")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    names = validate_data_artifact(args.data_dir)
    if args.previous:
        check_run_append(args.previous, args.data_dir)
    print(f"Validated {len(names)} inert data files.")


if __name__ == "__main__":
    main()
