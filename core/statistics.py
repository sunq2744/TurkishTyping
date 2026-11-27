"""Dashboard statistics aggregator for period/view filters and growth trends."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from core.mastery_engine import MIN_SAMPLES_FOR_MASTERY
from core.turkish_text import CHAR_FINGER_MAP, LEFT_HAND_CHARS, RIGHT_HAND_CHARS, tr_lower
from database.repositories import RepositoryBundle


class StatisticsService:
    """Computes summary KPIs, period trends, and growth chart points."""

    def __init__(self, repo: RepositoryBundle) -> None:
        self.repo = repo

    def get_dashboard_summary(
        self, profile_id: int, period: str = "all", mode_filter: str = "all"
    ) -> Dict[str, Any]:
        days_map = {"today": 0, "7d": 7, "30d": 30, "all": None}
        days = days_map.get(period)
        m_flt = mode_filter if mode_filter in ("game", "practice") else None
        sessions = self.repo.list_sessions(profile_id, days_filter=days, limit=1000, mode_filter=m_flt)
        all_sessions = self.repo.list_sessions(profile_id, days_filter=None, limit=5000, mode_filter=m_flt)
        all_combined = self.repo.list_sessions(profile_id, days_filter=None, limit=5000, mode_filter=None)
        prof = self.repo.get_profile(profile_id) or {}

        avg_wpm = round(sum(s["wpm"] for s in sessions) / len(sessions), 1) if sessions else 0.0
        avg_cpm = round(sum(s["cpm"] for s in sessions) / len(sessions), 1) if sessions else 0.0
        avg_acc = round(sum(s["final_accuracy"] for s in sessions) / len(sessions), 1) if sessions else 100.0
        best_wpm = round(max((s["wpm"] for s in all_sessions), default=0.0), 1)
        best_acc = round(max((s["final_accuracy"] for s in all_sessions), default=0.0), 1)
        total_minutes = round(sum(s["active_ms"] for s in all_combined) / 60000.0, 1)
        today_minutes = self.repo.get_today_practice_minutes(profile_id)
        game_summary = self.repo.get_game_summary(profile_id)
        achievements = [a["achievement_code"] for a in self.repo.list_achievements(profile_id)]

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

        # 1. Error Cause Diagnosis ("what wrong key was actually pressed?")
        confs = self.repo.get_confusion_pairs(profile_id, limit=25)
        case_err = 0
        same_hand_err = 0
        cross_hand_err = 0
        top_pairs: List[Dict[str, Any]] = []
        for c in confs:
            exp = str(c["expected_char"])
            typ = str(c["typed_char"])
            cnt = int(c["count"])
            if len(top_pairs) < 6:
                top_pairs.append({"expected": exp, "typed": typ, "count": cnt})
            if exp.isalpha() and typ.isalpha() and tr_lower(exp) == tr_lower(typ) and exp != typ:
                case_err += cnt
            else:
                el = tr_lower(exp)
                tl = tr_lower(typ)
                e_left = el in LEFT_HAND_CHARS
                t_left = tl in LEFT_HAND_CHARS
                if e_left == t_left:
                    same_hand_err += cnt
                else:
                    cross_hand_err += cnt

        # 2. Left/Right Hand Balance & 8-Finger Breakdown
        finger_order = [
            "L_PINKY", "L_RING", "L_MIDDLE", "L_INDEX",
            "R_INDEX", "R_MIDDLE", "R_RING", "R_PINKY",
        ]
        f_agg: Dict[str, Dict[str, Any]] = {
            f: {"finger": f, "attempts": 0, "correct": 0, "errors": 0, "ms_sum": 0.0, "ms_cnt": 0}
            for f in finger_order
        }
        l_att = l_cor = r_att = r_cor = 0
        l_ms_sum = r_ms_sum = 0.0
        l_ms_n = r_ms_n = 0
        for ch, st in cmap.items():
            att = int(st.get("attempts", 0))
            cor = int(st.get("correct", 0))
            err = int(st.get("errors", 0))
            ms = float(st.get("median_ms", 0.0) or 0.0)
            if att <= 0:
                continue
            low = tr_lower(ch)
            fcode = CHAR_FINGER_MAP.get(low)
            if fcode in f_agg:
                f_agg[fcode]["attempts"] += att
                f_agg[fcode]["correct"] += cor
                f_agg[fcode]["errors"] += err
                if ms > 0:
                    f_agg[fcode]["ms_sum"] += ms
                    f_agg[fcode]["ms_cnt"] += 1
            if low in LEFT_HAND_CHARS:
                l_att += att
                l_cor += cor
                if ms > 0:
                    l_ms_sum += ms
                    l_ms_n += 1
            elif low in RIGHT_HAND_CHARS:
                r_att += att
                r_cor += cor
                if ms > 0:
                    r_ms_sum += ms
                    r_ms_n += 1

        finger_stats: List[Dict[str, Any]] = []
        weakest_finger: Optional[str] = None
        weakest_f_acc = 101.0
        for f in finger_order:
            d = f_agg[f]
            acc = (d["correct"] / d["attempts"] * 100.0) if d["attempts"] > 0 else 100.0
            avg_ms = (d["ms_sum"] / d["ms_cnt"]) if d["ms_cnt"] > 0 else 0.0
            finger_stats.append({
                "finger": f,
                "attempts": d["attempts"],
                "errors": d["errors"],
                "accuracy": round(acc, 2),
                "avg_ms": round(avg_ms, 0),
            })
            if d["attempts"] > 0 and acc < weakest_f_acc:
                weakest_f_acc = acc
                weakest_finger = f

        hand_balance = {
            "left_acc": round((l_cor / l_att * 100.0) if l_att > 0 else 100.0, 2),
            "right_acc": round((r_cor / r_att * 100.0) if r_att > 0 else 100.0, 2),
            "left_ms": round((l_ms_sum / l_ms_n) if l_ms_n > 0 else 0.0, 0),
            "right_ms": round((r_ms_sum / r_ms_n) if r_ms_n > 0 else 0.0, 0),
            "left_attempts": l_att,
            "right_attempts": r_att,
        }

        # 3. Weekly Growth Comparison (Last 7 days vs Prior 7 days)
        now_dt = datetime.now()
        cut_7 = (now_dt - timedelta(days=7)).isoformat()
        cut_14 = (now_dt - timedelta(days=14)).isoformat()
        recent_7 = [s for s in all_sessions if str(s.get("started_at", "")) >= cut_7]
        prev_7 = [s for s in all_sessions if cut_14 <= str(s.get("started_at", "")) < cut_7]
        r7_acc = sum(s["final_accuracy"] for s in recent_7) / len(recent_7) if recent_7 else 0.0
        p7_acc = sum(s["final_accuracy"] for s in prev_7) / len(prev_7) if prev_7 else 0.0
        r7_wpm = sum(s["wpm"] for s in recent_7) / len(recent_7) if recent_7 else 0.0
        p7_wpm = sum(s["wpm"] for s in prev_7) / len(prev_7) if prev_7 else 0.0
        weekly_delta = {
            "recent_count": len(recent_7),
            "prev_count": len(prev_7),
            "acc_delta": round(r7_acc - p7_acc, 2) if (recent_7 and prev_7) else 0.0,
            "wpm_delta": round(r7_wpm - p7_wpm, 1) if (recent_7 and prev_7) else 0.0,
            "recent_acc": round(r7_acc, 2),
            "recent_wpm": round(r7_wpm, 1),
        }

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
            "game_summary": game_summary,
            "achievements": achievements,
            "error_diagnosis": {
                "case_errors": case_err,
                "same_hand_errors": same_hand_err,
                "cross_hand_errors": cross_hand_err,
                "top_pairs": top_pairs,
            },
            "hand_balance": hand_balance,
            "finger_stats": finger_stats,
            "weakest_finger": weakest_finger,
            "weekly_delta": weekly_delta,
        }
