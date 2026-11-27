"""5 Minimal 2D Typing Games Hub with Full Pause Overlay Menu, Resume Countdown, Responsive Layout & i18n."""

from __future__ import annotations

from typing import Dict, Optional, Type

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPen, QResizeEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QStackedLayout,
    QStackedWidget,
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
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width


GAME_CLASSES: Dict[str, Type[BaseGameController]] = {
    "falling_letters": FallingWordsGame,
    "space_shooter": SpaceShooterGame,
    "balloon_pop": BalloonPopGame,
    "typing_race": TypingRaceGame,
    "whack_a_mole": WhackAMoleGame,
}


class _GameCanvas(QWidget):
    """Minimal 2D QPainter game arena supporting Light & Dark themes and full i18n strings."""

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMinimumHeight(210)
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.controller: Optional[BaseGameController] = None
        self.countdown_text: str = ""

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        t = self.app_mgr.i18n.t

        p.setPen(QPen(QColor(self.tokens.border), 1.2))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), self.tokens.radius_px, self.tokens.radius_px)

        ctrl = self.controller
        if not ctrl:
            p.setPen(QColor(self.tokens.text_muted))
            p.setFont(QFont("Segoe UI", 12))
            p.drawText(QRectF(16, 16, w - 32, h - 32), Qt.AlignCenter | Qt.TextWordWrap, t("game_idle_hint"))
            return

        gtype = ctrl.GAME_TYPE
        if gtype == "typing_race" and isinstance(ctrl, TypingRaceGame):
            self._draw_race(p, ctrl, w, h)
        else:
            if gtype == "whack_a_mole":
                slot_w = min(136.0, w * 0.24)
                slot_h = min(56.0, h * 0.16)
                p.setPen(QPen(QColor(self.tokens.border), 1.2, Qt.DashLine))
                p.setBrush(QColor(self.tokens.bg_elevated))
                for gx, gy in WhackAMoleGame.GRID_COORDS:
                    p.drawRoundedRect(QRectF(gx * w - slot_w / 2, gy * h - slot_h / 2, slot_w, slot_h), 12, 12)
            elif gtype in ("falling_letters", "space_shooter"):
                line_y = h * (0.92 if gtype == "falling_letters" else 0.88)
                p.setPen(QPen(QColor(self.tokens.accent), 1.5, Qt.DotLine))
                p.drawLine(20, int(line_y), int(w - 20), int(line_y))

            if gtype == "space_shooter" and isinstance(ctrl, SpaceShooterGame):
                tx, ty = w * 0.5, h * 0.93
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(self.tokens.accent))
                p.drawRoundedRect(QRectF(tx - 18, ty - 10, 36, 16), 6, 6)
                for lx, ly, _ in ctrl.laser_beams:
                    p.setPen(QPen(QColor(self.tokens.correct_fg), 2.5))
                    p.drawLine(int(tx), int(ty - 10), int(lx * w), int(ly * h))

            for target in ctrl.targets:
                self._draw_target_pill(p, ctrl, target, w, h)

        if self.countdown_text:
            overlay_col = QColor(self.tokens.bg_main)
            overlay_col.setAlphaF(0.68)
            p.fillRect(QRectF(2, 2, w - 4, h - 4), overlay_col)
            p.setPen(QColor(self.tokens.accent))
            p.setFont(QFont("Segoe UI", 22, QFont.Bold))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, self.countdown_text)

    def _draw_race(self, p: QPainter, ctrl: TypingRaceGame, w: float, h: float) -> None:
        t = self.app_mgr.i18n.t
        track_left, track_w = 40.0, max(120.0, w - 80.0)
        for idx, (label, prog, col) in enumerate([
            (t("game_race_player", kph=int(ctrl.current_speed_kph)), ctrl.player_progress, QColor(self.tokens.accent)),
            (t("game_race_ghost"), ctrl.ghost_progress, QColor(self.tokens.text_muted)),
        ]):
            ly = 56.0 + idx * 68.0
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

        y_cards = h * 0.68
        for idx, target in enumerate(ctrl.targets[:3]):
            target.x = 0.20 + idx * 0.30
            target.y = y_cards / h
            self._draw_target_pill(p, ctrl, target, w, h)

    def _draw_target_pill(self, p: QPainter, ctrl: BaseGameController, t: GameTarget, w: float, h: float) -> None:
        cx, cy = t.x * w, t.y * h
        is_locked = (ctrl.locked_target_id == t.target_id)
        scale = t.scale if ctrl.GAME_TYPE == "balloon_pop" else 1.0

        font_word = QFont("Segoe UI", int(13 * scale), QFont.Bold)
        font_gloss = QFont("Segoe UI", 9)
        p.setFont(font_word)
        fm = p.fontMetrics()

        done_w = fm.horizontalAdvance(t.completed_part)
        cur_w = fm.horizontalAdvance(t.current_char)
        rem_w = fm.horizontalAdvance(t.remaining_part)
        total_txt_w = done_w + cur_w + rem_w

        p.setFont(font_gloss)
        gfm = p.fontMetrics()
        gloss_w = gfm.horizontalAdvance(t.meaning) if t.meaning else 0

        box_w = max(82.0 * scale, float(max(total_txt_w, gloss_w)) + 26.0)
        box_h = (52.0 if t.meaning else 38.0) * scale
        # Clamp inside canvas horizontally so long words/translations NEVER clip at screen edges!
        cx = max(box_w / 2.0 + 8.0, min(w - box_w / 2.0 - 8.0, cx))
        rect = QRectF(cx - box_w / 2.0, cy - box_h / 2.0, box_w, box_h)

        border_col = QColor(self.tokens.accent if is_locked else self.tokens.border)
        p.setPen(QPen(border_col, 2.6 if is_locked else 1.2))
        p.setBrush(QColor(self.tokens.accent_soft if is_locked else self.tokens.bg_elevated))
        radius = (box_h / 2.0) if ctrl.GAME_TYPE == "balloon_pop" else 10.0
        p.drawRoundedRect(rect, radius, radius)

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
    - Prominent Pause button & Esc Pause Overlay Menu ([Continue | Restart | Game Settings | Quit])
    - Strict freeze of timers/targets/reaction measurement during pause + optional resume countdown
    - Responsive configuration bar & anti-clipping adaptive dropdowns
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)
        self.controller: Optional[BaseGameController] = None
        self._countdown_steps: int = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        # --- Responsive Game Configuration Card ---
        self.cfg_card = QFrame()
        self.cfg_card.setObjectName("Card")
        self.cfg_grid = QGridLayout(self.cfg_card)
        self.cfg_grid.setContentsMargins(14, 10, 14, 10)
        self.cfg_grid.setSpacing(8)

        self.lbl_game = QLabel()
        self.game_combo = make_adaptive_combo(self, 14)
        self._game_items = [
            ("game_falling", "falling_letters"),
            ("game_shooter", "space_shooter"),
            ("game_balloon", "balloon_pop"),
            ("game_race", "typing_race"),
            ("game_mole", "whack_a_mole"),
        ]
        for _, code in self._game_items:
            self.game_combo.addItem("", code)
        self.game_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.lbl_unit = QLabel()
        self.len_combo = make_adaptive_combo(self, 12)
        self._len_items = [
            ("len_mixed", "mixed"),
            ("len_short", "short"),
            ("len_med", "medium"),
            ("len_long", "long"),
            ("game_unit_single", "single_char"),
        ]
        for _, code in self._len_items:
            self.len_combo.addItem("", code)
        self.len_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.lbl_scope = QLabel()
        self.scope_combo = make_adaptive_combo(self, 12)
        self._scope_items = [
            ("scope_full", "full"),
            ("scope_home", "home"),
            ("scope_top", "top"),
            ("scope_home_top", "home_top"),
            ("scope_bottom", "bottom"),
            ("scope_special", "turkish_special"),
            ("scope_weak", "weak_focus"),
            ("scope_left", "left_hand"),
            ("scope_right", "right_hand"),
        ]
        for _, code in self._scope_items:
            self.scope_combo.addItem("", code)
        self.scope_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.lbl_diff = QLabel()
        self.diff_combo = make_adaptive_combo(self, 8)
        self._diff_items = [("diff_auto", "auto"), ("diff_easy", "easy"), ("diff_normal", "normal"), ("diff_hard", "hard")]
        for _, code in self._diff_items:
            self.diff_combo.addItem("", code)
        self.diff_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.lbl_time = QLabel()
        self.dur_combo = make_adaptive_combo(self, 8)
        self._dur_items = [("dur_1m", 60), ("dur_30s", 30), ("dur_3m", 180), ("dur_5m", 300), ("dur_unlimited", 0)]
        for _, sec in self._dur_items:
            self.dur_combo.addItem("", sec)
        self.dur_combo.currentIndexChanged.connect(self._update_best_score_label)

        for c in (self.game_combo, self.len_combo, self.scope_combo, self.diff_combo, self.dur_combo):
            c.setFocusPolicy(Qt.NoFocus)

        self.btn_start = QPushButton()
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setFocusPolicy(Qt.NoFocus)
        self.btn_start.clicked.connect(self.start_game)

        root.addWidget(self.cfg_card)

        # --- Live HUD + Speed/Accuracy + Keyboard/Hand Toggles + Pause ---
        hud = QFrame()
        hud.setObjectName("Card")
        hud_col = QVBoxLayout(hud)
        hud_col.setContentsMargins(12, 6, 12, 6)
        hud_col.setSpacing(4)

        h_row1 = QHBoxLayout()
        h_row1.setSpacing(10)
        self.hud_score = QLabel()
        self.hud_combo = QLabel()
        self.hud_acc = QLabel()
        self.hud_speed = QLabel()
        self.hud_lives = QLabel()
        self.hud_time = QLabel()
        self.hud_best = QLabel()
        for l in (self.hud_score, self.hud_combo, self.hud_acc, self.hud_speed, self.hud_lives, self.hud_time, self.hud_best):
            l.setStyleSheet("font-weight: 600;")
            h_row1.addWidget(l)
        h_row1.addStretch(1)

        h_row2 = QHBoxLayout()
        h_row2.setSpacing(6)
        self.btn_game_kb = QPushButton()
        self.btn_game_kb.setCheckable(True)
        self.btn_game_kb.setFocusPolicy(Qt.NoFocus)
        self.btn_game_kb.clicked.connect(self._toggle_game_kb)

        self.btn_game_hand = QPushButton()
        self.btn_game_hand.setCheckable(True)
        self.btn_game_hand.setFocusPolicy(Qt.NoFocus)
        self.btn_game_hand.clicked.connect(self._toggle_game_hand)

        h_row2.addWidget(self.btn_game_kb)
        h_row2.addWidget(self.btn_game_hand)

        self.lbl_g_meaning = QLabel()
        h_row2.addWidget(self.lbl_g_meaning)
        self.g_meaning_group = QButtonGroup(self)
        self.g_meaning_btns: Dict[str, QPushButton] = {}
        for code in ("off", "en", "ko", "en_ko"):
            b = QPushButton()
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _c=False, m=code: self._set_game_meaning(m))
            self.g_meaning_btns[code] = b
            self.g_meaning_group.addButton(b)
            h_row2.addWidget(b)

        h_row2.addStretch(1)
        self.btn_pause_game = QPushButton()
        self.btn_pause_game.setFocusPolicy(Qt.NoFocus)
        self.btn_pause_game.clicked.connect(self.toggle_pause_menu)
        h_row2.addWidget(self.btn_pause_game)

        hud_col.addLayout(h_row1)
        hud_col.addLayout(h_row2)
        root.addWidget(hud)

        # --- Arena Container with Centered Pause Menu & In-Pause Quick Settings ---
        arena_wrap = QWidget(self)
        self.arena_stack = QStackedLayout(arena_wrap)
        self.arena_stack.setStackingMode(QStackedLayout.StackAll)

        self.canvas = _GameCanvas(self.app_mgr, arena_wrap)

        self.pause_overlay = QWidget(arena_wrap)
        self.pause_overlay.setVisible(False)
        po_outer = QVBoxLayout(self.pause_overlay)
        po_outer.setAlignment(Qt.AlignCenter)

        pause_card = QFrame()
        pause_card.setObjectName("OverlayCard")
        pause_card.setMinimumWidth(340)
        self.pause_pages = QStackedWidget(pause_card)
        pc_outer = QVBoxLayout(pause_card)
        pc_outer.setContentsMargins(20, 16, 20, 16)
        pc_outer.addWidget(self.pause_pages)

        # Page 0: Main Pause Actions
        p_main = QWidget()
        pc_layout = QVBoxLayout(p_main)
        pc_layout.setContentsMargins(4, 4, 4, 4)
        pc_layout.setSpacing(8)

        self.pause_title_lbl = QLabel()
        self.pause_title_lbl.setAlignment(Qt.AlignCenter)
        self.pause_title_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")

        self.btn_po_resume = QPushButton()
        self.btn_po_resume.setObjectName("PrimaryBtn")
        self.btn_po_resume.setFocusPolicy(Qt.NoFocus)
        self.btn_po_resume.clicked.connect(self.resume_game)

        self.btn_po_restart = QPushButton()
        self.btn_po_restart.setFocusPolicy(Qt.NoFocus)
        self.btn_po_restart.clicked.connect(self.start_game)

        self.btn_po_settings = QPushButton()
        self.btn_po_settings.setFocusPolicy(Qt.NoFocus)
        self.btn_po_settings.clicked.connect(self._open_game_settings_from_pause)

        self.btn_po_quit = QPushButton()
        self.btn_po_quit.setObjectName("DangerBtn")
        self.btn_po_quit.setFocusPolicy(Qt.NoFocus)
        self.btn_po_quit.clicked.connect(self.quit_game)

        pc_layout.addWidget(self.pause_title_lbl)
        pc_layout.addWidget(self.btn_po_resume)
        pc_layout.addWidget(self.btn_po_restart)
        pc_layout.addWidget(self.btn_po_settings)
        pc_layout.addWidget(self.btn_po_quit)

        # Page 1: Distinct In-Pause Quick Settings (applies immediately WITHOUT ending current round!)
        p_qset = QWidget()
        qs_layout = QVBoxLayout(p_qset)
        qs_layout.setContentsMargins(4, 4, 4, 4)
        qs_layout.setSpacing(8)
        self.qs_title_lbl = QLabel()
        self.qs_title_lbl.setAlignment(Qt.AlignCenter)
        self.qs_title_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")

        qs_grid = QGridLayout()
        self.qs_lbl_diff = QLabel()
        self.qs_diff_combo = make_adaptive_combo(p_qset, 8)
        for _, code in self._diff_items:
            self.qs_diff_combo.addItem("", code)
        qs_grid.addWidget(self.qs_lbl_diff, 0, 0)
        qs_grid.addWidget(self.qs_diff_combo, 0, 1)

        self.qs_chk_kb = QCheckBox()
        self.qs_chk_hand = QCheckBox()
        self.qs_chk_sfx = QCheckBox()
        self.qs_chk_cd = QCheckBox()
        qs_grid.addWidget(self.qs_chk_kb, 1, 0, 1, 2)
        qs_grid.addWidget(self.qs_chk_hand, 2, 0, 1, 2)
        qs_grid.addWidget(self.qs_chk_sfx, 3, 0, 1, 2)
        qs_grid.addWidget(self.qs_chk_cd, 4, 0, 1, 2)

        self.btn_qs_apply = QPushButton()
        self.btn_qs_apply.setObjectName("PrimaryBtn")
        self.btn_qs_apply.setFocusPolicy(Qt.NoFocus)
        self.btn_qs_apply.clicked.connect(self._apply_in_pause_settings)

        qs_layout.addWidget(self.qs_title_lbl)
        qs_layout.addLayout(qs_grid)
        qs_layout.addWidget(self.btn_qs_apply)

        self.pause_pages.addWidget(p_main)
        self.pause_pages.addWidget(p_qset)
        po_outer.addWidget(pause_card)

        self.arena_stack.addWidget(self.canvas)
        self.arena_stack.addWidget(self.pause_overlay)
        root.addWidget(arena_wrap, 4)

        # --- Game Virtual Keyboard & Hand Guide (Default ON per user request!) ---
        self.game_keyboard = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.game_keyboard.setMaximumHeight(225)
        root.addWidget(self.game_keyboard, 3)

        self._loop_timer = QTimer(self)
        self._loop_timer.setInterval(33)
        self._loop_timer.timeout.connect(self._on_frame)

        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(450)
        self._countdown_timer.timeout.connect(self._on_countdown_step)

        self._compact_cfg: Optional[bool] = None
        self._reflow_cfg(compact=False)
        self.retranslate_ui()
        self.refresh()

    def _reflow_cfg(self, compact: bool) -> None:
        if self._compact_cfg is compact:
            return
        self._compact_cfg = compact
        while self.cfg_grid.count():
            self.cfg_grid.takeAt(0)
        if compact:
            pairs = [
                (self.lbl_game, self.game_combo),
                (self.lbl_unit, self.len_combo),
                (self.lbl_scope, self.scope_combo),
                (self.lbl_diff, self.diff_combo),
                (self.lbl_time, self.dur_combo),
            ]
            for idx, (l, w) in enumerate(pairs):
                self.cfg_grid.addWidget(l, idx // 2, (idx % 2) * 2)
                self.cfg_grid.addWidget(w, idx // 2, (idx % 2) * 2 + 1)
            self.cfg_grid.addWidget(self.btn_start, 2, 2, 1, 2)
        else:
            self.cfg_grid.addWidget(self.lbl_game, 0, 0)
            self.cfg_grid.addWidget(self.game_combo, 0, 1)
            self.cfg_grid.addWidget(self.lbl_unit, 0, 2)
            self.cfg_grid.addWidget(self.len_combo, 0, 3)
            self.cfg_grid.addWidget(self.lbl_scope, 0, 4)
            self.cfg_grid.addWidget(self.scope_combo, 0, 5)
            self.cfg_grid.addWidget(self.lbl_diff, 1, 0)
            self.cfg_grid.addWidget(self.diff_combo, 1, 1)
            self.cfg_grid.addWidget(self.lbl_time, 1, 2)
            self.cfg_grid.addWidget(self.dur_combo, 1, 3)
            self.cfg_grid.addWidget(self.btn_start, 1, 4, 1, 2)

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._reflow_cfg(compact=(event.size().width() < 920))
        super().resizeEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.lbl_game.setText(t("game_lbl_select"))
        self.lbl_unit.setText(t("game_lbl_unit"))
        self.lbl_scope.setText(t("game_lbl_scope"))
        self.lbl_diff.setText(t("game_lbl_diff"))
        self.lbl_time.setText(t("game_lbl_time"))
        self.btn_start.setText(t("btn_game_start"))

        for cb, items in [
            (self.game_combo, self._game_items),
            (self.len_combo, self._len_items),
            (self.scope_combo, self._scope_items),
            (self.diff_combo, self._diff_items),
            (self.qs_diff_combo, self._diff_items),
            (self.dur_combo, self._dur_items),
        ]:
            cb.blockSignals(True)
            for idx, (k, _) in enumerate(items):
                cb.setItemText(idx, t(k))
            cb.blockSignals(False)
            refresh_combo_popup_width(cb)

        self.btn_game_kb.setText(t("game_kb_toggle"))
        self.btn_game_hand.setText(t("finger_guide_btn"))
        self.lbl_g_meaning.setText(t("game_meaning_lbl"))
        self.g_meaning_btns["off"].setText(t("meaning_off"))
        self.g_meaning_btns["en"].setText(t("meaning_en"))
        self.g_meaning_btns["ko"].setText(t("meaning_ko"))
        self.g_meaning_btns["en_ko"].setText(t("meaning_en_ko"))
        self.btn_pause_game.setText(t("btn_pause"))
        self.hud_speed.setToolTip(t("metric_speed_tooltip"))

        self.pause_title_lbl.setText(t("game_pause_title"))
        self.btn_po_resume.setText(t("game_btn_resume"))
        self.btn_po_restart.setText(t("game_btn_restart"))
        self.btn_po_settings.setText(t("game_btn_settings"))
        self.btn_po_quit.setText(t("game_btn_quit"))

        self.qs_title_lbl.setText(t("game_qs_title"))
        self.qs_lbl_diff.setText(t("game_lbl_diff"))
        self.qs_chk_kb.setText(t("chk_game_kb"))
        self.qs_chk_hand.setText(t("chk_game_hand"))
        self.qs_chk_sfx.setText(t("chk_sfx"))
        self.qs_chk_cd.setText(t("chk_resume_cd"))
        self.btn_qs_apply.setText(t("game_qs_apply"))

        self._update_hud_labels()
        self._update_best_score_label()
        self.canvas.update()

    def _sync_game_keyboard_prefs(self) -> None:
        s = self.app_mgr.settings
        show_kb = bool(s.get("game_show_keyboard", True))
        show_hand = bool(s.get("game_show_hand", True))
        pref_style = str(s.get("finger_guide_style", "natural"))
        eff_style = (pref_style if pref_style != "off" else "natural") if show_hand else "off"

        self.btn_game_kb.setChecked(show_kb)
        self.btn_game_hand.setChecked(show_hand)
        self.btn_game_hand.setEnabled(show_kb)

        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        scope_code = self.controller.scope if self.controller else (self.scope_combo.currentData() or "full")
        active_chars = set(self.app_mgr.kb_engine.get_scope_chars(scope_code)) if scope_code != "full" else set()
        nxt_ch = self.controller.get_guide_target_char() if self.controller else None

        self.game_keyboard.set_theme(s.get("theme", "light"))
        self.game_keyboard.configure(
            physical_type=s.get("physical_keyboard", "ansi"),
            color_mode="hidden" if not show_kb else s.get("keyboard_color_mode", "mastery"),
            blind_level=1,
            dashboard_full_active=False,
            show_finger_guide=show_hand,
            finger_guide_style=eff_style,
            finger_guide_transparency=int(s.get("finger_guide_transparency", 45)),
            mastery_color_transparency=int(s.get("mastery_color_transparency", 15)),
        )
        self.game_keyboard.set_state(char_stats_map=cmap, active_chars=active_chars, next_target_char=nxt_ch)
        self.game_keyboard.setVisible(show_kb)

    def _toggle_game_kb(self) -> None:
        self.app_mgr.update_settings({"game_show_keyboard": self.btn_game_kb.isChecked()})
        self._sync_game_keyboard_prefs()
        self.setFocus()

    def _toggle_game_hand(self) -> None:
        self.app_mgr.update_settings({"game_show_hand": self.btn_game_hand.isChecked()})
        self._sync_game_keyboard_prefs()
        self.setFocus()

    def refresh(self) -> None:
        s = self.app_mgr.settings
        self.canvas.tokens = ThemeManager.get_tokens(s.get("theme", "light"))
        gm = s.get("game_meaning_mode", "en")
        if gm in self.g_meaning_btns:
            self.g_meaning_btns[gm].setChecked(True)
        self._sync_game_keyboard_prefs()
        self.retranslate_ui()

    def preset_and_start(self, game_type: str, scope: str, length_filter: str) -> None:
        for combo, val in ((self.game_combo, game_type), (self.scope_combo, scope), (self.len_combo, length_filter)):
            idx = combo.findData(val)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self.start_game()

    def _set_game_meaning(self, mode: str) -> None:
        self.app_mgr.update_settings({"game_meaning_mode": mode})
        if self.controller:
            self.controller.meaning_mode = mode
            for t_obj in self.controller.targets:
                t_obj.meaning = self.controller.format_meaning(t_obj.word)
        self.canvas.update()
        self.setFocus()

    def _current_condition_key(self) -> str:
        return (
            f"{self.game_combo.currentData()}|{self.len_combo.currentData()}|"
            f"{self.scope_combo.currentData()}|{self.diff_combo.currentData()}|{self.dur_combo.currentData()}"
        )

    def _update_best_score_label(self) -> None:
        t = self.app_mgr.i18n.t
        gtype = self.game_combo.currentData()
        ckey = self._current_condition_key()
        best = self.app_mgr.repo.get_best_game_record(self.app_mgr.profile_id, gtype, ckey)
        self.hud_best.setText(
            t("game_hud_best", score=best["score"], wpm=f"{best['wpm']:.1f}") if best else t("game_hud_no_best")
        )

    def _update_hud_labels(self) -> None:
        t = self.app_mgr.i18n.t
        s = self.app_mgr.settings
        hide_below = bool(s.get("hide_speed_below_acc", True))
        unlock_acc = float(s.get("speed_unlock_accuracy", 95.0))
        if not self.controller:
            self.hud_score.setText(t("game_hud_score", val=0))
            self.hud_combo.setText(t("game_hud_combo", val=0, max=0))
            self.hud_acc.setText(t("metric_acc_fmt", val="100.00"))
            self.hud_speed.setText(
                t("speed_locked_95_msg")
                if hide_below
                else f"{t('metric_cpm_fmt', val=0)} · {t('metric_wpm_fmt', val='0.0')}"
            )
            self.hud_lives.setText(t("game_hud_lives", val="♥♥♥♥♥"))
            self.hud_time.setText(t("game_hud_time", mm="00", ss="00"))
            return
        c = self.controller
        live = c.get_live_metrics()
        sec = int(c.elapsed_sec)
        self.hud_score.setText(t("game_hud_score", val=c.score))
        self.hud_combo.setText(t("game_hud_combo", val=c.combo, max=c.max_combo))
        self.hud_acc.setText(t("metric_acc_fmt", val=f"{live['accuracy']:.2f}"))
        if (not hide_below) or (c.total_keystrokes > 0 and live["accuracy"] >= unlock_acc):
            self.hud_speed.setText(f"{t('metric_cpm_fmt', val=int(round(live['cpm'])))} · {t('metric_wpm_fmt', val=f'{live['wpm']:.1f}')}")
        else:
            self.hud_speed.setText(t("speed_locked_95_msg"))
        self.hud_lives.setText(t("game_hud_lives", val="♥" * max(0, c.lives)))
        self.hud_time.setText(t("game_hud_time", mm=f"{sec // 60:02d}", ss=f"{sec % 60:02d}"))

    def _flush_partial_game_if_needed(self) -> None:
        if self.controller and not self.controller.is_over and self.controller.total_keystrokes >= 8:
            metrics, _ = self.controller.build_metrics()
            self.app_mgr.repo.record_partial_game_keystrokes(
                profile_id=self.app_mgr.profile_id,
                game_type=self.controller.GAME_TYPE,
                condition_key=self.controller.condition_key,
                metrics=metrics,
                word_outcomes=self.controller.word_outcomes,
            )
            self.app_mgr.reload_profile()

    def start_game(self) -> None:
        self._flush_partial_game_if_needed()
        self._countdown_timer.stop()
        self.canvas.countdown_text = ""
        self.pause_pages.setCurrentIndex(0)
        self.pause_overlay.setVisible(False)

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
            t = self.app_mgr.i18n.t
            QMessageBox.warning(self, t("msg_info_title"), t("game_insuff_words"))
            return

        self.controller = ctrl
        self.canvas.controller = ctrl
        self.cfg_card.setEnabled(False)
        self.cfg_card.setVisible(False)
        self._sync_game_keyboard_prefs()
        self._update_hud_labels()
        self._loop_timer.start()
        self.setFocus()

    def pause_game(self) -> None:
        if not self.controller or self.controller.is_over:
            return
        self._countdown_timer.stop()
        self.canvas.countdown_text = ""
        self.controller.set_paused(True)
        self.pause_pages.setCurrentIndex(0)
        self.pause_overlay.setVisible(True)
        self.pause_overlay.raise_()
        self.canvas.update()

    def resume_game(self) -> None:
        if not self.controller or self.controller.is_over:
            return
        self.pause_overlay.setVisible(False)
        if bool(self.app_mgr.settings.get("game_resume_countdown", True)):
            self._countdown_steps = 3
            self.canvas.countdown_text = self.app_mgr.i18n.t("game_countdown_fmt", sec=self._countdown_steps)
            self._countdown_timer.start()
            self.canvas.update()
        else:
            self.controller.set_paused(False)
        self.setFocus()

    def _on_countdown_step(self) -> None:
        self._countdown_steps -= 1
        if self._countdown_steps <= 0:
            self._countdown_timer.stop()
            self.canvas.countdown_text = ""
            if self.controller and not self.controller.is_over:
                self.controller.set_paused(False)
        else:
            self.canvas.countdown_text = self.app_mgr.i18n.t("game_countdown_fmt", sec=self._countdown_steps)
        self.canvas.update()

    def toggle_pause_menu(self) -> None:
        if not self.controller or self.controller.is_over:
            return
        if self.controller.paused:
            self.resume_game()
        else:
            self.pause_game()

    def _open_game_settings_from_pause(self) -> None:
        """Open distinct in-place Quick Settings inside Pause Overlay without losing current round!"""
        s = self.app_mgr.settings
        cur_diff = self.controller.difficulty if self.controller else (self.diff_combo.currentData() or "auto")
        d_idx = self.qs_diff_combo.findData(cur_diff)
        if d_idx >= 0:
            self.qs_diff_combo.setCurrentIndex(d_idx)
        self.qs_chk_kb.setChecked(bool(s.get("game_show_keyboard", True)))
        self.qs_chk_hand.setChecked(bool(s.get("game_show_hand", True)))
        self.qs_chk_sfx.setChecked(bool(s.get("sfx_game", True)))
        self.qs_chk_cd.setChecked(bool(s.get("game_resume_countdown", True)))
        self.pause_pages.setCurrentIndex(1)

    def _apply_in_pause_settings(self) -> None:
        new_diff = self.qs_diff_combo.currentData() or "auto"
        sfx_on = self.qs_chk_sfx.isChecked()
        self.app_mgr.update_settings({
            "game_show_keyboard": self.qs_chk_kb.isChecked(),
            "game_show_hand": self.qs_chk_hand.isChecked(),
            "sfx_correct": sfx_on,
            "sfx_error": sfx_on,
            "sfx_game": sfx_on,
            "sfx_record": sfx_on,
            "game_resume_countdown": self.qs_chk_cd.isChecked(),
        })
        if self.controller:
            self.controller.difficulty = new_diff
        d_idx = self.diff_combo.findData(new_diff)
        if d_idx >= 0:
            self.diff_combo.setCurrentIndex(d_idx)
        self._sync_game_keyboard_prefs()
        self.pause_pages.setCurrentIndex(0)
        self.setFocus()

    def quit_game(self) -> None:
        self._flush_partial_game_if_needed()
        self._loop_timer.stop()
        self._countdown_timer.stop()
        self.canvas.countdown_text = ""
        self.pause_pages.setCurrentIndex(0)
        self.pause_overlay.setVisible(False)
        self.controller = None
        self.canvas.controller = None
        self.cfg_card.setVisible(True)
        self.cfg_card.setEnabled(True)
        self._sync_game_keyboard_prefs()
        self._update_hud_labels()
        self.canvas.update()

    def on_window_deactivated(self) -> None:
        if self.controller and not self.controller.is_over and not self.controller.paused:
            self.pause_game()

    def _on_frame(self) -> None:
        if not self.controller:
            return
        self.controller.tick(0.033)
        self.game_keyboard.set_state(next_target_char=self.controller.get_guide_target_char())
        self._update_hud_labels()
        self.canvas.update()

        if self.controller.is_over:
            self._finish_game()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        mods = event.modifiers()
        if (mods & Qt.ControlModifier) and not (mods & Qt.AltModifier) and event.key() == Qt.Key_R:
            if self.controller:
                self.start_game()
            return

        if event.key() == Qt.Key_Escape and self.controller and not self.controller.is_over:
            if self.controller.paused and self.pause_pages.currentIndex() == 1:
                self.pause_pages.setCurrentIndex(0)
            else:
                self.toggle_pause_menu()
            return

        if not self.controller:
            if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
                self.start_game()
            return

        if self.controller.is_over or self.controller.paused or self._countdown_steps > 0:
            return

        if event.key() in (Qt.Key_Backspace, Qt.Key_Tab):
            if self.controller.cancel_lock():
                self.game_keyboard.set_state(next_target_char=self.controller.get_guide_target_char())
                self.canvas.update()
            return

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
        expected_before = self.controller.get_guide_target_char() or mapped_ch
        res = self.controller.handle_char(mapped_ch)
        self.game_keyboard.trigger_feedback(expected_before if res.get("hit") else mapped_ch, bool(res.get("hit")))
        self.game_keyboard.set_state(next_target_char=self.controller.get_guide_target_char())
        self._update_hud_labels()
        if res.get("completed"):
            self.app_mgr.sound.play_sfx("game", bool(s.get("sfx_game", True)))
        elif not res.get("hit"):
            self.app_mgr.sound.play_sfx("error", bool(s.get("sfx_error", True)))
        self.canvas.update()

    def _finish_game(self) -> None:
        self._loop_timer.stop()
        self.cfg_card.setVisible(True)
        self.cfg_card.setEnabled(True)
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

        t = self.app_mgr.i18n.t
        best_tag = t("res_new_record") if is_new_best else ""
        QMessageBox.information(
            self,
            t("game_over_title"),
            t(
                "game_over_body",
                score=ctrl.score,
                best=best_tag,
                words=ctrl.words_cleared,
                chars=ctrl.correct_keystrokes,
                wpm=f"{metrics.wpm:.1f}",
                acc=f"{metrics.final_accuracy:.2f}",
                combo=ctrl.max_combo,
                rx=f"{avg_rx:.0f}",
            ),
        )
