"""Main Window wiring navigation, RTL/LTR layout handling, F11 Fullscreen, Focus-out auto-pause, and Curriculum."""

from __future__ import annotations

from typing import Optional, Set

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.curriculum_engine import CurriculumStage, StageActivity
from core.lesson_generator import GeneratedLesson
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import OnboardingDialog
from ui.screens.analytics_screen import AnalyticsScreen
from ui.screens.free_and_test_screen import FreePracticeScreen, TypingTestScreen
from ui.screens.games_hub_screen import GamesHubScreen
from ui.screens.home_and_curriculum import CurriculumScreen, HomeScreen
from ui.screens.typing_session_screen import TypingSessionScreen
from ui.screens.wordbook_and_settings import SettingsScreen, WordbookScreen
from ui.themes.theme_manager import ThemeManager


class MainWindow(QMainWindow):
    """Top-level window for Turkish Typing Trainer."""

    def __init__(self, app_mgr: AppSessionManager, show_onboarding_if_new: bool = True) -> None:
        super().__init__()
        self.app_mgr = app_mgr
        self.resize(1180, 760)
        self.setMinimumSize(860, 580)

        central = QWidget()
        self.setCentralWidget(central)
        main_row = QHBoxLayout(central)
        main_row.setContentsMargins(0, 0, 0, 0)
        main_row.setSpacing(0)

        # --- Clean Slim Sidebar Navigation ---
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Card")
        self.sidebar.setFixedWidth(225)
        sb_layout = QVBoxLayout(self.sidebar)
        sb_layout.setContentsMargins(12, 16, 12, 16)
        sb_layout.setSpacing(6)

        self.brand_lbl = QLabel("Turkish Q Trainer")
        self.brand_lbl.setStyleSheet("font-size: 16px; font-weight: bold; padding: 4px 6px;")
        sb_layout.addWidget(self.brand_lbl)

        self.nav_buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("home", "nav_home"),
            ("curriculum", "nav_curriculum"),
            ("free", "nav_free"),
            ("games", "nav_games"),
            ("test", "nav_test"),
            ("analytics", "nav_analytics"),
            ("wordbook", "nav_wordbook"),
        ]
        for key, i18n_key in nav_items:
            btn = QPushButton()
            btn.setCheckable(True)
            btn.setMinimumHeight(36)
            btn.setStyleSheet("text-align: left; padding-left: 12px;")
            btn.clicked.connect(lambda _c=False, k=key: self.switch_screen(k))
            btn._i18n_key = i18n_key  # type: ignore[attr-defined]
            self.nav_buttons[key] = btn
            sb_layout.addWidget(btn)

        sb_layout.addStretch(1)

        self.profile_chip_lbl = QLabel()
        self.profile_chip_lbl.setStyleSheet("font-size: 12px; padding: 4px 6px;")
        sb_layout.addWidget(self.profile_chip_lbl)

        self.btn_settings = QPushButton()
        self.btn_settings.setCheckable(True)
        self.btn_settings._i18n_key = "nav_settings"  # type: ignore[attr-defined]
        self.btn_settings.clicked.connect(lambda: self.switch_screen("settings"))
        self.nav_buttons["settings"] = self.btn_settings
        sb_layout.addWidget(self.btn_settings)

        # --- Stacked Screens ---
        self.stack = QStackedWidget()
        self.home_screen = HomeScreen(app_mgr, self)
        self.curriculum_screen = CurriculumScreen(app_mgr, self)
        self.free_screen = FreePracticeScreen(app_mgr, self)
        self.games_screen = GamesHubScreen(app_mgr, self)
        self.test_screen = TypingTestScreen(app_mgr, self)
        self.analytics_screen = AnalyticsScreen(app_mgr, self)
        self.wordbook_screen = WordbookScreen(app_mgr, self)
        self.settings_screen = SettingsScreen(app_mgr, self)
        self.session_screen = TypingSessionScreen(app_mgr, self)

        self._screen_map: dict[str, QWidget] = {
            "home": self.home_screen,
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
        self.switch_screen("home")

        if show_onboarding_if_new and not bool(self.app_mgr.active_profile.get("onboarding_done", 0)):
            self._run_onboarding()

    def _wire_signals(self) -> None:
        self.home_screen.navigateTo.connect(self.switch_screen)
        self.home_screen.continueLastLesson.connect(self._resume_last_curriculum_lesson)
        self.home_screen.startWeakDiagnosisDrill.connect(self._launch_weak_diagnosis_drill)

        self.curriculum_screen.launchStageActivity.connect(self.launch_curriculum_activity)
        self.curriculum_screen.launchRecommendedGame.connect(self._launch_recommended_game)

        self.free_screen.startGeneratedSession.connect(self._launch_free_session)
        self.test_screen.startCertification.connect(self._launch_cert_session)

        self.analytics_screen.startKeyFocusPractice.connect(self.launch_focused_key_practice)
        self.wordbook_screen.startWordSetPractice.connect(self._launch_wordbook_set)

        self.settings_screen.settingsUpdated.connect(self.apply_theme_and_locale)
        self.settings_screen.profileSwitched.connect(self.apply_theme_and_locale)

        self.session_screen.requestBack.connect(lambda: self.switch_screen(self._return_screen_key))
        self.session_screen.requestNextLesson.connect(lambda: self.switch_screen(self._return_screen_key))

    def _run_onboarding(self) -> None:
        dlg = OnboardingDialog(self.app_mgr, self)
        if dlg.exec():
            self.apply_theme_and_locale()
            if dlg.selected_action == "beginner":
                self.launch_curriculum_activity(1, "s1_intro")
            elif dlg.selected_action == "diagnosis":
                self._launch_skill_diagnosis()
            elif dlg.selected_action == "free":
                self.switch_screen("free")

    def apply_theme_and_locale(self) -> None:
        theme_code = self.app_mgr.settings.get("theme", "light")
        tokens = ThemeManager.get_tokens(theme_code)
        self.setStyleSheet(ThemeManager.build_stylesheet(tokens))

        # Apply RTL for Arabic on outer UI while TypingDisplayWidget & KeyboardWidget strictly stay LTR!
        is_rtl = self.app_mgr.i18n.is_rtl()
        self.setLayoutDirection(Qt.RightToLeft if is_rtl else Qt.LeftToRight)
        self.session_screen.display_widget.setLayoutDirection(Qt.LeftToRight)
        self.session_screen.keyboard_widget.setLayoutDirection(Qt.LeftToRight)
        self.analytics_screen.heatmap_kb.setLayoutDirection(Qt.LeftToRight)
        self.free_screen.picker_kb.setLayoutDirection(Qt.LeftToRight)

        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("app_title"))
        for btn in self.nav_buttons.values():
            btn.setText(t(getattr(btn, "_i18n_key", "")))
        self.profile_chip_lbl.setText(f"👤 {self.app_mgr.active_profile['name']}")

        self.home_screen.refresh()
        self.curriculum_screen.refresh()
        self.free_screen.refresh()
        self.games_screen.refresh()
        self.test_screen.refresh()
        self.analytics_screen.refresh()
        self.wordbook_screen.refresh()

    def _on_language_changed(self, _lang: str) -> None:
        self.apply_theme_and_locale()

    def switch_screen(self, key: str) -> None:
        if key not in self._screen_map:
            return
        for k, btn in self.nav_buttons.items():
            btn.setChecked(k == key)

        target = self._screen_map[key]
        if hasattr(target, "refresh"):
            target.refresh()
        self.stack.setCurrentWidget(target)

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
        stage: CurriculumStage = self.app_mgr.curriculum.get_stage(stage_no)
        act: StageActivity = next((a for a in stage.activities if a.key == activity_key), stage.activities[0])

        def make_lesson() -> GeneratedLesson:
            cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
            weights = self.app_mgr.settings.get("adaptive_weights")
            pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)

            if stage.stage_no == 1:
                return self.app_mgr.lesson_gen.generate_key_drill(
                    scope="custom",
                    drill_style=("single" if act.kind == "single" else act.kind if act.kind != "test" else "random"),
                    custom_chars={"f", "j", "d", "k", "s", "l", "a", "ş"},
                    char_stats_map=cmap,
                )
            if act.kind in ("single", "adjacent", "alternating", "random", "shift_upper"):
                return self.app_mgr.lesson_gen.generate_key_drill(
                    scope=act.scope,
                    drill_style=act.kind,
                    char_stats_map=cmap,
                    adaptive_weights=weights,
                    recent_error_chars=self.app_mgr.recent_error_chars,
                )
            if act.kind == "weak_review":
                return self.app_mgr.lesson_gen.generate_key_drill(
                    scope=act.scope,
                    drill_style="random",
                    char_stats_map=cmap,
                    adaptive_weights={"weak": 80, "normal": 15, "strong": 5},
                    recent_error_chars=self.app_mgr.recent_error_chars,
                )
            if act.kind in ("words", "test") and stage.stage_no in (3, 5, 6, 8, 9, 10):
                return self.app_mgr.lesson_gen.generate_word_lesson(
                    words_pool=pool,
                    scope=act.scope,
                    length_filter=act.length_filter,
                    bottom_min_ratio=float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)),
                    char_stats_map=cmap,
                    adaptive_weights=weights,
                    recent_error_chars=self.app_mgr.recent_error_chars,
                )
            if act.kind in ("sentences_short", "sentences_long", "paragraphs") or stage.stage_no in (12, 13):
                lt = "short" if stage.stage_no == 12 else ("paragraph" if act.kind == "paragraphs" else "long")
                sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id)
                return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type=lt)
            if act.kind.startswith("cert_"):
                sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id)
                return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type="paragraph", count=3)

            return self.app_mgr.lesson_gen.generate_key_drill(scope=act.scope, drill_style="random", char_stats_map=cmap)

        lesson = make_lesson()
        if not lesson.ok:
            QMessageBox.warning(self, "출제 안내", lesson.insufficient_reason)
            return

        t_limit = {"cert_1m": 60, "cert_3m": 180, "cert_5m": 300}.get(act.kind)
        blind_lvl = self.app_mgr.curriculum.resolve_effective_blind_level(stage, self.app_mgr.settings)
        t_mode = self.app_mgr.curriculum.resolve_effective_typing_mode(stage, self.app_mgr.settings)

        self._return_screen_key = "curriculum"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title=f"{stage.title_ko}  —  {act.title_ko}",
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
        """Directly launched from Analytics KeyDetailDialog ('이 키 집중 연습 바로 시작')."""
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
            title=f"집중 보충 연습 — 키 [{target_char}]",
            lesson=lesson,
            mode="free",
            sub_mode=f"focus_key:{target_char}",
            typing_mode="accuracy_first",
        )

    def _launch_weak_diagnosis_drill(self) -> None:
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
            lesson = self.app_mgr.lesson_gen.generate_word_lesson(words_pool=pool, scope="home", length_filter="short")

        self._return_screen_key = "home"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title="취약 자리 자동 맞춤 연습",
            lesson=lesson,
            mode="free",
            sub_mode="daily_weak_drill",
            typing_mode="accuracy_first",
        )

    def _launch_skill_diagnosis(self) -> None:
        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        lesson = self.app_mgr.lesson_gen.generate_word_lesson(words_pool=pool, scope="full", word_count=20)
        self._return_screen_key = "home"
        self.stack.setCurrentWidget(self.session_screen)
        self.session_screen.start_session(
            title="실력 진단 테스트 (고빈도 터키어 단어 20선)",
            lesson=lesson,
            mode="test",
            sub_mode="initial_diagnosis",
            typing_mode="speed_first",
        )

    def _launch_wordbook_set(self, title: str, words_set: Set[str]) -> None:
        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        lesson = self.app_mgr.lesson_gen.generate_word_lesson(
            words_pool=pool, scope="full", only_words_set=words_set, word_count=18, min_required_unique=1
        )
        if not lesson.ok:
            QMessageBox.warning(self, "단어장 안내", lesson.insufficient_reason)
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

    # ---------------- Global Window Shortcuts & Auto-Pause ----------------
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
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
        self.app_mgr.shutdown()
        super().closeEvent(event)
