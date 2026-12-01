from app.domain.models import MetricDefinition, MetricStatus, MetricValue, Recommendation
from app.recommendations.provider import RecommendationProvider


class RuleBasedRecommendationProvider(RecommendationProvider):
    def __init__(self, missing_as_failure: bool = False):
        self.missing_as_failure = missing_as_failure

    def build(self, definitions, values, normalized, block_weights):
        items: list[Recommendation] = []
        for metric in definitions:
            value = values.get(metric.metric_id, MetricValue(metric_id=metric.metric_id))
            score = normalized.get(metric.metric_id)
            if value.status == MetricStatus.not_applicable or not value.applicable:
                continue

            missing = value.status != MetricStatus.observed or value.raw_value is None
            if missing:
                effective_score = 0.0 if self.missing_as_failure else 0.5
            else:
                effective_score = score if score is not None else 0.0

            deficit = block_weights[metric.block] * metric.weight * (1 - effective_score)
            if not missing and effective_score >= 0.75:
                continue

            priority = "Высокий" if deficit >= 0.018 else "Средний" if deficit >= 0.009 else "Низкий"
            if missing:
                problem = f"Нет данных: {metric.name}"
                explanation = (
                    "Без подтверждения показатель не получает зачёта."
                    if self.missing_as_failure else
                    "Показатель не подтверждён данными. Пропуск снижает полноту доказательной базы."
                )
                current_value = None
                measure = "Запросить подтверждающие документы, проверить их актуальность и внести подтверждённые данные по показателю."
            else:
                problem = metric.name
                explanation = (
                    f"Текущее расчетное значение {effective_score:.2f} формирует условный дефицит "
                    f"{deficit:.3f} относительно целевого состояния."
                )
                current_value = effective_score
                measure = metric.recommendation

            items.append(
                Recommendation(
                    metric_id=metric.metric_id,
                    problem=problem,
                    block=metric.block,
                    current_value=current_value,
                    impact=round(deficit, 6),
                    priority=priority,
                    measure=measure,
                    explanation=explanation,
                    framework_reference=metric.framework_reference,
                    source=value.source,
                    evidence=value.evidence.name,
                )
            )
        return sorted(items, key=lambda item: item.impact, reverse=True)
