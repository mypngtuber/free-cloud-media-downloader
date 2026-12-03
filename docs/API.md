# API reference

Base path: `/api/v1` (local: `http://127.0.0.1:8000/api/v1`, hosted:
`https://<your-service>.onrender.com/api/v1`).

Interactive OpenAPI docs are served by the backend at `/docs`.

## Authentication

Send the publishable client key on every endpoint except health and the download link:

```
X-API-Key: public-demo-key
```

`GET /jobs/{id}/download` also accepts `?key=public-demo-key` because a browser download link
cannot set headers. This key is **not** a secret; it exists to stop casual abuse and is paired
with rate limits. Change it with the `CLIENT_API_KEY` environment variable.

An optional `ADMIN_API_KEY` is accepted anywhere the client key is accepted. Keep it private.

## Errors

All errors use one shape:

```json
{
  "detail": {
    "code": "YOUTUBE_ACCESS_BLOCKED",
    "message": "The media host rejected this cloud server's IP address..."
  }
}
```

Validation errors return HTTP 422 with `code: VALIDATION_ERROR`.

| Code | HTTP | Meaning |
| --- | --- | --- |
| `UNAUTHORIZED` | 401 | Missing/invalid key |
| `INVALID_URL` | 400 | Not a public http(s) URL |
| `HOST_NOT_ALLOWED` | 400 | Host is not on the allowlist |
| `PRIVATE_ADDRESS_BLOCKED` | 400 | URL resolves to a private address |
| `HOST_NOT_RESOLVED` | 400 | DNS failure |
| `RATE_LIMITED` | 429 | Per-IP limit reached; see `Retry-After` |
| `FILE_TOO_LARGE` | 413 | Exceeds `MAX_FILESIZE_MB` |
| `DURATION_TOO_LONG` | 422 | Exceeds `MAX_DURATION_SECONDS` |
| `MEDIA_UNAVAILABLE` | 404 | Private, removed, or region-locked |
| `YOUTUBE_ACCESS_BLOCKED` | 403 | Source refused the cloud IP (bot/age check) |
| `FORMAT_UNAVAILABLE` | 422 | Requested quality not offered |
| `LIVE_NOT_SUPPORTED` | 422 | Live streams are rejected |
| `TIMEOUT` | 504 | Socket timeout |
| `STORAGE_FULL` | 507 | Temp disk full; try later |
| `JOB_NOT_FOUND` | 404 | Unknown job |
| `NOT_READY` | 409 | Download requested before completion |
| `EXPIRED` | 410 | Temporary file deleted |
| `JOB_ACTIVE` | 409 | Delete attempted while running |
| `INTERRUPTED` | — | Server restarted mid-job (status `FAILED`) |

## Enums

`quality`: `best`, `1080p`, `720p`, `480p`, `360p`, `audio`.

`status`: `QUEUED`, `PROCESSING`, `DOWNLOADING`, `MERGING`, `UPLOADING`, `COMPLETED`,
`FAILED`, `EXPIRED`.

`UPLOADING` is reserved for object-storage deployments; the reference deployment serves files
from local temp storage and does not enter it.

## Health

`GET /health` — no auth.

```bash
curl http://127.0.0.1:8000/api/v1/health
```

```json
{
  "status": "ok",
  "version": "1.0.0",
  "database": "ok",
  "yt_dlp": "2026.11.23",
  "ffmpeg": "/usr/bin/ffmpeg",
  "deno": null,
  "max_filesize_mb": 200,
  "job_ttl_minutes": 60
}
```

`deno: null` is normal; it is optional but improves some YouTube extraction.

## Preview without creating a job

`POST /probe`

```bash
curl -X POST http://127.0.0.1:8000/api/v1/probe \
  -H "Content-Type: application/json" \
  -H "X-API-Key: public-demo-key" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124"}'
```

Returns title, duration, thumbnail, extractor, `qualities`, and a curated `formats` array.
Only formats the source actually offers are returned. Results are cached for 5 minutes.

## Create a job

`POST /jobs` → `201`

```bash
curl -X POST http://127.0.0.1:8000/api/v1/jobs \
  -H "Content-Type: application/json" \
  -H "X-API-Key: public-demo-key" \
  -d '{"url":"https://archive.org/details/BigBuckBunny_124","quality":"360p"}'
```

```json
{
  "job_id": "a1b2c3d4e5f60718",
  "status": "QUEUED",
  "source_url": "https://archive.org/details/BigBuckBunny_124",
  "requested_quality": "360p",
  "download_url": null
}
```

## Get a job

`GET /jobs/{job_id}`

While working, the response includes real `progress` (0–100 or `null`), `speed` (bytes/s), and
`eta` (seconds). When completed it includes `file_size`, `actual_quality`, `completed_at`,
`expires_at`, and a `download_url`.

## Metadata / formats for a job

- `GET /jobs/{job_id}/info`
- `GET /jobs/{job_id}/formats`

Both probe the source and return real values; no fake format list is generated.

## Download the file

`GET /jobs/{job_id}/download?key=public-demo-key`

Returns the completed file as `video/mp4` or `audio/mp4` with a `Content-Disposition`
filename. `409` before completion, `410` after expiry.

## List recent jobs

`GET /jobs?limit=10` (`1–50`)

Returns `{ "jobs": [ ... ] }`, newest first. This is per-server, not per-browser.

## Delete a job

`DELETE /jobs/{job_id}`

Deletes the temporary file and the row. Returns `409 JOB_ACTIVE` if the job is still running.

## Default limits

| Setting | Default |
| --- | --- |
| Concurrent jobs | 2 |
| Max file size | 200 MB |
| Max duration | 2 hours |
| Job TTL | 60 minutes |
| Job creation rate | 10/hour/IP |
| Request rate | 120/minute/IP |
| Max URL length | 2048 |

All are environment variables; see `.env.example`.
