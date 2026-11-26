"""5 Minimal 2D Typing Games Hub & QPainter Arena Screen."""

from __future__ import annotations

from typing import Dict, Optional, Type

from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.session_manager import AppSessionManager
from games.balloon_pop import BalloonPopGame
from games.falling_letters import FallingWordsGame
from games.game_engine import BaseGameController, GameTarget
from games.space_shooter import SpaceShooterGame
from games.typing_race import TypingRaceGame
from games.whack_a_mole import WhackAMoleGame
from ui.themes.theme_manager import ThemeManager, ThemeTokens


GAME_CLASSES: Dict[str, Type[BaseGameController]] = {
    "falling_letters": FallingWordsGame,
    "space_shooter": SpaceShooterGame,
    "balloon_pop": BalloonPopGame,
    "typing_race": TypingRaceGame,
    "whack_a_mole": WhackAMoleGame,
}


class _GameCanvas(QWidget):
    """Clean, minimal 2D QPainter canvas supporting all 3 themes without visual clutter or shaking."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMinimumHeight(360)
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.controller: Optional[BaseGameController] = None

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())

        p.setPen(QPen(QColor(self.tokens.border), 1.2))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), self.tokens.radius_px, self.tokens.radius_px)

        ctrl = self.controller
        if not ctrl:
            p.setPen(QColor(self.tokens.text_muted))
            p.setFont(QFont("Segoe UI", 12))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, "상단에서 게임 종류와 조건을 선택한 뒤 [게임 시작]을 누르세요.")
            return

        gtype = ctrl.GAME_TYPE
        if gtype == "typing_race" and isinstance(ctrl, TypingRaceGame):
            self._draw_race(p, ctrl, w, h)
            return

        if gtype == "whack_a_mole":
            # Draw clean 3x3 slot rings
            p.setPen(QPen(QColor(self.tokens.border), 1.2, Qt.DashLine))
            p.setBrush(QColor(self.tokens.bg_elevated))
            for gx, gy in WhackAMoleGame.GRID_COORDS:
                p.drawRoundedRect(QRectF(gx * w - 68, gy * h - 28, 136, 56), 12, 12)
        elif gtype in ("falling_letters", "space_shooter"):
            # Baseline / shield line
            line_y = h * (0.92 if gtype == "falling_letters" else 0.88)
            p.setPen(QPen(QColor(self.tokens.accent), 1.5, Qt.DotLine))
            p.drawLine(int(20), int(line_y), int(w - 20), int(line_y))

        if gtype == "space_shooter" and isinstance(ctrl, SpaceShooterGame):
            # Minimal turret & clean laser beam
            tx, ty = w * 0.5, h * 0.93
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.tokens.accent))
            p.drawRoundedRect(QRectF(tx - 18, ty - 10, 36, 16), 6, 6)
            for lx, ly, _ in ctrl.laser_beams:
                p.setPen(QPen(QColor(self.tokens.correct_fg), 2.5))
                p.drawLine(int(tx), int(ty - 10), int(lx * w), int(ly * h))

        for target in ctrl.targets:
            self._draw_target_pill(p, ctrl, target, w, h)

    def _draw_race(self, p: QPainter, ctrl: TypingRaceGame, w: float, h: float) -> None:
        # Two clean horizontal lanes: Player vs Past Best Ghost
        track_left, track_w = 50.0, max(120.0, w - 110.0)
        for idx, (label, prog, col) in enumerate([
            (f"나의 차량 ({int(ctrl.current_speed_kph)} km/h)", ctrl.player_progress, QColor(self.tokens.accent)),
            ("과거 최고 기록 고스트", ctrl.ghost_progress, QColor(self.tokens.text_muted)),
        ]):
            ly = 62.0 + idx * 72.0
            p.setPen(QColor(self.tokens.text_secondary))
            p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
            p.drawText(QRectF(track_left, ly - 24, track_w, 20), Qt.AlignLeft, label)

            p.setPen(QPen(QColor(self.tokens.border), 1))
            p.setBrush(QColor(self.tokens.bg_elevated))
            p.drawRoundedRect(QRectF(track_left, ly, track_w, 22), 11, 11)

            car_x = track_left + prog * (track_w - 44.0)
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(car_x, ly + 2, 42, 18), 9, 9)

        # Upcoming word queue centered below tracks
        y_cards = h * 0.66
        for idx, target in enumerate(ctrl.targets[:3]):
            target.x = 0.22 + idx * 0.28
            target.y = y_cards / h
            self._draw_target_pill(p, ctrl, target, w, h)

    def _draw_target_pill(self, p: QPainter, ctrl: BaseGameController, t: GameTarget, w: float, h: float) -> None:
        cx, cy = t.x * w, t.y * h
        is_locked = (ctrl.locked_target_id == t.target_id)
        scale = t.scale if ctrl.GAME_TYPE == "balloon_pop" else 1.0

        font_word = QFont("Segoe UI", int(14 * scale), QFont.Bold)
        font_gloss = QFont("Segoe UI", 9)
        p.setFont(font_word)
        fm = p.fontMetrics()

        done_w = fm.horizontalAdvance(t.completed_part)
        cur_w = fm.horizontalAdvance(t.current_char)
        rem_w = fm.horizontalAdvance(t.remaining_part)
        total_txt_w = done_w + cur_w + rem_w

        box_w = max(84.0 * scale, total_txt_w + 28.0)
        box_h = (52.0 if t.meaning else 38.0) * scale
        rect = QRectF(cx - box_w / 2.0, cy - box_h / 2.0, box_w, box_h)

        border_col = QColor(self.tokens.accent if is_locked else self.tokens.border)
        p.setPen(QPen(border_col, 2.6 if is_locked else 1.2))
        p.setBrush(QColor(self.tokens.accent_soft if is_locked else self.tokens.bg_elevated))
        radius = (box_h / 2.0) if ctrl.GAME_TYPE == "balloon_pop" else 10.0
        p.drawRoundedRect(rect, radius, radius)

        # Render 3-state word progress: completed | current | remaining
        tx = cx - total_txt_w / 2.0
        ty = cy + (fm.ascent() / 2.0) - (6.0 if t.meaning else 2.0)

        p.setFont(font_word)
        if t.completed_part:
            p.setPen(QColor(self.tokens.correct_fg))
            p.drawText(int(tx), int(ty), t.completed_part)
            tx += done_w

        if t.current_char:
            p.setPen(QColor(self.tokens.accent if is_locked else self.tokens.text_primary))
            p.drawText(int(tx), int(ty), t.current_char)
            p.drawLine(int(tx), int(ty + 3), int(tx + cur_w), int(ty + 3))
            tx += cur_w

        if t.remaining_part:
            p.setPen(QColor(self.tokens.text_secondary))
            p.drawText(int(tx), int(ty), t.remaining_part)

        if t.meaning:
            p.setFont(font_gloss)
            p.setPen(QColor(self.tokens.text_muted))
            p.drawText(QRectF(rect.left() + 4, ty + 3, rect.width() - 8, 16), Qt.AlignCenter, t.meaning)


class GamesHubScreen(QWidget):
    """
    Hosts all 5 minimal 2D typing games with:
    - Independent one-click game meaning toggle (Off / EN / KO / EN+KO)
    - Independent speed difficulty & word length selection
    - Condition-specific high score tracking & unified mastery integration
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)
        self.controller: Optional[BaseGameController] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(10)

        # --- Game Configuration Bar ---
        cfg_card = QFrame()
        cfg_card.setObjectName("Card")
        grid = QGridLayout(cfg_card)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setSpacing(8)

        self.game_combo = QComboBox()
        for code, key in [
            ("falling_letters", "game_falling"),
            ("space_shooter", "game_shooter"),
            ("balloon_pop", "game_balloon"),
            ("typing_race", "game_race"),
            ("whack_a_mole", "game_mole"),
        ]:
            self.game_combo.addItem(self.app_mgr.i18n.t(key), code)
        self.game_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.len_combo = QComboBox()
        for lbl, code in [
            ("단어 길이 혼합 (권장)", "mixed"),
            ("짧은 단어 (2~4글자)", "short"),
            ("중간 단어 (5~7글자)", "medium"),
            ("긴 단어 (8글자 이상)", "long"),
            ("개별 문자 (기초·반응속도)", "single_char"),
        ]:
            self.len_combo.addItem(lbl, code)
        self.len_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.scope_combo = QComboBox()
        for lbl, code in [
            ("전체열 혼합", "full"),
            ("기본열 전용", "home"),
            ("윗열 전용", "top"),
            ("기본열 + 윗열", "home_top"),
            ("아랫열 집중 혼합", "bottom"),
            ("터키어 고유 문자", "turkish_special"),
            ("취약 문자 집중", "weak_focus"),
            ("왼손", "left_hand"),
            ("오른손", "right_hand"),
        ]:
            self.scope_combo.addItem(lbl, code)
        self.scope_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.diff_combo = QComboBox()
        for lbl, code in [("자동 조절", "auto"), ("쉬움", "easy"), ("보통", "normal"), ("어려움", "hard")]:
            self.diff_combo.addItem(lbl, code)
        self.diff_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.dur_combo = QComboBox()
        for lbl, sec in [("1분", 60), ("30초", 30), ("3분", 180), ("5분", 300), ("무제한", 0)]:
            self.dur_combo.addItem(lbl, sec)
        self.dur_combo.currentIndexChanged.connect(self._update_best_score_label)

        for c in (self.game_combo, self.len_combo, self.scope_combo, self.diff_combo, self.dur_combo):
            c.setFocusPolicy(Qt.NoFocus)

        self.btn_start = QPushButton("게임 시작")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setFocusPolicy(Qt.NoFocus)
        self.btn_start.clicked.connect(self.start_game)

        grid.addWidget(QLabel("게임:"), 0, 0)
        grid.addWidget(self.game_combo, 0, 1)
        grid.addWidget(QLabel("출제 단위:"), 0, 2)
        grid.addWidget(self.len_combo, 0, 3)
        grid.addWidget(QLabel("범위:"), 0, 4)
        grid.addWidget(self.scope_combo, 0, 5)
        grid.addWidget(QLabel("난이도:"), 1, 0)
        grid.addWidget(self.diff_combo, 1, 1)
        grid.addWidget(QLabel("시간:"), 1, 2)
        grid.addWidget(self.dur_combo, 1, 3)
        grid.addWidget(self.btn_start, 1, 4, 1, 2)
        root.addWidget(cfg_card)

        # --- Live HUD & Independent Game Meaning One-Click Toggle ---
        hud = QFrame()
        hud.setObjectName("Card")
        h_row = QHBoxLayout(hud)
        h_row.setContentsMargins(14, 6, 14, 6)
        self.hud_score = QLabel("점수: 0")
        self.hud_combo = QLabel("콤보: 0")
        self.hud_lives = QLabel("생명: ♥♥♥♥♥")
        self.hud_time = QLabel("시간: 00:00")
        self.hud_best = QLabel("동일 조건 최고점: -")
        for l in (self.hud_score, self.hud_combo, self.hud_lives, self.hud_time, self.hud_best):
            l.setStyleSheet("font-weight: 600;")
            h_row.addWidget(l)
        h_row.addStretch(1)

        h_row.addWidget(QLabel("게임 단어 뜻:"))
        self.g_meaning_group = QButtonGroup(self)
        self.g_meaning_btns: Dict[str, QPushButton] = {}
        for code, txt in (("off", "끔"), ("en", "EN"), ("ko", "KO"), ("en_ko", "EN+KO")):
            b = QPushButton(txt)
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setFixedHeight(26)
            b.clicked.connect(lambda _c=False, m=code: self._set_game_meaning(m))
            self.g_meaning_btns[code] = b
            self.g_meaning_group.addButton(b)
            h_row.addWidget(b)

        root.addWidget(hud)

        self.canvas = _GameCanvas(self)
        root.addWidget(self.canvas, 1)

        self._loop_timer = QTimer(self)
        self._loop_timer.setInterval(33)  # ~30 FPS minimal smooth 2D
        self._loop_timer.timeout.connect(self._on_frame)
        self.refresh()

    def refresh(self) -> None:
        s = self.app_mgr.settings
        self.canvas.tokens = ThemeManager.get_tokens(s.get("theme", "light"))
        gm = s.get("game_meaning_mode", "en")
        if gm in self.g_meaning_btns:
            self.g_meaning_btns[gm].setChecked(True)
        self._update_best_score_label()
        self.canvas.update()

    def preset_and_start(self, game_type: str, scope: str, length_filter: str) -> None:
        for combo, val in ((self.game_combo, game_type), (self.scope_combo, scope), (self.len_combo, length_filter)):
            idx = combo.findData(val)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self.start_game()

    def _set_game_meaning(self, mode: str) -> None:
        # Independent from general practice meaning_mode!
        self.app_mgr.update_settings({"game_meaning_mode": mode})
        if self.controller:
            self.controller.meaning_mode = mode
            for t in self.controller.targets:
                t.meaning = self.controller.format_meaning(t.word)
        self.canvas.update()
        self.setFocus()

    def _current_condition_key(self) -> str:
        return (
            f"{self.game_combo.currentData()}|{self.len_combo.currentData()}|"
            f"{self.scope_combo.currentData()}|{self.diff_combo.currentData()}|{self.dur_combo.currentData()}"
        )

    def _update_best_score_label(self) -> None:
        gtype = self.game_combo.currentData()
        ckey = self._current_condition_key()
        best = self.app_mgr.repo.get_best_game_record(self.app_mgr.profile_id, gtype, ckey)
        self.hud_best.setText(f"동일 조건 최고점: {best['score']}점 ({best['wpm']:.1f} WPM)" if best else "동일 조건 최고점: 기록 없음")

    def start_game(self) -> None:
        gtype = self.game_combo.currentData()
        lmode = self.len_combo.currentData()
        scope = self.scope_combo.currentData()
        diff = self.diff_combo.currentData()
        dur = int(self.dur_combo.currentData() or 0)

        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        meanings = {
            w["word"]: {"en": w.get("meaning_en", ""), "ko": w.get("meaning_ko", "")}
            for w in pool
            if w.get("meaning_en") or w.get("meaning_ko")
        }
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        ckey = self._current_condition_key()
        best = self.app_mgr.repo.get_best_game_record(self.app_mgr.profile_id, gtype, ckey)
        ghost = best["ghost_timeline"] if best else []

        cls = GAME_CLASSES[gtype]
        ctrl = cls(
            lesson_gen=self.app_mgr.lesson_gen,
            words_pool=pool,
            word_meanings=meanings,
            char_stats_map=cmap,
            length_mode=lmode,
            scope=scope,
            difficulty=diff,
            duration_sec=dur,
            meaning_mode=self.app_mgr.settings.get("game_meaning_mode", "en"),
            bottom_min_ratio=float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)),
            ghost_timeline=ghost,
        )
        if not ctrl.has_valid_supply:
            QMessageBox.warning(
                self,
                "출제 가능 단어 부족",
                "선택한 키 범위 및 단어 길이에 해당하는 실제 터키어 단어가 부족합니다.\n단어 길이를 '혼합'으로 바꾸거나 '개별 문자' 모드를 선택해 주세요.",
            )
            return

        self.controller = ctrl
        self.canvas.controller = ctrl
        self._loop_timer.start()
        self.setFocus()

    def on_window_deactivated(self) -> None:
        if self.controller and not self.controller.is_over:
            self.controller.paused = True

    def _on_frame(self) -> None:
        if not self.controller:
            return
        self.controller.tick(0.033)
        self.hud_score.setText(f"점수: {self.controller.score}")
        self.hud_combo.setText(f"콤보: {self.controller.combo} (최대 {self.controller.max_combo})")
        self.hud_lives.setText(f"생명: {'♥' * max(0, self.controller.lives)}")
        sec = int(self.controller.elapsed_sec)
        self.hud_time.setText(f"시간: {sec // 60:02d}:{sec % 60:02d}")
        self.canvas.update()

        if self.controller.is_over:
            self._finish_game()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Escape and self.controller and not self.controller.is_over:
            self.controller.paused = not self.controller.paused
            return
        if not self.controller or self.controller.is_over or self.controller.paused:
            return

        mods = event.modifiers()
        shift = bool(mods & Qt.ShiftModifier)
        altgr = bool((mods & Qt.ControlModifier and mods & Qt.AltModifier) or (mods & Qt.GroupSwitchModifier))
        s = self.app_mgr.settings
        mapped_ch, _ = self.app_mgr.input_mapper.map_key_press(
            raw_text=event.text(),
            qt_key=int(event.key()),
            shift_pressed=shift,
            altgr_pressed=altgr,
            input_mode=s.get("input_mode", "internal_tr_q"),
            physical_type=s.get("physical_keyboard", "ansi"),
            native_virtual_key=int(event.nativeVirtualKey()),
            native_scan_code=int(event.nativeScanCode()),
        )
        if not mapped_ch or mapped_ch in ("\n", " "):
            return

        self.app_mgr.sound.play_key(s.get("key_sound_theme", "silent"))
        res = self.controller.handle_char(mapped_ch)
        if res.get("completed"):
            self.app_mgr.sound.play_sfx("game", bool(s.get("sfx_game", True)))
        elif not res.get("hit"):
            self.app_mgr.sound.play_sfx("error", bool(s.get("sfx_error", True)))
        self.canvas.update()

    def _finish_game(self) -> None:
        self._loop_timer.stop()
        ctrl = self.controller
        if not ctrl:
            return
        metrics, avg_rx = ctrl.build_metrics()
        _, is_new_best = self.app_mgr.repo.record_game_result(
            profile_id=self.app_mgr.profile_id,
            game_type=ctrl.GAME_TYPE,
            condition_key=ctrl.condition_key,
            score=ctrl.score,
            words_cleared=ctrl.words_cleared,
            chars_correct=ctrl.correct_keystrokes,
            accuracy=metrics.final_accuracy,
            max_combo=ctrl.max_combo,
            wpm=metrics.wpm,
            avg_target_reaction_ms=avg_rx,
            metrics=metrics,
            ghost_timeline=ctrl.progress_timeline,
        )
        if ctrl.word_outcomes:
            self.app_mgr.repo.record_word_practice(self.app_mgr.profile_id, ctrl.word_outcomes)
        self.app_mgr.reload_profile()
        self._update_best_score_label()

        if is_new_best:
            self.app_mgr.sound.play_sfx("record", bool(self.app_mgr.settings.get("sfx_record", True)))

        QMessageBox.information(
            self,
            "게임 종료 — 기록 저장 완료",
            f"점수: {ctrl.score}점 {'(★ 동일 조건 최고 기록 경신!)' if is_new_best else ''}\n"
            f"완성 단어: {ctrl.words_cleared}개  |  정확 입력 문자: {ctrl.correct_keystrokes}자\n"
            f"타자 속도: {metrics.wpm:.1f} WPM  |  정확도: {metrics.final_accuracy:.1f}%  |  최대 콤보: {ctrl.max_combo}\n"
            f"목표 평균 초기 반응시간: {avg_rx:.0f} ms\n\n"
            "※ 모든 입력 기록이 통합 숙련도 분석 시스템에 자동 반영되었습니다.",
        )
