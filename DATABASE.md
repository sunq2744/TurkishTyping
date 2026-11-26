# DATABASE.md — SQLite 데이터베이스 설계 명세 (v1.1)

## 1. 운영 원칙 및 안정성

- **엔진**: Python 표준 `sqlite3` (단일 로컬 파일 `turkish_typing.db`, 포터블 모드 시 `./portable_data/turkish_typing.db`)
- **무결성 및 동시성 설정**:
  - `PRAGMA journal_mode = WAL;` (강제 종료 시 손상 최소화)
  - `PRAGMA synchronous = NORMAL;`
  - `PRAGMA foreign_keys = ON;`
- **스키마 마이그레이션**: `schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT)` 테이블을 통해 버전을 추적하며, 업데이트 시 기존 프로필·통계·사용자 단어를 무손실 보존한다.

## 2. 핵심 테이블 스키마 (v1)

### 2.1 프로필 및 설정
- `profiles`: `id`, `name`, `created_at`, `last_active_at`, `current_stage` (1~14), `last_lesson_key`, `daily_goal_minutes` (기본 15), `streak_days`, `last_practice_date`, `settings_json` (UI 언어, 테마, 물리 키보드 ISO/ANSI, 입력 변환 모드, 블라인드 수준, 번역 표시 모드, 게임 번역 모드, 취약 출제 비율, 사운드 옵션 등)
- `presets`: `id`, `profile_id`, `name`, `config_json`, `created_at`

### 2.2 사전 및 문장 코퍼스 (원본 보존 영역)
- `words`:
  - `id`, `word` (원본), `normalized` (NFC), `length`, `case_type` (`lower`/`capitalized`/`mixed`), `freq_rank`
  - `meaning_en`, `meaning_ko`, `pos`, `category`, `is_loanword` (0/1), `is_proper` (0/1)
  - `unique_chars`, `char_counts_json`
  - `home_count`, `top_count`, `bottom_count`, `home_ratio`, `top_ratio`, `bottom_ratio`
  - `left_ratio`, `right_ratio`, `fingers_json`
  - `row_class` (`home_only`, `top_only`, `home_top`, `bottom_only`, `full`)
  - `source`, `license`, `data_tier` (`verified_seed` / `expanded` / `user_custom`)
- `sentences`:
  - `id`, `text_tr`, `length_type` (`short` / `long` / `paragraph`), `char_length`, `meaning_en`, `meaning_ko`, `category`, `source`, `license`

### 2.3 개인 단어장 및 제외 단어 (프로필별 격리)
- `user_words`: `id`, `profile_id`, `word`, `meaning_en`, `meaning_ko`, `category`, `created_at` (`UNIQUE(profile_id, word)`)
- `favorite_words`: `profile_id`, `word`, `added_at` (`PRIMARY KEY(profile_id, word)`)
- `excluded_words`: `profile_id`, `word`, `reason`, `excluded_at` (`PRIMARY KEY(profile_id, word)`) — *원본 `words` 테이블을 삭제하지 않으며, 즐겨찾기와 충돌 시 제외 우선 적용*
- `word_stats`: `profile_id`, `word`, `attempts`, `perfect_count`, `error_count`, `last_practiced_at` (`PRIMARY KEY(profile_id, word)`)

### 2.4 연습 세션, 문자별 숙련도, 혼동 행렬
- `sessions`: `id`, `profile_id`, `mode` (`curriculum`/`free`/`test`/`game`), `sub_mode`, `stage_no`, `started_at`, `ended_at`, `active_ms`, `paused_ms`, `total_keystrokes`, `correct_keystrokes`, `error_keystrokes`, `correction_count`, `first_accuracy`, `final_accuracy`, `wpm`, `cpm`, `prompt_hash`, `prompt_snapshot`
- `char_stats`: `profile_id`, `target_char`, `attempts`, `correct`, `errors`, `total_reaction_ms`, `reaction_samples_json` (최근 표본 슬라이딩 윈도우 — 중앙값 및 7일/30일 추이 산출용), `recent_pass_streak`, `mastery_level`, `mastery_score`, `graduated` (0/1), `last_practiced_at` (`PRIMARY KEY(profile_id, target_char)`)
- `char_daily_history`: `profile_id`, `practice_date`, `target_char`, `attempts`, `errors`, `avg_reaction_ms` (`PRIMARY KEY(profile_id, practice_date, target_char)`) — *7일/30일 기간 필터 및 성장 추이용*
- `confusion_stats`: `profile_id`, `expected_char`, `typed_char`, `count`, `last_occurred_at` (`PRIMARY KEY(profile_id, expected_char, typed_char)`)
- `bigram_stats`: `profile_id`, `bigram`, `attempts`, `errors`, `total_interval_ms` (`PRIMARY KEY(profile_id, bigram)`)

### 2.5 단계 졸업, 게임 기록, 업적
- `stage_progress`: `profile_id`, `stage_no`, `completed_activities_json`, `best_wpm`, `best_accuracy`, `pass_streak`, `graduated` (0/1), `updated_at` (`PRIMARY KEY(profile_id, stage_no)`)
- `game_records`: `id`, `profile_id`, `game_type`, `condition_key` (`length_scope_difficulty_duration`), `score`, `words_cleared`, `chars_correct`, `accuracy`, `max_combo`, `wpm`, `avg_target_reaction_ms`, `ghost_timeline_json`, `played_at`
- `achievements`: `profile_id`, `achievement_code`, `unlocked_at` (`PRIMARY KEY(profile_id, achievement_code)`)
