"""Central session/application state coordinator."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from core.cloud_sync import DesktopCloudClient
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

_CORPUS_MEMORY_CACHE: Dict[str, Any] = {}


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
        self.cloud = DesktopCloudClient(self.active_profile["settings"].get("cloud_auth"))
        self.recent_error_chars: Set[str] = set()
        self.daily_diagnosis: Dict[str, Any] = {}

        # Sync UI language & audio volumes from active profile
        lang_pref = self.active_profile["settings"].get("ui_language", "auto")
        self.i18n.set_language(lang_pref)
        self._sync_sound_settings()
        self.refresh_daily_diagnosis()

    def _ensure_seed_data(self) -> None:
        import gzip

        dict_dir = self.root_dir / "dictionaries"
        manifest_path = dict_dir / "corpus_manifest.json"
        target_version = "seed_v1.1"
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                target_version = str(manifest.get("corpus_version", "expanded_v1.2"))
            except Exception:
                target_version = "expanded_v1.2"

        loaded_version = self.repo.get_dataset_metadata("corpus_version")
        if self.repo.count_words() > 0 and loaded_version == target_version:
            return

        # 1. Always load verified hand-curated seed first (data_tier='verified_seed')
        words_file = dict_dir / "seed_words.json"
        sents_file = dict_dir / "seed_sentences.json"
        if words_file.exists():
            self.repo.bulk_upsert_words(json.loads(words_file.read_text(encoding="utf-8")))
        if sents_file.exists():
            self.repo.bulk_upsert_sentences(json.loads(sents_file.read_text(encoding="utf-8")))

        # 2. Load expanded verified corpus packs if built (data_tier='expanded')
        exp_words_gz = dict_dir / "expanded_words.jsonl.gz"
        if exp_words_gz.exists():
            if "exp_words" not in _CORPUS_MEMORY_CACHE:
                with gzip.open(exp_words_gz, "rt", encoding="utf-8") as f:
                    _CORPUS_MEMORY_CACHE["exp_words"] = [json.loads(line) for line in f if line.strip()]
            all_exp_words = _CORPUS_MEMORY_CACHE["exp_words"]
            for i in range(0, len(all_exp_words), 15000):
                self.repo.bulk_upsert_words(all_exp_words[i : i + 15000])

        exp_sents_gz = dict_dir / "expanded_sentences.jsonl.gz"
        if exp_sents_gz.exists():
            if "exp_sents" not in _CORPUS_MEMORY_CACHE:
                with gzip.open(exp_sents_gz, "rt", encoding="utf-8") as f:
                    _CORPUS_MEMORY_CACHE["exp_sents"] = [json.loads(line) for line in f if line.strip()]
            self.repo.bulk_upsert_sentences(_CORPUS_MEMORY_CACHE["exp_sents"])

        self.repo.set_dataset_metadata("corpus_version", target_version)

    @property
    def profile_id(self) -> int:
        return int(self.active_profile["id"])

    @property
    def settings(self) -> Dict[str, Any]:
        return self.active_profile["settings"]

    def _sync_sound_settings(self) -> None:
        s = self.settings
        self.sound.muted = bool(s.get("sound_muted", False))
        self.sound.set_error_theme(str(s.get("error_sound_theme", "buzz")))
        self.sound.set_volumes(
            key_volume=int(s.get("key_sound_volume", 80)),
            error_volume=int(s.get("error_sound_volume", 70)),
        )

    def switch_profile(self, profile_id: int) -> Dict[str, Any]:
        prof = self.repo.get_profile(profile_id)
        if not prof:
            raise ValueError(f"Profile {profile_id} does not exist")
        self.active_profile = prof
        self.cloud = DesktopCloudClient(self.active_profile["settings"].get("cloud_auth"))
        self.recent_error_chars.clear()
        self.i18n.set_language(self.settings.get("ui_language", "auto"))
        self._sync_sound_settings()
        self.refresh_daily_diagnosis()
        return self.active_profile

    def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        self.active_profile = self.repo.update_profile_settings(self.profile_id, updates)
        if "ui_language" in updates:
            self.i18n.set_language(self.settings.get("ui_language", "auto"))
        self._sync_sound_settings()
        return self.settings

    def reload_profile(self) -> None:
        prof = self.repo.get_profile(self.profile_id)
        if prof:
            self.active_profile = prof
            self._sync_sound_settings()

    def refresh_daily_diagnosis(self) -> Dict[str, Any]:
        cmap = self.repo.get_char_stats_map(self.profile_id)
        conf = self.repo.get_confusion_pairs(self.profile_id, limit=5)
        self.daily_diagnosis = run_daily_diagnosis(cmap, conf)
        return self.daily_diagnosis

    def build_cloud_backup_snapshot(self) -> Dict[str, Any]:
        """Build a compact JSON-serializable snapshot compatible with Web & Desktop cloud sync."""
        prof = self.active_profile
        s = self.settings
        summary = self.repo.get_profile_summary(self.profile_id) if hasattr(self.repo, "get_profile_summary") else {}
        cmap = self.repo.get_char_stats_map(self.profile_id)
        key_stats = {
            k: {"ok": int(v.get("correct_count", 0)), "err": int(v.get("error_count", 0))}
            for k, v in list(cmap.items())[:40]
        }
        ach_codes = list(self.repo.get_unlocked_achievement_codes(self.profile_id))
        return {
            "profileName": str(prof.get("name", "Guest")),
            "tier": str(s.get("course_tier", "starter")),
            "bestCpm": float(summary.get("best_wpm", 0.0)) * 5.0,
            "sessionsCount": int(summary.get("total_sessions", 0)),
            "badges": ach_codes[:20],
            "keyStats": key_stats,
            "source": "desktop_app",
        }

    def sync_after_session_async(self, cpm: float, acc: float, force_hof: bool = False) -> None:
        """Automatically back up user state and update live Hall of Fame in background if signed in."""
        if not self.cloud.is_signed_in:
            return
        snap = self.build_cloud_backup_snapshot()
        nickname = str(self.active_profile.get("name") or self.cloud.display_name or "Guest")
        tier = str(self.settings.get("course_tier", "starter"))
        badges = len(snap.get("badges", []))

        def _worker() -> None:
            try:
                self.cloud.save_user_backup(snap)
            except Exception:
                pass
            try:
                self.cloud.submit_hall_of_fame(
                    nickname=nickname,
                    tier=tier,
                    cpm=cpm,
                    acc=acc,
                    badges=badges,
                    golds=0,
                    force=force_hof,
                )
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def shutdown(self) -> None:
        try:
            self.db.create_backup(prefix="auto")
        except Exception:
            pass
        self.db.close()
