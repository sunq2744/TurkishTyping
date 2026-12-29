"""Repositories for profiles, dictionary, excluded words, sessions, mastery stats, and games."""

from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from core.turkish_text import analyze_word_metrics, normalize_tr, tr_lower
from database.db_manager import DatabaseManager


DEFAULT_PROFILE_SETTINGS: Dict[str, Any] = {
    "ui_language": "auto",
    "theme": "light",
    "physical_keyboard": "ansi",          # 'ansi' or 'iso'
    "input_mode": "internal_tr_q",        # 'internal_tr_q' or 'os_native'
    "typing_mode": "auto",                # 'accuracy_first', 'speed_first', 'auto'
    "keyboard_color_mode": "mastery",     # 'mastery', 'finger', 'scope', 'mono', 'hidden'
    "blind_level": 1,                     # 1: full, 2: next_only, 3: blank_caps, 4: hidden
    "blind_auto": True,
    "course_tier": "starter",             # 'starter'(80), 'beginner'(130), 'intermediate'(220), 'advanced'(300), 'master'(400)
    "custom_target_cpm": 0,               # 0 = use course_tier default; >0 = user override CPM
    "custom_target_acc": 0.0,             # 0.0 = use course_tier default; >0 = user override accuracy
    "activity_blind_phases": {},          # {'stage:activity_key': 1|4} auto-upgraded on Silver medal
    "activity_medals": {},                # {'stage:activity_key': {'medal': 'none'|'silver'|'gold', 'best_cpm': ..., 'best_acc': ..., 'attempts': ...}}
    "earned_tier_titles": [],             # graduated course tiers e.g. ['starter', 'beginner']
    "meaning_mode": "en",                 # 'off', 'en', 'ko', 'en_ko'
    "meaning_position": "beside",         # 'off', 'beside', 'below', 'current_only', 'after_done', 'hover'
    "meaning_font_size": 13,
    "meaning_opacity": 85,
    "sentence_translation": "off",        # 'off', 'en', 'ko', 'en_ko'
    "game_meaning_mode": "en",            # independent from general practice!
    "exclude_in_sentences": True,         # filter sentences containing excluded words
    "adaptive_weights": {"weak": 60, "normal": 30, "strong": 10},
    "instant_error_repeat": True,
    "bottom_row_min_ratio": 0.50,
    "graduation_accuracy": 98.0,
    "graduation_min_samples": 30,
    "graduation_streak": 3,
    "graduation_word_wpm": 20.0,
    "key_sound_theme": "clack_abs",       # 'silent' + 30 pleasant keystroke themes
    "error_sound_theme": "marimba_dip",   # 'silent' + 30 pleasant error earcon themes
    "key_sound_volume": 80,               # 0..100 (%)
    "error_sound_volume": 70,             # 0..100 (%)
    "sound_muted": False,                 # Global quick-mute toggle synced across sidebar/session/games
    "sfx_correct": True,
    "sfx_error": True,
    "sfx_game": True,
    "sfx_record": True,
    "animations": True,
    "animation_mode": "full",             # 'full', 'lightweight', 'off'
    "show_finger_guide": True,
    "finger_guide_style": "classic",      # 'classic' (simple bar guide ON) or 'off' (rainbow border always ON)
    "finger_guide_transparency": 45,      # 0% = solid opaque, 45% = natural translucent, 90% = very faint
    "mastery_color_transparency": 15,     # 0% = vivid accuracy colors, 85% = subtle tint (mirror of 100 - opacity)
    "mastery_color_opacity": 85,          # 15% .. 100% (higher = more opaque pastel color)
    "mastery_color_saturation": 90,       # 20% .. 160% (HSV saturation multiplier)
    "hide_speed_below_acc": True,         # Hide live speed when live accuracy < 95.00% (Default ON)
    "speed_unlock_accuracy": 95.0,
    "game_show_keyboard": True,           # Default ON per user request
    "game_show_hand": True,               # Default ON per user request
    "skip_profile_selector": False,       # Default False so User Selection Screen shows on launch
    "drill_char_count": 60,               # Default 60 keystrokes per key-position drill (30..100, step 10)
    "lesson_word_count": 18,              # Default 18 words per word practice bundle (5..80)
    "manual_space_advance": False,
    "game_resume_countdown": True,
    "window_geometry": None,
    "ui_font_family": "auto",             # 'auto' or verified system UI font
    "ui_font_bold": False,
    "font_family": "auto_mono",           # 'auto_mono' or verified zero-tofu typing font
    "typing_font_bold": False,
    "font_size": 22,
}


class RepositoryBundle:
    """Unified facade over profile, dictionary, session, mastery, wordbook, and game tables."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self._words_cache: Optional[List[Dict[str, Any]]] = None

    # ---------------- Profiles & Settings ----------------
    def ensure_default_profile(self, default_name: str = "기본 학습자") -> Dict[str, Any]:
        rows = self.list_profiles()
        if rows:
            return rows[0]
        return self.create_profile(default_name)

    def list_profiles(self) -> List[Dict[str, Any]]:
        cur = self.db.conn.execute("SELECT * FROM profiles ORDER BY last_active_at DESC, id ASC;")
        return [self._hydrate_profile(dict(r)) for r in cur.fetchall()]

    def get_profile(self, profile_id: int) -> Optional[Dict[str, Any]]:
        row = self.db.conn.execute("SELECT * FROM profiles WHERE id = ?;", (profile_id,)).fetchone()
        return self._hydrate_profile(dict(row)) if row else None

    def create_profile(self, name: str, settings_override: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = datetime.now().isoformat(timespec="seconds")
        merged = dict(DEFAULT_PROFILE_SETTINGS)
        if settings_override:
            merged.update(settings_override)
        with self.db.conn:
            cur = self.db.conn.execute(
                """
                INSERT INTO profiles(name, created_at, last_active_at, settings_json)
                VALUES (?, ?, ?, ?);
                """,
                (name.strip(), now, now, json.dumps(merged, ensure_ascii=False)),
            )
            pid = int(cur.lastrowid)
        return self.get_profile(pid)  # type: ignore[return-value]

    def update_profile_settings(self, profile_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
        prof = self.get_profile(profile_id)
        if not prof:
            raise ValueError(f"Profile {profile_id} not found")
        settings = dict(prof["settings"])
        settings.update(updates)
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                "UPDATE profiles SET settings_json = ?, last_active_at = ? WHERE id = ?;",
                (json.dumps(settings, ensure_ascii=False), now, profile_id),
            )
        return self.get_profile(profile_id)  # type: ignore[return-value]

    def update_profile_progress(
        self,
        profile_id: int,
        current_stage: Optional[int] = None,
        last_lesson_key: Optional[str] = None,
        daily_goal_minutes: Optional[int] = None,
        onboarding_done: Optional[bool] = None,
    ) -> None:
        prof = self.get_profile(profile_id)
        if not prof:
            return
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                """
                UPDATE profiles
                SET current_stage = ?,
                    last_lesson_key = ?,
                    daily_goal_minutes = ?,
                    onboarding_done = ?,
                    last_active_at = ?
                WHERE id = ?;
                """,
                (
                    current_stage if current_stage is not None else prof["current_stage"],
                    last_lesson_key if last_lesson_key is not None else prof["last_lesson_key"],
                    daily_goal_minutes if daily_goal_minutes is not None else prof["daily_goal_minutes"],
                    int(onboarding_done) if onboarding_done is not None else prof["onboarding_done"],
                    now,
                    profile_id,
                ),
            )

    def rename_profile(self, profile_id: int, new_name: str) -> Dict[str, Any]:
        cleaned = new_name.strip()
        if not cleaned:
            raise ValueError("empty_name")
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                "UPDATE profiles SET name = ?, last_active_at = ? WHERE id = ?;",
                (cleaned, now, profile_id),
            )
        return self.get_profile(profile_id)  # type: ignore[return-value]

    def delete_profile(self, profile_id: int) -> int:
        """Delete a profile (CASCADE cleans its isolated stats) and return the next active profile_id."""
        all_profs = self.list_profiles()
        if len(all_profs) <= 1:
            raise ValueError("cannot_delete_last_profile")
        with self.db.conn:
            self.db.conn.execute("DELETE FROM profiles WHERE id = ?;", (profile_id,))
        remaining = self.list_profiles()
        return int(remaining[0]["id"])

    def export_profile_backup(self, profile_id: int, target_path: Path) -> Path:
        """Export an isolated per-user JSON backup containing all stats, history, presets, and wordbook."""
        prof = self.get_profile(profile_id)
        if not prof:
            raise ValueError(f"Profile {profile_id} not found")

        tables = [
            "presets", "user_words", "favorite_words", "excluded_words", "word_stats",
            "sessions", "char_stats", "char_daily_history", "confusion_stats",
            "bigram_stats", "stage_progress", "game_records", "achievements",
        ]
        payload: Dict[str, Any] = {
            "backup_type": "turkish_typing_profile_v1.2",
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "profile": {k: v for k, v in prof.items() if k != "settings"},
            "settings": prof["settings"],
            "tables": {},
        }
        for tbl in tables:
            rows = self.db.conn.execute(f"SELECT * FROM {tbl} WHERE profile_id = ?;", (profile_id,)).fetchall()
            payload["tables"][tbl] = [dict(r) for r in rows]

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target_path

    def _hydrate_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(DEFAULT_PROFILE_SETTINGS)
        try:
            saved = json.loads(row.get("settings_json") or "{}")
            if isinstance(saved, dict):
                merged.update(saved)
        except json.JSONDecodeError:
            pass
        # v1.2 Theme consolidation: migrate legacy 'friendly' theme safely to 'light'
        if merged.get("theme") not in ("light", "dark"):
            merged["theme"] = "light"
        # v1.4 Migrate legacy finger_guide_opacity -> finger_guide_transparency cleanly
        if "finger_guide_opacity" in saved and "finger_guide_transparency" not in saved:
            try:
                merged["finger_guide_transparency"] = max(0, min(90, 100 - int(saved["finger_guide_opacity"])))
            except Exception:
                pass
        row["settings"] = merged
        return row

    # ---------------- Presets ----------------
    def save_preset(self, profile_id: int, name: str, config: Dict[str, Any]) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                """
                INSERT INTO presets(profile_id, name, config_json, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(profile_id, name) DO UPDATE SET config_json = excluded.config_json;
                """,
                (profile_id, name.strip(), json.dumps(config, ensure_ascii=False), now),
            )

    def list_presets(self, profile_id: int) -> List[Dict[str, Any]]:
        cur = self.db.conn.execute(
            "SELECT id, name, config_json, created_at FROM presets WHERE profile_id = ? ORDER BY name ASC;",
            (profile_id,),
        )
        out = []
        for r in cur.fetchall():
            d = dict(r)
            d["config"] = json.loads(d["config_json"])
            out.append(d)
        return out

    def delete_preset(self, profile_id: int, name: str) -> None:
        with self.db.conn:
            self.db.conn.execute("DELETE FROM presets WHERE profile_id = ? AND name = ?;", (profile_id, name))

    # ---------------- Dictionary & Sentences ----------------
    def get_dataset_metadata(self, key: str) -> Optional[str]:
        row = self.db.conn.execute("SELECT value FROM dataset_metadata WHERE key = ?;", (key,)).fetchone()
        return str(row["value"]) if row else None

    def set_dataset_metadata(self, key: str, value: str) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                """
                INSERT INTO dataset_metadata(key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at;
                """,
                (key, value, now),
            )

    def count_words(self) -> int:
        row = self.db.conn.execute("SELECT COUNT(*) AS c FROM words;").fetchone()
        return int(row["c"]) if row else 0

    def get_dataset_counts(self) -> Dict[str, int]:
        w_total = self.count_words()
        w_seed = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE data_tier = 'verified_seed';").fetchone()["c"]
        w_exp = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE data_tier = 'expanded';").fetchone()["c"]
        w_en = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE meaning_en != '';").fetchone()["c"]
        w_ko = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE meaning_ko != '';").fetchone()["c"]
        w_proper = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE is_proper = 1;").fetchone()["c"]
        w_loan = self.db.conn.execute("SELECT COUNT(*) AS c FROM words WHERE is_loanword = 1;").fetchone()["c"]
        s_total = self.db.conn.execute("SELECT COUNT(*) AS c FROM sentences;").fetchone()["c"]
        s_short = self.db.conn.execute("SELECT COUNT(*) AS c FROM sentences WHERE length_type = 'short';").fetchone()["c"]
        s_long = self.db.conn.execute("SELECT COUNT(*) AS c FROM sentences WHERE length_type = 'long';").fetchone()["c"]
        s_para = self.db.conn.execute("SELECT COUNT(*) AS c FROM sentences WHERE length_type = 'paragraph';").fetchone()["c"]
        return {
            "total_words": int(w_total),
            "seed_words": int(w_seed),
            "expanded_words": int(w_exp),
            "verified_en_words": int(w_en),
            "verified_ko_words": int(w_ko),
            "proper_nouns": int(w_proper),
            "loanwords": int(w_loan),
            "total_sentences": int(s_total),
            "short_sentences": int(s_short),
            "long_sentences": int(s_long),
            "paragraphs": int(s_para),
        }

    def bulk_upsert_words(self, entries: List[Dict[str, Any]]) -> int:
        rows_to_insert = []
        for item in entries:
            w = normalize_tr(item["word"].strip())
            if not w:
                continue
            if "row_class" in item and "bottom_ratio" in item and "unique_chars" in item:
                m = item
                char_counts_str = (
                    item["char_counts_json"]
                    if "char_counts_json" in item
                    else json.dumps(item.get("char_counts", {}), ensure_ascii=False)
                )
                fingers_str = (
                    item["fingers_json"]
                    if "fingers_json" in item
                    else json.dumps(item.get("fingers", {}), ensure_ascii=False)
                )
                has_loan = bool(item.get("is_loanword", 0))
            else:
                m = analyze_word_metrics(w)
                char_counts_str = json.dumps(m["char_counts"], ensure_ascii=False)
                fingers_str = json.dumps(m["fingers"], ensure_ascii=False)
                has_loan = m["has_loan_chars"]

            rows_to_insert.append((
                m["word"], m.get("normalized", w), int(m["length"]), m["case_type"], int(item.get("freq_rank", 50000)),
                item.get("meaning_en", ""), item.get("meaning_ko", ""),
                item.get("pos", "noun"), item.get("category", "daily"),
                int(item.get("is_loanword", has_loan)), int(item.get("is_proper", 0)),
                item.get("proper_type", ""), int(item.get("is_vulgar", 0)), int(item.get("is_rare", 0)),
                m["unique_chars"], char_counts_str,
                int(m["home_count"]), int(m["top_count"]), int(m["bottom_count"]),
                float(m["home_ratio"]), float(m["top_ratio"]), float(m["bottom_ratio"]),
                float(m["left_ratio"]), float(m["right_ratio"]), fingers_str,
                m["row_class"],
                item.get("source", "verified_seed"), item.get("license", "MIT/CC0-1.0"),
                item.get("data_tier", "verified_seed"),
            ))

        if not rows_to_insert:
            return 0

        with self.db.conn:
            self.db.conn.executemany(
                """
                INSERT INTO words(
                    word, normalized, length, case_type, freq_rank,
                    meaning_en, meaning_ko, pos, category, is_loanword, is_proper,
                    proper_type, is_vulgar, is_rare,
                    unique_chars, char_counts_json,
                    home_count, top_count, bottom_count,
                    home_ratio, top_ratio, bottom_ratio,
                    left_ratio, right_ratio, fingers_json, row_class,
                    source, license, data_tier
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(word) DO UPDATE SET
                    freq_rank = MIN(words.freq_rank, excluded.freq_rank),
                    meaning_en = CASE WHEN words.meaning_en != '' AND words.data_tier = 'verified_seed' THEN words.meaning_en
                                      WHEN excluded.meaning_en != '' THEN excluded.meaning_en
                                      ELSE words.meaning_en END,
                    meaning_ko = CASE WHEN words.meaning_ko != '' AND words.data_tier = 'verified_seed' THEN words.meaning_ko
                                      WHEN excluded.meaning_ko != '' THEN excluded.meaning_ko
                                      ELSE words.meaning_ko END,
                    is_vulgar = MAX(words.is_vulgar, excluded.is_vulgar),
                    is_proper = CASE WHEN words.data_tier = 'verified_seed' THEN words.is_proper ELSE excluded.is_proper END,
                    proper_type = CASE WHEN excluded.proper_type != '' THEN excluded.proper_type ELSE words.proper_type END,
                    is_rare = CASE WHEN words.data_tier = 'verified_seed' THEN 0 ELSE excluded.is_rare END,
                    row_class = excluded.row_class,
                    bottom_ratio = excluded.bottom_ratio;
                """,
                rows_to_insert,
            )
        self._words_cache = None
        return len(rows_to_insert)

    def bulk_upsert_sentences(self, entries: List[Dict[str, Any]]) -> int:
        rows_to_insert = []
        for item in entries:
            txt = normalize_tr(item["text_tr"].strip())
            if not txt:
                continue
            ltype = item.get("length_type")
            if not ltype:
                if len(txt) <= 60:
                    ltype = "short"
                elif len(txt) <= 155:
                    ltype = "long"
                else:
                    ltype = "paragraph"
            rows_to_insert.append((
                txt, ltype, len(txt),
                item.get("meaning_en", ""), item.get("meaning_ko", ""),
                item.get("category", "daily"),
                item.get("source", "verified_seed"), item.get("license", "MIT/CC0-1.0"),
            ))
        if not rows_to_insert:
            return 0
        with self.db.conn:
            self.db.conn.executemany(
                """
                INSERT INTO sentences(text_tr, length_type, char_length, meaning_en, meaning_ko, category, source, license)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(text_tr) DO UPDATE SET
                    meaning_en = CASE WHEN excluded.meaning_en != '' THEN excluded.meaning_en ELSE sentences.meaning_en END,
                    meaning_ko = CASE WHEN excluded.meaning_ko != '' THEN excluded.meaning_ko ELSE sentences.meaning_ko END,
                    length_type = excluded.length_type;
                """,
                rows_to_insert,
            )
        return len(rows_to_insert)

    def _ensure_words_cache(self) -> List[Dict[str, Any]]:
        if self._words_cache is None:
            cur = self.db.conn.execute(
                """
                SELECT word, length, freq_rank, meaning_en, meaning_ko, pos, category,
                       is_loanword, is_proper, proper_type, is_vulgar, is_rare,
                       bottom_ratio, row_class, data_tier
                FROM words
                WHERE is_vulgar = 0
                ORDER BY freq_rank ASC, id ASC;
                """
            )
            self._words_cache = [dict(r) for r in cur.fetchall()]
        return self._words_cache

    def query_words_pool(
        self,
        profile_id: int,
        include_user_words: bool = True,
        include_proper: bool = False,
        include_rare: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Return candidate words while strictly excluding:
        - vulgar/profane entries (`is_vulgar = 1` ALWAYS excluded)
        - proper nouns (`is_proper = 1` unless `include_proper=True`)
        - very rare/archaic entries (`is_rare = 1` unless `include_rare=True`)
        - profile's `excluded_words` (never deletes from `words` table)
        """
        excluded = self.get_excluded_words_set(profile_id)
        base_rows = self._ensure_words_cache()
        pool: List[Dict[str, Any]] = []
        seen: Set[str] = set()
        for d in base_rows:
            if not include_proper and d.get("is_proper"):
                continue
            if not include_rare and d.get("is_rare"):
                continue
            w_str = d["word"]
            if excluded and (w_str in excluded or tr_lower(w_str) in excluded):
                continue
            pool.append(d)
            seen.add(w_str)

        if include_user_words:
            for uw in self.list_user_words(profile_id):
                w = uw["word"]
                if w in excluded or tr_lower(w) in excluded or w in seen:
                    continue
                m = analyze_word_metrics(w)
                pool.append({
                    **m,
                    "freq_rank": 100,
                    "meaning_en": uw["meaning_en"],
                    "meaning_ko": uw["meaning_ko"],
                    "pos": "custom",
                    "category": uw["category"],
                    "is_loanword": int(m["has_loan_chars"]),
                    "is_proper": 0,
                    "proper_type": "",
                    "is_vulgar": 0,
                    "is_rare": 0,
                    "data_tier": "user_custom",
                })
        return pool

    def query_sentences(
        self,
        profile_id: int,
        length_type: Optional[str] = None,
        filter_excluded_words: bool = True,
    ) -> List[Dict[str, Any]]:
        if length_type:
            cur = self.db.conn.execute(
                "SELECT * FROM sentences WHERE length_type = ? ORDER BY id ASC;",
                (length_type,),
            )
        else:
            cur = self.db.conn.execute("SELECT * FROM sentences ORDER BY id ASC;")
        rows = [dict(r) for r in cur.fetchall()]
        if not filter_excluded_words:
            return rows
        excluded = self.get_excluded_words_set(profile_id)
        if not excluded:
            return rows
        filtered = []
        for r in rows:
            tokens = {
                tr_lower(tok.strip(".,!?;:\"'()[]{}"))
                for tok in r["text_tr"].split()
            }
            if tokens & excluded:
                continue
            filtered.append(r)
        return filtered

    def lookup_word_meanings(self, profile_id: int, words_list: List[str]) -> Dict[str, Dict[str, str]]:
        """Return verified meanings map `{word: {'en': ..., 'ko': ...}}` safely chunked against SQLITE_MAX_VARIABLE_NUMBER."""
        if not words_list:
            return {}
        result: Dict[str, Dict[str, str]] = {}
        params = list({w for w in words_list if w} | {tr_lower(w) for w in words_list if w})
        chunk_size = 800
        for i in range(0, len(params), chunk_size):
            batch = params[i : i + chunk_size]
            ph = ",".join("?" for _ in batch)
            for r in self.db.conn.execute(
                f"SELECT word, meaning_en, meaning_ko FROM words WHERE word IN ({ph});", batch
            ).fetchall():
                result[r["word"]] = {"en": r["meaning_en"], "ko": r["meaning_ko"]}
                result[tr_lower(r["word"])] = {"en": r["meaning_en"], "ko": r["meaning_ko"]}

        unique_words = list({w for w in words_list if w})
        for i in range(0, len(unique_words), chunk_size):
            batch = unique_words[i : i + chunk_size]
            ph = ",".join("?" for _ in batch)
            for r in self.db.conn.execute(
                f"SELECT word, meaning_en, meaning_ko FROM user_words WHERE profile_id = ? AND word IN ({ph});",
                [profile_id, *batch],
            ).fetchall():
                result[r["word"]] = {"en": r["meaning_en"], "ko": r["meaning_ko"]}
        return result

    # ---------------- Wordbook: Favorites, Excluded Words, Custom Words ----------------
    def add_excluded_word(self, profile_id: int, word: str, reason: str = "") -> None:
        w = normalize_tr(word.strip())
        if not w:
            return
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                """
                INSERT INTO excluded_words(profile_id, word, reason, excluded_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(profile_id, word) DO UPDATE SET reason = excluded.reason, excluded_at = excluded.excluded_at;
                """,
                (profile_id, w, reason, now),
            )

    def remove_excluded_word(self, profile_id: int, word: str) -> None:
        w = normalize_tr(word.strip())
        with self.db.conn:
            self.db.conn.execute(
                "DELETE FROM excluded_words WHERE profile_id = ? AND (word = ? OR word = ?);",
                (profile_id, w, tr_lower(w)),
            )

    def list_excluded_words(self, profile_id: int, search_query: str = "") -> List[Dict[str, Any]]:
        cur = self.db.conn.execute(
            "SELECT word, reason, excluded_at FROM excluded_words WHERE profile_id = ? ORDER BY excluded_at DESC;",
            (profile_id,),
        )
        items = [dict(r) for r in cur.fetchall()]
        if search_query.strip():
            q = tr_lower(search_query.strip())
            items = [it for it in items if q in tr_lower(it["word"])]
        return items

    def get_excluded_words_set(self, profile_id: int) -> Set[str]:
        cur = self.db.conn.execute("SELECT word FROM excluded_words WHERE profile_id = ?;", (profile_id,))
        out: Set[str] = set()
        for r in cur.fetchall():
            out.add(r["word"])
            out.add(tr_lower(r["word"]))
        return out

    def toggle_favorite_word(self, profile_id: int, word: str) -> bool:
        w = normalize_tr(word.strip())
        exists = self.db.conn.execute(
            "SELECT 1 FROM favorite_words WHERE profile_id = ? AND word = ?;",
            (profile_id, w),
        ).fetchone()
        with self.db.conn:
            if exists:
                self.db.conn.execute("DELETE FROM favorite_words WHERE profile_id = ? AND word = ?;", (profile_id, w))
                return False
            self.db.conn.execute(
                "INSERT INTO favorite_words(profile_id, word, added_at) VALUES (?, ?, ?);",
                (profile_id, w, datetime.now().isoformat(timespec="seconds")),
            )
            return True

    def list_favorite_words(self, profile_id: int, respect_exclusions: bool = True) -> List[str]:
        cur = self.db.conn.execute(
            "SELECT word FROM favorite_words WHERE profile_id = ? ORDER BY added_at DESC;",
            (profile_id,),
        )
        favs = [r["word"] for r in cur.fetchall()]
        if respect_exclusions:
            excl = self.get_excluded_words_set(profile_id)
            favs = [w for w in favs if w not in excl and tr_lower(w) not in excl]
        return favs

    def add_user_word(
        self, profile_id: int, word: str, meaning_en: str = "", meaning_ko: str = "", category: str = "custom"
    ) -> Tuple[bool, str]:
        """Add custom word to personal wordbook with automatic duplicate detection within profile user_words."""
        w = normalize_tr(word.strip())
        if not w:
            return False, "empty"
        dup_user = self.db.conn.execute(
            "SELECT 1 FROM user_words WHERE profile_id = ? AND word = ?;", (profile_id, w)
        ).fetchone()
        if dup_user:
            return False, "duplicate"
        with self.db.conn:
            self.db.conn.execute(
                """
                INSERT INTO user_words(profile_id, word, meaning_en, meaning_ko, category, created_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (profile_id, w, meaning_en.strip(), meaning_ko.strip(), category, datetime.now().isoformat(timespec="seconds")),
            )
        return True, "added"

    def list_user_words(self, profile_id: int) -> List[Dict[str, Any]]:
        cur = self.db.conn.execute(
            "SELECT * FROM user_words WHERE profile_id = ? ORDER BY created_at DESC;",
            (profile_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    def update_user_word(
        self, profile_id: int, old_word: str, new_word: str, meaning_en: str = "", meaning_ko: str = ""
    ) -> bool:
        ow = normalize_tr(old_word.strip())
        nw = normalize_tr(new_word.strip())
        if not ow or not nw:
            return False
        if nw != ow:
            dup = self.db.conn.execute(
                "SELECT 1 FROM user_words WHERE profile_id = ? AND word = ?;", (profile_id, nw)
            ).fetchone()
            if dup:
                return False
        with self.db.conn:
            self.db.conn.execute(
                "UPDATE user_words SET word = ?, meaning_en = ?, meaning_ko = ? WHERE profile_id = ? AND word = ?;",
                (nw, meaning_en.strip(), meaning_ko.strip(), profile_id, ow),
            )
        self._words_cache = None
        return True

    def delete_user_word(self, profile_id: int, word: str) -> None:
        w = normalize_tr(word.strip())
        with self.db.conn:
            self.db.conn.execute("DELETE FROM user_words WHERE profile_id = ? AND word = ?;", (profile_id, w))
        self._words_cache = None

    def record_word_practice(self, profile_id: int, word_outcomes: List[Tuple[str, bool]]) -> None:
        """Record word-level practice counts and mistake history."""
        now = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            for raw_w, is_perfect in word_outcomes:
                w = normalize_tr(raw_w.strip(".,!?;:\"'()[]{} "))
                if not w:
                    continue
                self.db.conn.execute(
                    """
                    INSERT INTO word_stats(profile_id, word, attempts, perfect_count, error_count, last_practiced_at)
                    VALUES (?, ?, 1, ?, ?, ?)
                    ON CONFLICT(profile_id, word) DO UPDATE SET
                        attempts = word_stats.attempts + 1,
                        perfect_count = word_stats.perfect_count + excluded.perfect_count,
                        error_count = word_stats.error_count + excluded.error_count,
                        last_practiced_at = excluded.last_practiced_at;
                    """,
                    (profile_id, w, 1 if is_perfect else 0, 0 if is_perfect else 1, now),
                )

    def list_word_stats(self, profile_id: int, order_by: str = "recent", limit: int = 100) -> List[Dict[str, Any]]:
        order_sql = "last_practiced_at DESC" if order_by == "recent" else "error_count DESC, attempts DESC"
        cur = self.db.conn.execute(
            f"SELECT * FROM word_stats WHERE profile_id = ? ORDER BY {order_sql} LIMIT ?;",
            (profile_id, limit),
        )
        excl = self.get_excluded_words_set(profile_id)
        out = []
        for r in cur.fetchall():
            d = dict(r)
            d["is_excluded"] = d["word"] in excl or tr_lower(d["word"]) in excl
            out.append(d)
        return out

    def export_wordbook_csv(self, profile_id: int, path: Path, encoding: str = "utf-8-sig") -> int:
        """Export user words, favorites, and word practice counts cleanly in UTF-8 (with BOM default for Excel)."""
        favs = set(self.list_favorite_words(profile_id, respect_exclusions=False))
        excl = self.get_excluded_words_set(profile_id)
        custom = {u["word"]: u for u in self.list_user_words(profile_id)}
        stats = {s["word"]: s for s in self.list_word_stats(profile_id, limit=10000)}
        all_words = sorted(set(favs) | set(custom.keys()) | set(stats.keys()))
        meanings = self.lookup_word_meanings(profile_id, all_words)

        count = 0
        with open(path, "w", encoding=encoding, newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["word", "meaning_en", "meaning_ko", "favorite", "excluded", "attempts", "error_count"])
            for w in all_words:
                m = meanings.get(w, {"en": "", "ko": ""})
                st = stats.get(w, {"attempts": 0, "error_count": 0})
                writer.writerow([
                    w,
                    m.get("en", ""),
                    m.get("ko", ""),
                    1 if w in favs else 0,
                    1 if (w in excl or tr_lower(w) in excl) else 0,
                    st["attempts"],
                    st["error_count"],
                ])
                count += 1
        return count

    def import_wordbook_csv(self, profile_id: int, path: Path) -> Tuple[int, int]:
        """Import CSV wordbook with UTF-8 / Windows-1254 fallback and duplicate detection."""
        raw_bytes = path.read_bytes()
        text = None
        for enc in ("utf-8-sig", "utf-8", "cp1254"):
            try:
                text = raw_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValueError("Unsupported CSV encoding (expected UTF-8 or Windows-1254)")

        added = 0
        skipped = 0
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            w = normalize_tr((row.get("word") or "").strip())
            if not w:
                continue
            en = (row.get("meaning_en") or "").strip()
            ko = (row.get("meaning_ko") or "").strip()
            ok, _ = self.add_user_word(profile_id, w, en, ko)
            if ok:
                added += 1
            else:
                skipped += 1
            if str(row.get("favorite", "0")).strip() in ("1", "true", "True"):
                if w not in self.list_favorite_words(profile_id, respect_exclusions=False):
                    self.toggle_favorite_word(profile_id, w)
            if str(row.get("excluded", "0")).strip() in ("1", "true", "True"):
                self.add_excluded_word(profile_id, w, "csv_import")
        return added, skipped

    # ---------------- Sessions, Char Mastery, Confusions, Games & Stats ----------------
    def record_completed_session(
        self,
        profile_id: int,
        mode: str,
        sub_mode: str,
        metrics: Any,
        stage_no: Optional[int] = None,
        prompt_snapshot: str = "",
    ) -> Tuple[int, List[str]]:
        """
        Persist session metrics, update character mastery, daily history, confusions, bigrams,
        streak days, and unlock eligible achievements atomically.
        Returns (session_id, newly_unlocked_achievements).
        """
        from core.error_analyzer import ErrorAnalyzer
        from core.mastery_engine import compute_reaction_summary, evaluate_char_mastery

        prof = self.get_profile(profile_id)
        settings = prof["settings"] if prof else DEFAULT_PROFILE_SETTINGS
        now_dt = datetime.now()
        now_iso = now_dt.isoformat(timespec="seconds")
        today_str = now_dt.date().isoformat()
        started_iso = (now_dt - timedelta(milliseconds=float(metrics.active_ms + metrics.paused_ms))).isoformat(timespec="seconds")

        summary = ErrorAnalyzer.summarize_events(metrics.char_events)
        grad_acc = float(settings.get("graduation_accuracy", 98.0))
        grad_samples = int(settings.get("graduation_min_samples", 30))
        grad_streak = int(settings.get("graduation_streak", 3))

        with self.db.conn:
            cur = self.db.conn.execute(
                """
                INSERT INTO sessions(
                    profile_id, mode, sub_mode, stage_no, started_at, ended_at,
                    active_ms, paused_ms, total_keystrokes, correct_keystrokes,
                    error_keystrokes, correction_count, first_accuracy, final_accuracy,
                    wpm, cpm, prompt_hash, prompt_snapshot
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    profile_id, mode, sub_mode, stage_no, started_iso, now_iso,
                    metrics.active_ms, metrics.paused_ms,
                    metrics.total_keystrokes, metrics.correct_keystrokes,
                    metrics.error_keystrokes, metrics.correction_count,
                    metrics.first_accuracy, metrics.final_accuracy,
                    metrics.wpm, metrics.cpm,
                    metrics.prompt_hash, prompt_snapshot[:2000],
                ),
            )
            session_id = int(cur.lastrowid)

            # Update daily streak
            if prof:
                last_d = prof.get("last_practice_date") or ""
                streak = int(prof.get("streak_days") or 0)
                if last_d == today_str:
                    new_streak = max(1, streak)
                else:
                    try:
                        prev_date = date.fromisoformat(last_d)
                        new_streak = streak + 1 if (now_dt.date() - prev_date).days == 1 else 1
                    except ValueError:
                        new_streak = 1
                self.db.conn.execute(
                    "UPDATE profiles SET streak_days = ?, last_practice_date = ?, last_active_at = ? WHERE id = ?;",
                    (new_streak, today_str, now_iso, profile_id),
                )

            # Update per-character long-term mastery & daily history
            for ch, cdata in summary["char_summary"].items():
                existing = self.db.conn.execute(
                    "SELECT * FROM char_stats WHERE profile_id = ? AND target_char = ?;",
                    (profile_id, ch),
                ).fetchone()
                prev_attempts = int(existing["attempts"]) if existing else 0
                prev_correct = int(existing["correct"]) if existing else 0
                prev_errors = int(existing["errors"]) if existing else 0
                prev_total_ms = float(existing["total_reaction_ms"]) if existing else 0.0
                prev_streak = int(existing["recent_pass_streak"]) if existing else 0
                try:
                    prev_samples = json.loads(existing["reaction_samples_json"]) if existing else []
                except json.JSONDecodeError:
                    prev_samples = []

                new_attempts = prev_attempts + int(cdata["attempts"])
                new_correct = prev_correct + int(cdata["correct"])
                new_errors = prev_errors + int(cdata["errors"])
                added_reactions = [round(float(x), 1) for x in cdata["reactions"]]
                new_total_ms = prev_total_ms + sum(added_reactions)
                merged_samples = (prev_samples + added_reactions)[-60:]

                sess_char_acc = (cdata["correct"] / max(1, cdata["attempts"])) * 100.0
                if cdata["attempts"] >= 3:
                    new_pass_streak = (prev_streak + 1) if sess_char_acc >= grad_acc else 0
                else:
                    new_pass_streak = prev_streak

                lvl, m_score, grad = evaluate_char_mastery(
                    attempts=new_attempts,
                    correct=new_correct,
                    reaction_samples=merged_samples,
                    grad_accuracy=grad_acc,
                    grad_min_samples=grad_samples,
                    recent_pass_streak=new_pass_streak,
                    grad_streak=grad_streak,
                )

                self.db.conn.execute(
                    """
                    INSERT INTO char_stats(
                        profile_id, target_char, attempts, correct, errors,
                        total_reaction_ms, reaction_samples_json, recent_pass_streak,
                        mastery_level, mastery_score, graduated, last_practiced_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, target_char) DO UPDATE SET
                        attempts = excluded.attempts,
                        correct = excluded.correct,
                        errors = excluded.errors,
                        total_reaction_ms = excluded.total_reaction_ms,
                        reaction_samples_json = excluded.reaction_samples_json,
                        recent_pass_streak = excluded.recent_pass_streak,
                        mastery_level = excluded.mastery_level,
                        mastery_score = excluded.mastery_score,
                        graduated = excluded.graduated,
                        last_practiced_at = excluded.last_practiced_at;
                    """,
                    (
                        profile_id, ch, new_attempts, new_correct, new_errors,
                        round(new_total_ms, 1), json.dumps(merged_samples),
                        new_pass_streak, lvl, m_score, int(grad), now_iso,
                    ),
                )

                day_avg_ms = compute_reaction_summary(added_reactions)["mean_ms"]
                self.db.conn.execute(
                    """
                    INSERT INTO char_daily_history(profile_id, practice_date, target_char, attempts, errors, avg_reaction_ms)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, practice_date, target_char) DO UPDATE SET
                        avg_reaction_ms = CASE
                            WHEN (char_daily_history.attempts + excluded.attempts) > 0
                            THEN ((char_daily_history.avg_reaction_ms * char_daily_history.attempts) + (excluded.avg_reaction_ms * excluded.attempts))
                                 / (char_daily_history.attempts + excluded.attempts)
                            ELSE 0.0
                        END,
                        attempts = char_daily_history.attempts + excluded.attempts,
                        errors = char_daily_history.errors + excluded.errors;
                    """,
                    (profile_id, today_str, ch, cdata["attempts"], cdata["errors"], day_avg_ms),
                )

            # Update confusion matrix
            for (exp_c, typ_c), cnt in summary["confusions"].items():
                self.db.conn.execute(
                    """
                    INSERT INTO confusion_stats(profile_id, expected_char, typed_char, count, last_occurred_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, expected_char, typed_char) DO UPDATE SET
                        count = confusion_stats.count + excluded.count,
                        last_occurred_at = excluded.last_occurred_at;
                    """,
                    (profile_id, exp_c, typ_c, cnt, now_iso),
                )

            # Update bigram intervals
            for bg, bdata in summary["bigrams"].items():
                self.db.conn.execute(
                    """
                    INSERT INTO bigram_stats(profile_id, bigram, attempts, errors, total_interval_ms)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, bigram) DO UPDATE SET
                        attempts = bigram_stats.attempts + excluded.attempts,
                        errors = bigram_stats.errors + excluded.errors,
                        total_interval_ms = bigram_stats.total_interval_ms + excluded.total_interval_ms;
                    """,
                    (profile_id, bg, bdata["attempts"], bdata["errors"], round(bdata["total_ms"], 1)),
                )

        unlocked = self._evaluate_achievements(profile_id, metrics, mode)
        return session_id, unlocked

    def _evaluate_achievements(self, profile_id: int, metrics: Any, mode: str) -> List[str]:
        existing = {
            r["achievement_code"]
            for r in self.db.conn.execute("SELECT achievement_code FROM achievements WHERE profile_id = ?;", (profile_id,)).fetchall()
        }
        prof = self.get_profile(profile_id)
        settings = prof["settings"] if prof else {}
        cpm = float(metrics.cpm)
        candidates: List[str] = ["first_step"]

        # Legacy + Speed & Accuracy Balance Badges
        if metrics.wpm >= 30.0 and metrics.final_accuracy >= 95.0:
            candidates.append("speed_30wpm")
        if metrics.wpm >= 50.0 and metrics.final_accuracy >= 96.0:
            candidates.append("speed_50wpm")
        if cpm >= 200.0 and metrics.final_accuracy >= 97.0:
            candidates.append("speed_200cpm")
        if cpm >= 250.0 and metrics.final_accuracy >= 98.0:
            candidates.append("speed_250cpm")
        if cpm >= 300.0 and metrics.final_accuracy >= 98.0:
            candidates.append("speed_300cpm")

        # Precision & Zero-Error Badges
        if metrics.total_keystrokes >= 40 and metrics.first_accuracy >= 99.0:
            candidates.append("precision_99")
        if metrics.total_keystrokes >= 50 and metrics.final_accuracy >= 100.0 and metrics.error_keystrokes == 0:
            candidates.append("perfect_100")

        # Game Badges
        if mode == "game":
            candidates.append("first_game")
        game_types_played = self.db.conn.execute(
            "SELECT COUNT(DISTINCT game_type) FROM game_records WHERE profile_id = ?;", (profile_id,)
        ).fetchone()[0]
        if int(game_types_played or 0) >= 5:
            candidates.append("game_allrounder")
        max_game_combo = self.db.conn.execute(
            "SELECT COALESCE(MAX(max_combo), 0) FROM game_records WHERE profile_id = ?;", (profile_id,)
        ).fetchone()[0]
        if int(max_game_combo or 0) >= 50:
            candidates.append("game_combo_50")

        # Streak, Effort & Time Badges
        streak_days = int(prof.get("streak_days", 0)) if prof else 0
        if streak_days >= 3:
            candidates.append("streak_3days")
        if streak_days >= 7:
            candidates.append("streak_7days")
        if streak_days >= 30:
            candidates.append("streak_30days")

        tot_row = self.db.conn.execute(
            "SELECT COALESCE(SUM(total_keystrokes), 0), COALESCE(SUM(active_ms), 0) FROM sessions WHERE profile_id = ?;",
            (profile_id,),
        ).fetchone()
        tot_keys = int(tot_row[0] or 0)
        tot_active_sec = float(tot_row[1] or 0.0) / 1000.0
        if tot_active_sec >= 3600.0:
            candidates.append("time_1h")
        if tot_keys >= 10000:
            candidates.append("keystrokes_10k")

        # Medal-derived Badges (Blind mastery, Bonus Symbols, Grit Retry, Tier Graduation)
        medals = settings.get("activity_medals") or {}
        gold_count = sum(1 for v in medals.values() if isinstance(v, dict) and v.get("medal") == "gold")
        if gold_count >= 10:
            candidates.append("blind_10")
        if any(isinstance(v, dict) and v.get("medal") == "gold" and int(v.get("attempts", 0)) >= 5 for v in medals.values()):
            candidates.append("grit_retry_5")

        bonus_keys = ("10:s10_upper", "10:s10_num", "10:s10_altgr", "10:s10_test")
        if all((medals.get(k) or {}).get("medal") == "gold" for k in bonus_keys):
            candidates.append("bonus_symbols_master")

        for t_code in (settings.get("earned_tier_titles") or []):
            candidates.append(f"tier_{t_code}_grad")

        # Character-level Mastery Badges (Zero Weak Keys & Turkish 7-Key Artisan)
        cmap = self.get_char_stats_map(profile_id)
        tr7 = ("ç", "ğ", "ı", "i", "ö", "ş", "ü")
        if all(
            ch in cmap and cmap[ch]["attempts"] >= 15 and (cmap[ch]["correct"] / max(1, cmap[ch]["attempts"])) * 100.0 >= 97.0
            for ch in tr7
        ):
            candidates.append("tr_special_artisan")
        from core.turkish_text import ALL_TR_Q_LETTERS
        if all(
            ch in cmap and cmap[ch]["attempts"] >= 10 and (cmap[ch]["correct"] / max(1, cmap[ch]["attempts"])) * 100.0 >= 95.0
            for ch in ALL_TR_Q_LETTERS
        ):
            candidates.append("zero_weak_keys")

        newly: List[str] = []
        now_iso = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            for code in candidates:
                if code not in existing:
                    self.db.conn.execute(
                        "INSERT INTO achievements(profile_id, achievement_code, unlocked_at) VALUES (?, ?, ?);",
                        (profile_id, code, now_iso),
                    )
                    newly.append(code)
                    existing.add(code)
        return newly

    def list_achievements(self, profile_id: int) -> List[Dict[str, Any]]:
        cur = self.db.conn.execute(
            "SELECT achievement_code, unlocked_at FROM achievements WHERE profile_id = ? ORDER BY unlocked_at DESC;",
            (profile_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    def get_char_stats_map(self, profile_id: int) -> Dict[str, Dict[str, Any]]:
        from core.mastery_engine import compute_reaction_summary

        cur = self.db.conn.execute("SELECT * FROM char_stats WHERE profile_id = ?;", (profile_id,))
        out: Dict[str, Dict[str, Any]] = {}
        for r in cur.fetchall():
            d = dict(r)
            try:
                samples = json.loads(d.get("reaction_samples_json") or "[]")
            except json.JSONDecodeError:
                samples = []
            d["reaction_samples"] = samples
            rx = compute_reaction_summary(samples)
            d["mean_ms"] = rx["mean_ms"]
            d["median_ms"] = rx["median_ms"]
            d["accuracy"] = round((d["correct"] / max(1, d["attempts"])) * 100.0, 2)
            out[d["target_char"]] = d
        return out

    def get_char_period_delta(self, profile_id: int, target_char: str, days: int = 7) -> Dict[str, float]:
        """Calculate accuracy & reaction trend over the last `days` days."""
        since = (date.today() - timedelta(days=days)).isoformat()
        rows = self.db.conn.execute(
            """
            SELECT practice_date, attempts, errors, avg_reaction_ms
            FROM char_daily_history
            WHERE profile_id = ? AND target_char = ? AND practice_date >= ?
            ORDER BY practice_date ASC;
            """,
            (profile_id, target_char, since),
        ).fetchall()
        if not rows:
            return {"attempts": 0, "accuracy": 0.0, "acc_delta": 0.0}
        tot_att = sum(int(r["attempts"]) for r in rows)
        tot_err = sum(int(r["errors"]) for r in rows)
        overall_acc = ((tot_att - tot_err) / max(1, tot_att)) * 100.0
        first_acc = ((rows[0]["attempts"] - rows[0]["errors"]) / max(1, rows[0]["attempts"])) * 100.0
        last_acc = ((rows[-1]["attempts"] - rows[-1]["errors"]) / max(1, rows[-1]["attempts"])) * 100.0
        return {
            "attempts": tot_att,
            "accuracy": round(overall_acc, 1),
            "acc_delta": round(last_acc - first_acc, 1),
        }

    def get_confusion_pairs(self, profile_id: int, expected_char: Optional[str] = None, limit: int = 15) -> List[Dict[str, Any]]:
        if expected_char:
            cur = self.db.conn.execute(
                """
                SELECT expected_char, typed_char, count, last_occurred_at
                FROM confusion_stats
                WHERE profile_id = ? AND (expected_char = ? OR LOWER(expected_char) = ?)
                ORDER BY count DESC LIMIT ?;
                """,
                (profile_id, expected_char, tr_lower(expected_char), limit),
            )
        else:
            cur = self.db.conn.execute(
                """
                SELECT expected_char, typed_char, count, last_occurred_at
                FROM confusion_stats
                WHERE profile_id = ?
                ORDER BY count DESC LIMIT ?;
                """,
                (profile_id, limit),
            )
        return [dict(r) for r in cur.fetchall()]

    def record_stage_attempt(
        self, profile_id: int, stage_no: int, activity_key: str, wpm: float, accuracy: float, passed: bool
    ) -> Dict[str, Any]:
        prof = self.get_profile(profile_id)
        grad_streak_req = int(prof["settings"].get("graduation_streak", 3)) if prof else 3
        existing = self.db.conn.execute(
            "SELECT * FROM stage_progress WHERE profile_id = ? AND stage_no = ?;",
            (profile_id, stage_no),
        ).fetchone()

        acts: List[str] = []
        best_wpm = wpm
        best_acc = accuracy
        streak = 1 if passed else 0
        graduated = 0
        if existing:
            try:
                acts = json.loads(existing["completed_activities_json"] or "[]")
            except json.JSONDecodeError:
                acts = []
            best_wpm = max(float(existing["best_wpm"]), wpm)
            best_acc = max(float(existing["best_accuracy"]), accuracy)
            streak = (int(existing["pass_streak"]) + 1) if passed else 0
            graduated = int(existing["graduated"])

        if passed and activity_key not in acts:
            acts.append(activity_key)
        if streak >= grad_streak_req or (passed and len(acts) >= 3):
            graduated = 1

        now_iso = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            self.db.conn.execute(
                """
                INSERT INTO stage_progress(profile_id, stage_no, completed_activities_json, best_wpm, best_accuracy, pass_streak, graduated, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(profile_id, stage_no) DO UPDATE SET
                    completed_activities_json = excluded.completed_activities_json,
                    best_wpm = excluded.best_wpm,
                    best_accuracy = excluded.best_accuracy,
                    pass_streak = excluded.pass_streak,
                    graduated = excluded.graduated,
                    updated_at = excluded.updated_at;
                """,
                (profile_id, stage_no, json.dumps(acts), round(best_wpm, 2), round(best_acc, 2), streak, graduated, now_iso),
            )
        return {"stage_no": stage_no, "graduated": bool(graduated), "best_wpm": best_wpm, "best_accuracy": best_acc}

    def get_stage_progress_map(self, profile_id: int) -> Dict[int, Dict[str, Any]]:
        cur = self.db.conn.execute("SELECT * FROM stage_progress WHERE profile_id = ?;", (profile_id,))
        out: Dict[int, Dict[str, Any]] = {}
        for r in cur.fetchall():
            d = dict(r)
            try:
                d["completed_activities"] = json.loads(d.get("completed_activities_json") or "[]")
            except json.JSONDecodeError:
                d["completed_activities"] = []
            out[int(d["stage_no"])] = d
        return out

    def record_game_result(
        self,
        profile_id: int,
        game_type: str,
        condition_key: str,
        score: int,
        words_cleared: int,
        chars_correct: int,
        accuracy: float,
        max_combo: int,
        wpm: float,
        avg_target_reaction_ms: float,
        metrics: Any,
        ghost_timeline: Optional[List[float]] = None,
    ) -> Tuple[int, bool]:
        """
        Save condition-isolated game score AND integrate all keystroke events into unified mastery!
        Returns (record_id, is_new_best_for_condition).
        """
        prev_best_row = self.db.conn.execute(
            "SELECT COALESCE(MAX(score), -1) AS m FROM game_records WHERE profile_id = ? AND game_type = ? AND condition_key = ?;",
            (profile_id, game_type, condition_key),
        ).fetchone()
        prev_best = int(prev_best_row["m"]) if prev_best_row else -1
        is_new_best = score > prev_best

        now_iso = datetime.now().isoformat(timespec="seconds")
        with self.db.conn:
            cur = self.db.conn.execute(
                """
                INSERT INTO game_records(
                    profile_id, game_type, condition_key, score, words_cleared,
                    chars_correct, accuracy, max_combo, wpm, avg_target_reaction_ms,
                    ghost_timeline_json, played_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    profile_id, game_type, condition_key, int(score), int(words_cleared),
                    int(chars_correct), round(accuracy, 2), int(max_combo), round(wpm, 2),
                    round(avg_target_reaction_ms, 1), json.dumps(ghost_timeline or []), now_iso,
                ),
            )
            rec_id = int(cur.lastrowid)

        # Integrate game typing events into unified session & character mastery stats!
        if metrics and getattr(metrics, "total_keystrokes", 0) > 0:
            self.record_completed_session(
                profile_id=profile_id,
                mode="game",
                sub_mode=f"{game_type}:{condition_key}",
                metrics=metrics,
            )
        return rec_id, is_new_best

    def record_partial_game_keystrokes(
        self,
        profile_id: int,
        game_type: str,
        condition_key: str,
        metrics: Any,
        word_outcomes: Optional[List[Tuple[str, bool]]] = None,
    ) -> None:
        """Save partial game typing data (>= 8 keystrokes on quit/restart) into unified mastery & word stats."""
        if metrics and getattr(metrics, "total_keystrokes", 0) >= 8:
            self.record_completed_session(
                profile_id=profile_id,
                mode="game",
                sub_mode=f"partial:{game_type}:{condition_key}",
                metrics=metrics,
            )
        if word_outcomes:
            self.record_word_practice(profile_id, word_outcomes)

    def get_game_summary(self, profile_id: int) -> Dict[str, Any]:
        row = self.db.conn.execute(
            """
            SELECT COUNT(*) AS cnt,
                   COALESCE(MAX(max_combo), 0) AS best_combo,
                   COALESCE(AVG(NULLIF(avg_target_reaction_ms, 0)), 0.0) AS avg_rx,
                   COALESCE(MAX(score), 0) AS top_score
            FROM game_records
            WHERE profile_id = ?;
            """,
            (profile_id,),
        ).fetchone()
        return {
            "games_played": int(row["cnt"]) if row else 0,
            "best_combo": int(row["best_combo"]) if row else 0,
            "avg_reaction_ms": round(float(row["avg_rx"]), 0) if row else 0.0,
            "top_score": int(row["top_score"]) if row else 0,
        }

    def get_best_game_record(self, profile_id: int, game_type: str, condition_key: str) -> Optional[Dict[str, Any]]:
        row = self.db.conn.execute(
            """
            SELECT * FROM game_records
            WHERE profile_id = ? AND game_type = ? AND condition_key = ?
            ORDER BY score DESC, wpm DESC LIMIT 1;
            """,
            (profile_id, game_type, condition_key),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["ghost_timeline"] = json.loads(d.get("ghost_timeline_json") or "[]")
        except json.JSONDecodeError:
            d["ghost_timeline"] = []
        return d

    def list_sessions(
        self,
        profile_id: int,
        days_filter: Optional[int] = None,
        limit: int = 200,
        mode_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["profile_id = ?"]
        params: List[Any] = [profile_id]
        if days_filter is not None:
            since = (date.today() - timedelta(days=days_filter)).isoformat()
            clauses.append("started_at >= ?")
            params.append(since)
        if mode_filter == "game":
            clauses.append("mode = 'game'")
        elif mode_filter == "practice":
            clauses.append("mode != 'game'")
        params.append(limit)
        sql = f"SELECT * FROM sessions WHERE {' AND '.join(clauses)} ORDER BY id ASC LIMIT ?;"
        return [dict(r) for r in self.db.conn.execute(sql, params).fetchall()]

    def get_total_practice_minutes(self, profile_id: int) -> float:
        row = self.db.conn.execute(
            "SELECT COALESCE(SUM(active_ms), 0.0) AS ms FROM sessions WHERE profile_id = ?;",
            (profile_id,),
        ).fetchone()
        return round(float(row["ms"]) / 60000.0, 1) if row else 0.0

    def get_today_practice_minutes(self, profile_id: int) -> float:
        today_prefix = date.today().isoformat()
        row = self.db.conn.execute(
            "SELECT COALESCE(SUM(active_ms), 0.0) AS ms FROM sessions WHERE profile_id = ? AND started_at LIKE ?;",
            (profile_id, f"{today_prefix}%"),
        ).fetchone()
        return round(float(row["ms"]) / 60000.0, 1) if row else 0.0

    def export_statistics_csv(self, profile_id: int, path: Path, encoding: str = "utf-8-sig") -> int:
        """Export character mastery statistics cleanly in UTF-8 with BOM (Turkish-safe)."""
        cmap = self.get_char_stats_map(profile_id)
        count = 0
        with open(path, "w", encoding=encoding, newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "character", "attempts", "correct", "errors", "accuracy_pct",
                "mean_reaction_ms", "median_reaction_ms", "mastery_level", "mastery_score",
                "graduated", "last_practiced_at",
            ])
            for ch in sorted(cmap.keys()):
                st = cmap[ch]
                writer.writerow([
                    ch, st["attempts"], st["correct"], st["errors"], st["accuracy"],
                    st["mean_ms"], st["median_ms"], st["mastery_level"], st["mastery_score"],
                    st["graduated"], st["last_practiced_at"],
                ])
                count += 1
        return count
