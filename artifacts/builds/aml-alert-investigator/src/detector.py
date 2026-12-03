"""AML-STR-CCE-INN-A-D01-DST structuring detector.

Flags a run of structured transactions: at least `occurrences` transactions
whose amount lies within [lower_bound, upper_bound] (both inclusive), in the
inbound direction, dated within one window of `window_days` calendar days
(start date through start + window_days - 1, both inclusive).

Rule order: direction filter, then amount bounds, then occurrence count per
window. The earliest window that meets the count fires. Transactions are
processed in date order; equal dates keep their input order.
"""

from datetime import date, datetime, timedelta

INBOUND = {"in", "inbound", "credit", "deposit"}


def _day(value) -> date:
    """Parse a YYYYMMDD value (string or int) into a date."""
    return datetime.strptime(str(value), "%Y%m%d").date()


def detect_structuring(
    transactions: list[dict],
    lower_bound: float = 8000.0,
    upper_bound: float = 9999.99,
    occurrences: int = 3,
    window_days: int = 14,
) -> dict:
    """Return the structuring verdict for one alert's transactions.

    Detected result: window_start and window_end are the ISO-8601 (YYYY-MM-DD)
    dates of the first and last qualifying transaction in the firing window;
    refs are those transactions' refs in date order; total is their amount sum
    to 2 dp; occurrences is the number of qualifying transactions in the window.

    Not-detected result: the same keys, with window_start and window_end None,
    refs empty, total 0.0, and occurrences set to the largest qualifying count
    found in any window (0 if no transaction qualifies).
    """
    hits = [
        t
        for t in transactions
        if str(t["direction"]).strip().lower() in INBOUND
        and lower_bound <= float(t["amount"]) <= upper_bound
    ]
    hits.sort(key=lambda t: _day(t["date"]))

    best = 0
    span = timedelta(days=window_days)
    for i, first in enumerate(hits):
        start = _day(first["date"])
        window = [t for t in hits[i:] if _day(t["date"]) - start < span]
        best = max(best, len(window))
        if len(window) >= occurrences:
            return {
                "detected": True,
                "occurrences": len(window),
                "window_start": _day(window[0]["date"]).isoformat(),
                "window_end": _day(window[-1]["date"]).isoformat(),
                "refs": [t["ref"] for t in window],
                "total": round(sum(float(t["amount"]) for t in window), 2),
            }

    return {
        "detected": False,
        "occurrences": best,
        "window_start": None,
        "window_end": None,
        "refs": [],
        "total": 0.0,
    }
