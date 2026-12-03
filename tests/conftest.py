import os
import tempfile
from pathlib import Path

_TEST_DATA = Path(tempfile.mkdtemp(prefix="aerosim_tests_"))
os.environ["AEROSIM_DATA_DIR"] = str(_TEST_DATA)

import pytest
from fastapi.testclient import TestClient
from app.data_seed import init_database, default_aircraft
from app.main import app

@pytest.fixture(scope="session", autouse=True)
def database():
    init_database()
    yield

@pytest.fixture()
def aircraft():
    return default_aircraft()[0]

@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client