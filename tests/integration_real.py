"""Manual integration test with real media. Not collected by pytest.

    python tests/integration_real.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

TMP = tempfile.mkdtemp(prefix="fcm-integration-")
os.environ.update(
    DATA_DIR=TMP,
    DOWNLOAD_DIR=os.path.join(TMP, "downloads"),
    DB_PATH=os.path.join(TMP, "jobs.db"),
    CLIENT_API_KEY="integration-key",
    ALLOWED_HOSTS="archive.org,*.archive.org,youtube.com,www.youtube.com,youtu.be",
    MAX_FILESIZE_MB="150",
    JOB_TTL_MINUTES="30",
)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402

URLS = {
    "archive_org": "https://archive.org/details/BigBuckBunny_124",
    "youtube_cc": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
}


def run_case(client, label, url, quality, timeout=420):
    started = time.time()
    probe = client.post("/api/v1/probe", headers={"X-API-Key": "integration-key"}, json={"url": url})
    result = {"label": label, "probe_status": probe.status_code}
    if probe.status_code != 200:
        result["probe_error"] = probe.json()
        return result
    result["title"] = probe.json()["title"]
    result["qualities"] = probe.json()["qualities"]

    created = client.post(
        "/api/v1/jobs",
        headers={"X-API-Key": "integration-key"},
        json={"url": url, "quality": quality},
    )
    if created.status_code != 201:
        result["job_error"] = created.json()
        return result
    job_id = created.json()["job_id"]

    job = None
    while time.time() - started < timeout:
        job = client.get(f"/api/v1/jobs/{job_id}", headers={"X-API-Key": "integration-key"}).json()
        if job["status"] in ("COMPLETED", "FAILED", "EXPIRED"):
            break
        time.sleep(1)
    result["status"] = job["status"]
    result["elapsed_seconds"] = round(time.time() - started, 1)
    if job["status"] != "COMPLETED":
        result["error"] = job.get("error")
        return result

    download = client.get(f"/api/v1/jobs/{job_id}/download?key=integration-key")
    result["download_status"] = download.status_code
    result["file_size"] = len(download.content)
    result["content_type"] = download.headers.get("content-type")
    result["actual_quality"] = job.get("actual_quality")
    if download.status_code != 200:
        result["download_error"] = download.text[:300]
        return result

    path = os.path.join(TMP, f"{label}.mp4")
    with open(path, "wb") as handle:
        handle.write(download.content)
    result["file_exists"] = os.path.isfile(path)
    result["not_empty"] = len(download.content) > 0
    result["ftyp_magic"] = download.content[4:8] == b"ftyp"

    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        output = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,codec_name", "-of", "json", path],
            capture_output=True, text=True, timeout=60,
        )
        result["ffprobe"] = json.loads(output.stdout or "{}")
    return result


def main():
    results = []
    with TestClient(app) as client:
        results.append(run_case(client, "archive_org", URLS["archive_org"], "360p"))
        results.append(run_case(client, "youtube_cc", URLS["youtube_cc"], "360p"))
    print(json.dumps(results, indent=2))
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
