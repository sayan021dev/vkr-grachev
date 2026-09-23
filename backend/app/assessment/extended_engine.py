from app.assessment.base import AssessmentEngine, BLOCK_NAMES, status_label
from app.assessment.coverage import calculate_coverage
from app.assessment.normalization import normalize
from app.domain.models import (
    AssessmentMode, AssessmentResult, BlockResult, MetricResult, MetricStatus, MetricValue,
)
from app.recommendations.rule_based import RuleBasedRecommendationProvider


class ExtendedAssessmentEngine(AssessmentEngine):
    """Research model: missing data is excluded from scores and reflected in coverage."""

    def __init__(self, recommendation_provider=None):
        self.recommendations = recommendation_provider or RuleBasedRecommendationProvider()

    def assess(self, object_id, profile, definitions, values, label=None):
        normalized = {
            m.metric_id: normalize(m, values.get(m.metric_id, MetricValue(metric_id=m.metric_id)))
            for m in definitions
        }
        blocks = []
        block_scores: dict[str, float] = {}
        for block in BLOCK_NAMES:
            members = [m for m in definitions if m.block == block]
            observed = [m for m in members if normalized[m.metric_id] is not None]
            denominator = sum(m.weight for m in observed)
            score = (
                sum(m.weight * normalized[m.metric_id] for m in observed) / denominator
                if denominator
                else None
            )
            coverage = calculate_coverage(members, values)
            blocks.append(
                BlockResult(
                    block=block,
                    name=BLOCK_NAMES[block],
                    score=round(score, 6) if score is not None else None,
                    coverage=coverage,
                    observed_count=len(observed),
                    applicable_count=sum(
                        1
                        for m in members
                        if values.get(m.metric_id, MetricValue(metric_id=m.metric_id)).status
                        != MetricStatus.not_applicable
                        and values.get(m.metric_id, MetricValue(metric_id=m.metric_id)).applicable
                    ),
                )
            )
            if score is not None:
                block_scores[block] = score
        weights = profile["block_weights"]
        active_weight = sum(weights[b] for b in block_scores)
        total = (
            sum(weights[b] * score for b, score in block_scores.items()) / active_weight
            if active_weight
            else 0.0
        )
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
            mode=AssessmentMode.extended,
            profile_id=profile["profile_id"],
            score=round(total, 6),
            coverage=calculate_coverage(definitions, values, weights),
            status_label=status_label(total),
            blocks=blocks,
            metrics=metric_results,
            recommendations=self.recommendations.build(definitions, values, normalized, weights),
            label=label,
        )
