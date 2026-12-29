"""Localized Key Detail Dialog, Local Profile Manager Dialog, First-Run Setup & 7-Step Keyboard Wizard."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.i18n import SUPPORTED_LANGUAGES
from core.mastery_engine import MASTERY_BADGES
from core.session_manager import AppSessionManager
from ui.themes.theme_manager import ThemeManager
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width


class KeyDetailDialog(QDialog):
    """Fully localized individual key detailed inspection & focused practice launcher."""

    startFocusedKeyPractice = Signal(str)

    def __init__(self, app_mgr: AppSessionManager, target_char: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.target_char = target_char
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("key_modal_title", key=target_char))
        self.setMinimumWidth(460)

        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        st = cmap.get(target_char, {
            "attempts": 0, "correct": 0, "errors": 0, "accuracy": 0.0,
            "mean_ms": 0.0, "median_ms": 0.0, "mastery_level": "unlearned",
            "mastery_score": 0.0, "last_practiced_at": "-",
        })
        d7 = self.app_mgr.repo.get_char_period_delta(self.app_mgr.profile_id, target_char, days=7)
        d30 = self.app_mgr.repo.get_char_period_delta(self.app_mgr.profile_id, target_char, days=30)
        conf = self.app_mgr.repo.get_confusion_pairs(self.app_mgr.profile_id, expected_char=target_char, limit=4)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        badge = MASTERY_BADGES.get(st["mastery_level"], "·")
        lvl_lbl = t(f"legend_{st['mastery_level']}")
        hdr = QLabel(t("kd_header_fmt", key=target_char, level=lvl_lbl, badge=badge))
        hdr.setWordWrap(True)
        hdr.setStyleSheet("font-size: 17px; font-weight: bold;")
        root.addWidget(hdr)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(14, 12, 14, 12)
        grid.setSpacing(8)

        conf_str = (
            ", ".join(f"'{c['typed_char']}' ({t('count_unit', n=c['count'])})" for c in conf)
            if conf else t("kd_conf_none")
        )
        rows = [
            (t("kd_attempts"), t("kd_attempts_val", att=st["attempts"], ok=st["correct"], err=st["errors"])),
            (t("kd_acc"), f"{float(st['accuracy']):.2f}%"),
            (t("kd_reaction"), f"{st['mean_ms']} ms  /  {st['median_ms']} ms"),
            (t("kd_score"), f"{st['mastery_score']} / 100"),
            (t("kd_confused"), conf_str),
            (t("kd_7d"), t("kd_trend_val", att=d7["attempts"], acc=f"{float(d7['accuracy']):.2f}", delta=f"{float(d7['acc_delta']):+.2f}")),
            (t("kd_30d"), t("kd_trend_val", att=d30["attempts"], acc=f"{float(d30['accuracy']):.2f}", delta=f"{float(d30['acc_delta']):+.2f}")),
            (t("kd_last"), str(st.get("last_practiced_at") or "-")),
        ]
        for idx, (k_txt, v_txt) in enumerate(rows):
            lk = QLabel(k_txt)
            lk.setStyleSheet("font-weight: 600;")
            lv = QLabel(v_txt)
            lv.setWordWrap(True)
            grid.addWidget(lk, idx, 0)
            grid.addWidget(lv, idx, 1)

        root.addWidget(card)

        btn_row = QHBoxLayout()
        focus_btn = QPushButton(t("focus_this_key"))
        focus_btn.setObjectName("PrimaryBtn")
        focus_btn.clicked.connect(self._launch_focus)
        close_btn = QPushButton(t("btn_close"))
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(focus_btn)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

    def _launch_focus(self) -> None:
        self.startFocusedKeyPractice.emit(self.target_char)
        self.accept()


class ProfileManagerDialog(QDialog):
    """
    Complete offline local user profile manager:
    - Add user, Switch user, Rename user, Export per-user backup, Delete user with confirmation.
    """

    profileChanged = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setMinimumSize(520, 380)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        self.hdr_lbl = QLabel()
        self.hdr_lbl.setWordWrap(True)
        self.hdr_lbl.setStyleSheet("font-weight: 600;")
        root.addWidget(self.hdr_lbl)

        self.prof_list = QListWidget()
        root.addWidget(self.prof_list, 1)

        add_row = QHBoxLayout()
        self.new_name_edit = QLineEdit()
        self.btn_add = QPushButton()
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.clicked.connect(self._add_profile)
        add_row.addWidget(self.new_name_edit, 1)
        add_row.addWidget(self.btn_add)
        root.addLayout(add_row)

        act_row = QHBoxLayout()
        self.btn_switch = QPushButton()
        self.btn_switch.setObjectName("PrimaryBtn")
        self.btn_switch.clicked.connect(self._switch_selected)
        self.btn_rename = QPushButton()
        self.btn_rename.clicked.connect(self._rename_selected)
        self.btn_backup = QPushButton()
        self.btn_backup.clicked.connect(self._backup_selected)
        self.btn_delete = QPushButton()
        self.btn_delete.setObjectName("DangerBtn")
        self.btn_delete.clicked.connect(self._delete_selected)
        self.btn_close = QPushButton()
        self.btn_close.clicked.connect(self.accept)

        for b in (self.btn_switch, self.btn_rename, self.btn_backup, self.btn_delete, self.btn_close):
            act_row.addWidget(b)
        root.addLayout(act_row)

        self.retranslate_ui()
        self._reload_list()

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("prof_dlg_title"))
        self.hdr_lbl.setText(t("prof_list_hdr"))
        self.new_name_edit.setPlaceholderText(t("prof_name_placeholder"))
        self.btn_add.setText(t("btn_prof_add"))
        self.btn_switch.setText(t("btn_prof_switch"))
        self.btn_rename.setText(t("btn_prof_rename"))
        self.btn_backup.setText(t("btn_prof_backup"))
        self.btn_delete.setText(t("btn_prof_delete"))
        self.btn_close.setText(t("btn_close"))

    def _reload_list(self) -> None:
        self.prof_list.clear()
        cur_id = self.app_mgr.profile_id
        for p in self.app_mgr.repo.list_profiles():
            active_tag = " ★" if int(p["id"]) == cur_id else ""
            it = QListWidgetItem(f"{p['name']}{active_tag}   (Stage {p['current_stage']})")
            it.setData(Qt.UserRole, int(p["id"]))
            it.setData(Qt.UserRole + 1, p["name"])
            self.prof_list.addItem(it)
            if int(p["id"]) == cur_id:
                self.prof_list.setCurrentItem(it)

    def _selected_id_and_name(self):
        it = self.prof_list.currentItem()
        if not it:
            return None, ""
        return int(it.data(Qt.UserRole)), str(it.data(Qt.UserRole + 1))

    def _add_profile(self) -> None:
        name = self.new_name_edit.text().strip()
        if not name:
            return
        try:
            p = self.app_mgr.repo.create_profile(name, {"ui_language": self.app_mgr.i18n.current_lang})
            self.app_mgr.switch_profile(int(p["id"]))
            self.new_name_edit.clear()
            self._reload_list()
            self.profileChanged.emit()
        except Exception as e:
            QMessageBox.warning(self, self.app_mgr.i18n.t("msg_info_title"), str(e))

    def _switch_selected(self) -> None:
        pid, _ = self._selected_id_and_name()
        if pid is not None:
            self.app_mgr.switch_profile(pid)
            self._reload_list()
            self.profileChanged.emit()
            self.accept()

    def _rename_selected(self) -> None:
        pid, old_name = self._selected_id_and_name()
        if pid is None:
            return
        new_name, ok = QInputDialog.getText(self, self.app_mgr.i18n.t("btn_prof_rename"), "", text=old_name)
        if ok and new_name.strip():
            try:
                self.app_mgr.repo.rename_profile(pid, new_name.strip())
                self.app_mgr.reload_profile()
                self._reload_list()
                self.profileChanged.emit()
            except Exception as e:
                QMessageBox.warning(self, self.app_mgr.i18n.t("msg_info_title"), str(e))

    def _backup_selected(self) -> None:
        pid, uname = self._selected_id_and_name()
        if pid is None:
            return
        fp, _ = QFileDialog.getSaveFileName(self, "", f"profile_{uname}_backup.json", "JSON (*.json)")
        if fp:
            out = self.app_mgr.repo.export_profile_backup(pid, Path(fp))
            QMessageBox.information(self, self.app_mgr.i18n.t("msg_info_title"), self.app_mgr.i18n.t("msg_backup_saved", path=str(out)))

    def _delete_selected(self) -> None:
        t = self.app_mgr.i18n.t
        pid, uname = self._selected_id_and_name()
        if pid is None:
            return
        if len(self.app_mgr.repo.list_profiles()) <= 1:
            QMessageBox.warning(self, t("msg_info_title"), t("prof_cannot_del_last"))
            return
        ans = QMessageBox.question(
            self,
            t("prof_confirm_del_title"),
            t("prof_confirm_del_body", name=uname),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            next_id = self.app_mgr.repo.delete_profile(pid)
            self.app_mgr.switch_profile(next_id)
            self._reload_list()
            self.profileChanged.emit()


class KeyboardSetupWizardDialog(QDialog):
    """
    Interactive 4-Step Guided Keyboard Setup Wizard (One step at a time, zero wall of text):
    - Step 1: Left & Right Shift key check (verifies live keyboard capture)
    - Step 2: Physical ANSI (104) vs ISO (105, extra key right of Left Shift) check
    - Step 3: Turkish Input Mode check (press ';' right of 'L' or pick directly)
    - Step 4: Final review & Save
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setMinimumSize(640, 480)
        self.setFocusPolicy(Qt.StrongFocus)

        self.lshift_ok = False
        self.rshift_ok = False
        self.iso_step_done = False
        self.tr_verify_done = False

        self.detected_phys: str = self.app_mgr.settings.get("physical_keyboard", "ansi")
        self.detected_imode: str = self.app_mgr.settings.get("input_mode", "internal_tr_q")
        self._step_idx: int = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        # --- Top Step Indicator Pills (1 -> 2 -> 3 -> 4) ---
        step_bar = QHBoxLayout()
        step_bar.setSpacing(8)
        self._step_pills: list[QLabel] = []
        for _ in range(4):
            pill = QLabel()
            pill.setAlignment(Qt.AlignCenter)
            pill.setMinimumHeight(28)
            self._step_pills.append(pill)
            step_bar.addWidget(pill, 1)
        root.addLayout(step_bar)

        # --- Stacked One-Step-at-a-Time Pages ---
        self.pages = QStackedWidget(self)
        root.addWidget(self.pages, 1)

        # Page 0 (Step 1): Shift Key Detection Check
        p1 = QFrame()
        p1.setObjectName("Card")
        p1_l = QVBoxLayout(p1)
        p1_l.setContentsMargins(20, 18, 20, 18)
        p1_l.setSpacing(14)
        self.p1_title = QLabel()
        self.p1_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.p1_desc = QLabel()
        self.p1_desc.setWordWrap(True)
        shift_row = QHBoxLayout()
        shift_row.setSpacing(12)
        self.lbl_lshift_pill = QLabel()
        self.lbl_lshift_pill.setAlignment(Qt.AlignCenter)
        self.lbl_lshift_pill.setMinimumHeight(54)
        self.lbl_rshift_pill = QLabel()
        self.lbl_rshift_pill.setAlignment(Qt.AlignCenter)
        self.lbl_rshift_pill.setMinimumHeight(54)
        shift_row.addWidget(self.lbl_lshift_pill, 1)
        shift_row.addWidget(self.lbl_rshift_pill, 1)
        self.p1_live_lbl = QLabel("")
        self.p1_live_lbl.setAlignment(Qt.AlignCenter)
        self.p1_live_lbl.setWordWrap(True)
        p1_l.addWidget(self.p1_title)
        p1_l.addWidget(self.p1_desc)
        p1_l.addLayout(shift_row)
        p1_l.addWidget(self.p1_live_lbl)
        p1_l.addStretch(1)
        self.pages.addWidget(p1)

        # Page 1 (Step 2): ANSI vs ISO Physical Keyboard Check
        p2 = QFrame()
        p2.setObjectName("Card")
        p2_l = QVBoxLayout(p2)
        p2_l.setContentsMargins(20, 16, 20, 16)
        p2_l.setSpacing(10)
        self.p2_title = QLabel()
        self.p2_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.p2_desc = QLabel()
        self.p2_desc.setWordWrap(True)
        iso_btn_row = QHBoxLayout()
        iso_btn_row.setSpacing(10)
        self.btn_choose_ansi = QPushButton()
        self.btn_choose_ansi.setMinimumHeight(42)
        self.btn_choose_ansi.clicked.connect(lambda: self._set_physical_choice("ansi", auto_next=True))
        self.btn_choose_iso = QPushButton()
        self.btn_choose_iso.setMinimumHeight(42)
        self.btn_choose_iso.clicked.connect(lambda: self._set_physical_choice("iso", auto_next=True))
        iso_btn_row.addWidget(self.btn_choose_ansi, 1)
        iso_btn_row.addWidget(self.btn_choose_iso, 1)
        self.p2_live_lbl = QLabel("")
        self.p2_live_lbl.setWordWrap(True)
        self.p2_live_lbl.setAlignment(Qt.AlignCenter)
        p2_l.addWidget(self.p2_title)
        p2_l.addWidget(self.p2_desc)
        p2_l.addLayout(iso_btn_row)
        p2_l.addWidget(self.p2_live_lbl)
        p2_l.addStretch(1)
        self.pages.addWidget(p2)

        # Page 2 (Step 3): Turkish Input Mode Check
        p3 = QFrame()
        p3.setObjectName("Card")
        p3_l = QVBoxLayout(p3)
        p3_l.setContentsMargins(20, 16, 20, 16)
        p3_l.setSpacing(10)
        self.p3_title = QLabel()
        self.p3_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.p3_desc = QLabel()
        self.p3_desc.setWordWrap(True)
        im_btn_row = QHBoxLayout()
        im_btn_row.setSpacing(10)
        self.btn_choose_internal = QPushButton()
        self.btn_choose_internal.setMinimumHeight(40)
        self.btn_choose_internal.clicked.connect(lambda: self._set_imode_choice("internal_tr_q", auto_next=True))
        self.btn_choose_os = QPushButton()
        self.btn_choose_os.setMinimumHeight(40)
        self.btn_choose_os.clicked.connect(lambda: self._set_imode_choice("os_native", auto_next=True))
        im_btn_row.addWidget(self.btn_choose_internal, 1)
        im_btn_row.addWidget(self.btn_choose_os, 1)
        self.detect_feedback_lbl = QLabel("")
        self.detect_feedback_lbl.setWordWrap(True)
        self.detect_feedback_lbl.setAlignment(Qt.AlignCenter)
        p3_l.addWidget(self.p3_title)
        p3_l.addWidget(self.p3_desc)
        p3_l.addLayout(im_btn_row)
        p3_l.addWidget(self.detect_feedback_lbl)
        p3_l.addStretch(1)
        self.pages.addWidget(p3)

        # Page 3 (Step 4): Review & Confirm
        p4 = QFrame()
        p4.setObjectName("Card")
        p4_l = QVBoxLayout(p4)
        p4_l.setContentsMargins(20, 16, 20, 16)
        p4_l.setSpacing(10)
        self.p4_title = QLabel()
        self.p4_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        c_grid = QGridLayout()
        c_grid.setSpacing(8)
        self.lbl_phys = QLabel()
        self.phys_combo = make_adaptive_combo(self, 18)
        self.lbl_imode = QLabel()
        self.imode_combo = make_adaptive_combo(self, 20)
        self.ansi_note_lbl = QLabel()
        self.ansi_note_lbl.setWordWrap(True)
        c_grid.addWidget(self.lbl_phys, 0, 0)
        c_grid.addWidget(self.phys_combo, 0, 1)
        c_grid.addWidget(self.lbl_imode, 1, 0)
        c_grid.addWidget(self.imode_combo, 1, 1)
        p4_l.addWidget(self.p4_title)
        p4_l.addLayout(c_grid)
        p4_l.addWidget(self.ansi_note_lbl)
        p4_l.addStretch(1)
        self.pages.addWidget(p4)

        # Live Themed Visual Keyboard Preview (always synced to current step!)
        self.wiz_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.wiz_kb.setMaximumHeight(175)
        self.wiz_kb.set_theme(self.app_mgr.settings.get("theme", "light"))
        self.wiz_kb.configure(
            physical_type=self.detected_phys,
            color_mode="mono",
            dashboard_full_active=False,
            show_finger_guide=False,
        )
        root.addWidget(self.wiz_kb)

        # --- Bottom Navigation Bar ---
        bot_row = QHBoxLayout()
        self.btn_skip = QPushButton()
        self.btn_skip.clicked.connect(self.reject)
        self.btn_prev = QPushButton()
        self.btn_prev.clicked.connect(self._go_prev)
        self.btn_next = QPushButton()
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.clicked.connect(self._go_next)
        self.btn_finish = QPushButton()
        self.btn_finish.setObjectName("PrimaryBtn")
        self.btn_finish.clicked.connect(self._save_and_close)

        for b in (
            self.btn_choose_ansi,
            self.btn_choose_iso,
            self.btn_choose_internal,
            self.btn_choose_os,
            self.btn_skip,
            self.btn_prev,
            self.btn_next,
            self.btn_finish,
        ):
            b.setAutoDefault(False)
            b.setDefault(False)
            b.setFocusPolicy(Qt.NoFocus)
        self.phys_combo.setFocusPolicy(Qt.NoFocus)
        self.imode_combo.setFocusPolicy(Qt.NoFocus)

        bot_row.addWidget(self.btn_skip)
        bot_row.addStretch(1)
        bot_row.addWidget(self.btn_prev)
        bot_row.addWidget(self.btn_next)
        bot_row.addWidget(self.btn_finish)
        root.addLayout(bot_row)

        self.retranslate_ui()
        self._go_to_step(0)
        self.setFocus()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.activateWindow()
        self.setFocus(Qt.ActiveWindowFocusReason)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("wiz_title"))
        self.p1_title.setText(t("wiz_step1_title"))
        self.p1_desc.setText(t("wiz_step1_desc"))
        self.p2_title.setText(t("wiz_step2_title"))
        self.p2_desc.setText(t("wiz_step2_desc"))
        self.p3_title.setText(t("wiz_step3_title"))
        self.p3_desc.setText(t("wiz_step3_desc"))
        self.p4_title.setText(t("wiz_step4_title"))

        self.btn_choose_ansi.setText(t("wiz_btn_ansi"))
        self.btn_choose_iso.setText(t("wiz_btn_iso"))
        self.btn_choose_internal.setText(t("imode_internal"))
        self.btn_choose_os.setText(t("imode_os"))
        self.lbl_phys.setText(t("set_phys_kb"))
        self.lbl_imode.setText(t("set_imode"))
        self.ansi_note_lbl.setText(t("wiz_ansi_note"))
        self.btn_skip.setText(t("wiz_btn_skip"))
        self.btn_prev.setText(t("wiz_btn_prev"))
        self.btn_next.setText(t("wiz_btn_next"))
        self.btn_finish.setText(t("wiz_btn_finish"))

        self.phys_combo.clear()
        self.phys_combo.addItem(t("phys_ansi"), "ansi")
        self.phys_combo.addItem(t("phys_iso"), "iso")
        self.phys_combo.setCurrentIndex(1 if self.detected_phys == "iso" else 0)
        refresh_combo_popup_width(self.phys_combo)

        self.imode_combo.clear()
        self.imode_combo.addItem(t("imode_internal"), "internal_tr_q")
        self.imode_combo.addItem(t("imode_os"), "os_native")
        self.imode_combo.setCurrentIndex(1 if self.detected_imode == "os_native" else 0)
        refresh_combo_popup_width(self.imode_combo)
        self._refresh_step_ui()

    def _go_to_step(self, idx: int) -> None:
        self._step_idx = max(0, min(3, idx))
        self.pages.setCurrentIndex(self._step_idx)
        self._refresh_step_ui()
        self.setFocus()

    def _go_prev(self) -> None:
        self._go_to_step(self._step_idx - 1)

    def _go_next(self) -> None:
        self._go_to_step(self._step_idx + 1)

    def _refresh_step_ui(self) -> None:
        t = self.app_mgr.i18n.t
        tokens = ThemeManager.get_tokens(self.app_mgr.settings.get("theme", "light"))
        done_flags = [self.lshift_ok and self.rshift_ok, self.iso_step_done, self.tr_verify_done, False]
        step_names = [t("wiz_pill_1"), t("wiz_pill_2"), t("wiz_pill_3"), t("wiz_pill_4")]

        for i, pill in enumerate(self._step_pills):
            if i == self._step_idx:
                pill.setText(f"● {step_names[i]}")
                pill.setStyleSheet(
                    f"background-color: {tokens.accent_soft}; color: {tokens.accent}; "
                    f"border: 1px solid {tokens.accent}; border-radius: 7px; font-weight: 700; font-size: 12px;"
                )
            elif done_flags[i] or i < self._step_idx:
                pill.setText(f"✓ {step_names[i]}")
                pill.setStyleSheet(
                    f"background-color: {tokens.bg_elevated}; color: {tokens.correct_fg}; "
                    f"border: 1px solid {tokens.border}; border-radius: 7px; font-weight: 600; font-size: 12px;"
                )
            else:
                pill.setText(step_names[i])
                pill.setStyleSheet(
                    f"background-color: {tokens.bg_surface}; color: {tokens.text_muted}; "
                    f"border: 1px solid {tokens.border}; border-radius: 7px; font-size: 12px;"
                )

        # Update Step 1 Shift status cards
        def _style_shift(lbl: QLabel, text: str, ok: bool) -> None:
            if ok:
                lbl.setText(f"✓ {text}")
                lbl.setStyleSheet(
                    f"background-color: {tokens.bg_elevated}; color: {tokens.correct_fg}; "
                    f"border: 1.5px solid {tokens.correct_fg}; border-radius: 8px; font-size: 14px; font-weight: 700;"
                )
            else:
                lbl.setText(text)
                lbl.setStyleSheet(
                    f"background-color: {tokens.bg_elevated}; color: {tokens.text_secondary}; "
                    f"border: 1px solid {tokens.border}; border-radius: 8px; font-size: 14px; font-weight: 600;"
                )

        _style_shift(self.lbl_lshift_pill, t("wiz_lshift_box"), self.lshift_ok)
        _style_shift(self.lbl_rshift_pill, t("wiz_rshift_box"), self.rshift_ok)

        self.btn_prev.setVisible(self._step_idx > 0)
        self.btn_next.setVisible(self._step_idx < 3)
        self.btn_finish.setVisible(self._step_idx == 3)

        # Sync live preview keyboard highlight to current step
        self.wiz_kb.set_theme(self.app_mgr.settings.get("theme", "light"))
        self.wiz_kb.configure(physical_type=("iso" if self._step_idx == 1 else self.detected_phys))
        if self._step_idx == 1:
            self.wiz_kb.set_state(next_target_char="<")
        elif self._step_idx == 2:
            self.wiz_kb.set_state(next_target_char="ş")
        else:
            self.wiz_kb.set_state(next_target_char=None)

    def _set_physical_choice(self, phys: str, auto_next: bool = False) -> None:
        self.detected_phys = phys
        self.iso_step_done = True
        self.phys_combo.setCurrentIndex(1 if phys == "iso" else 0)
        self.p2_live_lbl.setText(
            f"✓ {self.app_mgr.i18n.t('phys_iso' if phys == 'iso' else 'phys_ansi')}"
        )
        if auto_next and self._step_idx == 1:
            self._go_to_step(2)
        else:
            self._refresh_step_ui()
        self.setFocus()

    def _set_imode_choice(self, imode: str, auto_next: bool = False) -> None:
        self.detected_imode = imode
        self.tr_verify_done = True
        self.imode_combo.setCurrentIndex(1 if imode == "os_native" else 0)
        self.detect_feedback_lbl.setText(
            self.app_mgr.i18n.t("wiz_detected_os_tr" if imode == "os_native" else "wiz_detected_internal")
        )
        if auto_next and self._step_idx == 2:
            self._go_to_step(3)
        else:
            self._refresh_step_ui()
        self.setFocus()

    @staticmethod
    def _detect_shift_side(sc: int, vk: int) -> Optional[str]:
        """Reliably distinguish Left vs Right Shift across Windows USB/Bluetooth/IME and Linux."""
        # 1. Explicit virtual keys (Windows VK_LSHIFT/VK_RSHIFT, X11 XK_Shift_L/R)
        if vk in (0xA0, 0xFFE1):
            return "left"
        if vk in (0xA1, 0xFFE2):
            return "right"

        # 2. Windows hardware key state check (handles Bluetooth/IME/extended scan codes cleanly)
        if os.name == "nt":
            try:
                import ctypes
                user32 = ctypes.windll.user32
                l_down = bool(user32.GetAsyncKeyState(0xA0) & 0x8000)
                r_down = bool(user32.GetAsyncKeyState(0xA1) & 0x8000)
                if r_down and not l_down:
                    return "right"
                if l_down and not r_down:
                    return "left"
            except Exception:
                pass

        # 3. Scan code fallback (Windows low byte 0x2A/0x36 handles 0x136/0xE036 too; Linux evdev 50/62)
        sc_low = sc & 0xFF
        if sc in (0x2A, 50) or sc_low == 0x2A:
            return "left"
        if sc in (0x36, 0x136, 62) or sc_low == 0x36:
            return "right"
        return None

    def keyPressEvent(self, event: QKeyEvent) -> None:
        sc = int(event.nativeScanCode())
        sc_low = sc & 0xFF
        vk = int(event.nativeVirtualKey())
        txt = event.text()
        t = self.app_mgr.i18n.t

        # Step 1 (or any step): Left Shift vs Right Shift detection
        if event.key() == Qt.Key_Shift:
            side = self._detect_shift_side(sc, vk)
            if side == "left":
                self.lshift_ok = True
            elif side == "right":
                self.rshift_ok = True
            else:
                if not self.lshift_ok:
                    self.lshift_ok = True
                else:
                    self.rshift_ok = True
            self._refresh_step_ui()
            if self._step_idx == 0 and self.lshift_ok and self.rshift_ok:
                self.p1_live_lbl.setText(f"✓ {t('wiz_step1_done')}")
                QTimer.singleShot(350, lambda: self._go_to_step(1) if self._step_idx == 0 else None)
            return

        # Step 2: ISO Extra Key between Left Shift and Z (Win 0x56/0x73/0xE2, Linux X11/Wayland 94/0x5E)
        if sc in (0x56, 0x5E) or sc_low in (0x56, 0x73) or vk in (0xE2, 0xC1) or txt in ("<", ">", "|"):
            self._set_physical_choice("iso", auto_next=(self._step_idx == 1))
            return

        # Step 2: If user presses the key to the left of Right Shift (sc 0x35, '/' or '.') or Z on ANSI
        if self._step_idx == 1 and (sc_low == 0x35 or vk == 0xBF):
            self._set_physical_choice("ansi", auto_next=True)
            return

        # Step 3: Turkish key verification (';' vs 'ş', '[' vs 'ğ', ',' vs 'ö', '/' vs '.' left of Right Shift)
        if txt in ("ş", "Ş", "ğ", "Ğ", "ı", "İ", "ö", "Ö", "ç", "Ç", "ü", "Ü"):
            self._set_imode_choice("os_native", auto_next=(self._step_idx == 2))
            return
        if (sc_low == 0x35 or vk == 0xBF) and txt == ".":
            self._set_imode_choice("os_native", auto_next=(self._step_idx == 2))
            return
        if txt in (";", ":", "[", "{", "'", "\"", ",", "/", "?") or (sc_low == 0x27 and txt not in ("ş", "Ş")):
            self._set_imode_choice("internal_tr_q", auto_next=(self._step_idx == 2))
            return

        # Never silently swallow other keys — show live feedback on Steps 1, 2, and 3!
        if txt.strip():
            if self._step_idx == 0:
                self.p1_live_lbl.setText(t("wiz_other_key_shift", key=txt))
            elif self._step_idx == 1:
                self.p2_live_lbl.setText(f"[{txt}] — {t('wiz_btn_ansi')} / {t('wiz_btn_iso')}")
            elif self._step_idx == 2:
                self.detect_feedback_lbl.setText(t("wiz_other_key_semi", key=txt))
            return

        super().keyPressEvent(event)

    def _save_and_close(self) -> None:
        phys = self.phys_combo.currentData() or "ansi"
        imode = self.imode_combo.currentData() or "internal_tr_q"
        self.app_mgr.update_settings({"physical_keyboard": phys, "input_mode": imode})
        self.accept()


class UserGuideDialog(QDialog):
    """
    4-Step First-Run Quick-Start User Guide shown right after KeyboardSetupWizardDialog
    (and re-openable anytime from Settings).
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setMinimumSize(620, 440)
        self._step_idx: int = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        step_bar = QHBoxLayout()
        step_bar.setSpacing(8)
        self._pills: list[QLabel] = []
        for _ in range(4):
            lbl = QLabel()
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setMinimumHeight(28)
            self._pills.append(lbl)
            step_bar.addWidget(lbl, 1)
        root.addLayout(step_bar)

        self.pages = QStackedWidget(self)
        self._page_widgets: list[tuple[QLabel, QLabel, QLabel]] = []
        for _ in range(4):
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(22, 20, 22, 20)
            cl.setSpacing(12)
            t_lbl = QLabel()
            t_lbl.setWordWrap(True)
            t_lbl.setStyleSheet("font-size: 17px; font-weight: 700;")
            b_lbl = QLabel()
            b_lbl.setWordWrap(True)
            b_lbl.setStyleSheet("font-size: 13px; line-height: 1.5;")
            tip_lbl = QLabel()
            tip_lbl.setWordWrap(True)
            tip_lbl.setStyleSheet("font-size: 12px; font-weight: 600; padding: 10px 12px; border-radius: 8px;")
            cl.addWidget(t_lbl)
            cl.addWidget(b_lbl)
            cl.addWidget(tip_lbl)
            cl.addStretch(1)
            self._page_widgets.append((t_lbl, b_lbl, tip_lbl))
            self.pages.addWidget(card)
        root.addWidget(self.pages, 1)

        bot = QHBoxLayout()
        self.btn_prev = QPushButton()
        self.btn_prev.clicked.connect(lambda: self._go(self._step_idx - 1))
        self.btn_next = QPushButton()
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.clicked.connect(lambda: self._go(self._step_idx + 1))
        self.btn_done = QPushButton()
        self.btn_done.setObjectName("PrimaryBtn")
        self.btn_done.clicked.connect(self.accept)
        bot.addStretch(1)
        bot.addWidget(self.btn_prev)
        bot.addWidget(self.btn_next)
        bot.addWidget(self.btn_done)
        root.addLayout(bot)

        self.retranslate_ui()
        self._go(0)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("guide_title"))
        self.btn_prev.setText(t("wiz_btn_prev"))
        self.btn_next.setText(t("wiz_btn_next"))
        self.btn_done.setText(t("guide_btn_start"))
        for idx, (tl, bl, tipl) in enumerate(self._page_widgets, start=1):
            tl.setText(t(f"guide_s{idx}_title"))
            bl.setText(t(f"guide_s{idx}_body"))
            tipl.setText(t(f"guide_s{idx}_tip"))
        self._refresh_ui()

    def _go(self, idx: int) -> None:
        self._step_idx = max(0, min(3, idx))
        self.pages.setCurrentIndex(self._step_idx)
        self._refresh_ui()

    def _refresh_ui(self) -> None:
        t = self.app_mgr.i18n.t
        tokens = ThemeManager.get_tokens(self.app_mgr.settings.get("theme", "light"))
        for i, pill in enumerate(self._pills):
            name = t(f"guide_pill_{i + 1}")
            if i == self._step_idx:
                pill.setText(f"● {name}")
                pill.setStyleSheet(
                    f"background-color: {tokens.accent_soft}; color: {tokens.accent}; "
                    f"border: 1px solid {tokens.accent}; border-radius: 7px; font-weight: 700; font-size: 12px;"
                )
            elif i < self._step_idx:
                pill.setText(f"✓ {name}")
                pill.setStyleSheet(
                    f"background-color: {tokens.bg_elevated}; color: {tokens.correct_fg}; "
                    f"border: 1px solid {tokens.border}; border-radius: 7px; font-weight: 600; font-size: 12px;"
                )
            else:
                pill.setText(name)
                pill.setStyleSheet(
                    f"background-color: {tokens.bg_surface}; color: {tokens.text_muted}; "
                    f"border: 1px solid {tokens.border}; border-radius: 7px; font-size: 12px;"
                )
        for _, _, tipl in self._page_widgets:
            tipl.setStyleSheet(
                f"background-color: {tokens.bg_elevated}; color: {tokens.accent}; "
                f"border: 1px solid {tokens.border}; border-radius: 8px; padding: 10px 12px; font-weight: 600;"
            )
        self.btn_prev.setVisible(self._step_idx > 0)
        self.btn_next.setVisible(self._step_idx < 3)
        self.btn_done.setVisible(self._step_idx == 3)


class OnboardingDialog(QDialog):
    """
    Minimal First-Run Local Profile Setup -> optionally chains into KeyboardSetupWizardDialog.
    Zero external accounts, zero personal info beyond nickname + UI language.
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.run_keyboard_wizard_next: bool = False
        self.setMinimumWidth(500)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        self.title_lbl = QLabel()
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setStyleSheet("font-size: 19px; font-weight: bold;")
        self.sub_lbl = QLabel()
        self.sub_lbl.setWordWrap(True)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setSpacing(10)

        self.nick_lbl = QLabel()
        self.nick_edit = QLineEdit()
        self.lang_lbl = QLabel()
        self.lang_combo = make_adaptive_combo(self, 14)
        cur_lang = self.app_mgr.i18n.current_lang
        for idx, (code, label) in enumerate(SUPPORTED_LANGUAGES):
            self.lang_combo.addItem(f"{label} ({code})", code)
            if code == cur_lang:
                self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_changed)

        grid.addWidget(self.lang_lbl, 0, 0)
        grid.addWidget(self.lang_combo, 0, 1)
        grid.addWidget(self.nick_lbl, 1, 0)
        grid.addWidget(self.nick_edit, 1, 1)

        btn_row = QHBoxLayout()
        self.btn_skip = QPushButton()
        self.btn_skip.clicked.connect(lambda: self._finish(run_wiz=False))
        self.btn_wiz = QPushButton()
        self.btn_wiz.setObjectName("PrimaryBtn")
        self.btn_wiz.clicked.connect(lambda: self._finish(run_wiz=True))
        btn_row.addWidget(self.btn_skip)
        btn_row.addWidget(self.btn_wiz)

        root.addWidget(self.title_lbl)
        root.addWidget(self.sub_lbl)
        root.addWidget(card)
        root.addLayout(btn_row)

        self.retranslate_ui()
        self.nick_edit.setText(self.app_mgr.active_profile.get("name") or self.app_mgr.i18n.t("onboard_default_user"))

    def _on_lang_changed(self) -> None:
        code = self.lang_combo.currentData()
        if code:
            self.app_mgr.update_settings({"ui_language": code})
            self.retranslate_ui()

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("onboard_title"))
        self.title_lbl.setText(t("onboard_title"))
        self.sub_lbl.setText(t("onboard_subtitle"))
        self.lang_lbl.setText(t("onboard_lang"))
        self.nick_lbl.setText(t("onboard_nickname"))
        self.btn_wiz.setText(t("onboard_next_wizard"))
        self.btn_skip.setText(t("onboard_skip"))
        refresh_combo_popup_width(self.lang_combo)

    def _finish(self, run_wiz: bool) -> None:
        self.run_keyboard_wizard_next = run_wiz
        nick = self.nick_edit.text().strip() or self.app_mgr.i18n.t("onboard_default_user")
        lang = self.lang_combo.currentData() or "ko"
        try:
            self.app_mgr.repo.rename_profile(self.app_mgr.profile_id, nick)
        except Exception:
            pass
        self.app_mgr.update_settings({"ui_language": lang})
        self.app_mgr.repo.update_profile_progress(self.app_mgr.profile_id, onboarding_done=True)
        self.app_mgr.reload_profile()
        self.accept()
