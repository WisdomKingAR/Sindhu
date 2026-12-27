"""Chart data in the shapes frontend/README.md reads."""

# Category limits for stage of extraction. The page colours values from these.
THRESHOLDS = [70, 90, 100]


def chart(
    kind: str,
    x: list,
    series: list[tuple[str, list]],
    x_label: str = "",
    y_label: str = "",
    metric: str | None = None,
) -> dict:
    return {
        "kind": kind,
        "x": x,
        "series": [{"name": name, "y": y} for name, y in series],
        "x_label": x_label,
        "y_label": y_label,
        "invert_y": False,
        "thresholds": THRESHOLDS if metric == "stage_pct" else [],
    }
