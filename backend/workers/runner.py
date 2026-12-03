"""One-shot CLI worker. Useful on any host, or for manual testing.

    python -m backend.workers.runner "https://archive.org/details/..." --quality 360p --out ./out
"""
import argparse
import json
import sys
from pathlib import Path

from ..models.schemas import Quality
from ..services import downloader, security


def main() -> int:
    parser = argparse.ArgumentParser(description="Download one authorized media URL.")
    parser.add_argument("url")
    parser.add_argument("--quality", default="best", choices=[q.value for q in Quality])
    parser.add_argument("--out", default="./out")
    args = parser.parse_args()

    try:
        url = security.validate_media_url(args.url)
        summary = downloader.summarize(downloader.probe(url))
        print(f"Title: {summary['title']}")
        print(f"Qualities: {', '.join(summary['qualities'])}")
        result = downloader.download(url, args.quality, Path(args.out), lambda *a: None, lambda *a: None)
    except (security.ValidationError, downloader.DownloadError) as exc:
        print(json.dumps({"error": getattr(exc, "code", "ERROR"), "message": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps({**result, "path": str(result["path"])}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
