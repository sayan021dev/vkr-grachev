import json
from math import isclose
from pathlib import Path

from app.domain.models import AssessmentMode, MetricDefinition


class ProfileService:
    def __init__(self, profile_dir: Path):
        self.profile_dir = profile_dir

    def list_profiles(self):
        profiles = []
        for path in sorted(self.profile_dir.glob("*.json")):
            data = self.load(path.stem)
            profiles.append({k: data[k] for k in ("profile_id", "name", "description", "block_weights")})
        return profiles

    def load(self, profile_id: str):
        path = self.profile_dir / f"{profile_id}.json"
        if not path.exists():
            raise KeyError(profile_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        self._validate(data)
        return data

    def definitions(self, profile_id: str):
        return [MetricDefinition.model_validate(item) for item in self.load(profile_id)["metrics"]]

    @staticmethod
    def profile_for_mode(object_profile_id: str, mode: AssessmentMode) -> str:
        return object_profile_id if mode == AssessmentMode.extended else "fstec_2025"

    def definitions_for_mode(self, object_profile_id: str, mode: AssessmentMode):
        return self.definitions(self.profile_for_mode(object_profile_id, mode))

    def _validate(self, data: dict) -> None:
        block_weights = data.get("block_weights", {})
        if set(block_weights) != {"R1", "R2", "R3", "R4"}:
            raise ValueError(f"Profile {data.get('profile_id')} must define R1-R4 block weights")
        if not isclose(sum(float(v) for v in block_weights.values()), 1.0, abs_tol=1e-6):
            raise ValueError(f"Profile {data.get('profile_id')} block weights must sum to 1")

        metrics = data.get("metrics", [])
        ids = [item.get("metric_id") for item in metrics]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Profile {data.get('profile_id')} contains duplicate metric_id")
        for block in block_weights:
            local = [float(item["weight"]) for item in metrics if item.get("block") == block]
            if not local:
                raise ValueError(f"Profile {data.get('profile_id')} has no metrics in {block}")
            if not isclose(sum(local), 1.0, abs_tol=1e-6):
                raise ValueError(f"Profile {data.get('profile_id')} metric weights in {block} must sum to 1")
