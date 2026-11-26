"""Central session/application state coordinator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from core.curriculum_engine import CurriculumEngine
from core.i18n import I18nManager
from core.input_mapper import InputMapper
from core.keyboard_engine import KeyboardEngine
from core.lesson_generator import LessonGenerator
from core.mastery_engine import run_daily_diagnosis
from core.sound_manager import SoundManager
from core.statistics import StatisticsService
from database.db_manager import DatabaseManager
from database.repositories import RepositoryBundle


class AppSessionManager:
    """Wires database, active profile, dictionary seeding, engines, i18n, and sounds."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.root_dir = Path(__file__).resolve().parent.parent
        self.db = DatabaseManager(data_dir=data_dir)
        self.repo = RepositoryBundle(self.db)
        self.stats_service = StatisticsService(self.repo)
        self.kb_engine = KeyboardEngine(self.root_dir / "layouts" / "turkish_q.json")
        self.input_mapper = InputMapper(self.kb_engine)
        self.lesson_gen = LessonGenerator(self.kb_engine)
        self.curriculum = CurriculumEngine()
        self.i18n = I18nManager(self.root_dir / "locales", log_dir=self.db.data_dir)
        self.sound = SoundManager(self.db.data_dir / "sounds")

        self._ensure_seed_data()
        self.active_profile: Dict[str, Any] = self.repo.ensure_default_profile()
        self.recent_error_chars: Set[str] = set()
        self.daily_diagnosis: Dict[str, Any] = {}

        # Sync UI language from active profile
        lang_pref = self.active_profile["settings"].get("ui_language", "auto")
        self.i18n.set_language(lang_pref)
        self.refresh_daily_diagnosis()

    def _ensure_seed_data(self) -> None:
        if self.repo.count_words() == 0:
            words_file = self.root_dir / "dictionaries" / "seed_words.json"
            sents_file = self.root_dir / "dictionaries" / "seed_sentences.json"
            if words_file.exists():
                words = json.loads(words_file.read_text(encoding="utf-8"))
                self.repo.bulk_upsert_words(words)
            if sents_file.exists():
                sents = json.loads(sents_file.read_text(encoding="utf-8"))
                self.repo.bulk_upsert_sentences(sents)

    @property
    def profile_id(self) -> int:
        return int(self.active_profile["id"])

    @property
    def settings(self) -> Dict[str, Any]:
        return self.active_profile["settings"]

    def switch_profile(self, profile_id: int) -> Dict[str, Any]:
        prof = self.repo.get_profile(profile_id)
        if not prof:
            raise ValueError(f"Profile {profile_id} does not exist")
        self.active_profile = prof
        self.recent_error_chars.clear()
        self.i18n.set_language(self.settings.get("ui_language", "auto"))
        self.refresh_daily_diagnosis()
        return self.active_profile

    def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        self.active_profile = self.repo.update_profile_settings(self.profile_id, updates)
        if "ui_language" in updates:
            self.i18n.set_language(self.settings.get("ui_language", "auto"))
        return self.settings

    def reload_profile(self) -> None:
        prof = self.repo.get_profile(self.profile_id)
        if prof:
            self.active_profile = prof

    def refresh_daily_diagnosis(self) -> Dict[str, Any]:
        cmap = self.repo.get_char_stats_map(self.profile_id)
        conf = self.repo.get_confusion_pairs(self.profile_id, limit=5)
        self.daily_diagnosis = run_daily_diagnosis(cmap, conf)
        return self.daily_diagnosis

    def shutdown(self) -> None:
        try:
            self.db.create_backup(prefix="auto")
        except Exception:
            pass
        self.db.close()
