"""14-Stage Recommended Curriculum Engine (fully localized via i18n keys, balanced key drills)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class StageActivity:
    key: str
    kind: str        # 'key_drill', 'adjacent', 'alternating', 'combo', 'words', 'weak_review', 'game', 'test', 'shift_upper', ...
    title_i18n: str
    scope: str
    length_filter: str = "mixed"
    recommended_game: str = ""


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
            1, "home_anchor", "stage_1_title", "stage_1_desc", "custom", 1, "accuracy_first",
            [
                StageActivity("s1_intro", "key_drill", "act_anchor", "custom"),
                StageActivity("s1_adj", "adjacent", "act_adjacent", "custom"),
                StageActivity("s1_alt", "alternating", "act_alternating", "custom"),
                StageActivity("s1_test", "test", "act_stage_check", "custom"),
            ],
        ),
        CurriculumStage(
            2, "home_full", "stage_2_title", "stage_2_desc", "home", 1, "accuracy_first",
            [
                StageActivity("s2_single", "key_drill", "act_key_drill", "home"),
                StageActivity("s2_adj", "adjacent", "act_adjacent", "home"),
                StageActivity("s2_alt", "alternating", "act_alternating", "home"),
                StageActivity("s2_rand", "combo", "act_combo", "home"),
                StageActivity("s2_test", "test", "act_stage_check", "home"),
            ],
        ),
        CurriculumStage(
            3, "home_words", "stage_3_title", "stage_3_desc", "home", 1, "accuracy_first",
            [
                StageActivity("s3_short", "words", "act_words_short", "home", "short"),
                StageActivity("s3_med", "words", "act_words_med", "home", "medium"),
                StageActivity("s3_weak", "weak_review", "act_weak_review", "home"),
                StageActivity("s3_game", "game", "act_game_balloon", "home", "short", "balloon_pop"),
                StageActivity("s3_test", "test", "act_stage_check", "home", "mixed"),
            ],
        ),
        CurriculumStage(
            4, "top_drills", "stage_4_title", "stage_4_desc", "top", 1, "accuracy_first",
            [
                StageActivity("s4_single", "key_drill", "act_key_drill", "top"),
                StageActivity("s4_adj", "adjacent", "act_adjacent", "top"),
                StageActivity("s4_alt", "alternating", "act_alternating", "top"),
                StageActivity("s4_rand", "combo", "act_combo", "top"),
                StageActivity("s4_test", "test", "act_stage_check", "top"),
            ],
        ),
        CurriculumStage(
            5, "top_words", "stage_5_title", "stage_5_desc", "top", 1, "accuracy_first",
            [
                StageActivity("s5_short", "words", "act_words_short", "top", "short"),
                StageActivity("s5_mixed", "words", "act_words_mixed", "top", "mixed"),
                StageActivity("s5_game", "game", "act_game_mole", "top", "short", "whack_a_mole"),
                StageActivity("s5_test", "test", "act_stage_check", "top", "mixed"),
            ],
        ),
        CurriculumStage(
            6, "home_top_mix", "stage_6_title", "stage_6_desc", "home_top", 2, "accuracy_first",
            [
                StageActivity("s6_combo", "key_drill", "act_key_drill", "home_top"),
                StageActivity("s6_short", "words", "act_words_mixed", "home_top", "mixed"),
                StageActivity("s6_weak", "weak_review", "act_weak_review", "home_top"),
                StageActivity("s6_test", "test", "act_stage_check", "home_top", "mixed"),
            ],
        ),
        CurriculumStage(
            7, "bottom_drills", "stage_7_title", "stage_7_desc", "bottom", 1, "accuracy_first",
            [
                StageActivity("s7_single", "key_drill", "act_key_drill", "bottom"),
                StageActivity("s7_adj", "adjacent", "act_adjacent", "bottom"),
                StageActivity("s7_rand", "combo", "act_combo", "bottom"),
                StageActivity("s7_test", "test", "act_stage_check", "bottom"),
            ],
        ),
        CurriculumStage(
            8, "bottom_words", "stage_8_title", "stage_8_desc", "bottom", 2, "accuracy_first",
            [
                StageActivity("s8_words", "words", "act_words_mixed", "bottom", "mixed"),
                StageActivity("s8_weak", "weak_review", "act_weak_review", "bottom"),
                StageActivity("s8_game", "game", "act_game_falling", "bottom", "mixed", "falling_letters"),
                StageActivity("s8_test", "test", "act_stage_check", "bottom", "mixed"),
            ],
        ),
        CurriculumStage(
            9, "full_words", "stage_9_title", "stage_9_desc", "full", 2, "auto",
            [
                StageActivity("s9_short", "words", "act_words_short", "full", "short"),
                StageActivity("s9_med", "words", "act_words_med", "full", "medium"),
                StageActivity("s9_long", "words", "act_words_long", "full", "long"),
                StageActivity("s9_game", "game", "act_game_shooter", "full", "mixed", "space_shooter"),
                StageActivity("s9_test", "test", "act_stage_check", "full", "mixed"),
            ],
        ),
        CurriculumStage(
            10, "turkish_special", "stage_10_title", "stage_10_desc", "turkish_special", 2, "accuracy_first",
            [
                StageActivity("s10_drill", "key_drill", "act_key_drill", "turkish_special"),
                StageActivity("s10_words", "words", "act_words_mixed", "turkish_special", "mixed"),
                StageActivity("s10_test", "test", "act_stage_check", "turkish_special", "mixed"),
            ],
        ),
        CurriculumStage(
            11, "numbers_symbols_shift", "stage_11_title", "stage_11_desc", "numbers_symbols", 1, "accuracy_first",
            [
                StageActivity("s11_upper", "shift_upper", "act_shift_upper", "shift_upper"),
                StageActivity("s11_num", "key_drill", "act_numbers", "numbers_symbols"),
                StageActivity("s11_altgr", "key_drill", "act_altgr", "altgr"),
                StageActivity("s11_test", "test", "act_stage_check", "numbers_symbols"),
            ],
        ),
        CurriculumStage(
            12, "short_sentences", "stage_12_title", "stage_12_desc", "sentences_short", 3, "speed_first",
            [
                StageActivity("s12_sent", "sentences_short", "act_sent_short", "full"),
                StageActivity("s12_game", "game", "act_game_race", "full", "mixed", "typing_race"),
                StageActivity("s12_test", "test", "act_stage_check", "full"),
            ],
        ),
        CurriculumStage(
            13, "long_paragraphs", "stage_13_title", "stage_13_desc", "sentences_long", 3, "speed_first",
            [
                StageActivity("s13_long", "sentences_long", "act_sent_long", "full"),
                StageActivity("s13_para", "paragraphs", "act_paragraphs", "full"),
                StageActivity("s13_test", "test", "act_stage_check", "full"),
            ],
        ),
        CurriculumStage(
            14, "final_certification", "stage_14_title", "stage_14_desc", "certification", 4, "speed_first",
            [
                StageActivity("s14_1m", "cert_1m", "act_cert_1m", "full"),
                StageActivity("s14_3m", "cert_3m", "act_cert_3m", "full"),
                StageActivity("s14_5m", "cert_5m", "act_cert_5m", "full"),
            ],
        ),
    ]


class CurriculumEngine:
    """Manages the 14-stage curriculum without locking users out of later/earlier stages."""

    def __init__(self) -> None:
        self.stages: List[CurriculumStage] = build_curriculum()
        self.stage_map: Dict[int, CurriculumStage] = {s.stage_no: s for s in self.stages}

    def get_stage(self, stage_no: int) -> CurriculumStage:
        return self.stage_map.get(stage_no, self.stages[0])

    def get_next_activity(self, stage_no: int, current_activity_key: str) -> tuple[int, StageActivity]:
        """Return the next sequential (stage_no, StageActivity) in the 14-stage course."""
        stage = self.get_stage(stage_no)
        keys = [a.key for a in stage.activities]
        if current_activity_key in keys:
            idx = keys.index(current_activity_key)
            if idx + 1 < len(stage.activities):
                return stage.stage_no, stage.activities[idx + 1]
        next_stage_no = min(14, stage.stage_no + 1) if stage.stage_no < 14 else 14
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
        return "accuracy_first" if stage.stage_no <= 8 else "speed_first"
