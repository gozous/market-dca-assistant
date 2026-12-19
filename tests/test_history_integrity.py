"""공식 기록(history_oos.csv)과 실행 이력(history_oos_runs.csv)의 정합성 검사.
이 테스트는 데이터를 고치거나 정렬하지 않는다. 위반이 있으면 실패로 보고만 한다.
공식 기록의 기준 키는 '시장일(sp500_date)'이다(compute_daily 주석: 시장일 하나당 한 행).
검사 함수가 실제로 위반을 잡는지도 일부러 망가뜨린 사본으로 함께 확인한다."""
import re
from pathlib import Path

import pandas as pd
import pytest

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 필수 열. VIX와 하이일드는 누락 표시가 있는 경우에만 빈칸을 허용한다.
REQUIRED = ["date_utc", "rules_version", "sp500_date", "sp500_close", "nasdaq100_close", "total_score", "buy_pct",
            "drawdown_pct", "cape_percentile", "fear_greed", "credit_spread_percentile", "hy_3y_percentile", "ism", "vix"]
DQ_COLS = ["dq_drawdown_pct", "dq_cape_percentile", "dq_fear_greed", "dq_credit_spread_percentile",
           "dq_hy_3y_percentile", "dq_ism", "dq_net_flow_index", "dq_vix"]


def _bad_dates(series):
    return [str(v) for v in series if not (isinstance(v, str) and ISO.match(v) and pd.to_datetime(v, errors="coerce") is not pd.NaT)]


def official_violations(df):
    v = []
    miss = [c for c in REQUIRED + DQ_COLS if c not in df.columns]
    if miss:
        return [f"열 없음: {miss}"]
    for c in REQUIRED + DQ_COLS:
        empty = df[c].isna() | df[c].astype(str).str.strip().eq("")
        if c in ("hy_3y_percentile", "vix"):
            marker = "reference_unavailable" if c == "hy_3y_percentile" else "unavailable"
            if (empty != df["dq_" + c].eq(marker)).any():
                v.append(f"선택 열 {c}의 누락 표시 불일치")
        elif empty.any():
            v.append(f"필수 열 {c}에 빈 값")
    bad = _bad_dates(df["date_utc"]) + _bad_dates(df["sp500_date"])
    if bad:
        v.append(f"날짜 형식 오류: {bad[:3]}")
        return v  # 형식이 틀리면 아래 날짜 비교는 의미가 없다
    if df["sp500_date"].duplicated().any():
        v.append("시장일(sp500_date) 중복")
    if not df["sp500_date"].is_monotonic_increasing:
        v.append("시장일이 오름차순이 아님")
    if not df["date_utc"].is_monotonic_increasing:
        v.append("기록일(date_utc)이 오름차순이 아님")
    if (df["sp500_date"] > df["date_utc"]).any():
        v.append("시장일이 기록일보다 미래")
    return v


def runs_violations(df):
    v = []
    for c in ["run_utc", "date_utc", "sp500_date", "status"]:
        if c not in df.columns:
            return [f"열 없음: {c}"]
    if df["run_utc"].isna().any() or df["status"].isna().any() or df["date_utc"].isna().any():
        v.append("실행 이력에 run_utc/date_utc/status 빈 값")
    if pd.to_datetime(df["run_utc"], errors="coerce", utc=True, format="ISO8601").isna().any():
        v.append("run_utc 형식 오류")
    if df["run_utc"].duplicated().any():
        v.append("run_utc 중복(같은 실행이 두 번 기록됨)")
    if not df["run_utc"].is_monotonic_increasing:
        v.append("실행 이력이 시간순이 아님")
    return v  # date_utc 중복은 하루에 여러 번 실행하므로 정상이다


@pytest.fixture(scope="module")
def official():
    return pd.read_csv(DATA / "history_oos.csv", dtype=str, keep_default_na=False, na_values=[])


@pytest.fixture(scope="module")
def runs():
    return pd.read_csv(DATA / "history_oos_runs.csv", dtype=str, keep_default_na=False, na_values=[])


def _blank_to_nan(df):
    return df.replace({"": pd.NA})


def test_official_history_is_consistent(official):
    assert official_violations(_blank_to_nan(official).drop(columns=["net_flow_index"])) == []


def test_runs_history_is_consistent(runs):
    assert runs_violations(_blank_to_nan(runs)) == []


# ---- 검사 함수가 실제로 위반을 잡는지(일부러 망가뜨린 사본) ----
@pytest.fixture
def good(official):
    return _blank_to_nan(official).drop(columns=["net_flow_index"]).copy()


def test_detects_duplicate_market_day(good):
    bad = pd.concat([good, good.tail(1)], ignore_index=True)
    assert "시장일(sp500_date) 중복" in official_violations(bad)


def test_detects_unsorted_rows(good):
    bad = good.iloc[::-1].reset_index(drop=True)
    assert "시장일이 오름차순이 아님" in official_violations(bad)


def test_detects_future_market_day(good):
    bad = good.copy(); bad.loc[bad.index[-1], "sp500_date"] = "2099-01-01"
    assert "시장일이 기록일보다 미래" in official_violations(bad)


def test_detects_missing_required_value(good):
    bad = good.copy(); bad.loc[bad.index[3], "cape_percentile"] = pd.NA
    assert any("cape_percentile" in x for x in official_violations(bad))


def test_detects_bad_date_format(good):
    bad = good.copy(); bad.loc[bad.index[2], "sp500_date"] = "2026/11/03"
    assert any("날짜 형식" in x for x in official_violations(bad))


def test_runs_allow_same_day_duplicates_but_not_duplicate_runs(runs):
    r = _blank_to_nan(runs)
    same_day = r.tail(1).copy()
    same_day["run_utc"] = "2099-01-01T00:00:00+00:00"   # 같은 날짜, 다른 실행 시각
    same_day["date_utc"] = r["date_utc"].iloc[-1]
    ok = pd.concat([r, same_day], ignore_index=True)
    assert runs_violations(ok) == []                   # 하루에 여러 번 실행은 정상
    dup = pd.concat([r, r.tail(1)], ignore_index=True)
    assert "run_utc 중복(같은 실행이 두 번 기록됨)" in runs_violations(dup)


@pytest.mark.parametrize("key,marker", [("vix", "unavailable"), ("hy_3y_percentile", "reference_unavailable")])
def test_optional_value_requires_explicit_marker(good, key, marker):
    sample = good.copy()
    sample.loc[0, key] = pd.NA
    assert official_violations(sample)
    sample.loc[0, "dq_" + key] = marker
    assert official_violations(sample) == []
