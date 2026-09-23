from abc import ABC, abstractmethod

from app.domain.models import MetricDefinition, MetricValue, Recommendation


class RecommendationProvider(ABC):
    @abstractmethod
    def build(
        self,
        definitions: list[MetricDefinition],
        values: dict[str, MetricValue],
        normalized: dict[str, float | None],
        block_weights: dict[str, float],
    ) -> list[Recommendation]: ...

