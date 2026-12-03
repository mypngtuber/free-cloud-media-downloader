# Free hosting research

Checked against official documentation in December 2026. A free tier is accepted only when it
does **not** require a credit card and does not auto-convert to a paid plan. Two services that
looked free in the docs turned out to gate signup behind a card or a paid plan when actually
used; both are recorded here so the search is not repeated.

## Comparison

| Provider | Free compute | RAM / CPU | Max execution | Background work | yt-dlp + FFmpeg | Card required | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **GitHub Pages** | Static hosting | n/a | n/a | No | No | No | **Used for frontend** |
| **GitHub Actions** (public repo) | Standard Linux runners, free | ~2–4 vCPU, 7–16 GB | 6 h per job | Jobs, not a server | **Yes** | No | Used for CI and the IP diagnostic |
| **Back4App Web Deployment Free** | 1 container, 0.25 CPU, 256 MB, 100 GB transfer | 256 MB | Container runs until suspended | In-process threads | Yes (small files) | **No** — FAQ states "no credit card required" | **Used for backend** |
| **Render Free web service** | 0.1 CPU / 512 MB, 750 instance-hours/month | 512 MB | Long requests possible | In-process threads | Yes | **Yes** — the dashboard now requires card verification to create a Blueprint/service (confirmed Dec 2026) | Rejected |
| **Hugging Face Spaces** | CPU Basic 2 vCPU / 16 GB / 50 GB ephemeral | 16 GB | Sleeps when unused | Docker yes | Yes | **Effectively yes** — docs: compute Spaces (Gradio/Docker) require a paid plan; static Spaces are free | Rejected |
| **Leapcell Hobby** | $0, 20 projects, up to 3 vCPU / 4 GB | 4 GB | 15 min per request, serverless only | Dies after the response | Python yes, but **5 MB response cap** | No | Rejected (cannot serve a video) |
| **alwaysdata Free** | 1 GB SSD, 256 MB RAM, ¼ CPU | 256 MB | Persistent | Yes | Python WSGI; FFmpeg not installed | No | Second choice; rejected for disk/RAM and no Docker |
| **Cloudflare Workers Free** | 100,000 req/day, 10 ms CPU | 128 MB | 10 ms CPU/request | No long tasks | **No** (no native FFmpeg/process model) | No | Rejected as download worker; usable as a thin API |
| **Cloudflare D1 Free** | 5 GB, 5 M reads/day, 100 K writes/day | managed | n/a | No | No | No | Optional job store |
| **Cloudflare R2 Free** | 10 GB-month, 1 M Class A, 10 M Class B, free egress | managed | n/a | No | No | Not enabled here | Optional object storage; adds credentials |
| **Northflank Sandbox** | 2 services, $20/mo of resources | — | Always on | Yes | Yes | **Yes** ("valid payment method required") | Rejected |
| **Oracle Cloud Always Free** | ARM/x86 instances | generous | Always on | Yes | Yes | **Yes** | Rejected |
| **Google Cloud free tier** | e2-micro | 1 GB | Always on | Yes | Yes | **Yes** | Rejected |
| **AWS Free Tier** | t2/t3.micro | 1 GB | 12 months | Yes | Yes | **Yes** | Rejected (also the original blocked AWS IP) |
| **Koyeb / Fly.io** | "Free 5h" / trial credits | 1 GB | limited free hours | Yes | Yes | Payment method required | Rejected |
| **Vercel / Netlify functions** | short-lived functions | ~1 GB | 10–60 s typically | No | No FFmpeg binary / too short | No | Rejected |
| **PythonAnywhere Free** | 1 web app | small | always on | No outbound to arbitrary hosts (whitelist) | No practical media CDN access | No | Rejected |

## Selected combination

1. **GitHub Pages** — static frontend, HTTPS, global CDN.
2. **Back4App Web Deployment Free** — Docker container running FastAPI + the in-process
   yt-dlp/FFmpeg worker. 0.25 CPU, 256 MB RAM, 100 GB transfer, no card.
3. **SQLite on the container disk** — job state; no database service.
4. **No object storage** — files are short-lived and served directly; R2 is documented as an
   optional upgrade but is not enabled, so no storage account or credential exists to leak.

Total: **$0.00/month**, no payment method anywhere.

The 256 MB container is the binding constraint. The deployment therefore sets
`MAX_CONCURRENT_JOBS=1` and `MAX_FILESIZE_MB=100`. Archive.org and other single-file MP4
sources fit comfortably; a 1080p YouTube merge may run out of memory.

## Documented limits of the selected tiers

### GitHub Pages
- Published site ≤ 1 GB.
- Soft bandwidth limit 100 GB/month.
- Soft limit of 10 builds/hour (custom Actions deployments are exempt).
- Static files only; cannot run Python, yt-dlp, FFmpeg, or a worker.

### Back4App Web Deployment Free
- 0.25 shared CPU, 256 MB RAM, 100 GB transfer per month.
- One container per free plan; custom Dockerfile built from GitHub.
- USA region.
- Ephemeral filesystem: lost on redeploy or restart.
- No card required; exceeding the free plan means you stop (or upgrade), not a surprise bill.
- A free container may be restarted or suspended by the platform; jobs are not durable.
- The app URL is a `*.back4.app` subdomain with TLS.

### GitHub Actions (CI and optional worker)
- Public repositories: standard GitHub-hosted runners are free.
- 6-hour maximum per job; 20 concurrent jobs on the Free plan.
- Not a persistent server: no inbound HTTP endpoint and no long-lived process.

## Why not Hugging Face Spaces

The CPU Basic hardware row still prints "FREE", but the same page states that *creating a Space
that runs on compute (Gradio or Docker) requires a paid plan, while Static Spaces are free for
everyone*. A Docker Space is exactly what this backend needs, so the free tier does not apply.

## Why not Leapcell

The Hobby plan is genuinely $0 and generous on CPU/RAM, but it is serverless: the process ends
when the response is sent, so a background download job dies, and the compressed response body
is capped at 5 MB, so the finished video cannot be served.

## Why not run FFmpeg on Cloudflare Workers

The free plan allows 10 ms of CPU per request and 128 MB of memory. FFmpeg and a download that
lasts minutes cannot run there. Putting a long download behind a Worker would fail, not save
money. The Worker remains a valid option for a thin API that dispatches to Actions.

## Trial-only services

Trial credits (Railway, Koyeb's limited free hours, cloud “free trials” that expire) are **not**
counted as free tiers. They are excluded because they become paid or stop working.
