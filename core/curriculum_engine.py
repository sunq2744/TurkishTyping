"""13-Stage Cumulative Curriculum with 5-Tier Course System, Silver/Gold Medal Gate & Weak-Key Thresholds."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

from core.turkish_text import (
    ALL_TR_Q_LETTERS,
    BOTTOM_ROW_CHARS,
    HOME_ROW_CHARS,
    TOP_ROW_CHARS,
    TURKISH_UNIQUE_CHARS,
    tr_lower,
)

# Cumulative Left -> Right -> Both -> Center/Extension key sets
HOME_LEFT4 = frozenset("asdf")
HOME_RIGHT4 = frozenset("jklş")
HOME_BASE8 = frozenset("asdfjklş")
HOME_RPINKY2 = frozenset("şi")
HOME_NEW = frozenset("ghi")

CENTER_LEFT3 = frozenset("tgb")
CENTER_RIGHT3 = frozenset("yhn")
CENTER_6 = frozenset("tyghbn")

TOP_LEFT4 = frozenset("qwer")
TOP_RIGHT4 = frozenset("uıop")
TOP_BASE8 = frozenset("qweruıop")
TOP_RPINKY2 = frozenset("ğü")

HOME_TOP_LEFT8 = HOME_LEFT4 | TOP_LEFT4
HOME_TOP_RIGHT8 = HOME_RIGHT4 | TOP_RIGHT4
HOME_TOP_BASE16 = HOME_BASE8 | TOP_BASE8
HOME_TOP_BASE16_C6 = HOME_TOP_BASE16 | CENTER_6

BOT_LEFT4 = frozenset("zxcv")
BOT_RIGHT4 = frozenset("möç.")
BOT_BASE8 = frozenset("zxcvmöç.")

HOME_BOT_LEFT8 = HOME_LEFT4 | BOT_LEFT4
HOME_BOT_RIGHT8 = HOME_RIGHT4 | BOT_RIGHT4
HOME_BOT_BASE16 = HOME_BASE8 | BOT_BASE8
HOME_BOT_BASE16_C6 = HOME_BOT_BASE16 | CENTER_6

LEFT_HAND_ALL = frozenset("qwertasdfgzxcvb")
RIGHT_HAND_ALL = frozenset("yuıopğühjklşinmöç")
RPINKY_EXT = frozenset("pğüşi,.")
TR_CONFUSION_PAIRS = frozenset("iıoöuücçsşgğ")

# Stage 10 (Numbers / Symbols / Shift / AltGr) is a Bonus Track excluded from mandatory graduation
BONUS_STAGE_NOS: FrozenSet[int] = frozenset({10})


@dataclass(frozen=True)
class CourseTierSpec:
    code: str
    icon: str
    i18n_name: str
    visual_min_acc: float      # Accuracy to earn Silver (unlock Hidden mode)
    visual_min_cpm: float      # CPM to earn Silver (0 for starter so zero speed stress!)
    blind_min_acc: float       # Accuracy to earn Gold (clear activity in Hidden mode)
    blind_min_cpm: float       # CPM to earn Gold (1 WPM = 5 CPM)
    weak_key_min_acc: float    # Every practiced key must meet this accuracy
    bonus_min_cpm: float       # Recommended CPM for Bonus Stage 10 (Numbers/Symbols)
    bonus_min_acc: float       # Recommended Acc for Bonus Stage 10


# Option B (L2 Turkish Q top-1% = 400 CPM) with gentle Starter (80 CPM) & Beginner (130 CPM) thresholds
COURSE_TIERS: Dict[str, CourseTierSpec] = {
    "starter": CourseTierSpec(
        code="starter", icon="🌱", i18n_name="tier_starter",
        visual_min_acc=94.0, visual_min_cpm=0.0,
        blind_min_acc=96.0, blind_min_cpm=80.0,
        weak_key_min_acc=94.0, bonus_min_cpm=40.0, bonus_min_acc=90.0,
    ),
    "beginner": CourseTierSpec(
        code="beginner", icon="🍀", i18n_name="tier_beginner",
        visual_min_acc=95.0, visual_min_cpm=75.0,
        blind_min_acc=97.0, blind_min_cpm=130.0,
        weak_key_min_acc=95.0, bonus_min_cpm=65.0, bonus_min_acc=92.0,
    ),
    "intermediate": CourseTierSpec(
        code="intermediate", icon="🌿", i18n_name="tier_intermediate",
        visual_min_acc=95.0, visual_min_cpm=130.0,
        blind_min_acc=97.5, blind_min_cpm=220.0,
        weak_key_min_acc=95.0, bonus_min_cpm=110.0, bonus_min_acc=94.0,
    ),
    "advanced": CourseTierSpec(
        code="advanced", icon="🔥", i18n_name="tier_advanced",
        visual_min_acc=96.0, visual_min_cpm=180.0,
        blind_min_acc=98.0, blind_min_cpm=300.0,
        weak_key_min_acc=96.0, bonus_min_cpm=150.0, bonus_min_acc=95.0,
    ),
    "master": CourseTierSpec(
        code="master", icon="👑", i18n_name="tier_master",
        visual_min_acc=97.0, visual_min_cpm=240.0,
        blind_min_acc=98.5, blind_min_cpm=400.0,
        weak_key_min_acc=97.0, bonus_min_cpm=200.0, bonus_min_acc=96.0,
    ),
}

COURSE_TIER_ORDER: List[str] = ["starter", "beginner", "intermediate", "advanced", "master"]


def get_course_tier(tier_code: Optional[str]) -> CourseTierSpec:
    return COURSE_TIERS.get(str(tier_code or "starter"), COURSE_TIERS["starter"])


@dataclass(frozen=True)
class StageActivity:
    key: str
    kind: str
    title_i18n: str
    scope: str
    length_filter: str = "mixed"
    recommended_game: str = ""
    target_chars: FrozenSet[str] = frozenset()
    new_chars: FrozenSet[str] = frozenset()


@dataclass(frozen=True)
class CurriculumStage:
    stage_no: int
    code: str
    title_i18n: str
    desc_i18n: str
    scope: str
    recommended_blind_level: int
    recommended_typing_mode: str
    activities: List[StageActivity]
    is_bonus: bool = False


@dataclass
class CurriculumEvalResult:
    """Result of evaluating a curriculum attempt for Visual (Silver) -> Hidden (Gold) progression."""
    phase: str                                # 'visual' (blind_level < 4) or 'blind' (blind_level == 4)
    tier_code: str = "starter"
    unlocked_blind: bool = False              # True when Visual phase earned Silver -> switch to Hidden (4)
    passed_step: bool = False                 # True when Hidden phase earned Gold (activity mastered!)
    earned_medal: str = "none"                # 'none', 'silver', or 'gold'
    req_acc: float = 94.0
    req_cpm: float = 0.0
    req_wpm: float = 0.0
    weak_key_min_acc: float = 94.0
    min_key_acc: float = 100.0
    weak_keys: List[Tuple[str, float]] = field(default_factory=list)
    next_blind_level: int = 1


def evaluate_curriculum_progression(
    stage_no: int,
    current_blind_level: int,
    final_accuracy: float,
    wpm: float,
    char_events: Sequence[Any],
    tier_code: str = "starter",
    weak_key_min_acc: Optional[float] = None,
    custom_target_cpm: Optional[float] = None,
    custom_target_acc: Optional[float] = None,
) -> CurriculumEvalResult:
    """
    Evaluate a completed curriculum session using the active CourseTierSpec:
    - Phase 1 (Visual, blind_level < 4): Acc >= tier.visual_min_acc, CPM >= tier.visual_min_cpm,
      and all practiced keys >= weak_key_min_acc -> earns Silver Medal & auto-switches to Hidden (4).
    - Phase 2 (Hidden, blind_level == 4): Acc >= target_acc, CPM >= target_cpm,
      and all practiced keys >= weak_key_min_acc -> earns Gold Medal (activity cleared!).
    - Bonus Stage 10 uses gentler bonus CPM/Acc thresholds so symbols/numbers stay fun & fair.
    """
    tier = get_course_tier(tier_code)
    is_bonus = stage_no in BONUS_STAGE_NOS
    wk_min = float(weak_key_min_acc) if weak_key_min_acc is not None else (
        max(88.0, tier.weak_key_min_acc - 4.0) if is_bonus else tier.weak_key_min_acc
    )
    cpm = float(wpm) * 5.0

    per_key_tot: Dict[str, int] = {}
    per_key_ok: Dict[str, int] = {}
    for ev in char_events:
        ch = getattr(ev, "expected_char", "")
        if not ch or ch.isspace():
            continue
        key_c = tr_lower(ch) if ch.isalpha() else ch
        per_key_tot[key_c] = per_key_tot.get(key_c, 0) + 1
        if getattr(ev, "is_correct", False):
            per_key_ok[key_c] = per_key_ok.get(key_c, 0) + 1

    weak_keys: List[Tuple[str, float]] = []
    min_key_acc = 100.0 if per_key_tot else float(final_accuracy)
    for k, tot in per_key_tot.items():
        acc = (per_key_ok.get(k, 0) / max(1, tot)) * 100.0
        if acc < min_key_acc:
            min_key_acc = acc
        if acc < wk_min:
            weak_keys.append((k, round(acc, 1)))
    weak_keys.sort(key=lambda item: (item[1], item[0]))
    all_keys_ok = len(weak_keys) == 0

    is_blind = int(current_blind_level) >= 4
    if not is_blind:
        req_acc = tier.bonus_min_acc if is_bonus else tier.visual_min_acc
        req_cpm = (tier.bonus_min_cpm * 0.7) if is_bonus else tier.visual_min_cpm
        unlocked = (final_accuracy >= req_acc) and (cpm >= req_cpm) and all_keys_ok
        return CurriculumEvalResult(
            phase="visual",
            tier_code=tier.code,
            unlocked_blind=unlocked,
            passed_step=False,
            earned_medal="silver" if unlocked else "none",
            req_acc=req_acc,
            req_cpm=round(req_cpm, 1),
            req_wpm=round(req_cpm / 5.0, 1),
            weak_key_min_acc=wk_min,
            min_key_acc=round(min_key_acc, 1),
            weak_keys=weak_keys,
            next_blind_level=4 if unlocked else int(current_blind_level),
        )

    if is_bonus:
        req_acc = tier.bonus_min_acc
        req_cpm = tier.bonus_min_cpm
    else:
        req_acc = float(custom_target_acc) if (custom_target_acc and custom_target_acc > 0) else tier.blind_min_acc
        req_cpm = float(custom_target_cpm) if (custom_target_cpm and custom_target_cpm > 0) else tier.blind_min_cpm

    passed = (final_accuracy >= req_acc) and (cpm >= req_cpm) and all_keys_ok
    return CurriculumEvalResult(
        phase="blind",
        tier_code=tier.code,
        unlocked_blind=False,
        passed_step=passed,
        earned_medal="gold" if passed else "silver",
        req_acc=req_acc,
        req_cpm=round(req_cpm, 1),
        req_wpm=round(req_cpm / 5.0, 1),
        weak_key_min_acc=wk_min,
        min_key_acc=round(min_key_acc, 1),
        weak_keys=weak_keys,
        next_blind_level=4,
    )


def build_curriculum() -> List[CurriculumStage]:
    return [
        # Stage 1: Home Row (Left 4 -> Right 4 -> Both 8 -> Right Pinky +İ -> Full Home)
        CurriculumStage(
            1, "home_drills", "stage_1_title", "stage_1_desc", "home", 1, "accuracy_first",
            [
                StageActivity("s1_left4", "key_drill", "act_home_left4", "home_left4", target_chars=HOME_LEFT4),
                StageActivity("s1_right4", "key_drill", "act_home_right4", "home_right4", target_chars=HOME_RIGHT4, new_chars=frozenset("ş")),
                StageActivity("s1_base8", "key_drill", "act_home_base8", "home_base8", target_chars=HOME_BASE8),
                StageActivity("s1_rpinky2", "key_drill", "act_home_rpinky2", "home_rpinky2", target_chars=HOME_RPINKY2, new_chars=frozenset("i")),
                StageActivity("s1_ext", "key_drill", "act_home_ext", "home", target_chars=HOME_ROW_CHARS, new_chars=HOME_NEW),
                StageActivity("s1_adj", "adjacent", "act_adjacent", "home", target_chars=HOME_ROW_CHARS),
                StageActivity("s1_alt", "alternating", "act_alternating", "home", target_chars=HOME_ROW_CHARS),
                StageActivity("s1_combo", "combo", "act_combo", "home", target_chars=HOME_ROW_CHARS),
            ],
        ),
        # Stage 2: Home Row Real Words
        CurriculumStage(
            2, "home_words", "stage_2_title", "stage_2_desc", "home", 1, "accuracy_first",
            [
                StageActivity("s2_short", "words", "act_words_short", "home", "short", target_chars=HOME_ROW_CHARS),
                StageActivity("s2_med", "words", "act_words_med", "home", "medium", target_chars=HOME_ROW_CHARS),
                StageActivity("s2_weak", "weak_review", "act_weak_review", "home", target_chars=HOME_ROW_CHARS),
                StageActivity("s2_game", "game", "act_game_balloon", "home", "short", "balloon_pop", target_chars=HOME_ROW_CHARS),
                StageActivity("s2_test", "test", "act_stage_check", "home", "mixed", target_chars=HOME_ROW_CHARS),
            ],
        ),
        # Stage 3: Center Index 6 Keys (T·G·B -> Y·H·N -> T·Y·G·H·B·N -> Home Return)
        CurriculumStage(
            3, "center_reach_focus", "stage_3_title", "stage_3_desc", "center_reach", 1, "accuracy_first",
            [
                StageActivity("s3_cleft3", "key_drill", "act_center_left3", "center_left3", target_chars=CENTER_LEFT3, new_chars=CENTER_LEFT3),
                StageActivity("s3_cright3", "key_drill", "act_center_right3", "center_right3", target_chars=CENTER_RIGHT3, new_chars=CENTER_RIGHT3),
                StageActivity("s3_center6", "key_drill", "act_center6_drill", "center_reach", target_chars=CENTER_6, new_chars=CENTER_6),
                StageActivity("s3_triplets", "center_triplets", "act_center6_return", "center_home_return", target_chars=CENTER_6 | {"f", "j"}, new_chars=CENTER_6),
                StageActivity("s3_combo", "combo", "act_combo", "center_home_return", target_chars=CENTER_6 | {"f", "j"}),
            ],
        ),
        # Stage 4: Home + Top Cumulative Drills
        CurriculumStage(
            4, "home_top_drills", "stage_4_title", "stage_4_desc", "home_top", 1, "accuracy_first",
            [
                StageActivity("s4_ht_left8", "key_drill", "act_ht_left8", "home_top_left8", target_chars=HOME_TOP_LEFT8, new_chars=TOP_LEFT4),
                StageActivity("s4_ht_right8", "key_drill", "act_ht_right8", "home_top_right8", target_chars=HOME_TOP_RIGHT8, new_chars=TOP_RIGHT4),
                StageActivity("s4_ht_base16", "key_drill", "act_ht_base16", "home_top_base16", target_chars=HOME_TOP_BASE16, new_chars=TOP_BASE8),
                StageActivity("s4_ht_c6", "key_drill", "act_ht_base16_c6", "home_top_base16_c6", target_chars=HOME_TOP_BASE16_C6, new_chars=CENTER_6),
                StageActivity("s4_rpinky2", "key_drill", "act_top_rpinky2", "top_rpinky2", target_chars=TOP_RPINKY2, new_chars=TOP_RPINKY2),
                StageActivity("s4_ext", "key_drill", "act_home_top_all", "home_top", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS, new_chars=TOP_RPINKY2),
                StageActivity("s4_alt", "alternating", "act_alternating", "home_top", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
            ],
        ),
        # Stage 5: Home + Top Real Words
        CurriculumStage(
            5, "top_home_words", "stage_5_title", "stage_5_desc", "home_top", 1, "accuracy_first",
            [
                StageActivity("s5_top_w", "words", "act_top_words", "top", "mixed", target_chars=TOP_ROW_CHARS),
                StageActivity("s5_mix_w", "words", "act_home_top_words", "home_top", "mixed", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS, new_chars=TOP_ROW_CHARS),
                StageActivity("s5_weak", "weak_review", "act_weak_review", "home_top", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
                StageActivity("s5_game", "game", "act_game_mole", "home_top", "short", "whack_a_mole", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
                StageActivity("s5_test", "test", "act_stage_check", "home_top", "mixed", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
            ],
        ),
        # Stage 6: Home + Bottom Cumulative Drills
        CurriculumStage(
            6, "home_bottom_drills", "stage_6_title", "stage_6_desc", "home_bottom", 1, "accuracy_first",
            [
                StageActivity("s6_hb_left8", "key_drill", "act_hb_left8", "home_bot_left8", target_chars=HOME_BOT_LEFT8, new_chars=BOT_LEFT4),
                StageActivity("s6_hb_right8", "key_drill", "act_hb_right8", "home_bot_right8", target_chars=HOME_BOT_RIGHT8, new_chars=BOT_RIGHT4),
                StageActivity("s6_hb_base16", "key_drill", "act_hb_base16", "home_bot_base16", target_chars=HOME_BOT_BASE16, new_chars=BOT_BASE8),
                StageActivity("s6_hb_c6", "key_drill", "act_hb_base16_c6", "home_bot_base16_c6", target_chars=HOME_BOT_BASE16_C6, new_chars=CENTER_6),
                StageActivity("s6_ext", "key_drill", "act_home_bot_all", "home_bottom", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
                StageActivity("s6_combo", "combo", "act_combo", "home_bottom", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS),
            ],
        ),
        # Stage 7: Home + Bottom Real Words
        CurriculumStage(
            7, "bottom_home_words", "stage_7_title", "stage_7_desc", "home_bottom", 1, "accuracy_first",
            [
                StageActivity("s7_words", "words", "act_home_bot_words", "home_bottom", "mixed", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
                StageActivity("s7_weak", "weak_review", "act_weak_review", "home_bottom", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS),
                StageActivity("s7_game", "game", "act_game_falling", "home_bottom", "mixed", "falling_letters", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
                StageActivity("s7_test", "test", "act_stage_check", "home_bottom", "mixed", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
            ],
        ),
        # Stage 8: Full Keyboard Mixed Words
        CurriculumStage(
            8, "full_words", "stage_8_title", "stage_8_desc", "full", 1, "auto",
            [
                StageActivity("s8_short", "words", "act_words_short", "full", "short", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_med", "words", "act_words_med", "full", "medium", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_long", "words", "act_words_long", "full", "long", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_game", "game", "act_game_shooter", "full", "mixed", "space_shooter", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_test", "test", "act_stage_check", "full", "mixed", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
        # Stage 9: Turkish Special Keys + Left/Right Hand Symmetry Reinforcement
        CurriculumStage(
            9, "turkish_special_and_hands", "stage_9_title", "stage_9_desc", "turkish_special", 1, "accuracy_first",
            [
                StageActivity("s9_pairs", "key_drill", "act_tr_pairs", "tr_pairs", target_chars=TR_CONFUSION_PAIRS, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_drill", "key_drill", "act_key_drill", "turkish_special", target_chars=TURKISH_UNIQUE_CHARS, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_lhand", "key_drill", "act_left_hand_drill", "left_hand", target_chars=LEFT_HAND_ALL),
                StageActivity("s9_rhand", "key_drill", "act_right_hand_drill", "right_hand", target_chars=RIGHT_HAND_ALL, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_rpinky", "key_drill", "act_rpinky_ext", "right_pinky_ext", target_chars=RPINKY_EXT, new_chars=frozenset("ğüiş")),
                StageActivity("s9_words", "words", "act_words_mixed", "turkish_special", "mixed", target_chars=ALL_TR_Q_LETTERS, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_test", "test", "act_stage_check", "turkish_special", "mixed", target_chars=ALL_TR_Q_LETTERS, new_chars=TURKISH_UNIQUE_CHARS),
            ],
        ),
        # Stage 10: BONUS TRACK — Shift Uppercase, Numbers, Symbols & AltGr (Excluded from mandatory graduation!)
        CurriculumStage(
            10, "numbers_symbols_shift", "stage_10_title", "stage_10_desc", "numbers_symbols", 1, "accuracy_first",
            [
                StageActivity("s10_upper", "shift_upper", "act_shift_upper", "shift_upper", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s10_num", "key_drill", "act_numbers", "numbers_symbols", target_chars=frozenset("1234567890*-.,\"'")),
                StageActivity("s10_altgr", "key_drill", "act_altgr", "altgr", target_chars=frozenset("@€₺<>|{[]}\\#$½")),
                StageActivity("s10_test", "test", "act_stage_check", "numbers_symbols", target_chars=frozenset("1234567890*-.,\"'")),
            ],
            is_bonus=True,
        ),
        # Stage 11: Short Sentences
        CurriculumStage(
            11, "short_sentences", "stage_11_title", "stage_11_desc", "sentences_short", 1, "speed_first",
            [
                StageActivity("s11_sent", "sentences_short", "act_sent_short", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s11_game", "game", "act_game_race", "full", "mixed", "typing_race", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s11_test", "test", "act_stage_check", "full", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
        # Stage 12: Long Sentences & Paragraphs
        CurriculumStage(
            12, "long_paragraphs", "stage_12_title", "stage_12_desc", "sentences_long", 1, "speed_first",
            [
                StageActivity("s12_long", "sentences_long", "act_sent_long", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s12_para", "paragraphs", "act_paragraphs", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s12_test", "test", "act_stage_check", "full", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
        # Stage 13: Final Certification (Always Hidden Keyboard)
        CurriculumStage(
            13, "final_certification", "stage_13_title", "stage_13_desc", "certification", 4, "speed_first",
            [
                StageActivity("s13_1m", "cert_1m", "act_cert_1m", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s13_3m", "cert_3m", "act_cert_3m", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s13_5m", "cert_5m", "act_cert_5m", "full", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
    ]


class CurriculumEngine:
    """Manages 13-stage cumulative curriculum, 5-tier medal gating, bonus exclusion, and graduation."""

    def __init__(self) -> None:
        self.stages: List[CurriculumStage] = build_curriculum()
        self.stage_map: Dict[int, CurriculumStage] = {s.stage_no: s for s in self.stages}

    def get_stage(self, stage_no: int) -> CurriculumStage:
        return self.stage_map.get(stage_no, self.stages[0])

    def get_required_activities(self, stage: CurriculumStage) -> List[StageActivity]:
        """Core activities that require a Gold medal to clear the stage (excludes optional mini-games)."""
        return [a for a in stage.activities if a.kind != "game"]

    def get_stage_medal_counts(self, stage_no: int, activity_medals: Dict[str, Any]) -> Tuple[int, int, int]:
        """Return (gold_count, silver_count, required_total) for a stage."""
        stage = self.get_stage(stage_no)
        req = self.get_required_activities(stage)
        gold = 0
        silver = 0
        for a in req:
            rec = activity_medals.get(f"{stage_no}:{a.key}") or {}
            m = rec.get("medal", "none")
            if m == "gold":
                gold += 1
            elif m == "silver":
                silver += 1
        return gold, silver, len(req)

    def is_stage_cleared(self, stage_no: int, activity_medals: Dict[str, Any]) -> bool:
        gold, _, total = self.get_stage_medal_counts(stage_no, activity_medals)
        return total > 0 and gold >= total

    def is_stage_unlocked(self, stage_no: int, activity_medals: Dict[str, Any]) -> bool:
        """
        Game-style medal gate:
        - Stage 1 and Bonus Stage 10 are always unlocked.
        - Stage 11 checks Stage 9 (skipping Bonus Stage 10!).
        - Any other stage N unlocks once stage N-1 has earned all Gold medals.
        """
        if stage_no <= 1 or stage_no in BONUS_STAGE_NOS:
            return True
        prev_no = 9 if stage_no == 11 else (stage_no - 1)
        return self.is_stage_cleared(prev_no, activity_medals)

    def is_course_graduated(self, activity_medals: Dict[str, Any]) -> bool:
        """True when all mandatory stages (1..9 and 11..13, excluding Bonus Stage 10) are Gold-cleared."""
        for st in self.stages:
            if st.is_bonus:
                continue
            if not self.is_stage_cleared(st.stage_no, activity_medals):
                return False
        return True

    def get_next_activity(self, stage_no: int, current_activity_key: str) -> tuple[int, StageActivity]:
        """Return the next sequential (stage_no, StageActivity), skipping Bonus Stage 10 after Stage 9."""
        stage = self.get_stage(stage_no)
        keys = [a.key for a in stage.activities]
        if current_activity_key in keys:
            idx = keys.index(current_activity_key)
            if idx + 1 < len(stage.activities):
                return stage.stage_no, stage.activities[idx + 1]
        max_stage = len(self.stages)
        next_stage_no = 11 if stage.stage_no == 9 else min(max_stage, stage.stage_no + 1)
        next_stage = self.get_stage(next_stage_no)
        return next_stage.stage_no, next_stage.activities[0]

    def resolve_effective_blind_level(
        self, stage: CurriculumStage, settings: Dict[str, Any], activity_key: Optional[str] = None
    ) -> int:
        if not settings.get("blind_auto", True):
            return int(settings.get("blind_level", 1))
        if stage.stage_no == 13:
            return 4
        if activity_key:
            key = f"{stage.stage_no}:{activity_key}"
            medals = settings.get("activity_medals") or {}
            if (medals.get(key) or {}).get("medal") in ("silver", "gold"):
                return 4
            phases = settings.get("activity_blind_phases") or {}
            saved = phases.get(key)
            if saved in (1, 2, 3, 4):
                return int(saved)
        return int(stage.recommended_blind_level)

    def resolve_effective_typing_mode(self, stage: CurriculumStage, settings: Dict[str, Any]) -> str:
        user_pref = settings.get("typing_mode", "auto")
        if user_pref in ("accuracy_first", "speed_first"):
            return user_pref
        if stage.recommended_typing_mode in ("accuracy_first", "speed_first"):
            return stage.recommended_typing_mode
        return "accuracy_first" if stage.stage_no <= 9 else "speed_first"
