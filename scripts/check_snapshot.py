"""Repeat the freshness check on a trusted runner, outside the compute job."""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .market_clock import snapshot_issue
else:
    from market_clock import snapshot_issue


def check_history(root, payload):
    """Match the snapshot to its own attempt, including same-session retries."""
    with (root / "history_oos_runs.csv").open(encoding="utf-8-sig", newline="") as f:
        matches = [row for row in csv.DictReader(f) if row["run_utc"] == payload["generated_at_utc"]]
    if len(matches) != 1 or matches[0]["status"] not in {"recorded", "kept_existing"}:
        raise ValueError("missing or ambiguous successful run")
    row = matches[0]
    prices, result = payload["price_snapshot"], payload["result"]
    fields = {"rules_version": payload["rules_version"], "sp500_date": prices["sp500_date"],
              "risk_warnings": ";".join(result["risk_warnings"]),
              **{"dq_" + k: v for k, v in payload["data_quality"].items()}}
    numbers = {**payload["inputs"], "sp500_close": prices["sp500_close"],
               "nasdaq100_close": prices["nasdaq100_close"],
               "total_score": result["total_score"], "buy_pct": result["buy_pct"]}
    if any(row[k] != v for k, v in fields.items()):
        raise ValueError("run metadata disagrees with snapshot")
    for key, value in numbers.items():
        received = None if row[key] == "" else float(row[key])
        if received != value:
            raise ValueError(f"run disagrees with snapshot: {key}")
    with (root / "history_oos.csv").open(encoding="utf-8-sig", newline="") as f:
        history = list(csv.DictReader(f))
    if not history or history[-1]["sp500_date"] != prices["sp500_date"]:
        raise ValueError("wrong final official session")
    if row["status"] == "recorded" and any(row[k] != v for k, v in history[-1].items()):
        raise ValueError("new official row disagrees with run")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    payload = json.loads(path.read_bytes())
    issue = snapshot_issue(payload, datetime.now(timezone.utc))
    if issue:
        raise SystemExit("Snapshot rejected: " + issue)
    check_history(path.parent, payload)
