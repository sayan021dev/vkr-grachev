import pytest

from app.assessment.coverage import calculate_coverage
from app.assessment.extended_engine import ExtendedAssessmentEngine
from app.assessment.fstec_engine import FstecAssessmentEngine, fstec_status_label
from app.assessment.normalization import normalize
from app.domain.models import MetricStatus, MetricValue
from app.services.import_service import ImportService


def metric(definitions, metric_id):
    return next(item for item in definitions if item.metric_id == metric_id)


def test_normalization_higher_and_lower(definitions):
    patching = metric(definitions, "r3_patching")
    vulns = metric(definitions, "r3_critical_vulnerabilities")
    assert normalize(patching, MetricValue(metric_id=patching.metric_id, raw_value=55, status="observed")) == 0.55
    assert normalize(vulns, MetricValue(metric_id=vulns.metric_id, raw_value=5, status="observed")) == 0.75


def test_block_and_total_calculation(profile, definitions, t0):
    result = ExtendedAssessmentEngine().assess(1, profile, definitions, t0)
    assert len(result.blocks) == 4
    assert all(block.score is not None and 0 <= block.score <= 1 for block in result.blocks)
    expected = sum(profile["block_weights"][b.block] * b.score for b in result.blocks)
    assert result.score == round(expected, 6)


def test_full_coverage(profile, definitions, t0):
    assert calculate_coverage(definitions, t0, profile["block_weights"]) == 1.0
    assert ExtendedAssessmentEngine().assess(1, profile, definitions, t0).coverage == 1.0


def test_global_coverage_respects_block_weights(profile, definitions, t2):
    # Missing a metric in R3 must reduce global coverage by R3_weight * local_weight.
    target = metric(definitions, "r3_patching")
    t2[target.metric_id] = MetricValue(metric_id=target.metric_id, status=MetricStatus.missing)
    coverage = calculate_coverage(definitions, t2, profile["block_weights"])
    assert coverage == pytest.approx(1 - 0.35 * target.weight, abs=1e-6)


def test_missing_is_not_zero_in_extended(profile, definitions, t2):
    baseline = ExtendedAssessmentEngine().assess(1, profile, definitions, t2)
    t2["r2_mfa"] = MetricValue(metric_id="r2_mfa", status=MetricStatus.missing)
    missing = ExtendedAssessmentEngine().assess(1, profile, definitions, t2)
    assert missing.coverage < baseline.coverage
    r2_without_mfa = next(block for block in missing.blocks if block.block == "R2")
    assert r2_without_mfa.score > 0.8


def test_not_applicable_excluded_from_extended_denominator(profile, definitions, t0):
    t0["r3_engineering_workstations"] = MetricValue(
        metric_id="r3_engineering_workstations", status="not_applicable", applicable=False
    )
    result = ExtendedAssessmentEngine().assess(1, profile, definitions, t0)
    r3 = next(block for block in result.blocks if block.block == "R3")
    assert r3.applicable_count == 8
    assert r3.coverage == 1.0


def test_recommendations_rank_by_deficit(profile, definitions, t0):
    result = ExtendedAssessmentEngine().assess(1, profile, definitions, t0)
    assert result.recommendations
    impacts = [item.impact for item in result.recommendations]
    assert impacts == sorted(impacts, reverse=True)
    assert result.recommendations[0].measure
    assert result.recommendations[0].framework_reference


def test_experiment_t1_less_t0_less_t2(profile, definitions, t0, t1, t2):
    engine = ExtendedAssessmentEngine()
    scores = [engine.assess(1, profile, definitions, values).score for values in (t0, t1, t2)]
    assert scores[1] < scores[0] < scores[2]


def test_fstec_uses_16_official_indicators_and_fixed_credits(
    fstec_profile, fstec_definitions, fstec_t0, fstec_t1, fstec_t2
):
    assert len(fstec_definitions) == 16
    engine = FstecAssessmentEngine()
    t0 = engine.assess(1, fstec_profile, fstec_definitions, fstec_t0)
    t1 = engine.assess(1, fstec_profile, fstec_definitions, fstec_t1)
    t2 = engine.assess(1, fstec_profile, fstec_definitions, fstec_t2)
    assert t1.score < t0.score < t2.score
    assert t0.score == pytest.approx(0.8375, abs=1e-6)
    assert t2.score == 1.0
    assert t0.status_label == "Низкий (оранжевый)"
    assert t2.status_label == "Минимальный базовый (зелёный)"


def test_fstec_missing_evidence_is_zero_credit(fstec_profile, fstec_definitions, fstec_t2):
    fstec_t2["fstec_k13"] = MetricValue(metric_id="fstec_k13", status=MetricStatus.missing)
    result = FstecAssessmentEngine().assess(1, fstec_profile, fstec_definitions, fstec_t2)
    assert result.score == pytest.approx(0.97, abs=1e-6)
    assert result.coverage < 1.0
    assert result.status_label == "Низкий (оранжевый)"


def test_fstec_status_boundaries():
    assert fstec_status_label(1.0) == "Минимальный базовый (зелёный)"
    assert fstec_status_label(0.9) == "Низкий (оранжевый)"
    assert fstec_status_label(0.75) == "Критический (красный)"


def test_import_rejects_observed_without_value(definitions):
    importer = ImportService(definitions)
    parsed = importer.parse_csv("metric_id,raw_value,status\nr2_mfa,,observed\n")
    assert parsed["recognized"] == 0
    assert parsed["errors"]


def test_import_rejects_out_of_range_value(definitions):
    importer = ImportService(definitions)
    parsed = importer.parse_csv("metric_id,raw_value,status\nr2_mfa,140,observed\n")
    assert parsed["recognized"] == 0
    assert "between" in parsed["errors"][0]["message"]


def test_fstec_import_rejects_generic_not_applicable(fstec_definitions):
    importer = ImportService(fstec_definitions, allow_not_applicable=False)
    parsed = importer.parse_csv("metric_id,raw_value,status\nfstec_k13,,not_applicable\n")
    assert parsed["recognized"] == 0
    assert parsed["errors"]
    assert "not_applicable" in parsed["errors"][0]["message"]
