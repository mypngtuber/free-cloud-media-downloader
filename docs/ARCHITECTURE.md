# Architecture

## Goal

Download publicly accessible, legally authorized media on a **remote free server**, never on the
visitor's computer, and expose the result through a public website and a small HTTP API.

## Deployed shape

```
┌──────────────────────────────┐
│ GitHub Pages                 │
│ frontend/ (HTML + CSS + JS)  │  static, free, HTTPS, CDN
└──────────────┬───────────────┘
               │ HTTPS + X-API-Key
               ▼
┌──────────────────────────────┐
│ FastAPI on a free web tier   │
│  • URL validation / SSRF     │
│  • rate limiting             │
│  • job store (SQLite)        │
│  • bounded worker pool       │
│  • temp file serving         │
│  • automatic cleanup         │
└──────────────┬───────────────┘
               │ in-process worker thread
               ▼
┌──────────────────────────────┐
│ yt-dlp + FFmpeg (+ Deno)     │
│  probe → select → download   │
│  → merge → verify → serve    │
└──────────────┬───────────────┘
               │ HTTPS
               ▼
┌──────────────────────────────┐
│ Authorized media host        │
│ (YouTube, Archive.org, …)    │
└──────────────────────────────┘
```

The backend also serves `frontend/` at `/`, so a single Docker container is a complete
deployment. GitHub Pages is used for the public zero-cost static URL.

## Components

| Path | Responsibility |
| --- | --- |
| `frontend/` | Dark, responsive EN/AR (RTL) UI. No framework, no build step. |
| `backend/main.py` | FastAPI app, CORS, lifespan, cleanup thread, static mount. |
| `backend/api/routes.py` | HTTP endpoints, auth, rate-limit dependencies, probe cache. |
| `backend/services/security.py` | URL parsing, host allowlist, private-IP/SSRF guard, limiters. |
| `backend/services/downloader.py` | yt-dlp probe/summarize/download, error mapping, file verification. |
| `backend/services/jobs.py` | Job lifecycle, bounded thread pool, expiry, cleanup. |
| `backend/models/db.py` | SQLite schema and thread-safe access. |
| `backend/storage/local.py` | Ephemeral temp storage and free-space guard. |
| `backend/workers/runner.py` | One-shot CLI worker for any host or manual testing. |
| `tests/` | Unit/API tests (mocked engine) and a real-media integration script. |

## Job state machine

```
QUEUED → PROCESSING → DOWNLOADING → MERGING → COMPLETED
   │          │             │           │
   └──────────┴─────────────┴───────────┴──→ FAILED
                                             │
COMPLETED ──(TTL)──→ EXPIRED ──(retention)──→ deleted
```

`UPLOADING` is reserved for hosts that copy the result to object storage. The reference
deployment serves the file directly from local temp storage, so it is not entered.

## Why a thread pool instead of a separate queue service

A free tier gives one small container and no managed queue. A `ThreadPoolExecutor` with
`MAX_CONCURRENT_JOBS` (default 2) provides backpressure without Redis, Celery, or a paid
worker. Jobs are persisted in SQLite so status survives requests (but not a container restart;
see limitations).

For heavier workloads, replace `backend/services/jobs.py` with a dispatcher that starts
GitHub Actions or a container job, and store output in R2 or GitHub Releases. The API contract
does not change.

## Security model

- **Allowlist first.** Only hosts in `ALLOWED_HOSTS` are accepted (wildcards allowed).
- **SSRF guard.** HTTP(S) only, no credentials in URLs, resolve the hostname and reject
  private/loopback/link-local/reserved/multicast addresses.
- **No shell.** yt-dlp is called through its Python API, never `os.system`.
- **Bounded resources.** URL length, concurrent jobs, max file size, max duration, job TTL,
  request rate, and free-disk reserve.
- **Temp-file isolation.** Output lives in `DOWNLOAD_DIR/<job_id>/`; the download endpoint
  resolves and verifies the path is inside `DOWNLOAD_DIR`.
- **API key.** A publishable client key gates endpoints and enables abuse tracking. It is not
  a secret; an optional private `ADMIN_API_KEY` also works.
- **No credentials in the browser.** The frontend only contains the publishable client key.

The SSRF check cannot fully defeat DNS rebinding because yt-dlp resolves the hostname again.
The strict allowlist is the primary control; keep it narrow.

## Storage and cleanup

Files are written to the container's ephemeral disk, served from there, and deleted after
`JOB_TTL_MINUTES` (default 60). A daemon thread runs `cleanup_once()` every minute. Rows older
than `JOB_RETENTION_HOURS` are removed. If free space falls below
`MAX_FILESIZE_MB + 50`, new jobs are rejected with `STORAGE_FULL`.

## Honest failure reporting

`YOUTUBE_ACCESS_BLOCKED` is returned when yt-dlp reports bot/age verification. The application
does not retry the same blocked request in a loop, does not rotate proxies, and never marks a
failed download as completed. Media that the host refuses to serve is not fetched.
