"""TC-05 .. TC-11: Row-exclusive word filters, bottom-row ratio, length/custom filters, 4 alternatives, Excluded Words."""

from pathlib import Path
from core.session_manager import AppSessionManager
from core.turkish_text import BOTTOM_ROW_CHARS, HOME_ROW_CHARS, TOP_ROW_CHARS, analyze_word_metrics, tr_lower


def test_tc05_tc06_tc07_row_exclusive_word_filters(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        gen = mgr.lesson_gen

        home_words = gen.filter_words(pool, scope="home")
        assert len(home_words) >= 20
        for w in home_words:
            assert set(tr_lower(w["word"])) <= set(HOME_ROW_CHARS), f"Non-home char leaked in {w['word']}"

        top_words = gen.filter_words(pool, scope="top")
        assert len(top_words) >= 15
        for w in top_words:
            assert set(tr_lower(w["word"])) <= set(TOP_ROW_CHARS), f"Non-top char leaked in {w['word']}"

        ht_words = gen.filter_words(pool, scope="home_top")
        assert len(ht_words) >= 80
        for w in ht_words:
            assert not (set(tr_lower(w["word"])) & set(BOTTOM_ROW_CHARS)), f"Bottom char leaked in {w['word']}"
    finally:
        mgr.shutdown()


def test_tc08_bottom_row_ratio_calculation_and_threshold(tmp_path: Path):
    # çözüm -> ç, ö, z, m are in zxcvbnmöç (4 of 5 = 0.80!)
    m_cozum = analyze_word_metrics("çözüm")
    assert m_cozum["bottom_count"] == 4
    assert m_cozum["bottom_ratio"] == 0.80

    # bomba -> b, m, b (3 of 5 = 0.60)
    m_bomba = analyze_word_metrics("bomba")
    assert m_bomba["bottom_ratio"] == 0.60

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        bot_50 = mgr.lesson_gen.filter_words(pool, scope="bottom", bottom_min_ratio=0.50)
        assert len(bot_50) >= 25
        assert all(w["bottom_ratio"] >= 0.50 for w in bot_50)

        bot_75 = mgr.lesson_gen.filter_words(pool, scope="bottom", bottom_min_ratio=0.75)
        assert all(w["bottom_ratio"] >= 0.75 for w in bot_75)
    finally:
        mgr.shutdown()


def test_tc09_tc10_length_custom_keys_and_insufficient_words_alternatives(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        gen = mgr.lesson_gen

        shorts = gen.filter_words(pool, scope="full", length_filter="short")
        meds = gen.filter_words(pool, scope="full", length_filter="medium")
        longs = gen.filter_words(pool, scope="full", length_filter="long")
        assert all(2 <= w["length"] <= 4 for w in shorts)
        assert all(5 <= w["length"] <= 7 for w in meds)
        assert all(w["length"] >= 8 for w in longs)

        # Custom keys strict compliance
        allowed = {"a", "d", "l", "s"}
        custom_res = gen.generate_word_lesson(pool, scope="custom", custom_chars=allowed, word_count=10)
        assert custom_res.ok
        for w in custom_res.words:
            assert set(tr_lower(w)) <= allowed

        # Insufficient words: single impossible consonant key 'z' only -> MUST NOT emit fake strings!
        insuff = gen.generate_word_lesson(
            pool, scope="custom", custom_chars={"z"}, length_filter="long", freq_limit=100
        )
        assert not insuff.ok
        assert insuff.target_text == ""
        assert set(insuff.alternatives) == {"expand_length", "relax_frequency", "expand_scope", "switch_to_combos"}
    finally:
        mgr.shutdown()


def test_tc11_excluded_words_override_favorites_preserve_db_and_apply_to_games(tmp_path: Path):
    from games.falling_letters import FallingWordsGame

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pid = mgr.profile_id
        total_before = mgr.repo.count_words()

        # Mark 'masa' as favorite AND excluded -> exclusion MUST win!
        mgr.repo.toggle_favorite_word(pid, "masa")
        mgr.repo.add_excluded_word(pid, "masa", "user_test")

        assert "masa" not in mgr.repo.list_favorite_words(pid, respect_exclusions=True)
        pool = mgr.repo.query_words_pool(pid)
        assert all(w["word"] != "masa" for w in pool)

        # Original dictionary DB row is NOT deleted!
        assert mgr.repo.count_words() == total_before

        # Game supply also excludes 'masa'
        game = FallingWordsGame(mgr.lesson_gen, pool, {}, length_mode="short", scope="full")
        assert "masa" not in game._candidate_words

        # Removing exclusion restores 'masa' cleanly
        mgr.repo.remove_excluded_word(pid, "masa")
        assert "masa" in mgr.repo.list_favorite_words(pid, respect_exclusions=True)
    finally:
        mgr.shutdown()
