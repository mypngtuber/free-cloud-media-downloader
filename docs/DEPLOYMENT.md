# Deployment

The reference deployment is **GitHub Pages (frontend) + Render Free (backend)**. Everything
below is free and requires no credit card. The backend also serves the frontend, so Render
alone gives a working site.

## 0. Repository variables

The Pages workflow reads:

| Variable | Example | Meaning |
| --- | --- | --- |
| `API_BASE_URL` | `https://free-cloud-media-downloader.onrender.com` | Backend origin, no `/api` |
| `CLIENT_API_KEY` | `public-demo-key` | Must match the backend |

Set them with the CLI or the GitHub UI:

```bash
gh variable set API_BASE_URL --body "https://YOUR-SERVICE.onrender.com"
gh variable set CLIENT_API_KEY --body "public-demo-key"
```

## 1. Enable GitHub Pages

Settings → Pages → **Source: GitHub Actions**. Or:

```bash
gh api -X POST repos/OWNER/REPO/pages -f build_type=workflow
```

The `pages.yml` workflow publishes `frontend/` on every push to `main` that touches it. The
public URL is:

```
https://OWNER.github.io/REPO/
```

Static hosting only: Pages cannot run Python, yt-dlp, or FFmpeg.

## 2. Deploy the backend on Render Free

Use the Blueprint in `render.yaml`:

```
https://render.com/deploy?repo=https://github.com/OWNER/REPO
```

1. Sign in with GitHub (no card).
2. Choose the **Free** instance type.
3. Apply. Render builds `pip install -r backend/requirements.txt` and starts
   `uvicorn backend.main:app`.
4. Copy the service URL, e.g. `https://free-cloud-media-downloader.onrender.com`.
5. Set `API_BASE_URL` to that origin and re-run the Pages workflow.

The free instance has 0.1 CPU / 512 MB RAM and sleeps after 15 minutes idle. Keep
`MAX_FILESIZE_MB` at 150–200 and expect slower 1080p merges.

Verify:

```bash
curl https://YOUR-SERVICE.onrender.com/api/v1/health
curl -X POST https://YOUR-SERVICE.onrender.com/api/v1/probe \
  -H "X-API-Key: public-demo-key" -H "Content-Type: application/json" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124"}'
```

## 3. Alternative: Docker on any free host

```bash
docker build -t free-cloud-media-downloader .
docker run -p 8000:8000 --env-file .env free-cloud-media-downloader
```

The container serves the API and the frontend on one port. Use it on any free container host
that does **not** require a payment method. Do not select a paid plan.

## 4. Publish to GitHub

```bash
git init
git add .
git commit -m "Free cloud media downloader"
gh repo create free-cloud-media-downloader --public --source=. --remote=origin --push
```

Then enable Pages and run the workflows. CI runs on every push.

## 5. Verify the live site

- `GET /api/v1/health` returns `status: ok`.
- Paste an authorized link, click Preview, choose a quality, click Download.
- `#job-status` reaches `COMPLETED`, and `#download-link` downloads a non-empty file.
- `ffprobe` reports the expected resolution.
- A YouTube data-center block returns `YOUTUBE_ACCESS_BLOCKED` rather than a fake success.

## Rollback

Every Pages deployment is an artifact. Re-run an older successful workflow from the Actions
tab. Render keeps the two most recent deploys and supports rollback in the dashboard.

## What not to enable

Do not add R2, D1, a paid Render instance, a custom domain, or a proxy service. They are not
needed for this build and would create billing/credential surface.
