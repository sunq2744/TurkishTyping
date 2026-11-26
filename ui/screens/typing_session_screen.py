"""Active typing session screen shared by Guided Course, Free Practice, Focused Key, and Typing Test."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.lesson_generator import GeneratedLesson
from core.session_manager import AppSessionManager
from core.turkish_text import tr_lower
from core.typing_engine import SessionMetrics, TypingEngine
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.typing_display import TypingDisplayWidget


class TypingSessionScreen(QWidget):
    """
    Executes any typing lesson or timed certification test:
    - Captures keystrokes ONLY while active and focused (no global keylogging).
    - Provides 1-click Word Meaning toggle (Off / EN / KO / EN+KO) without touching scoring.
    - Provides live Blind Level & Color Mode switching mid-session.
    - Displays post-session summary with immediate Word Exclusion & Favorite buttons.
    """

    requestBack = Signal()
    requestNextLesson = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)

        self.engine: Optional[TypingEngine] = None
        self.current_lesson: Optional[GeneratedLesson] = None
        self.session_mode: str = "curriculum"
        self.session_sub_mode: str = ""
        self.stage_no: Optional[int] = None
        self.activity_key: Optional[str] = None
        self.time_limit_sec: Optional[int] = None
        self._next_generator_cb: Optional[Callable[[], GeneratedLesson]] = None
        self._session_recorded: bool = False

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        # --- Top Metrics & One-Click Meaning / Blind Bar ---
        top_bar = QFrame()
        top_bar.setObjectName("Card")
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(12, 8, 12, 8)
        tb_layout.setSpacing(12)

        self.btn_back = QPushButton("← 뒤로")
        self.btn_back.setFocusPolicy(Qt.NoFocus)
        self.btn_back.clicked.connect(self._on_back)

        self.title_lbl = QLabel("연습 세션")
        self.title_lbl.setStyleSheet("font-weight: bold; font-size: 14px;")

        self.lbl_wpm = QLabel("WPM: 0.0")
        self.lbl_cpm = QLabel("CPM: 0")
        self.lbl_acc = QLabel("정확도: 100%")
        self.lbl_err = QLabel("오타: 0")
        self.lbl_time = QLabel("00:00")
        for m_lbl in (self.lbl_wpm, self.lbl_cpm, self.lbl_acc, self.lbl_err, self.lbl_time):
            m_lbl.setStyleSheet("font-weight: 600;")

        # One-click Word Meaning Toggle [끔 | EN | KO | EN+KO]
        self.meaning_lbl = QLabel("단어 뜻:")
        self.meaning_group = QButtonGroup(self)
        self.meaning_group.setExclusive(True)
        self.meaning_btns: Dict[str, QPushButton] = {}
        for code, txt in (("off", "끔"), ("en", "EN"), ("ko", "KO"), ("en_ko", "EN+KO")):
            b = QPushButton(txt)
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setFixedHeight(28)
            b.clicked.connect(lambda _checked, c=code: self._set_meaning_mode(c))
            self.meaning_btns[code] = b
            self.meaning_group.addButton(b)

        # Live Blind Mode combo
        self.blind_combo = QComboBox()
        self.blind_combo.setFocusPolicy(Qt.NoFocus)
        self.blind_combo.addItem("키보드: 전체 표시", 1)
        self.blind_combo.addItem("키보드: 다음 키만", 2)
        self.blind_combo.addItem("키보드: 무각인 윤곽", 3)
        self.blind_combo.addItem("키보드: 숨김", 4)
        self.blind_combo.currentIndexChanged.connect(self._on_blind_changed)

        self.btn_pause = QPushButton("일시정지 (Esc)")
        self.btn_pause.setFocusPolicy(Qt.NoFocus)
        self.btn_pause.clicked.connect(self.toggle_pause)

        tb_layout.addWidget(self.btn_back)
        tb_layout.addWidget(self.title_lbl)
        tb_layout.addStretch(1)
        tb_layout.addWidget(self.lbl_wpm)
        tb_layout.addWidget(self.lbl_cpm)
        tb_layout.addWidget(self.lbl_acc)
        tb_layout.addWidget(self.lbl_err)
        tb_layout.addWidget(self.lbl_time)
        tb_layout.addSpacing(8)
        tb_layout.addWidget(self.meaning_lbl)
        for b in self.meaning_btns.values():
            tb_layout.addWidget(b)
        tb_layout.addWidget(self.blind_combo)
        tb_layout.addWidget(self.btn_pause)
        root.addWidget(top_bar)

        # --- Warning / Pause Banner ---
        self.banner_lbl = QLabel("")
        self.banner_lbl.setVisible(False)
        self.banner_lbl.setAlignment(Qt.AlignCenter)
        self.banner_lbl.setStyleSheet(
            "background-color: #FEF3C7; color: #92400E; padding: 6px 12px; border-radius: 6px; font-weight: bold;"
        )
        root.addWidget(self.banner_lbl)

        # --- Typing Display & Virtual Keyboard ---
        self.display_widget = TypingDisplayWidget(self)
        self.keyboard_widget = KeyboardWidget(self.app_mgr.kb_engine, self)

        root.addWidget(self.display_widget, 1)
        root.addWidget(self.keyboard_widget, 0)

        # --- Post-Session Result Card (with Immediate Word Exclusion!) ---
        self.result_card = QFrame()
        self.result_card.setObjectName("Card")
        self.result_card.setVisible(False)
        res_layout = QVBoxLayout(self.result_card)
        res_layout.setContentsMargins(16, 12, 16, 12)
        res_layout.setSpacing(8)

        self.res_summary_lbl = QLabel("")
        self.res_summary_lbl.setStyleSheet("font-size: 15px; font-weight: bold;")
        self.res_detail_lbl = QLabel("")
        self.res_detail_lbl.setWordWrap(True)

        word_ctrl_row = QHBoxLayout()
        self.practiced_words_list = QListWidget()
        self.practiced_words_list.setMaximumHeight(74)
        self.practiced_words_list.setFlow(QListWidget.LeftToRight)
        self.practiced_words_list.setWrapping(True)

        self.btn_exclude_sel = QPushButton("선택 단어 즉시 제외")
        self.btn_exclude_sel.setFocusPolicy(Qt.NoFocus)
        self.btn_exclude_sel.clicked.connect(self._exclude_selected_word)

        self.btn_fav_sel = QPushButton("즐겨찾기 토글")
        self.btn_fav_sel.setFocusPolicy(Qt.NoFocus)
        self.btn_fav_sel.clicked.connect(self._fav_selected_word)

        word_ctrl_row.addWidget(QLabel("출제 단어 관리:"))
        word_ctrl_row.addWidget(self.practiced_words_list, 1)
        word_ctrl_row.addWidget(self.btn_fav_sel)
        word_ctrl_row.addWidget(self.btn_exclude_sel)

        action_row = QHBoxLayout()
        self.btn_retry = QPushButton("동일 문제 다시 도전")
        self.btn_retry.setFocusPolicy(Qt.NoFocus)
        self.btn_retry.clicked.connect(self.retry_same_lesson)

        self.btn_next = QPushButton("다음 연습 계속하기")
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.setFocusPolicy(Qt.NoFocus)
        self.btn_next.clicked.connect(self._start_next_lesson)

        action_row.addStretch(1)
        action_row.addWidget(self.btn_retry)
        action_row.addWidget(self.btn_next)

        res_layout.addWidget(self.res_summary_lbl)
        res_layout.addWidget(self.res_detail_lbl)
        res_layout.addLayout(word_ctrl_row)
        res_layout.addLayout(action_row)
        root.addWidget(self.result_card)

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(120)
        self._tick_timer.timeout.connect(self._on_tick)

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
        self.title_lbl.setText(title)
        self.current_lesson = lesson
        self.session_mode = mode
        self.session_sub_mode = sub_mode
        self.stage_no = stage_no
        self.activity_key = activity_key
        self.time_limit_sec = time_limit_sec
        self._next_generator_cb = next_generator_cb
        self._session_recorded = False

        s = self.app_mgr.settings
        eff_typing_mode = typing_mode
        if eff_typing_mode == "auto":
            eff_typing_mode = "accuracy_first" if mode == "curriculum" and (stage_no or 1) <= 9 else "speed_first"

        self.engine = TypingEngine(
            target_text=lesson.target_text,
            mode=eff_typing_mode,
            time_limit_sec=time_limit_sec,
        )

        # Lookup verified meanings ONLY for display (never passed into TypingEngine)
        meanings_map = self.app_mgr.repo.lookup_word_meanings(self.app_mgr.profile_id, lesson.words)
        self.display_widget.bind_engine(self.engine, meanings_map, lesson.sentence_meanings)
        self._sync_visual_preferences(blind_override=blind_level)

        self.result_card.setVisible(False)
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

        eff_blind = blind_override if blind_override is not None else int(s.get("blind_level", 1))
        self.blind_combo.blockSignals(True)
        self.blind_combo.setCurrentIndex(max(0, min(3, eff_blind - 1)))
        self.blind_combo.blockSignals(False)

        self.display_widget.apply_preferences(
            theme_code=s.get("theme", "light"),
            meaning_mode=m_mode,
            meaning_position=s.get("meaning_position", "beside"),
            meaning_font_size=int(s.get("meaning_font_size", 13)),
            meaning_opacity=int(s.get("meaning_opacity", 85)),
            sentence_translation=s.get("sentence_translation", "off"),
            font_family=s.get("font_family", "Segoe UI"),
            font_size=int(s.get("font_size", 22)),
        )
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        self.keyboard_widget.set_theme(s.get("theme", "light"))
        self.keyboard_widget.configure(
            physical_type=s.get("physical_keyboard", "ansi"),
            color_mode=s.get("keyboard_color_mode", "mastery"),
            blind_level=eff_blind,
            dashboard_full_active=False,
        )
        self.keyboard_widget.set_state(
            char_stats_map=cmap,
            active_chars=self.current_lesson.active_chars if self.current_lesson else set(),
        )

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
            title=self.title_lbl.text(),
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

    def _start_next_lesson(self) -> None:
        if self._next_generator_cb is not None:
            nxt = self._next_generator_cb()
            if nxt.ok:
                self.start_session(
                    title=self.title_lbl.text(),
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
                return
        self.requestNextLesson.emit()

    def on_window_deactivated(self) -> None:
        """Automatically pause session when user switches to another window."""
        if self.engine and self.engine.started_ts is not None and not self.engine.is_completed and not self.engine.is_paused:
            self.engine.pause()
            self.banner_lbl.setText(self.app_mgr.i18n.t("paused_banner"))
            self.banner_lbl.setVisible(True)

    def toggle_pause(self) -> None:
        if not self.engine or self.engine.is_completed:
            return
        if self.engine.is_paused:
            self.engine.resume()
            self.banner_lbl.setVisible(False)
        else:
            self.engine.pause()
            self.banner_lbl.setText(self.app_mgr.i18n.t("paused_banner"))
            self.banner_lbl.setVisible(True)
        self.setFocus()

    def _on_back(self) -> None:
        self._tick_timer.stop()
        self.requestBack.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Escape:
            if self.engine and self.engine.started_ts is not None and not self.engine.is_completed:
                self.toggle_pause()
            else:
                self._on_back()
            return

        if not self.engine or self.engine.is_completed:
            super().keyPressEvent(event)
            return

        if self.engine.is_paused:
            # Pressing Return/Space while paused resumes cleanly
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.toggle_pause()
            return

        if event.key() == Qt.Key_Backspace:
            if self.engine.handle_backspace():
                self.display_widget.refresh()
                self._update_keyboard_target()
                self._update_metrics_bar()
            return

        mods = event.modifiers()
        shift = bool(mods & Qt.ShiftModifier)
        # Windows sends AltGr as Ctrl+Alt or GroupSwitchModifier
        altgr = bool((mods & Qt.ControlModifier and mods & Qt.AltModifier) or (mods & Qt.GroupSwitchModifier))
        if (mods & Qt.ControlModifier) and not altgr:
            super().keyPressEvent(event)
            return

        # Detect CapsLock state when possible
        caps_on = False
        try:
            import ctypes
            if hasattr(ctypes, "windll"):
                caps_on = bool(ctypes.windll.user32.GetKeyState(0x14) & 1)
        except Exception:
            caps_on = False

        s = self.app_mgr.settings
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
            self.keyboard_widget.trigger_feedback(ev.expected_char, ev.is_correct)
            if ev.is_correct:
                self.app_mgr.sound.play_sfx("correct", bool(s.get("sfx_correct", True)) and False)  # subtle only on completion
            else:
                self.app_mgr.sound.play_sfx("error", bool(s.get("sfx_error", True)))
                if s.get("instant_error_repeat", True):
                    self.app_mgr.recent_error_chars.add(tr_lower(ev.expected_char))

            self.display_widget.refresh()
            self._update_keyboard_target()
            self._update_metrics_bar()

            if self.engine.is_completed:
                self._finalize_session()

    def _update_keyboard_target(self) -> None:
        nxt = self.engine.current_expected_char if self.engine else None
        self.keyboard_widget.set_state(next_target_char=nxt)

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
        if not self.engine:
            return
        m = self.engine.get_metrics()
        self.lbl_wpm.setText(f"WPM: {m.wpm:.1f}")
        self.lbl_cpm.setText(f"CPM: {int(m.cpm)}")
        self.lbl_acc.setText(f"정확도: {m.final_accuracy:.1f}%")
        self.lbl_err.setText(f"오타: {m.error_keystrokes}")
        sec = int(m.active_ms / 1000.0)
        if self.time_limit_sec:
            rem = max(0, self.time_limit_sec - sec)
            self.lbl_time.setText(f"남은 시간: {rem // 60:02d}:{rem % 60:02d}")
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

        # Record word-level practice stats & populate Immediate Exclusion list
        self.practiced_words_list.clear()
        if self.current_lesson and self.current_lesson.words:
            error_indices = {ev.index for ev in metrics.char_events if not ev.is_correct}
            outcomes: List[Tuple[str, bool]] = []
            pos = 0
            seen_ui: Set[str] = set()
            for w in self.current_lesson.words:
                w_err = any((pos + i) in error_indices for i in range(len(w)))
                outcomes.append((w, not w_err))
                clean_w = w.strip(".,!?;:\"'()[]{}")
                if clean_w and clean_w not in seen_ui and len(clean_w) >= 2:
                    item = QListWidgetItem(f"{clean_w}{' (오타)' if w_err else ''}")
                    item.setData(Qt.UserRole, clean_w)
                    self.practiced_words_list.addItem(item)
                    seen_ui.add(clean_w)
                pos += len(w) + 1
            self.app_mgr.repo.record_word_practice(self.app_mgr.profile_id, outcomes)

        # Update stage progress if in curriculum mode
        grad_msg = ""
        if self.stage_no is not None:
            grad_acc = float(self.app_mgr.settings.get("graduation_accuracy", 98.0))
            grad_wpm = float(self.app_mgr.settings.get("graduation_word_wpm", 20.0))
            passed = metrics.final_accuracy >= grad_acc and (metrics.wpm >= grad_wpm or self.stage_no in (1, 2, 4, 7))
            st_res = self.app_mgr.repo.record_stage_attempt(
                self.app_mgr.profile_id,
                self.stage_no,
                self.activity_key or "drill",
                metrics.wpm,
                metrics.final_accuracy,
                passed,
            )
            self.app_mgr.repo.update_profile_progress(
                self.app_mgr.profile_id,
                current_stage=self.stage_no,
                last_lesson_key=f"stage_{self.stage_no}:{self.activity_key or 'drill'}",
            )
            grad_msg = " · [단계 통과 기준 달성!]" if st_res["graduated"] else ""

        self.app_mgr.reload_profile()
        self.app_mgr.refresh_daily_diagnosis()

        # Refresh keyboard mastery colors after session completion (never abruptly mid-keystroke!)
        self.keyboard_widget.set_state(
            char_stats_map=self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id),
            next_target_char=None,
        )

        is_record = metrics.wpm > prev_best_wpm and prev_best_wpm > 0
        if is_record:
            self.app_mgr.sound.play_sfx("record", bool(self.app_mgr.settings.get("sfx_record", True)))
        else:
            self.app_mgr.sound.play_sfx("correct", bool(self.app_mgr.settings.get("sfx_correct", True)))

        rec_tag = "  ★ 최고 속도 경신!" if is_record else ""
        ach_tag = f"  · 새 업적 달성: {', '.join(unlocked)}" if unlocked else ""
        self.res_summary_lbl.setText(
            f"연습 완료!  WPM {metrics.wpm:.1f}  |  CPM {int(metrics.cpm)}  |  "
            f"첫 시도 정확도 {metrics.first_accuracy:.1f}%  |  최종 정확도 {metrics.final_accuracy:.1f}%{rec_tag}{grad_msg}"
        )
        self.res_detail_lbl.setText(
            f"총 타수 {metrics.total_keystrokes}타 · 오타 {metrics.error_keystrokes}회 · 교정 {metrics.correction_count}회 · "
            f"소요 시간 {metrics.active_ms / 1000.0:.1f}초{ach_tag}"
        )
        self.result_card.setVisible(True)

    def _exclude_selected_word(self) -> None:
        item = self.practiced_words_list.currentItem()
        if not item:
            QMessageBox.information(self, "안내", "목록에서 제외할 단어를 먼저 클릭해 주세요.")
            return
        word = item.data(Qt.UserRole)
        self.app_mgr.repo.add_excluded_word(self.app_mgr.profile_id, word, "result_screen")
        item.setText(f"{word} [제외됨]")
        QMessageBox.information(
            self,
            "제외 단어 등록 완료",
            f"'{word}' 단어가 모든 자동 출제 및 게임에서 제외되었습니다.\n(개인 단어장 → 제외 단어 탭에서 언제든 해제 가능)",
        )

    def _fav_selected_word(self) -> None:
        item = self.practiced_words_list.currentItem()
        if not item:
            return
        word = item.data(Qt.UserRole)
        added = self.app_mgr.repo.toggle_favorite_word(self.app_mgr.profile_id, word)
        item.setText(f"{word} {'[★즐겨찾기]' if added else ''}")
