"""URL validation, SSRF protection and simple in-memory rate limiting."""
import ipaddress
import re
import socket
import threading
import time
from collections import defaultdict, deque
from urllib.parse import urlsplit

from .. import config


class ValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


_BLOCKED_NETWORKS = [
    ipaddress.ip_network(net)
    for net in (
        "0.0.0.0/8",
        "10.0.0.0/8",
        "100.64.0.0/10",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
        "192.0.0.0/24",
        "192.0.2.0/24",
        "192.168.0.0/16",
        "198.18.0.0/15",
        "198.51.100.0/24",
        "203.0.113.0/24",
        "224.0.0.0/4",
        "240.0.0.0/4",
        "::1/128",
        "fc00::/7",
        "fe80::/10",
        "ff00::/8",
    )
]


def _is_public_ip(ip: str) -> bool:
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if address.is_private or address.is_loopback or address.is_link_local:
        return False
    if address.is_multicast or address.is_reserved or address.is_unspecified:
        return False
    return not any(address in net for net in _BLOCKED_NETWORKS)


def host_is_allowed(host: str, patterns: list[str] | None = None) -> bool:
    host = host.lower().rstrip(".")
    for pattern in patterns or config.ALLOWED_HOSTS:
        if pattern.startswith("*."):
            if host.endswith(pattern[1:]):
                return True
        elif host == pattern:
            return True
    return False


def validate_media_url(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw or len(raw) > config.MAX_URL_LENGTH:
        raise ValidationError("INVALID_URL", "URL is empty or too long.")

    if "://" not in raw:
        raw = "https://" + raw

    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https"):
        raise ValidationError("INVALID_URL", "Only http and https URLs are allowed.")
    if parts.username or parts.password:
        raise ValidationError("INVALID_URL", "Credentials in URLs are not allowed.")
    if not parts.hostname:
        raise ValidationError("INVALID_URL", "URL has no hostname.")

    host = parts.hostname.lower()
    if not host_is_allowed(host):
        raise ValidationError(
            "HOST_NOT_ALLOWED",
            f"Host '{host}' is not on the authorized media allowlist.",
        )

    if config.ENABLE_SSRF_GUARD:
        try:
            port = parts.port or (443 if parts.scheme == "https" else 80)
            infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        except (socket.gaierror, OSError):
            raise ValidationError("HOST_NOT_RESOLVED", f"Could not resolve host '{host}'.")
        for info in infos:
            if not _is_public_ip(info[4][0]):
                raise ValidationError(
                    "PRIVATE_ADDRESS_BLOCKED",
                    "URL resolves to a private or reserved address.",
                )

    return raw


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                retry = int(self.window - (now - hits[0])) + 1
                return False, max(1, retry)
            hits.append(now)
            return True, 0


job_limiter = SlidingWindowLimiter(config.RATE_LIMIT_JOBS_PER_HOUR, 3600)
request_limiter = SlidingWindowLimiter(config.RATE_LIMIT_REQUESTS_PER_MINUTE, 60)

_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._ ()-]+")


def safe_filename(name: str, fallback: str = "media") -> str:
    cleaned = _SAFE_FILENAME.sub("_", (name or "").strip()).strip(" ._")
    return (cleaned[:150] or fallback)
