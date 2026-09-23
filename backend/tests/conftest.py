import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.import_service import ImportService
from app.services.profile_service import ProfileService


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def profile_service():
    return ProfileService(ROOT / "backend" / "app" / "config" / "profiles")


@pytest.fixture
def profile(profile_service):
    return profile_service.load("gas_transport")


@pytest.fixture
def definitions(profile_service):
    return profile_service.definitions("gas_transport")


@pytest.fixture
def fstec_profile(profile_service):
    return profile_service.load("fstec_2025")


@pytest.fixture
def fstec_definitions(profile_service):
    return profile_service.definitions("fstec_2025")


def load_snapshot(name, definitions, prefix=""):
    content = (ROOT / "datasets" / "gas_station" / f"{prefix}snapshot_{name}.csv").read_text(encoding="utf-8")
    parsed = ImportService(definitions).parse_csv(content)
    assert not parsed["errors"]
    assert not parsed["unknown"]
    return {item.metric_id: item for item in parsed["values"]}


@pytest.fixture
def t0(definitions):
    return load_snapshot("t0", definitions)


@pytest.fixture
def t1(definitions):
    return load_snapshot("t1", definitions)


@pytest.fixture
def t2(definitions):
    return load_snapshot("t2", definitions)


@pytest.fixture
def fstec_t0(fstec_definitions):
    return load_snapshot("t0", fstec_definitions, "fstec_")


@pytest.fixture
def fstec_t1(fstec_definitions):
    return load_snapshot("t1", fstec_definitions, "fstec_")


@pytest.fixture
def fstec_t2(fstec_definitions):
    return load_snapshot("t2", fstec_definitions, "fstec_")
