"""BLS public API fallback for the tracker’s five productivity and six hours series.

Single-series GETs return recent years only. Keep older observations intact and
replace the entire overlapping tail, rejecting gaps or a change of index base.
"""
import json
import re

if __package__:
    from . import intake
else:
    import intake


IDS = {
    "OPHNFB": "PRS85006093",
    "OUTNFB": "PRS85006043",
    "HOANBS": "PRS85006033",
    "COMPRNFB": "PRS85006153",
    "PRS88003093": "PRS88003093",
}
for industry in ("20000000", "30000000", "41420000", "42000000", "43000000", "50000000"):
    code = f"CES{industry}16"
    IDS[code] = code

URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def supports(fid):
    return fid in IDS


def _date(period, freq):
    if freq == "Q":
        return f"{period[:4]}-{3 * int(period[-1]) - 2:02d}-01"
    return period + "-01"


def update(key, old, today, get):
    """Called at most once per supported ID by the collector, without retries."""
    code = IDS[old["id"]]
    freq = "Q" if code.startswith("PRS") else "M"
    intake.require(old["freq"] == freq, "incorrect BLS frequency")
    payload = json.loads(get(URL + code, attempts=1, timeout=15))
    intake.require(payload.get("status") == "REQUEST_SUCCEEDED", "BLS request failed")
    series = payload["Results"]["series"]
    intake.require(len(series) == 1 and series[0]["seriesID"] == code, "unexpected BLS series")
    tail = {}
    for row in series[0]["data"]:
        year, period = row["year"], row["period"]
        if period == ("Q05" if freq == "Q" else "M13"):  # annual averages
            continue
        pattern = r"Q0[1-4]" if freq == "Q" else r"M(?:0[1-9]|1[0-2])"
        intake.require(re.fullmatch(r"[0-9]{4}", year) and re.fullmatch(pattern, period),
                       "invalid BLS observation period")
        label = f"{year}Q{period[-1]}" if freq == "Q" else f"{year}-{period[1:]}"
        intake.require(label not in tail, "duplicate BLS observation")
        tail[label] = intake.number(key, freq, row["value"])

    history = intake.series_points(old)
    overlap = sorted(history.keys() & tail.keys())
    intake.require(len(overlap) >= 4, "insufficient BLS overlap")
    # Permit routine revisions but never splice a series with an unfamiliar scale.
    intake.require(all(history[p] and abs(tail[p] / history[p] - 1) <= .05 for p in overlap),
                   "BLS observations do not match stored index levels")
    # A missing value inside the response, including a missing latest observation,
    # must be caught by validate_series. Never fill these holes with older values.
    first = min(tail)
    points = {p: v for p, v in history.items() if p < first and v is not None}
    points.update(tail)
    rows = [(_date(p, freq), str(v)) for p, v in sorted(points.items())]
    return intake.validate_series(key, old, rows, today)
