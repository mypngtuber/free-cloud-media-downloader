# Deployment

The reference deployment is **GitHub Pages (frontend) + Back4App Web Deployment Free**
(backend). Everything below is free and requires **no credit card**. The backend also serves
the frontend, so the container alone gives a working site.

> Render's free tier is **not** used: its dashboard now asks for card verification, so it does
> not meet the $0 / no-card rule. Hugging Face compute Spaces now require a paid plan.

## 0. Repository variables

The Pages workflow reads:

| Variable | Example | Meaning |
| --- | --- | --- |
| `API_BASE_URL` | `https://free-cloud-media-downloader.back4.app` | Backend origin, no `/api` |
| `CLIENT_API_KEY` | `public-demo-key` | Must match the backend |

Set them with the CLI or the GitHub UI:

```bash
gh variable set API_BASE_URL --body "https://YOUR-APP.back4.app"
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

## 2. Deploy the backend on Back4App (free, no card)

1. Sign up at <https://www.back4app.com/> with GitHub or email. No payment method is requested.
2. In the dashboard choose **Web Deployment** (Containers) → **Create new app**.
3. Connect GitHub and select `OWNER/free-cloud-media-downloader`, branch `main`, root `/`.
4. Confirm the Dockerfile is detected. Port **8000** (it matches `EXPOSE 8000`; you can also
   type it in the app settings).
5. Select the **Free** plan (0.25 CPU / 256 MB).
6. Add these environment variables:

   | Variable | Value |
   | --- | --- |
   | `CLIENT_API_KEY` | `public-demo-key` |
   | `CORS_ORIGINS` | `https://OWNER.github.io` |
   | `DATA_DIR` | `/tmp/data` |
   | `MAX_CONCURRENT_JOBS` | `1` |
   | `MAX_FILESIZE_MB` | `100` |
   | `MAX_DURATION_SECONDS` | `3600` |
   | `JOB_TTL_MINUTES` | `30` |

7. Deploy. The first build installs FFmpeg and the Python dependencies, so it takes a few
   minutes. The app URL is `https://YOUR-APP.back4.app`.
8. Set `API_BASE_URL` to that origin and re-run the Pages workflow.

The free container is small. Keep one concurrent job and the 100 MB file cap; 1080p merges can
exceed 256 MB.

Verify:

```bash
curl https://YOUR-APP.back4.app/api/v1/health
curl -X POST https://YOUR-APP.back4.app/api/v1/probe \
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
tab. Back4App keeps previous deployments and can redeploy an earlier commit from the app's
deployment history.

## What not to enable

Do not add R2, D1, a paid instance, a custom domain, or a proxy service. They are not needed for
this build and would create billing/credential surface.
