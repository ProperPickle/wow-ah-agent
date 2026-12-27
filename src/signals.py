"""Helpers for AHledger signals rows."""


def index_signals(rows: list[dict]) -> dict[int, dict]:
    indexed = {}
    for row in rows:
        item = row.get("item") or {}
        item_id = item.get("id")
        if item_id is not None:
            indexed[item_id] = row
    return indexed


def summarize_signal(row: dict | None) -> dict:
    if row is None:
        return {"present": False}

    if row.get("firingNow"):
        state = "firing"
    elif row.get("fallingNow"):
        state = "falling"
    else:
        state = "neither"

    return {
        "present": True,
        "state": state,
        "fires": row.get("fires"),
        "wins": row.get("wins"),
        "hit_rate": row.get("hitRate"),
        "tested": row.get("tested"),
        "median": row.get("median"),
        "base": row.get("base"),
        "listed": row.get("listed"),
        "per_day": row.get("perDay"),
    }