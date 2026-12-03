"""yt-dlp wrapper: probing, format listing and authorized media downloads."""
import time
from pathlib import Path

import yt_dlp

from .. import config


class DownloadError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


BLOCK_PATTERNS = (
    "sign in to confirm you're not a bot",
    "sign in to confirm you’re not a bot",
    "sign in to confirm your age",
    "confirm you're not a bot",
    "this content isn't available",
    "the uploader has not made this video available",
)

ERROR_MAP = (
    ("requested format is not available", "FORMAT_UNAVAILABLE", 422),
    ("file is larger than max-filesize", "FILE_TOO_LARGE", 413),
    ("video unavailable", "MEDIA_UNAVAILABLE", 404),
    ("this video is unavailable", "MEDIA_UNAVAILABLE", 404),
    ("private video", "MEDIA_PRIVATE", 403),
    ("unsupported url", "UNSUPPORTED_URL", 400),
    ("is not a valid url", "INVALID_URL", 400),
    ("live event will begin", "LIVE_NOT_SUPPORTED", 422),
    ("premieres in", "LIVE_NOT_SUPPORTED", 422),
    ("timed out", "TIMEOUT", 504),
    ("http error 403", "ACCESS_DENIED", 403),
    ("http error 404", "MEDIA_UNAVAILABLE", 404),
)


class _Collector:
    def __init__(self):
        self.messages: list[str] = []

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        self.messages.append(str(msg))

    def error(self, msg):
        self.messages.append(str(msg))


def _base_params() -> dict:
    params = {
        "quiet": True,
        "no_warnings": False,
        "noplaylist": True,
        "socket_timeout": config.YTDLP_SOCKET_TIMEOUT,
        "retries": config.YTDLP_RETRIES,
        "fragment_retries": config.YTDLP_RETRIES,
        "extractor_retries": 1,
        "nocheckcertificate": False,
        "noprogress": True,
    }
    if config.FFMPEG_LOCATION:
        params["ffmpeg_location"] = config.FFMPEG_LOCATION
    return params


def _raise_mapped(exc: Exception, warnings: list[str]) -> None:
    text = " ".join([str(exc), *warnings]).lower()
    if any(pattern in text for pattern in BLOCK_PATTERNS):
        raise DownloadError(
            "YOUTUBE_ACCESS_BLOCKED",
            "The media host rejected this cloud server's IP address (bot/age verification). "
            "This is a source-side restriction, not a downloader bug.",
            403,
        )
    for needle, code, status in ERROR_MAP:
        if needle in text:
            raise DownloadError(code, str(exc).strip() or code, status)
    raise DownloadError("DOWNLOAD_FAILED", str(exc).strip() or "Download failed.", 502)


def _first_entry(info: dict) -> dict:
    if info.get("_type") == "playlist":
        entries = info.get("entries") or []
        if not entries:
            raise DownloadError("MEDIA_UNAVAILABLE", "No playable entries found.", 404)
        return entries[0] or {}
    return info


def probe(url: str) -> dict:
    collector = _Collector()
    params = _base_params()
    params["logger"] = collector
    try:
        with yt_dlp.YoutubeDL(params) as ydl:
            info = _first_entry(ydl.extract_info(url, download=False) or {})
    except yt_dlp.utils.DownloadError as exc:
        _raise_mapped(exc, collector.messages)
    except Exception as exc:  # noqa: BLE001 - mapped to a public error
        _raise_mapped(exc, collector.messages)

    if not info.get("title"):
        raise DownloadError("MEDIA_UNAVAILABLE", "The source returned no media metadata.", 404)
    return info


def _format_label(fmt: dict) -> str:
    height = fmt.get("height")
    if height:
        fps = f" {round(float(fmt['fps']))}fps" if fmt.get("fps") else ""
        return f"{int(height)}p{fps} · {fmt.get('ext', '?')}"
    if fmt.get("acodec") not in (None, "none") and fmt.get("vcodec") in (None, "none"):
        abr = fmt.get("abr")
        return f"audio {round(float(abr))}kbps · {fmt.get('ext', '?')}" if abr else f"audio · {fmt.get('ext', '?')}"
    return f"{fmt.get('ext', '?')} format"


def summarize(info: dict) -> dict:
    formats = []
    seen = set()
    for fmt in info.get("formats") or []:
        ext = (fmt.get("ext") or "").lower()
        vcodec = fmt.get("vcodec")
        acodec = fmt.get("acodec")
        if ext in ("mhtml", "none", ""):
            continue
        # Some extractors (Archive.org) omit codec names but still expose a real
        # file with a height and size. Keep those; only drop metadata-less entries.
        if (
            vcodec in (None, "none")
            and acodec in (None, "none")
            and not fmt.get("height")
            and not (fmt.get("filesize") or fmt.get("filesize_approx"))
        ):
            continue
        height = int(fmt["height"]) if fmt.get("height") else None
        key = (height, ext, vcodec in (None, "none"))
        if key in seen:
            continue
        seen.add(key)
        formats.append(
            {
                "format_id": str(fmt.get("format_id", "")),
                "ext": ext,
                "height": height,
                "width": int(fmt["width"]) if fmt.get("width") else None,
                "fps": float(fmt["fps"]) if fmt.get("fps") else None,
                "vcodec": vcodec,
                "acodec": acodec,
                "filesize": fmt.get("filesize") or fmt.get("filesize_approx"),
                "tbr": float(fmt["tbr"]) if fmt.get("tbr") else None,
                "protocol": fmt.get("protocol"),
                "label": _format_label(fmt),
            }
        )

    formats.sort(key=lambda f: (f["height"] or 0, f["tbr"] or 0), reverse=True)
    formats = formats[:40]

    max_bytes = config.MAX_FILESIZE_MB * 1024 * 1024

    def _fits(fmt: dict) -> bool:
        size = fmt.get("filesize") or fmt.get("filesize_approx")
        return not size or size <= max_bytes

    heights = {f["height"] for f in formats if f["height"] and _fits(f)}
    has_audio = any(f["acodec"] not in (None, "none") for f in formats)

    # "best" is the largest format. Offering it when it cannot fit the file cap
    # makes the default choice fail; leave it out and let the user pick a bucket.
    largest = next((f for f in formats if f.get("height")), None)
    qualities = ["best"] if largest is None or _fits(largest) else []
    for bucket in (1080, 720, 480, 360):
        if any(h >= bucket for h in heights):
            qualities.append(f"{bucket}p")
    if has_audio or info.get("duration"):
        qualities.append("audio")

    return {
        "url": info.get("webpage_url") or info.get("original_url"),
        "title": info.get("title") or "Untitled media",
        "duration": float(info["duration"]) if info.get("duration") else None,
        "thumbnail": info.get("thumbnail"),
        "extractor": info.get("extractor_key") or info.get("extractor"),
        "webpage_url": info.get("webpage_url"),
        "qualities": qualities,
        "formats": formats,
    }


def _selector(quality: str) -> str:
    if quality == "audio":
        return "ba/b"
    if quality == "best":
        return "bv*+ba/b"
    height = int(quality.replace("p", ""))
    return f"bv*[height<={height}]+ba/b[height<={height}]/bv*+ba/b"


def _pick_output_file(job_dir: Path, info: dict | None = None) -> Path:
    candidates = [
        p
        for p in job_dir.iterdir()
        if p.is_file() and p.suffix.lower() not in (".part", ".ytdl", ".temp") and not p.name.startswith(".")
    ]
    if not candidates:
        selected = (info or {}).get("filesize") or (info or {}).get("filesize_approx")
        limit = config.MAX_FILESIZE_MB * 1024 * 1024
        if selected and selected > limit:
            raise DownloadError(
                "FILE_TOO_LARGE",
                f"The selected file is {round(selected / (1024 * 1024))} MB, above this server's "
                f"{config.MAX_FILESIZE_MB} MB limit. Choose a lower quality.",
                413,
            )
        raise DownloadError("DOWNLOAD_FAILED", "Download finished but no output file was found.", 502)
    return max(candidates, key=lambda p: p.stat().st_size)


def download(url: str, quality: str, job_dir: Path, on_progress, on_phase) -> dict:
    job_dir.mkdir(parents=True, exist_ok=True)
    collector = _Collector()
    last_update = {"at": 0.0}
    max_bytes = config.MAX_FILESIZE_MB * 1024 * 1024

    def progress_hook(status: dict) -> None:
        now = time.monotonic()
        if status.get("status") == "downloading":
            if now - last_update["at"] < 0.8:
                return
            last_update["at"] = now
            downloaded = status.get("downloaded_bytes") or 0
            total = status.get("total_bytes") or status.get("total_bytes_estimate")
            percent = (downloaded / total * 100) if total else None
            on_progress(
                percent,
                status.get("speed"),
                status.get("eta"),
                downloaded,
                total,
            )
        elif status.get("status") == "finished":
            on_progress(100.0, None, 0, status.get("downloaded_bytes"), status.get("total_bytes"))

    def postprocessor_hook(status: dict) -> None:
        if status.get("status") == "started":
            on_phase("MERGING")

    params = _base_params()
    params.update(
        {
            "logger": collector,
            "format": _selector(quality),
            "outtmpl": "%(title).150B [%(id)s].%(ext)s",
            "paths": {"home": str(job_dir), "temp": str(job_dir)},
            "merge_output_format": "mp4",
            "windowsfilenames": True,
            "overwrites": True,
            "continuedl": True,
            "max_filesize": max_bytes,
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [postprocessor_hook],
        }
    )
    if quality == "audio":
        params["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "m4a",
                "preferredquality": "192",
            }
        ]

    try:
        with yt_dlp.YoutubeDL(params) as ydl:
            info = _first_entry(ydl.extract_info(url, download=True) or {})
    except yt_dlp.utils.DownloadError as exc:
        _raise_mapped(exc, collector.messages)
    except Exception as exc:  # noqa: BLE001
        _raise_mapped(exc, collector.messages)

    if info.get("is_live"):
        raise DownloadError("LIVE_NOT_SUPPORTED", "Live streams are not supported.", 422)

    output = _pick_output_file(job_dir, info)
    size = output.stat().st_size
    if size <= 0:
        raise DownloadError("EMPTY_FILE", "The downloaded file is empty.", 502)
    if size > max_bytes:
        output.unlink(missing_ok=True)
        raise DownloadError("FILE_TOO_LARGE", f"File exceeds the {config.MAX_FILESIZE_MB} MB limit.", 413)

    height = info.get("height")
    actual = "audio" if quality == "audio" else (f"{int(height)}p" if height else quality)
    return {
        "title": info.get("title") or output.stem,
        "path": output,
        "filesize": size,
        "ext": output.suffix.lstrip("."),
        "duration": float(info["duration"]) if info.get("duration") else None,
        "thumbnail": info.get("thumbnail"),
        "actual_quality": actual,
        "width": info.get("width"),
        "height": height,
    }
