"""Active typing session screen supporting both Gaze-Fixed Key Drills and Multi-Word/Sentence Flow."""

from __future__ import annotations

import time
from typing import Callable, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.lesson_generator import GeneratedLesson
from core.session_manager import AppSessionManager
from core.turkish_text import tr_lower
from core.typing_engine import SessionMetrics, TypingEngine
from ui.themes.theme_manager import ANIM_RESULT_MS
from ui.widgets.gaze_drill_widget import GazeKeyDrillWidget
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.numpad_widget import NumpadWidget
from ui.widgets.typing_display import TypingDisplayWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width
from ui.widgets.word_carousel_widget import WordCarouselWidget


class TypingSessionScreen(QWidget):
    """
    Executes any key drill, word lesson, sentence practice, or timed certification test:
    - Uses Gaze-Fixed Carousel (`GazeKeyDrillWidget`) when `lesson.is_key_drill == True`,
      and flowing `TypingDisplayWidget` for words/sentences/paragraphs.
    - Supports Space to start before typing, Space to advance to next bundle on completion,
      automatic character progression by default (with optional manual_space_advance),
      Ctrl+R instant restart, Esc pause, 1-click Hand Guide & Word Meaning toggles.
    - 100% dynamically localized via `retranslate_ui()`.
    """

    requestBack = Signal()
    requestNextLesson = Signal()
    requestAdvanceStageActivity = Signal(int, str)
    soundStateChanged = Signal()
    focusModeChanged = Signal(bool)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)

        self.engine: Optional[TypingEngine] = None
        self.current_lesson: Optional[GeneratedLesson] = None
        self.session_title_raw: str = ""
        self.session_mode: str = "curriculum"
        self.session_sub_mode: str = ""
        self.stage_no: Optional[int] = None
        self.activity_key: Optional[str] = None
        self.time_limit_sec: Optional[int] = None
        self._next_generator_cb: Optional[Callable[[], GeneratedLesson]] = None
        self._session_recorded: bool = False
        self._waiting_manual_space: bool = False
        self._last_result_payload: Optional[Dict] = None
        self._consec_case_errors: int = 0
        self._missed_words: List[str] = []
        self._use_word_carousel: bool = False

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(8)

        # --- Responsive Top Metrics & Controls Bar ---
        top_bar = QFrame()
        top_bar.setObjectName("Card")
        tb_col = QVBoxLayout(top_bar)
        tb_col.setContentsMargins(12, 8, 12, 8)
        tb_col.setSpacing(6)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        self.btn_back = QPushButton()
        self.btn_back.setFocusPolicy(Qt.NoFocus)
        self.btn_back.clicked.connect(self._on_back)

        self.title_lbl = QLabel("")
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setStyleSheet("font-weight: bold; font-size: 14px;")

        self.lbl_prog = QLabel()
        self.lbl_acc = QLabel()
        self.lbl_cpm = QLabel()
        self.lbl_wpm = QLabel()
        self.lbl_err = QLabel()
        self.lbl_time = QLabel()
        for m_lbl in (self.lbl_prog, self.lbl_acc, self.lbl_cpm, self.lbl_wpm, self.lbl_err, self.lbl_time):
            m_lbl.setStyleSheet("font-weight: 600;")

        row1.addWidget(self.btn_back)
        row1.addWidget(self.title_lbl, 1)
        row1.addWidget(self.lbl_prog)
        row1.addWidget(self.lbl_acc)
        row1.addWidget(self.lbl_cpm)
        row1.addWidget(self.lbl_wpm)
        row1.addWidget(self.lbl_err)
        row1.addWidget(self.lbl_time)

        # Always-visible Caps Lock ON warning pill badge
        self.caps_lock_lbl = QLabel()
        self.caps_lock_lbl.setVisible(False)
        self.caps_lock_lbl.setStyleSheet(
            "background-color: #FF3B30; color: #FFFFFF; font-size: 11px; font-weight: 700; "
            "padding: 3px 9px; border-radius: 8px;"
        )
        row1.addWidget(self.caps_lock_lbl)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        self.btn_finger_guide = QPushButton()
        self.btn_finger_guide.setCheckable(True)
        self.btn_finger_guide.setFocusPolicy(Qt.NoFocus)
        self.btn_finger_guide.clicked.connect(self._toggle_finger_guide)

        self.fg_style_combo = make_adaptive_combo(self, 12)
        self.fg_style_combo.setFocusPolicy(Qt.NoFocus)
        self._fg_style_items = [
            ("fg_style_classic", "classic"),
            ("fg_style_off", "off"),
        ]
        for _, scode in self._fg_style_items:
            self.fg_style_combo.addItem("", scode)
        self.fg_style_combo.currentIndexChanged.connect(self._on_fg_style_changed)
        self.fg_style_combo.setVisible(False)  # Simplified: single toggle button ('심플 막대 가이드') + slider

        self.fg_opacity_slider = QSlider(Qt.Horizontal)
        self.fg_opacity_slider.setRange(0, 90)
        self.fg_opacity_slider.setFixedWidth(58)
        self.fg_opacity_slider.setFocusPolicy(Qt.NoFocus)
        self.fg_opacity_slider.valueChanged.connect(self._on_fg_transparency_changed)

        self.meaning_wrap = QWidget()
        mw_row = QHBoxLayout(self.meaning_wrap)
        mw_row.setContentsMargins(0, 0, 0, 0)
        mw_row.setSpacing(3)
        self.meaning_lbl = QLabel()
        self.meaning_group = QButtonGroup(self)
        self.meaning_group.setExclusive(True)
        self.meaning_btns: Dict[str, QPushButton] = {}
        mw_row.addWidget(self.meaning_lbl)
        for code in ("off", "en", "ko", "en_ko"):
            b = QPushButton()
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet("padding: 4px 7px; font-size: 12px;")
            b.clicked.connect(lambda _checked=False, c=code: self._set_meaning_mode(c))
            self.meaning_btns[code] = b
            self.meaning_group.addButton(b)
            mw_row.addWidget(b)

        self.blind_combo = make_adaptive_combo(self, 12)
        self.blind_combo.setFocusPolicy(Qt.NoFocus)
        for i in range(1, 5):
            self.blind_combo.addItem("", i)
        self.blind_combo.currentIndexChanged.connect(self._on_blind_changed)

        self.btn_sound_mute = QPushButton()
        self.btn_sound_mute.setCheckable(True)
        self.btn_sound_mute.setFocusPolicy(Qt.NoFocus)
        self.btn_sound_mute.clicked.connect(self._toggle_session_sound)

        self.btn_focus_mode = QPushButton()
        self.btn_focus_mode.setCheckable(True)
        self.btn_focus_mode.setFocusPolicy(Qt.NoFocus)
        self.btn_focus_mode.clicked.connect(self._toggle_focus_mode)

        self.btn_restart = QPushButton()
        self.btn_restart.setFocusPolicy(Qt.NoFocus)
        self.btn_restart.clicked.connect(self.retry_same_lesson)

        self.btn_pause = QPushButton()
        self.btn_pause.setFocusPolicy(Qt.NoFocus)
        self.btn_pause.clicked.connect(self.toggle_pause)

        row2.addWidget(self.btn_finger_guide)
        row2.addWidget(self.fg_style_combo)
        row2.addWidget(self.fg_opacity_slider)
        row2.addWidget(self.meaning_wrap)
        row2.addStretch(1)
        row2.addWidget(self.btn_focus_mode)
        row2.addWidget(self.btn_sound_mute)
        row2.addWidget(self.blind_combo)
        row2.addWidget(self.btn_restart)
        row2.addWidget(self.btn_pause)

        tb_col.addLayout(row1)
        tb_col.addLayout(row2)
        root.addWidget(top_bar)

        # Hairline Linear live progress bar
        self.session_progress_bar = QProgressBar()
        self.session_progress_bar.setObjectName("SessionHairlineProgress")
        self.session_progress_bar.setRange(0, 1000)
        self.session_progress_bar.setValue(0)
        self.session_progress_bar.setTextVisible(False)
        root.addWidget(self.session_progress_bar)

        # --- Pause / Warning Banner ---
        self.banner_lbl = QLabel("")
        self.banner_lbl.setVisible(False)
        self.banner_lbl.setWordWrap(True)
        self.banner_lbl.setAlignment(Qt.AlignCenter)
        self.banner_lbl.setStyleSheet(
            "background-color: #FEF3C7; color: #92400E; padding: 6px 12px; border-radius: 8px; font-weight: bold;"
        )
        root.addWidget(self.banner_lbl)

        # --- Prompt Stack: [0] Gaze Key Drill | [1] Multi-Line Sentences/Tests | [2] Gaze-Centered Word Carousel ---
        self.prompt_stack = QStackedWidget(self)
        self.gaze_widget = GazeKeyDrillWidget(self.app_mgr.kb_engine, self.app_mgr.i18n, self)
        self.display_widget = TypingDisplayWidget(self)
        self.word_carousel = WordCarouselWidget(self)
        self.prompt_stack.addWidget(self.gaze_widget)
        self.prompt_stack.addWidget(self.display_widget)
        self.prompt_stack.addWidget(self.word_carousel)

        self.kb_stack = QStackedWidget(self)
        self.keyboard_widget = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.numpad_widget = NumpadWidget(self)
        self.kb_stack.addWidget(self.keyboard_widget)
        self.kb_stack.addWidget(self.numpad_widget)

        root.addWidget(self.prompt_stack, 3)
        root.addWidget(self.kb_stack, 4)

        # --- Post-Session Result Card ---
        self.result_card = QFrame()
        self.result_card.setObjectName("Card")
        self.result_card.setVisible(False)
        res_layout = QVBoxLayout(self.result_card)
        res_layout.setContentsMargins(14, 10, 14, 10)
        res_layout.setSpacing(6)

        self.res_summary_lbl = QLabel("")
        self.res_summary_lbl.setWordWrap(True)
        self.res_summary_lbl.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.res_detail_lbl = QLabel("")
        self.res_detail_lbl.setWordWrap(True)
        self.res_pass_lbl = QLabel("")
        self.res_pass_lbl.setWordWrap(True)
        self.res_pass_lbl.setStyleSheet("font-weight: 600;")
        self.res_choice_lbl = QLabel("")
        self.res_choice_lbl.setWordWrap(True)
        self.res_choice_lbl.setStyleSheet("font-weight: bold; padding-top: 2px;")

        self.word_manage_wrap = QWidget()
        word_ctrl_row = QHBoxLayout(self.word_manage_wrap)
        word_ctrl_row.setContentsMargins(0, 0, 0, 0)
        self.lbl_word_manage = QLabel()
        self.practiced_words_list = QListWidget()
        self.practiced_words_list.setMaximumHeight(64)
        self.practiced_words_list.setFlow(QListWidget.LeftToRight)
        self.practiced_words_list.setWrapping(True)

        self.btn_exclude_sel = QPushButton()
        self.btn_exclude_sel.setFocusPolicy(Qt.NoFocus)
        self.btn_exclude_sel.clicked.connect(self._exclude_selected_word)

        self.btn_fav_sel = QPushButton()
        self.btn_fav_sel.setFocusPolicy(Qt.NoFocus)
        self.btn_fav_sel.clicked.connect(self._fav_selected_word)

        word_ctrl_row.addWidget(self.lbl_word_manage)
        word_ctrl_row.addWidget(self.practiced_words_list, 1)
        word_ctrl_row.addWidget(self.btn_fav_sel)
        word_ctrl_row.addWidget(self.btn_exclude_sel)

        action_row = QHBoxLayout()
        self.btn_review_missed = QPushButton()
        self.btn_review_missed.setFocusPolicy(Qt.NoFocus)
        self.btn_review_missed.setVisible(False)
        self.btn_review_missed.clicked.connect(self._practice_missed_words)

        self.btn_retry = QPushButton()
        self.btn_retry.setFocusPolicy(Qt.NoFocus)
        self.btn_retry.clicked.connect(self.retry_same_lesson)

        self.btn_same_new = QPushButton()
        self.btn_same_new.setFocusPolicy(Qt.NoFocus)
        self.btn_same_new.clicked.connect(self._start_same_activity_new_bundle)

        self.btn_next = QPushButton()
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.setFocusPolicy(Qt.NoFocus)
        self.btn_next.clicked.connect(self._start_next_lesson)

        action_row.addStretch(1)
        action_row.addWidget(self.btn_review_missed)
        action_row.addWidget(self.btn_retry)
        action_row.addWidget(self.btn_same_new)
        action_row.addWidget(self.btn_next)

        res_layout.addWidget(self.res_summary_lbl)
        res_layout.addWidget(self.res_detail_lbl)
        res_layout.addWidget(self.res_pass_lbl)
        res_layout.addWidget(self.res_choice_lbl)
        res_layout.addWidget(self.word_manage_wrap)
        res_layout.addLayout(action_row)
        root.addWidget(self.result_card)

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(80)
        self._tick_timer.timeout.connect(self._on_tick)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.btn_back.setText(f"← {t('btn_back')}")
        self.btn_finger_guide.setText(t("finger_guide_btn"))
        self.btn_focus_mode.setText(t("btn_focus_mode"))
        self.fg_style_combo.blockSignals(True)
        for idx, (k, _) in enumerate(self._fg_style_items):
            self.fg_style_combo.setItemText(idx, t(k))
        self.fg_style_combo.blockSignals(False)
        refresh_combo_popup_width(self.fg_style_combo)

        self.meaning_lbl.setText(t("meaning_toggle_label"))
        self.meaning_btns["off"].setText(t("meaning_off"))
        self.meaning_btns["en"].setText(t("meaning_en"))
        self.meaning_btns["ko"].setText(t("meaning_ko"))
        self.meaning_btns["en_ko"].setText(t("meaning_en_ko"))

        self.blind_combo.blockSignals(True)
        for idx in range(4):
            self.blind_combo.setItemText(idx, t(f"blind_{idx + 1}"))
        self.blind_combo.blockSignals(False)
        refresh_combo_popup_width(self.blind_combo)

        self.btn_restart.setText(t("btn_restart"))
        is_paused = bool(self.engine and self.engine.is_paused)
        self.btn_pause.setText(t("btn_resume") if is_paused else t("btn_pause"))

        self.lbl_word_manage.setText(t("res_word_manage"))
        self.btn_exclude_sel.setText(t("btn_exclude_word"))
        self.btn_fav_sel.setText(t("btn_fav_toggle"))
        self.btn_retry.setText(t("btn_retry"))
        self.btn_review_missed.setText(t("btn_review_missed_words"))
        self.caps_lock_lbl.setText(f"⚠ {t('caps_lock_on_badge')}")
        self.sync_sound_button()
        self.btn_same_new.setText(t("btn_keep_practicing_space"))
        self.btn_next.setText(t("btn_next_step_enter") if self.session_mode == "curriculum" else t("btn_finish_to_menu_enter"))
        self.res_choice_lbl.setText(t("res_ask_continue_or_next") if self.session_mode == "curriculum" else t("res_ask_free_continue"))
        self.fg_opacity_slider.setToolTip(t("set_fg_transparency"))

        speed_tip = t("metric_speed_tooltip")
        self.lbl_cpm.setToolTip(speed_tip)
        self.lbl_wpm.setToolTip(speed_tip)

        if is_paused:
            self.banner_lbl.setText(t("paused_banner"))

        self.gaze_widget.refresh_labels()
        self._update_metrics_bar()
        if self._last_result_payload:
            self._render_result_labels(self._last_result_payload)

    def start_session(
        self,
        title: str,
        lesson: GeneratedLesson,
        mode: str = "curriculum",
        sub_mode: str = "drill",
        typing_mode: str = "accuracy_first",
        time_limit_sec: Optional[int] = None,
        stage_no: Optional[int] = None,
        activity_key: Optional[str] = None,
        blind_level: Optional[int] = None,
        next_generator_cb: Optional[Callable[[], GeneratedLesson]] = None,
    ) -> None:
        self.session_title_raw = title
        self.title_lbl.setText(title)
        self.current_lesson = lesson
        self.session_mode = mode
        self.session_sub_mode = sub_mode
        self.stage_no = stage_no
        self.activity_key = activity_key
        self.time_limit_sec = time_limit_sec
        self._next_generator_cb = next_generator_cb
        self._session_recorded = False
        self._waiting_manual_space = False
        self._last_result_payload = None
        self._consec_case_errors = 0
        self._missed_words = []

        eff_typing_mode = typing_mode
        if eff_typing_mode == "auto":
            eff_typing_mode = "accuracy_first" if (lesson.is_key_drill or (mode == "curriculum" and (stage_no or 1) <= 9)) else "speed_first"

        self.engine = TypingEngine(
            target_text=lesson.target_text,
            mode=eff_typing_mode,
            time_limit_sec=time_limit_sec,
        )

        s = self.app_mgr.settings
        is_multiline_prose = (
            mode == "test"
            or bool(lesson.sentence_meanings and any(lesson.sentence_meanings.values()))
            or sub_mode.startswith(("cert_", "free:sentences_", "free:paragraphs", "free:custom_text", "proverbs:"))
            or (mode == "curriculum" and (stage_no or 0) in (11, 12, 13))
        )
        self._use_word_carousel = (not lesson.is_key_drill) and (not is_multiline_prose)

        if lesson.is_key_drill:
            self.prompt_stack.setCurrentWidget(self.gaze_widget)
            self.meaning_wrap.setVisible(False)
            self.gaze_widget.bind_engine(
                self.engine,
                physical_type=s.get("physical_keyboard", "ansi"),
                animations=bool(s.get("animations", True)),
            )
        elif self._use_word_carousel:
            self.prompt_stack.setCurrentWidget(self.word_carousel)
            self.meaning_wrap.setVisible(True)
            meanings_map = self.app_mgr.repo.lookup_word_meanings(self.app_mgr.profile_id, lesson.words)
            self.word_carousel.bind_engine(self.engine, meanings_map)
        else:
            self.prompt_stack.setCurrentWidget(self.display_widget)
            self.meaning_wrap.setVisible(True)
            meanings_map = self.app_mgr.repo.lookup_word_meanings(self.app_mgr.profile_id, lesson.words)
            self.display_widget.bind_engine(self.engine, meanings_map, lesson.sentence_meanings)

        self._sync_visual_preferences(blind_override=blind_level)
        self._refresh_caps_lock_indicator()
        self.result_card.setVisible(False)
        self.btn_review_missed.setVisible(False)
        self.banner_lbl.setVisible(False)
        self._update_metrics_bar()
        self._update_keyboard_target()
        self._tick_timer.start()
        self.setFocus()

    def _sync_visual_preferences(self, blind_override: Optional[int] = None) -> None:
        s = self.app_mgr.settings
        m_mode = s.get("meaning_mode", "en")
        if m_mode in self.meaning_btns:
            self.meaning_btns[m_mode].setChecked(True)

        fg_style = str(s.get("finger_guide_style", "natural"))
        fg_trans = int(s.get("finger_guide_transparency", 45))
        m_trans = int(s.get("mastery_color_transparency", 15))
        fg_on = bool(s.get("show_finger_guide", True)) and fg_style != "off"
        if not fg_on:
            fg_style = "off"
        self.btn_finger_guide.setChecked(fg_on)
        self.fg_style_combo.blockSignals(True)
        s_idx = self.fg_style_combo.findData(fg_style)
        if s_idx >= 0:
            self.fg_style_combo.setCurrentIndex(s_idx)
        self.fg_style_combo.blockSignals(False)
        self.fg_opacity_slider.blockSignals(True)
        self.fg_opacity_slider.setValue(fg_trans)
        self.fg_opacity_slider.setEnabled(fg_on)
        self.fg_opacity_slider.blockSignals(False)

        self.btn_same_new.setVisible(self._next_generator_cb is not None)
        self.btn_same_new.setText(self.app_mgr.i18n.t("btn_keep_practicing_space"))
        self.btn_next.setText(
            self.app_mgr.i18n.t("btn_next_step_enter" if self.session_mode == "curriculum" else "btn_finish_to_menu_enter")
        )
        self.res_choice_lbl.setText(
            self.app_mgr.i18n.t("res_ask_continue_or_next" if self.session_mode == "curriculum" else "res_ask_free_continue")
        )

        eff_blind = blind_override if blind_override is not None else int(s.get("blind_level", 1))
        self.blind_combo.blockSignals(True)
        self.blind_combo.setCurrentIndex(max(0, min(3, eff_blind - 1)))
        self.blind_combo.blockSignals(False)

        theme_code = s.get("theme", "light")
        anim_mode = str(s.get("animation_mode", "full"))
        anim_on = bool(s.get("animations", True)) and anim_mode != "off"
        anim_full = anim_on and anim_mode == "full"
        typing_font = str(s.get("font_family", "auto_mono"))
        typing_bold = bool(s.get("typing_font_bold", False))
        self.gaze_widget.apply_theme(
            theme_code=theme_code,
            animations=anim_on,
            physical_type=s.get("physical_keyboard", "ansi"),
            font_family=typing_font,
            font_bold=typing_bold,
        )
        self.display_widget.apply_preferences(
            theme_code=theme_code,
            meaning_mode=m_mode,
            meaning_position=s.get("meaning_position", "beside"),
            meaning_font_size=int(s.get("meaning_font_size", 13)),
            meaning_opacity=int(s.get("meaning_opacity", 85)),
            sentence_translation=s.get("sentence_translation", "off"),
            font_family=typing_font,
            font_size=int(s.get("font_size", 22)),
            font_bold=typing_bold,
        )
        self.word_carousel.apply_preferences(
            theme_code=theme_code,
            meaning_mode=m_mode,
            font_family=typing_font,
            font_size=int(s.get("font_size", 22)),
            font_bold=typing_bold,
            animations=anim_on,
        )
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        self.keyboard_widget.set_theme(theme_code)
        m_op = int(s.get("mastery_color_opacity", 100 - m_trans))
        m_sat = int(s.get("mastery_color_saturation", 90))
        self.keyboard_widget.configure(
            physical_type=s.get("physical_keyboard", "ansi"),
            color_mode=s.get("keyboard_color_mode", "mastery"),
            blind_level=eff_blind,
            dashboard_full_active=False,
            show_finger_guide=fg_on,
            finger_guide_style=fg_style,
            finger_guide_transparency=fg_trans,
            mastery_color_opacity=m_op,
            mastery_color_saturation=m_sat,
            animations_enabled=anim_full,
        )
        self.keyboard_widget.set_state(
            char_stats_map=cmap,
            active_chars=self.current_lesson.active_chars if self.current_lesson else set(),
        )
        self.numpad_widget.set_theme(theme_code)
        self.numpad_widget.configure(
            color_mode=s.get("keyboard_color_mode", "mastery"),
            show_finger_guide=fg_on,
            finger_guide_style=fg_style,
            finger_guide_transparency=fg_trans,
            mastery_color_transparency=100 - m_op,
        )
        self.numpad_widget.set_state(
            char_stats_map=cmap,
            active_chars=self.current_lesson.active_chars if self.current_lesson else set(),
        )
        is_numpad = self.session_sub_mode.startswith("numpad:")
        is_special = self.session_sub_mode.startswith("special:")
        self.kb_stack.setCurrentWidget(self.numpad_widget if is_numpad else self.keyboard_widget)
        if is_numpad or is_special:
            self.meaning_wrap.setVisible(False)

    @staticmethod
    def _is_caps_lock_on() -> bool:
        try:
            import ctypes
            if hasattr(ctypes, "windll"):
                return bool(ctypes.windll.user32.GetKeyState(0x14) & 1)
        except Exception:
            pass
        # Linux (X11 & Wayland): check kernel LED sysfs (zero subprocess overhead, 100% offline)
        try:
            from pathlib import Path
            leds_dir = Path("/sys/class/leds")
            if leds_dir.is_dir():
                for led in leds_dir.glob("*capslock/brightness"):
                    if led.read_text(encoding="utf-8").strip() == "1":
                        return True
        except Exception:
            pass
        return False

    def _refresh_caps_lock_indicator(self) -> bool:
        on = self._is_caps_lock_on()
        self.caps_lock_lbl.setVisible(on)
        return on

    def sync_sound_button(self) -> None:
        t = self.app_mgr.i18n.t
        muted = bool(self.app_mgr.settings.get("sound_muted", False))
        self.app_mgr.sound.muted = muted
        self.btn_sound_mute.blockSignals(True)
        self.btn_sound_mute.setChecked(not muted)
        self.btn_sound_mute.setText(f"🔇 {t('sound_muted_lbl')}" if muted else f"🔊 {t('sound_on_lbl')}")
        self.btn_sound_mute.blockSignals(False)

    def _toggle_focus_mode(self) -> None:
        self.focusModeChanged.emit(self.btn_focus_mode.isChecked())
        self.setFocus()

    def _toggle_session_sound(self) -> None:
        muted = not bool(self.app_mgr.settings.get("sound_muted", False))
        self.app_mgr.update_settings({"sound_muted": muted})
        self.sync_sound_button()
        self.soundStateChanged.emit()
        self.setFocus()

    def _practice_missed_words(self) -> None:
        if not self._missed_words or not self.current_lesson:
            return
        from core.lesson_generator import GeneratedLesson
        unique_missed = list(dict.fromkeys(self._missed_words))
        # Repeat up to at least 6 words if only 1-2 words were missed
        words_out = list(unique_missed)
        while len(words_out) < min(8, len(unique_missed) * 3):
            words_out.extend(unique_missed)
        lesson = GeneratedLesson(
            ok=True,
            target_text=" ".join(words_out),
            words=words_out,
            active_chars=set("".join(words_out)),
            is_key_drill=False,
        )
        self.start_session(
            title=f"{self.app_mgr.i18n.t('btn_review_missed_words')} ({len(unique_missed)})",
            lesson=lesson,
            mode="free",
            sub_mode="missed_words_review",
            typing_mode="accuracy_first",
        )

    def _toggle_finger_guide(self) -> None:
        on = self.btn_finger_guide.isChecked()
        cur_style = str(self.app_mgr.settings.get("finger_guide_style", "natural"))
        new_style = (cur_style if cur_style != "off" else "natural") if on else "off"
        self.app_mgr.update_settings({"show_finger_guide": on, "finger_guide_style": new_style})
        self._sync_visual_preferences(blind_override=self.blind_combo.currentData())
        self.setFocus()

    def _on_fg_style_changed(self) -> None:
        style = str(self.fg_style_combo.currentData() or "natural")
        on = style != "off"
        self.app_mgr.update_settings({"show_finger_guide": on, "finger_guide_style": style})
        self.btn_finger_guide.setChecked(on)
        self.fg_opacity_slider.setEnabled(on)
        self.keyboard_widget.configure(show_finger_guide=on, finger_guide_style=style)
        self.numpad_widget.configure(show_finger_guide=on, finger_guide_style=style)
        self.setFocus()

    def _on_fg_transparency_changed(self, val: int) -> None:
        self.app_mgr.update_settings({"finger_guide_transparency": int(val)})
        self.keyboard_widget.configure(finger_guide_transparency=int(val))
        self.numpad_widget.configure(finger_guide_transparency=int(val))
        self.setFocus()

    def _set_meaning_mode(self, code: str) -> None:
        self.app_mgr.update_settings({"meaning_mode": code})
        self._sync_visual_preferences(blind_override=self.blind_combo.currentData())
        self.setFocus()

    def _on_blind_changed(self) -> None:
        lvl = int(self.blind_combo.currentData() or 1)
        self.keyboard_widget.configure(blind_level=lvl)
        self.setFocus()

    def retry_same_lesson(self) -> None:
        if not self.current_lesson or not self.engine:
            return
        self.start_session(
            title=self.session_title_raw,
            lesson=self.current_lesson,
            mode=self.session_mode,
            sub_mode=self.session_sub_mode,
            typing_mode=self.engine.mode,
            time_limit_sec=self.time_limit_sec,
            stage_no=self.stage_no,
            activity_key=self.activity_key,
            blind_level=int(self.blind_combo.currentData() or 1),
            next_generator_cb=self._next_generator_cb,
        )

    def _start_same_activity_new_bundle(self) -> None:
        if self._next_generator_cb is not None:
            nxt = self._next_generator_cb()
            if nxt.ok:
                self.start_session(
                    title=self.session_title_raw,
                    lesson=nxt,
                    mode=self.session_mode,
                    sub_mode=self.session_sub_mode,
                    typing_mode=self.engine.mode if self.engine else "accuracy_first",
                    time_limit_sec=self.time_limit_sec,
                    stage_no=self.stage_no,
                    activity_key=self.activity_key,
                    blind_level=int(self.blind_combo.currentData() or 1),
                    next_generator_cb=self._next_generator_cb,
                )

    def _start_next_lesson(self) -> None:
        if self.session_mode == "curriculum" and self.stage_no is not None and self.activity_key:
            next_sno, next_act = self.app_mgr.curriculum.get_next_activity(self.stage_no, self.activity_key)
            self.requestAdvanceStageActivity.emit(next_sno, next_act.key)
            return
        self.requestNextLesson.emit()

    def on_window_deactivated(self) -> None:
        if self.engine and self.engine.started_ts is not None and not self.engine.is_completed and not self.engine.is_paused:
            self.engine.pause()
            self.btn_pause.setText(self.app_mgr.i18n.t("btn_resume"))
            self.banner_lbl.setText(self.app_mgr.i18n.t("paused_banner"))
            self.banner_lbl.setVisible(True)

    def toggle_pause(self) -> None:
        if not self.engine or self.engine.is_completed:
            return
        t = self.app_mgr.i18n.t
        if self.engine.is_paused:
            self.engine.resume()
            self.btn_pause.setText(t("btn_pause"))
            self.banner_lbl.setVisible(False)
        else:
            self.engine.pause()
            self.btn_pause.setText(t("btn_resume"))
            self.banner_lbl.setText(t("paused_banner"))
            self.banner_lbl.setVisible(True)
        self.setFocus()

    def _on_back(self) -> None:
        self._tick_timer.stop()
        self.requestBack.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        mods = event.modifiers()

        # Ctrl + R: Instant restart
        if (mods & Qt.ControlModifier) and not (mods & Qt.AltModifier) and event.key() == Qt.Key_R:
            self.retry_same_lesson()
            return

        if event.key() == Qt.Key_Escape:
            if self.engine and self.engine.started_ts is not None and not self.engine.is_completed:
                self.toggle_pause()
            else:
                self._on_back()
            return

        if not self.engine:
            super().keyPressEvent(event)
            return

        # Post-completion shortcuts:
        # - In Numpad mode: bottom-right Numpad Enter (`Qt.Key_Enter`) repeats/advances cleanly!
        # - In normal mode: Space = keep practicing THIS position; Enter = advance to NEXT course step!
        if self.engine.is_completed:
            if self.session_sub_mode.startswith("numpad:") and event.key() in (Qt.Key_Enter, Qt.Key_Return):
                if self._next_generator_cb is not None:
                    self._start_same_activity_new_bundle()
                else:
                    self._start_next_lesson()
                return
            if event.key() == Qt.Key_Space:
                if self._next_generator_cb is not None:
                    self._start_same_activity_new_bundle()
                else:
                    self._start_next_lesson()
                return
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self._start_next_lesson()
                return
            return

        if self.engine.is_paused:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                self.toggle_pause()
            return

        # In Numpad practice mode, bottom-right Numpad Enter acts as the separator/submit key instead of Space!
        if self.session_sub_mode.startswith("numpad:") and event.key() in (Qt.Key_Enter, Qt.Key_Return):
            if self.engine.current_expected_char == " ":
                mapped_ch = " "
                self.app_mgr.sound.play_key(self.app_mgr.settings.get("key_sound_theme", "silent"))
                ev = self.engine.process_char(mapped_ch)
                if ev is not None:
                    self.numpad_widget.trigger_feedback(" ", ev.is_correct)
                    if self._use_word_carousel:
                        self.word_carousel.refresh()
                    else:
                        self.display_widget.refresh()
                    self._update_keyboard_target()
                    self._update_metrics_bar()
                    if self.engine.is_completed:
                        self._finalize_session()
                return

        # Smart Space before session start: if Space is NOT the target character, pressing Space starts the session timer!
        if event.key() == Qt.Key_Space and self.engine.current_expected_char != " ":
            if self._waiting_manual_space:
                self._waiting_manual_space = False
                self.gaze_widget.set_waiting_manual_space(False)
                self._update_keyboard_target()
                return
            if self.engine.started_ts is None:
                now = time.perf_counter()
                self.engine.started_ts = now
                self.engine.last_input_ts = now
                self.gaze_widget.refresh_labels()
                return

        if self._waiting_manual_space:
            return

        if event.key() == Qt.Key_CapsLock:
            self._refresh_caps_lock_indicator()
            return

        if event.key() == Qt.Key_Backspace:
            if self.engine.handle_backspace():
                self.display_widget.refresh()
                self.word_carousel.refresh()
                self.gaze_widget.refresh_labels()
                self.gaze_widget.canvas.update()
                self._update_keyboard_target()
                self._update_metrics_bar()
            return

        shift = bool(mods & Qt.ShiftModifier)
        altgr = bool((mods & Qt.ControlModifier and mods & Qt.AltModifier) or (mods & Qt.GroupSwitchModifier))
        if (mods & Qt.ControlModifier) and not altgr:
            super().keyPressEvent(event)
            return

        caps_on = self._refresh_caps_lock_indicator()

        s = self.app_mgr.settings
        is_keypad = bool(mods & Qt.KeypadModifier) or self.session_sub_mode.startswith("numpad:")
        if is_keypad and event.text() in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", ",", "+", "-", "*", "/"):
            mapped_ch, warn = event.text(), None
        else:
            mapped_ch, warn = self.app_mgr.input_mapper.map_key_press(
                raw_text=event.text(),
                qt_key=int(event.key()),
                shift_pressed=shift,
                altgr_pressed=altgr,
                caps_lock_on=caps_on,
                input_mode=s.get("input_mode", "internal_tr_q"),
                physical_type=s.get("physical_keyboard", "ansi"),
                native_virtual_key=int(event.nativeVirtualKey()),
                native_scan_code=int(event.nativeScanCode()),
            )

        if warn == "ime_hangul_detected":
            self.banner_lbl.setText(self.app_mgr.i18n.t("ime_hangul_warn"))
            self.banner_lbl.setVisible(True)
            return

        if mapped_ch is None:
            return

        if self.banner_lbl.isVisible() and not self.engine.is_paused:
            self.banner_lbl.setVisible(False)

        self.app_mgr.sound.play_key(s.get("key_sound_theme", "silent"))
        ev = self.engine.process_char(mapped_ch)
        if ev is not None:
            self.keyboard_widget.trigger_feedback(ev.expected_char, ev.is_correct, typed_char=mapped_ch)
            self.numpad_widget.trigger_feedback(ev.expected_char, ev.is_correct)
            if not ev.is_correct:
                self.app_mgr.sound.play_sfx("error", bool(s.get("sfx_error", True)))
                if s.get("instant_error_repeat", True):
                    self.app_mgr.recent_error_chars.add(tr_lower(ev.expected_char))
                # Track consecutive case-only mismatches -> warn user to check Caps Lock after 3 in a row!
                if (
                    ev.expected_char.isalpha()
                    and ev.typed_char.isalpha()
                    and tr_lower(ev.expected_char) == tr_lower(ev.typed_char)
                    and ev.expected_char != ev.typed_char
                ):
                    self._consec_case_errors += 1
                    if self._consec_case_errors >= 3:
                        self.banner_lbl.setText(self.app_mgr.i18n.t("caps_lock_case_warn"))
                        self.banner_lbl.setVisible(True)
                else:
                    self._consec_case_errors = 0
            else:
                self._consec_case_errors = 0

            if self.current_lesson and self.current_lesson.is_key_drill:
                self.gaze_widget.on_keystroke_result(ev.is_correct)
                if ev.is_correct and not self.engine.is_completed and bool(s.get("manual_space_advance", False)):
                    self._waiting_manual_space = True
                    self.gaze_widget.set_waiting_manual_space(True)
            elif self._use_word_carousel:
                self.word_carousel.refresh()
            else:
                self.display_widget.refresh()

            self._update_keyboard_target()
            self._update_metrics_bar()

            if self.engine.is_completed:
                self._finalize_session()

    def _update_keyboard_target(self) -> None:
        nxt = " " if self._waiting_manual_space else (self.engine.current_expected_char if self.engine else None)
        self.keyboard_widget.set_state(next_target_char=nxt)
        self.numpad_widget.set_state(next_target_char=nxt)

    def _on_tick(self) -> None:
        if not self.engine:
            return
        if self.time_limit_sec and self.engine.started_ts is not None and not self.engine.is_completed:
            if self.engine.get_active_ms() >= self.time_limit_sec * 1000.0:
                self.engine.finish()
                self._finalize_session()
                return
        self._update_metrics_bar()

    def _update_metrics_bar(self) -> None:
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        hide_below = bool(s.get("hide_speed_below_acc", True))
        unlock_acc = float(s.get("speed_unlock_accuracy", 95.0))

        if not self.engine:
            self.session_progress_bar.setValue(0)
            self.lbl_prog.setText(t("metric_progress_fmt", pct="0.00"))
            self.lbl_acc.setText(t("metric_acc_fmt", val="100.00"))
            if hide_below:
                self.lbl_cpm.setText(t("speed_locked_95_msg"))
                self.lbl_wpm.setVisible(False)
            else:
                self.lbl_cpm.setText(t("metric_cpm_fmt", val=0))
                self.lbl_wpm.setVisible(True)
                self.lbl_wpm.setText(t("metric_wpm_fmt", val="0.0"))
            self.lbl_err.setText(t("metric_err_rate_fmt", err=0, rate="0.00"))
            self.lbl_time.setText("00:00")
            return

        m = self.engine.get_metrics()
        tot_len = max(1, len(self.engine.target_text))
        pct = (self.engine.cursor / tot_len) * 100.0
        self.session_progress_bar.setValue(int(round(pct * 10.0)))
        self.lbl_prog.setText(f"{t('metric_progress_fmt', pct=f'{pct:.2f}')} ({self.engine.cursor}/{tot_len})")
        self.lbl_acc.setText(t("metric_acc_fmt", val=f"{m.keystroke_accuracy:.2f}"))

        # Accuracy-gated live speed: hide live speed while accuracy < 95.00% (or before first keystroke),
        # showing '정확도 95% 이상부터 표시됨' instead! Always revealed on completion!
        speed_unlocked = (not hide_below) or m.is_completed or (m.total_keystrokes > 0 and m.keystroke_accuracy >= unlock_acc)
        if speed_unlocked:
            self.lbl_cpm.setText(t("metric_cpm_fmt", val=int(round(m.cpm))))
            self.lbl_wpm.setVisible(True)
            self.lbl_wpm.setText(t("metric_wpm_fmt", val=f"{m.wpm:.1f}"))
        else:
            self.lbl_cpm.setText(t("speed_locked_95_msg"))
            self.lbl_wpm.setVisible(False)

        self.lbl_err.setText(t("metric_err_rate_fmt", err=m.error_keystrokes, rate=f"{m.error_rate:.2f}"))
        sec = int(m.active_ms / 1000.0)
        if self.time_limit_sec:
            rem = max(0, self.time_limit_sec - sec)
            self.lbl_time.setText(t("metric_time_rem_fmt", mm=f"{rem // 60:02d}", ss=f"{rem % 60:02d}"))
        else:
            self.lbl_time.setText(f"{sec // 60:02d}:{sec % 60:02d}")

    def _finalize_session(self) -> None:
        if self._session_recorded or not self.engine:
            return
        self._session_recorded = True
        self._tick_timer.stop()

        metrics: SessionMetrics = self.engine.finish()
        prev_sessions = self.app_mgr.repo.list_sessions(self.app_mgr.profile_id, limit=500)
        prev_best_wpm = max((s["wpm"] for s in prev_sessions), default=0.0)

        _, unlocked = self.app_mgr.repo.record_completed_session(
            profile_id=self.app_mgr.profile_id,
            mode=self.session_mode,
            sub_mode=self.session_sub_mode,
            metrics=metrics,
            stage_no=self.stage_no,
            prompt_snapshot=self.engine.target_text,
        )

        t = self.app_mgr.i18n.t
        self.practiced_words_list.clear()
        is_aux_nonword = self.session_sub_mode.startswith(("numpad:", "special:", "precision:"))
        has_real_words = bool(self.current_lesson and not self.current_lesson.is_key_drill and self.current_lesson.words and not is_aux_nonword)
        self.word_manage_wrap.setVisible(has_real_words)
        self._missed_words = []
        if has_real_words and self.current_lesson:
            error_indices = {ev.index for ev in metrics.char_events if not ev.is_correct}
            outcomes: List[Tuple[str, bool]] = []
            pos = 0
            seen_ui: Set[str] = set()
            for w in self.current_lesson.words:
                w_err = any((pos + i) in error_indices for i in range(len(w)))
                outcomes.append((w, not w_err))
                clean_w = w.strip(".,!?;:\"'()[]{}")
                if clean_w and w_err and len(clean_w) >= 2:
                    self._missed_words.append(clean_w)
                if clean_w and clean_w not in seen_ui and len(clean_w) >= 2:
                    item = QListWidgetItem(f"{clean_w}{t('res_word_err_tag') if w_err else ''}")
                    item.setData(Qt.UserRole, clean_w)
                    self.practiced_words_list.addItem(item)
                    seen_ui.add(clean_w)
                pos += len(w) + 1
            self.app_mgr.repo.record_word_practice(self.app_mgr.profile_id, outcomes)
        self.btn_review_missed.setVisible(len(self._missed_words) > 0)

        graduated_stage = False
        passed_attempt = False
        req_acc = float(self.app_mgr.settings.get("graduation_accuracy", 98.0))
        req_wpm = float(self.app_mgr.settings.get("graduation_word_wpm", 20.0))
        if self.stage_no is not None:
            # Stages 1-10 prioritize pure high accuracy (no WPM pressure); Stages 11-14 include gentle WPM check
            passed_attempt = metrics.final_accuracy >= req_acc and (self.stage_no <= 10 or metrics.wpm >= req_wpm)
            st_res = self.app_mgr.repo.record_stage_attempt(
                self.app_mgr.profile_id,
                self.stage_no,
                self.activity_key or "drill",
                metrics.wpm,
                metrics.final_accuracy,
                passed_attempt,
            )
            self.app_mgr.repo.update_profile_progress(
                self.app_mgr.profile_id,
                current_stage=self.stage_no,
                last_lesson_key=f"stage_{self.stage_no}:{self.activity_key or 'drill'}",
            )
            graduated_stage = bool(st_res["graduated"])

        self.app_mgr.reload_profile()
        self.app_mgr.refresh_daily_diagnosis()

        self.keyboard_widget.set_state(
            char_stats_map=self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id),
            next_target_char=None,
        )
        self.gaze_widget.refresh_labels()

        is_record = metrics.wpm > prev_best_wpm and prev_best_wpm > 0
        if is_record:
            self.app_mgr.sound.play_sfx("record", bool(self.app_mgr.settings.get("sfx_record", True)))
        else:
            self.app_mgr.sound.play_sfx("correct", bool(self.app_mgr.settings.get("sfx_correct", True)))

        self._last_result_payload = {
            "metrics": metrics,
            "is_record": is_record,
            "graduated_stage": graduated_stage,
            "passed_attempt": passed_attempt,
            "req_acc": req_acc,
            "req_wpm": req_wpm,
            "unlocked": unlocked,
        }
        self._render_result_labels(self._last_result_payload)
        self.result_card.setVisible(True)
        anim_mode = str(self.app_mgr.settings.get("animation_mode", "full"))
        if bool(self.app_mgr.settings.get("animations", True)) and anim_mode == "full":
            eff = QGraphicsOpacityEffect(self.result_card)
            self.result_card.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", self.result_card)
            anim.setDuration(ANIM_RESULT_MS)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda: self.result_card.setGraphicsEffect(None))
            self._result_fade_anim = anim
            anim.start()
        self.setFocus()

    def _render_result_labels(self, payload: Dict) -> None:
        t = self.app_mgr.i18n.t
        m: SessionMetrics = payload["metrics"]
        extra = (t("res_new_record") if payload["is_record"] else "") + (t("res_stage_grad") if payload["graduated_stage"] else "")
        ach_names = [t(f"ach_{code}") for code in payload["unlocked"]]
        ach = t("res_new_ach_fmt", items=", ".join(ach_names)) if ach_names else ""
        self.res_summary_lbl.setText(
            t("res_summary_fmt", wpm=f"{m.wpm:.1f}", cpm=int(round(m.cpm)), acc1=f"{m.first_accuracy:.2f}", acc2=f"{m.final_accuracy:.2f}", extra=extra)
        )
        self.res_detail_lbl.setText(
            f"{t('res_detail_fmt', keys=m.total_keystrokes, err=m.error_keystrokes, corr=m.correction_count, sec=f'{m.active_ms / 1000.0:.1f}', ach=ach)}"
            f"   |   {t('res_consistency_fmt', val=f'{m.consistency_pct:.1f}')}"
        )
        if self.stage_no is not None:
            self.res_pass_lbl.setVisible(True)
            if payload.get("passed_attempt"):
                self.res_pass_lbl.setStyleSheet("color: #28CD41; font-weight: 600;")
                self.res_pass_lbl.setText(t("res_pass_ok_fmt", acc=f"{m.final_accuracy:.2f}", req_acc=f"{payload['req_acc']:.2f}"))
            else:
                gap = max(0.01, payload["req_acc"] - m.final_accuracy)
                self.res_pass_lbl.setStyleSheet("color: #FF9500; font-weight: 600;")
                self.res_pass_lbl.setText(
                    t("res_pass_need_fmt", acc=f"{m.final_accuracy:.2f}", req_acc=f"{payload['req_acc']:.2f}", gap=f"{gap:.2f}", req_wpm=f"{payload['req_wpm']:.0f}")
                )
        else:
            self.res_pass_lbl.setVisible(False)

    def _exclude_selected_word(self) -> None:
        t = self.app_mgr.i18n.t
        item = self.practiced_words_list.currentItem()
        if not item:
            QMessageBox.information(self, t("msg_info_title"), t("msg_select_word_first"))
            return
        word = item.data(Qt.UserRole)
        excl_set = self.app_mgr.repo.get_excluded_words_set(self.app_mgr.profile_id)
        if word in excl_set or tr_lower(word) in excl_set:
            self.app_mgr.repo.remove_excluded_word(self.app_mgr.profile_id, word)
            item.setText(word)
        else:
            self.app_mgr.repo.add_excluded_word(self.app_mgr.profile_id, word, "result_screen")
            item.setText(f"{word}{t('res_word_excl_tag')}")
            QMessageBox.information(self, t("msg_excluded_title"), t("msg_excluded_body", word=word))
        self.setFocus()

    def _fav_selected_word(self) -> None:
        t = self.app_mgr.i18n.t
        item = self.practiced_words_list.currentItem()
        if not item:
            QMessageBox.information(self, t("msg_info_title"), t("msg_select_word_first"))
            return
        word = item.data(Qt.UserRole)
        added = self.app_mgr.repo.toggle_favorite_word(self.app_mgr.profile_id, word)
        item.setText(f"{word}{t('res_word_fav_tag') if added else ''}")
        self.setFocus()
