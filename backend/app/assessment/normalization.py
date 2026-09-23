from __future__ import annotations

from app.domain.models import MetricDefinition, MetricStatus, MetricValue


def normalize(definition: MetricDefinition, value: MetricValue) -> float | None:
    """Normalize an observed raw value to [0, 1] using the metric profile."""
    if value.status != MetricStatus.observed or value.raw_value is None or not value.applicable:
        return None
    cfg = definition.normalization
    kind = cfg.get("kind", "linear")
    raw = float(value.raw_value)
    if kind == "boolean":
        return 1.0 if bool(value.raw_value) else 0.0
    minimum = float(cfg.get("min", 0))
    maximum = float(cfg.get("max", 100))
    if maximum <= minimum:
        raise ValueError(f"Invalid normalization range for {definition.metric_id}")
    bounded = max(minimum, min(maximum, raw))
    score = (bounded - minimum) / (maximum - minimum)
    if cfg.get("direction", "higher") == "lower":
        score = 1 - score
    return round(max(0.0, min(1.0, score)), 6)

