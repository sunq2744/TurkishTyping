"""Lesson, word, combo, sentence, and external text generator with Balanced Key-Drill & Exclusion rules."""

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
    """Output of LessonGenerator. `is_key_drill=True` enables the Gaze-Fixed Single-Key Conveyor UI."""
    ok: bool
    target_text: str
    words: List[str] = field(default_factory=list)
    active_chars: Set[str] = field(default_factory=set)
    insufficient_reason: str = ""
    available_count: int = 0
    alternatives: List[str] = field(default_factory=list)
    sentence_meanings: Dict[str, str] = field(default_factory=dict)
    is_key_drill: bool = False


def load_text_file_safely(path: Path) -> Tuple[str, str]:
    """Load user `.txt` file supporting UTF-8 and Windows-1254 (Turkish ANSI)."""
    if not path.exists():
        raise FileNotFoundError(str(path))
    raw = path.read_bytes()
    if not raw:
        raise ValueError("empty_file")
    if b"\x00" in raw:
        raise ValueError("binary_encoding_error")

    for enc in ("utf-8-sig", "utf-8", "cp1254"):
        try:
            decoded = raw.decode(enc)
            cleaned = "\n".join(line.strip() for line in decoded.splitlines() if line.strip())
            return normalize_tr(cleaned), enc
        except UnicodeDecodeError:
            continue

    raise ValueError("unsupported_encoding")


class LessonGenerator:
    """Generates balanced key-position drills, combos, strictly-filtered Turkish words, and sentences."""

    def __init__(
        self,
        keyboard_engine: Optional[KeyboardEngine] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.kb = keyboard_engine or KeyboardEngine()
        self.rng = rng or random.Random()

    # ---------------- Key Position & Combo Drills (v1.2 Shuffle-Bag) ----------------
    def generate_key_drill(
        self,
        scope: str = "home",
        drill_style: str = "key_drill",  # 'key_drill' (default balanced), 'adjacent', 'alternating', 'combo', 'shift_upper', 'same_key_repeat'
        custom_chars: Optional[Set[str]] = None,
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        adaptive_weights: Optional[Dict[str, int]] = None,
        recent_error_chars: Optional[Set[str]] = None,
        item_count: int = 32,
        group_count: Optional[int] = None,
        group_size: int = 4,
    ) -> GeneratedLesson:
        item_count = max(5, int(item_count))
        eff_groups = group_count if group_count is not None else max(3, (item_count + group_size - 1) // group_size)
        base_chars = self.kb.get_scope_chars(scope, custom_chars)
        if not base_chars:
            base_chars = list(self.kb.rows_meta["home"])

        stats = char_stats_map or {}
        sampler = AdaptiveSampler(adaptive_weights, recent_error_chars, rng=self.rng)
        active = set(base_chars)

        # Map legacy 'single' to balanced 'key_drill' so default drills NEVER produce EEEE JJJJ!
        if drill_style == "single":
            drill_style = "key_drill"

        # 1. Explicit opt-in Same-Key Repeat mode (ONLY when explicitly requested in Free Practice)
        if drill_style == "same_key_repeat":
            groups = [base_chars[i % len(base_chars)] * group_size for i in range(eff_groups)]
            return GeneratedLesson(ok=True, target_text=" ".join(groups), words=groups, active_chars=active, is_key_drill=False)

        # 2. Multi-character Word-like Combo mode ('combo')
        if drill_style in ("combo", "random_groups"):
            sampled = sampler.sample_characters(base_chars, stats, eff_groups * group_size)
            groups = ["".join(sampled[i : i + group_size]) for i in range(0, len(sampled), group_size)]
            return GeneratedLesson(ok=True, target_text=" ".join(groups), words=groups, active_chars=active, is_key_drill=False)

        # 3. Gaze-Fixed Single-Character Position Drills ('key_drill', 'adjacent', 'alternating', 'shift_upper', 'random')
        seq: List[str] = []
        if drill_style == "adjacent" and len(base_chars) >= 2:
            # Order base_chars by TRUE physical keyboard (row, col) so adjacent drills pair real neighbors!
            pos_rank = {
                tr_lower(k.get("normal", "")): (int(k.get("row", 9)), idx_k)
                for idx_k, k in enumerate(self.kb.keys)
                if k.get("normal")
            }
            ordered = sorted(base_chars, key=lambda ch: pos_rank.get(tr_lower(ch), (99, 99)))
            pairs: List[Tuple[str, str]] = [
                (ordered[i], ordered[i + 1]) for i in range(len(ordered) - 1)
            ]
            while len(seq) < item_count:
                self.rng.shuffle(pairs)
                for a, b in pairs:
                    if seq and seq[-1] == a:
                        seq.extend([b, a])
                    else:
                        seq.extend([a, b])
                    if len(seq) >= item_count:
                        break
            seq = seq[:item_count]
        elif drill_style == "alternating":
            lefts = [c for c in base_chars if c in self.kb.get_scope_chars("left_hand")]
            rights = [c for c in base_chars if c in self.kb.get_scope_chars("right_hand")]
            if lefts and rights:
                l_seq = sampler.sample_balanced_key_sequence(lefts, stats, (item_count + 1) // 2)
                r_seq = sampler.sample_balanced_key_sequence(rights, stats, (item_count + 1) // 2)
                for l_c, r_c in zip(l_seq, r_seq):
                    seq.extend([l_c, r_c])
                seq = seq[:item_count]

        if not seq:
            seq = sampler.sample_balanced_key_sequence(base_chars, stats, count=item_count)

        if scope == "shift_upper" or drill_style == "shift_upper":
            seq = [
                tr_upper(c) if (idx % 2 == 0 and c.isalpha()) else c
                for idx, c in enumerate(seq)
            ]
            active |= {tr_upper(c) for c in base_chars if c.isalpha()}

        # Contiguous sequence for Gaze-Fixed mode (advances automatically on each correct character without Space!)
        text = "".join(seq)
        return GeneratedLesson(ok=True, target_text=text, words=seq, active_chars=active, is_key_drill=True)

    # ---------------- Real Word Filtering & Generation ----------------
    def filter_words(
        self,
        words_pool: Sequence[Dict[str, Any]],
        scope: str = "full",
        length_filter: str = "mixed",
        freq_limit: Optional[int] = None,
        category: Optional[str] = None,
        custom_chars: Optional[Set[str]] = None,
        bottom_min_ratio: float = 0.50,
        only_words_set: Optional[Set[str]] = None,
        weak_chars_focus: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        allowed_set: Optional[Set[str]] = None
        if scope == "home_base8":
            allowed_set = set(self.kb.get_scope_chars("home_base8"))
        elif scope == "home":
            allowed_set = set(HOME_ROW_CHARS)
        elif scope == "top_base8":
            allowed_set = set(self.kb.get_scope_chars("top_base8"))
        elif scope == "top":
            allowed_set = set(TOP_ROW_CHARS)
        elif scope == "bottom_base8":
            allowed_set = set(self.kb.get_scope_chars("bottom_base8"))
        elif scope == "home_top":
            allowed_set = set(HOME_ROW_CHARS | TOP_ROW_CHARS)
        elif scope == "home_bottom":
            allowed_set = set(HOME_ROW_CHARS | BOTTOM_ROW_CHARS)
        elif scope == "left_hand":
            allowed_set = set(self.kb.get_scope_chars("left_hand"))
        elif scope == "right_hand":
            allowed_set = set(self.kb.get_scope_chars("right_hand"))
        elif scope in ("numbers_symbols", "altgr"):
            allowed_set = set(self.kb.get_scope_chars(scope))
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
            if w.get("is_loanword") and scope not in ("full", "all_letters", "custom", "loanwords"):
                continue

            if allowed_set is not None:
                if not all(ch in allowed_set for ch in w_low):
                    continue
                if scope == "home_bottom" and not any(ch in BOTTOM_ROW_CHARS for ch in w_low):
                    continue
            elif scope == "bottom":
                if float(w.get("bottom_ratio", 0.0)) < bottom_min_ratio:
                    continue
            elif scope == "center_reach":
                if sum(1 for ch in w_low if ch in "tyghbn") < 2:
                    continue
            elif scope == "right_pinky_ext":
                if not any(ch in "pğüşi" for ch in w_low):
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

        effective_scope = "full" if (scope == "weak_focus" and not weak_set) else scope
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
                insufficient_reason="insufficient_words",
                available_count=len(candidates),
                alternatives=alts,
            )

        # Sample from top candidate window when pool is huge (50k+) so selection stays instantaneous
        working_pool = candidates[:1500] if len(candidates) > 1500 else candidates
        sampler = AdaptiveSampler(adaptive_weights, recent_error_chars, rng=self.rng)
        chosen_words: List[str] = []
        bottom_char_usage: Dict[str, int] = {c: 0 for c in BOTTOM_ROW_CHARS}

        for _ in range(word_count):
            weights: List[float] = []
            for entry in working_pool:
                w_str = entry["word"]
                score = sampler.score_word(entry, stats)
                if chosen_words and chosen_words[-1] == w_str:
                    score *= 0.02
                elif w_str in chosen_words[-4:]:
                    score *= 0.30
                if scope == "bottom":
                    w_bottom_chars = {c for c in tr_lower(w_str) if c in BOTTOM_ROW_CHARS}
                    if w_bottom_chars:
                        rarity_bonus = sum(1.0 / (1.0 + bottom_char_usage.get(c, 0)) for c in w_bottom_chars)
                        score *= (1.0 + rarity_bonus * 0.5)
                weights.append(max(0.05, score))

            picked = self.rng.choices(working_pool, weights=weights, k=1)[0]
            out_w = picked["word"]
            if capitalize_mode or scope == "shift_upper":
                out_w = tr_upper(out_w[0]) + out_w[1:]
            chosen_words.append(out_w)
            for c in tr_lower(out_w):
                if c in bottom_char_usage:
                    bottom_char_usage[c] += 1

        if scope in ("bottom", "full", "all_letters", "turkish_special", "weak_focus", "center_reach", "right_pinky_ext"):
            active_chars = set(ALL_TR_Q_LETTERS)
        elif scope == "home_bottom":
            active_chars = set(HOME_ROW_CHARS | BOTTOM_ROW_CHARS)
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
            is_key_drill=False,
        )

    def generate_sentence_lesson(
        self,
        sentences_pool: Sequence[Dict[str, Any]],
        length_type: str = "short",
        count: Optional[int] = None,
    ) -> GeneratedLesson:
        filtered = [s for s in sentences_pool if s.get("length_type") == length_type]
        if not filtered:
            filtered = list(sentences_pool)
        if not filtered:
            return GeneratedLesson(
                ok=False,
                target_text="",
                insufficient_reason="insufficient_sentences",
                alternatives=["expand_scope"],
            )

        eff_count = count if count is not None else (1 if length_type == "paragraph" else 3)
        k = min(max(1, eff_count), len(filtered))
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
            is_key_drill=False,
        )

    # ---------------- v1.4 Auxiliary Tracks: Numpad, Special Chars, Precision ----------------
    def _balanced_no_repeat(self, chars: Sequence[str], count: int) -> List[str]:
        pool = list(chars)
        if not pool:
            return []
        out: List[str] = []
        bag: List[str] = []
        while len(out) < count:
            if not bag:
                bag = list(pool)
                self.rng.shuffle(bag)
            picked_idx = 0
            if out and len(bag) > 1 and bag[0] == out[-1]:
                for i in range(1, len(bag)):
                    if bag[i] != out[-1]:
                        picked_idx = i
                        break
            out.append(bag.pop(picked_idx))
        return out

    def generate_numpad_drill(self, sub_kind: str = "numpad_home", item_count: int = 24) -> GeneratedLesson:
        """Generate standalone Right-Hand Numpad drills (completed with Numpad Enter)."""
        item_count = max(8, int(item_count))
        if sub_kind == "numpad_home":
            seq = self._balanced_no_repeat(["4", "5", "6"], item_count)
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars={"4", "5", "6"}, is_key_drill=True)
        if sub_kind == "numpad_rows":
            seq = self._balanced_no_repeat(list("123456789"), item_count)
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set("123456789"), is_key_drill=True)
        if sub_kind == "numpad_all":
            groups: List[str] = []
            group_n = max(6, item_count // 2)
            for i in range(group_n):
                if i % 3 == 0:
                    groups.append(f"{self.rng.randint(10, 999)}.{self.rng.randint(10, 99)}")
                else:
                    groups.append(str(self.rng.randint(100, 9999)))
            return GeneratedLesson(
                ok=True, target_text=" ".join(groups), words=groups, active_chars=set("0123456789."), is_key_drill=False
            )
        # numpad_calc
        ops = ["+", "-", "*", "/"]
        groups = []
        group_n = max(6, item_count // 2)
        for _ in range(group_n):
            a = self.rng.randint(12, 480)
            b = self.rng.randint(2, 95)
            op = self.rng.choice(ops)
            groups.append(f"{a}{op}{b}")
        return GeneratedLesson(
            ok=True, target_text=" ".join(groups), words=groups, active_chars=set("0123456789+-*/."), is_key_drill=False
        )

    def generate_special_chars_drill(self, sub_kind: str = "spec_punct", item_count: int = 28) -> GeneratedLesson:
        """Generate standalone Special Characters & Symbols drills."""
        item_count = max(10, int(item_count))
        if sub_kind == "spec_punct":
            chars = [".", ",", ";", ":", "?", "!", "'", "\""]
            seq = self._balanced_no_repeat(chars, item_count)
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set(chars), is_key_drill=True)
        if sub_kind == "spec_brackets":
            chars = ["(", ")", "[", "]", "{", "}", "<", ">", "/", "\\", "|"]
            seq = self._balanced_no_repeat(chars, item_count)
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set(chars), is_key_drill=True)
        if sub_kind == "spec_math_curr":
            chars = ["+", "-", "*", "=", "%", "@", "₺", "€", "$", "#", "&", "_"]
            seq = self._balanced_no_repeat(chars, item_count)
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set(chars), is_key_drill=True)
        # spec_real: realistic Turkish symbol/email/currency/date patterns
        patterns = [
            "₺1.250,50", "bilgi@ornek.tr", "2026-11-27", "(a+b)=c", "%98,50",
            "TR-34", "14:30", "#turkce", "€49,90", "[tamam]",
            "ad_soyad@mail.com", "3*4=12", "₺85,00", "{kod}", "100/4=25",
            "soru?", "harika!", "v1.4", "A&B", "$19.99",
        ]
        k = max(6, min(len(patterns), item_count // 2))
        chosen = self.rng.sample(patterns, k=k)
        active = set("".join(chosen))
        return GeneratedLesson(ok=True, target_text=" ".join(chosen), words=chosen, active_chars=active, is_key_drill=False)

    def generate_precision_drill(self, sub_kind: str = "prec_confusions", item_count: int = 28) -> GeneratedLesson:
        """Generate Accuracy-First & Rhythm Precision drills tailored for Turkish Q."""
        item_count = max(12, int(item_count))
        if sub_kind == "prec_confusions":
            pairs = [("ı", "i"), ("ğ", "ü"), ("ö", "ç"), ("ş", "s"), ("İ", "I")]
            seq: List[str] = []
            while len(seq) < item_count:
                self.rng.shuffle(pairs)
                for a, b in pairs:
                    seq.extend([a, b, b, a] if len(seq) % 4 == 2 else [a, b])
                    if len(seq) >= item_count:
                        break
            seq = seq[:item_count]
            return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set(seq), is_key_drill=True)
        if sub_kind == "prec_suffixes":
            suffixes = [
                "lar", "ler", "dan", "den", "yor", "mak", "mek", "lık", "lik",
                "miş", "mış", "bir", "ile", "için", "değil", "gibi", "kadar",
                "sonra", "şimdi", "olarak", "ama", "çok", "daha", "böyle",
            ]
            k = max(8, item_count // 2)
            chosen = [self.rng.choice(suffixes) for _ in range(k)]
            return GeneratedLesson(
                ok=True, target_text=" ".join(chosen), words=chosen, active_chars=set("".join(chosen)), is_key_drill=False
            )
        if sub_kind == "prec_reach_return":
            triplets = [
                "frf", "juj", "şğş", "şüş", "kök", "lçl", "fvf",
                "jnj", "ded", "kik", "sws", "lol", "aqa", "şpş", "fgf", "jhj",
            ]
            k = max(8, item_count // 2)
            chosen = [self.rng.choice(triplets) for _ in range(k)]
            return GeneratedLesson(
                ok=True, target_text=" ".join(chosen), words=chosen, active_chars=set("".join(chosen)), is_key_drill=False
            )
        if sub_kind == "prec_left_pinky_warmup":
            left_outer = ["q", "a", "z", "w", "s", "x", "e", "d", "c"]
            seq_lp: List[str] = []
            while len(seq_lp) < item_count:
                ch = self.rng.choice(left_outer)
                if not seq_lp or seq_lp[-1] != ch:
                    seq_lp.append(ch)
            return GeneratedLesson(ok=True, target_text="".join(seq_lp), words=seq_lp, active_chars=set(left_outer), is_key_drill=True)
        if sub_kind == "prec_opposite_shift":
            # Opposite-hand Shift habit: alternate left-hand capitals (Right Shift) & right-hand capitals (Left Shift)
            left_caps = ["A", "S", "D", "F", "Q", "W", "E", "R", "T", "G", "Z", "C"]
            right_caps = ["J", "K", "L", "Ş", "İ", "U", "I", "O", "P", "Ğ", "Ü", "M", "Ö", "Ç"]
            seq_sh: List[str] = []
            for i in range(item_count):
                pool_c = left_caps if (i % 2 == 0) else right_caps
                seq_sh.append(self.rng.choice(pool_c))
            return GeneratedLesson(ok=True, target_text="".join(seq_sh), words=seq_sh, active_chars=set(seq_sh), is_key_drill=True)
        # prec_pinky_warmup (Right Pinky & Ring)
        chars = ["p", "ğ", "ü", "ş", "i", ",", ".", "l", "ç", "o"]
        seq = self._balanced_no_repeat(chars, item_count)
        return GeneratedLesson(ok=True, target_text="".join(seq), words=seq, active_chars=set(chars), is_key_drill=True)

    def generate_center_reach_triplets(self, item_count: int = 24) -> GeneratedLesson:
        """Stage 7 drill: index-finger reach to T/Y/G/H/B/N and immediate return to F/J anchors."""
        triplets = [
            "fgf", "jhj", "ftf", "jyj", "fbf", "jnj",
            "fgt", "jhy", "fgb", "jhn", "ftg", "jyh", "fbg", "jnh",
        ]
        k = max(8, item_count // 2)
        chosen = [self.rng.choice(triplets) for _ in range(k)]
        return GeneratedLesson(
            ok=True,
            target_text=" ".join(chosen),
            words=chosen,
            active_chars=set("fjtyghbn"),
            is_key_drill=False,
        )

    # ---------------- v1.6 Benchmarked Modes: Proverbs, Keybr Unlock, Klavaro Bigrams ----------------
    def generate_proverbs_lesson(self, pack_name: str = "proverbs", count: int = 3) -> GeneratedLesson:
        """Generate copy-typing lesson from curated Turkish proverbs, quotes, or daily phrases."""
        from core.proverbs_pack import PROVERBS_PACKS
        items = PROVERBS_PACKS.get(pack_name) or PROVERBS_PACKS["proverbs"]
        k = min(max(1, count), len(items))
        picked = self.rng.sample(items, k=k)
        full_tr = " ".join(p["tr"] for p in picked)
        en_joined = "  |  ".join(p["en"] for p in picked)
        ko_joined = "  |  ".join(p["ko"] for p in picked)
        return GeneratedLesson(
            ok=True,
            target_text=full_tr,
            words=full_tr.split(),
            active_chars=set(ALL_TR_Q_LETTERS) | {tr_upper(c) for c in ALL_TR_Q_LETTERS} | set(".,!?;:'\"()- "),
            available_count=len(items),
            sentence_meanings={"en": en_joined, "ko": ko_joined},
            is_key_drill=False,
        )

    KEYBR_TR_ORDER: Tuple[str, ...] = (
        "a", "e", "i", "n", "r", "l", "k", "d", "m", "t",
        "u", "s", "y", "ı", "o", "b", "ü", "ş", "z", "g",
        "h", "ç", "v", "c", "p", "ö", "ğ", "f", "j",
    )

    def resolve_keybr_unlock_state(self, char_stats_map: Dict[str, Dict[str, Any]]) -> Tuple[List[str], str]:
        """Return (unlocked_letters, current_focus_letter) using Keybr-style 1-letter-at-a-time progression."""
        unlocked: List[str] = list(self.KEYBR_TR_ORDER[:6])
        focus = unlocked[-1]
        for idx in range(6, len(self.KEYBR_TR_ORDER)):
            # Check if all currently unlocked letters meet >= 15 attempts and >= 95% accuracy
            all_solid = True
            weakest_ch = unlocked[0]
            weakest_acc = 101.0
            for ch in unlocked:
                st = char_stats_map.get(ch) or {}
                att = int(st.get("attempts", 0))
                cor = int(st.get("correct", 0))
                acc = (cor / att * 100.0) if att > 0 else 0.0
                if att < 15 or acc < 95.0:
                    all_solid = False
                if acc < weakest_acc:
                    weakest_acc = acc
                    weakest_ch = ch
            if all_solid:
                nxt = self.KEYBR_TR_ORDER[idx]
                unlocked.append(nxt)
                focus = nxt
            else:
                focus = weakest_ch
                break
        return unlocked, focus

    def generate_keybr_unlock_lesson(
        self,
        words_pool: Sequence[Dict[str, Any]],
        char_stats_map: Dict[str, Dict[str, Any]],
        word_count: int = 16,
    ) -> Tuple[GeneratedLesson, str, List[str]]:
        """Generate Keybr-style adaptive words strictly from unlocked letters, emphasizing the focus letter."""
        unlocked, focus = self.resolve_keybr_unlock_state(char_stats_map)
        allowed = set(unlocked)
        cands = [
            w for w in words_pool
            if all(c in allowed for c in tr_lower(w["word"])) and focus in tr_lower(w["word"])
        ]
        if len(cands) < 4:
            cands = [w for w in words_pool if all(c in allowed for c in tr_lower(w["word"]))]
        if len(cands) >= 3:
            chosen = [self.rng.choice(cands[:400])["word"] for _ in range(word_count)]
            lesson = GeneratedLesson(
                ok=True,
                target_text=" ".join(chosen),
                words=chosen,
                active_chars=allowed,
                available_count=len(cands),
                is_key_drill=False,
            )
            return lesson, focus, unlocked
        # Fallback to balanced key drill if pool is tiny
        lesson = self.generate_key_drill(scope="custom", custom_chars=allowed, item_count=max(30, word_count * 3))
        return lesson, focus, unlocked

    def generate_slow_bigram_drill(
        self,
        words_pool: Sequence[Dict[str, Any]],
        slow_bigrams: Optional[Sequence[str]] = None,
        word_count: int = 16,
    ) -> GeneratedLesson:
        """Klavaro-style fluidity drill targeting the user's slowest/most-error-prone 2-letter transitions."""
        targets = [bg for bg in (slow_bigrams or []) if len(bg) == 2]
        if not targets:
            targets = ["ğe", "şi", "ün", "çi", "öy", "la", "er", "an", "tr", "ği"]
        matched = [
            w["word"] for w in words_pool[:6000]
            if any(bg in tr_lower(w["word"]) for bg in targets[:6])
        ]
        if len(matched) >= 6:
            chosen = [self.rng.choice(matched[:400]) for _ in range(word_count)]
        else:
            chosen = [self.rng.choice(targets) + self.rng.choice(targets) for _ in range(word_count)]
        return GeneratedLesson(
            ok=True,
            target_text=" ".join(chosen),
            words=chosen,
            active_chars=set("".join(chosen)),
            available_count=len(matched),
            is_key_drill=False,
        )
