from pydantic import BaseModel, Field

from app.domain.models import AssessmentMode, MetricValue


class ObjectCreate(BaseModel):
    name: str
    type: str
    description: str = ""
    profile_id: str = "gas_transport"
    environment: str = "IT + OT"
    segments: list[str] = Field(default_factory=list)
    topology: list[str] = Field(default_factory=list)
    assets: list[str] = Field(default_factory=list)


class AssessmentCreate(BaseModel):
    object_id: int
    mode: AssessmentMode = AssessmentMode.extended
    label: str | None = None


class ImportRequest(BaseModel):
    object_id: int
    content: str
    mode: AssessmentMode = AssessmentMode.extended
    confirm: bool = False
    label: str | None = None


class MetricUpdate(MetricValue):
    pass
