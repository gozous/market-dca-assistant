"""US equity closes. Update the table and the tested inline copy together.
Source: https://www.nyse.com/trade/hours-calendars (2026–2028).
"""
import json
import math
import os
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
HOLIDAYS = {
    "2026": "01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25",
    "2027": "01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24",
    "2028": "01-17 02-21 04-14 05-29 06-19 07-04 09-04 11-23 12-25",
}
EARLY = "2026-11-27 2026-12-24 2027-11-26 2028-07-03 2028-11-24"


def latest_close(now):
    if now.tzinfo is None:
        raise ValueError("timezone required")
    day = now.astimezone(NY).date()
    while True:
        closed = HOLIDAYS.get(str(day.year))
        if closed is None:
            raise ValueError("NYSE calendar needs renewal")
        if day.weekday() < 5 and day.isoformat()[5:] not in closed.split():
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
    inputs = payload.get("inputs") or {}
    for key in ("drawdown_pct", "cape_percentile", "fear_greed", "credit_spread_percentile", "ism"):
        value = inputs.get(key)
        if type(value) not in (int, float) or not math.isfinite(value):
            return f"invalid score input {key}"
    result = payload.get("result") or {}
    for key in ("total_score", "buy_pct"):
        value = result.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 100:
            return f"invalid {key}"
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


def plan(now, payload, scheduled):
    close = latest_close(now)
    due = datetime.combine(close.date(), time(21, 30), UTC)
    issue = snapshot_issue(payload, now)
    minutes = int((now - due).total_seconds() // 60)
    if scheduled and not issue:
        return "verify", minutes
    return "compute", minutes


if __name__ == "__main__":
    now = datetime.now(UTC)
    current = json.loads(Path("docs/data/latest.json").read_text(encoding="utf-8"))
    mode, offset = plan(now, current, os.getenv("GITHUB_EVENT_NAME") == "schedule")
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
