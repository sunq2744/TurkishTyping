"""Automated tests for 5-Tier Course System, Silver/Gold Medal Gating, Bonus Stage 10 Exclusion & Badges."""

from __future__ import annotations

from dataclasses import dataclass

from core.curriculum_engine import (
    COURSE_TIERS,
    CurriculumEngine,
    evaluate_curriculum_progression,
)
from core.keyboard_engine import KeyboardEngine
from core.lesson_generator import LessonGenerator


@dataclass
class _Ev:
    expected_char: str
    is_correct: bool


def test_cumulative_curriculum_scopes_and_symmetry() -> None:
    kb = KeyboardEngine()
    assert kb.get_scope_chars("home_left4") == ["a", "s", "d", "f"]
    assert kb.get_scope_chars("home_right4") == ["j", "k", "l", "ş"]
    assert kb.get_scope_chars("center_left3") == ["t", "g", "b"]
    assert kb.get_scope_chars("center_right3") == ["y", "h", "n"]
    assert kb.get_scope_chars("home_top_left8") == ["a", "s", "d", "f", "q", "w", "e", "r"]
    assert kb.get_scope_chars("home_top_right8") == ["j", "k", "l", "ş", "u", "ı", "o", "p"]
    assert len(kb.get_scope_chars("home_top_base16")) == 16
    assert len(kb.get_scope_chars("home_top_base16_c6")) == 22
    assert kb.get_scope_chars("home_bot_left8") == ["a", "s", "d", "f", "z", "x", "c", "v"]
    assert kb.get_scope_chars("home_bot_right8") == ["j", "k", "l", "ş", "m", "ö", "ç", "."]
    assert len(kb.get_scope_chars("home_bot_base16")) == 16
    assert len(kb.get_scope_chars("home_bot_base16_c6")) == 22

    cur = CurriculumEngine()
    assert [a.key for a in cur.get_stage(1).activities[:5]] == [
        "s1_left4", "s1_right4", "s1_base8", "s1_rpinky2", "s1_ext"
    ]
    assert [a.key for a in cur.get_stage(3).activities[:4]] == [
        "s3_cleft3", "s3_cright3", "s3_center6", "s3_triplets"
    ]
    assert [a.key for a in cur.get_stage(4).activities[:6]] == [
        "s4_ht_left8", "s4_ht_right8", "s4_ht_base16", "s4_ht_c6", "s4_rpinky2", "s4_ext"
    ]
    assert [a.key for a in cur.get_stage(6).activities[:5]] == [
        "s6_hb_left8", "s6_hb_right8", "s6_hb_base16", "s6_hb_c6", "s6_ext"
    ]
    s9_keys = [a.key for a in cur.get_stage(9).activities]
    assert "s9_lhand" in s9_keys and "s9_rhand" in s9_keys and "s9_pairs" in s9_keys

    lg = LessonGenerator(kb)
    lp = lg.generate_precision_drill("prec_left_pinky_warmup", item_count=24)
    assert lp.ok and set(lp.target_text) <= set("qazwsxedc")
    sh = lg.generate_precision_drill("prec_opposite_shift", item_count=24)
    assert sh.ok and all(c.isupper() for c in sh.target_text)


def test_five_tiers_silver_gold_medals_and_bonus_stage10() -> None:
    # Verify Option B gentler starter/beginner + top-1% master 400 CPM thresholds
    assert COURSE_TIERS["starter"].blind_min_cpm == 80.0
    assert COURSE_TIERS["beginner"].blind_min_cpm == 130.0
    assert COURSE_TIERS["intermediate"].blind_min_cpm == 220.0
    assert COURSE_TIERS["advanced"].blind_min_cpm == 300.0
    assert COURSE_TIERS["master"].blind_min_cpm == 400.0

    evs_weak = [_Ev("j", True)] * 15 + [_Ev("k", True)] * 15 + [_Ev("l", True)] * 15 + [_Ev("ş", True)] * 4 + [_Ev("ş", False)]
    evs_clean = [_Ev("j", True)] * 20 + [_Ev("k", True)] * 20 + [_Ev("l", True)] * 20 + [_Ev("ş", True)] * 20

    # Starter Visual: weak key 'ş' (80% < 94%) blocks Silver
    r1 = evaluate_curriculum_progression(1, 1, 98.0, 20.0, evs_weak, tier_code="starter")
    assert not r1.unlocked_blind and r1.earned_medal == "none"

    # Starter Visual: clean >= 94% earns Silver even at gentle speed (0 CPM min!)
    r2 = evaluate_curriculum_progression(1, 1, 95.0, 10.0, evs_clean, tier_code="starter")
    assert r2.unlocked_blind and r2.earned_medal == "silver" and r2.next_blind_level == 4

    # Starter Hidden: 75 CPM (15 WPM) < 80 CPM -> still Silver; 85 CPM (17 WPM) + 97% -> Gold!
    assert not evaluate_curriculum_progression(1, 4, 97.0, 15.0, evs_clean, tier_code="starter").passed_step
    r_gold = evaluate_curriculum_progression(1, 4, 97.0, 17.0, evs_clean, tier_code="starter")
    assert r_gold.passed_step and r_gold.earned_medal == "gold"

    # Master Hidden: requires 400 CPM (80 WPM) + 98.5%
    assert not evaluate_curriculum_progression(1, 4, 99.0, 75.0, evs_clean, tier_code="master").passed_step
    assert evaluate_curriculum_progression(1, 4, 99.0, 82.0, evs_clean, tier_code="master").passed_step

    # Bonus Stage 10: excluded from mandatory unlock chain & graduation!
    cur = CurriculumEngine()
    assert cur.get_stage(10).is_bonus is True
    assert cur.is_stage_unlocked(1, {}) is True
    assert cur.is_stage_unlocked(10, {}) is True   # Bonus always unlocked!
    assert cur.is_stage_unlocked(2, {}) is False   # Locked until Stage 1 all Gold!

    # Complete all mandatory stages (1..9, 11..13) WITHOUT touching Stage 10 -> course MUST graduate!
    all_mandatory_gold = {}
    for st in cur.stages:
        if st.is_bonus:
            continue
        for a in cur.get_required_activities(st):
            all_mandatory_gold[f"{st.stage_no}:{a.key}"] = {"medal": "gold", "best_cpm": 120.0, "best_acc": 98.0}
    assert cur.is_stage_unlocked(11, all_mandatory_gold) is True
    assert cur.is_course_graduated(all_mandatory_gold) is True
    # Stage 9 last activity advances directly to Stage 11 (skipping Bonus Stage 10)
    nxt_sno, _ = cur.get_next_activity(9, "s9_test")
    assert nxt_sno == 11
