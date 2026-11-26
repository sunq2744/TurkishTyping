"""5. Full Keyboard Mastery & Learning Progress Dashboard Screen."""

from __future__ import annotations

from typing import Optional, Set

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.mastery_engine import MASTERY_BADGES, evaluate_row_graduation
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import KeyDetailDialog
from ui.widgets.charts_widget import ConfusionBarChart, LineTrendChart
from ui.widgets.keyboard_widget import KeyboardWidget


class AnalyticsScreen(QWidget):
    """
    Core statistics & full-keyboard mastery heatmap dashboard:
    - Displays ALL keys crisply without practice-scope dimming (`dashboard_full_active=True`),
      unless the user explicitly selects a sub-view filter (Left hand, Home row, Shift, AltGr, etc.).
    - Clicking any key opens `KeyDetailDialog` and launches focused key practice directly!
    - Always-visible colorblind-accessible 7-level mastery legend.
    """

    startKeyFocusPractice = Signal(str)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(10)

        # --- Top Header & View / Period Filters ---
        top_row = QHBoxLayout()
        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")

        self.view_combo = QComboBox()
        for lbl, code in [
            ("보기: 전체 키보드", "all"),
            ("보기: 왼손", "left_hand"),
            ("보기: 오른손", "right_hand"),
            ("보기: 기본열 (ASDF...Şİ)", "home"),
            ("보기: 윗열 (QWER...ĞÜ)", "top"),
            ("보기: 아랫열 (ZXCV...ÖÇ)", "bottom"),
            ("보기: 숫자 및 기호", "numbers_symbols"),
            ("보기: Shift 대문자 레이어", "layer_shift"),
            ("보기: AltGr 특수기호 레이어", "layer_altgr"),
        ]:
            self.view_combo.addItem(lbl, code)
        self.view_combo.currentIndexChanged.connect(self.refresh)

        self.period_combo = QComboBox()
        for lbl, code in [
            ("기간: 전체 기간", "all"),
            ("기간: 오늘", "today"),
            ("기간: 최근 7일", "7d"),
            ("기간: 최근 30일", "30d"),
        ]:
            self.period_combo.addItem(lbl, code)
        self.period_combo.currentIndexChanged.connect(self.refresh)

        top_row.addWidget(self.title_lbl)
        top_row.addStretch(1)
        top_row.addWidget(self.view_combo)
        top_row.addWidget(self.period_combo)
        root.addLayout(top_row)

        # --- KPI Summary Strip ---
        kpi_card = QFrame()
        kpi_card.setObjectName("Card")
        kpi_grid = QGridLayout(kpi_card)
        kpi_grid.setContentsMargins(14, 10, 14, 10)
        self.kpi_labels = [QLabel() for _ in range(8)]
        for idx, lbl in enumerate(self.kpi_labels):
            lbl.setStyleSheet("font-weight: 600;")
            kpi_grid.addWidget(lbl, idx // 4, idx % 4)
        root.addWidget(kpi_card)

        # --- Full Keyboard Mastery Heatmap + Permanent Legend ---
        kb_card = QFrame()
        kb_card.setObjectName("Card")
        kb_layout = QVBoxLayout(kb_card)
        kb_layout.setContentsMargins(14, 10, 14, 10)

        self.hint_lbl = QLabel()
        self.heatmap_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.heatmap_kb.configure(color_mode="mastery", blind_level=1, dashboard_full_active=True)
        self.heatmap_kb.keyClicked.connect(self._on_key_clicked)

        self.legend_row = QHBoxLayout()
        self._legend_items = [
            ("unlearned", "미학습/표본부족"),
            ("very_weak", "매우 취약"),
            ("weak", "취약"),
            ("improving", "개선 중"),
            ("normal", "보통"),
            ("proficient", "숙련"),
            ("mastered", "매우 숙련"),
        ]
        self.legend_badges: list[QLabel] = []
        for lvl, text in self._legend_items:
            b = QLabel(f" {MASTERY_BADGES[lvl]} {text} ")
            b.setAlignment(Qt.AlignCenter)
            self.legend_badges.append(b)
            self.legend_row.addWidget(b)

        self.row_grad_lbl = QLabel()
        self.row_grad_lbl.setStyleSheet("font-size: 12px;")

        kb_layout.addWidget(self.hint_lbl)
        kb_layout.addWidget(self.heatmap_kb)
        kb_layout.addLayout(self.legend_row)
        kb_layout.addWidget(self.row_grad_lbl)
        root.addWidget(kb_card)

        # --- Lightweight QPainter Charts Row ---
        charts_row = QHBoxLayout()
        self.growth_chart = LineTrendChart("최근 세션 속도(WPM) 및 정확도(%) 성장 그래프", self)
        self.confusion_chart = ConfusionBarChart("자주 혼동한 문자 쌍 상위 분석 (예: ı↔i, ğ↔ü)", self)
        charts_row.addWidget(self.growth_chart, 3)
        charts_row.addWidget(self.confusion_chart, 2)
        root.addLayout(charts_row, 1)

        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        theme_code = s.get("theme", "light")
        from ui.themes.theme_manager import ThemeManager
        tk = ThemeManager.get_tokens(theme_code)

        self.title_lbl.setText(t("analytics_title"))
        self.hint_lbl.setText(t("analytics_click_hint"))

        period = self.period_combo.currentData() or "all"
        summary = self.app_mgr.stats_service.get_dashboard_summary(self.app_mgr.profile_id, period=period)

        kpis = [
            f"평균 속도: {summary['avg_wpm']} WPM ({summary['avg_cpm']} CPM)",
            f"평균 정확도: {summary['avg_accuracy']}%",
            f"오늘 연습: {summary['today_minutes']}분 / 목표 {summary['daily_goal_minutes']}분",
            f"누적 연습: {summary['total_minutes']}분 (연속 {summary['streak_days']}일)",
            f"최고 속도: {summary['best_wpm']} WPM",
            f"가장 취약한 키: [{summary['weakest_key']}]",
            f"가장 느린 키: [{summary['slowest_key']}]",
            f"가장 많이 개선된 키: [{summary['most_improved_key']}]",
        ]
        for lbl, txt in zip(self.kpi_labels, kpis):
            lbl.setText(txt)

        # Style legend chips with theme mastery colors
        for (lvl, _), badge_lbl in zip(self._legend_items, self.legend_badges):
            bg = tk.mastery_colors[lvl]
            fg = "#FFFFFF" if (lvl in ("very_weak", "proficient", "mastered") or theme_code == "dark") else "#1E293B"
            badge_lbl.setStyleSheet(
                f"background-color: {bg}; color: {fg}; border-radius: 5px; padding: 3px 6px; font-weight: 600;"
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
        )
        self.heatmap_kb.set_state(char_stats_map=cmap, active_chars=active_chars, next_target_char=None)

        # Row graduation status & achievements count
        g_home = evaluate_row_graduation(cmap, "home", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        g_top = evaluate_row_graduation(cmap, "top", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        g_bot = evaluate_row_graduation(cmap, "bottom", float(s.get("graduation_accuracy", 98.0)), int(s.get("graduation_min_samples", 30)))
        ach_cnt = len(self.app_mgr.repo.list_achievements(self.app_mgr.profile_id))
        h_stat = "★졸업" if g_home["graduated"] else f"{len(g_home['passed_keys'])}/{g_home['total_keys']}키 통과"
        t_stat = "★졸업" if g_top["graduated"] else f"{len(g_top['passed_keys'])}/{g_top['total_keys']}키 통과"
        b_stat = "★졸업" if g_bot["graduated"] else f"{len(g_bot['passed_keys'])}/{g_bot['total_keys']}키 통과"
        self.row_grad_lbl.setText(
            f"자리별 졸업 현황 — 기본열: {h_stat}  |  윗열: {t_stat}  |  아랫열: {b_stat}  |  달성 업적: {ach_cnt}개"
        )

        self.growth_chart.set_data(summary["wpm_series"], summary["acc_series"], theme_code=theme_code)
        conf_pairs = self.app_mgr.repo.get_confusion_pairs(self.app_mgr.profile_id, limit=6)
        self.confusion_chart.set_items(
            [(f"{c['expected_char']} → {c['typed_char']}", int(c["count"])) for c in conf_pairs],
            theme_code=theme_code,
        )

    def _on_key_clicked(self, _key_id: str, ch: str) -> None:
        dlg = KeyDetailDialog(self.app_mgr, ch, self)
        dlg.startFocusedKeyPractice.connect(self.startKeyFocusPractice.emit)
        dlg.exec()
