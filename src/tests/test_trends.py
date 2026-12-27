import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from trends import pct_change, summarize_trend


def test_pct_change():
    assert pct_change(100, 80) == -0.2
    assert pct_change(0, 80) == 0.0


def test_summarize_trend_detects_falling_price_rising_supply():
    series = []
    for i in range(48):
        series.append(
            {
                "t": f"2026-12-{13 + i // 24}T{i % 24:02d}:00:00.000Z",
                "min": 90 - i,
                "median": 100 - (20 * i / 47),
                "p25": 95 - (20 * i / 47),
                "p75": 105 - (20 * i / 47),
                "quantity": 100 + (50 * i / 47),
                "auctions": 10,
            }
        )

    summary = summarize_trend(series)
    assert summary["points"] == 48
    assert summary["median_change"] == -0.2
    assert summary["quantity_change"] == 0.5
    assert summary["recent_vs_prior_median"] < 0