# Free hosting research

Checked against official documentation in December 2026. A free tier is accepted only when it
does **not** require a credit card and does not auto-convert to a paid plan.

## Comparison

| Provider | Free compute | RAM / CPU | Max execution | Background work | yt-dlp + FFmpeg | Card required | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **GitHub Pages** | Static hosting | n/a | n/a | No | No | No | **Used for frontend** |
| **GitHub Actions** (public repo) | Standard Linux runners, free | ~2–4 vCPU, 7–16 GB | 6 h per job | Jobs, not a server | **Yes** | No | Used for CI; optional heavy worker |
| **Cloudflare Workers Free** | 100,000 req/day, 10 ms CPU | 128 MB | 10 ms CPU/request | No long tasks | **No** (no native FFmpeg/process model) | No | Rejected as download worker; usable as a thin API |
| **Cloudflare D1 Free** | 5 GB, 5 M reads/day, 100 K writes/day | managed | n/a | No | No | No | Optional job store |
| **Cloudflare R2 Free** | 10 GB-month, 1 M Class A, 10 M Class B, free egress | managed | n/a | No | No | Not enabled here | Optional object storage; adds credentials |
| **Hugging Face Spaces** | 2 vCPU / 16 GB / 50 GB ephemeral | 16 GB | Sleeps when unused | Docker yes | Yes | **Docs now say compute Spaces require a paid plan** | Rejected |
| **Render Free web service** | 0.1 CPU / 512 MB, 750 instance-hours/month | 512 MB | Long requests possible; sleeps after 15 min idle | In-process threads | Yes (slow, size-limited) | **No** — overage suspends the service instead of billing when no payment method is attached | **Used for backend** |
| **Northflank Sandbox** | 2 services, $20/mo of resources | — | Always on | Yes | Yes | **Yes** ("valid payment method required") | Rejected |
| **Oracle Cloud Always Free** | ARM/x86 instances | generous | Always on | Yes | Yes | **Yes** | Rejected |
| **Google Cloud free tier** | e2-micro | 1 GB | Always on | Yes | Yes | **Yes** | Rejected |
| **AWS Free Tier** | t2/t3.micro | 1 GB | 12 months | Yes | Yes | **Yes** | Rejected (also the original blocked AWS IP) |
| **Fly.io / Koyeb** | limited free/trial | — | — | Yes | Yes | Payment method required | Rejected |
| **Vercel / Netlify functions** | short-lived functions | ~1 GB | 10–60 s typically | No | No FFmpeg binary / too short | No | Rejected |
| **PythonAnywhere Free** | 1 web app | small | always on | No outbound to arbitrary hosts (whitelist) | No practical media CDN access | No | Rejected |

## Selected combination

1. **GitHub Pages** — static frontend, HTTPS, global CDN.
2. **Render Free web service** — FastAPI + in-process yt-dlp/FFmpeg worker, ephemeral disk.
3. **SQLite on that disk** — job state; no database service.
4. **No object storage** — files are short-lived and served directly; R2 is documented as an
   optional upgrade but is not enabled, so no storage account or credential exists to leak.

Total: **$0.00/month**, no payment method anywhere.

## Documented limits of the selected tiers

### GitHub Pages
- Published site ≤ 1 GB.
- Soft bandwidth limit 100 GB/month.
- Soft limit of 10 builds/hour (custom Actions deployments are exempt).
- Static files only; cannot run Python, yt-dlp, FFmpeg, or a worker.

### Render Free web service
- 750 free instance-hours per calendar month.
- Sleeps after 15 minutes without inbound traffic; cold start ~1 minute.
- 0.1 CPU and 512 MB RAM.
- Ephemeral filesystem: lost on restart, redeploy, or sleep.
- Render may restart a free service at any time.
- If outbound bandwidth or build minutes exceed the included amount and no payment method is
  attached, Render suspends free services for the rest of the month rather than billing.
- Service-initiated traffic can be rate-limited or suspended; this is why file size and
  concurrency are capped.

### GitHub Actions (CI and optional worker)
- Public repositories: standard GitHub-hosted runners are free.
- 6-hour maximum per job; 20 concurrent jobs on the Free plan.
- Not a persistent server: no inbound HTTP endpoint and no long-lived process.

## Why not run FFmpeg on Cloudflare Workers

The free plan allows 10 ms of CPU per request and 128 MB of memory. FFmpeg and a download that
lasts minutes cannot run there. Putting a long download behind a Worker would fail, not save
money. The Worker remains a valid option for a thin API that dispatches to Actions.

## Trial-only services

Trial credits (Railway, Render trial variants, cloud “free trials” that expire) are **not**
counted as free tiers. They are excluded because they become paid or stop working.
