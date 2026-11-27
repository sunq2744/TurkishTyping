"""Localized Key Detail Dialog, Local Profile Manager Dialog, First-Run Setup & 7-Step Keyboard Wizard."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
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
    QVBoxLayout,
    QWidget,
)

from core.i18n import SUPPORTED_LANGUAGES
from core.mastery_engine import MASTERY_BADGES
from core.session_manager import AppSessionManager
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
    Interactive Keyboard Setup Wizard (Section 9):
    1. Left Shift check
    2. Right Shift check
    3. Extra ISO key (< > | between Left Shift & Z, scancode 0x56) check OR explicit ANSI choice
       (never decides ISO/ANSI from Left/Right Shift alone!)
    4. Representative Turkish key press (';' vs 'ş') to detect OS Turkish Q IME vs Internal Mapping
       so double-mapping never occurs!
    5. Final review & manual override combos + Skip anytime.
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setMinimumSize(580, 440)
        self.setFocusPolicy(Qt.StrongFocus)

        self.lshift_ok = False
        self.rshift_ok = False
        self.iso_step_done = False
        self.tr_verify_done = False

        self.detected_phys: str = self.app_mgr.settings.get("physical_keyboard", "ansi")
        self.detected_imode: str = self.app_mgr.settings.get("input_mode", "internal_tr_q")

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(10)

        self.intro_lbl = QLabel()
        self.intro_lbl.setWordWrap(True)
        root.addWidget(self.intro_lbl)

        steps_card = QFrame()
        steps_card.setObjectName("Card")
        s_layout = QVBoxLayout(steps_card)
        s_layout.setContentsMargins(16, 12, 16, 12)
        s_layout.setSpacing(8)

        self.lbl_s1 = QLabel()
        self.lbl_s2 = QLabel()
        self.lbl_s3 = QLabel()
        self.lbl_s4 = QLabel()
        for l in (self.lbl_s1, self.lbl_s2, self.lbl_s3, self.lbl_s4):
            l.setWordWrap(True)
            s_layout.addWidget(l)

        iso_btn_row = QHBoxLayout()
        self.btn_choose_ansi = QPushButton()
        self.btn_choose_ansi.setFocusPolicy(Qt.NoFocus)
        self.btn_choose_ansi.clicked.connect(lambda: self._set_physical_choice("ansi"))
        self.btn_choose_iso = QPushButton()
        self.btn_choose_iso.setFocusPolicy(Qt.NoFocus)
        self.btn_choose_iso.clicked.connect(lambda: self._set_physical_choice("iso"))
        iso_btn_row.addWidget(self.btn_choose_ansi)
        iso_btn_row.addWidget(self.btn_choose_iso)
        s_layout.addLayout(iso_btn_row)

        self.detect_feedback_lbl = QLabel("")
        self.detect_feedback_lbl.setWordWrap(True)
        self.detect_feedback_lbl.setStyleSheet("font-weight: 600; color: #2563EB;")
        s_layout.addWidget(self.detect_feedback_lbl)
        root.addWidget(steps_card)

        self.wiz_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.wiz_kb.setMaximumHeight(185)
        self.wiz_kb.configure(
            physical_type=self.detected_phys,
            color_mode="mono",
            dashboard_full_active=True,
            show_finger_guide=False,
        )
        root.addWidget(self.wiz_kb)

        # Final manual confirmation / override row
        confirm_card = QFrame()
        confirm_card.setObjectName("Card")
        c_grid = QGridLayout(confirm_card)
        c_grid.setContentsMargins(14, 10, 14, 10)

        self.phys_combo = make_adaptive_combo(self, 16)
        self.imode_combo = make_adaptive_combo(self, 18)
        self.phys_combo.setFocusPolicy(Qt.NoFocus)
        self.imode_combo.setFocusPolicy(Qt.NoFocus)

        self.lbl_phys = QLabel()
        self.lbl_imode = QLabel()
        self.ansi_note_lbl = QLabel()
        self.ansi_note_lbl.setWordWrap(True)

        c_grid.addWidget(self.lbl_phys, 0, 0)
        c_grid.addWidget(self.phys_combo, 0, 1)
        c_grid.addWidget(self.lbl_imode, 1, 0)
        c_grid.addWidget(self.imode_combo, 1, 1)
        c_grid.addWidget(self.ansi_note_lbl, 2, 0, 1, 2)
        root.addWidget(confirm_card)

        bot_row = QHBoxLayout()
        self.btn_skip = QPushButton()
        self.btn_skip.setFocusPolicy(Qt.NoFocus)
        self.btn_skip.clicked.connect(self.reject)
        self.btn_finish = QPushButton()
        self.btn_finish.setObjectName("PrimaryBtn")
        self.btn_finish.setFocusPolicy(Qt.NoFocus)
        self.btn_finish.clicked.connect(self._save_and_close)
        bot_row.addWidget(self.btn_skip)
        bot_row.addStretch(1)
        bot_row.addWidget(self.btn_finish)
        root.addLayout(bot_row)

        self.retranslate_ui()
        self.setFocus()

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("wiz_title"))
        self.intro_lbl.setText(t("wiz_intro"))
        self.btn_choose_ansi.setText(t("wiz_btn_ansi"))
        self.btn_choose_iso.setText(t("wiz_btn_iso"))
        self.lbl_phys.setText(t("set_phys_kb"))
        self.lbl_imode.setText(t("set_imode"))
        self.ansi_note_lbl.setText(t("wiz_ansi_note"))
        self.btn_skip.setText(t("wiz_btn_skip"))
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
        self._refresh_step_marks()

    def _refresh_step_marks(self) -> None:
        t = self.app_mgr.i18n.t
        states = [self.lshift_ok, self.rshift_ok, self.iso_step_done, self.tr_verify_done]
        active_idx = next((i for i, done in enumerate(states) if not done), 4)
        labels = [
            (self.lbl_s1, t("wiz_s1_lshift")),
            (self.lbl_s2, t("wiz_s2_rshift")),
            (self.lbl_s3, t("wiz_s3_iso")),
            (self.lbl_s4, t("wiz_s4_verify")),
        ]
        for idx, (lbl, txt) in enumerate(labels):
            if states[idx]:
                lbl.setText(f"✓ {txt}")
                lbl.setStyleSheet("color: #10B981; font-weight: 600;")
            elif idx == active_idx:
                lbl.setText(f"▶ {txt}")
                lbl.setStyleSheet("color: #2563EB; font-weight: bold;")
            else:
                lbl.setText(f"○ {txt}")
                lbl.setStyleSheet("")

        self.wiz_kb.configure(physical_type=("iso" if active_idx == 2 else self.detected_phys))
        if active_idx == 2:
            self.wiz_kb.set_state(next_target_char="<")
        elif active_idx == 3:
            self.wiz_kb.set_state(next_target_char="ş")
        else:
            self.wiz_kb.set_state(next_target_char=None)

    def _set_physical_choice(self, phys: str) -> None:
        self.detected_phys = phys
        self.iso_step_done = True
        self.phys_combo.setCurrentIndex(1 if phys == "iso" else 0)
        self._refresh_step_marks()
        self.setFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        sc = int(event.nativeScanCode())
        vk = int(event.nativeVirtualKey())
        txt = event.text()

        # 1 & 2. Left Shift (scancode 0x2A / VK_LSHIFT 0xA0) vs Right Shift (scancode 0x36 / VK_RSHIFT 0xA1)
        if event.key() == Qt.Key_Shift:
            if sc == 0x2A or vk == 0xA0:
                self.lshift_ok = True
            elif sc == 0x36 or vk == 0xA1:
                self.rshift_ok = True
            else:
                if not self.lshift_ok:
                    self.lshift_ok = True
                else:
                    self.rshift_ok = True
            self._refresh_step_marks()
            return

        # 3. ISO Extra Key between Left Shift and Z (scancode 0x56 / VK_OEM_102 = 0xE2)
        if sc == 0x56 or vk == 0xE2 or txt in ("<", ">", "|"):
            self._set_physical_choice("iso")
            return

        # 4. Representative Turkish key verification (';' vs 'ş', '[' vs 'ğ', ',' vs 'ö')
        if txt in ("ş", "Ş", "ğ", "Ğ", "ı", "İ", "ö", "Ö", "ç", "Ç", "ü", "Ü"):
            self.detected_imode = "os_native"
            self.imode_combo.setCurrentIndex(1)
            self.tr_verify_done = True
            self.detect_feedback_lbl.setText(self.app_mgr.i18n.t("wiz_detected_os_tr"))
            self._refresh_step_marks()
            return
        if txt in (";", ":", "[", "{", "'", "\"", ",", "/"):
            self.detected_imode = "internal_tr_q"
            self.imode_combo.setCurrentIndex(0)
            self.tr_verify_done = True
            self.detect_feedback_lbl.setText(self.app_mgr.i18n.t("wiz_detected_internal"))
            self._refresh_step_marks()
            return

        super().keyPressEvent(event)

    def _save_and_close(self) -> None:
        phys = self.phys_combo.currentData() or "ansi"
        imode = self.imode_combo.currentData() or "internal_tr_q"
        self.app_mgr.update_settings({"physical_keyboard": phys, "input_mode": imode})
        self.accept()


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
