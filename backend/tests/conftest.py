import os
import tempfile
from io import BytesIO
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="heritage-test-")
os.environ["STORAGE_DIR"] = _tmp
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp) / 'test.db'}"
os.environ["AI_PROVIDER"] = "mock"
os.environ["ENVIRONMENT"] = "testing"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "test-password"
os.environ["SEED_ON_STARTUP"] = "true"

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_headers(client):
    r = client.post("/api/v1/auth/login", data={"username": "admin", "password": "test-password"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_image_bytes(size=(320, 240), fmt="PNG", crack=True) -> bytes:
    rng = np.random.default_rng(1)
    arr = (np.full((*size[::-1], 3), 170) + rng.integers(-8, 8, (*size[::-1], 3))).clip(0, 255).astype("uint8")
    if crack:
        for i in range(size[1] // 2):
            arr[i + 20, 60 + i // 3] = (20, 20, 20)
    buf = BytesIO()
    Image.fromarray(arr).save(buf, format=fmt)
    return buf.getvalue()
