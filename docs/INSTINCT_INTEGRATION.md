# Instinct integration guide

This guide is written for a **browser-automation agent** that can open a URL, read the DOM, set
inputs, click buttons, and read text. It does not claim that Instinct supports a specific MCP
server, plugin, or custom-tool API — verify those capabilities in your own Instinct build. The
website and the HTTP API are the only integration surfaces this project provides.

## Stable element IDs

Do not rely on CSS classes or DOM position. Use these IDs:

| Element | ID | Notes |
| --- | --- | --- |
| URL input | `media-url` | `type="url"`, max 2048 chars |
| Quality select | `quality-select` | Options appear after Preview |
| Preview button | `preview-btn` | Safe to call first |
| Submit/download button | `download-btn` | Submits the job |
| Platform badge | `platform-badge` | Detected host label |
| Error box | `error-message` | Visible on failure |
| Preview card | `preview-card` | `hidden` until preview |
| Media title | `media-title` | Preview title |
| Duration | `media-duration` | Preview duration |
| Formats table body | `media-formats` | Real formats only |
| Job card | `job-card` | Has `data-job-id` when active |
| Job status | `job-status` | Text is one of the status enum values |
| Progress bar | `job-progress` | `aria-valuenow` is 0–100 |
| Job message | `job-message` | Human-readable state |
| Job error | `job-error` | Visible on failure |
| Download link | `download-link` | Hidden until complete; `href` is the file |
| Recent jobs | `recent-jobs` | Per-browser history |
| Language toggle | `lang-toggle` | EN ⇄ AR, RTL handled |

## Browser flow

1. **Open** the site, e.g. `https://mypngtuber.github.io/free-cloud-media-downloader/`.
2. **Wait** for `#media-url` to exist. No cookie banner or login is used.
3. **Set** `#media-url` to the authorized public media URL and dispatch an `input` event.
4. **Click** `#preview-btn` (optional but recommended).
   - Wait until `#preview-card` is not `hidden`, or `#error-message` is visible.
   - Read `#media-title`, `#media-duration`, and `#media-formats`.
5. **Select quality** in `#quality-select`. Only options returned by the backend exist:
   `best`, `1080p`, `720p`, `480p`, `360p`, `audio`. If the requested bucket is absent, choose
   `best` or `audio`.
6. **Click** `#download-btn`.
7. **Monitor** `#job-status` every 2 seconds. Use the text exactly:
   `QUEUED`, `PROCESSING`, `DOWNLOADING`, `MERGING`, `COMPLETED`, `FAILED`, `EXPIRED`.
   Real percentage is in `#job-progress[aria-valuenow]` when present.
8. **Success** is `#job-status` text `COMPLETED` **and** `#download-link` not `hidden` with a
   non-empty `href`.
9. **Retrieve** the file by navigating to `#download-link.href` or clicking the link. The URL
   already contains the public key.
10. **Failure**: `#job-status` is `FAILED` or `EXPIRED`. Read `#job-error` (includes the error
    code) and `#job-message`. Do not report success.

### Reliable completion check

```
status = document.querySelector('#job-status').textContent.trim()
ready  = !document.querySelector('#download-link').hidden
url    = document.querySelector('#download-link').href
done   = status === 'COMPLETED' && ready && url
```

Poll no faster than every 2 seconds. Stop after `JOB_TTL_MINUTES` (default 60) plus a margin.

### Expected failure text

| Status | Error contains | Meaning |
| --- | --- | --- |
| FAILED | `YOUTUBE_ACCESS_BLOCKED` | Source refused the cloud IP; try another authorized source |
| FAILED | `MEDIA_UNAVAILABLE` | Private/removed/region-locked |
| FAILED | `FILE_TOO_LARGE` | Over the server limit; pick a lower quality |
| FAILED | `TIMEOUT` | Source was too slow |
| EXPIRED | `EXPIRED` | Link lived past its TTL |
| (no job) | `NETWORK_ERROR` | Backend asleep or API URL not configured |

## HTTP option (if Instinct can call APIs)

If your agent supports HTTP requests, skip the DOM. This is the same contract used by the UI.

```bash
# 1. preview
curl -X POST "$API/api/v1/probe" \
  -H "X-API-Key: public-demo-key" -H "Content-Type: application/json" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124"}'

# 2. create
JOB=$(curl -s -X POST "$API/api/v1/jobs" \
  -H "X-API-Key: public-demo-key" -H "Content-Type: application/json" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124","quality":"360p"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['job_id'])")

# 3. poll
curl -s "$API/api/v1/jobs/$JOB" -H "X-API-Key: public-demo-key"

# 4. download when status == COMPLETED
curl -L "$API/api/v1/jobs/$JOB/download?key=public-demo-key" -o media.mp4
```

The API key is publishable. A private `ADMIN_API_KEY` is never needed by an agent.

## What not to do

- Do not click `#download-btn` repeatedly while a job is running; create one job per URL.
- Do not wait for percentage text when the status is `QUEUED`; progress is intentionally absent
  until real bytes move.
- Do not assume YouTube works from the cloud. The site reports the source's decision.
- Do not use proxy rotation, stolen cookies, or CAPTCHA bypass. They are out of scope and would
  break the zero-cost, legitimate-use design.
