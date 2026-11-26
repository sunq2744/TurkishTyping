"""14-Stage Recommended Curriculum Engine (unlocked access, auto settings, resume support)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class StageActivity:
    key: str
    kind: str        # 'intro', 'single', 'adjacent', 'alternating', 'random', 'words', 'weak_review', 'game', 'test'
    title_ko: str
    title_en: str
    scope: str
    length_filter: str = "mixed"
    recommended_game: str = ""


@dataclass(frozen=True)
class CurriculumStage:
    stage_no: int
    code: str
    title_ko: str
    title_en: str
    title_tr: str
    description_ko: str
    scope: str
    recommended_blind_level: int
    recommended_typing_mode: str
    activities: List[StageActivity]


def build_curriculum() -> List[CurriculumStage]:
    return [
        CurriculumStage(
            1, "home_anchor",
            "1단계: 기본 손가락 위치 익히기", "Stage 1: Home Row Finger Anchors", "1. Aşama: Temel Parmak Konumu",
            "검지 기준키(F, J) 돌기를 중심으로 기본 손가락 위치를 익힙니다.",
            "custom", 1, "accuracy_first",
            [
                StageActivity("s1_intro", "single", "기준점 F·J 및 D·K 반복", "Anchor Keys F/J & D/K", "custom"),
                StageActivity("s1_adj", "adjacent", "인접 손가락 연결 (FD, JK, SL)", "Adjacent Finger Pairs", "custom"),
                StageActivity("s1_alt", "alternating", "양손 교차 리듬 훈련", "Two-Hand Alternation", "custom"),
                StageActivity("s1_test", "test", "1단계 자리 숙련도 점검", "Stage 1 Check", "custom"),
            ],
        ),
        CurriculumStage(
            2, "home_full",
            "2단계: ASDF 기본열 전체 연습", "Stage 2: Full Home Row (ASDF...Şİ)", "2. Aşama: Tüm Orta Sıra (ASDF...Şİ)",
            "터키어 기본열 우측의 Ş와 점 있는 i를 포함해 기본열 전체를 연습합니다.",
            "home", 1, "accuracy_first",
            [
                StageActivity("s2_single", "single", "기본열 개별 문자 익히기", "Home Row Single Keys", "home"),
                StageActivity("s2_adj", "adjacent", "기본열 인접 문자 조합 (ş-i 포함)", "Home Row Adjacent Pairs", "home"),
                StageActivity("s2_alt", "alternating", "기본열 양손 교차 입력", "Home Row Alternating Hands", "home"),
                StageActivity("s2_rand", "random", "기본열 무작위 조합", "Home Row Random Drills", "home"),
                StageActivity("s2_test", "test", "2단계 기본열 숙련도 검정", "Stage 2 Check", "home"),
            ],
        ),
        CurriculumStage(
            3, "home_words",
            "3단계: 기본열 실제 단어 연습", "Stage 3: Home Row Real Words", "3. Aşama: Orta Sıra Gerçek Kelimeler",
            "ASDFGHJKLŞİ 문자로만 이루어진 실제 터키어 단어를 연습합니다.",
            "home", 1, "accuracy_first",
            [
                StageActivity("s3_short", "words", "기본열 짧은 단어 (ada, dal, sal 등)", "Short Home Words", "home", "short"),
                StageActivity("s3_med", "words", "기본열 중간 단어 (kaşık, şaka 등)", "Medium Home Words", "home", "medium"),
                StageActivity("s3_weak", "weak_review", "기본열 취약 자리 보충", "Home Row Weak Key Review", "home"),
                StageActivity("s3_game", "game", "추천 게임: 풍선 터뜨리기 (정확도)", "Game: Balloon Pop", "home", "short", "balloon_pop"),
                StageActivity("s3_test", "test", "3단계 단어 숙련도 검정", "Stage 3 Word Check", "home", "mixed"),
            ],
        ),
        CurriculumStage(
            4, "top_drills",
            "4단계: QWER 윗열 자리 연습", "Stage 4: Top Row Drills (QWER...ĞÜ)", "4. Aşama: Üst Sıra Tuş Çalışması",
            "점 없는 ı와 우측 새끼손가락의 ğ, ü를 포함한 윗열 자리를 익힙니다.",
            "top", 1, "accuracy_first",
            [
                StageActivity("s4_single", "single", "윗열 개별 문자 (ı, ğ, ü 포함)", "Top Row Single Keys", "top"),
                StageActivity("s4_adj", "adjacent", "윗열 인접 문자 조합", "Top Row Adjacent Combos", "top"),
                StageActivity("s4_alt", "alternating", "윗열 양손 교차 조합", "Top Row Alternating", "top"),
                StageActivity("s4_rand", "random", "윗열 무작위 조합", "Top Row Random Drills", "top"),
                StageActivity("s4_test", "test", "4단계 윗열 숙련도 검정", "Stage 4 Check", "top"),
            ],
        ),
        CurriculumStage(
            5, "top_words",
            "5단계: 윗열 실제 단어 연습", "Stage 5: Top Row Real Words", "5. Aşama: Üst Sıra Gerçek Kelimeler",
            "QWERTYUIOPĞÜ 문자로만 구성된 실제 터키어 단어를 입력합니다.",
            "top", 1, "accuracy_first",
            [
                StageActivity("s5_short", "words", "윗열 짧은 단어 (ot, top, tür, ütü 등)", "Short Top Row Words", "top", "short"),
                StageActivity("s5_mixed", "words", "윗열 혼합 단어 (yurt, tere 등)", "Mixed Top Row Words", "top", "mixed"),
                StageActivity("s5_game", "game", "추천 게임: 두더지 잡기 (반응속도)", "Game: Whack-a-Mole", "top", "short", "whack_a_mole"),
                StageActivity("s5_test", "test", "5단계 윗열 단어 검정", "Stage 5 Check", "top", "mixed"),
            ],
        ),
        CurriculumStage(
            6, "home_top_mix",
            "6단계: 기본열과 윗열 혼합 연습", "Stage 6: Home + Top Row Combined", "6. Aşama: Orta ve Üst Sıra Karışık",
            "기본열과 윗열 사이를 부드럽게 오가는 단어들을 연습합니다.",
            "home_top", 2, "accuracy_first",
            [
                StageActivity("s6_combo", "random", "상·중단 수직 이동 조합", "Home+Top Vertical Drills", "home_top"),
                StageActivity("s6_short", "words", "기본+윗열 짧은/중간 단어", "Home+Top Real Words", "home_top", "mixed"),
                StageActivity("s6_weak", "weak_review", "상·중단 취약 문자 집중 보충", "Weak Key Booster", "home_top"),
                StageActivity("s6_test", "test", "6단계 혼합 숙련도 검정", "Stage 6 Check", "home_top", "mixed"),
            ],
        ),
        CurriculumStage(
            7, "bottom_drills",
            "7단계: ZXCV 아랫열 자리 연습", "Stage 7: Bottom Row Drills (ZXCV...ÖÇ)", "7. Aşama: Alt Sıra Tuş Çalışması",
            "하단 이동 손가락과 우측의 ö, ç 자리를 정확하게 익힙니다.",
            "bottom", 1, "accuracy_first",
            [
                StageActivity("s7_single", "single", "아랫열 개별 문자 (ö, ç 포함)", "Bottom Row Single Keys", "bottom"),
                StageActivity("s7_adj", "adjacent", "아랫열 인접 조합", "Bottom Row Adjacent", "bottom"),
                StageActivity("s7_rand", "random", "아랫열 무작위 조합", "Bottom Row Random Drills", "bottom"),
                StageActivity("s7_test", "test", "7단계 아랫열 자리 검정", "Stage 7 Check", "bottom"),
            ],
        ),
        CurriculumStage(
            8, "bottom_words",
            "8단계: 아랫열 문자 비중이 높은 실제 단어 연습", "Stage 8: Bottom-Heavy Real Words", "8. Aşama: Alt Sıra Ağırlıklı Kelimeler",
            "아랫열 문자(z,x,c,v,b,n,m,ö,ç) 비중이 50% 이상인 실제 단어를 집중 연습합니다.",
            "bottom", 2, "accuracy_first",
            [
                StageActivity("s8_words", "words", "아랫열 고비중 단어 (çözüm, böcek, göz 등)", "Bottom-Heavy Words", "bottom", "mixed"),
                StageActivity("s8_weak", "weak_review", "아랫열 취약 문자 보충", "Bottom Weak Review", "bottom"),
                StageActivity("s8_game", "game", "추천 게임: 낙하 타자 (속도 적응)", "Game: Falling Words", "bottom", "mixed", "falling_letters"),
                StageActivity("s8_test", "test", "8단계 아랫열 단어 검정", "Stage 8 Check", "bottom", "mixed"),
            ],
        ),
        CurriculumStage(
            9, "full_words",
            "9단계: 전체열 혼합 단어 연습", "Stage 9: Full Keyboard Word Mastery", "9. Aşama: Tüm Klavye Kelime Çalışması",
            "터키어 Q 3개 열 전체를 활용하는 다양한 길이의 일상 어휘를 연습합니다.",
            "full", 2, "auto",
            [
                StageActivity("s9_short", "words", "고빈도 짧은 단어 (2~4글자)", "Short High-Freq Words", "full", "short"),
                StageActivity("s9_med", "words", "중간 길이 단어 (5~7글자)", "Medium Words", "full", "medium"),
                StageActivity("s9_long", "words", "긴 단어 도전 (8글자 이상)", "Long Turkish Words", "full", "long"),
                StageActivity("s9_game", "game", "추천 게임: 우주 슈팅 (콤보 유지)", "Game: Space Shooter", "full", "mixed", "space_shooter"),
                StageActivity("s9_test", "test", "9단계 전체 단어 검정", "Stage 9 Check", "full", "mixed"),
            ],
        ),
        CurriculumStage(
            10, "turkish_special",
            "10단계: 터키어 고유 문자 집중 연습", "Stage 10: Turkish Special Characters Focus", "10. Aşama: Türkçe Özel Harfler",
            "혼동하기 쉬운 ı↔i, ğ↔ü, ö↔ç, ş↔s 문자를 집중 훈련합니다.",
            "turkish_special", 2, "accuracy_first",
            [
                StageActivity("s10_drill", "random", "고유 문자(ç,ğ,ı,i,ö,ş,ü) 집중 조합", "Special Char Drills", "turkish_special"),
                StageActivity("s10_words", "words", "고유 문자 포함 실제 단어 집중", "Special Char Words", "turkish_special", "mixed"),
                StageActivity("s10_test", "test", "10단계 고유 문자 검정", "Stage 10 Check", "turkish_special", "mixed"),
            ],
        ),
        CurriculumStage(
            11, "numbers_symbols_shift",
            "11단계: 숫자, 기호, Shift, AltGr 및 대문자 연습", "Stage 11: Numbers, Symbols, Shift & AltGr", "11. Aşama: Rakam, Sembol, Shift ve AltGr",
            "대문자 İ/I 구분과 숫자열, 문장부호, AltGr(₺, €, @) 기호를 익힙니다.",
            "numbers_symbols", 1, "accuracy_first",
            [
                StageActivity("s11_upper", "shift_upper", "Shift 대문자 변환 (i→İ, ı→I 주의)", "Shift & Turkish Capitals", "shift_upper"),
                StageActivity("s11_num", "random", "숫자 및 문장부호 자리 연습", "Numbers & Punctuation", "numbers_symbols"),
                StageActivity("s11_altgr", "random", "AltGr 특수기호 (₺, €, @, <, >, |)", "AltGr Symbols", "altgr"),
                StageActivity("s11_test", "test", "11단계 기호·대문자 검정", "Stage 11 Check", "numbers_symbols"),
            ],
        ),
        CurriculumStage(
            12, "short_sentences",
            "12단계: 짧은 문장 연습", "Stage 12: Short Turkish Sentences", "12. Aşama: Kısa Cümle Çalışması",
            "대문자와 마침표·쉼표가 포함된 실용적인 짧은 터키어 문장을 연습합니다.",
            "sentences_short", 3, "speed_first",
            [
                StageActivity("s12_sent", "sentences_short", "일상 짧은 문장 연습", "Short Sentences", "full"),
                StageActivity("s12_game", "game", "추천 게임: 타자 레이싱 (페이스 유지)", "Game: Typing Race", "full", "mixed", "typing_race"),
                StageActivity("s12_test", "test", "12단계 단문 검정", "Stage 12 Check", "full"),
            ],
        ),
        CurriculumStage(
            13, "long_paragraphs",
            "13단계: 긴 문장 및 문단 연습", "Stage 13: Long Sentences & Paragraphs", "13. Aşama: Uzun Cümle ve Paragraflar",
            "가상 키보드 의존도를 줄이고 긴 호흡의 문장과 문단을 매끄럽게 입력합니다.",
            "sentences_long", 3, "speed_first",
            [
                StageActivity("s13_long", "sentences_long", "긴 문장 호흡 유지 연습", "Long Sentences", "full"),
                StageActivity("s13_para", "paragraphs", "실전 문단 연습", "Paragraph Practice", "full"),
                StageActivity("s13_test", "test", "13단계 문단 숙련도 검정", "Stage 13 Check", "full"),
            ],
        ),
        CurriculumStage(
            14, "final_certification",
            "14단계: 종합 타자 숙련도 검정", "Stage 14: Comprehensive Typing Certification", "14. Aşama: Kapsamlı Yazma Sınavı",
            "블라인드 타자 상태에서 전체 어휘와 문단의 최종 타자 속도와 정확도를 검증합니다.",
            "certification", 4, "speed_first",
            [
                StageActivity("s14_1m", "cert_1m", "1분 표준 타자 검정", "1-Minute Standard Test", "full"),
                StageActivity("s14_3m", "cert_3m", "3분 집중 타자 검정", "3-Minute Endurance Test", "full"),
                StageActivity("s14_5m", "cert_5m", "5분 종합 마스터 검정", "5-Minute Master Certification", "full"),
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
