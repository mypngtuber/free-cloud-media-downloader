# Troubleshooting

## `YOUTUBE_ACCESS_BLOCKED`

The source refused the server, not the browser. yt-dlp reported bot/age verification, usually
`Sign in to confirm you're not a bot`.

Facts established during this project:

- YouTube metadata (oEmbed-like data) can succeed while formats/streams fail.
- The original failure came from an **AWS data-center IP**.
- The engine itself is correct: a residential-IP test downloaded and merged a Creative Commons
  YouTube video (640×360, 25,581,751 bytes, valid MP4).
- On **2026-12-03**, a GitHub Actions runner on Azure (`52.173.219.195`) got
  `Sign in to confirm you're not a bot` for both metadata and download, while Archive.org
  downloaded successfully on that same runner. Data-center blocking is reproducible and is not
  fixed by the engine or by the site.
- YouTube now strongly recommends `yt-dlp-ejs` plus a JavaScript runtime (Deno) for full support.
  This project installs Deno in the Docker image but does not require it for non-YouTube sources.

What to do:

1. Treat it as a source restriction. The app returns the exact code instead of a false success.
2. Use an authorized source that permits automated access (Archive.org, Blender, Wikimedia,
   direct files on allowlisted hosts).
3. Do **not** rotate proxies, use residential proxies, reuse cookies, or bypass CAPTCHAs. Those
   violate the project's rules and are not implemented.
4. Moving to another cloud provider is **not guaranteed** to fix it. Test the new IP with
   `.github/workflows/cloud-diagnose.yml` before assuming.

## The backend is asleep / first request is slow

A free Render service sleeps after 15 minutes without inbound traffic. The first request can
take ~1 minute. The UI shows `NETWORK_ERROR` if the fetch times out. Retry once after a minute,
or keep a lightweight uptime check. Do not add a paid instance just to avoid sleeping.

## `NETWORK_ERROR` on the public site

The Pages build has no API URL configured. Set the repository variable `API_BASE_URL` to the
backend origin (no `/api` suffix), then re-run the Pages workflow. Check
`frontend/config.js` in the deployed site.

## `401 UNAUTHORIZED`

The `CLIENT_API_KEY` in `frontend/config.js` does not match the backend. On Render the default
is `public-demo-key` unless you changed it. Re-run the Pages workflow after changing the
repository variable.

## `429 RATE_LIMITED`

Defaults are 10 job creations/hour/IP and 120 requests/minute/IP. Wait for `Retry-After`.
Behind a proxy, the limiter uses the first `X-Forwarded-For` value.

## `507 STORAGE_FULL`

The free disk reserve is below `MAX_FILESIZE_MB + 50`. Wait for cleanup (`JOB_TTL_MINUTES`,
default 60) or lower `MAX_FILESIZE_MB`. Do not disable cleanup.

## `502` / `504` / download dies

- 512 MB RAM is tight for 1080p merges. Lower the quality, lower `MAX_FILESIZE_MB`, or use the
  Docker image on a larger free host.
- A free service can restart at any time; in-flight jobs become `FAILED` with `INTERRUPTED`.
- Check `/api/v1/health` for `ffmpeg: null`.

## `ffmpeg` missing

Install FFmpeg and put it on `PATH`, or set `FFMPEG_LOCATION` to the binary. The Docker image
already includes it. Without FFmpeg, separate video/audio streams cannot be merged.

## `deno` missing

Optional. It improves some YouTube challenge handling. Health reports `deno: null` without it.
Install Deno or use the Docker image.

## `YOUTUBE_ACCESS_BLOCKED` appears only after deployment

That is expected when the cloud IP differs from your home IP. It is the exact condition the
project was asked to report honestly. See above.

## CORS errors

Set `CORS_ORIGINS` to your Pages origin (for example
`https://mypngtuber.github.io`) or `*`. The API allows `Content-Type` and `X-API-Key`.

## A completed file says expired

`JOB_TTL_MINUTES` elapsed, or the service restarted and lost its ephemeral disk. Download before
the TTL shown in `#job-expiry`. This is a deliberate free-tier trade-off.

## Tests fail with `StarletteDeprecationWarning`

Harmless. The suite passes. The warning comes from the installed Starlette/httpx pairing.
