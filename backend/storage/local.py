"""Local temporary storage helpers."""
import shutil

from .. import config


def ensure_dirs() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)


def free_mb() -> int:
    ensure_dirs()
    return shutil.disk_usage(config.DOWNLOAD_DIR).free // (1024 * 1024)


def has_room() -> bool:
    # Keep a small reserve so SQLite and the OS never run the disk to zero.
    return free_mb() > config.MAX_FILESIZE_MB + 50
