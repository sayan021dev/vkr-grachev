from app.assessment.extended_engine import ExtendedAssessmentEngine
from app.assessment.fstec_engine import FstecAssessmentEngine
from app.domain.models import AssessmentMode


class AssessmentService:
    def __init__(self, repository, profiles):
        self.repository = repository
        self.profiles = profiles

    def run(self, object_id: int, mode: AssessmentMode, label: str | None = None, values_override=None, persist=True):
        obj = self.repository.get_object(object_id)
        if not obj:
            raise KeyError(object_id)
        profile_id = self.profiles.profile_for_mode(obj["profile_id"], mode)
        profile = self.profiles.load(profile_id)
        definitions = self.profiles.definitions(profile_id)
        values = self.repository.get_metric_values(object_id) if values_override is None else values_override
        engine = ExtendedAssessmentEngine() if mode == AssessmentMode.extended else FstecAssessmentEngine()
        result = engine.assess(object_id, profile, definitions, values, label)
        return self.repository.save_assessment(result) if persist else result.model_dump(mode="json")
