from abc import ABC, abstractmethod

from app.domain.models import AssessmentResult, MetricDefinition, MetricValue


BLOCK_NAMES = {
    "R1": "Организация и управление",
    "R2": "Пользователи и доступ",
    "R3": "Системы, сети и IT/OT",
    "R4": "Мониторинг и реагирование",
}


class AssessmentEngine(ABC):
    @abstractmethod
    def assess(
        self,
        object_id: int,
        profile: dict,
        definitions: list[MetricDefinition],
        values: dict[str, MetricValue],
        label: str | None = None,
    ) -> AssessmentResult: ...


def status_label(score: float) -> str:
    if score >= 0.8:
        return "Устойчивое состояние"
    if score >= 0.6:
        return "Повышенное внимание"
    if score >= 0.4:
        return "Требуются меры"
    return "Критическое состояние"

