"""TC-12 .. TC-16: Non-scored translations, WPM/IKI/Pause timing, Unlearned sample guard, Adaptive & Game integration."""

from pathlib import Path
import random

from core.adaptive_learning import AdaptiveSampler
from core.mastery_engine import evaluate_char_mastery, evaluate_row_graduation
from core.session_manager import AppSessionManager
from core.typing_engine import TypingEngine
from games.whack_a_mole import WhackAMoleGame


def test_tc12_translations_never_included_in_typing_judgment(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        lesson = mgr.lesson_gen.generate_word_lesson(pool, scope="home", length_filter="short", word_count=4)
        meanings = mgr.repo.lookup_word_meanings(mgr.profile_id, lesson.words)
        assert meanings  # Verified translations exist

        eng = TypingEngine(lesson.target_text, mode="accuracy_first")
        assert "(" not in eng.target_text
        for ch in lesson.target_text:
            eng.process_char(ch)
        assert eng.is_completed
        assert eng.get_metrics().final_accuracy == 100.0
    finally:
        mgr.shutdown()


def test_tc13_wpm_cpm_reaction_time_and_pause_exclusion():
    # 25 characters = 5 standard words; typed in 6.0 active seconds (0.1 min) -> 50.0 WPM, 250.0 CPM
    target = "ada dal sal fal kaş taş a"
    assert len(target) == 25
    eng = TypingEngine(target, mode="accuracy_first")

    t = 10.0
    for idx, ch in enumerate(target):
        if idx == 10:
            # Simulate 30 seconds of window-switch pause -> MUST NOT inflate time or reaction_ms!
            eng.pause(now=t)
            t += 30.0
            eng.resume(now=t)
        eng.process_char(ch, now=t)
        if idx < len(target) - 1:
            t += 6.0 / 24.0

    m = eng.get_metrics(now=t)
    assert m.is_completed
    assert abs(m.active_ms - 6000.0) < 5.0
    assert abs(m.paused_ms - 30000.0) < 5.0
    assert abs(m.wpm - 50.0) < 0.5
    assert abs(m.cpm - 250.0) < 2.0
    valid_reactions = [ev.reaction_ms for ev in m.char_events if ev.reaction_ms is not None]
    assert all(r < 1000.0 for r in valid_reactions)


def test_tc14_insufficient_samples_stay_unlearned_never_weak():
    # Even with only 40% accuracy across 10 attempts (< 15 min samples), status MUST stay 'unlearned'
    lvl, score, grad = evaluate_char_mastery(attempts=10, correct=4, reaction_samples=[450.0] * 4)
    assert lvl == "unlearned"
    assert score == 0.0
    assert not grad

    # Once >= 15 samples accumulate with poor accuracy -> classified as very_weak
    lvl2, _, _ = evaluate_char_mastery(attempts=20, correct=14, reaction_samples=[500.0] * 14)
    assert lvl2 == "very_weak"


def test_tc15_adaptive_sampling_and_row_graduation_individual_guard():
    cmap = {
        "ş": {"mastery_level": "very_weak", "attempts": 35, "correct": 25},
        "i": {"mastery_level": "weak", "attempts": 35, "correct": 30},
        "a": {"mastery_level": "normal", "attempts": 35, "correct": 34},
        "s": {"mastery_level": "normal", "attempts": 35, "correct": 34},
        "d": {"mastery_level": "proficient", "attempts": 40, "correct": 40},
        "f": {"mastery_level": "mastered", "attempts": 40, "correct": 40},
    }
    sampler = AdaptiveSampler({"weak": 60, "normal": 30, "strong": 10}, rng=random.Random(7))
    chars = sampler.sample_characters(list(cmap.keys()), cmap, count=100)
    weak_share = sum(1 for c in chars if c in ("ş", "i")) / len(chars)
    assert weak_share >= 0.45  # Prioritizes weak keys strongly
    # Diversity cap prevents any single char from exceeding ~35%
    assert max(chars.count(c) for c in set(chars)) <= 36

    # Row graduation check: even if 10 keys are mastered, 1 weak key ('ş') prevents false row graduation!
    full_home = {
        c: {"mastery_level": "mastered", "attempts": 40, "correct": 40}
        for c in "asdfghjklşi"
    }
    full_home["ş"] = {"mastery_level": "very_weak", "attempts": 40, "correct": 28}
    row_eval = evaluate_row_graduation(full_home, "home")
    assert not row_eval["graduated"]
    assert "ş" in row_eval["weak_keys"]


def test_tc16_game_records_integrate_into_mastery_and_isolate_conditions(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        game = WhackAMoleGame(mgr.lesson_gen, pool, {}, length_mode="short", scope="home", duration_sec=30)
        t = game.spawn_target()
        assert t is not None
        game.elapsed_sec = 0.35
        for ch in t.word:
            game.handle_char(ch)

        metrics, avg_rx = game.build_metrics()
        _, is_best_1 = mgr.repo.record_game_result(
            mgr.profile_id, game.GAME_TYPE, game.condition_key,
            game.score, game.words_cleared, game.correct_keystrokes,
            metrics.final_accuracy, game.max_combo, metrics.wpm, avg_rx, metrics,
        )
        assert is_best_1

        # Verify unified char_stats received the game's keystrokes!
        cmap = mgr.repo.get_char_stats_map(mgr.profile_id)
        assert cmap[t.word[0]]["attempts"] >= 1

        # Different condition key does NOT mix high scores
        other_best = mgr.repo.get_best_game_record(mgr.profile_id, game.GAME_TYPE, "whack_a_mole|long|full|hard|60")
        assert other_best is None
    finally:
        mgr.shutdown()
