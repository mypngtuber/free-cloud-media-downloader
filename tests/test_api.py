import time

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.main import app
from backend.models import db
from backend.services import downloader, security

KEY = {"X-API-Key": "test-key"}


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_state():
    db.execute("DELETE FROM jobs")
    security.job_limiter._hits.clear()
    security.request_limiter._hits.clear()
    yield


def fake_probe(url):
    return {
        "title": "Test media",
        "duration": 42,
        "thumbnail": "https://example.com/thumb.jpg",
        "extractor_key": "Test",
        "webpage_url": url,
        "formats": [
            {
                "format_id": "18",
                "ext": "mp4",
                "height": 360,
                "width": 640,
                "fps": 30,
                "vcodec": "avc1",
                "acodec": "mp4a",
                "filesize": 1024,
                "tbr": 500,
                "protocol": "https",
                "label": "360p · mp4",
            }
        ],
        "is_live": False,
    }


def install_fake_downloader(monkeypatch):
    def fake_summary(info):
        return {
            "url": info["webpage_url"],
            "title": info["title"],
            "duration": info["duration"],
            "thumbnail": info["thumbnail"],
            "extractor": info["extractor_key"],
            "webpage_url": info["webpage_url"],
            "qualities": ["best", "360p", "audio"],
            "formats": info["formats"],
        }

    def fake_download(url, quality, job_dir, on_progress, on_phase):
        job_dir.mkdir(parents=True, exist_ok=True)
        path = job_dir / "test media [abc].mp4"
        path.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 2048)
        on_progress(50, 12345, 1, 1024, 2048)
        on_progress(100, None, 0, 2048, 2048)
        on_phase("MERGING")
        return {
            "title": "Test media",
            "path": path,
            "filesize": path.stat().st_size,
            "ext": "mp4",
            "duration": 42,
            "thumbnail": "https://example.com/thumb.jpg",
            "actual_quality": "360p",
            "width": 640,
            "height": 360,
        }

    monkeypatch.setattr(downloader, "probe", fake_probe)
    monkeypatch.setattr(downloader, "summarize", fake_summary)
    monkeypatch.setattr(downloader, "download", fake_download)


def wait_for(client, job_id, statuses=("COMPLETED", "FAILED", "EXPIRED"), timeout=10.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        response = client.get(f"/api/v1/jobs/{job_id}", headers=KEY)
        assert response.status_code == 200, response.text
        last = response.json()
        if last["status"] in statuses:
            return last
        time.sleep(0.05)
    raise AssertionError(f"job did not finish, last={last}")


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["yt_dlp"]


def test_auth_required(client):
    assert client.post("/api/v1/probe", json={"url": "https://example.com/a.mp4"}).status_code == 401
    assert client.get("/api/v1/jobs").status_code == 401
    assert client.get("/api/v1/jobs", headers={"X-API-Key": "wrong"}).status_code == 401


def test_invalid_and_disallowed_urls(client):
    bad_scheme = client.post("/api/v1/probe", headers=KEY, json={"url": "ftp://example.com/a.mp4"})
    assert bad_scheme.status_code == 400
    assert bad_scheme.json()["detail"]["code"] == "INVALID_URL"

    not_allowed = client.post("/api/v1/probe", headers=KEY, json={"url": "https://evil.example.net/a.mp4"})
    assert not_allowed.status_code == 400
    assert not_allowed.json()["detail"]["code"] == "HOST_NOT_ALLOWED"


def test_ssrf_private_address_blocked(client, monkeypatch):
    monkeypatch.setattr(config, "ENABLE_SSRF_GUARD", True)
    monkeypatch.setattr(
        security.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(2, 1, 6, "", ("127.0.0.1", 443))],
    )
    response = client.post("/api/v1/probe", headers=KEY, json={"url": "https://example.com/a.mp4"})
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PRIVATE_ADDRESS_BLOCKED"


def test_probe(client, monkeypatch):
    install_fake_downloader(monkeypatch)
    response = client.post("/api/v1/probe", headers=KEY, json={"url": "https://example.com/video"})
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Test media"
    assert body["qualities"] == ["best", "360p", "audio"]
    assert body["formats"][0]["label"] == "360p · mp4"


def test_job_lifecycle(client, monkeypatch):
    install_fake_downloader(monkeypatch)

    created = client.post(
        "/api/v1/jobs",
        headers=KEY,
        json={"url": "https://example.com/video", "quality": "360p"},
    )
    assert created.status_code == 201, created.text
    job = created.json()
    assert job["status"] in ("QUEUED", "PROCESSING", "DOWNLOADING", "COMPLETED")
    assert job["job_id"]

    job = wait_for(client, job["job_id"])
    assert job["status"] == "COMPLETED"
    assert job["file_size"] > 0
    assert job["actual_quality"] == "360p"
    assert job["download_url"].endswith("/download")
    assert job["title"] == "Test media"

    info = client.get(f"/api/v1/jobs/{job['job_id']}/info", headers=KEY)
    assert info.status_code == 200
    assert info.json()["title"] == "Test media"

    formats = client.get(f"/api/v1/jobs/{job['job_id']}/formats", headers=KEY)
    assert formats.status_code == 200
    assert "360p" in formats.json()["qualities"]

    download = client.get(f"/api/v1/jobs/{job['job_id']}/download?key=test-key")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("video/mp4")
    assert download.content[:8] == b"\x00\x00\x00\x18ftyp"

    listing = client.get("/api/v1/jobs?limit=5", headers=KEY)
    assert listing.status_code == 200
    assert any(item["job_id"] == job["job_id"] for item in listing.json()["jobs"])

    deleted = client.delete(f"/api/v1/jobs/{job['job_id']}", headers=KEY)
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/jobs/{job['job_id']}", headers=KEY).status_code == 404


def test_expired_download(client, monkeypatch):
    install_fake_downloader(monkeypatch)
    created = client.post(
        "/api/v1/jobs", headers=KEY, json={"url": "https://example.com/video", "quality": "best"}
    ).json()
    job = wait_for(client, created["job_id"])
    assert job["status"] == "COMPLETED"
    db.execute("UPDATE jobs SET expires_at = '2000-01-01T00:00:00+00:00' WHERE id = ?", (job["job_id"],))
    response = client.get(f"/api/v1/jobs/{job['job_id']}/download?key=test-key")
    assert response.status_code == 410
    assert response.json()["detail"]["code"] == "EXPIRED"


def test_rate_limit(client, monkeypatch):
    install_fake_downloader(monkeypatch)
    security.job_limiter.limit = 2
    for _ in range(2):
        assert client.post(
            "/api/v1/jobs", headers=KEY, json={"url": "https://example.com/v", "quality": "best"}
        ).status_code == 201
    limited = client.post(
        "/api/v1/jobs", headers=KEY, json={"url": "https://example.com/v", "quality": "best"}
    )
    assert limited.status_code == 429
    assert limited.json()["detail"]["code"] == "RATE_LIMITED"


def test_validation_error(client):
    response = client.post("/api/v1/jobs", headers=KEY, json={"url": "https://example.com/v", "quality": "8k"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


def test_summarize_keeps_codec_less_formats(monkeypatch):
    # Archive.org exposes real files with height/size but no codec names.
    monkeypatch.setattr(config, "MAX_FILESIZE_MB", 100)
    info = {
        "title": "Big Buck Bunny",
        "duration": 596.46,
        "webpage_url": "https://archive.org/details/BigBuckBunny_124",
        "formats": [
            {"format_id": "0", "ext": "ogv", "height": 300, "width": 533, "vcodec": None, "acodec": None,
             "filesize": 46935223, "protocol": "https"},
            {"format_id": "1", "ext": "mp4", "height": 360, "width": 640, "vcodec": None, "acodec": None,
             "filesize": 61878609, "protocol": "https"},
            {"format_id": "2", "ext": "avi", "height": 720, "width": 1280, "vcodec": None, "acodec": None,
             "filesize": 332243668, "protocol": "https"},
        ],
    }
    summary = downloader.summarize(info)
    assert [f["height"] for f in summary["formats"]] == [720, 360, 300]
    assert "best" not in summary["qualities"]  # the 317 MB AVI exceeds the cap
    assert "360p" in summary["qualities"]
    assert "720p" not in summary["qualities"]


def test_missing_output_maps_to_file_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILESIZE_MB", 100)
    with pytest.raises(downloader.DownloadError) as exc:
        downloader._pick_output_file(tmp_path, {"filesize": 200 * 1024 * 1024})
    assert exc.value.code == "FILE_TOO_LARGE"

    with pytest.raises(downloader.DownloadError) as exc:
        downloader._pick_output_file(tmp_path, {"filesize": 50 * 1024 * 1024})
    assert exc.value.code == "DOWNLOAD_FAILED"
