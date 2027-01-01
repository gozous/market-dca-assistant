#!/usr/bin/env python3
"""Fail-closed allowlist for inert docs/data artifacts crossing runner boundaries."""
import argparse
import csv
import json
import re
import stat
from pathlib import Path

if __package__:
    from .market_clock import require_evidence
    from .market_review import safe_observation, validate_review
else:
    from market_clock import require_evidence
    from market_review import safe_observation, validate_review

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


def validate_data_artifact(data_dir, *, diagnostics_only=False):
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
    if not diagnostics_only:
        require_evidence(json.loads((root / "latest.json").read_bytes()))
    return sorted(names)


def check_retained_history(previous, incoming):
    """The successful commit replaces docs/data, so keep every existing archive intact."""
    for path in previous.glob("*.csv"):
        if path.name in {"history_oos.csv", "history_oos_runs.csv"}:
            continue
        target = incoming / path.name
        if not target.is_file():
            raise ValueError(f"missing prior history: {path.name}")
        if path.name == "history_reduction_signals.csv":
            with path.open(encoding="utf-8-sig", newline="") as old, target.open(
                    encoding="utf-8-sig", newline="") as new:
                rows = list(csv.reader(old, strict=True))
                if not rows or list(csv.reader(new, strict=True))[:len(rows)] != rows:
                    raise ValueError("prior reduction history changed")
        elif path.read_bytes() != target.read_bytes():
            raise ValueError(f"archived history changed: {path.name}")


def check_run_append(previous, incoming, outcome=None):
    """Do not replace history with a truncated, reordered or rewritten artifact."""
    def rows(root, name="history_oos_runs.csv"):
        with (root / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.reader(f, strict=True))
    old, new = rows(previous), rows(incoming)
    if not old or new[:len(old)] != old or len(new) != len(old) + 1:
        raise ValueError("Expected exactly one new run and all previous rows intact")
    header, row = old[0], new[-1]
    if len(row) != len(header) or len(set(header)) != len(header):
        raise ValueError("Invalid run row or duplicate columns")
    if outcome is None:
        return
    status = row[header.index("status")]
    if outcome == "failure":
        if status in {"recorded", "kept_existing"}:
            # A later write failed after the compute runner logged success.
            # Retain only the attempt identity and a fixed failure diagnostic.
            safe = [v if k in {"run_utc", "date_utc", "rules_version"} else ""
                    for k, v in zip(header, row)]
            safe[header.index("status")] = "failed"
            safe[header.index("note")] = "Computation failed after logging the run"
            with (incoming / "history_oos_runs.csv").open("w", encoding="utf-8", newline="") as f:
                csv.writer(f).writerows([*old, safe])
        elif status != "failed":
            raise ValueError("Unexpected status for failed computation")
        return
    if outcome != "success" or status not in {"recorded", "kept_existing"}:
        raise ValueError("Expected successful run status")
    check_retained_history(previous, incoming)
    before, after = (rows(root, "history_oos.csv") for root in (previous, incoming))
    if not before or header != ["run_utc", *before[0], "status", "note"]:
        raise ValueError("Unexpected official history schema")
    expected = before + [row[1:-2]] if status == "recorded" else before
    if after != expected or len(after) < 2:
        raise ValueError("Unexpected change to official history")
    latest = json.loads((incoming / "latest.json").read_bytes())
    require_evidence(latest)
    validate_review(latest)
    # Old ledger-only inputs predate the optional supplement. Never accept
    # a new supplement without its baseline or silently drop an existing one.
    prior_path = previous / "latest.json"
    prior = json.loads(prior_path.read_bytes()) if prior_path.exists() else {}
    if "market_review" in latest and not prior:
        raise ValueError("missing previous snapshot for market review")
    old_review = prior.get("market_review")
    if old_review and prior["rules_version"] == latest["rules_version"]:
        observations = latest.get("market_review", {}).get("observations", {})
        expected = dict(old_review["observations"])
        if status == "recorded":
            key = latest["price_snapshot"]["sp500_date"]
            if key not in observations:
                raise ValueError("missing market observation")
            expected[key] = safe_observation(latest)
        if observations != expected:
            raise ValueError("review history changed")
    market_date = latest["price_snapshot"]["sp500_date"]
    if (row[header.index("sp500_date")] != market_date
            or after[-1][before[0].index("sp500_date")] != market_date
            or row[header.index("run_utc")] != latest["generated_at_utc"]):
        raise ValueError("Run and official history do not match snapshot session")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--outcome", choices=("success", "failure"))
    args = parser.parse_args()
    names = validate_data_artifact(args.data_dir, diagnostics_only=bool(args.previous and args.outcome == 'failure'))
    if args.previous:
        if not args.outcome:
            parser.error("--previous requires --outcome")
        check_run_append(args.previous, args.data_dir, args.outcome)
    print(f"Validated {len(names)} inert data files.")


if __name__ == "__main__":
    main()
