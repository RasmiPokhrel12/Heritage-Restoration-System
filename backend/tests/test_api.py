import time

from .conftest import make_image_bytes

API = "/api/v1"


def test_health_and_ai_status(client):
    assert client.get(f"{API}/health").json()["status"] == "ok"
    st = client.get(f"{API}/ai/status").json()
    assert st["is_demo"] is True and set(st["components"]) == {"damage_detector", "restorer", "enhancer", "recognizer"}
    assert st["ready"] is False


def test_seeded_sites_and_artifacts(client):
    sites = client.get(f"{API}/sites").json()
    assert len(sites) >= 5
    detail = client.get(f"{API}/sites/{sites[0]['site_id']}").json()
    assert detail["artifacts"] and detail["tours"]
    assert client.get(f"{API}/sites/999999").status_code == 404
    assert client.get(f"{API}/artifacts", params={"q": "Nyatapola"}).json()[0]["class_label"] == "nyatapola_temple"


def _wait(client, job_id, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        job = client.get(f"{API}/restorations/{job_id}").json()
        if job["status"] in ("done", "failed"):
            return job
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def test_full_restoration_pipeline(client):
    r = client.post(f"{API}/restorations", files={"file": ("t.png", make_image_bytes(), "image/png")})
    assert r.status_code == 202
    job = _wait(client, r.json()["job_id"])
    assert job["status"] == "done", job
    assert job["is_demo"] is True
    assert job["restored_url"].startswith("/media/restored/") and job["mask_url"]
    assert job["enhanced_url"].startswith("/media/enhanced/")
    assert job["enhanced_url"] != job["restored_url"]
    assert job["recognition"]["label"] and 0 <= job["recognition"]["confidence"] <= 1
    assert job["artifact"] and job["artifact"]["class_label"] == job["recognition"]["label"]
    assert job["artifact"]["category"] == "Monument"
    assert client.get(job["restored_url"]).status_code == 200
    assert client.get(job["enhanced_url"]).status_code == 200
    assert job["tours"] and job["tours"][0]["site_id"] == job["site"]["site_id"]


def test_tours_are_not_available_for_artifact_only_sites(client, admin_headers):
    site = client.post(
        f"{API}/admin/sites",
        json={"name": "Artifact-only collection"},
        headers=admin_headers,
    )
    site_id = site.json()["site_id"]
    artifact = client.post(
        f"{API}/admin/artifacts",
        json={"name": "Historic object", "site_id": site_id, "category": "Artifact"},
        headers=admin_headers,
    )
    assert artifact.status_code == 201
    tour = client.post(
        f"{API}/admin/tours",
        json={"site_id": site_id, "title": "Should not publish"},
        headers=admin_headers,
    )
    assert tour.status_code == 422
    assert client.get(f"{API}/sites/{site_id}").json()["tours"] == []


def test_upload_validation(client):
    bad_type = client.post(f"{API}/restorations", files={"file": ("a.txt", b"hello", "text/plain")})
    assert bad_type.status_code == 415
    fake = client.post(f"{API}/restorations", files={"file": ("a.png", b"not an image", "image/png")})
    assert fake.status_code == 422


def test_shared_restoration_shows_in_tour(client):
    r = client.post(f"{API}/restorations", data={"share_to_tour": "true"},
                    files={"file": ("t.png", make_image_bytes(crack=False), "image/png")})
    job = _wait(client, r.json()["job_id"])
    tours = client.get(f"{API}/tours").json()
    tour = next(t for t in tours if t["site_id"] == job["site"]["site_id"])
    exhibits = client.get(f"{API}/tours/{tour['tour_id']}").json()["exhibits"]
    assert any(e["source"] == "restoration" for e in exhibits)


def test_feedback_validation(client):
    assert client.post(f"{API}/feedback", json={"rating": 5, "message": "Great tool"}).status_code == 201
    assert client.post(f"{API}/feedback", json={"rating": 9, "message": "Great tool"}).status_code == 422


def test_admin_requires_login(client, admin_headers):
    assert client.get(f"{API}/admin/stats").status_code == 401
    assert client.post(f"{API}/auth/login", data={"username": "admin", "password": "wrong"}).status_code == 401
    assert client.get(f"{API}/admin/stats", headers=admin_headers).json()["sites"] >= 5


def test_admin_site_and_artifact_crud(client, admin_headers):
    site = client.post(f"{API}/admin/sites", json={"name": "Test Site", "location": "Pokhara"}, headers=admin_headers)
    assert site.status_code == 201
    sid = site.json()["site_id"]
    assert client.put(f"{API}/admin/sites/{sid}", json={"name": "Test Site 2"}, headers=admin_headers).json()["name"] == "Test Site 2"

    bad = client.post(f"{API}/admin/artifacts", json={"name": "X", "class_label": "not_a_class"}, headers=admin_headers)
    assert bad.status_code == 422
    dup = client.post(f"{API}/admin/artifacts", json={"name": "X", "class_label": "nyatapola_temple"}, headers=admin_headers)
    assert dup.status_code == 409
    ok = client.post(f"{API}/admin/artifacts", json={"name": "Plain", "site_id": sid}, headers=admin_headers)
    assert ok.status_code == 201
    assert client.delete(f"{API}/admin/sites/{sid}", headers=admin_headers).status_code == 204


def test_admin_upload_and_tour(client, admin_headers):
    up = client.post(f"{API}/admin/uploads", files={"file": ("x.png", make_image_bytes(), "image/png")}, headers=admin_headers)
    path = up.json()["path"]
    sites = client.get(f"{API}/sites").json()
    sid = next(
        site["site_id"] for site in sites
        if client.get(f"{API}/sites/{site['site_id']}").json()["tours"]
    )
    t = client.post(f"{API}/admin/tours", headers=admin_headers,
                    json={"site_id": sid, "title": "New tour", "exhibits": [{"title": "A", "image_path": path}]})
    assert t.status_code == 201 and t.json()["exhibits"][0]["image_url"] == f"/media/{path}"
