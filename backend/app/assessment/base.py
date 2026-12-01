from abc import ABC, abstractmethod

from app.domain.models import AssessmentResult, BlockResult, MetricDefinition, MetricValue


BLOCK_NAMES = {
    "R1": "Организация и управление",
    "R2": "Пользователи и доступ",
    "R3": "Системы, сети и IT/OT",
    "R4": "Мониторинг и реагирование",
}
EXTENDED_MIN_COVERAGE = 0.75
INSUFFICIENT_DATA = "Недостаточно данных"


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


def extended_status_label(score: float, coverage: float, blocks: list[BlockResult]) -> str:
    if coverage < EXTENDED_MIN_COVERAGE or any(b.applicable_count and not b.observed_count for b in blocks):
        return INSUFFICIENT_DATA
    return status_label(score)

