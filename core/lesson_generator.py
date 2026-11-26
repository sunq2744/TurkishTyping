"""Lesson, word, combo, sentence, and external text generator with strict scope & exclusion rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import random
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from core.adaptive_learning import AdaptiveSampler
from core.keyboard_engine import KeyboardEngine
from core.turkish_text import (
    ALL_TR_Q_LETTERS,
    BOTTOM_ROW_CHARS,
    HOME_ROW_CHARS,
    TOP_ROW_CHARS,
    TURKISH_UNIQUE_CHARS,
    normalize_tr,
    tr_lower,
    tr_upper,
)


@dataclass
class GeneratedLesson:
    """Output of LessonGenerator. Never mixes fake strings into word mode."""
    ok: bool
    target_text: str
    words: List[str] = field(default_factory=list)
    active_chars: Set[str] = field(default_factory=set)
    insufficient_reason: str = ""
    available_count: int = 0
    alternatives: List[str] = field(default_factory=list)
    sentence_meanings: Dict[str, str] = field(default_factory=dict)


def load_text_file_safely(path: Path) -> Tuple[str, str]:
    """
    Load user `.txt` file supporting UTF-8 (with/without BOM) and Windows-1254 (Turkish ANSI).
    Raises ValueError with clear user-facing encoding diagnosis if unreadable.
    """
    if not path.exists():
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {path}")
    raw = path.read_bytes()
    if not raw:
        raise ValueError("선택한 텍스트 파일이 비어 있습니다.")

    # Reject binary files containing NUL bytes
    if b"\x00" in raw:
        raise ValueError("지원하지 않는 바이너리 또는 인코딩 형식입니다. UTF-8 또는 Windows-1254 TXT 파일을 선택해 주세요.")

    for enc in ("utf-8-sig", "utf-8", "cp1254"):
        try:
            decoded = raw.decode(enc)
            cleaned = "\n".join(line.strip() for line in decoded.splitlines() if line.strip())
            return normalize_tr(cleaned), enc
        except UnicodeDecodeError:
            continue

    raise ValueError("인코딩 오류: UTF-8 또는 터키어 Windows-1254 형식으로 읽을 수 없는 파일입니다.")


class LessonGenerator:
    """Generates key drills, combos, strictly-filtered Turkish words, and sentences."""

    def __init__(
        self,
        keyboard_engine: Optional[KeyboardEngine] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.kb = keyboard_engine or KeyboardEngine()
        self.rng = rng or random.Random()

    # ---------------- Key & Combo Drills ----------------
    def generate_key_drill(
        self,
        scope: str = "home",
        drill_style: str = "random",  # 'single', 'adjacent', 'alternating', 'random', 'shift_upper'
        custom_chars: Optional[Set[str]] = None,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        adaptive_weights: Optional[Dict[str, int]] = None,
        recent_error_chars: Optional[Set[str]] = None,
        group_count: int = 12,
        group_size: int = 4,
    ) -> GeneratedLesson:
        base_chars = self.kb.get_scope_chars(scope, custom_chars)
        if not base_chars:
            base_chars = list(self.kb.rows_meta["home"])

        stats = char_stats_map or {}
        sampler = AdaptiveSampler(adaptive_weights, recent_error_chars, rng=self.rng)
        groups: List[str] = []

        if drill_style == "single":
            for i in range(group_count):
                ch = base_chars[i % len(base_chars)]
                groups.append(ch * group_size)
        elif drill_style == "adjacent" and len(base_chars) >= 2:
            for i in range(group_count):
                idx = i % (len(base_chars) - 1)
                pair = base_chars[idx] + base_chars[idx + 1]
                groups.append((pair * ((group_size + 1) // 2))[:group_size])
        elif drill_style == "alternating":
            lefts = [c for c in base_chars if c in self.kb.get_scope_chars("left_hand")]
            rights = [c for c in base_chars if c in self.kb.get_scope_chars("right_hand")]
            if lefts and rights:
                for _ in range(group_count):
                    l_ch = self.rng.choice(lefts)
                    r_ch = self.rng.choice(rights)
                    groups.append("".join(l_ch if j % 2 == 0 else r_ch for j in range(group_size)))
            else:
                drill_style = "random"

        if drill_style in ("random", "shift_upper") or not groups:
            sampled = sampler.sample_characters(base_chars, stats, group_count * group_size)
            if scope == "shift_upper" or drill_style == "shift_upper":
                sampled = [
                    tr_upper(c) if (idx % 3 == 0 and c.isalpha()) else c
                    for idx, c in enumerate(sampled)
                ]
            for i in range(0, len(sampled), group_size):
                groups.append("".join(sampled[i : i + group_size]))

        text = " ".join(groups)
        active = set(base_chars)
        if scope == "shift_upper" or drill_style == "shift_upper":
            active |= {tr_upper(c) for c in base_chars if c.isalpha()}
        return GeneratedLesson(ok=True, target_text=text, words=groups, active_chars=active)

    # ---------------- Real Word Filtering & Generation ----------------
    def filter_words(
        self,
        words_pool: Sequence[Dict[str, Any]],
        scope: str = "full",
        length_filter: str = "mixed",         # 'short' (2..4), 'medium' (5..7), 'long' (8+), 'mixed'
        freq_limit: Optional[int] = None,     # 100, 500, 1000, 5000, None
        category: Optional[str] = None,
        custom_chars: Optional[Set[str]] = None,
        bottom_min_ratio: float = 0.50,
        only_words_set: Optional[Set[str]] = None,
        weak_chars_focus: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Strictly filter real Turkish words according to physical row, length, frequency, and custom keys.
        NEVER relaxes constraints silently.
        """
        allowed_set: Optional[Set[str]] = None
        if scope == "home":
            allowed_set = set(HOME_ROW_CHARS)
        elif scope == "top":
            allowed_set = set(TOP_ROW_CHARS)
        elif scope == "home_top":
            allowed_set = set(HOME_ROW_CHARS | TOP_ROW_CHARS)
        elif scope == "left_hand":
            allowed_set = set(self.kb.get_scope_chars("left_hand"))
        elif scope == "right_hand":
            allowed_set = set(self.kb.get_scope_chars("right_hand"))
        elif scope.startswith("finger:"):
            allowed_set = set(self.kb.get_scope_chars(scope))
        elif scope == "custom" and custom_chars:
            allowed_set = {tr_lower(c) for c in custom_chars}

        matched: List[Dict[str, Any]] = []
        for w in words_pool:
            word_str = w["word"]
            w_low = tr_lower(word_str)
            w_len = int(w["length"])

            if only_words_set is not None and (word_str not in only_words_set and w_low not in only_words_set):
                continue

            if freq_limit is not None and int(w.get("freq_rank", 99999)) > freq_limit:
                continue

            if category and category != "all" and w.get("category") != category:
                continue

            if length_filter == "short" and not (2 <= w_len <= 4):
                continue
            if length_filter == "medium" and not (5 <= w_len <= 7):
                continue
            if length_filter == "long" and not (w_len >= 8):
                continue

            # Exclude rare loanwords (q/w/x) from standard Turkish pools unless full/loanword/custom requested
            if w.get("is_loanword") and scope not in ("full", "all_letters", "custom", "loanwords"):
                continue

            # Row / key constraint check
            if allowed_set is not None:
                if not all(ch in allowed_set for ch in w_low):
                    continue
            elif scope == "bottom":
                # Bottom-row focused mixed words: full keyboard allowed, bottom_ratio >= threshold
                if float(w.get("bottom_ratio", 0.0)) < bottom_min_ratio:
                    continue
            elif scope == "turkish_special":
                if not any(ch in TURKISH_UNIQUE_CHARS for ch in word_str):
                    continue
            elif scope == "weak_focus" and weak_chars_focus:
                if not any(ch in weak_chars_focus for ch in w_low):
                    continue

            matched.append(w)

        return matched

    def generate_word_lesson(
        self,
        words_pool: Sequence[Dict[str, Any]],
        scope: str = "full",
        length_filter: str = "mixed",
        freq_limit: Optional[int] = None,
        category: Optional[str] = None,
        custom_chars: Optional[Set[str]] = None,
        bottom_min_ratio: float = 0.50,
        only_words_set: Optional[Set[str]] = None,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        adaptive_weights: Optional[Dict[str, int]] = None,
        recent_error_chars: Optional[Set[str]] = None,
        word_count: int = 18,
        min_required_unique: int = 3,
        capitalize_mode: bool = False,
    ) -> GeneratedLesson:
        stats = char_stats_map or {}
        weak_set = {
            ch for ch, st in stats.items()
            if st.get("mastery_level") in ("very_weak", "weak")
        } | ({tr_lower(c) for c in recent_error_chars} if recent_error_chars else set())

        effective_scope = scope
        if scope == "weak_focus" and not weak_set:
            # No weak keys yet -> gracefully use full vocabulary without claiming fake error
            effective_scope = "full"

        candidates = self.filter_words(
            words_pool=words_pool,
            scope=effective_scope,
            length_filter=length_filter,
            freq_limit=freq_limit,
            category=category,
            custom_chars=custom_chars,
            bottom_min_ratio=bottom_min_ratio,
            only_words_set=only_words_set,
            weak_chars_focus=weak_set,
        )

        effective_min = 1 if only_words_set is not None else min_required_unique
        if len(candidates) < effective_min:
            alts: List[str] = []
            if length_filter != "mixed":
                alts.append("expand_length")
            if freq_limit is not None:
                alts.append("relax_frequency")
            if scope not in ("full", "all_letters"):
                alts.append("expand_scope")
            alts.append("switch_to_combos")
            return GeneratedLesson(
                ok=False,
                target_text="",
                words=[],
                active_chars=set(self.kb.get_scope_chars(scope, custom_chars)),
                insufficient_reason="선택한 키 범위 및 조건을 만족하는 실제 터키어 단어가 부족합니다.",
                available_count=len(candidates),
                alternatives=alts,
            )

        sampler = AdaptiveSampler(adaptive_weights, recent_error_chars, rng=self.rng)
        chosen_words: List[str] = []
        bottom_char_usage: Dict[str, int] = {c: 0 for c in BOTTOM_ROW_CHARS}

        for _ in range(word_count):
            weights: List[float] = []
            for entry in candidates:
                w_str = entry["word"]
                score = sampler.score_word(entry, stats)
                # Prevent monotonous word repeats
                if chosen_words and chosen_words[-1] == w_str:
                    score *= 0.05
                elif w_str in chosen_words[-4:]:
                    score *= 0.35

                # Anti-monopoly bonus for bottom row mode so diverse bottom chars (ç, ö, z, v, b, c) appear
                if scope == "bottom":
                    w_bottom_chars = {c for c in tr_lower(w_str) if c in BOTTOM_ROW_CHARS}
                    if w_bottom_chars:
                        rarity_bonus = sum(1.0 / (1.0 + bottom_char_usage.get(c, 0)) for c in w_bottom_chars)
                        score *= (1.0 + rarity_bonus * 0.5)
                weights.append(max(0.05, score))

            picked = self.rng.choices(candidates, weights=weights, k=1)[0]
            out_w = picked["word"]
            if capitalize_mode or scope == "shift_upper":
                out_w = tr_upper(out_w[0]) + out_w[1:]
            chosen_words.append(out_w)
            for c in tr_lower(out_w):
                if c in bottom_char_usage:
                    bottom_char_usage[c] += 1

        if scope in ("bottom", "full", "all_letters", "turkish_special", "weak_focus"):
            active_chars = set(ALL_TR_Q_LETTERS)
        else:
            active_chars = set(self.kb.get_scope_chars(scope, custom_chars))
        if capitalize_mode or scope == "shift_upper":
            active_chars |= {tr_upper(c) for c in list(active_chars) if c.isalpha()}

        return GeneratedLesson(
            ok=True,
            target_text=" ".join(chosen_words),
            words=chosen_words,
            active_chars=active_chars,
            available_count=len(candidates),
        )

    # ---------------- Sentence & Paragraph Generation ----------------
    def generate_sentence_lesson(
        self,
        sentences_pool: Sequence[Dict[str, Any]],
        length_type: str = "short",   # 'short', 'long', 'paragraph'
        count: int = 3,
    ) -> GeneratedLesson:
        filtered = [s for s in sentences_pool if s.get("length_type") == length_type]
        if not filtered:
            filtered = list(sentences_pool)
        if not filtered:
            return GeneratedLesson(
                ok=False,
                target_text="",
                insufficient_reason="조건에 맞는 문장 데이터가 없습니다(제외 단어 설정 확인).",
                alternatives=["expand_scope"],
            )

        k = min(count if length_type != "paragraph" else 1, len(filtered))
        picked = self.rng.sample(filtered, k=k)
        full_tr = " ".join(p["text_tr"] for p in picked)
        en_joined = " ".join(p.get("meaning_en", "") for p in picked if p.get("meaning_en")).strip()
        ko_joined = " ".join(p.get("meaning_ko", "") for p in picked if p.get("meaning_ko")).strip()

        active_chars = set(ALL_TR_Q_LETTERS) | {tr_upper(c) for c in ALL_TR_Q_LETTERS} | set(".,!?;:'\"()- ")
        return GeneratedLesson(
            ok=True,
            target_text=full_tr,
            words=full_tr.split(),
            active_chars=active_chars,
            available_count=len(filtered),
            sentence_meanings={"en": en_joined, "ko": ko_joined},
        )
