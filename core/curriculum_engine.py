"""13-Stage Recommended Curriculum Engine (8-Key Base -> Expansion per row, Center 6-Key Focus, Home+Bottom Words)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List

from core.turkish_text import (
    ALL_TR_Q_LETTERS,
    BOTTOM_ROW_CHARS,
    HOME_ROW_CHARS,
    TOP_ROW_CHARS,
    TURKISH_UNIQUE_CHARS,
)

HOME_BASE8 = frozenset("asdfjklş")
HOME_NEW = frozenset("ghi")
TOP_BASE8 = frozenset("qweruıop")
TOP_NEW = frozenset("tyğü")
BOT_BASE8 = frozenset("zxcvmöç.")
BOT_NEW = frozenset("bn")
CENTER_6 = frozenset("tyghbn")
RPINKY_EXT = frozenset("pğüşi,.")


@dataclass(frozen=True)
class StageActivity:
    key: str
    kind: str        # 'key_drill', 'adjacent', 'alternating', 'combo', 'words', 'weak_review', 'game', 'test', 'shift_upper', 'center_triplets', ...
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


def build_curriculum() -> List[CurriculumStage]:
    return [
        CurriculumStage(
            1, "home_drills", "stage_1_title", "stage_1_desc", "home", 1, "accuracy_first",
            [
                StageActivity("s1_base8", "key_drill", "act_home_base8", "home_base8", target_chars=HOME_BASE8),
                StageActivity("s1_ext", "key_drill", "act_home_ext", "home", target_chars=HOME_ROW_CHARS, new_chars=HOME_NEW),
                StageActivity("s1_adj", "adjacent", "act_adjacent", "home", target_chars=HOME_ROW_CHARS),
                StageActivity("s1_alt", "alternating", "act_alternating", "home", target_chars=HOME_ROW_CHARS),
                StageActivity("s1_combo", "combo", "act_combo", "home", target_chars=HOME_ROW_CHARS),
            ],
        ),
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
        CurriculumStage(
            3, "top_drills", "stage_3_title", "stage_3_desc", "top", 1, "accuracy_first",
            [
                StageActivity("s3_base8", "key_drill", "act_top_base8", "top_base8", target_chars=TOP_BASE8),
                StageActivity("s3_ext", "key_drill", "act_top_ext", "top", target_chars=TOP_ROW_CHARS, new_chars=TOP_NEW),
                StageActivity("s3_adj", "adjacent", "act_adjacent", "top", target_chars=TOP_ROW_CHARS),
                StageActivity("s3_alt", "alternating", "act_alternating", "top", target_chars=TOP_ROW_CHARS),
                StageActivity("s3_combo", "combo", "act_combo", "top", target_chars=TOP_ROW_CHARS),
            ],
        ),
        CurriculumStage(
            4, "top_home_words", "stage_4_title", "stage_4_desc", "home_top", 1, "accuracy_first",
            [
                StageActivity("s4_top_w", "words", "act_top_words", "top", "mixed", target_chars=TOP_ROW_CHARS),
                StageActivity("s4_mix_w", "words", "act_home_top_words", "home_top", "mixed", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS, new_chars=TOP_ROW_CHARS),
                StageActivity("s4_weak", "weak_review", "act_weak_review", "home_top", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
                StageActivity("s4_game", "game", "act_game_mole", "top", "short", "whack_a_mole", target_chars=TOP_ROW_CHARS),
                StageActivity("s4_test", "test", "act_stage_check", "home_top", "mixed", target_chars=HOME_ROW_CHARS | TOP_ROW_CHARS),
            ],
        ),
        CurriculumStage(
            5, "bottom_drills", "stage_5_title", "stage_5_desc", "bottom", 1, "accuracy_first",
            [
                StageActivity("s5_base8", "key_drill", "act_bot_base8", "bottom_base8", target_chars=BOT_BASE8),
                StageActivity("s5_ext", "key_drill", "act_bot_ext", "bottom", target_chars=BOTTOM_ROW_CHARS | {"."}, new_chars=BOT_NEW),
                StageActivity("s5_adj", "adjacent", "act_adjacent", "bottom", target_chars=BOTTOM_ROW_CHARS),
                StageActivity("s5_combo", "combo", "act_combo", "bottom", target_chars=BOTTOM_ROW_CHARS),
            ],
        ),
        CurriculumStage(
            6, "bottom_home_words", "stage_6_title", "stage_6_desc", "home_bottom", 2, "accuracy_first",
            [
                StageActivity("s6_words", "words", "act_home_bot_words", "home_bottom", "mixed", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
                StageActivity("s6_weak", "weak_review", "act_weak_review", "bottom", target_chars=BOTTOM_ROW_CHARS),
                StageActivity("s6_game", "game", "act_game_falling", "home_bottom", "mixed", "falling_letters", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
                StageActivity("s6_test", "test", "act_stage_check", "home_bottom", "mixed", target_chars=HOME_ROW_CHARS | BOTTOM_ROW_CHARS, new_chars=BOTTOM_ROW_CHARS),
            ],
        ),
        CurriculumStage(
            7, "center_reach_focus", "stage_7_title", "stage_7_desc", "center_reach", 1, "accuracy_first",
            [
                StageActivity("s7_center6", "key_drill", "act_center6_drill", "center_reach", target_chars=CENTER_6, new_chars=CENTER_6),
                StageActivity("s7_triplets", "center_triplets", "act_center6_return", "center_reach", target_chars=CENTER_6 | {"f", "j"}, new_chars=CENTER_6),
                StageActivity("s7_words", "words", "act_center6_words", "center_reach", "mixed", target_chars=ALL_TR_Q_LETTERS, new_chars=CENTER_6),
                StageActivity("s7_test", "test", "act_stage_check", "center_reach", "mixed", target_chars=CENTER_6, new_chars=CENTER_6),
            ],
        ),
        CurriculumStage(
            8, "full_words", "stage_8_title", "stage_8_desc", "full", 2, "auto",
            [
                StageActivity("s8_short", "words", "act_words_short", "full", "short", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_med", "words", "act_words_med", "full", "medium", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_long", "words", "act_words_long", "full", "long", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_game", "game", "act_game_shooter", "full", "mixed", "space_shooter", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s8_test", "test", "act_stage_check", "full", "mixed", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
        CurriculumStage(
            9, "turkish_special_and_rpinky", "stage_9_title", "stage_9_desc", "turkish_special", 2, "accuracy_first",
            [
                StageActivity("s9_drill", "key_drill", "act_key_drill", "turkish_special", target_chars=TURKISH_UNIQUE_CHARS, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_rpinky", "key_drill", "act_rpinky_ext", "right_pinky_ext", target_chars=RPINKY_EXT, new_chars=frozenset("ğüiş")),
                StageActivity("s9_words", "words", "act_words_mixed", "turkish_special", "mixed", target_chars=ALL_TR_Q_LETTERS, new_chars=TURKISH_UNIQUE_CHARS),
                StageActivity("s9_test", "test", "act_stage_check", "turkish_special", "mixed", target_chars=TURKISH_UNIQUE_CHARS),
            ],
        ),
        CurriculumStage(
            10, "numbers_symbols_shift", "stage_10_title", "stage_10_desc", "numbers_symbols", 1, "accuracy_first",
            [
                StageActivity("s10_upper", "shift_upper", "act_shift_upper", "shift_upper", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s10_num", "key_drill", "act_numbers", "numbers_symbols", target_chars=frozenset("1234567890*-.,\"'")),
                StageActivity("s10_altgr", "key_drill", "act_altgr", "altgr", target_chars=frozenset("qea23457890*-")),
                StageActivity("s10_test", "test", "act_stage_check", "numbers_symbols", target_chars=frozenset("1234567890*-.,\"'")),
            ],
        ),
        CurriculumStage(
            11, "short_sentences", "stage_11_title", "stage_11_desc", "sentences_short", 3, "speed_first",
            [
                StageActivity("s11_sent", "sentences_short", "act_sent_short", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s11_game", "game", "act_game_race", "full", "mixed", "typing_race", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s11_test", "test", "act_stage_check", "full", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
        CurriculumStage(
            12, "long_paragraphs", "stage_12_title", "stage_12_desc", "sentences_long", 3, "speed_first",
            [
                StageActivity("s12_long", "sentences_long", "act_sent_long", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s12_para", "paragraphs", "act_paragraphs", "full", target_chars=ALL_TR_Q_LETTERS),
                StageActivity("s12_test", "test", "act_stage_check", "full", target_chars=ALL_TR_Q_LETTERS),
            ],
        ),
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
    """Manages the 13-stage curriculum without locking users out of later/earlier stages."""

    def __init__(self) -> None:
        self.stages: List[CurriculumStage] = build_curriculum()
        self.stage_map: Dict[int, CurriculumStage] = {s.stage_no: s for s in self.stages}

    def get_stage(self, stage_no: int) -> CurriculumStage:
        return self.stage_map.get(stage_no, self.stages[0])

    def get_next_activity(self, stage_no: int, current_activity_key: str) -> tuple[int, StageActivity]:
        """Return the next sequential (stage_no, StageActivity) in the 13-stage course."""
        stage = self.get_stage(stage_no)
        keys = [a.key for a in stage.activities]
        if current_activity_key in keys:
            idx = keys.index(current_activity_key)
            if idx + 1 < len(stage.activities):
                return stage.stage_no, stage.activities[idx + 1]
        max_stage = len(self.stages)
        next_stage_no = min(max_stage, stage.stage_no + 1) if stage.stage_no < max_stage else max_stage
        next_stage = self.get_stage(next_stage_no)
        return next_stage.stage_no, next_stage.activities[0]

    def resolve_effective_blind_level(self, stage: CurriculumStage, settings: Dict[str, Any]) -> int:
        if settings.get("blind_auto", True):
            return stage.recommended_blind_level
        return int(settings.get("blind_level", 1))

    def resolve_effective_typing_mode(self, stage: CurriculumStage, settings: Dict[str, Any]) -> str:
        user_pref = settings.get("typing_mode", "auto")
        if user_pref in ("accuracy_first", "speed_first"):
            return user_pref
        if stage.recommended_typing_mode in ("accuracy_first", "speed_first"):
            return stage.recommended_typing_mode
        return "accuracy_first" if stage.stage_no <= 9 else "speed_first"
