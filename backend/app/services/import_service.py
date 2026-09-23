from __future__ import annotations

import csv
import io
import json

from app.domain.models import Evidence, MetricDefinition, MetricStatus, MetricValue


class ImportService:
    def __init__(self, definitions: list[MetricDefinition], allow_not_applicable: bool = True):
        self.definitions = {item.metric_id: item for item in definitions}
        self.known = set(self.definitions)
        self.allow_not_applicable = allow_not_applicable

    def parse_csv(self, content: str):
        return self._parse(list(csv.DictReader(io.StringIO(content))))

    def parse_json(self, content: str):
        data = json.loads(content)
        rows = data.get("metrics", data) if isinstance(data, dict) else data
        if not isinstance(rows, list):
            raise ValueError("JSON must contain a metrics array")
        return self._parse(rows)

    def validate_value(self, value: MetricValue) -> MetricValue:
        definition = self.definitions.get(value.metric_id)
        if not definition:
            raise ValueError(f"unknown metric_id: {value.metric_id}")
        if value.status == MetricStatus.not_applicable:
            if not self.allow_not_applicable:
                raise ValueError("not_applicable is not supported by the normative FSTEC profile; represent a methodology-specific exception as a confirmed observed criterion with evidence")
            value.applicable = False
            value.raw_value = None
            return value
        if value.status == MetricStatus.missing:
            value.raw_value = None
            return value
        if value.raw_value is None:
            raise ValueError("raw_value is required for observed metric")

        raw = self._coerce_raw(value.raw_value, definition)
        if definition.value_type != "boolean":
            cfg = definition.normalization
            if cfg.get("kind") == "linear":
                minimum = float(cfg.get("min", 0))
                maximum = float(cfg.get("max", 100))
                numeric = float(raw)
                if numeric < minimum or numeric > maximum:
                    raise ValueError(f"raw_value must be between {minimum:g} and {maximum:g}")
        value.raw_value = raw
        value.applicable = True
        return value

    @staticmethod
    def _coerce_raw(raw, definition: MetricDefinition):
        if definition.value_type == "boolean":
            if isinstance(raw, bool):
                return raw
            if isinstance(raw, (int, float)) and float(raw) in (0.0, 1.0):
                return bool(raw)
            text = str(raw).strip().lower()
            if text in {"1", "true", "yes", "да"}:
                return True
            if text in {"0", "false", "no", "нет"}:
                return False
            raise ValueError("boolean raw_value must be true/false or 1/0")
        try:
            return float(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError("raw_value must be numeric") from exc

    def _parse(self, rows):
        values, unknown, errors = [], [], []
        for index, row in enumerate(rows, start=2):
            metric_id = str(row.get("metric_id", "")).strip()
            if not metric_id:
                errors.append({"row": index, "message": "metric_id is required"})
                continue
            if metric_id not in self.known:
                unknown.append(metric_id)
                continue
            try:
                status = MetricStatus(row.get("status") or "observed")
                applicable = str(row.get("applicable", "true")).lower() not in ("false", "0", "no")
                if status == MetricStatus.not_applicable:
                    applicable = False
                evidence_data = {
                    "name": row.get("evidence_name") or "",
                    "type": row.get("evidence_type") or "",
                    "comment": row.get("comment") or "",
                }
                if row.get("timestamp"):
                    evidence_data["timestamp"] = row["timestamp"]
                raw_input = row.get("raw_value")
                raw_value = None if raw_input in (None, "") else raw_input
                value_data = dict(
                    metric_id=metric_id,
                    raw_value=raw_value,
                    status=status,
                    applicable=applicable,
                    source=row.get("source") or "Импорт",
                    evidence=Evidence(**evidence_data),
                )
                if row.get("timestamp"):
                    value_data["timestamp"] = row["timestamp"]
                value = MetricValue(**value_data)
                values.append(self.validate_value(value))
            except Exception as exc:
                errors.append({"row": index, "metric_id": metric_id, "message": str(exc)})
        return {"values": values, "recognized": len(values), "unknown": unknown, "errors": errors}
