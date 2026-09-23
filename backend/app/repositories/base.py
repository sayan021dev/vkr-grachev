from abc import ABC, abstractmethod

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

    @abstractmethod
    def upsert_metric(self, object_id: int, value: MetricValue) -> None: ...

    @abstractmethod
    def save_assessment(self, result: AssessmentResult) -> dict: ...

