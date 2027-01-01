"""Non-trading observations, separate from score and first-run ledgers."""
from datetime import date
from math import isfinite
from statistics import median


def number(v):
    return type(v) in (int, float) and isfinite(v)


def earnings_points(frame):
    """Only nominal trailing earnings at completed quarter ends. No interpolated months."""
    points = {}
    for month, value in zip(frame["Date"], frame["E"]):
        try:
            year, month = map(int, f"{float(month):.2f}".split("."))
            if month not in (3, 6, 9, 12) or not 1900 <= year <= 2100:
                continue
            amount = float(value)
        except (TypeError, ValueError):
            continue
        key = year * 12 + month - 1
        if isfinite(amount) and amount > 0:
            if key in points:
                return {}
            points[key] = amount
    return points


def month_label(m):
    return f"{m//12:04d}-{m%12+1:02d}"


def earnings(points, day):
    """Extend a trailing five-year earnings trend. Neither consensus nor a live vintage test."""
    asof = day.year * 12 + day.month - 1
    end = max((m for m in points if m < asof), default=None)
    if end is None or asof - end > 6:
        return None

    def estimate(q, target):
        if q not in points or q-60 not in points:
            return None
        value = points[q] * (points[q] / points[q-60]) ** ((target-q)/60)
        return value if number(value) and 0 < value < 1e6 else None

    forecast = estimate(end, asof+12)
    prior = estimate(end-3, asof+12)
    if forecast is None or prior is None:
        return None
    # Annual endpoints avoid counting overlapping quarterly forecasts four times.
    errors, flat = [], []
    for target in range(end, end-120, -12):
        base = target - 12 - (asof-end)
        base -= (base-end) % 3
        expected = estimate(base, target)
        actual = points.get(target)
        if expected is not None and actual:
            errors.append(abs(expected/actual - 1)*100)
            flat.append(abs(points[base]/actual - 1)*100)
    return dict(quarter=month_label(end), target=month_label(asof+12), eps=round(forecast, 4),
                prior=round(prior, 4), count=len(errors),
                trend_error=round(median(errors), 2) if errors else None,
                flat_error=round(median(flat), 2) if flat else None)


def observation(payload, sma=None):
    """Store only missing replay inputs. Remaining columns come from the official row."""
    ps = payload['price_snapshot']
    day = date.fromisoformat(ps['sp500_date'])
    if ps.get('nasdaq100_date') != day.isoformat():
        return None

    def item(key, days):
        row = ps['macro'][key]
        age = (day - date.fromisoformat(row['date'])).days
        if not 0 <= age <= days or not number(row['value']):
            raise ValueError('stale replay input')
        return row

    def change(row, pct=False):
        values = row['series'][-21:]
        if len(values) < 21 or not all(map(number, values)) or (pct and min(values) <= 0):
            raise ValueError('series unavailable')
        if abs(values[-1]-row['value']) > .000051:
            raise ValueError('inconsistent endpoint')
        return 100*(values[-1]/values[0]-1) if pct else values[-1]-values[0]

    rate = item('us_10y', 7)
    if sma is None:
        sma = payload['reduction_signals']['R2']['sma200']
    values = [sma, ps['nasdaq100_drawdown_pct'], item('vix',4)['value'], rate['value'],
              change(rate), change(item('dxy',3), True), item('hy_oas',10)['value']]
    if not all(map(number, values)) or not 0 <= values[1] <= 100 or sma <= 0:
        return None
    return values


def safe_observation(payload):
    try:
        return observation(payload)
    except (KeyError, ValueError, TypeError, IndexError, ArithmeticError):
        return None


def attach(payload, old, status, points):
    """Do not change a first observation on retries. A missing input is a gap, never zero."""
    if status not in ('recorded', 'kept_existing'):
        return
    key = payload['price_snapshot']['sp500_date']
    previous = old.get('market_review') or {}
    if not isinstance(previous, dict) or not isinstance(previous.get('observations', {}), dict):
        previous = {}
    history = dict(previous.get('observations', {})) if old.get('rules_version') == payload['rules_version'] else {}
    if status == 'recorded' and key not in history:
        history[key] = safe_observation(payload)
    try:
        outlook = earnings(points, date.fromisoformat(key))
    except (ValueError, TypeError, ArithmeticError):
        outlook = None
    payload['market_review'] = {'observations': history, 'outlook': outlook}


def validate_review(payload):
    """No undeclared strings or extra keys in the optional public supplement."""
    if "market_review" not in payload:
        return
    block = payload["market_review"]
    day = date.fromisoformat(payload["price_snapshot"]["sp500_date"])
    if not isinstance(block, dict) or set(block) != {"outlook", "observations"}:
        raise ValueError("invalid market review")
    obs = block["observations"]
    if not isinstance(obs, dict):
        raise ValueError("invalid observation history")
    for key, row in obs.items():
        if date.fromisoformat(key) > day or date.fromisoformat(key).isoformat() != key:
            raise ValueError("invalid review date")
        if row is None:
            continue
        if (not isinstance(row, list) or len(row) != 7 or not all(number(x) and abs(x)<1e7 for x in row)
                or row[0]<=0 or not 0<=row[1]<=100 or row[2]<0 or row[6]<0):
            raise ValueError("invalid review observation")
    v = block["outlook"]
    if v is None:
        return
    if not isinstance(v, dict) or set(v) != {"quarter","target","eps","prior","count","trend_error","flat_error"}:
        raise ValueError("unexpected earnings data")
    month = day.year*12 + day.month-1
    valid = {month_label(m) for m in range(month-6,month) if m%3 == 2}
    if (v["quarter"] not in valid or v["target"] != month_label(month+12)
            or type(v["count"]) is not int or not 0 <= v["count"] <= 10
            or any(not number(v[k]) or not 0 < v[k] < 1e6 for k in ("eps","prior"))
            or any(not (number(v[k]) and v[k]>=0 if v["count"] else v[k] is None)
                   for k in ("trend_error","flat_error"))):
        raise ValueError("invalid earnings data")
