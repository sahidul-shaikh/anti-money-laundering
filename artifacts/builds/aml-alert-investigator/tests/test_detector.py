"""Local tests for detect_structuring. Run with: uv run pytest tests/"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from detector import detect_structuring  # noqa: E402


def txn(date: str, ref: str, amount: float, direction: str = "in") -> dict:
    return {"date": date, "ref": ref, "amount": amount, "direction": direction}


def test_detects_three_in_window():
    txns = [
        txn("20260101", "A", 9000.0),
        txn("20260105", "B", 8500.0),
        txn("20260110", "C", 9500.0),
    ]
    result = detect_structuring(txns)
    assert result == {
        "detected": True,
        "occurrences": 3,
        "window_start": "2026-01-01",
        "window_end": "2026-01-10",
        "refs": ["A", "B", "C"],
        "total": 27000.0,
    }


def test_window_dates_are_iso_format():
    txns = [txn("20181101", "A", 9000.0), txn("20181102", "B", 9000.0), txn("20181103", "C", 9000.0)]
    result = detect_structuring(txns)
    assert result["window_start"] == "2018-11-01"
    assert result["window_end"] == "2018-11-03"


def test_lower_bound_is_inclusive():
    txns = [txn("20260101", "A", 8000.0), txn("20260102", "B", 8000.0), txn("20260103", "C", 8000.0)]
    assert detect_structuring(txns)["detected"] is True


def test_upper_bound_is_inclusive():
    txns = [txn("20260101", f"R{i}", 9999.99) for i in range(3)]
    assert detect_structuring(txns)["detected"] is True


def test_just_outside_bounds_does_not_count():
    txns = [
        txn("20260101", "A", 7999.99),
        txn("20260102", "B", 10000.0),
        txn("20260103", "C", 9000.0),
    ]
    result = detect_structuring(txns)
    assert result["detected"] is False
    assert result["occurrences"] == 1


def test_window_spans_fourteen_days_inclusive():
    inside = [txn("20260101", "A", 9000.0), txn("20260102", "B", 9000.0), txn("20260114", "C", 9000.0)]
    assert detect_structuring(inside)["detected"] is True

    outside = [txn("20260101", "A", 9000.0), txn("20260102", "B", 9000.0), txn("20260115", "C", 9000.0)]
    result = detect_structuring(outside)
    assert result["detected"] is False
    assert result["occurrences"] == 2


def test_direction_filter_excludes_outbound():
    txns = [
        txn("20260101", "A", 9000.0, "in"),
        txn("20260102", "B", 9000.0, "out"),
        txn("20260103", "C", 9000.0, "out"),
    ]
    result = detect_structuring(txns)
    assert result["detected"] is False
    assert result["occurrences"] == 1


def test_not_detected_has_same_keys_and_none_window():
    result = detect_structuring([])
    assert set(result) == {"detected", "occurrences", "window_start", "window_end", "refs", "total"}
    assert result == {
        "detected": False,
        "occurrences": 0,
        "window_start": None,
        "window_end": None,
        "refs": [],
        "total": 0.0,
    }


def test_refs_are_chronological_regardless_of_input_order():
    txns = [txn("20260110", "C", 9000.0), txn("20260101", "A", 9000.0), txn("20260105", "B", 9000.0)]
    assert detect_structuring(txns)["refs"] == ["A", "B", "C"]


def test_total_rounded_to_two_places():
    txns = [txn("20260101", "A", 8000.10), txn("20260102", "B", 8000.20), txn("20260103", "C", 8000.30)]
    assert detect_structuring(txns)["total"] == 24000.6


def test_custom_occurrences_threshold():
    txns = [txn("20260101", "A", 9000.0), txn("20260102", "B", 9000.0)]
    assert detect_structuring(txns, occurrences=2)["detected"] is True
    assert detect_structuring(txns)["detected"] is False
