import copy
import json
import sys
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from scripts import data_sources, market_clock
from scripts.market_review import attach, earnings, earnings_points, validate_review

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_income_endpoint_and_no_lookahead():
    df = pd.DataFrame({"Date":[2021.06,2021.09,2026.06,2026.08,2026.09,2026.12,2027.03],
                       "E":[80,100,80,888,200,900,1100]})
    obs = earnings_points(df)
    assert 888 not in obs.values()
    result = earnings(obs, date(2026,12,31))
    assert result["quarter"] == "2026-09" and result["target"] == "2027-12"
    assert result["eps"] == round(200*2**.25,4) and result["prior"] == 80
    assert earnings(obs, date(2028,1,1)) is None
    assert earnings_points(pd.concat([df,df])) == {}


def test_error_comparison():
    # A constant growth law has exactly zero rolling extrapolation error.
    first = 12*1990+2
    points = {m: 50*1.08**((m-first)/12) for m in range(first,12*2026+9,3)}
    result = earnings(points, date(2026,12,31))
    assert result["count"] == 10 and result["trend_error"] == 0
    assert result["flat_error"] == round((1-1.08**-1.25)*100,2)


@pytest.mark.parametrize("instant,mode",[
    ("2027-01-04T18:17+00:00","defer"), ("2027-01-04T21:14+00:00","defer"),
    ("2027-01-04T21:15+00:00","compute"), ("2027-01-04T22:44+00:00","compute"),
    ("2027-07-06T20:14+00:00","defer"), ("2027-07-06T20:15+00:00","compute"),
    ("2027-01-01T22:00+00:00","defer")])
def test_early_run(instant,mode):
    assert market_clock.plan(datetime.fromisoformat(instant),{},True,True)[0] == mode


def test_market_day_filter(monkeypatch):
    idx = pd.to_datetime(["2026-12-30","2026-12-31","2027-01-01"]).tz_localize("Asia/Seoul")
    df = pd.DataFrame({"Close":[100.,101.,110.]},index=idx)
    monkeypatch.setitem(sys.modules,"yfinance",SimpleNamespace(Ticker=lambda _:SimpleNamespace(history=lambda **kw:df)))
    result = data_sources.fetch_yfinance_snapshot("DX-Y.NYB",through=date(2026,12,31))
    assert result["date"] == "2026-12-31" and result["series"] == [100.,101.]
    assert data_sources.fetch_yfinance_snapshot("USDKRW=X",through=date(2026,12,29)) is None


def test_first_observation_and_validation():
    saved = json.loads((DOCS/"data/latest.json").read_bytes())
    validate_review(saved)
    payload=copy.deepcopy(saved)
    payload["price_snapshot"]["nasdaq100_drawdown_pct"]=44
    attach(payload, saved, "kept_existing", {})
    assert payload["market_review"]["observations"] == saved["market_review"]["observations"]
    assert payload["market_review"]["outlook"] is None
    payload["market_review"]["observations"]["2026-10-30"]=[1,2,3,4,5,6,float("nan")]
    with pytest.raises(ValueError):
        validate_review(payload)
    payload=copy.deepcopy(saved)
    payload["market_review"]["outlook"]={"eps":123}
    with pytest.raises(ValueError):
        validate_review(payload)


def test_review_artifact_recalculates_new_row(tmp_path):
    """The incoming history must agree with the snapshot, even if both parse."""
    import csv
    import shutil
    from scripts.validate_data_artifact import check_run_append

    before, after = tmp_path/"previous", tmp_path/"incoming"
    for destination in (before, after):
        shutil.copytree(DOCS/"data", destination)
    # Replay the last recorded session as a new append, ignoring later retries.
    with (after/"history_oos_runs.csv").open(newline="") as f:
        rows = list(csv.reader(f))
    while rows[-1][-2] != "recorded":
        rows.pop()
    day = rows[-1][rows[0].index("sp500_date")]
    latest = json.loads((after/"latest.json").read_bytes())
    latest["generated_at_utc"] = rows[-1][0]
    from scripts.market_review import safe_observation
    current = safe_observation(latest)
    latest["market_review"]["observations"][day] = current
    (after/"latest.json").write_text(json.dumps(latest))
    previous = copy.deepcopy(latest)
    previous["market_review"]["observations"].pop(day)
    (before/"latest.json").write_text(json.dumps(previous))
    for target, data in ((before,rows[:-1]), (after,rows)):
        with (target/"history_oos_runs.csv").open("w",newline="") as f:
            csv.writer(f).writerows(data)
    with (after/"history_oos.csv").open(newline="") as f:
        history = list(csv.reader(f))
    with (before/"history_oos.csv").open("w",newline="") as f:
        csv.writer(f).writerows(history[:-1])
    check_run_append(before,after,"success")
    latest["market_review"]["observations"][day] = None if current else [100,2,15,4,0,0,3]
    (after/"latest.json").write_text(json.dumps(latest))
    with pytest.raises(ValueError,match="review history changed"):
        check_run_append(before,after,"success")
