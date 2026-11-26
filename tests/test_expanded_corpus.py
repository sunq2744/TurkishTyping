"""TC-28 .. TC-33: Large-scale 50,000+ Turkish vocabulary & 3,900+ sentence/paragraph corpus verification."""

import json
import time
from pathlib import Path

from core.keyboard_engine import KeyboardEngine
from core.session_manager import AppSessionManager
from core.turkish_text import BOTTOM_ROW_CHARS, HOME_ROW_CHARS, TOP_ROW_CHARS, tr_lower
from scripts.build_expanded_corpus import TR_PROFANITY_STOPLIST


def test_tc28_expanded_corpus_scale_tiers_and_translation_integrity(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        counts = mgr.repo.get_dataset_counts()
        assert counts["total_words"] >= 50000
        assert counts["seed_words"] == 306
        assert counts["expanded_words"] >= 50000
        assert counts["verified_en_words"] >= 10000
        assert counts["verified_ko_words"] > 0

        # Ensure manifest matches DB and Korean meanings are genuine Hangul (never placeholder junk)
        manifest_path = Path(__file__).resolve().parent.parent / "dictionaries" / "corpus_manifest.json"
        assert manifest_path.exists()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["word_counts"]["total_words"] == counts["total_words"]

        ko_rows = mgr.db.conn.execute(
            "SELECT word, meaning_ko FROM words WHERE meaning_ko != '' LIMIT 500;"
        ).fetchall()
        assert len(ko_rows) == 500
        for r in ko_rows:
            assert any("\uAC00" <= ch <= "\uD7A3" for ch in r["meaning_ko"]), f"Invalid KO meaning on {r['word']}"
    finally:
        mgr.shutdown()


def test_tc29_sentences_and_paragraphs_scale_and_100pct_turkish_q_typeability(tmp_path: Path):
    kb = KeyboardEngine()
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        counts = mgr.repo.get_dataset_counts()
        assert counts["short_sentences"] >= 2000
        assert counts["long_sentences"] >= 1000
        assert counts["paragraphs"] >= 300

        # Every character in all sentences & paragraphs MUST be typeable on ANSI Turkish Q!
        all_sents = mgr.repo.query_sentences(mgr.profile_id, filter_excluded_words=False)
        untypeable = set()
        for s in all_sents:
            for ch in s["text_tr"]:
                if ch == " ":
                    continue
                if kb.resolve_target_char(ch, physical_type="ansi") is None:
                    untypeable.add(ch)
        assert not untypeable, f"Untypeable characters found in sentences: {untypeable}"
    finally:
        mgr.shutdown()


def test_tc30_tc31_profanity_excluded_and_proper_rare_loan_classified(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id, include_proper=False, include_rare=False)
        pool_words_low = {tr_lower(w["word"]) for w in pool}

        # Zero profanity words in pool
        assert not (pool_words_low & set(TR_PROFANITY_STOPLIST))

        # Zero proper nouns or rare words in default pool
        assert all(w["is_proper"] == 0 for w in pool)
        assert all(w["is_rare"] == 0 for w in pool)

        # Verify proper nouns (person / place) and loanwords are properly classified in DB
        counts = mgr.repo.get_dataset_counts()
        assert counts["proper_nouns"] > 100
        assert counts["loanwords"] > 50
    finally:
        mgr.shutdown()


def test_tc32_large_scale_row_filtering_speed_and_purity(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        t0 = time.perf_counter()
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        gen = mgr.lesson_gen

        home_words = gen.filter_words(pool, scope="home")
        top_words = gen.filter_words(pool, scope="top")
        ht_words = gen.filter_words(pool, scope="home_top")
        bot_words = gen.filter_words(pool, scope="bottom", bottom_min_ratio=0.50)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        assert len(home_words) >= 150
        assert len(top_words) >= 80
        assert len(ht_words) >= 1000
        assert len(bot_words) >= 900
        assert elapsed_ms < 500.0  # Fast even across 50,000+ words!

        assert all(set(tr_lower(w["word"])) <= set(HOME_ROW_CHARS) for w in home_words)
        assert all(set(tr_lower(w["word"])) <= set(TOP_ROW_CHARS) for w in top_words)
        assert all(not (set(tr_lower(w["word"])) & set(BOTTOM_ROW_CHARS)) for w in ht_words)
        assert all(w["bottom_ratio"] >= 0.50 for w in bot_words)
    finally:
        mgr.shutdown()
