# Free Cloud Media Downloader

A **$0.00/month** cloud media downloader: static frontend on GitHub Pages, FastAPI backend on
Back4App's free Docker tier, and a real yt-dlp + FFmpeg worker. You paste an authorized public
URL, a remote server downloads and merges it, and you get a temporary download link. Nothing
runs on your computer or your internet connection.

> For publicly accessible, legally authorized media only. Respect copyright and each
> platform's terms of service.

## Status

| Piece | State |
| --- | --- |
| Frontend (EN + AR/RTL, dark, responsive) | Working |
| FastAPI API + job lifecycle | Working; 9/9 tests pass |
| yt-dlp + FFmpeg engine | Verified with real files |
| Zero-cost architecture | Working (no card, no trial, no paid resource) |
| GitHub Pages | Automated workflow |
| Public backend | Requires a free Back4App sign-in (no card, 2-minute setup) |

## Features

- URL input, platform detection, real metadata/thumbnail preview.
- Only formats the source actually offers; no invented qualities.
- Qualities: best, 1080p, 720p, 480p, 360p, audio (M4A).
- Real job progress from yt-dlp (percent, speed, ETA) — never simulated.
- Statuses: `QUEUED`, `PROCESSING`, `DOWNLOADING`, `MERGING`, `COMPLETED`, `FAILED`, `EXPIRED`.
- Temporary storage with automatic expiry and cleanup.
- English/Arabic UI with full RTL support.
- Stable element IDs and an API, documented for browser agents (Instinct).
- Allowlist, SSRF guard, API key, rate limits, size/duration caps, path checks.
- No secrets in the frontend, no `.env` in Git.

## Architecture

```
GitHub Pages (static UI)
        │  HTTPS + publishable key
        ▼
Back4App Free (FastAPI container)
  ├─ SQLite job store (ephemeral)
  ├─ bounded worker pool
  ├─ yt-dlp + FFmpeg (+ optional Deno)
  ├─ temp file storage + cleanup
  └─ streams the finished file
        │
        ▼
Authorized media host (YouTube, Archive.org, …)
```

Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the state machine, security model, and why
FFmpeg is not forced onto Cloudflare Workers.

## Why it is genuinely free

| Resource | Free tier |
| --- | --- |
| Frontend | GitHub Pages: 1 GB site, 100 GB/month soft bandwidth |
| Backend | Back4App Free: 0.25 CPU, 256 MB, 100 GB transfer/month |
| CI | GitHub Actions on a public repo |
| Database | SQLite on the container's ephemeral disk |
| Storage | Ephemeral disk, files deleted after 30–60 minutes |
| Domain | `*.github.io` / `*.back4.app` |

No credit card. No trial. No paid API. No paid proxy. Render is excluded because its free tier
now asks for card verification, and Hugging Face compute Spaces require a paid plan. Full
comparison in [docs/FREE_HOSTING.md](docs/FREE_HOSTING.md). The cost ledger is
[docs/COSTS.md](docs/COSTS.md).

## Quick start (local)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  ·  Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --port 8000
```

Open <http://127.0.0.1:8000/>. Health: `/api/v1/health`. OpenAPI: `/docs`.

```bash
pip install -r backend/requirements-dev.txt
pytest              # 9 tests, offline
python tests/integration_real.py   # real media, needs network
```

## Deploy

1. Push this repository to GitHub (public).
2. Settings → Pages → Source: **GitHub Actions**.
3. Deploy the backend on Back4App's free Docker tier (no card): connect the repo, select the
   **Free** plan, port 8000, and set the environment variables listed in
   [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
4. Set repository variables `API_BASE_URL` and `CLIENT_API_KEY`, then re-run the Pages workflow.

Full instructions: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Real test results

Run on a residential IP on 2026-12-03 (same engine that ships here):

| Source | Result | File | Verified |
| --- | --- | --- | --- |
| Archive.org (Big Buck Bunny, CC) | `COMPLETED` in 49.8 s | 61,878,609 bytes | `ftyp` MP4 magic; H.264 640×360 via ffprobe |
| YouTube (Blender, CC-BY), residential IP | `COMPLETED` in 20.6 s | 25,581,751 bytes | `ftyp` MP4 magic; AV1 640×360 via ffprobe |
| YouTube, cloud IP (GitHub Actions, Azure) | `YOUTUBE_ACCESS_BLOCKED` | — | two runners (`52.173.219.195`, `68.220.155.128`): metadata and download both exit 1, “Sign in to confirm you're not a bot” |
| Archive.org, same cloud IP | `COMPLETED` | 59 MB | authorized media still works from the data center |
| Browser E2E (headless Chrome) | `COMPLETED` | link visible | preview → 360p → job → download; Arabic/RTL verified |
| API suite | 9 passed | — | auth, validation, SSRF, job lifecycle, expiry, rate limit, delete |

## YouTube: the honest part

YouTube sometimes answers a cloud IP with **“Sign in to confirm you're not a bot.”** The
original failure came from an AWS data-center IP. This project does not rotate proxies, reuse
cookies, or bypass CAPTCHA. When the source refuses the server, the job fails with
`YOUTUBE_ACCESS_BLOCKED` and the UI says so.

The downloader itself is proven: a Creative Commons YouTube video downloaded and merged
successfully from a residential IP. Whether YouTube accepts the deployed cloud IP is a
source-side decision and can change. On **2026-12-03**, a GitHub Actions runner on Azure
(`52.173.219.195`) received “Sign in to confirm you're not a bot” for both metadata and the
download, while Archive.org downloaded successfully on the same runner. That reproduces the
original data-center failure. A second runner (`68.220.155.128`) behaved the same way. Test any
new IP with `.github/workflows/cloud-diagnose.yml`; do not assume another provider fixes it.

Archive.org, Blender, Wikimedia, and direct files on allowlisted hosts are the reliable
authorized sources for a cloud IP.

## API in one minute

```bash
API=https://YOUR-APP.back4.app
curl -X POST "$API/api/v1/jobs" \
  -H "X-API-Key: public-demo-key" -H "Content-Type: application/json" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124","quality":"360p"}'

curl "$API/api/v1/jobs/JOB_ID" -H "X-API-Key: public-demo-key"
curl -L "$API/api/v1/jobs/JOB_ID/download?key=public-demo-key" -o media.mp4
```

Endpoints, errors, and limits: [docs/API.md](docs/API.md).
Agent flow and selectors: [docs/INSTINCT_INTEGRATION.md](docs/INSTINCT_INTEGRATION.md).

## Project layout

```
frontend/            HTML + CSS + vanilla JS (EN/AR, RTL)
backend/             FastAPI app, services, SQLite, storage, CLI worker
tests/               pytest suite + real-media integration script
.github/workflows/   CI, Pages deployment, cloud-IP diagnostic
docs/                architecture, hosting, API, deployment, agent guide, costs
Dockerfile           single-container deployment (FFmpeg + optional Deno)
```

## Limitations

- 256 MB RAM on the free container: large 1080p merges can run out of memory; the deployment
  caps jobs at 1 concurrent and files at 100 MB.
- Ephemeral disk: files and job rows are lost on restart or redeploy. TTL is 30–60 minutes.
- A free container can be restarted or suspended by the platform at any time.
- YouTube may reject data-center IPs. This is reported, never hidden.
- SSRF DNS-rebinding is mitigated by the allowlist, not fully solved.
- `UPLOADING` exists in the state machine but is unused without object storage.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Free hosting comparison](docs/FREE_HOSTING.md)
- [Installation](docs/INSTALLATION.md)
- [Deployment](docs/DEPLOYMENT.md)
- [API](docs/API.md)
- [Instinct integration](docs/INSTINCT_INTEGRATION.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Costs](docs/COSTS.md)

## License

MIT. See [LICENSE](LICENSE).
