"""5 Minimal 2D Typing Games Hub with Full Pause Overlay Menu, Resume Countdown, Responsive Layout & i18n."""

from __future__ import annotations

import math
from typing import Dict, Optional, Type

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPainterPath, QPen, QResizeEvent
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
    """Arcade 2D QPainter game arena with Ruby-Red HP hearts, Power-Ups, Bosses, Particles & VFX."""

    POWERUP_STYLE = {
        # powerup_id: (icon, border_hex, light_bg_hex, dark_bg_hex)
        "heal": ("💖", "#FF2D55", "#FFE5EC", "#4A1826"),
        "slow": ("❄️", "#0EA5E9", "#E0F2FE", "#103247"),
        "bomb": ("💣", "#F97316", "#FFEDD5", "#4A2611"),
        "shield": ("🛡️", "#6366F1", "#E0E7FF", "#1E214F"),
        "fever": ("⭐", "#EAB308", "#FEF9C3", "#453710"),
    }

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setLayoutDirection(Qt.LeftToRight)
        self.setMinimumHeight(210)
        self.tokens: ThemeTokens = ThemeManager.get_tokens("light")
        self.controller: Optional[BaseGameController] = None
        self.countdown_text: str = ""

    def _is_dark(self) -> bool:
        return QColor(self.tokens.bg_surface).lightness() < 128

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        t = self.app_mgr.i18n.t

        bg_rect = QRectF(1, 1, w - 2, h - 2)
        p.setPen(QPen(QColor(self.tokens.border), 1.2))
        p.setBrush(QColor(self.tokens.bg_surface))
        p.drawRoundedRect(bg_rect, self.tokens.radius_px, self.tokens.radius_px)

        ctrl = self.controller
        if not ctrl:
            p.setPen(QColor(self.tokens.text_muted))
            p.setFont(QFont("Segoe UI", 12))
            p.drawText(QRectF(16, 16, w - 32, h - 32), Qt.AlignCenter | Qt.TextWordWrap, t("game_idle_hint"))
            return

        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(2, 2, w - 4, h - 4), self.tokens.radius_px, self.tokens.radius_px)
        p.setClipPath(clip_path)

        # --- Screen Shake Transform (on HP damage) ---
        p.save()
        if ctrl.screen_shake_timer > 0.0:
            mag = 7.0 * min(1.0, ctrl.screen_shake_timer / 0.28)
            dx = math.sin(ctrl.elapsed_sec * 62.0) * mag
            dy = math.cos(ctrl.elapsed_sec * 51.0) * mag * 0.75
            p.translate(dx, dy)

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
                danger_col = QColor("#FF3B30")
                danger_col.setAlphaF(0.45)
                p.setPen(QPen(danger_col, 1.8, Qt.DashLine))
                p.drawLine(20, int(line_y), int(w - 20), int(line_y))

            if gtype == "space_shooter" and isinstance(ctrl, SpaceShooterGame):
                tx, ty = w * 0.5, h * 0.93
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(self.tokens.accent))
                p.drawRoundedRect(QRectF(tx - 18, ty - 10, 36, 16), 6, 6)
                for lx, ly, _ in ctrl.laser_beams:
                    p.setPen(QPen(QColor(self.tokens.correct_fg), 2.5))
                    p.drawLine(int(tx), int(ty - 10), int(lx * w), int(ly * h))

            # Draw normal targets first, then boss/locked targets on top for clear readability
            ordered_targets = sorted(
                ctrl.targets,
                key=lambda tg: (1 if tg.is_boss else 0) + (2 if tg.target_id == ctrl.locked_target_id else 0),
            )
            for target in ordered_targets:
                self._draw_target_pill(p, ctrl, target, w, h)

        # --- Bomb Shockwave Ring ---
        if ctrl.shockwave_timer > 0.0:
            prog = 1.0 - min(1.0, ctrl.shockwave_timer / 0.55)
            ox, oy = ctrl.shockwave_origin[0] * w, ctrl.shockwave_origin[1] * h
            rad = 18.0 + prog * max(w, h) * 0.65
            ring_col = QColor("#FF9500")
            ring_col.setAlphaF(max(0.0, (1.0 - prog) * 0.85))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(ring_col, max(2.0, 7.0 * (1.0 - prog))))
            p.drawEllipse(QPointF(ox, oy), rad, rad)

        # --- Arcade Particles ---
        p.setPen(Qt.NoPen)
        for pt in ctrl.particles:
            ratio = max(0.0, min(1.0, pt.life / max(0.01, pt.max_life)))
            col = QColor(pt.color)
            col.setAlphaF(ratio * 0.92)
            p.setBrush(col)
            r = max(1.5, pt.size * (0.45 + 0.55 * ratio))
            p.drawEllipse(QPointF(pt.x * w, pt.y * h), r, r)

        # --- Floating Callout Texts (+score, 💖 +1 HP, ❄️ SLOW, 💣 ALL CLEAR) ---
        for ft in ctrl.floating_texts:
            alpha = min(1.0, ft.life / max(0.01, ft.max_life * 0.45))
            font_sz = max(10, int(12 * ft.scale))
            p.setFont(QFont("Segoe UI", font_sz, QFont.Bold))
            fx, fy = ft.x * w, ft.y * h
            box = QRectF(fx - 130, fy - 16, 260, 32)
            # Subtle shadow for legibility on both light & dark themes
            sh = QColor("#000000" if self._is_dark() else "#FFFFFF")
            sh.setAlphaF(alpha * 0.55)
            p.setPen(sh)
            p.drawText(box.translated(1.0, 1.0), Qt.AlignCenter, ft.text)
            col = QColor(ft.color)
            col.setAlphaF(alpha)
            p.setPen(col)
            p.drawText(box, Qt.AlignCenter, ft.text)

        p.restore()

        # --- Environmental Border & Vignette FX ---
        self._draw_env_fx(p, ctrl, w, h)

        # --- Prominent In-Canvas Arcade HUD (Ruby Hearts + Shields + Wave + Timers) ---
        self._draw_arcade_hud(p, ctrl, w, h)

        # --- Centered Wave Banner ---
        if ctrl.wave_banner_timer > 0.0:
            alpha = min(1.0, ctrl.wave_banner_timer / 0.45)
            bw, bh = 164.0, 38.0
            bx, by = (w - bw) / 2.0, h * 0.24
            bg = QColor("#1C1C1E" if not self._is_dark() else "#F2F2F7")
            bg.setAlphaF(0.78 * alpha)
            fg = QColor("#FFFFFF" if not self._is_dark() else "#1C1C1E")
            fg.setAlphaF(alpha)
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF(bx, by, bw, bh), 19, 19)
            p.setPen(fg)
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            p.drawText(QRectF(bx, by, bw, bh), Qt.AlignCenter, f"WAVE {ctrl.wave}")

        if self.countdown_text:
            overlay_col = QColor(self.tokens.bg_main)
            overlay_col.setAlphaF(0.68)
            p.fillRect(QRectF(2, 2, w - 4, h - 4), overlay_col)
            p.setPen(QColor(self.tokens.accent))
            p.setFont(QFont("Segoe UI", 22, QFont.Bold))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, self.countdown_text)

    def _draw_env_fx(self, p: QPainter, ctrl: BaseGameController, w: float, h: float) -> None:
        inset = QRectF(3.5, 3.5, w - 7.0, h - 7.0)
        rad = max(4.0, self.tokens.radius_px - 2.0)
        if ctrl.slow_time_remaining > 0.0:
            ice = QColor("#38BDF8")
            ice.setAlphaF(0.55)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(ice, 4.5))
            p.drawRoundedRect(inset, rad, rad)
        if ctrl.fever_time_remaining > 0.0 or ctrl.combo >= 10:
            gold = QColor("#F59E0B")
            gold.setAlphaF(0.50 if ctrl.fever_time_remaining > 0.0 else 0.30)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(gold, 3.5))
            p.drawRoundedRect(inset.adjusted(2, 2, -2, -2), rad, rad)
        if ctrl.heal_flash_timer > 0.0:
            a = min(1.0, ctrl.heal_flash_timer / 0.45)
            heal_col = QColor("#34C759")
            heal_col.setAlphaF(0.16 * a)
            p.setPen(Qt.NoPen)
            p.setBrush(heal_col)
            p.drawRect(QRectF(0, 0, w, h))
        if ctrl.shield_flash_timer > 0.0:
            a = min(1.0, ctrl.shield_flash_timer / 0.40)
            sh_col = QColor("#0A84FF")
            sh_col.setAlphaF(0.18 * a)
            p.setPen(Qt.NoPen)
            p.setBrush(sh_col)
            p.drawRect(QRectF(0, 0, w, h))
        if ctrl.damage_flash_timer > 0.0:
            a = min(1.0, ctrl.damage_flash_timer / 0.45)
            dmg_fill = QColor("#FF3B30")
            dmg_fill.setAlphaF(0.22 * a)
            p.setPen(Qt.NoPen)
            p.setBrush(dmg_fill)
            p.drawRect(QRectF(0, 0, w, h))
            dmg_border = QColor("#FF3B30")
            dmg_border.setAlphaF(0.85 * a)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(dmg_border, 6.0))
            p.drawRoundedRect(inset, rad, rad)

    def _draw_heart(self, p: QPainter, cx: float, cy: float, size: float, filled: bool) -> None:
        path = QPainterPath()
        s = size * 0.5
        path.moveTo(cx, cy + s * 0.85)
        path.cubicTo(cx - s * 1.25, cy + s * 0.15, cx - s * 1.15, cy - s * 0.88, cx, cy - s * 0.25)
        path.cubicTo(cx + s * 1.15, cy - s * 0.88, cx + s * 1.25, cy + s * 0.15, cx, cy + s * 0.85)
        if filled:
            p.setPen(QPen(QColor("#C81E1E"), 1.3))
            p.setBrush(QColor("#FF3B30"))
            p.drawPath(path)
            # Glossy highlight dot
            p.setPen(Qt.NoPen)
            hi = QColor("#FFFFFF")
            hi.setAlphaF(0.55)
            p.setBrush(hi)
            p.drawEllipse(QPointF(cx - s * 0.34, cy - s * 0.24), s * 0.20, s * 0.15)
        else:
            empty_pen = QColor("#8E8E93")
            empty_pen.setAlphaF(0.45)
            empty_fill = QColor("#8E8E93")
            empty_fill.setAlphaF(0.10)
            p.setPen(QPen(empty_pen, 1.2))
            p.setBrush(empty_fill)
            p.drawPath(path)

    def _draw_arcade_hud(self, p: QPainter, ctrl: BaseGameController, w: float, _h: float) -> None:
        dark = self._is_dark()
        pill_bg = QColor("#1C1C1E" if dark else "#FFFFFF")
        pill_bg.setAlphaF(0.84)
        pill_border = QColor(self.tokens.border)

        # --- Top-Left: Ruby-Red Vector Hearts + Shields ---
        if ctrl.GAME_TYPE != "typing_race":
            max_hp = max(1, ctrl.max_lives)
            heart_step = 20.0
            hp_w = 18.0 + max_hp * heart_step + (ctrl.shield_charges * 22.0)
            hp_rect = QRectF(12.0, 10.0, hp_w, 30.0)
            p.setPen(QPen(pill_border, 1.0))
            p.setBrush(pill_bg)
            p.drawRoundedRect(hp_rect, 15.0, 15.0)

            pulse = 1.0
            if ctrl.lives == 1 and not ctrl.is_over:
                pulse = 1.0 + 0.16 * abs(math.sin(ctrl.elapsed_sec * 8.0))

            hx = hp_rect.left() + 19.0
            hy = hp_rect.center().y()
            for i in range(max_hp):
                is_filled = i < ctrl.lives
                sz = 15.0 * (pulse if (is_filled and ctrl.lives == 1) else 1.0)
                self._draw_heart(p, hx + i * heart_step, hy, sz, is_filled)

            if ctrl.shield_charges > 0:
                sx = hx + max_hp * heart_step + 4.0
                p.setFont(QFont("Segoe UI", 11, QFont.Bold))
                p.setPen(QColor("#0A84FF"))
                for s_idx in range(ctrl.shield_charges):
                    p.drawText(QRectF(sx + s_idx * 20.0 - 8, hy - 10, 20, 20), Qt.AlignCenter, "🛡")

        # --- Top-Right: Wave + Active Power-Up Timer Pills ---
        badges = [(f"WAVE {ctrl.wave}", "#007AFF" if not dark else "#0A84FF", "#FFFFFF")]
        if ctrl.slow_time_remaining > 0.0:
            badges.append((f"❄ {ctrl.slow_time_remaining:.1f}s", "#0EA5E9", "#FFFFFF"))
        if ctrl.fever_time_remaining > 0.0:
            badges.append((f"★ 2× {ctrl.fever_time_remaining:.1f}s", "#D97706", "#FFFFFF"))
        elif ctrl.combo >= 10:
            mult = "2×" if ctrl.combo >= 20 else "1.5×"
            badges.append((f"🔥 {mult}", "#F59E0B", "#FFFFFF"))

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        fm = p.fontMetrics()
        rx = w - 12.0
        for text, bg_hex, fg_hex in badges:
            bw = float(fm.horizontalAdvance(text)) + 18.0
            rect = QRectF(rx - bw, 11.0, bw, 26.0)
            bcol = QColor(bg_hex)
            bcol.setAlphaF(0.90)
            p.setPen(Qt.NoPen)
            p.setBrush(bcol)
            p.drawRoundedRect(rect, 13.0, 13.0)
            p.setPen(QColor(fg_hex))
            p.drawText(rect, Qt.AlignCenter, text)
            rx -= bw + 6.0

    def _draw_race(self, p: QPainter, ctrl: TypingRaceGame, w: float, h: float) -> None:
        t = self.app_mgr.i18n.t
        track_left, track_w = 40.0, max(120.0, w - 80.0)
        for idx, (label, prog, col) in enumerate([
            (t("game_race_player", kph=int(ctrl.current_speed_kph)), ctrl.player_progress, QColor(self.tokens.accent)),
            (t("game_race_ghost"), ctrl.ghost_progress, QColor(self.tokens.text_muted)),
        ]):
            ly = 62.0 + idx * 68.0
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
        if t.shake_timer > 0.0:
            cx += math.sin(t.shake_timer * 75.0) * 5.0
        is_locked = (ctrl.locked_target_id == t.target_id)
        scale = t.scale if ctrl.GAME_TYPE == "balloon_pop" else (1.08 if t.is_boss else 1.0)
        dark = self._is_dark()

        font_word = QFont("Segoe UI", int(13 * scale), QFont.Bold)
        font_gloss = QFont("Segoe UI", 9)
        p.setFont(font_word)
        fm = p.fontMetrics()

        pu_meta = self.POWERUP_STYLE.get(t.powerup)
        prefix_str = f"{pu_meta[0]} " if pu_meta else ("👑 " if t.is_boss else "")
        prefix_w = fm.horizontalAdvance(prefix_str) if prefix_str else 0

        done_w = fm.horizontalAdvance(t.completed_part)
        cur_w = fm.horizontalAdvance(t.current_char)
        rem_w = fm.horizontalAdvance(t.remaining_part)
        total_txt_w = prefix_w + done_w + cur_w + rem_w

        p.setFont(font_gloss)
        gfm = p.fontMetrics()
        gloss_w = gfm.horizontalAdvance(t.meaning) if t.meaning else 0

        box_w = max(86.0 * scale, float(max(total_txt_w, gloss_w)) + 28.0)
        box_h = (54.0 if t.meaning else 40.0) * scale + (6.0 if t.is_boss else 0.0)
        # Clamp inside canvas horizontally so long words/translations NEVER clip at screen edges!
        cx = max(box_w / 2.0 + 8.0, min(w - box_w / 2.0 - 8.0, cx))
        rect = QRectF(cx - box_w / 2.0, cy - box_h / 2.0, box_w, box_h)

        if t.is_boss:
            border_col = QColor("#F59E0B" if not is_locked else "#D97706")
            fill_col = QColor("#422006" if dark else "#FEF3C7")
            pen_w = 3.0 if is_locked else 2.2
        elif pu_meta:
            border_col = QColor(pu_meta[1])
            fill_col = QColor(pu_meta[3] if dark else pu_meta[2])
            pen_w = 2.8 if is_locked else 2.0
        else:
            border_col = QColor(self.tokens.accent if is_locked else self.tokens.border)
            fill_col = QColor(self.tokens.accent_soft if is_locked else self.tokens.bg_elevated)
            pen_w = 2.6 if is_locked else 1.2

        p.setPen(QPen(border_col, pen_w))
        p.setBrush(fill_col)
        radius = (box_h / 2.0) if ctrl.GAME_TYPE == "balloon_pop" else 11.0
        p.drawRoundedRect(rect, radius, radius)

        tx = cx - total_txt_w / 2.0
        ty = cy + (fm.ascent() / 2.0) - (7.0 if t.meaning else 3.0)

        p.setFont(font_word)
        if prefix_str:
            p.setPen(border_col)
            p.drawText(int(tx), int(ty), prefix_str)
            tx += prefix_w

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

        # Boss mini progress bar along bottom edge
        if t.is_boss and len(t.word) > 0:
            prog = t.typed_len / float(len(t.word))
            bar_w = rect.width() - 18.0
            bar_x = rect.left() + 9.0
            bar_y = rect.bottom() - 6.0
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#00000033" if not dark else "#FFFFFF33"))
            p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, 3.5), 1.7, 1.7)
            if prog > 0.0:
                p.setBrush(QColor("#F59E0B"))
                p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w * prog, 3.5), 1.7, 1.7)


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
        self.scope_combo = make_adaptive_combo(self, 16)
        self._scope_items = [
            ("scope_full", "full"),
            ("scope_home_base8", "home_base8"),
            ("scope_home", "home"),
            ("scope_top_base8", "top_base8"),
            ("scope_top", "top"),
            ("scope_bottom_base8", "bottom_base8"),
            ("scope_bottom", "bottom"),
            ("scope_center6", "center_reach"),
            ("scope_home_top", "home_top"),
            ("scope_home_bottom", "home_bottom"),
            ("scope_special", "turkish_special"),
            ("scope_weak", "weak_focus"),
            ("scope_left", "left_hand"),
            ("scope_right", "right_hand"),
        ]
        for _, code in self._scope_items:
            self.scope_combo.addItem("", code)
        self.scope_combo.currentIndexChanged.connect(self._update_best_score_label)

        self.lbl_diff = QLabel()
        self.diff_combo = make_adaptive_combo(self, 10)
        self._diff_items = [
            ("diff_auto", "auto"),
            ("diff_easy", "easy"),
            ("diff_normal", "normal"),
            ("diff_hard", "hard"),
            ("diff_expert", "expert"),
        ]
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

        # Inline Game-Specific Quick Options (Countdown & Game SFX directly inside Games menu)
        self.chk_g_cd = QCheckBox()
        self.chk_g_cd.setFocusPolicy(Qt.NoFocus)
        self.chk_g_cd.toggled.connect(self._on_inline_game_opt_changed)
        self.chk_g_sfx = QCheckBox()
        self.chk_g_sfx.setFocusPolicy(Qt.NoFocus)
        self.chk_g_sfx.toggled.connect(self._on_inline_game_opt_changed)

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
        self.hud_lives.setStyleSheet("font-weight: 700; color: #FF3B30;")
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
            self.cfg_grid.addWidget(self.chk_g_cd, 3, 0, 1, 2)
            self.cfg_grid.addWidget(self.chk_g_sfx, 3, 2, 1, 2)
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
            self.cfg_grid.addWidget(self.chk_g_cd, 2, 0, 1, 3)
            self.cfg_grid.addWidget(self.chk_g_sfx, 2, 3, 1, 3)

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
        self.chk_g_cd.setText(t("chk_resume_cd"))
        self.chk_g_sfx.setText(t("chk_sfx"))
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

    def _on_inline_game_opt_changed(self) -> None:
        sfx_on = self.chk_g_sfx.isChecked()
        self.app_mgr.update_settings({
            "game_resume_countdown": self.chk_g_cd.isChecked(),
            "sfx_game": sfx_on,
            "sfx_correct": sfx_on,
            "sfx_error": sfx_on,
            "sfx_record": sfx_on,
        })

    def refresh(self) -> None:
        s = self.app_mgr.settings
        self.canvas.tokens = ThemeManager.get_tokens(s.get("theme", "light"))
        self.chk_g_cd.blockSignals(True)
        self.chk_g_sfx.blockSignals(True)
        self.chk_g_cd.setChecked(bool(s.get("game_resume_countdown", True)))
        self.chk_g_sfx.setChecked(bool(s.get("sfx_game", True)))
        self.chk_g_cd.blockSignals(False)
        self.chk_g_sfx.blockSignals(False)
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
            self.hud_lives.setText(t("game_hud_lives", val="♥" * 5))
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
        hearts_str = ("♥" * max(0, c.lives)) + ("♡" * max(0, c.max_lives - c.lives))
        if c.shield_charges > 0:
            hearts_str += " " + ("🛡" * c.shield_charges)
        self.hud_lives.setText(f"{t('game_hud_lives', val=hearts_str)} · W{c.wave}")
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

        self.app_mgr.sound.play_key(
            s.get("key_sound_theme", "silent"),
            volume=int(s.get("key_sound_volume", 80)),
        )
        expected_before = self.controller.get_guide_target_char() or mapped_ch
        res = self.controller.handle_char(mapped_ch)
        self.game_keyboard.trigger_feedback(expected_before, bool(res.get("hit")), typed_char=mapped_ch)
        self.game_keyboard.set_state(next_target_char=self.controller.get_guide_target_char())
        self._update_hud_labels()
        if res.get("completed"):
            self.app_mgr.sound.play_sfx("game", bool(s.get("sfx_game", True)))
        elif not res.get("hit"):
            self.app_mgr.sound.play_sfx(
                "error",
                bool(s.get("sfx_error", True)),
                volume=int(s.get("error_sound_volume", 70)),
                theme=str(s.get("error_sound_theme", "buzz")),
            )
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
