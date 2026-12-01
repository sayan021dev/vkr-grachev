from app.assessment.base import AssessmentEngine, BLOCK_NAMES
from app.assessment.coverage import calculate_coverage
from app.assessment.normalization import normalize
from app.domain.models import AssessmentMode, AssessmentResult, BlockResult, MetricResult, MetricValue
from app.recommendations.rule_based import RuleBasedRecommendationProvider


def fstec_status_label(score: float) -> str:
    """Interpret KZI according to the FSTEC methodology dated 11.11.2025."""
    if abs(score - 1.0) < 1e-9:
        return "Минимальный базовый (зелёный)"
    if score > 0.75:
        return "Низкий (оранжевый)"
    return "Критический (красный)"


class FstecAssessmentEngine(AssessmentEngine):
    """Normative KZI profile based on FSTEC methodology dated 11.11.2025.

    Every private indicator has a fixed credit (stored as MetricDefinition.weight).
    The credit is granted in full when the criterion is confirmed; otherwise it is 0.
    Generic N/A does not renormalize the normative score: methodology-specific
    exceptions must be represented as a confirmed criterion in the input evidence.

    Group-zeroing rules for repeated non-compliance / penetration-test outcomes are
    intentionally not inferred from ordinary metric values. They require explicit
    event evidence and remain outside this NIR prototype's automatic calculation.
    """

    def __init__(self):
        self.recommendations = RuleBasedRecommendationProvider(missing_as_failure=True)

    def assess(self, object_id, profile, definitions, values, label=None):
        normalized: dict[str, float | None] = {}
        compliance: dict[str, float] = {}
        for metric in definitions:
            value = values.get(metric.metric_id, MetricValue(metric_id=metric.metric_id))
            norm = normalize(metric, value)
            normalized[metric.metric_id] = norm
            target = float(metric.normalization.get("target", 1.0))
            compliance[metric.metric_id] = 1.0 if norm is not None and norm >= target else 0.0

        blocks: list[BlockResult] = []
        block_scores: dict[str, float] = {}
        for block in BLOCK_NAMES:
            members = [m for m in definitions if m.block == block]
            # The fixed k_ji credits within every official group sum to 1.
            score = sum(m.weight * compliance[m.metric_id] for m in members) if members else None
            blocks.append(
                BlockResult(
                    block=block,
                    name=BLOCK_NAMES[block],
                    score=round(score, 6) if score is not None else None,
                    coverage=calculate_coverage(members, values, empty_coverage=1.0),
                    observed_count=sum(
                        1
                        for m in members
                        if normalized[m.metric_id] is not None
                    ),
                    applicable_count=len(members),
                )
            )
            if score is not None:
                block_scores[block] = score

        weights = profile["block_weights"]
        total = sum(weights[block] * score for block, score in block_scores.items())
        metric_results = [
            MetricResult(
                definition=m,
                value=values.get(m.metric_id, MetricValue(metric_id=m.metric_id)),
                normalized_value=normalized[m.metric_id],
            )
            for m in definitions
        ]
        return AssessmentResult(
            object_id=object_id,
            mode=AssessmentMode.fstec,
            profile_id=profile["profile_id"],
            score=round(total, 6),
            coverage=calculate_coverage(definitions, values, weights, empty_coverage=1.0),
            status_label=fstec_status_label(total),
            blocks=blocks,
            metrics=metric_results,
            # For the normative mode recommendations are based on pass/fail outcome,
            # not on the continuous normalized value.
            recommendations=self.recommendations.build(definitions, values, compliance, weights),
            label=label,
        )
