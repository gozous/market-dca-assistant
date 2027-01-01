"""US equity closes. Update the table and the tested inline copy together.
Source: https://www.nyse.com/trade/hours-calendars (2026–2028).
"""
import json
import math
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# Direct invocations from both the source and publisher workspaces.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from score_engine import compute_score
from scripts import price_crosscheck, reduction_signals

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
HOLIDAYS = {
    "2026": "01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25",
    "2027": "01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24",
    "2028": "01-17 02-21 04-14 05-29 06-19 07-04 09-04 11-23 12-25",
}
EARLY = "2026-11-27 2026-12-24 2027-11-26 2028-07-03 2028-11-24"


def trading_day(day):
    closed = HOLIDAYS.get(str(day.year))
    if closed is None:
        raise ValueError("NYSE calendar needs renewal")
    return day.weekday() < 5 and day.isoformat()[5:] not in closed.split()


def evidence_issue(payload):
    if not isinstance(payload, dict):
        return "invalid evidence payload"
    issue = reduction_signals.evidence_issue(payload)
    if issue:
        return issue
    prices = payload["price_snapshot"]
    try:
        day = date.fromisoformat(prices["sp500_date"])
        if day.isoformat() != prices["sp500_date"] or not trading_day(day):
            return "invalid exchange session"
        sessions = []
        while len(sessions) < price_crosscheck.WINDOW:
            if trading_day(day):
                sessions.append(day.isoformat())
            day -= timedelta(days=1)
    except (KeyError, ValueError, TypeError):
        return "unverified exchange calendar"
    series = prices.get("sp500_series")
    if (not isinstance(series, list) or not series or type(series[-1]) not in (float, int)
            or not math.isfinite(series[-1]) or abs(series[-1] - prices["sp500_close"]) > 0.000050001):
        return "chart close inconsistent with snapshot"
    return price_crosscheck.evidence_issue(payload.get("price_crosscheck"), sessions[::-1], series)


def require_evidence(payload):
    issue = evidence_issue(payload)
    if issue:
        raise ValueError(issue)


def latest_close(now):
    if now.tzinfo is None:
        raise ValueError("timezone required")
    day = now.astimezone(NY).date()
    while True:
        if trading_day(day):
            hour = 13 if day.isoformat() in EARLY.split() else 16
            close = datetime.combine(day, time(hour), NY)
            if now >= close:
                return close
        day -= timedelta(days=1)


def snapshot_issue(payload, now):
    close = latest_close(now)
    day = close.date().isoformat()
    prices = payload.get("price_snapshot") or {}
    for key in ("sp500", "nasdaq100"):
        if prices.get(key + "_date") != day:
            return f"{key} market date mismatch (expected {day})"
        value = prices.get(key + "_close")
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            return f"invalid {key} close"
    try:
        stamp = datetime.fromisoformat(payload["generated_at_utc"])
        if not close <= stamp <= now:
            return "generation outside completed session window"
    except (TypeError, KeyError, ValueError):
        return "invalid generation timestamp"
    if payload.get("score_status") != "complete" or payload.get("missing_items") != []:
        return "incomplete score"
    return score_issue(payload) or evidence_issue(payload)


def score_issue(payload):
    """Use the same unrounded engine inputs as compute_daily, including for bucket edges."""
    inputs = payload.get("inputs") or {}
    quality = payload.get("data_quality") or {}
    for key in ("drawdown_pct", "cape_percentile", "fear_greed", "credit_spread_percentile", "ism",
                "hy_3y_percentile", "vix"):
        value = inputs.get(key)
        if value is None and key in ("hy_3y_percentile", "vix"):
            expected = "reference_unavailable" if key == "hy_3y_percentile" else "unavailable"
            if quality.get(key) != expected:
                return f"unmarked missing {key}"
            continue
        if type(value) not in (int, float) or not math.isfinite(value):
            return f"invalid score input {key}"
        if key != "ism" and (value < 0 or (key != "vix" and value > 100)):
            return f"out of range {key}"
        if quality.get(key) != ("reference_only" if key == "hy_3y_percentile" else "live"):
            return f"invalid data quality for {key}"
    expected = compute_score(inputs).to_dict()
    result = payload.get("result") or {}
    for key, upper in (("total_score", 100), ("buy_pct", 300)):
        value = result.get(key)
        if type(value) not in (int, float) or not 0 <= value <= upper:
            return f"invalid {key}"
        if value != expected[key]:
            return f"recalculation mismatch: {key}"
    if result.get("risk_warnings") != expected["risk_warnings"]:
        return "risk warning mismatch"
    return ""


def report(message):
    print(message)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print(message, file=out)


def credential_notice(today, expiry):
    if expiry:
        try:
            remaining = (date.fromisoformat(expiry) - today).days
        except ValueError:
            return "Check PAGES_DEPLOY_EXPIRES_ON (YYYY-MM-DD)."
        if remaining <= 14:
            return f"Pages credential expires in {remaining} days." if remaining > 0 else "Check Pages credential expiry immediately."
    elif today >= date(2027, 2, 15):
        return "Review 90-day Pages credential expiry. Exact date not configured."
    return ""


def plan(now, payload, scheduled, early=False):
    close = latest_close(now)
    due = datetime.combine(close.date(), time(21, 30), UTC)
    issue = snapshot_issue(payload, now)
    minutes = int((now - due).total_seconds() // 60)
    # Extra opportunity only. Never ingest an in-progress US trading day.
    if scheduled and early:
        local = now.astimezone(NY)
        if local.date() != close.date() or local.time() < time(16, 15):
            return "defer", minutes
    if scheduled and not issue:
        return "verify", minutes
    return "compute", minutes


if __name__ == "__main__":
    now = datetime.now(UTC)
    current = json.loads(Path("docs/data/latest.json").read_text(encoding="utf-8"))
    mode, offset = plan(now, current, os.getenv("GITHUB_EVENT_NAME") == "schedule",
                        early=os.getenv("EARLY_ATTEMPT") == "true")
    expected = latest_close(now).date()
    report(f"Expected close {expected} · {mode} · {offset:+} min from primary schedule · {now.isoformat()}")
    if mode == "compute" and offset >= 60:
        print("::warning::Latest close still needs computation over an hour after schedule.")
    notice = credential_notice(now.date(), os.getenv("PAGES_DEPLOY_EXPIRES_ON"))
    if notice:
        report("::warning::" + notice)
    if expected >= date(2028, 10, 1):
        report("::warning::Renew the US trading calendar before 2029.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        print("mode=" + mode, file=out)
