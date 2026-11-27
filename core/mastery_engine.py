"""Mastery scoring (7 levels), graduation rules, error confusion, and reaction analyzers."""

from __future__ import annotations

import statistics
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from core.turkish_text import HOME_ROW_CHARS, TOP_ROW_CHARS, BOTTOM_ROW_CHARS, tr_lower

MIN_SAMPLES_FOR_MASTERY = 15

MASTERY_LEVELS = (
    "unlearned",
    "very_weak",
    "weak",
    "improving",
    "normal",
    "proficient",
    "mastered",
)

MASTERY_BADGES: Dict[str, str] = {
    "unlearned": "·",
    "very_weak": "!!",
    "weak": "!",
    "improving": "~",
    "normal": "○",
    "proficient": "◎",
    "mastered": "★",
}


def evaluate_accuracy_color_level(attempts: int, correct: int) -> str:
    """
    Pure accuracy-only key color visualization (v1.4):
    - Never practiced (`attempts == 0`) -> 'unlearned' (gray)
    - Practiced (`attempts >= 1`) -> colored strictly by accuracy %, so 100.00% immediately lights up 'mastered' (blue)!
    """
    if attempts <= 0:
        return "unlearned"
    acc = (correct / max(1, attempts)) * 100.0
    if acc >= 98.0:
        return "mastered"
    if acc >= 95.0:
        return "proficient"
    if acc >= 90.0:
        return "normal"
    if acc >= 85.0:
        return "improving"
    if acc >= 75.0:
        return "weak"
    return "very_weak"


def compute_reaction_summary(samples: List[float]) -> Dict[str, float]:
    """Compute mean and median reaction times (ms) safely."""
    clean = [float(x) for x in samples if 20.0 <= float(x) <= 5000.0]
    if not clean:
        return {"mean_ms": 0.0, "median_ms": 0.0}
    return {
        "mean_ms": round(sum(clean) / len(clean), 1),
        "median_ms": round(float(statistics.median(clean)), 1),
    }


def evaluate_char_mastery(
    attempts: int,
    correct: int,
    reaction_samples: List[float],
    min_samples: int = MIN_SAMPLES_FOR_MASTERY,
    grad_accuracy: float = 98.0,
    grad_min_samples: int = 30,
    recent_pass_streak: int = 0,
    grad_streak: int = 3,
) -> Tuple[str, float, bool]:
    """
    Evaluate long-term character mastery level, score (0..100), and graduation flag.
    Crucial rule: Never classify a key with insufficient samples (< min_samples) as weak!
    """
    if attempts < min_samples:
        return "unlearned", 0.0, False

    acc_ratio = correct / max(1, attempts)
    acc_pct = acc_ratio * 100.0
    summary = compute_reaction_summary(reaction_samples)
    median_ms = summary["median_ms"] if summary["median_ms"] > 0 else 400.0

    # Accuracy score component (75% -> 0, 100% -> 100)
    s_acc = max(0.0, min(100.0, ((acc_ratio - 0.75) / 0.25) * 100.0))
    # Speed score component (650ms -> 0, 180ms -> 100)
    s_spd = max(0.0, min(100.0, ((650.0 - median_ms) / (650.0 - 180.0)) * 100.0))
    score = round(0.70 * s_acc + 0.30 * s_spd, 1)

    if score < 30.0 or acc_ratio < 0.85:
        level = "very_weak"
    elif score < 48.0:
        level = "weak"
    elif score < 62.0:
        level = "improving"
    elif score < 78.0:
        level = "normal"
    elif score < 90.0:
        level = "proficient"
    else:
        level = "mastered" if (acc_pct >= grad_accuracy and attempts >= grad_min_samples) else "proficient"

    graduated = (
        attempts >= grad_min_samples
        and acc_pct >= grad_accuracy
        and recent_pass_streak >= grad_streak
        and level in ("proficient", "mastered")
    )
    return level, score, graduated


def evaluate_row_graduation(
    char_stats_map: Dict[str, Dict[str, Any]],
    row_name: str = "home",
    grad_accuracy: float = 98.0,
    grad_min_samples: int = 30,
) -> Dict[str, Any]:
    """
    Evaluate row-level readiness without hiding individual weak characters behind a high average!
    """
    row_sets = {
        "home": HOME_ROW_CHARS,
        "top": TOP_ROW_CHARS,
        "bottom": BOTTOM_ROW_CHARS,
    }
    chars = sorted(row_sets.get(row_name, HOME_ROW_CHARS))
    weak_chars: List[str] = []
    unlearned_chars: List[str] = []
    passed_chars: List[str] = []

    for ch in chars:
        st = char_stats_map.get(ch)
        if not st or st["attempts"] < MIN_SAMPLES_FOR_MASTERY:
            unlearned_chars.append(ch)
            continue
        lvl = st["mastery_level"]
        acc = (st["correct"] / max(1, st["attempts"])) * 100.0
        if lvl in ("very_weak", "weak") or acc < grad_accuracy or st["attempts"] < grad_min_samples:
            weak_chars.append(ch)
        else:
            passed_chars.append(ch)

    graduated = (len(unlearned_chars) == 0 and len(weak_chars) == 0 and len(passed_chars) == len(chars))
    return {
        "row": row_name,
        "total_keys": len(chars),
        "passed_keys": passed_chars,
        "weak_keys": weak_chars,
        "unlearned_keys": unlearned_chars,
        "graduated": graduated,
    }


def run_daily_diagnosis(
    char_stats_map: Dict[str, Dict[str, Any]],
    confusion_pairs: List[Dict[str, Any]],
    stale_days: int = 14,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Automatic daily diagnosis on startup:
    - Identifies weakest keys (by lowest mastery_score among sampled keys)
    - Identifies slowest keys (by highest median reaction time)
    - Flags keys unpracticed for >= `stale_days` for re-evaluation
    - Highlights top confusion pairs (e.g., ı <-> i, ğ <-> ü, ö <-> ç)
    """
    ref_date = today or date.today()
    sampled = [
        st for st in char_stats_map.values()
        if st.get("attempts", 0) >= MIN_SAMPLES_FOR_MASTERY
    ]

    weakest = sorted(
        [st for st in sampled if st.get("mastery_level") in ("very_weak", "weak", "improving")],
        key=lambda x: (x.get("mastery_score", 100.0), -x.get("errors", 0)),
    )[:5]

    slowest = sorted(
        sampled,
        key=lambda x: x.get("median_ms", 0.0),
        reverse=True,
    )[:5]

    stale_keys: List[str] = []
    for ch, st in char_stats_map.items():
        last_str = st.get("last_practiced_at", "")
        if not last_str or st.get("attempts", 0) < MIN_SAMPLES_FOR_MASTERY:
            continue
        try:
            d = datetime.fromisoformat(last_str).date()
            if (ref_date - d).days >= stale_days:
                stale_keys.append(ch)
        except ValueError:
            continue

    return {
        "weakest_keys": [w["target_char"] for w in weakest],
        "slowest_keys": [s["target_char"] for s in slowest if s.get("median_ms", 0) > 0],
        "stale_keys": sorted(stale_keys),
        "top_confusions": confusion_pairs[:5],
        "sampled_key_count": len(sampled),
    }
