"""Responsive, 100% localized Main Home Dashboard & 14-Stage Curriculum Screen."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.curriculum_engine import (
    COURSE_TIER_ORDER,
    COURSE_TIERS,
    CurriculumStage,
    get_course_tier,
)
from core.session_manager import AppSessionManager
from core.turkish_text import (
    ALL_TR_Q_LETTERS,
    BOTTOM_ROW_CHARS,
    HOME_ROW_CHARS,
    TOP_ROW_CHARS,
    TURKISH_UNIQUE_CHARS,
)
from ui.screens.analytics_screen import AnalyticsScreen
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.numpad_widget import NumpadWidget
from ui.widgets.ui_helpers import wrap_in_scroll_area


class HomeScreen(QWidget):
    """Responsive main menu with dynamic 2-col -> 1-col reflow and instant Space start."""

    navigateTo = Signal(str)
    continueLastLesson = Signal()
    startWeakDiagnosisDrill = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # Hero Card: Guided Course
        hero = QFrame()
        hero.setObjectName("Card")
        h_layout = QVBoxLayout(hero)
        h_layout.setContentsMargins(20, 16, 20, 16)
        h_layout.setSpacing(10)

        top_row = QHBoxLayout()
        self.stage_title_lbl = QLabel()
        self.stage_title_lbl.setWordWrap(True)
        self.stage_title_lbl.setStyleSheet("font-size: 19px; font-weight: bold;")
        self.streak_lbl = QLabel()
        self.streak_lbl.setStyleSheet("font-weight: bold;")
        top_row.addWidget(self.stage_title_lbl, 1)
        top_row.addWidget(self.streak_lbl)

        self.stage_desc_lbl = QLabel()
        self.stage_desc_lbl.setWordWrap(True)

        goal_row = QHBoxLayout()
        self.goal_lbl = QLabel()
        self.goal_bar = QProgressBar()
        self.goal_bar.setMaximumWidth(280)
        goal_row.addWidget(self.goal_lbl)
        goal_row.addWidget(self.goal_bar, 1)
        goal_row.addStretch(1)

        hero_btns = QHBoxLayout()
        self.btn_continue = QPushButton()
        self.btn_continue.setObjectName("PrimaryBtn")
        self.btn_continue.setMinimumHeight(38)
        self.btn_continue.clicked.connect(self.continueLastLesson.emit)

        self.btn_all_stages = QPushButton()
        self.btn_all_stages.setMinimumHeight(38)
        self.btn_all_stages.clicked.connect(lambda: self.navigateTo.emit("curriculum"))

        hero_btns.addWidget(self.btn_continue, 2)
        hero_btns.addWidget(self.btn_all_stages, 1)

        h_layout.addLayout(top_row)
        h_layout.addWidget(self.stage_desc_lbl)
        h_layout.addLayout(goal_row)
        h_layout.addLayout(hero_btns)
        root.addWidget(hero)

        # Daily Auto-Diagnosis Card
        diag_card = QFrame()
        diag_card.setObjectName("Card")
        self.diag_layout = QBoxLayout(QBoxLayout.LeftToRight, diag_card)
        self.diag_layout.setContentsMargins(16, 12, 16, 12)
        self.diag_layout.setSpacing(10)
        self.diag_lbl = QLabel()
        self.diag_lbl.setWordWrap(True)
        self.btn_weak_drill = QPushButton()
        self.btn_weak_drill.clicked.connect(self.startWeakDiagnosisDrill.emit)
        self.diag_layout.addWidget(self.diag_lbl, 1)
        self.diag_layout.addWidget(self.btn_weak_drill)
        root.addWidget(diag_card)

        # Integrated Full Analytics & Progress Dashboard (Heatmap + KPIs + Charts + Error Diagnosis + 8-Finger Trainer)
        self.analytics_view = AnalyticsScreen(app_mgr, self, embedded=True)
        root.addWidget(self.analytics_view)
        root.addStretch(1)

        self._scroll_area = wrap_in_scroll_area(content, self)
        outer.addWidget(self._scroll_area)
        self.refresh()

    def resizeEvent(self, event: QResizeEvent) -> None:
        w = event.size().width()
        self.diag_layout.setDirection(QBoxLayout.TopToBottom if w < 640 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.continueLastLesson.emit()
            return
        super().keyPressEvent(event)

    def retranslate_ui(self) -> None:
        self.analytics_view.retranslate_ui()
        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        prof = self.app_mgr.active_profile
        stage_no = int(prof.get("current_stage", 1))
        stage = self.app_mgr.curriculum.get_stage(stage_no)
        st_title = t(stage.title_i18n)

        prog_map = self.app_mgr.repo.get_stage_progress_map(self.app_mgr.profile_id)
        total_stages = len(self.app_mgr.curriculum.stages)
        grad_cnt = sum(1 for st in self.app_mgr.curriculum.stages if prog_map.get(st.stage_no, {}).get("graduated"))

        self.stage_title_lbl.setText(f"{t('nav_curriculum')}  —  {st_title}")
        self.stage_desc_lbl.setText(
            f"{t(stage.desc_i18n)}   ({t('curr_overall_prog_fmt', done=grad_cnt, total=total_stages, pct=int(round(grad_cnt / max(1, total_stages) * 100)))})"
        )
        self.btn_continue.setText(f"▶ {t('hero_continue')} ({st_title})")
        self.btn_all_stages.setText(t("hero_view_all_stages"))

        done_min = self.app_mgr.repo.get_today_practice_minutes(self.app_mgr.profile_id)
        goal_min = max(1, int(prof.get("daily_goal_minutes", 15)))
        self.goal_lbl.setText(t("daily_goal", done=done_min, goal=goal_min))
        self.goal_bar.setRange(0, goal_min * 10)
        self.goal_bar.setValue(min(goal_min * 10, int(done_min * 10)))
        self.streak_lbl.setText(t("streak_label", days=prof.get("streak_days", 0)))

        diag = self.app_mgr.refresh_daily_diagnosis()
        has_weak = bool(diag["weakest_keys"])
        weak_str = ", ".join(diag["weakest_keys"]) if has_weak else t("diag_weak_none")
        slow_str = ", ".join(diag["slowest_keys"][:3]) if diag["slowest_keys"] else "-"
        stale_str = t("diag_stale_part", keys=", ".join(diag["stale_keys"][:4])) if diag["stale_keys"] else ""
        self.diag_lbl.setText(t("diag_summary_fmt", weak=weak_str, slow=slow_str, stale=stale_str))
        self.btn_weak_drill.setText(t("btn_weak_drill") if has_weak else t("btn_basic_diag_drill"))

        self.analytics_view.refresh()


class ProverbsScreen(QWidget):
    """Dedicated Sidebar Screen for Turkish Proverbs (Atasözleri), Quotes & Daily Conversation Copy-Typing."""

    startProverbPack = Signal(str)  # 'proverbs', 'quotes', 'daily'

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        self.hdr_lbl = QLabel()
        self.hdr_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.desc_lbl = QLabel()
        self.desc_lbl.setWordWrap(True)
        root.addWidget(self.hdr_lbl)
        root.addWidget(self.desc_lbl)

        from core.proverbs_pack import PROVERBS_PACKS
        self._pack_cards: list[tuple[QLabel, QLabel, QPushButton, str, str, str]] = []
        pack_defs = [
            ("proverbs", "prov_pack_proverbs", "📜"),
            ("quotes", "prov_pack_quotes", "✨"),
            ("daily", "prov_pack_daily", "💬"),
        ]
        for p_key, i18n_k, icon in pack_defs:
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(18, 14, 18, 14)
            cl.setSpacing(8)

            title_l = QLabel()
            title_l.setStyleSheet("font-size: 16px; font-weight: bold;")
            sample_l = QLabel()
            sample_l.setWordWrap(True)
            sample_l.setStyleSheet("font-size: 13px; color: #6E6E73;")

            btn = QPushButton()
            btn.setMinimumHeight(38)
            if p_key == "proverbs":
                btn.setObjectName("PrimaryBtn")
            btn.clicked.connect(lambda _c=False, pk=p_key: self.startProverbPack.emit(pk))

            items = PROVERBS_PACKS.get(p_key, [])
            sample_tr = items[0]["tr"] if items else ""
            cl.addWidget(title_l)
            cl.addWidget(sample_l)
            cl.addWidget(btn)
            root.addWidget(card)
            self._pack_cards.append((title_l, sample_l, btn, p_key, i18n_k, f"{icon} {sample_tr}"))

        root.addStretch(1)
        outer.addWidget(wrap_in_scroll_area(content, self))
        self.refresh()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        k = event.key()
        if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space, Qt.Key_1):
            self.startProverbPack.emit("proverbs")
            return
        if k == Qt.Key_2:
            self.startProverbPack.emit("quotes")
            return
        if k == Qt.Key_3:
            self.startProverbPack.emit("daily")
            return
        super().keyPressEvent(event)

    def retranslate_ui(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        from core.proverbs_pack import PROVERBS_PACKS
        t = self.app_mgr.i18n.t
        lang = self.app_mgr.i18n.current_lang
        self.hdr_lbl.setText(t("home_proverbs_title"))
        self.desc_lbl.setText(t("home_proverbs_desc"))
        for title_l, sample_l, btn, p_key, i18n_k, _ in self._pack_cards:
            items = PROVERBS_PACKS.get(p_key, [])
            title_l.setText(f"{t(i18n_k)}  ({len(items)})")
            if items:
                tr_txt = items[0]["tr"]
                meaning_txt = items[0]["ko"] if lang == "ko" else items[0]["en"]
                sample_l.setText(f"“{tr_txt}”  —  {meaning_txt}")
            btn.setText(f"▶ {t(i18n_k)}")


class CurriculumScreen(QWidget):
    """Responsive 14-stage course browser with Target-Key Preview + Precision / Numpad / Special Chars tabs."""

    launchStageActivity = Signal(int, str)
    launchRecommendedGame = Signal(str, str, str)
    launchAuxiliaryDrill = Signal(str, str, str)  # (category, sub_kind, title)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(8)

        # Inline Curriculum-Specific Options Bar (directly inside Recommended Course!)
        self._opt_syncing = False
        opt_card = QFrame()
        opt_card.setObjectName("Card")

        self.lbl_c_drill = QLabel()
        self.curr_drill_spin = QSpinBox()
        self.curr_drill_spin.setRange(30, 100)
        self.curr_drill_spin.setSingleStep(10)
        self.curr_drill_spin.valueChanged.connect(self._on_curr_opt_changed)

        self.lbl_c_word = QLabel()
        self.curr_word_spin = QSpinBox()
        self.curr_word_spin.setRange(5, 80)
        self.curr_word_spin.setSingleStep(3)
        self.curr_word_spin.valueChanged.connect(self._on_curr_opt_changed)

        self.lbl_c_weak = QLabel()
        self.curr_weak_spin = QSpinBox()
        self.curr_weak_spin.setRange(20, 85)
        self.curr_weak_spin.setSuffix("%")
        self.curr_weak_spin.valueChanged.connect(self._on_curr_opt_changed)

        self.curr_chk_spd95 = QCheckBox()
        self.curr_chk_spd95.toggled.connect(self._on_curr_opt_changed)

        opt_col = QVBoxLayout(opt_card)
        opt_col.setContentsMargins(12, 8, 12, 8)
        opt_col.setSpacing(6)
        tier_row = QHBoxLayout()
        tier_row.setSpacing(6)
        self.lbl_tier_hdr = QLabel()
        self.lbl_tier_hdr.setStyleSheet("font-weight: 700; font-size: 12px;")
        tier_row.addWidget(self.lbl_tier_hdr)
        self.tier_group = QButtonGroup(self)
        self.tier_group.setExclusive(True)
        self.tier_btns: dict[str, QPushButton] = {}
        for tcode in COURSE_TIER_ORDER:
            tb = QPushButton()
            tb.setCheckable(True)
            tb.setStyleSheet("padding: 4px 10px; font-size: 12px; font-weight: 600;")
            tb.clicked.connect(lambda _c=False, tc=tcode: self._on_tier_selected(tc))
            self.tier_btns[tcode] = tb
            self.tier_group.addButton(tb)
            tier_row.addWidget(tb)
        tier_row.addStretch(1)
        self.lbl_account_badges = QLabel()
        self.lbl_account_badges.setStyleSheet("font-size: 12px; font-weight: 700; padding: 3px 8px; border-radius: 6px;")
        tier_row.addWidget(self.lbl_account_badges)
        opt_col.addLayout(tier_row)

        opt_row = QHBoxLayout()
        opt_row.setContentsMargins(0, 0, 0, 0)
        opt_row.setSpacing(10)
        opt_row.addWidget(self.lbl_c_drill)
        opt_row.addWidget(self.curr_drill_spin)
        opt_row.addWidget(self.lbl_c_word)
        opt_row.addWidget(self.curr_word_spin)
        opt_row.addWidget(self.lbl_c_weak)
        opt_row.addWidget(self.curr_weak_spin)
        opt_row.addWidget(self.curr_chk_spd95)
        opt_row.addStretch(1)
        opt_col.addLayout(opt_row)
        outer.addWidget(opt_card)

        self.tabs = QTabWidget()
        outer.addWidget(self.tabs, 1)

        # ---- Tab 0: 14-Stage Core Course with Target-Key Preview Keyboard ----
        stages_page = QWidget()
        self.split_layout = QBoxLayout(QBoxLayout.LeftToRight, stages_page)
        self.split_layout.setContentsMargins(6, 10, 6, 6)
        self.split_layout.setSpacing(14)

        left_card = QFrame()
        left_card.setObjectName("Card")
        l_layout = QVBoxLayout(left_card)
        self.l_hdr = QLabel()
        self.l_hdr.setWordWrap(True)
        self.l_hdr.setStyleSheet("font-size: 15px; font-weight: bold;")

        prog_row = QHBoxLayout()
        self.course_prog_lbl = QLabel()
        self.course_prog_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.course_prog_bar = QProgressBar()
        self.course_prog_bar.setRange(0, len(self.app_mgr.curriculum.stages))
        self.course_prog_bar.setMaximumHeight(16)
        prog_row.addWidget(self.course_prog_lbl)
        prog_row.addWidget(self.course_prog_bar, 1)

        self.stage_list = QListWidget()
        self.stage_list.setMinimumHeight(220)
        self.stage_list.currentRowChanged.connect(self._on_stage_selected)
        self.stage_list.itemActivated.connect(lambda _it: self._launch_selected_stage_primary())
        self.stage_list.installEventFilter(self)
        l_layout.addWidget(self.l_hdr)
        l_layout.addLayout(prog_row)
        l_layout.addWidget(self.stage_list, 1)

        right_card = QFrame()
        right_card.setObjectName("Card")
        r_layout = QVBoxLayout(right_card)
        r_layout.setSpacing(8)
        self.r_title = QLabel()
        self.r_title.setWordWrap(True)
        self.r_title.setStyleSheet("font-size: 17px; font-weight: bold;")
        self.r_desc = QLabel()
        self.r_desc.setWordWrap(True)
        self.r_stats = QLabel()
        self.r_stats.setWordWrap(True)
        self.r_stats.setStyleSheet("font-weight: 600;")
        # High-Visibility Goal vs My Record Card
        self.goal_banner_card = QFrame()
        self.goal_banner_card.setObjectName("GoalBannerCard")
        gb_lay = QVBoxLayout(self.goal_banner_card)
        gb_lay.setContentsMargins(12, 8, 12, 8)
        gb_lay.setSpacing(4)
        self.r_criteria = QLabel()
        self.r_criteria.setWordWrap(True)
        self.r_criteria.setStyleSheet("font-size: 13px; font-weight: 700;")
        self.r_my_reach_lbl = QLabel()
        self.r_my_reach_lbl.setWordWrap(True)
        self.r_my_reach_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")
        gb_lay.addWidget(self.r_criteria)
        gb_lay.addWidget(self.r_my_reach_lbl)

        # Stage Target-Key Preview Keyboard (uniform accent color, NO accuracy heatmap)
        self.lbl_target_keys = QLabel()
        self.lbl_target_keys.setStyleSheet("font-size: 12px; font-weight: 700; margin-top: 4px;")
        self.stage_preview_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.stage_preview_kb.setMinimumHeight(170)
        self.stage_preview_kb.setMaximumHeight(225)
        self.stage_preview_kb.configure(
            color_mode="target_preview",
            show_finger_guide=False,
            dashboard_full_active=False,
        )
        self.act_info_lbl = QLabel()
        self.act_info_lbl.setWordWrap(True)
        self.act_info_lbl.setStyleSheet("font-size: 12px; padding: 2px 4px;")

        # Selectable Activity List: selecting an activity updates stage_preview_kb live!
        # Pressing Enter / Space / Double-Click or clicking btn_start_act launches it.
        self.act_list = QListWidget()
        self.act_list.setMinimumHeight(130)
        self.act_list.setMaximumHeight(185)
        self.act_list.currentRowChanged.connect(self._on_activity_selected)
        self.act_list.itemActivated.connect(lambda _it: self._launch_selected_activity())
        self.act_list.installEventFilter(self)

        self.btn_start_act = QPushButton()
        self.btn_start_act.setObjectName("PrimaryBtn")
        self.btn_start_act.setMinimumHeight(40)
        self.btn_start_act.clicked.connect(self._launch_selected_activity)

        r_layout.addWidget(self.r_title)
        r_layout.addWidget(self.r_desc)
        r_layout.addWidget(self.r_stats)
        r_layout.addWidget(self.goal_banner_card)
        r_layout.addWidget(self.lbl_target_keys)
        r_layout.addWidget(self.stage_preview_kb)
        r_layout.addWidget(self.act_info_lbl)
        r_layout.addSpacing(4)
        r_layout.addWidget(self.act_list, 1)
        r_layout.addWidget(self.btn_start_act)

        self.split_layout.addWidget(left_card, 4)
        self.split_layout.addWidget(right_card, 6)
        self.tabs.addTab(wrap_in_scroll_area(stages_page, self), "")

        # ---- Tab 1: Accuracy-First & Rhythm Precision Tracks ----
        prec_page = QWidget()
        pl = QVBoxLayout(prec_page)
        pl.setContentsMargins(14, 14, 14, 14)
        pl.setSpacing(12)
        prec_card = QFrame()
        prec_card.setObjectName("Card")
        pcl = QVBoxLayout(prec_card)
        pcl.setSpacing(10)
        self.lbl_prec_desc = QLabel()
        self.lbl_prec_desc.setWordWrap(True)
        pcl.addWidget(self.lbl_prec_desc)
        self._prec_btns: list[tuple[QPushButton, str, str]] = []
        for sub_k, i18n_k in [
            ("keybr_unlock", "aux_prec_keybr"),
            ("klavaro_bigram", "aux_prec_bigram"),
            ("prec_confusions", "aux_prec_conf"),
            ("prec_suffixes", "aux_prec_suffix"),
            ("prec_reach_return", "aux_prec_reach"),
            ("prec_left_pinky_warmup", "aux_prec_lpinky"),
            ("prec_pinky_warmup", "aux_prec_pinky"),
            ("prec_opposite_shift", "aux_prec_shift"),
        ]:
            b = QPushButton()
            b.setMinimumHeight(40)
            if sub_k == "keybr_unlock":
                b.setObjectName("PrimaryBtn")
            b.clicked.connect(lambda _c=False, sk=sub_k, ik=i18n_k: self.launchAuxiliaryDrill.emit("precision", sk, self.app_mgr.i18n.t(ik)))
            pcl.addWidget(b)
            self._prec_btns.append((b, sub_k, i18n_k))
        pl.addWidget(prec_card)
        pl.addStretch(1)
        self.tabs.addTab(wrap_in_scroll_area(prec_page, self), "")

        # ---- Tab 2: Standalone Right-Hand Numeric Keypad (Numpad) ----
        num_page = QWidget()
        nl = QVBoxLayout(num_page)
        nl.setContentsMargins(14, 14, 14, 14)
        nl.setSpacing(12)
        num_card = QFrame()
        num_card.setObjectName("Card")
        ncl = QVBoxLayout(num_card)
        ncl.setSpacing(10)
        self.lbl_num_desc = QLabel()
        self.lbl_num_desc.setWordWrap(True)
        ncl.addWidget(self.lbl_num_desc)

        num_split = QHBoxLayout()
        num_split.setSpacing(16)
        self.numpad_preview = NumpadWidget(self)
        self.numpad_preview.configure(color_mode="target_preview", show_finger_guide=False)
        self.numpad_preview.set_state(active_chars=set("0123456789+-*/."), next_target_char="5")
        num_split.addWidget(self.numpad_preview, 0, Qt.AlignTop)

        num_btn_col = QVBoxLayout()
        num_btn_col.setSpacing(8)
        self._num_btns: list[tuple[QPushButton, str, str]] = []
        for sub_k, i18n_k in [
            ("numpad_home", "aux_num_home"),
            ("numpad_rows", "aux_num_rows"),
            ("numpad_all", "aux_num_all"),
            ("numpad_calc", "aux_num_calc"),
        ]:
            b = QPushButton()
            b.setMinimumHeight(40)
            if sub_k == "numpad_home":
                b.setObjectName("PrimaryBtn")
            b.clicked.connect(lambda _c=False, sk=sub_k, ik=i18n_k: self.launchAuxiliaryDrill.emit("numpad", sk, self.app_mgr.i18n.t(ik)))
            num_btn_col.addWidget(b)
            self._num_btns.append((b, sub_k, i18n_k))
        num_btn_col.addStretch(1)
        num_split.addLayout(num_btn_col, 1)
        ncl.addLayout(num_split)
        nl.addWidget(num_card)
        nl.addStretch(1)
        self.tabs.addTab(wrap_in_scroll_area(num_page, self), "")

        # ---- Tab 3: Standalone Special Characters & Symbols ----
        spec_page = QWidget()
        sl = QVBoxLayout(spec_page)
        sl.setContentsMargins(14, 14, 14, 14)
        sl.setSpacing(12)
        spec_card = QFrame()
        spec_card.setObjectName("Card")
        scl = QVBoxLayout(spec_card)
        scl.setSpacing(10)
        self.lbl_spec_desc = QLabel()
        self.lbl_spec_desc.setWordWrap(True)
        scl.addWidget(self.lbl_spec_desc)

        self.special_preview_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.special_preview_kb.setMinimumHeight(175)
        self.special_preview_kb.setMaximumHeight(230)
        self.special_preview_kb.configure(color_mode="target_preview", show_finger_guide=False)
        self.special_preview_kb.set_state(active_chars=set(".,;:?!'\"()[]{}<>+-*/=%@₺€$#&_1234567890"))
        scl.addWidget(self.special_preview_kb)

        self._spec_btns: list[tuple[QPushButton, str, str]] = []
        for sub_k, i18n_k in [
            ("spec_punct", "aux_spec_punct"),
            ("spec_brackets", "aux_spec_brackets"),
            ("spec_math_curr", "aux_spec_math"),
            ("spec_real", "aux_spec_real"),
        ]:
            b = QPushButton()
            b.setMinimumHeight(38)
            if sub_k == "spec_punct":
                b.setObjectName("PrimaryBtn")
            b.clicked.connect(lambda _c=False, sk=sub_k, ik=i18n_k: self.launchAuxiliaryDrill.emit("special", sk, self.app_mgr.i18n.t(ik)))
            scl.addWidget(b)
            self._spec_btns.append((b, sub_k, i18n_k))
        sl.addWidget(spec_card)
        sl.addStretch(1)
        self.tabs.addTab(wrap_in_scroll_area(spec_page, self), "")

        self.refresh()

    def resizeEvent(self, event: QResizeEvent) -> None:
        self.split_layout.setDirection(
            QBoxLayout.TopToBottom if event.size().width() < 760 else QBoxLayout.LeftToRight
        )
        super().resizeEvent(event)

    def _launch_selected_activity(self, act_index: Optional[int] = None) -> None:
        row = max(0, self.stage_list.currentRow())
        if row >= len(self.app_mgr.curriculum.stages):
            return
        stage = self.app_mgr.curriculum.stages[row]
        idx = self.act_list.currentRow() if act_index is None else act_index
        idx = max(0, min(len(stage.activities) - 1, idx))
        act = stage.activities[idx]
        if act.kind == "game" and act.recommended_game:
            self.launchRecommendedGame.emit(act.recommended_game, act.scope, act.length_filter)
        else:
            self.launchStageActivity.emit(stage.stage_no, act.key)

    def eventFilter(self, obj, event) -> bool:
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.KeyPress:
            k = event.key()
            if obj is self.stage_list:
                if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                    self._launch_selected_activity()
                    return True
                if k == Qt.Key_Right:
                    self.act_list.setFocus()
                    return True
                if Qt.Key_1 <= k <= Qt.Key_5:
                    self.act_list.setCurrentRow(min(self.act_list.count() - 1, k - Qt.Key_1))
                    return True
            elif obj is self.act_list:
                if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                    self._launch_selected_activity()
                    return True
                if k == Qt.Key_Left:
                    self.stage_list.setFocus()
                    return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        k = event.key()
        mods = event.modifiers()
        if (mods & Qt.AltModifier) and k in (Qt.Key_Left, Qt.Key_Right):
            delta = 1 if k == Qt.Key_Right else -1
            self.tabs.setCurrentIndex((self.tabs.currentIndex() + delta) % self.tabs.count())
            return
        if self.tabs.currentIndex() == 0:
            if k in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
                self._launch_selected_activity()
                return
            if k == Qt.Key_Left:
                self.stage_list.setFocus()
                return
            if Qt.Key_1 <= k <= Qt.Key_5 and not (mods & (Qt.AltModifier | Qt.ControlModifier)):
                self.act_list.setCurrentRow(min(self.act_list.count() - 1, k - Qt.Key_1))
                return
        super().keyPressEvent(event)

    def _on_tier_selected(self, tier_code: str) -> None:
        self.app_mgr.update_settings({"course_tier": tier_code})
        self.refresh()

    def _on_curr_opt_changed(self) -> None:
        if self._opt_syncing:
            return
        weak_v = int(self.curr_weak_spin.value())
        rem = max(0, 100 - weak_v)
        self.app_mgr.update_settings({
            "drill_char_count": int(self.curr_drill_spin.value()),
            "lesson_word_count": int(self.curr_word_spin.value()),
            "adaptive_weights": {"weak": weak_v, "normal": int(rem * 0.75), "strong": rem - int(rem * 0.75)},
            "hide_speed_below_acc": self.curr_chk_spd95.isChecked(),
        })

    def retranslate_ui(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        theme = s.get("theme", "light")
        phys = s.get("physical_keyboard", "ansi")

        self._opt_syncing = True
        self.lbl_c_drill.setText(t("set_drill_count"))
        self.lbl_c_word.setText(t("set_word_count"))
        self.lbl_c_weak.setText(t("set_weak_ratio"))
        self.curr_chk_spd95.setText(t("chk_hide_speed_95"))
        self.curr_drill_spin.setSuffix(f" {t('unit_keystrokes')}")
        self.curr_word_spin.setSuffix(f" {t('unit_words')}")
        self.curr_drill_spin.setValue(int(s.get("drill_char_count", 60)))
        self.curr_word_spin.setValue(int(s.get("lesson_word_count", 18)))
        w_cfg = s.get("adaptive_weights", {"weak": 60, "normal": 30, "strong": 10})
        self.curr_weak_spin.setValue(int(w_cfg.get("weak", 60)))
        self.curr_chk_spd95.setChecked(bool(s.get("hide_speed_below_acc", True)))
        self._opt_syncing = False

        self.tabs.setTabText(0, t("curr_tab_stages"))
        self.tabs.setTabText(1, t("curr_tab_precision"))
        self.tabs.setTabText(2, t("curr_tab_numpad"))
        self.tabs.setTabText(3, t("curr_tab_special"))

        self.lbl_target_keys.setText(t("curr_target_keys_hdr"))
        self.stage_preview_kb.set_theme(theme)
        self.stage_preview_kb.configure(physical_type=phys, color_mode="target_preview", show_finger_guide=False)
        self.special_preview_kb.set_theme(theme)
        self.special_preview_kb.configure(physical_type=phys, color_mode="target_preview", show_finger_guide=False)
        self.numpad_preview.set_theme(theme)

        self.lbl_prec_desc.setText(t("aux_prec_desc"))
        for b, _, ik in self._prec_btns:
            b.setText(f"▶ {t(ik)}")
        self.lbl_num_desc.setText(t("aux_num_desc"))
        for b, _, ik in self._num_btns:
            b.setText(f"▶ {t(ik)}")
        self.lbl_spec_desc.setText(t("aux_spec_desc"))
        for b, _, ik in self._spec_btns:
            b.setText(f"▶ {t(ik)}")

        self.l_hdr.setText(t("curr_header"))
        tier = get_course_tier(s.get("course_tier", "starter"))
        self.lbl_tier_hdr.setText(t("lbl_course_tier"))
        for tc in COURSE_TIER_ORDER:
            sp = COURSE_TIERS[tc]
            b = self.tier_btns[tc]
            b.setText(f"{sp.icon} {t(sp.i18n_name)} ({int(sp.blind_min_cpm)}{t('unit_cpm_short')})")
            b.blockSignals(True)
            b.setChecked(tc == tier.code)
            b.blockSignals(False)

        achs = self.app_mgr.repo.list_achievements(self.app_mgr.profile_id)
        earned_tiers = list(s.get("earned_tier_titles") or [])
        top_title_code = earned_tiers[-1] if earned_tiers else tier.code
        top_sp = get_course_tier(top_title_code)
        self.lbl_account_badges.setText(
            f"{top_sp.icon} {t(top_sp.i18n_name)}  ·  🏅 {len(achs)}"
        )
        is_dark = theme == "dark"
        self.goal_banner_card.setStyleSheet(
            f"QFrame#GoalBannerCard {{ background-color: {'#1E293B' if is_dark else '#EFF6FF'}; "
            f"border: 1.5px solid {'#3B82F6' if is_dark else '#93C5FD'}; border-radius: 10px; }}"
        )

        prog_map = self.app_mgr.repo.get_stage_progress_map(self.app_mgr.profile_id)
        medals_map = s.get("activity_medals") or {}
        prev_row = self.stage_list.currentRow()
        cur_stage = int(self.app_mgr.active_profile.get("current_stage", 1))

        mandatory_stages = [st for st in self.app_mgr.curriculum.stages if not st.is_bonus]
        total_mandatory = len(mandatory_stages)
        grad_count = sum(1 for st in mandatory_stages if self.app_mgr.curriculum.is_stage_cleared(st.stage_no, medals_map))
        pct = int(round((grad_count / max(1, total_mandatory)) * 100))
        self.course_prog_lbl.setText(t("curr_overall_prog_fmt", done=grad_count, total=total_mandatory, pct=pct))
        self.course_prog_bar.setRange(0, total_mandatory)
        self.course_prog_bar.setValue(grad_count)
        self.btn_start_act.setText(f"▶ {t('btn_start_selected_act')}")

        self.stage_list.blockSignals(True)
        self.stage_list.clear()
        for st in self.app_mgr.curriculum.stages:
            gold_n, silver_n, req_tot = self.app_mgr.curriculum.get_stage_medal_counts(st.stage_no, medals_map)
            cleared = self.app_mgr.curriculum.is_stage_cleared(st.stage_no, medals_map)
            unlocked = self.app_mgr.curriculum.is_stage_unlocked(st.stage_no, medals_map)
            if st.is_bonus:
                line = f"⭐ {t(st.title_i18n)}   [{t('stage_badge_bonus')} · 🥇{gold_n}/{req_tot}]"
            elif cleared:
                line = f"🥇 {t(st.title_i18n)}   [{t('stage_badge_grad')} · {gold_n}/{req_tot}]"
            elif unlocked:
                prefix = "▶ " if st.stage_no == cur_stage else "🔓 "
                line = f"{prefix}{t(st.title_i18n)}   [🥇{gold_n}/{req_tot} · 🥈{silver_n}]"
            else:
                line = f"🔒 {t(st.title_i18n)}   [🥇{gold_n}/{req_tot}]"
            item = QListWidgetItem(line)
            item.setData(Qt.UserRole, st.stage_no)
            self.stage_list.addItem(item)
        self.stage_list.blockSignals(False)

        total_stages = len(self.app_mgr.curriculum.stages)
        target_row = prev_row if 0 <= prev_row < total_stages else max(0, min(total_stages - 1, cur_stage - 1))
        self.stage_list.setCurrentRow(target_row)
        self._on_stage_selected(target_row)

    def _on_stage_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.app_mgr.curriculum.stages):
            return
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        stage: CurriculumStage = self.app_mgr.curriculum.stages[row]
        prog = self.app_mgr.repo.get_stage_progress_map(self.app_mgr.profile_id).get(stage.stage_no)
        medals_map = s.get("activity_medals") or {}
        tier = get_course_tier(s.get("course_tier", "starter"))

        self.r_title.setText(t(stage.title_i18n))
        self.r_desc.setText(t(stage.desc_i18n))
        gold_n, silver_n, req_tot = self.app_mgr.curriculum.get_stage_medal_counts(stage.stage_no, medals_map)
        unlocked = self.app_mgr.curriculum.is_stage_unlocked(stage.stage_no, medals_map)
        if prog:
            status_txt = f"🥇 {gold_n}/{req_tot} · 🥈 {silver_n}"
            self.r_stats.setText(
                t("stage_stats_fmt", wpm=f"{prog['best_wpm']:.1f}", acc=f"{prog['best_accuracy']:.2f}", status=status_txt)
            )
        else:
            self.r_stats.setText(t("stage_stats_empty"))

        if stage.is_bonus:
            self.r_criteria.setText(
                t("stage_goal_bonus_fmt", cpm=int(tier.bonus_min_cpm), acc=f"{tier.bonus_min_acc:.0f}")
            )
        else:
            vis_cpm_txt = f" · {int(tier.visual_min_cpm)}{t('unit_cpm_short')}" if tier.visual_min_cpm > 0 else ""
            self.r_criteria.setText(
                t(
                    "stage_goal_tier_fmt",
                    tier=f"{tier.icon} {t(tier.i18n_name)}",
                    v_acc=f"{tier.visual_min_acc:.0f}",
                    v_cpm=vis_cpm_txt,
                    b_cpm=int(tier.blind_min_cpm),
                    b_acc=f"{tier.blind_min_acc:g}",
                    wk_acc=f"{tier.weak_key_min_acc:.0f}",
                )
            )
        if not unlocked:
            self.r_my_reach_lbl.setText(t("stage_locked_hint_fmt", gold=gold_n, total=req_tot))
        else:
            self.r_my_reach_lbl.setText(t("stage_medal_progress_fmt", gold=gold_n, silver=silver_n, total=req_tot))

        self.act_list.blockSignals(True)
        self.act_list.clear()
        for idx, act in enumerate(stage.activities, start=1):
            rec = medals_map.get(f"{stage.stage_no}:{act.key}") or {}
            m = rec.get("medal", "none")
            m_icon = "🥇 " if m == "gold" else ("🥈 " if m == "silver" else ("🎮 " if act.kind == "game" else "⬜ "))
            best_str = ""
            if rec.get("best_cpm", 0) > 0:
                best_str = f"   ({int(round(rec['best_cpm']))}{t('unit_cpm_short')} · {rec.get('best_acc', 0):.1f}%)"
            it = QListWidgetItem(f"{m_icon}{idx}. {t(act.title_i18n)}{best_str}")
            it.setData(Qt.UserRole, act.key)
            self.act_list.addItem(it)
        self.act_list.blockSignals(False)
        if self.act_list.count() > 0:
            self.act_list.setCurrentRow(0)
            self._on_activity_selected(0)

    def _on_activity_selected(self, act_row: int) -> None:
        s_row = self.stage_list.currentRow()
        if s_row < 0 or s_row >= len(self.app_mgr.curriculum.stages):
            return
        stage = self.app_mgr.curriculum.stages[s_row]
        if act_row < 0 or act_row >= len(stage.activities):
            return
        t = self.app_mgr.i18n.t
        act = stage.activities[act_row]
        is_word_stage = stage.stage_no in (2, 5, 7, 8, 9)

        # Single Source of Truth: derive exact active chars from the real scope used by LessonGenerator!
        if act.kind in ("key_drill", "adjacent", "alternating", "combo", "shift_upper", "center_triplets"):
            scope_list = self.app_mgr.kb_engine.get_scope_chars(act.scope)
            target_chars = set(scope_list)
        elif act.kind in ("words", "weak_review", "test", "game") and is_word_stage:
            if act.scope == "turkish_special":
                target_chars = set(ALL_TR_Q_LETTERS)
            else:
                target_chars = set(self.app_mgr.kb_engine.get_scope_chars(act.scope))
        else:
            target_chars = set(act.target_chars) if act.target_chars else set(ALL_TR_Q_LETTERS)

        new_chars = set(act.new_chars) if act.new_chars else set()
        self.stage_preview_kb.set_state(
            active_chars=target_chars,
            highlight_new_chars=new_chars,
            char_stats_map={},
        )

        # Build transparent live Activity Info summary (exact keys + real word count/samples + blind phase)
        eff_blind = self.app_mgr.curriculum.resolve_effective_blind_level(
            stage, self.app_mgr.settings, activity_key=act.key
        )
        phase_badge = t("act_phase_blind_badge") if eff_blind >= 4 else t("act_phase_visual_badge")
        ordered_keys = " ".join(c.upper() if c.isalpha() else c for c in self.app_mgr.kb_engine.get_scope_chars(act.scope))
        if len(ordered_keys) > 64:
            ordered_keys = ordered_keys[:61] + "..."

        if (act.kind in ("words", "weak_review") or (act.kind == "test" and is_word_stage)) and stage.stage_no <= 9:
            pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
            matched = self.app_mgr.lesson_gen.filter_words(
                words_pool=pool,
                scope=act.scope,
                length_filter=act.length_filter if act.kind == "words" else "mixed",
                bottom_min_ratio=float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)),
            )
            sample_words = ", ".join(w["word"] for w in matched[:4]) if matched else "-"
            self.act_info_lbl.setText(
                f"{phase_badge}  |  {t('act_info_words_fmt', count=len(matched), samples=sample_words)}"
            )
        else:
            key_cnt = len(target_chars)
            self.act_info_lbl.setText(
                f"{phase_badge}  |  {t('act_info_keys_fmt', count=key_cnt, keys=ordered_keys)}"
            )
