#!/usr/bin/env python3
"""Fail-closed validation of the exact static data snapshot before public deployment."""
import argparse, csv, json, math, re
from datetime import date, datetime
from pathlib import Path

if __package__:
    from .market_clock import require_evidence
else:
    from market_clock import require_evidence

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FRED_API_KEY = re.compile(r"^[a-z0-9]{32}$", re.IGNORECASE)
SECRET_TEXT = re.compile(r"""(?i)["']?(?:fred[_-]?api[_-]?key|api[_-]?key)["']?\s*[:=]\s*["']?[a-z0-9]{32}""")
TOKEN_PATTERNS = (
    re.compile(r"(?i)(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
OFFICIAL_REQUIRED = [
    "date_utc", "rules_version", "sp500_date", "sp500_close", "nasdaq100_close",
    "total_score", "buy_pct", "drawdown_pct", "cape_percentile", "fear_greed",
    "credit_spread_percentile", "hy_3y_percentile", "ism", "vix",
    "dq_drawdown_pct", "dq_cape_percentile", "dq_fear_greed",
    "dq_credit_spread_percentile", "dq_hy_3y_percentile", "dq_ism",
    "dq_net_flow_index", "dq_vix",
]
NUMERIC_REQUIRED = [
    "sp500_close", "nasdaq100_close", "total_score", "buy_pct", "drawdown_pct",
    "cape_percentile", "fear_greed", "credit_spread_percentile",
    "hy_3y_percentile", "ism", "vix",
]
OPTIONAL_INPUTS = {"vix": "unavailable", "hy_3y_percentile": "reference_unavailable"}
RUN_REQUIRED = ["run_utc", "date_utc", "sp500_date", "status"]

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"{path.name}: missing CSV header")
        return reader.fieldnames, list(reader)

def valid_date(value):
    if not isinstance(value, str) or not ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False

def validate_official(path):
    fields, rows = read_csv(path)
    missing = sorted(set(OFFICIAL_REQUIRED) - set(fields))
    if missing:
        raise ValueError(f"{path.name}: missing required columns: {missing}")
    if not rows:
        raise ValueError(f"{path.name}: no history rows")
    for line, row in enumerate(rows, start=2):
        absent = set()
        for key, marker in OPTIONAL_INPUTS.items():
            missing = not (row.get(key) or "").strip()
            if missing != (row["dq_" + key] == marker):
                raise ValueError(f"{path.name}:{line}: inconsistent optional field {key}")
            if missing:
                absent.add(key)
        for name in OFFICIAL_REQUIRED:
            if name in absent:
                continue
            if not (row.get(name) or "").strip():
                raise ValueError(f"{path.name}:{line}: empty required field {name}")
        for name in ("date_utc", "sp500_date"):
            if not valid_date(row[name]):
                raise ValueError(f"{path.name}:{line}: invalid {name}")
        for name in NUMERIC_REQUIRED:
            if name in absent:
                continue
            try:
                number = float(row[name])
            except (TypeError, ValueError):
                raise ValueError(f"{path.name}:{line}: nonnumeric {name}") from None
            if not math.isfinite(number):
                raise ValueError(f"{path.name}:{line}: non-finite {name}")
    market = [row["sp500_date"] for row in rows]
    recorded = [row["date_utc"] for row in rows]
    if len(set(market)) != len(market):
        raise ValueError(f"{path.name}: duplicate market date")
    if market != sorted(market):
        raise ValueError(f"{path.name}: market dates are not ascending")
    if recorded != sorted(recorded):
        raise ValueError(f"{path.name}: record dates are not ascending")
    if any(m > r for m, r in zip(market, recorded)):
        raise ValueError(f"{path.name}: market date is later than record date")

def validate_runs(path):
    fields, rows = read_csv(path)
    missing = sorted(set(RUN_REQUIRED) - set(fields))
    if missing:
        raise ValueError(f"{path.name}: missing required columns: {missing}")
    if not rows:
        raise ValueError(f"{path.name}: no run-history rows")
    seen, previous = set(), None
    for line, row in enumerate(rows, start=2):
        for name in ("run_utc", "date_utc", "status"):
            if not (row.get(name) or "").strip():
                raise ValueError(f"{path.name}:{line}: empty {name}")
        try:
            stamp = datetime.fromisoformat(row["run_utc"].replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"{path.name}:{line}: invalid run_utc") from None
        if stamp.tzinfo is None:
            raise ValueError(f"{path.name}:{line}: run_utc must include timezone")
        if row["run_utc"] in seen:
            raise ValueError(f"{path.name}: duplicate run_utc")
        if previous is not None and stamp < previous:
            raise ValueError(f"{path.name}: run history is not ascending")
        seen.add(row["run_utc"])
        previous = stamp


def validate_reduction_signals(path):
    if not path.exists():
        return
    fields, rows = read_csv(path)
    required = {
        "market_date", "rules_version", "R1_on", "R1_cape_pct", "R2_on",
        "R2_close", "R2_sma200", "R2_drawdown_pct", "R3_on", "R3_credit_pct",
    }
    missing = sorted(required - set(fields))
    if missing:
        raise ValueError(f"{path.name}: missing required columns: {missing}")
    if not rows:
        raise ValueError(f"{path.name}: no reduction-signal history rows")
    dates = []
    for line, row in enumerate(rows, start=2):
        if not (row.get("rules_version") or "").strip():
            raise ValueError(f"{path.name}:{line}: empty rules_version")
        market_date = row.get("market_date") or ""
        if not valid_date(market_date):
            raise ValueError(f"{path.name}:{line}: invalid market_date")
        dates.append(market_date)
        for flag in ("R1_on", "R2_on", "R3_on"):
            if row.get(flag) not in {"0", "1"}:
                raise ValueError(f"{path.name}:{line}: invalid {flag}")
        for name in ("R1_cape_pct", "R2_close", "R2_sma200", "R2_drawdown_pct", "R3_credit_pct"):
            value = (row.get(name) or "").strip()
            if value:
                try:
                    number = float(value)
                except ValueError:
                    raise ValueError(f"{path.name}:{line}: nonnumeric {name}") from None
                if not math.isfinite(number):
                    raise ValueError(f"{path.name}:{line}: non-finite {name}")
    if len(set(dates)) != len(dates):
        raise ValueError(f"{path.name}: duplicate market_date")
    if dates != sorted(dates):
        raise ValueError(f"{path.name}: market dates are not ascending")

def check_json_secrets(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if normalized in {"apikey", "fredapikey"} and isinstance(child, str) and FRED_API_KEY.fullmatch(child.strip()):
                raise ValueError(f"possible API key in JSON property {path}.{key}")
            check_json_secrets(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_json_secrets(child, f"{path}[{index}]")

def validate_secrets(root):
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if any(pattern.search(content) for pattern in TOKEN_PATTERNS):
            raise ValueError(f"possible credential detected in {path.name}")
        if SECRET_TEXT.search(content):
            raise ValueError(f"possible API key assignment detected in {path.name}")
        if path.suffix.lower() == ".json":
            check_json_secrets(json.loads(content), path.name)

def validate_snapshot(data_dir):
    root = Path(data_dir)
    validate_official(root / "history_oos.csv")
    validate_runs(root / "history_oos_runs.csv")
    validate_reduction_signals(root / "history_reduction_signals.csv")
    for path in sorted(root.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if path.name == "latest.json" and (not payload.get("generated_at_utc") or not payload.get("price_snapshot")):
            raise ValueError("latest.json missing generated_at_utc or price_snapshot")
    # Scan the entire publication root, including index.html, not only data assets.
    validate_secrets(root.parent)
    require_evidence(json.loads((root / "latest.json").read_bytes()))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True, type=Path)
    args = parser.parse_args()
    validate_snapshot(args.data_dir)
    print("Publication snapshot integrity and secret checks passed.")

if __name__ == "__main__":
    main()
