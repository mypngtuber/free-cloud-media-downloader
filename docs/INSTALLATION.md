# Installation (local)

## Requirements

- Python 3.12+ (3.14 works; 3.12 is used in Docker/CI)
- FFmpeg + ffprobe on `PATH`
- Optional: Deno (improves some YouTube extraction)
- ~500 MB free disk for small test media

Windows, Linux, and macOS are supported.

## Run

```bash
git clone https://github.com/mypngtuber/free-cloud-media-downloader.git
cd free-cloud-media-downloader

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r backend/requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The API docs are at
<http://127.0.0.1:8000/docs> and health is at
<http://127.0.0.1:8000/api/v1/health>.

The default client key is `public-demo-key`. Override it with `CLIENT_API_KEY`.

## Configuration

Copy `.env.example` to `.env` if you use Docker Compose, or export variables directly. Never
commit `.env`.

Useful variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `MAX_FILESIZE_MB` | 200 | Per-file cap |
| `MAX_CONCURRENT_JOBS` | 2 | Worker threads |
| `JOB_TTL_MINUTES` | 60 | Temp file lifetime |
| `ALLOWED_HOSTS` | see config | Authorized source allowlist |
| `CORS_ORIGINS` | `*` | Restrict to your frontend origin |
| `FFMPEG_LOCATION` | auto | Explicit FFmpeg path |

## Test

```bash
pip install -r backend/requirements-dev.txt
pytest
node --check frontend/app.js
```

`pytest` uses a mocked download engine, so it is fast and offline.

Real-media integration (network required; ~1–2 minutes, ~90 MB):

```bash
python tests/integration_real.py
```

It downloads a Creative Commons video from Archive.org and one from YouTube, then verifies the
file magic and resolution with `ffprobe`. On a data-center IP the YouTube case may return
`YOUTUBE_ACCESS_BLOCKED`; that is a real result, not a test failure of the engine.

## CLI worker

```bash
python -m backend.workers.runner \
  "https://archive.org/details/BigBuckBunny_124" \
  --quality 360p --out ./out
```

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Open <http://127.0.0.1:8000/>. The image includes FFmpeg and attempts to install Deno.

## Common installation problems

- `ffmpeg: null` in health → install FFmpeg or set `FFMPEG_LOCATION`.
- `ModuleNotFoundError: backend` → run from the repository root, not from `backend/`.
- Port 8000 in use → add `--port 8001`.
- Windows execution policy blocks activation → use `.venv\Scripts\python.exe -m uvicorn ...`.
