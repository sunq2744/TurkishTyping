"""Responsive Main Window with Profile Switcher, Onboarding->Wizard Chain, Window Geometry Memory & RTL/LTR."""

from __future__ import annotations

from typing import Set

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent, QResizeEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.curriculum_engine import CurriculumStage, StageActivity
from core.lesson_generator import GeneratedLesson
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import KeyboardSetupWizardDialog, OnboardingDialog, ProfileManagerDialog
from ui.screens.analytics_screen import AnalyticsScreen
from ui.screens.free_and_test_screen import FreePracticeScreen, TypingTestScreen
from ui.screens.games_hub_screen import GamesHubScreen
from ui.screens.home_and_curriculum import CurriculumScreen, HomeScreen, ProverbsScreen
from ui.screens.profile_gate_screen import ProfileGateScreen
from ui.screens.typing_session_screen import TypingSessionScreen
from ui.screens.wordbook_and_settings import SettingsScreen, WordbookScreen
from ui.themes.theme_manager import ThemeManager


class MainWindow(QMainWindow):
    """Top-level responsive window for Turkish Typing Trainer (supports 1024x600 through 4K)."""

    def __init__(self, app_mgr: AppSessionManager, show_onboarding_if_new: bool = True) -> None:
        super().__init__()
        self.app_mgr = app_mgr
        self.setMinimumSize(800, 520)
        self._restore_saved_geometry()

        central = QWidget()
        self.setCentralWidget(central)
        main_row = QHBoxLayout(central)
        main_row.setContentsMargins(0, 0, 0, 0)
        main_row.setSpacing(0)

        # --- Apple macOS-style Borderless Sidebar Navigation ---
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setMinimumWidth(180)
        self.sidebar.setMaximumWidth(320)
        self.sidebar.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        sb_layout = QVBoxLayout(self.sidebar)
        sb_layout.setContentsMargins(12, 16, 12, 16)
        sb_layout.setSpacing(4)

        self.brand_lbl = QLabel("Turkish Q Trainer")
        self.brand_lbl.setWordWrap(True)
        self.brand_lbl.setStyleSheet("font-size: 15px; font-weight: 700; padding: 4px 8px 10px 8px;")
        sb_layout.addWidget(self.brand_lbl)

        self.nav_buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("home", "nav_home"),
            ("proverbs", "nav_proverbs"),
            ("curriculum", "nav_curriculum"),
            ("free", "nav_free"),
            ("games", "nav_games"),
            ("test", "nav_test"),
            ("analytics", "nav_analytics"),
            ("wordbook", "nav_wordbook"),
        ]
        for key, i18n_key in nav_items:
            btn = QPushButton()
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.setMinimumHeight(34)
            btn.clicked.connect(lambda _c=False, k=key: self.switch_screen(k))
            btn._i18n_key = i18n_key  # type: ignore[attr-defined]
            self.nav_buttons[key] = btn
            sb_layout.addWidget(btn)

        sb_layout.addStretch(1)

        # Prominent Quick Sound Mute / Unmute Toggle Button (always visible in sidebar!)
        self.btn_sound_toggle = QPushButton()
        self.btn_sound_toggle.setObjectName("NavBtn")
        self.btn_sound_toggle.setCheckable(True)
        self.btn_sound_toggle.setMinimumHeight(34)
        self.btn_sound_toggle.clicked.connect(self._toggle_global_sound)
        sb_layout.addWidget(self.btn_sound_toggle)

        # Clickable Local User Profile Switcher Button
        self.btn_profile_switch = QPushButton()
        self.btn_profile_switch.setObjectName("ProfileBtn")
        self.btn_profile_switch.setMinimumHeight(36)
        self.btn_profile_switch.clicked.connect(self.open_profile_manager)
        sb_layout.addWidget(self.btn_profile_switch)

        self.btn_settings = QPushButton()
        self.btn_settings.setObjectName("NavBtn")
        self.btn_settings.setCheckable(True)
        self.btn_settings.setMinimumHeight(34)
        self.btn_settings._i18n_key = "nav_settings"  # type: ignore[attr-defined]
        self.btn_settings.clicked.connect(lambda: self.switch_screen("settings"))
        self.nav_buttons["settings"] = self.btn_settings
        sb_layout.addWidget(self.btn_settings)

        # --- Stacked Screens ---
        self.stack = QStackedWidget()
        self.profile_gate_screen = ProfileGateScreen(app_mgr, self)
        self.home_screen = HomeScreen(app_mgr, self)
        self.proverbs_screen = ProverbsScreen(app_mgr, self)
        self.curriculum_screen = CurriculumScreen(app_mgr, self)
        self.free_screen = FreePracticeScreen(app_mgr, self)
        self.games_screen = GamesHubScreen(app_mgr, self)
        self.test_screen = TypingTestScreen(app_mgr, self)
        self.analytics_screen = AnalyticsScreen(app_mgr, self)
        self.wordbook_screen = WordbookScreen(app_mgr, self)
        self.settings_screen = SettingsScreen(app_mgr, self)
        self.session_screen = TypingSessionScreen(app_mgr, self)

        self._screen_map: dict[str, QWidget] = {
            "profile_gate": self.profile_gate_screen,
            "home": self.home_screen,
            "proverbs": self.proverbs_screen,
            "curriculum": self.curriculum_screen,
            "free": self.free_screen,
            "games": self.games_screen,
            "test": self.test_screen,
            "analytics": self.analytics_screen,
            "wordbook": self.wordbook_screen,
            "settings": self.settings_screen,
            "session": self.session_screen,
        }
        for w in self._screen_map.values():
            self.stack.addWidget(w)

        main_row.addWidget(self.sidebar)
        main_row.addWidget(self.stack, 1)

        self._return_screen_key: str = "home"
        self._wire_signals()
        self.app_mgr.i18n.on_language_changed(self._on_language_changed)

        self.apply_theme_and_locale()

        skip_gate = (
            not show_onboarding_if_new
            or self.app_mgr.repo.get_dataset_metadata("skip_profile_selector") == "1"
            or bool(self.app_mgr.settings.get("skip_profile_selector", False))
        )
        if skip_gate:
            self.switch_screen("home")
        else:
            self.switch_screen("profile_gate")

    def _restore_saved_geometry(self) -> None:
        geom = self.app_mgr.settings.get("window_geometry")
        if isinstance(geom, dict):
            w = max(800, int(geom.get("width", 1180)))
            h = max(520, int(geom.get("height", 760)))
            self.resize(w, h)
            if "x" in geom and "y" in geom:
                self.move(int(geom["x"]), int(geom["y"]))
            if geom.get("maximized"):
                self.setWindowState(Qt.WindowMaximized)
        else:
            self.resize(1180, 760)

    def _save_window_geometry(self) -> None:
        if not self.isFullScreen():
            geom = {
                "width": self.width(),
                "height": self.height(),
                "x": self.x(),
                "y": self.y(),
                "maximized": self.isMaximized(),
            }
            try:
                self.app_mgr.update_settings({"window_geometry": geom})
            except Exception:
                pass

    def resizeEvent(self, event: QResizeEvent) -> None:
        # Size sidebar from real translated label widths (+ padding/border) so no label is ever clipped
        bold = self.font(); bold.setBold(True); bold.setPointSizeF(bold.pointSizeF() + 0.5)
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(bold)
        max_lbl_px = max((fm.horizontalAdvance(b.text()) for b in self.nav_buttons.values()), default=150)
        self.sidebar.setFixedWidth(max(170, min(320, max_lbl_px + 66)))
        super().resizeEvent(event)

    def _wire_signals(self) -> None:
        self.profile_gate_screen.enterWorkspace.connect(lambda: self.switch_screen("home"))
        self.profile_gate_screen.preferencesChanged.connect(self.apply_theme_and_locale)

        self.home_screen.navigateTo.connect(self.switch_screen)
        self.home_screen.continueLastLesson.connect(self._resume_last_curriculum_lesson)
        self.home_screen.startWeakDiagnosisDrill.connect(self._launch_weak_diagnosis_drill)
        self.proverbs_screen.startProverbPack.connect(self.launch_proverb_pack)

        self.curriculum_screen.launchStageActivity.connect(self.launch_curriculum_activity)
        self.curriculum_screen.launchRecommendedGame.connect(self._launch_recommended_game)
        self.curriculum_screen.launchAuxiliaryDrill.connect(self.launch_auxiliary_drill)

        self.free_screen.startGeneratedSession.connect(self._launch_free_session)
        self.test_screen.startCertification.connect(self._launch_cert_session)

        self.analytics_screen.startKeyFocusPractice.connect(self.launch_focused_key_practice)
        self.analytics_screen.startFingerFocusPractice.connect(self.launch_finger_focus_practice)
        self.wordbook_screen.startWordSetPractice.connect(self._launch_wordbook_set)

        self.settings_screen.settingsUpdated.connect(self.apply_theme_and_locale)
        self.settings_screen.profileSwitched.connect(self.apply_theme_and_locale)

        self.session_screen.requestBack.connect(lambda: self.switch_screen(self._return_screen_key))
        self.session_screen.requestNextLesson.connect(lambda: self.switch_screen(self._return_screen_key))
        self.session_screen.requestAdvanceStageActivity.connect(self.launch_curriculum_activity)
        self.session_screen.soundStateChanged.connect(self._sync_sound_button)

    def _run_onboarding(self) -> None:
        self.switch_screen("profile_gate")

    def open_profile_manager(self) -> None:
        self.switch_screen("profile_gate")

    def apply_theme_and_locale(self) -> None:
        theme_code = self.app_mgr.settings.get("theme", "light")
        tokens = ThemeManager.get_tokens(theme_code)
        self.setStyleSheet(ThemeManager.build_stylesheet(tokens))

        # Apply RTL for Arabic on outer UI while keeping Turkish typing & keyboards strictly LTR!
        is_rtl = self.app_mgr.i18n.is_rtl()
        self.setLayoutDirection(Qt.RightToLeft if is_rtl else Qt.LeftToRight)
        self.session_screen.display_widget.setLayoutDirection(Qt.LeftToRight)
        self.session_screen.word_carousel.setLayoutDirection(Qt.LeftToRight)
        self.session_screen.gaze_widget.canvas.setLayoutDirection(Qt.LeftToRight)
        self.session_screen.keyboard_widget.setLayoutDirection(Qt.LeftToRight)
        self.session_screen.numpad_widget.setLayoutDirection(Qt.LeftToRight)
        self.curriculum_screen.stage_preview_kb.setLayoutDirection(Qt.LeftToRight)
        self.curriculum_screen.numpad_preview.setLayoutDirection(Qt.LeftToRight)
        self.curriculum_screen.special_preview_kb.setLayoutDirection(Qt.LeftToRight)
        self.settings_screen.preview_kb.setLayoutDirection(Qt.LeftToRight)
        self.analytics_screen.heatmap_kb.setLayoutDirection(Qt.LeftToRight)
        self.free_screen.picker_kb.setLayoutDirection(Qt.LeftToRight)
        self.games_screen.game_keyboard.setLayoutDirection(Qt.LeftToRight)

        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("app_title"))
        for btn in self.nav_buttons.values():
            btn.setText(t(getattr(btn, "_i18n_key", "")))
        self._sync_sound_button()
        self.btn_profile_switch.setText(f"👤 {self.app_mgr.active_profile['name']}")
        self.btn_profile_switch.setToolTip(t("profile_switch_tooltip"))

        # Retranslate EVERY initialized screen immediately without requiring restart!
        for scr in self._screen_map.values():
            if hasattr(scr, "retranslate_ui"):
                scr.retranslate_ui()
            elif hasattr(scr, "refresh"):
                scr.refresh()

        # Re-adjust sidebar width to fit newly translated navigation button labels
        bold = self.font(); bold.setBold(True); bold.setPointSizeF(bold.pointSizeF() + 0.5)
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(bold)
        max_lbl_px = max((fm.horizontalAdvance(b.text()) for b in self.nav_buttons.values()), default=150)
        self.sidebar.setFixedWidth(max(170, min(320, max_lbl_px + 66)))

    def _sync_sound_button(self) -> None:
        t = self.app_mgr.i18n.t
        muted = bool(self.app_mgr.settings.get("sound_muted", False))
        self.app_mgr.sound.muted = muted
        self.btn_sound_toggle.blockSignals(True)
        self.btn_sound_toggle.setChecked(not muted)
        self.btn_sound_toggle.setText(f"🔇 {t('sound_muted_lbl')}" if muted else f"🔊 {t('sound_on_lbl')}")
        self.btn_sound_toggle.blockSignals(False)

    def _toggle_global_sound(self) -> None:
        muted = not bool(self.app_mgr.settings.get("sound_muted", False))
        self.app_mgr.update_settings({"sound_muted": muted})
        self._sync_sound_button()
        if hasattr(self.session_screen, "sync_sound_button"):
            self.session_screen.sync_sound_button()
        if hasattr(self.games_screen, "sync_sound_button"):
            self.games_screen.sync_sound_button()

    def _on_language_changed(self, _lang: str) -> None:
        self.apply_theme_and_locale()

    def switch_screen(self, key: str) -> None:
        if key not in self._screen_map:
            return
        self.sidebar.setVisible(key != "profile_gate")
        for k, btn in self.nav_buttons.items():
            btn.setChecked(k == key)

        target = self._screen_map[key]
        if hasattr(target, "refresh"):
            target.refresh()
        self.stack.setCurrentWidget(target)
        target.setFocus()

    # ---------------- Launch Helpers ----------------
    def _resume_last_curriculum_lesson(self) -> None:
        prof = self.app_mgr.active_profile
        stage_no = int(prof.get("current_stage", 1))
        last_key = str(prof.get("last_lesson_key", ""))
        act_key = last_key.split(":", 1)[1] if ":" in last_key else ""
        stage = self.app_mgr.curriculum.get_stage(stage_no)
        valid_keys = {a.key for a in stage.activities}
        if act_key not in valid_keys:
            act_key = stage.activities[0].key
        self.launch_curriculum_activity(stage_no, act_key)

    def launch_curriculum_activity(self, stage_no: int, activity_key: str) -> None:
        t = self.app_mgr.i18n.t
        stage: CurriculumStage = self.app_mgr.curriculum.get_stage(stage_no)
        act: StageActivity = next((a for a in stage.activities if a.key == activity_key), stage.activities[0])

        if act.kind == "game" and act.recommended_game:
            self._launch_recommended_game(act.recommended_game, act.scope, act.length_filter)
            return

        def make_lesson() -> GeneratedLesson:
            cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
            weights = self.app_mgr.settings.get("adaptive_weights")
            drill_cnt = int(self.app_mgr.settings.get("drill_char_count", 60))
            word_cnt = int(self.app_mgr.settings.get("lesson_word_count", 18))
            pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
            is_word_stage = stage.stage_no in (2, 4, 6, 8, 9)

            if act.kind == "center_triplets":
                return self.app_mgr.lesson_gen.generate_center_reach_triplets(item_count=drill_cnt)
            if act.kind in ("key_drill", "adjacent", "alternating", "combo", "shift_upper"):
                return self.app_mgr.lesson_gen.generate_key_drill(
                    scope=act.scope,
                    drill_style=act.kind,
                    char_stats_map=cmap,
                    adaptive_weights=weights,
                    recent_error_chars=self.app_mgr.recent_error_chars,
                    item_count=drill_cnt,
                )
            if act.kind == "weak_review":
                if is_word_stage:
                    # Inside Word Stages (2, 4, 6), weak_review MUST generate real Turkish words prioritizing weak chars!
                    w_scope = "home_bottom" if (stage.stage_no == 6 and act.scope == "bottom") else act.scope
                    return self.app_mgr.lesson_gen.generate_word_lesson(
                        words_pool=pool,
                        scope=w_scope,
                        length_filter="mixed",
                        bottom_min_ratio=float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)),
                        char_stats_map=cmap,
                        adaptive_weights={"weak": 85, "normal": 10, "strong": 5},
                        recent_error_chars=self.app_mgr.recent_error_chars,
                        word_count=word_cnt,
                    )
                return self.app_mgr.lesson_gen.generate_key_drill(
                    scope=act.scope,
                    drill_style="key_drill",
                    char_stats_map=cmap,
                    adaptive_weights={"weak": 80, "normal": 15, "strong": 5},
                    recent_error_chars=self.app_mgr.recent_error_chars,
                    item_count=drill_cnt,
                )
            if act.kind == "words" or (act.kind == "test" and is_word_stage):
                return self.app_mgr.lesson_gen.generate_word_lesson(
                    words_pool=pool,
                    scope=act.scope,
                    length_filter=act.length_filter,
                    bottom_min_ratio=float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)),
                    char_stats_map=cmap,
                    adaptive_weights=weights,
                    recent_error_chars=self.app_mgr.recent_error_chars,
                    word_count=word_cnt,
                )
            if act.kind in ("sentences_short", "sentences_long", "paragraphs") or stage.stage_no in (11, 12):
                lt = "short" if stage.stage_no == 11 else ("paragraph" if act.kind == "paragraphs" else "long")
                sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id)
                return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type=lt)
            if act.kind.startswith("cert_"):
                c_sec = {"cert_1m": 60, "cert_3m": 180, "cert_5m": 300}.get(act.kind, 60)
                sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id)
                return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type="paragraph", count=max(4, (c_sec // 60) * 4))

            return self.app_mgr.lesson_gen.generate_key_drill(scope=act.scope, drill_style="key_drill", char_stats_map=cmap, item_count=drill_cnt)

        lesson = make_lesson()
        if not lesson.ok:
            QMessageBox.warning(self, t("msg_info_title"), t("insuff_banner_fmt", count=lesson.available_count))
            return

        t_limit = {"cert_1m": 60, "cert_3m": 180, "cert_5m": 300}.get(act.kind)
        blind_lvl = self.app_mgr.curriculum.resolve_effective_blind_level(stage, self.app_mgr.settings)
        t_mode = self.app_mgr.curriculum.resolve_effective_typing_mode(stage, self.app_mgr.settings)

        self._return_screen_key = "curriculum"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=f"{t(stage.title_i18n)}  —  {t(act.title_i18n)}",
            lesson=lesson,
            mode="curriculum",
            sub_mode=act.key,
            typing_mode=t_mode,
            time_limit_sec=t_limit,
            stage_no=stage.stage_no,
            activity_key=act.key,
            blind_level=blind_lvl,
            next_generator_cb=make_lesson,
        )

    def _launch_recommended_game(self, game_type: str, scope: str, length_filter: str) -> None:
        self.switch_screen("games")
        self.games_screen.preset_and_start(game_type, scope, length_filter)

    def launch_proverb_pack(self, pack_name: str) -> None:
        """Launch curated Turkish Proverbs, Quotes, or Daily Conversation copy-typing from Home."""
        t = self.app_mgr.i18n.t
        title_key = {"proverbs": "prov_pack_proverbs", "quotes": "prov_pack_quotes", "daily": "prov_pack_daily"}.get(
            pack_name, "prov_pack_proverbs"
        )
        # Ensure sentence translation is visible if currently off so learner enjoys Turkish meanings!
        if self.app_mgr.settings.get("sentence_translation", "off") == "off":
            default_tr = "ko" if self.app_mgr.i18n.current_lang == "ko" else "en"
            self.app_mgr.update_settings({"sentence_translation": default_tr})

        def make_lesson() -> GeneratedLesson:
            return self.app_mgr.lesson_gen.generate_proverbs_lesson(pack_name=pack_name, count=3)

        lesson = make_lesson()
        self._return_screen_key = "proverbs"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=f"{t('home_proverbs_title')} — {t(title_key)}",
            lesson=lesson,
            mode="free",
            sub_mode=f"proverbs:{pack_name}",
            typing_mode="accuracy_first",
            next_generator_cb=make_lesson,
        )

    def launch_auxiliary_drill(self, category: str, sub_kind: str, title: str) -> None:
        """Launch standalone Numpad, Special Characters, Keybr Unlock, Klavaro Bigram, or Precision drills."""
        def make_lesson() -> GeneratedLesson:
            cnt = int(self.app_mgr.settings.get("drill_char_count", 60))
            word_cnt = int(self.app_mgr.settings.get("lesson_word_count", 18))
            if category == "numpad":
                return self.app_mgr.lesson_gen.generate_numpad_drill(sub_kind=sub_kind, item_count=cnt)
            if category == "special":
                return self.app_mgr.lesson_gen.generate_special_chars_drill(sub_kind=sub_kind, item_count=cnt)
            if sub_kind == "keybr_unlock":
                pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
                cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
                lesson_k, _focus, _unlocked = self.app_mgr.lesson_gen.generate_keybr_unlock_lesson(
                    pool, cmap, word_count=word_cnt
                )
                return lesson_k
            if sub_kind == "klavaro_bigram":
                pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
                confs = self.app_mgr.repo.get_confusion_pairs(self.app_mgr.profile_id, limit=8)
                bigrams = [f"{c['expected_char']}{c['typed_char']}" for c in confs if len(c["expected_char"]) == 1 and len(c["typed_char"]) == 1]
                return self.app_mgr.lesson_gen.generate_slow_bigram_drill(pool, slow_bigrams=bigrams, word_count=word_cnt)
            return self.app_mgr.lesson_gen.generate_precision_drill(sub_kind=sub_kind, item_count=cnt)

        lesson = make_lesson()
        if not lesson.ok:
            return
        eff_title = title
        if sub_kind == "keybr_unlock":
            cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
            unlocked, focus = self.app_mgr.lesson_gen.resolve_keybr_unlock_state(cmap)
            eff_title = f"{title} ({len(unlocked)}/29 · [{focus.upper()}])"
        self._return_screen_key = "curriculum"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=eff_title,
            lesson=lesson,
            mode="curriculum_aux",
            sub_mode=f"{category}:{sub_kind}",
            typing_mode="accuracy_first",
            next_generator_cb=make_lesson,
        )

    def _launch_free_session(self, title: str, lesson: GeneratedLesson, sub_mode: str, typing_mode: str, t_limit: object) -> None:
        self._return_screen_key = "free"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=title,
            lesson=lesson,
            mode="free",
            sub_mode=sub_mode,
            typing_mode=typing_mode,
            time_limit_sec=(int(t_limit) if t_limit else None),
            next_generator_cb=self.free_screen._build_lesson,
        )

    def _launch_cert_session(self, title: str, lesson: GeneratedLesson, duration_sec: int) -> None:
        self._return_screen_key = "test"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=title,
            lesson=lesson,
            mode="test",
            sub_mode=f"cert_{duration_sec}s",
            typing_mode="speed_first",
            time_limit_sec=duration_sec,
        )

    def launch_focused_key_practice(self, target_char: str) -> None:
        t = self.app_mgr.i18n.t
        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        matching_words = [w for w in pool if target_char.lower() in w["word"].lower() or target_char in w["word"]]
        if len(matching_words) >= 3:
            lesson = self.app_mgr.lesson_gen.generate_word_lesson(
                words_pool=matching_words, scope="full", word_count=16, min_required_unique=1
            )
        else:
            neighbors = {target_char, "a", "s", "d", "f", "j", "k", "l"}
            lesson = self.app_mgr.lesson_gen.generate_key_drill(scope="custom", custom_chars=neighbors)

        self._return_screen_key = "analytics"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=f"{t('focus_this_key')} — [{target_char}]",
            lesson=lesson,
            mode="free",
            sub_mode=f"focus_key:{target_char}",
            typing_mode="accuracy_first",
        )

    def launch_finger_focus_practice(self, finger_code: str) -> None:
        """Launch targeted key-position strengthening drill for a specific finger from Analytics."""
        t = self.app_mgr.i18n.t
        cnt = int(self.app_mgr.settings.get("drill_char_count", 60))
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        scope = f"finger:{finger_code}"

        def make_lesson() -> GeneratedLesson:
            return self.app_mgr.lesson_gen.generate_key_drill(
                scope=scope,
                drill_style="key_drill",
                char_stats_map=cmap,
                item_count=cnt,
            )

        lesson = make_lesson()
        self._return_screen_key = "analytics"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=f"{t('an_finger_drill_prefix')} — {t(f'finger_{finger_code}')}",
            lesson=lesson,
            mode="free",
            sub_mode=f"focus_finger:{finger_code}",
            typing_mode="accuracy_first",
            next_generator_cb=make_lesson,
        )

    def _launch_weak_diagnosis_drill(self) -> None:
        t = self.app_mgr.i18n.t
        diag = self.app_mgr.refresh_daily_diagnosis()
        weak_keys = set(diag.get("weakest_keys") or [])
        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        if weak_keys:
            lesson = self.app_mgr.lesson_gen.generate_word_lesson(
                words_pool=pool,
                scope="weak_focus",
                char_stats_map=self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id),
            )
        else:
            lesson = self.app_mgr.lesson_gen.generate_key_drill(scope="home", drill_style="key_drill")

        self._return_screen_key = "home"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=t("btn_weak_drill"),
            lesson=lesson,
            mode="free",
            sub_mode="daily_weak_drill",
            typing_mode="accuracy_first",
        )

    def _launch_wordbook_set(self, title: str, words_set: Set[str]) -> None:
        t = self.app_mgr.i18n.t
        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        lesson = self.app_mgr.lesson_gen.generate_word_lesson(
            words_pool=pool, scope="full", only_words_set=words_set, word_count=18, min_required_unique=1
        )
        if not lesson.ok:
            QMessageBox.warning(self, t("msg_info_title"), t("insuff_banner_fmt", count=lesson.available_count))
            return
        self._return_screen_key = "wordbook"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=title,
            lesson=lesson,
            mode="free",
            sub_mode="wordbook_set",
            typing_mode="accuracy_first",
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
            return
        cur_w = self.stack.currentWidget()
        in_live_typing = cur_w in (self.session_screen, self.games_screen, self.profile_gate_screen)
        mods = event.modifiers()
        # Global Alt+1..8 / Ctrl+1..8 navigation shortcuts (when not inside active typing/game)
        if not in_live_typing and (mods & (Qt.AltModifier | Qt.ControlModifier)):
            num_map = {
                Qt.Key_1: "home",
                Qt.Key_2: "curriculum",
                Qt.Key_3: "free",
                Qt.Key_4: "games",
                Qt.Key_5: "test",
                Qt.Key_6: "analytics",
                Qt.Key_7: "wordbook",
                Qt.Key_8: "settings",
            }
            if event.key() in num_map:
                self.switch_screen(num_map[event.key()])
                return
        # Esc returns cleanly to Home from any secondary screen
        if not in_live_typing and cur_w is not self.home_screen and event.key() == Qt.Key_Escape:
            self.switch_screen("home")
            return
        super().keyPressEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.ActivationChange and not self.isActiveWindow():
            if self.stack.currentWidget() is self.session_screen:
                self.session_screen.on_window_deactivated()
            elif self.stack.currentWidget() is self.games_screen:
                self.games_screen.on_window_deactivated()
        super().changeEvent(event)

    def closeEvent(self, event) -> None:
        self._save_window_geometry()
        self.app_mgr.shutdown()
        super().closeEvent(event)

