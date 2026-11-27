"""5. Responsive, 100% localized Full Keyboard Mastery & Learning Progress Dashboard Screen."""

from __future__ import annotations

from typing import Optional, Set

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.mastery_engine import MASTERY_BADGES, evaluate_row_graduation
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import KeyDetailDialog
from ui.themes.theme_manager import ThemeManager
from ui.widgets.charts_widget import ConfusionBarChart, LineTrendChart
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width, wrap_in_scroll_area


class AnalyticsScreen(QWidget):
    """
    Core statistics & full-keyboard mastery heatmap dashboard:
    - Full-keyboard mastery map is the primary visual centerpiece (never dims out-of-scope keys unless filtered).
    - Responsive reflow across KPI cards, legend chips, and charts (`1024x600` to `4K`).
    - 100% localized via `retranslate_ui()`.
    """

    startKeyFocusPractice = Signal(str)
    startFingerFocusPractice = Signal(str)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None, embedded: bool = False) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self._embedded = embedded

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(0, 4, 0, 0) if embedded else root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        top_row = QBoxLayout(QBoxLayout.LeftToRight)
        self.top_row = top_row
        self.title_lbl = QLabel()
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")

        filter_bar = QHBoxLayout()
        self.view_combo = make_adaptive_combo(self, 14)
        self._view_items = [
            ("view_all", "all"),
            ("view_left", "left_hand"),
            ("view_right", "right_hand"),
            ("view_home", "home"),
            ("view_top", "top"),
            ("view_bottom", "bottom"),
            ("view_num", "numbers_symbols"),
            ("view_shift", "layer_shift"),
            ("view_altgr", "layer_altgr"),
        ]
        for _, code in self._view_items:
            self.view_combo.addItem("", code)
        self.view_combo.currentIndexChanged.connect(self.refresh)

        self.period_combo = make_adaptive_combo(self, 12)
        self._period_items = [
            ("period_all", "all"),
            ("period_today", "today"),
            ("period_7d", "7d"),
            ("period_30d", "30d"),
        ]
        for _, code in self._period_items:
            self.period_combo.addItem("", code)
        self.period_combo.currentIndexChanged.connect(self.refresh)

        self.mode_combo = make_adaptive_combo(self, 12)
        self._mode_items = [
            ("src_all", "all"),
            ("src_practice", "practice"),
            ("src_game", "game"),
        ]
        for _, code in self._mode_items:
            self.mode_combo.addItem("", code)
        self.mode_combo.currentIndexChanged.connect(self.refresh)

        filter_bar.addWidget(self.view_combo)
        filter_bar.addWidget(self.period_combo)
        filter_bar.addWidget(self.mode_combo)
        top_row.addWidget(self.title_lbl, 1)
        top_row.addLayout(filter_bar)
        root.addLayout(top_row)

        # Primary Visual Focus: Full Keyboard Mastery Heatmap Card
        kb_card = QFrame()
        kb_card.setObjectName("Card")
        kb_layout = QVBoxLayout(kb_card)
        kb_layout.setContentsMargins(14, 10, 14, 10)
        kb_layout.setSpacing(8)

        self.hint_lbl = QLabel()
        self.hint_lbl.setWordWrap(True)
        self.heatmap_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.heatmap_kb.configure(color_mode="mastery", blind_level=1, dashboard_full_active=True, show_finger_guide=False)
        self.heatmap_kb.keyClicked.connect(self._on_key_clicked)

        self.legend_grid = QGridLayout()
        self.legend_grid.setSpacing(6)
        self._legend_levels = [
            "unlearned", "very_weak", "weak", "improving", "normal", "proficient", "mastered"
        ]
        self.legend_badges: list[QLabel] = []
        for idx, _ in enumerate(self._legend_levels):
            b = QLabel()
            b.setAlignment(Qt.AlignCenter)
            self.legend_badges.append(b)
            self.legend_grid.addWidget(b, 0, idx)

        self.row_grad_lbl = QLabel()
        self.row_grad_lbl.setWordWrap(True)
        self.row_grad_lbl.setStyleSheet("font-size: 12px;")

        kb_layout.addWidget(self.hint_lbl)
        kb_layout.addWidget(self.heatmap_kb)
        kb_layout.addLayout(self.legend_grid)
        kb_layout.addWidget(self.row_grad_lbl)
        root.addWidget(kb_card)

        # KPI Summary Strip (responsive 4-col / 2-col)
        kpi_card = QFrame()
        kpi_card.setObjectName("Card")
        self.kpi_grid = QGridLayout(kpi_card)
        self.kpi_grid.setContentsMargins(14, 10, 14, 10)
        self.kpi_grid.setSpacing(8)
        self.kpi_labels = [QLabel() for _ in range(8)]
        for lbl in self.kpi_labels:
            lbl.setWordWrap(True)
            lbl.setStyleSheet("font-weight: 600;")
        root.addWidget(kpi_card)

        # Game Performance & Unlocked Achievements Strip
        extra_card = QFrame()
        extra_card.setObjectName("Card")
        extra_layout = QVBoxLayout(extra_card)
        extra_layout.setContentsMargins(14, 10, 14, 10)
        extra_layout.setSpacing(4)
        self.game_summary_lbl = QLabel()
        self.game_summary_lbl.setWordWrap(True)
        self.game_summary_lbl.setStyleSheet("font-weight: 600;")
        self.ach_badges_lbl = QLabel()
        self.ach_badges_lbl.setWordWrap(True)
        self.ach_badges_lbl.setStyleSheet("font-size: 12px;")
        extra_layout.addWidget(self.game_summary_lbl)
        extra_layout.addWidget(self.ach_badges_lbl)
        root.addWidget(extra_card)

        # Responsive Charts Box
        self.charts_box = QBoxLayout(QBoxLayout.LeftToRight)
        self.growth_chart = LineTrendChart(parent=self)
        self.confusion_chart = ConfusionBarChart(parent=self)
        self.charts_box.addWidget(self.growth_chart, 3)
        self.charts_box.addWidget(self.confusion_chart, 2)
        root.addLayout(self.charts_box, 1)

        # v1.6 Enhanced Analytics: Error Cause Diagnosis + Weekly Delta + 8-Finger Click-to-Practice!
        self.insights_box = QBoxLayout(QBoxLayout.LeftToRight)
        self.insights_box.setSpacing(12)

        diag_card = QFrame()
        diag_card.setObjectName("Card")
        dl = QVBoxLayout(diag_card)
        dl.setContentsMargins(14, 12, 14, 12)
        dl.setSpacing(6)
        self.err_diag_title = QLabel()
        self.err_diag_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.err_diag_body = QLabel()
        self.err_diag_body.setWordWrap(True)
        self.weekly_delta_lbl = QLabel()
        self.weekly_delta_lbl.setWordWrap(True)
        self.weekly_delta_lbl.setStyleSheet("font-weight: 600;")
        dl.addWidget(self.err_diag_title)
        dl.addWidget(self.err_diag_body)
        dl.addWidget(self.weekly_delta_lbl)
        dl.addStretch(1)

        finger_card = QFrame()
        finger_card.setObjectName("Card")
        fl = QVBoxLayout(finger_card)
        fl.setContentsMargins(14, 12, 14, 12)
        fl.setSpacing(6)
        self.finger_title = QLabel()
        self.finger_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.hand_bal_lbl = QLabel()
        self.hand_bal_lbl.setWordWrap(True)
        self.finger_grid = QGridLayout()
        self.finger_grid.setSpacing(6)
        self._finger_codes = [
            "L_PINKY", "L_RING", "L_MIDDLE", "L_INDEX",
            "R_INDEX", "R_MIDDLE", "R_RING", "R_PINKY",
        ]
        self.finger_btns: dict[str, QPushButton] = {}
        for idx, fcode in enumerate(self._finger_codes):
            fb = QPushButton()
            fb.setMinimumHeight(34)
            fb.clicked.connect(lambda _c=False, fc=fcode: self.startFingerFocusPractice.emit(fc))
            self.finger_btns[fcode] = fb
            self.finger_grid.addWidget(fb, idx // 4, idx % 4)
        fl.addWidget(self.finger_title)
        fl.addWidget(self.hand_bal_lbl)
        fl.addLayout(self.finger_grid)

        self.insights_box.addWidget(diag_card, 1)
        self.insights_box.addWidget(finger_card, 1)
        root.addLayout(self.insights_box)

        outer.addWidget(content if self._embedded else wrap_in_scroll_area(content, self))
        self._kpi_cols = 0
        self._reflow_kpis(4)
        self.retranslate_ui()

    def _reflow_kpis(self, cols: int) -> None:
        if cols == self._kpi_cols:
            return
        self._kpi_cols = cols
        while self.kpi_grid.count():
            self.kpi_grid.takeAt(0)
        for idx, lbl in enumerate(self.kpi_labels):
            self.kpi_grid.addWidget(lbl, idx // cols, idx % cols)

    def resizeEvent(self, event: QResizeEvent) -> None:
        w = event.size().width()
        self._reflow_kpis(2 if w < 820 else 4)
        self.charts_box.setDirection(QBoxLayout.TopToBottom if w < 820 else QBoxLayout.LeftToRight)
        self.top_row.setDirection(QBoxLayout.TopToBottom if w < 720 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        for cb, items in (
            (self.view_combo, self._view_items),
            (self.period_combo, self._period_items),
            (self.mode_combo, self._mode_items),
        ):
            cb.blockSignals(True)
            for idx, (k, _) in enumerate(items):
                cb.setItemText(idx, t(k))
            cb.blockSignals(False)
            refresh_combo_popup_width(cb)
        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        theme_code = s.get("theme", "light")
        tk = ThemeManager.get_tokens(theme_code)

        self.title_lbl.setText(t("analytics_title"))
        self.hint_lbl.setText(t("analytics_click_hint"))

        period = self.period_combo.currentData() or "all"
        mode_flt = self.mode_combo.currentData() or "all"
        summary = self.app_mgr.stats_service.get_dashboard_summary(self.app_mgr.profile_id, period=period, mode_filter=mode_flt)

        kpis = [
            t("kpi_speed", wpm=summary["avg_wpm"], cpm=summary["avg_cpm"]),
            t("kpi_acc", acc=f"{summary['avg_accuracy']:.2f}"),
            t("kpi_today", done=summary["today_minutes"], goal=summary["daily_goal_minutes"]),
            t("kpi_total", total=summary["total_minutes"], days=summary["streak_days"]),
            t("kpi_best", wpm=summary["best_wpm"]),
            t("kpi_weakest", key=summary["weakest_key"]),
            t("kpi_slowest", key=summary["slowest_key"]),
            t("kpi_improved", key=summary["most_improved_key"]),
        ]
        for lbl, txt in zip(self.kpi_labels, kpis):
            lbl.setText(txt)

        self.kpi_labels[0].setToolTip(t("metric_speed_tooltip"))
        self.kpi_labels[4].setToolTip(t("metric_speed_tooltip"))

        gs = summary["game_summary"]
        self.game_summary_lbl.setText(
            t(
                "analytics_game_summary_fmt",
                cnt=gs["games_played"],
                score=gs["top_score"],
                combo=gs["best_combo"],
                rx=int(gs["avg_reaction_ms"]),
            )
        )
        ach_codes = summary.get("achievements", [])
        ach_str = " · ".join(f"🏅 {t(f'ach_{c}')}" for c in ach_codes) if ach_codes else t("ach_none_yet")
        self.ach_badges_lbl.setText(f"{t('ach_list_hdr')} {ach_str}")

        for lvl, badge_lbl in zip(self._legend_levels, self.legend_badges):
            bg = tk.mastery_colors[lvl]
            fg = "#FFFFFF" if tk.name == "dark" else "#1D1D1F"
            badge_lbl.setText(f" {MASTERY_BADGES[lvl]} {t(f'legend_{lvl}')} ")
            badge_lbl.setStyleSheet(
                f"background-color: {bg}; color: {fg}; border-radius: 8px; padding: 4px 8px; font-weight: 600;"
            )

        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        vmode = self.view_combo.currentData() or "all"
        layer = "normal"
        full_active = True
        active_chars: Set[str] = set()
        if vmode == "layer_shift":
            layer = "shift"
        elif vmode == "layer_altgr":
            layer = "altgr"
        elif vmode != "all":
            full_active = False
            active_chars = set(self.app_mgr.kb_engine.get_scope_chars(vmode))

        self.heatmap_kb.set_theme(theme_code)
        self.heatmap_kb.configure(
            physical_type=s.get("physical_keyboard", "ansi"),
            color_mode="mastery",
            blind_level=1,
            dashboard_full_active=full_active,
            layer_preview=layer,
            show_finger_guide=False,
            mastery_color_opacity=int(s.get("mastery_color_opacity", 100 - int(s.get("mastery_color_transparency", 15)))),
            mastery_color_saturation=int(s.get("mastery_color_saturation", 90)),
        )
        self.heatmap_kb.set_state(char_stats_map=cmap, active_chars=active_chars, next_target_char=None)

        g_home = evaluate_row_graduation(cmap, "home", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        g_top = evaluate_row_graduation(cmap, "top", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        g_bot = evaluate_row_graduation(cmap, "bottom", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        ach_cnt = len(self.app_mgr.repo.list_achievements(self.app_mgr.profile_id))

        h_stat = t("grad_done") if g_home["graduated"] else t("grad_keys_fmt", done=len(g_home["passed_keys"]), total=g_home["total_keys"])
        t_stat = t("grad_done") if g_top["graduated"] else t("grad_keys_fmt", done=len(g_top["passed_keys"]), total=g_top["total_keys"])
        b_stat = t("grad_done") if g_bot["graduated"] else t("grad_keys_fmt", done=len(g_bot["passed_keys"]), total=g_bot["total_keys"])
        self.row_grad_lbl.setText(t("row_grad_fmt", home=h_stat, top=t_stat, bot=b_stat, ach=ach_cnt))

        self.growth_chart.set_labels(t("chart_growth_title"), t("chart_growth_empty"), t("kd_acc"))
        self.growth_chart.set_data(summary["wpm_series"], summary["acc_series"], theme_code=theme_code)

        # Populate v1.6 Error Cause Diagnosis, Weekly Delta & 8-Finger Breakdown
        self.err_diag_title.setText(t("an_err_diag_title"))
        ed = summary.get("error_diagnosis", {})
        pairs = ed.get("top_pairs", [])
        if pairs:
            pairs_str = ",  ".join(f"[{p['expected']}→{p['typed']}] ({p['count']})" for p in pairs[:5])
            self.err_diag_body.setText(
                t(
                    "an_err_diag_body_fmt",
                    pairs=pairs_str,
                    same=ed.get("same_hand_errors", 0),
                    case=ed.get("case_errors", 0),
                    cross=ed.get("cross_hand_errors", 0),
                )
            )
        else:
            self.err_diag_body.setText(t("an_err_diag_empty"))

        wd = summary.get("weekly_delta", {})
        if wd.get("recent_count", 0) > 0 and wd.get("prev_count", 0) > 0:
            self.weekly_delta_lbl.setText(
                t(
                    "an_weekly_delta_fmt",
                    acc=f"{wd['acc_delta']:+.2f}",
                    wpm=f"{wd['wpm_delta']:+.1f}",
                    r_cnt=wd["recent_count"],
                    p_cnt=wd["prev_count"],
                )
            )
        else:
            self.weekly_delta_lbl.setText(
                t("an_weekly_recent_only_fmt", r_cnt=wd.get("recent_count", 0), acc=f"{wd.get('recent_acc', 0.0):.2f}", wpm=f"{wd.get('recent_wpm', 0.0):.1f}")
            )

        self.finger_title.setText(t("an_finger_title"))
        hb = summary.get("hand_balance", {})
        self.hand_bal_lbl.setText(
            t(
                "an_hand_bal_fmt",
                l_acc=f"{hb.get('left_acc', 100.0):.2f}",
                l_ms=int(hb.get("left_ms", 0)),
                r_acc=f"{hb.get('right_acc', 100.0):.2f}",
                r_ms=int(hb.get("right_ms", 0)),
            )
        )
        weak_f = summary.get("weakest_finger")
        for fst in summary.get("finger_stats", []):
            fc = fst["finger"]
            fb = self.finger_btns.get(fc)
            if not fb:
                continue
            fname = t(f"finger_{fc}")
            if fst["attempts"] > 0:
                fb.setText(f"{fname}\n{fst['accuracy']:.2f}% ({fst['errors']})")
            else:
                fb.setText(f"{fname}\n-")
            fb.setObjectName("PrimaryBtn" if (weak_f and fc == weak_f and fst["errors"] > 0) else "")
            fb.style().unpolish(fb)
            fb.style().polish(fb)

        self.confusion_chart.set_labels(t("chart_conf_title"), t("chart_conf_empty"), t("count_unit"))
        conf_pairs = self.app_mgr.repo.get_confusion_pairs(self.app_mgr.profile_id, limit=6)
        self.confusion_chart.set_items(
            [(f"{c['expected_char']} → {c['typed_char']}", int(c["count"])) for c in conf_pairs],
            theme_code=theme_code,
        )

    def _on_key_clicked(self, _key_id: str, ch: str) -> None:
        dlg = KeyDetailDialog(self.app_mgr, ch, self)
        dlg.startFocusedKeyPractice.connect(self.startKeyFocusPractice.emit)
        dlg.exec()
