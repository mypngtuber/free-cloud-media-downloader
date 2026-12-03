"""Smoke-test a deployed API. Standard library only.

    python tests/smoke_public.py --api https://YOUR-SERVICE.onrender.com
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

KEY = "public-demo-key"
MEDIA = "https://archive.org/details/BigBuckBunny_124"


def call(method, url, key=KEY, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("X-API-Key", key)
    if data:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--full", action="store_true", help="also download the file")
    args = parser.parse_args()
    api = args.api.rstrip("/")

    status, _, body = call("GET", f"{api}/api/v1/health")
    print("health", status, body.decode()[:300])

    status, _, body = call("POST", f"{api}/api/v1/probe", body={"url": MEDIA})
    print("probe", status, body.decode()[:300])
    if status != 200:
        return 1

    status, _, body = call(
        "POST", f"{api}/api/v1/jobs", body={"url": MEDIA, "quality": "360p"}
    )
    print("create", status, body.decode()[:300])
    if status != 201:
        return 1
    job_id = json.loads(body)["job_id"]

    deadline = time.time() + 600
    while time.time() < deadline:
        status, _, body = call("GET", f"{api}/api/v1/jobs/{job_id}")
        job = json.loads(body)
        print("job", job["status"], job.get("progress"), job.get("error"))
        if job["status"] in ("COMPLETED", "FAILED", "EXPIRED"):
            break
        time.sleep(3)

    if job["status"] != "COMPLETED":
        return 1

    if args.full:
        status, headers, content = call("GET", f"{api}/api/v1/jobs/{job_id}/download?key={KEY}")
        print("download", status, headers.get("Content-Type"), len(content), "bytes")
        return 0 if status == 200 and len(content) > 0 else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
