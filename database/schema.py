"""SQLite schema definitions and versioned migrations."""

from __future__ import annotations

from typing import Dict, List

LATEST_SCHEMA_VERSION = 3

MIGRATIONS: Dict[int, List[str]] = {
    1: [
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            last_active_at TEXT NOT NULL,
            current_stage INTEGER NOT NULL DEFAULT 1,
            last_lesson_key TEXT NOT NULL DEFAULT 'stage_1:intro',
            daily_goal_minutes INTEGER NOT NULL DEFAULT 15,
            streak_days INTEGER NOT NULL DEFAULT 0,
            last_practice_date TEXT DEFAULT '',
            onboarding_done INTEGER NOT NULL DEFAULT 0,
            settings_json TEXT NOT NULL DEFAULT '{}'
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            config_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
            UNIQUE(profile_id, name)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL UNIQUE,
            normalized TEXT NOT NULL,
            length INTEGER NOT NULL,
            case_type TEXT NOT NULL,
            freq_rank INTEGER NOT NULL DEFAULT 99999,
            meaning_en TEXT NOT NULL DEFAULT '',
            meaning_ko TEXT NOT NULL DEFAULT '',
            pos TEXT NOT NULL DEFAULT 'noun',
            category TEXT NOT NULL DEFAULT 'daily',
            is_loanword INTEGER NOT NULL DEFAULT 0,
            is_proper INTEGER NOT NULL DEFAULT 0,
            unique_chars TEXT NOT NULL,
            char_counts_json TEXT NOT NULL,
            home_count INTEGER NOT NULL,
            top_count INTEGER NOT NULL,
            bottom_count INTEGER NOT NULL,
            home_ratio REAL NOT NULL,
            top_ratio REAL NOT NULL,
            bottom_ratio REAL NOT NULL,
            left_ratio REAL NOT NULL,
            right_ratio REAL NOT NULL,
            fingers_json TEXT NOT NULL,
            row_class TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'verified_seed',
            license TEXT NOT NULL DEFAULT 'MIT/CC0-1.0',
            data_tier TEXT NOT NULL DEFAULT 'verified_seed'
        );
        """,
        "CREATE INDEX IF NOT EXISTS idx_words_row_class ON words(row_class, length, freq_rank);",
        "CREATE INDEX IF NOT EXISTS idx_words_bottom_ratio ON words(bottom_ratio, length);",
        """
        CREATE TABLE IF NOT EXISTS sentences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text_tr TEXT NOT NULL UNIQUE,
            length_type TEXT NOT NULL,
            char_length INTEGER NOT NULL,
            meaning_en TEXT NOT NULL DEFAULT '',
            meaning_ko TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'daily',
            source TEXT NOT NULL DEFAULT 'verified_seed',
            license TEXT NOT NULL DEFAULT 'MIT/CC0-1.0'
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS user_words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            meaning_en TEXT NOT NULL DEFAULT '',
            meaning_ko TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'custom',
            created_at TEXT NOT NULL,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
            UNIQUE(profile_id, word)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS favorite_words (
            profile_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, word),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS excluded_words (
            profile_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            excluded_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, word),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS word_stats (
            profile_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            perfect_count INTEGER NOT NULL DEFAULT 0,
            error_count INTEGER NOT NULL DEFAULT 0,
            last_practiced_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, word),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER NOT NULL,
            mode TEXT NOT NULL,
            sub_mode TEXT NOT NULL DEFAULT '',
            stage_no INTEGER DEFAULT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT NOT NULL,
            active_ms REAL NOT NULL,
            paused_ms REAL NOT NULL DEFAULT 0,
            total_keystrokes INTEGER NOT NULL,
            correct_keystrokes INTEGER NOT NULL,
            error_keystrokes INTEGER NOT NULL,
            correction_count INTEGER NOT NULL DEFAULT 0,
            first_accuracy REAL NOT NULL,
            final_accuracy REAL NOT NULL,
            wpm REAL NOT NULL,
            cpm REAL NOT NULL,
            prompt_hash TEXT NOT NULL DEFAULT '',
            prompt_snapshot TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        "CREATE INDEX IF NOT EXISTS idx_sessions_profile_date ON sessions(profile_id, started_at);",
        """
        CREATE TABLE IF NOT EXISTS char_stats (
            profile_id INTEGER NOT NULL,
            target_char TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            correct INTEGER NOT NULL DEFAULT 0,
            errors INTEGER NOT NULL DEFAULT 0,
            total_reaction_ms REAL NOT NULL DEFAULT 0.0,
            reaction_samples_json TEXT NOT NULL DEFAULT '[]',
            recent_pass_streak INTEGER NOT NULL DEFAULT 0,
            mastery_level TEXT NOT NULL DEFAULT 'unlearned',
            mastery_score REAL NOT NULL DEFAULT 0.0,
            graduated INTEGER NOT NULL DEFAULT 0,
            last_practiced_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, target_char),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS char_daily_history (
            profile_id INTEGER NOT NULL,
            practice_date TEXT NOT NULL,
            target_char TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            errors INTEGER NOT NULL DEFAULT 0,
            avg_reaction_ms REAL NOT NULL DEFAULT 0.0,
            PRIMARY KEY (profile_id, practice_date, target_char),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS confusion_stats (
            profile_id INTEGER NOT NULL,
            expected_char TEXT NOT NULL,
            typed_char TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 0,
            last_occurred_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, expected_char, typed_char),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS bigram_stats (
            profile_id INTEGER NOT NULL,
            bigram TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            errors INTEGER NOT NULL DEFAULT 0,
            total_interval_ms REAL NOT NULL DEFAULT 0.0,
            PRIMARY KEY (profile_id, bigram),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS stage_progress (
            profile_id INTEGER NOT NULL,
            stage_no INTEGER NOT NULL,
            completed_activities_json TEXT NOT NULL DEFAULT '[]',
            best_wpm REAL NOT NULL DEFAULT 0.0,
            best_accuracy REAL NOT NULL DEFAULT 0.0,
            pass_streak INTEGER NOT NULL DEFAULT 0,
            graduated INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, stage_no),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS game_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER NOT NULL,
            game_type TEXT NOT NULL,
            condition_key TEXT NOT NULL,
            score INTEGER NOT NULL,
            words_cleared INTEGER NOT NULL,
            chars_correct INTEGER NOT NULL,
            accuracy REAL NOT NULL,
            max_combo INTEGER NOT NULL,
            wpm REAL NOT NULL,
            avg_target_reaction_ms REAL NOT NULL DEFAULT 0.0,
            ghost_timeline_json TEXT NOT NULL DEFAULT '[]',
            played_at TEXT NOT NULL,
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS achievements (
            profile_id INTEGER NOT NULL,
            achievement_code TEXT NOT NULL,
            unlocked_at TEXT NOT NULL,
            PRIMARY KEY (profile_id, achievement_code),
            FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
        );
        """,
    ],
    2: [
        # Non-destructive v2 migration adding metadata tracking table for dictionary versions
        """
        CREATE TABLE IF NOT EXISTS dataset_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    ],
    3: [
        # Non-destructive v3 migration supporting 50,000+ expanded corpus classification (proper_type, rare, vulgar)
        "ALTER TABLE words ADD COLUMN proper_type TEXT NOT NULL DEFAULT '';",
        "ALTER TABLE words ADD COLUMN is_vulgar INTEGER NOT NULL DEFAULT 0;",
        "ALTER TABLE words ADD COLUMN is_rare INTEGER NOT NULL DEFAULT 0;",
        "CREATE INDEX IF NOT EXISTS idx_words_filtering ON words(is_vulgar, is_proper, is_rare, freq_rank);",
        "CREATE INDEX IF NOT EXISTS idx_sentences_length_type ON sentences(length_type);",
    ],
}
