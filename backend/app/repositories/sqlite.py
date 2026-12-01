from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.assessment.base import INSUFFICIENT_DATA, extended_status_label
from app.domain.models import AssessmentMode, AssessmentResult, BlockResult, MetricValue, utc_now
from app.repositories.base import Repository


class SQLiteRepository(Repository):
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def init_db(self):
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS objects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    profile_id TEXT NOT NULL,
                    environment TEXT NOT NULL,
                    segments_json TEXT NOT NULL,
                    topology_json TEXT NOT NULL,
                    assets_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS metric_values (
                    object_id INTEGER NOT NULL,
                    metric_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY (object_id, metric_id),
                    FOREIGN KEY (object_id) REFERENCES objects(id)
                );
                CREATE TABLE IF NOT EXISTS assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    object_id INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    label TEXT,
                    score REAL NOT NULL,
                    coverage REAL NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (object_id) REFERENCES objects(id)
                );
            """)

    @staticmethod
    def _object(row):
        if not row: return None
        result = dict(row)
        for key in ("segments", "topology", "assets"):
            result[key] = json.loads(result.pop(f"{key}_json"))
        return result

    def list_objects(self):
        with self.connect() as db:
            return [self._object(row) for row in db.execute("SELECT * FROM objects ORDER BY id")]

    def get_object(self, object_id):
        with self.connect() as db:
            return self._object(db.execute("SELECT * FROM objects WHERE id = ?", (object_id,)).fetchone())

    def create_object(self, payload):
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO objects(name,type,description,profile_id,environment,segments_json,topology_json,assets_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (payload["name"], payload["type"], payload.get("description", ""), payload.get("profile_id", "gas_transport"),
                 payload.get("environment", "IT + OT"), json.dumps(payload.get("segments", []), ensure_ascii=False),
                 json.dumps(payload.get("topology", []), ensure_ascii=False), json.dumps(payload.get("assets", []), ensure_ascii=False), utc_now()),
            )
            db.commit()
            return self.get_object(cursor.lastrowid)

    def get_metric_values(self, object_id):
        with self.connect() as db:
            rows = db.execute("SELECT metric_id,payload_json FROM metric_values WHERE object_id = ?", (object_id,)).fetchall()
        return {row["metric_id"]: MetricValue.model_validate_json(row["payload_json"]) for row in rows}

    def write_metric_values(self, object_id, values, *, replace_metric_ids=()):
        with self.connect() as db:
            db.executemany(
                "DELETE FROM metric_values WHERE object_id = ? AND metric_id = ?",
                ((object_id, metric_id) for metric_id in replace_metric_ids),
            )
            db.executemany(
                "INSERT INTO metric_values(object_id,metric_id,payload_json) VALUES(?,?,?) "
                "ON CONFLICT(object_id,metric_id) DO UPDATE SET payload_json=excluded.payload_json",
                ((object_id, value.metric_id, value.model_dump_json()) for value in values),
            )

    @staticmethod
    def _assessment(row):
        result = json.loads(row["payload_json"])
        result["id"] = row["id"]
        if result["mode"] == AssessmentMode.extended.value:
            # Apply the current interpretation when displaying older saved assessments.
            blocks = [BlockResult.model_validate(block) for block in result["blocks"]]
            for block, payload in zip(blocks, result["blocks"]):
                if not block.applicable_count:
                    payload["coverage"] = 0.0
            if not any(block.applicable_count for block in blocks):
                result["coverage"] = 0.0
            if extended_status_label(result["score"], result["coverage"], blocks) == INSUFFICIENT_DATA:
                result["status_label"] = INSUFFICIENT_DATA
        return result

    def save_assessment(self, result):
        with self.connect() as db:
            cursor = db.execute("INSERT INTO assessments(object_id,mode,label,score,coverage,payload_json,created_at) VALUES(?,?,?,?,?,?,?)",
                (result.object_id, result.mode.value, result.label, result.score, result.coverage, result.model_dump_json(), result.created_at))
            db.commit()
            return self.get_assessment(cursor.lastrowid)

    def get_assessment(self, assessment_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not row: return None
        return self._assessment(row)

    def list_assessments(self, object_id):
        with self.connect() as db:
            rows = db.execute("SELECT id,payload_json FROM assessments WHERE object_id = ? ORDER BY created_at,id", (object_id,)).fetchall()
        return [self._assessment(row) for row in rows]

    def count_assessments(self, object_id):
        with self.connect() as db:
            return db.execute("SELECT COUNT(*) FROM assessments WHERE object_id = ?", (object_id,)).fetchone()[0]
