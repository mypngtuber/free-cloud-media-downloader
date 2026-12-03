# Costs

## Monthly operating cost

| Component | Service | Cost |
| --- | --- | --- |
| Frontend hosting | GitHub Pages (public repo) | **$0.00** |
| CDN / TLS | GitHub Pages | **$0.00** |
| Backend hosting | Back4App Web Deployment Free | **$0.00** |
| Worker compute | In-process on the free container | **$0.00** |
| Job database | SQLite on ephemeral disk | **$0.00** |
| File storage | Ephemeral disk included with the container | **$0.00** |
| Download bandwidth | Back4App 100 GB/month transfer | **$0.00** within allowance |
| Domain | `*.github.io` / `*.back4.app` subdomain | **$0.00** |
| API | Self-hosted FastAPI | **$0.00** |
| Proxy service | None used | **$0.00** |
| CI | GitHub Actions on a public repo | **$0.00** |
| yt-dlp / FFmpeg / Deno | Open source | **$0.00** |
| **TOTAL** | | **$0.00 / month** |

No credit card is entered. No paid resource is created. No trial is activated.

## Why there is no surprise bill

- **Back4App:** the Free plan is one container at 0.25 CPU / 256 MB with 100 GB transfer and
  no payment method. There is no card on the account, so there is nothing to charge; exceeding
  the free limits means the container stops or you upgrade, not an automatic bill.
- **Render is not used:** its dashboard now requires card verification even for the free
  Blueprint, which fails the project's no-card rule.
- **GitHub Pages:** no billing for public Pages sites. Soft limits (1 GB site, 100 GB/month
  bandwidth) can throttle or contact you, but do not create charges on a free account.
- **GitHub Actions:** standard runners are free for public repositories. This project's CI uses
  minutes only on pushes, not a paid runner.
- **No R2, no D1, no managed database, no proxy, no domain registrar.** Those services are
  documented as alternatives but are **not enabled**, so no credential or billing profile is
  attached to them.
- **No automatic upgrades.** Nothing in the code changes a plan or enables a paid feature.

## Free-tier quotas in effect

| Resource | Quota | Behaviour at the limit |
| --- | --- | --- |
| GitHub Pages site | 1 GB | Deployment/publish may fail |
| GitHub Pages bandwidth | 100 GB/month (soft) | Rate limiting / contact |
| GitHub Actions | 6 h/job, 20 concurrent (Free) | Job terminated |
| Back4App transfer | 100 GB/month | Traffic may be throttled |
| Back4App RAM/CPU | 256 MB / 0.25 CPU | Slow jobs; OOM kills |
| Back4App disk | Ephemeral | Files lost on restart/redeploy |
| App job TTL | 60 min (default; 30 in the free deployment) | File deleted |
| App file size | 200 MB (default; 100 in the free deployment) | `FILE_TOO_LARGE` |

## Cost risks and how they are avoided

| Risk | Mitigation |
| --- | --- |
| Free host silently becomes paid | Only services documented as permanently free are used; no trial credits |
| Bandwidth overage | File size cap, 30–60 minute TTL, 1–2 concurrent jobs |
| Storage exhaustion | Free-space reserve, automatic cleanup |
| Abuse of a public API | Publishable key + per-IP rate limits + allowlist |
| Accidentally enabling R2/D1 | Not configured anywhere in the repo |

## What is *not* free and was rejected

Oracle Cloud Always Free, Google Cloud free tier, AWS Free Tier, Northflank Sandbox, Fly.io,
Koyeb's limited free hours, and Render (card verification at signup) require a payment method.
Hugging Face compute Spaces (Docker/Gradio) require a paid plan. Leapcell's free serverless
plan caps a response at 5 MB, so it cannot serve a video. Cloudflare Workers cannot run FFmpeg
within 10 ms CPU. Trials that expire are not free tiers.

See [FREE_HOSTING.md](FREE_HOSTING.md) for the full comparison and sources.
