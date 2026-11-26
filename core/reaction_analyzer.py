"""Distinguishes continuous inter-keystroke interval (IKI) from game target recognition reaction time."""

from __future__ import annotations

from typing import Dict, List
from core.mastery_engine import compute_reaction_summary


class ReactionAnalyzer:
    """Separates continuous typing intervals from visual target acquisition latency in games."""

    def __init__(self) -> None:
        self.iki_samples_ms: List[float] = []
        self.target_acquisition_samples_ms: List[float] = []

    def record_iki(self, ms: float) -> None:
        if 20.0 <= ms <= 5000.0:
            self.iki_samples_ms.append(ms)

    def record_target_acquisition(self, ms: float) -> None:
        if 40.0 <= ms <= 8000.0:
            self.target_acquisition_samples_ms.append(ms)

    def summary(self) -> Dict[str, Dict[str, float]]:
        return {
            "continuous_iki": compute_reaction_summary(self.iki_samples_ms),
            "game_target_reaction": compute_reaction_summary(self.target_acquisition_samples_ms),
        }
