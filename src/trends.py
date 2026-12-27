import statistics

def pct_change(old_value: float, new_value: float) -> float:
    if not old_value:
        return 0.0
    return (new_value - old_value)/old_value

def _average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0

def summarize_trend(series: list[dict]) -> dict:
    points = [point for point in series if point.get("median") and point.get("min") is not None]

    if len(points) < 2:
        return {"points": len(points)}

    first = points[0]
    last = points[-1]
    medians = [point["median"] for point in points]

    # Currently dependent on hourly buckets, (ie. 7 day range.) For 30 day and 90 day ranges, which use daily buckets, this model will not work.
    recent = points[-24:]
    prior = points[-48:-24]
    recent_median = _average([point["median"] for point in recent])
    prior_median = _average([point["median"] for point in prior])

    mean_median = _average(medians)
    volatility = (
        statistics.pstdev(medians) / mean_median
        if len(medians) > 1 and mean_median
        else 0.0
    )

    spread = 0.0
    if last.get("p25") is not None and last.get("p75") is not None and last["median"]:
        spread = (last["p75"] - last["p25"]) / last["median"]

    return {
        "points": len(points),
        "median_change": pct_change(first["median"], last["median"]),
        "min_change": pct_change(first["min"], last["min"]),
        "quantity_change": pct_change(
            first.get("quantity") or 0,
            last.get("quantity") or 0,
        ),
        "recent_vs_prior_median": pct_change(prior_median, recent_median),
        "volatility": volatility,
        "last_spread": spread,
    }