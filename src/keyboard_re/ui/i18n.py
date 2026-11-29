"""
Interface language (RU / EN).

The English source string is the translation key: `t("Apply Changes")` returns the
Russian text when the language is "ru" and the English text otherwise. Missing
translations fall back to English, so an untranslated string is visible but harmless.
The chosen language is stored in settings.json next to other per-user settings.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable

LANGUAGES = ("ru", "en")
DEFAULT_LANGUAGE = "ru"

_language: str | None = None

RU: Dict[str, str] = {}


def settings_path() -> Path:
    base = os.environ.get("TYPE84_SETTINGS_DIR")
    if base:
        return Path(base) / "settings.json"
    appdata = os.environ.get("APPDATA") or str(Path.home())
    return Path(appdata) / "Type84Configurator" / "settings.json"


def _read_settings() -> Dict[str, Any]:
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_settings(data: Dict[str, Any]) -> None:
    try:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass  # not being able to remember the language must never break the app


def _reload() -> None:
    """Forget the cached language (re-read from settings on next use)."""
    global _language
    _language = None


def get_language() -> str:
    global _language
    if _language is None:
        lang = _read_settings().get("language")
        _language = lang if lang in LANGUAGES else DEFAULT_LANGUAGE
    return _language


def set_language(lang: str) -> None:
    global _language
    if lang not in LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    _language = lang
    data = _read_settings()
    data["language"] = lang
    _write_settings(data)


def t(text: str, **fmt: Any) -> str:
    out = RU.get(text, text) if get_language() == "ru" else text
    return out.format(**fmt) if fmt else out


def source_of(display: str, options: Iterable[str]) -> str:
    """English source string among `options` whose translation is `display` (else `display`)."""
    for opt in options:
        if display == opt or display == t(opt):
            return opt
    return display


# Translations live in a separate module to keep this one readable.
from keyboard_re.ui.i18n_ru import RU as _RU  # noqa: E402
from keyboard_re.ui.i18n_ru_views import RU_VIEWS as _RU_VIEWS  # noqa: E402

RU.update(_RU)
RU.update(_RU_VIEWS)
