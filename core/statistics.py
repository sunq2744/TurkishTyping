"""Dashboard statistics aggregator for period/view filters and growth trends."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from core.mastery_engine import MIN_SAMPLES_FOR_MASTERY
from database.repositories import RepositoryBundle


class StatisticsService:
    """Computes summary KPIs, period trends, and growth chart points."""

    def __init__(self, repo: RepositoryBundle) -> None:
        self.repo = repo

    def get_dashboard_summary(self, profile_id: int, period: str = "all") -> Dict[str, Any]:
        days_map = {"today": 0, "7d": 7, "30d": 30, "all": None}
        days = days_map.get(period)
        sessions = self.repo.list_sessions(profile_id, days_filter=days, limit=1000)
        all_sessions = self.repo.list_sessions(profile_id, days_filter=None, limit=5000)
        prof = self.repo.get_profile(profile_id) or {}

        avg_wpm = round(sum(s["wpm"] for s in sessions) / len(sessions), 1) if sessions else 0.0
        avg_cpm = round(sum(s["cpm"] for s in sessions) / len(sessions), 1) if sessions else 0.0
        avg_acc = round(sum(s["final_accuracy"] for s in sessions) / len(sessions), 1) if sessions else 100.0
        best_wpm = round(max((s["wpm"] for s in all_sessions), default=0.0), 1)
        best_acc = round(max((s["final_accuracy"] for s in all_sessions), default=0.0), 1)
        total_minutes = round(sum(s["active_ms"] for s in all_sessions) / 60000.0, 1)
        today_minutes = self.repo.get_today_practice_minutes(profile_id)

        cmap = self.repo.get_char_stats_map(profile_id)
        sampled = [st for st in cmap.values() if st["attempts"] >= MIN_SAMPLES_FOR_MASTERY]

        weakest_key = "-"
        slowest_key = "-"
        most_improved_key = "-"

        if sampled:
            w_sorted = sorted(sampled, key=lambda x: (x["mastery_score"], -x["errors"]))
            weakest_key = w_sorted[0]["target_char"]
            s_sorted = sorted(sampled, key=lambda x: x["median_ms"], reverse=True)
            if s_sorted[0]["median_ms"] > 0:
                slowest_key = s_sorted[0]["target_char"]

            best_delta = -999.0
            for st in sampled:
                d7 = self.repo.get_char_period_delta(profile_id, st["target_char"], days=30)
                if d7["acc_delta"] > best_delta:
                    best_delta = d7["acc_delta"]
                    most_improved_key = st["target_char"]

        return {
            "avg_wpm": avg_wpm,
            "avg_cpm": avg_cpm,
            "avg_accuracy": avg_acc,
            "best_wpm": best_wpm,
            "best_accuracy": best_acc,
            "today_minutes": today_minutes,
            "daily_goal_minutes": int(prof.get("daily_goal_minutes", 15)),
            "total_minutes": total_minutes,
            "streak_days": int(prof.get("streak_days", 0)),
            "weakest_key": weakest_key,
            "slowest_key": slowest_key,
            "most_improved_key": most_improved_key,
            "wpm_series": [round(s["wpm"], 1) for s in sessions[-30:]],
            "acc_series": [round(s["final_accuracy"], 1) for s in sessions[-30:]],
            "session_count": len(sessions),
        }
