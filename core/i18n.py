"""Runtime 14-language internationalization (i18n) manager with English fallback & RTL support."""

from __future__ import annotations

import json
import locale
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

SUPPORTED_LANGUAGES: List[Tuple[str, str]] = [
    ("ko", "한국어"),
    ("tr", "Türkçe"),
    ("en", "English"),
    ("de", "Deutsch"),
    ("fr", "Français"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("pt", "Português"),
    ("ru", "Русский"),
    ("ar", "العربية"),
    ("zh-CN", "简体中文"),
    ("zh-TW", "繁體中文"),
    ("ja", "日本語"),
    ("nl", "Nederlands"),
]

RTL_LANGUAGES = frozenset({"ar"})


def detect_os_language(raw_locale: Optional[str] = None) -> str:
    """Detect OS language and map to one of the 14 supported codes (default 'en')."""
    loc = raw_locale
    if not loc:
        try:
            from PySide6.QtCore import QLocale
            loc = QLocale.system().name()
        except Exception:
            loc = locale.getdefaultlocale()[0] or "en"

    norm = (loc or "en").replace("_", "-")
    if norm in ("zh-TW", "zh-HK", "zh-Hant"):
        return "zh-TW"
    if norm.startswith("zh"):
        return "zh-CN"

    prefix = norm.split("-")[0].lower()
    supported_codes = {code for code, _ in SUPPORTED_LANGUAGES}
    if prefix in supported_codes:
        return prefix
    return "en"


class I18nManager:
    """
    Loads UI strings from `locales/<lang>.json` without requiring source changes to add languages.
    - Falls back to English ('en') if a translation key is missing and logs missing keys.
    - Notifies registered UI listeners for instant restart-free language switching.
    """

    def __init__(self, locales_dir: Optional[Path] = None, log_dir: Optional[Path] = None) -> None:
        self.locales_dir = locales_dir or (Path(__file__).resolve().parent.parent / "locales")
        self.log_dir = log_dir
        self._catalogs: Dict[str, Dict[str, str]] = {}
        self._listeners: List[Callable[[str], None]] = []
        self.missing_keys_logged: set[Tuple[str, str]] = set()
        self._load_all()
        self.current_lang: str = "ko"

    def _load_all(self) -> None:
        self._catalogs.clear()
        if not self.locales_dir.exists():
            return
        for fp in self.locales_dir.glob("*.json"):
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._catalogs[fp.stem] = {str(k): str(v) for k, v in data.items()}
            except Exception:
                continue

    def set_language(self, lang_code: str) -> str:
        if lang_code == "auto":
            lang_code = detect_os_language()
        if lang_code not in self._catalogs and lang_code != "en":
            lang_code = "en"
        self.current_lang = lang_code
        for cb in list(self._listeners):
            cb(self.current_lang)
        return self.current_lang

    def is_rtl(self, lang_code: Optional[str] = None) -> bool:
        code = lang_code or self.current_lang
        return code in RTL_LANGUAGES

    def on_language_changed(self, callback: Callable[[str], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def t(self, key: str, /, **kwargs: object) -> str:
        cat = self._catalogs.get(self.current_lang, {})
        if key in cat and cat[key]:
            text = cat[key]
        else:
            if self.current_lang != "en":
                self._record_missing(self.current_lang, key)
            en_cat = self._catalogs.get("en", {})
            text = en_cat.get(key, key)
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, ValueError):
                return text
        return text

    def _record_missing(self, lang: str, key: str) -> None:
        pair = (lang, key)
        if pair in self.missing_keys_logged:
            return
        self.missing_keys_logged.add(pair)
        if self.log_dir is not None:
            try:
                self.log_dir.mkdir(parents=True, exist_ok=True)
                with open(self.log_dir / "missing_translations.log", "a", encoding="utf-8") as f:
                    f.write(f"{lang}\t{key}\n")
            except OSError:
                pass
