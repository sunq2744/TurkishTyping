"""Adaptive character & word weighting + Balanced Shuffle-Bag with Cooldown for Key Position Drills."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Sequence, Set

from core.turkish_text import LEFT_HAND_CHARS, RIGHT_HAND_CHARS, tr_lower


class AdaptiveSampler:
    """
    Implements adaptive scheduling without violating active scope or causing monotonous repetition:
    - Balanced Shuffle-Bag for Key Drills (v1.2):
      * Guarantees every active key appears in every cycle (balanced coverage).
      * Gives weak / recently-errored keys higher bag multiplicity (2x~3x) while strictly preventing
        consecutive identical keys (`c[i] != c[i-1]`) whenever >= 2 keys are active!
      * Enforces minimum cooldown distance between repeats of the same character when >= 4 keys are active.
      * Encourages natural hand alternation and varied transitions.
    """

    def __init__(
        self,
        weights: Optional[Dict[str, int]] = None,
        recent_error_chars: Optional[Set[str]] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        w = weights or {"weak": 60, "normal": 30, "strong": 10}
        self.w_weak = max(0, int(w.get("weak", 60)))
        self.w_normal = max(0, int(w.get("normal", 30)))
        self.w_strong = max(0, int(w.get("strong", 10)))
        if (self.w_weak + self.w_normal + self.w_strong) == 0:
            self.w_weak, self.w_normal, self.w_strong = 60, 30, 10
        self.recent_error_chars: Set[str] = {tr_lower(c) for c in (recent_error_chars or set())}
        self.rng = rng or random.Random()

    def bucket_chars(
        self,
        allowed_chars: Sequence[str],
        char_stats_map: Dict[str, Dict[str, Any]],
    ) -> Dict[str, List[str]]:
        weak: List[str] = []
        normal: List[str] = []
        strong: List[str] = []
        for ch in allowed_chars:
            key = tr_lower(ch) if ch.isalpha() else ch
            st = char_stats_map.get(key)
            lvl = st["mastery_level"] if st else "unlearned"
            if lvl in ("very_weak", "weak") or key in self.recent_error_chars:
                weak.append(ch)
            elif lvl in ("proficient", "mastered"):
                strong.append(ch)
            else:
                normal.append(ch)
        return {"weak": weak, "normal": normal, "strong": strong}

    def sample_balanced_key_sequence(
        self,
        allowed_chars: Sequence[str],
        char_stats_map: Dict[str, Dict[str, Any]],
        count: int = 28,
    ) -> List[str]:
        """
        Weighted Shuffle-Bag + Cooldown generator for Gaze-Fixed Key Drills (e.g. e j f d j e d f):
        - If only 1 key is in scope, repeats are naturally allowed.
        - If >= 2 keys are in scope, consecutive identical characters are NEVER emitted.
        - Every active key is guaranteed representation in each bag cycle.
        """
        unique_allowed = list(dict.fromkeys(allowed_chars))
        if not unique_allowed or count <= 0:
            return []
        if len(unique_allowed) == 1:
            return [unique_allowed[0]] * count

        buckets = self.bucket_chars(unique_allowed, char_stats_map)
        weak_set = set(buckets["weak"])
        strong_set = set(buckets["strong"])

        # Build weighted bag template where every active key gets >= 1 ticket and weak keys get 2~3 tickets
        weak_tickets = 3 if self.w_weak >= 55 else 2
        normal_tickets = 2 if not weak_set else 1
        strong_tickets = 1

        bag_template: List[str] = []
        for ch in unique_allowed:
            if ch in weak_set:
                t_cnt = weak_tickets
            elif ch in strong_set:
                t_cnt = strong_tickets
            else:
                t_cnt = normal_tickets
            bag_template.extend([ch] * t_cnt)

        cooldown = min(2, max(1, len(unique_allowed) - 2))
        result: List[str] = []
        current_bag: List[str] = []

        while len(result) < count:
            if not current_bag:
                current_bag = list(bag_template)
                self.rng.shuffle(current_bag)

            last_ch = result[-1] if result else None
            recent_window = set(result[-cooldown:]) if result else set()

            # Prefer candidates in current_bag outside cooldown window, fallback to != last_ch
            ideal_indices = [i for i, c in enumerate(current_bag) if c not in recent_window]
            if not ideal_indices:
                ideal_indices = [i for i, c in enumerate(current_bag) if c != last_ch]

            if ideal_indices:
                # Score candidates to mix left/right hand alternation with occasional same-hand neighbor transitions
                best_idx = ideal_indices[0]
                if last_ch is not None and len(ideal_indices) > 1:
                    last_left = tr_lower(last_ch) in LEFT_HAND_CHARS
                    weights: List[float] = []
                    for idx in ideal_indices:
                        cand = current_bag[idx]
                        cand_left = tr_lower(cand) in LEFT_HAND_CHARS
                        w = 1.45 if (cand_left != last_left) else 1.0
                        weights.append(w)
                    best_idx = self.rng.choices(ideal_indices, weights=weights, k=1)[0]
                chosen = current_bag.pop(best_idx)
            else:
                # Current bag only has copies of `last_ch` left -> pick a distinct char from unique_allowed
                non_repeat = [c for c in unique_allowed if c != last_ch]
                chosen = self.rng.choice(non_repeat)

            result.append(chosen)

        return result

    def sample_characters(
        self,
        allowed_chars: Sequence[str],
        char_stats_map: Dict[str, Dict[str, Any]],
        count: int,
        max_char_share: float = 0.35,
    ) -> List[str]:
        """Used for multi-char random combo groups while respecting bucket weights & diversity cap."""
        unique_allowed = list(dict.fromkeys(allowed_chars))
        if not unique_allowed or count <= 0:
            return []
        if len(unique_allowed) == 1:
            return [unique_allowed[0]] * count

        buckets = self.bucket_chars(unique_allowed, char_stats_map)
        cap = max(2, int(count * max_char_share)) if len(unique_allowed) >= 3 else count
        picked_counts: Dict[str, int] = {c: 0 for c in unique_allowed}
        result: List[str] = []

        for _ in range(count):
            last_ch = result[-1] if result else None
            active_buckets: List[str] = []
            active_weights: List[float] = []
            for b_name, b_weight in (("weak", self.w_weak), ("normal", self.w_normal), ("strong", self.w_strong)):
                candidates = [c for c in buckets[b_name] if picked_counts[c] < cap and c != last_ch]
                if candidates and b_weight > 0:
                    active_buckets.append(b_name)
                    active_weights.append(float(b_weight))

            if active_buckets:
                chosen_bucket = self.rng.choices(active_buckets, weights=active_weights, k=1)[0]
                pool = [c for c in buckets[chosen_bucket] if picked_counts[c] < cap and c != last_ch]
            else:
                pool = [c for c in unique_allowed if c != last_ch] or unique_allowed

            item_weights = [
                1.8 if (tr_lower(c) if c.isalpha() else c) in self.recent_error_chars else 1.0
                for c in pool
            ]
            chosen = self.rng.choices(pool, weights=item_weights, k=1)[0]
            result.append(chosen)
            picked_counts[chosen] = picked_counts.get(chosen, 0) + 1

        return result

    def score_word(
        self,
        word_entry: Dict[str, Any],
        char_stats_map: Dict[str, Dict[str, Any]],
    ) -> float:
        """Assign adaptive selection weight to a real Turkish word based on its characters' weakness."""
        w_low = tr_lower(word_entry["word"])
        if not w_low:
            return 1.0
        buckets = self.bucket_chars(list(set(w_low)), char_stats_map)
        n_unique = max(1, len(set(w_low)))
        weak_frac = len(buckets["weak"]) / n_unique
        normal_frac = len(buckets["normal"]) / n_unique
        strong_frac = len(buckets["strong"]) / n_unique

        base = (
            weak_frac * (self.w_weak / 10.0)
            + normal_frac * (self.w_normal / 10.0)
            + strong_frac * max(0.5, self.w_strong / 10.0)
        )
        if any(c in self.recent_error_chars for c in w_low):
            base *= 1.6
        return max(0.2, base)
