from app.domain.models import MetricDefinition, MetricStatus, MetricValue


def calculate_coverage(
    definitions: list[MetricDefinition],
    values: dict[str, MetricValue],
    block_weights: dict[str, float] | None = None,
    *,
    empty_coverage: float = 0.0,
) -> float:
    """Return weighted evidence coverage for applicable metrics.

    For a single block, metric weights are used directly. For a whole profile,
    block_weights can be supplied so that each metric contributes
    block_weight * local_metric_weight to the global coverage.
    If no metric is applicable, the configured empty value is returned.
    """
    applicable_weight = 0.0
    observed_weight = 0.0
    for metric in definitions:
        value = values.get(metric.metric_id) or MetricValue(metric_id=metric.metric_id)
        if value.status == MetricStatus.not_applicable or not value.applicable:
            continue
        effective_weight = metric.weight
        if block_weights is not None:
            effective_weight *= block_weights.get(metric.block, 0.0)
        applicable_weight += effective_weight
        if value.status == MetricStatus.observed and value.raw_value is not None:
            observed_weight += effective_weight
    return round(observed_weight / applicable_weight, 6) if applicable_weight else empty_coverage
