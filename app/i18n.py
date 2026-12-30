from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _flatten(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            result.update(_flatten(value, full_key))
        elif isinstance(value, str):
            result[full_key] = value
    return result


class Translator:
    def __init__(
        self,
        locales_dir: Path,
        language: str = "ru",
        fallback_language: str = "en",
    ) -> None:
        self.locales_dir = locales_dir
        self.fallback_language = fallback_language
        self._fallback: dict[str, str] = self._load_locale(fallback_language)
        self._messages: dict[str, str] = {}
        self.language = language
        self.set_language(language)

    def _load_locale(self, lang: str) -> dict[str, str]:
        path = self.locales_dir / f"{lang}.json"
        if not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        return _flatten(raw)

    def set_language(self, language: str) -> None:
        self.language = language
        self._messages = self._load_locale(language)

    def t(self, key: str, **kwargs: Any) -> str:
        text = self._messages.get(key) or self._fallback.get(key) or key
        if not kwargs:
            return text
        try:
            return text.format(**kwargs)
        except KeyError:
            return text
