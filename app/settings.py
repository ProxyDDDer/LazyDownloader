from dataclasses import dataclass
import json
import os
from pathlib import Path

SUPPORTED_LANGUAGES = ("ru", "en")
DEFAULT_LANGUAGE = "en"


def get_settings_path(app_name: str = "LazyDownloader") -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / app_name / "settings.json"


def default_download_dir() -> Path:
    return Path.home() / "Downloads"


@dataclass
class AppSettings:
    language: str = DEFAULT_LANGUAGE
    download_dir: str = str(default_download_dir())


def load_settings(path: Path | None = None) -> AppSettings:
    target = path or get_settings_path()
    if not target.exists():
        return AppSettings()

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()

    lang = data.get("language", DEFAULT_LANGUAGE)
    if lang not in SUPPORTED_LANGUAGES:
        lang = DEFAULT_LANGUAGE

    out_dir = data.get("download_dir")
    if not isinstance(out_dir, str) or not out_dir.strip():
        out_dir = str(default_download_dir())

    return AppSettings(language=lang, download_dir=out_dir)


def save_settings(settings: AppSettings, path: Path | None = None) -> None:
    target = path or get_settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "language": settings.language,
        "download_dir": settings.download_dir,
    }
    tmp_path = target.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(target)
