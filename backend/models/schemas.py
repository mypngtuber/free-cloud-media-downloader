from enum import Enum

from pydantic import BaseModel, Field


class Quality(str, Enum):
    best = "best"
    p1080 = "1080p"
    p720 = "720p"
    p480 = "480p"
    p360 = "360p"
    audio = "audio"


class JobStatus(str, Enum):
    queued = "QUEUED"
    processing = "PROCESSING"
    downloading = "DOWNLOADING"
    merging = "MERGING"
    uploading = "UPLOADING"
    completed = "COMPLETED"
    failed = "FAILED"
    expired = "EXPIRED"


class JobCreate(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    quality: Quality = Quality.best


class ProbeRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class FormatInfo(BaseModel):
    format_id: str
    ext: str
    height: int | None = None
    width: int | None = None
    fps: float | None = None
    vcodec: str | None = None
    acodec: str | None = None
    filesize: int | None = None
    tbr: float | None = None
    protocol: str | None = None
    label: str


class ProbeResponse(BaseModel):
    url: str
    title: str
    duration: float | None = None
    thumbnail: str | None = None
    extractor: str | None = None
    webpage_url: str | None = None
    qualities: list[str]
    formats: list[FormatInfo]
