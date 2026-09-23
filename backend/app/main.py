from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.api.schemas import AssessmentCreate, ImportRequest, MetricUpdate, ObjectCreate
from app.assessment.normalization import normalize
from app.domain.models import AssessmentMode, MetricValue
from app.repositories.sqlite import SQLiteRepository
from app.services.assessment_service import AssessmentService
from app.services.import_service import ImportService
from app.services.profile_service import ProfileService


BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "datasets" / "gas_station"
DB_PATH = Path(os.getenv("KII_DB_PATH", BASE_DIR / "data" / "kii_control.db"))
repository = SQLiteRepository(DB_PATH)
profiles = ProfileService(Path(__file__).parent / "config" / "profiles")
assessments = AssessmentService(repository, profiles)


def profile_id_for(obj: dict, mode: AssessmentMode) -> str:
    return profiles.profile_for_mode(obj["profile_id"], mode)


def definitions_for(obj: dict, mode: AssessmentMode):
    return profiles.definitions(profile_id_for(obj, mode))


def parse_dataset(path: Path, profile_id: str):
    importer = ImportService(
        profiles.definitions(profile_id),
        allow_not_applicable=profile_id != "fstec_2025",
    )
    result = importer.parse_csv(path.read_text(encoding="utf-8"))
    if result["errors"]:
        raise ValueError(result["errors"])
    if result["unknown"]:
        raise ValueError(f"Unknown metrics in demo dataset: {result['unknown']}")
    return {value.metric_id: value for value in result["values"]}


def seed_demo():
    objects = repository.list_objects()
    if objects:
        obj = objects[0]
    else:
        payload = json.loads((DATA_DIR / "object.json").read_text(encoding="utf-8"))
        obj = repository.create_object(payload)

    history_keys = {(item["mode"], item.get("label")) for item in repository.list_assessments(obj["id"])}
    current_values = repository.get_metric_values(obj["id"])

    # Extended research model. Missing demo history is added, but user-edited current values are preserved.
    for label in ("T0", "T1", "T2"):
        values = parse_dataset(DATA_DIR / f"snapshot_{label.lower()}.csv", obj["profile_id"])
        if (AssessmentMode.extended.value, label) not in history_keys:
            assessments.run(obj["id"], AssessmentMode.extended, label, values_override=values)
        if label == "T2":
            for value in values.values():
                if value.metric_id not in current_values:
                    repository.upsert_metric(obj["id"], value)

    # Separate normative FSTEC profile based on the methodology dated 11.11.2025.
    for label in ("T0", "T1", "T2"):
        values = parse_dataset(DATA_DIR / f"fstec_snapshot_{label.lower()}.csv", "fstec_2025")
        if (AssessmentMode.fstec.value, label) not in history_keys:
            assessments.run(obj["id"], AssessmentMode.fstec, label, values_override=values)
        if label == "T2":
            for value in values.values():
                if value.metric_id not in current_values:
                    repository.upsert_metric(obj["id"], value)


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_demo()
    yield


app = FastAPI(
    title="КИИ Контроль API",
    description="Исследовательский прототип комплексной оценки защищенности объектов КИИ ТЭК",
    version="0.2.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


@app.get("/api/objects")
def list_objects():
    return repository.list_objects()


@app.post("/api/objects", status_code=201)
def create_object(payload: ObjectCreate):
    try:
        profiles.load(payload.profile_id)
    except KeyError as exc:
        raise HTTPException(400, "Неизвестный профиль объекта") from exc
    if payload.profile_id == "fstec_2025":
        raise HTTPException(400, "fstec_2025 является нормативным режимом, а не отраслевым профилем объекта")
    return repository.create_object(payload.model_dump())


@app.get("/api/objects/{object_id}")
def get_object(object_id: int):
    result = repository.get_object(object_id)
    if not result:
        raise HTTPException(404, "Объект не найден")
    return result


@app.get("/api/objects/{object_id}/metrics")
def get_metrics(object_id: int, mode: AssessmentMode = Query(AssessmentMode.extended)):
    obj = repository.get_object(object_id)
    if not obj:
        raise HTTPException(404, "Объект не найден")
    values = repository.get_metric_values(object_id)
    history = [a for a in repository.list_assessments(object_id) if a["mode"] == mode.value]
    result = []
    for definition in definitions_for(obj, mode):
        value = values.get(definition.metric_id, MetricValue(metric_id=definition.metric_id))
        item = {
            "definition": definition.model_dump(),
            "value": value.model_dump(mode="json"),
            "normalized_value": normalize(definition, value),
            "history": [],
        }
        for assessment in history:
            found = next(
                (m for m in assessment["metrics"] if m["definition"]["metric_id"] == definition.metric_id),
                None,
            )
            if found:
                item["history"].append(
                    {
                        "label": assessment.get("label"),
                        "value": found["value"]["raw_value"],
                        "normalized": found["normalized_value"],
                        "timestamp": assessment["created_at"],
                    }
                )
        result.append(item)
    return result


@app.put("/api/objects/{object_id}/metrics/{metric_id}")
def update_metric(object_id: int, metric_id: str, payload: MetricUpdate):
    obj = repository.get_object(object_id)
    if not obj:
        raise HTTPException(404, "Объект не найден")
    if payload.metric_id != metric_id:
        raise HTTPException(400, "metric_id в URI и теле не совпадает")

    definitions = profiles.definitions(obj["profile_id"]) + profiles.definitions("fstec_2025")
    definition = next((item for item in definitions if item.metric_id == metric_id), None)
    if definition is None:
        raise HTTPException(404, "Метрика не входит в доступные профили объекта")
    try:
        validated = ImportService(
            [definition],
            allow_not_applicable=not definition.metric_id.startswith("fstec_"),
        ).validate_value(payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    repository.upsert_metric(object_id, validated)
    return validated


def handle_import(kind: str, payload: ImportRequest):
    obj = repository.get_object(payload.object_id)
    if not obj:
        raise HTTPException(404, "Объект не найден")
    importer = ImportService(
        definitions_for(obj, payload.mode),
        allow_not_applicable=payload.mode != AssessmentMode.fstec,
    )
    try:
        preview = importer.parse_csv(payload.content) if kind == "csv" else importer.parse_json(payload.content)
    except Exception as exc:
        raise HTTPException(400, f"Не удалось разобрать файл: {exc}") from exc
    response = {
        "recognized": preview["recognized"],
        "unknown": preview["unknown"],
        "errors": preview["errors"],
        "confirmed": False,
    }
    if payload.confirm and not preview["errors"]:
        for value in preview["values"]:
            repository.upsert_metric(payload.object_id, value)
        response["confirmed"] = True
    return response


@app.post("/api/import/csv")
def import_csv(payload: ImportRequest):
    return handle_import("csv", payload)


@app.post("/api/import/json")
def import_json(payload: ImportRequest):
    return handle_import("json", payload)


@app.post("/api/assessments", status_code=201)
def run_assessment(payload: AssessmentCreate):
    try:
        return assessments.run(payload.object_id, payload.mode, payload.label)
    except KeyError as exc:
        raise HTTPException(404, "Объект или профиль не найден") from exc


@app.get("/api/assessments/{assessment_id}")
def get_assessment(assessment_id: int):
    result = repository.get_assessment(assessment_id)
    if not result:
        raise HTTPException(404, "Оценка не найдена")
    return result


@app.get("/api/objects/{object_id}/assessments")
def get_assessments(object_id: int, mode: AssessmentMode | None = None):
    if not repository.get_object(object_id):
        raise HTTPException(404, "Объект не найден")
    result = repository.list_assessments(object_id)
    return [item for item in result if not mode or item["mode"] == mode.value]


@app.get("/api/assessments/{assessment_id}/recommendations")
def get_recommendations(assessment_id: int):
    result = repository.get_assessment(assessment_id)
    if not result:
        raise HTTPException(404, "Оценка не найдена")
    return result["recommendations"]


@app.get("/api/profiles")
def get_profiles():
    return profiles.list_profiles()


@app.post("/api/demo/load/{snapshot}")
def load_demo(
    snapshot: str,
    object_id: int = 1,
    mode: AssessmentMode = Query(AssessmentMode.extended),
):
    if snapshot not in {"t0", "t1", "t2", "missing"}:
        raise HTTPException(404, "Неизвестный набор")
    obj = repository.get_object(object_id)
    if not obj:
        raise HTTPException(404, "Объект не найден")
    profile_id = profile_id_for(obj, mode)
    prefix = "" if mode == AssessmentMode.extended else "fstec_"
    values = parse_dataset(DATA_DIR / f"{prefix}snapshot_{snapshot}.csv", profile_id)
    for value in values.values():
        repository.upsert_metric(object_id, value)
    return {"loaded": snapshot.upper(), "metrics": len(values), "mode": mode.value}
