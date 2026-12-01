from abc import ABC, abstractmethod
from collections.abc import Iterable

from app.domain.models import AssessmentResult, MetricValue


class Repository(ABC):
    @abstractmethod
    def list_objects(self) -> list[dict]: ...

    @abstractmethod
    def get_object(self, object_id: int) -> dict | None: ...

    @abstractmethod
    def create_object(self, payload: dict) -> dict: ...

    @abstractmethod
    def get_metric_values(self, object_id: int) -> dict[str, MetricValue]: ...

    def upsert_metric(self, object_id: int, value: MetricValue) -> None:
        self.write_metric_values(object_id, [value])

    @abstractmethod
    def write_metric_values(
        self, object_id: int, values: Iterable[MetricValue], *, replace_metric_ids: Iterable[str] = (),
    ) -> None: ...

    @abstractmethod
    def save_assessment(self, result: AssessmentResult) -> dict: ...
