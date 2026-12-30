from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from platform import platform
from urllib.parse import urlparse

import yt_dlp
from PySide6.QtCore import QObject, Signal, Slot
from yt_dlp.utils import DownloadCancelled, DownloadError, UnsupportedError

ERROR_INVALID_URL = "errors.invalid_url"
ERROR_UNSUPPORTED = "errors.unsupported"
ERROR_UNAVAILABLE = "errors.unavailable"
ERROR_GENERIC = "errors.generic"
ERROR_CANCELLED = "errors.cancelled"

FORMAT_VIDEO = "video"
FORMAT_AUDIO = "audio"

VIDEO_HEIGHTS = ("best", "1080", "720", "480")
AUDIO_BITRATES = ("320", "192", "128")
VIDEO_EXTENSIONS = {"mp4", "mkv", "webm", "mov", "avi", "flv", "ts", "m4v", "3gp"}


@dataclass
class MediaInfo:
    url: str
    title: str
    uploader: str
    duration: str
    has_video: bool
    thumbnail: str = ""
    platform: str = ""


def looks_like_url(text: str) -> bool:
    parsed = urlparse(text.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


class _QuietLogger:
    def debug(self, message: str) -> None:
        pass

    def info(self, message: str) -> None:
        pass

    def warning(self, message: str) -> None:
        pass

    def error(self, message: str) -> None:
        pass


def error_key(exc: BaseException) -> str:
    if isinstance(exc, UnsupportedError):
        return ERROR_UNSUPPORTED
    if isinstance(exc, DownloadError):
        message = str(exc).lower()
        if "unsupported url" in message:
            return ERROR_UNSUPPORTED
        return ERROR_UNAVAILABLE
    return ERROR_GENERIC


def probe(url: str) -> MediaInfo:
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "logger": _QuietLogger(),
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = info.get("formats") or []
    has_video = any(fmt.get("vcodec") not in (None, "none") for fmt in formats)
    if not has_video:
        has_video = (info.get("vcodec") not in (None, "none")
                     or info.get("ext") in VIDEO_EXTENSIONS)

    return MediaInfo(
        url=url,
        title=info.get("title") or url,
        uploader=info.get("uploader") or info.get("channel") or "",
        duration=info.get("duration_string") or "",
        has_video=has_video,
        thumbnail=info.get("thumbnail") or "",
        platform=info.get("extractor_key") or info.get("webpage_url_domain") or "",
    )


def _video_format(height: str) -> str:
    if height == "best":
        return "bv*+ba/b"
    return f"bv*[height<={height}]+ba/b[height<={height}]"


def build_options(out_dir: Path, fmt: str, quality: str) -> dict:
    options = {
        "paths": {"home": str(out_dir)},
        "outtmpl": "%(title).120B [%(id)s].%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "noprogress": True,
        "no_warnings": True,
        "windowsfilenames": True,
        "logger": _QuietLogger(),
    }
    if fmt == FORMAT_AUDIO:
        options["format"] = "ba/b"
        options["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": quality,
        }]
    else:
        options["format"] = _video_format(quality)
        options["merge_output_format"] = "mp4"
    return options


class ProbeWorker(QObject):
    ok = Signal(object)
    err = Signal(str)

    def __init__(self, url: str) -> None:
        super().__init__()
        self._url = url

    @Slot()
    def run(self) -> None:
        try:
            self.ok.emit(probe(self._url))
        except Exception as exc:
            self.err.emit(error_key(exc))


class DownloadWorker(QObject):
    progress = Signal(int)
    stage = Signal(str)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, url: str, fmt: str, quality: str, out_dir: Path) -> None:
        super().__init__()
        self._url = url
        self._fmt = fmt
        self._quality = quality
        self._out_dir = out_dir
        self._cancelled = False
        self._path = ""

    def cancel(self) -> None:
        self._cancelled = True

    @Slot()
    def run(self) -> None:
        self._out_dir.mkdir(parents=True, exist_ok=True)
        options = build_options(self._out_dir, self._fmt, self._quality)
        options["progress_hooks"] = [self._on_progress]
        options["postprocessor_hooks"] = [self._on_postprocess]

        self.stage.emit("stages.downloading")
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([self._url])
        except DownloadCancelled:
            self.failed.emit(ERROR_CANCELLED)
            return
        except Exception as exc:
            self.failed.emit(error_key(exc))
            return

        self.finished.emit(str(self._final_path()))

    def _on_progress(self, data: dict) -> None:
        if self._cancelled:
            raise DownloadCancelled("cancelled")

        status = data.get("status")
        if status == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            done = data.get("downloaded_bytes") or 0
            self.progress.emit(int(done / total * 100) if total else 0)
        elif status == "finished":
            self._path = data.get("filename") or self._path
            self.progress.emit(100)
            self.stage.emit("stages.processing")

    def _on_postprocess(self, data: dict) -> None:
        if data.get("status") == "finished":
            filepath = (data.get("info_dict") or {}).get("filepath")
            if filepath:
                self._path = filepath

    def _final_path(self) -> Path:
        path = Path(self._path) if self._path else self._out_dir
        if path.is_file():
            return path
        for ext in (".mp4", ".mkv", ".webm", ".mp3", ".m4a"):
            candidate = path.with_suffix(ext)
            if candidate.is_file():
                return candidate
        return path
