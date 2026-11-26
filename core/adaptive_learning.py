"""Adaptive character & word weighting (60% weak / 30% normal / 10% strong + diversity cap)."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Sequence, Set

from core.turkish_text import tr_lower


class AdaptiveSampler:
    """
    Implements adaptive scheduling without violating active scope or causing monotonous repetition:
    - Default target bucket weights: Weak 60%, Normal 30%, Strong 10% (user configurable).
    - Instant error boost: recently mistyped characters receive a 1.8x boost.
    - Diversity cap: no single character may exceed `max_char_share` (default 35%) of a generated drill
      when at least 3 distinct keys are in scope.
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

    def sample_characters(
        self,
        allowed_chars: Sequence[str],
        char_stats_map: Dict[str, Dict[str, Any]],
        count: int,
        max_char_share: float = 0.35,
    ) -> List[str]:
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
            active_buckets: List[str] = []
            active_weights: List[float] = []
            for b_name, b_weight in (("weak", self.w_weak), ("normal", self.w_normal), ("strong", self.w_strong)):
                candidates = [c for c in buckets[b_name] if picked_counts[c] < cap]
                if candidates and b_weight > 0:
                    active_buckets.append(b_name)
                    active_weights.append(float(b_weight))

            if active_buckets:
                chosen_bucket = self.rng.choices(active_buckets, weights=active_weights, k=1)[0]
                pool = [c for c in buckets[chosen_bucket] if picked_counts[c] < cap]
            else:
                pool = [c for c in unique_allowed if picked_counts[c] < cap] or unique_allowed

            item_weights: List[float] = []
            for c in pool:
                key = tr_lower(c) if c.isalpha() else c
                boost = 1.8 if key in self.recent_error_chars else 1.0
                # Slightly penalize immediate repetition
                repeat_penalty = 0.35 if (result and result[-1] == c) else 1.0
                item_weights.append(boost * repeat_penalty)

            chosen = self.rng.choices(pool, weights=item_weights, k=1)[0]
            result.append(chosen)
            picked_counts[chosen] += 1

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
