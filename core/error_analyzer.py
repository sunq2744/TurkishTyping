"""Error and confusion pair analysis (e.g., ı<->i, ğ<->ü, ö<->ç) and bigram bottlenecks."""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Tuple

from core.typing_engine import KeystrokeEvent
from core.turkish_text import tr_lower


class ErrorAnalyzer:
    """Extracts per-session character errors, confusion pairs, and slow/error-prone bigrams."""

    @staticmethod
    def summarize_events(events: List[KeystrokeEvent]) -> Dict[str, Any]:
        char_summary: Dict[str, Dict[str, Any]] = {}
        confusions: Counter[Tuple[str, str]] = Counter()
        bigrams: Dict[str, Dict[str, Any]] = {}

        for ev in events:
            exp = tr_lower(ev.expected_char) if ev.expected_char.isalpha() else ev.expected_char
            if exp == "\n":
                continue

            entry = char_summary.setdefault(
                exp, {"attempts": 0, "correct": 0, "errors": 0, "reactions": []}
            )
            entry["attempts"] += 1
            if ev.is_correct:
                entry["correct"] += 1
                if ev.reaction_ms is not None:
                    entry["reactions"].append(ev.reaction_ms)
            else:
                entry["errors"] += 1
                typed_norm = tr_lower(ev.typed_char) if ev.typed_char.isalpha() else ev.typed_char
                if typed_norm and typed_norm != exp:
                    confusions[(ev.expected_char, ev.typed_char)] += 1

            if ev.prev_char and ev.prev_char != " " and ev.expected_char != " ":
                bg = (tr_lower(ev.prev_char) if ev.prev_char.isalpha() else ev.prev_char) + exp
                if len(bg) == 2:
                    b_ent = bigrams.setdefault(bg, {"attempts": 0, "errors": 0, "total_ms": 0.0})
                    b_ent["attempts"] += 1
                    if not ev.is_correct:
                        b_ent["errors"] += 1
                    if ev.reaction_ms is not None:
                        b_ent["total_ms"] += ev.reaction_ms

        return {
            "char_summary": char_summary,
            "confusions": dict(confusions),
            "bigrams": bigrams,
        }
