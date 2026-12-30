"""Launch-time Local User Profile Selection Screen ('Who is practicing today?')."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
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
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import KeyboardSetupWizardDialog, UserGuideDialog
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width, wrap_in_scroll_area


class ProfileGateScreen(QWidget):
    """
    Full-window welcome & local user profile selection screen shown first on app launch
    (unless the user explicitly checked 'Solo user — auto-start with last profile').
    100% offline, zero external accounts.
    """

    enterWorkspace = Signal()
    preferencesChanged = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.setFocusPolicy(Qt.StrongFocus)
        self._syncing = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(32, 22, 32, 22)
        root.setSpacing(14)

        # Top bar: App Brand + Quick Language & Light/Dark Theme selectors
        top_bar = QHBoxLayout()
        self.brand_lbl = QLabel()
        self.brand_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_bar.addWidget(self.brand_lbl)
        top_bar.addStretch(1)

        self.lbl_lang = QLabel()
        self.lang_combo = make_adaptive_combo(self, 12)
        for code, lbl in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(f"{lbl} ({code})", code)
        self.lang_combo.currentIndexChanged.connect(self._on_quick_lang)

        self.lbl_theme = QLabel()
        self.theme_combo = make_adaptive_combo(self, 10)
        self._theme_items = [("theme_light", "light"), ("theme_dark", "dark")]
        for _, code in self._theme_items:
            self.theme_combo.addItem("", code)
        self.theme_combo.currentIndexChanged.connect(self._on_quick_theme)

        top_bar.addWidget(self.lbl_lang)
        top_bar.addWidget(self.lang_combo)
        top_bar.addSpacing(8)
        top_bar.addWidget(self.lbl_theme)
        top_bar.addWidget(self.theme_combo)
        root.addLayout(top_bar)

        # Centered Welcome Card
        center_row = QHBoxLayout()
        center_row.addStretch(1)

        card = QFrame()
        card.setObjectName("Card")
        card.setMinimumWidth(520)
        card.setMaximumWidth(740)
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(28, 24, 28, 24)
        c_layout.setSpacing(12)

        self.title_lbl = QLabel()
        self.title_lbl.setAlignment(Qt.AlignCenter)
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setStyleSheet("font-size: 22px; font-weight: bold;")

        self.sub_lbl = QLabel()
        self.sub_lbl.setAlignment(Qt.AlignCenter)
        self.sub_lbl.setWordWrap(True)

        # Choice 1: Start with Google Login (Cloud DB Auto-Sync + Live Hall of Fame)
        self.btn_google_start = QPushButton()
        self.btn_google_start.setMinimumHeight(44)
        self.btn_google_start.setStyleSheet(
            "QPushButton { background: #1a73e8; color: #ffffff; border: none; border-radius: 9px; "
            "font-size: 14px; font-weight: 700; padding: 8px 16px; }"
            "QPushButton:hover { background: #1557b0; }"
            "QPushButton:disabled { background: #94a3b8; }"
        )
        self.btn_google_start.clicked.connect(self._start_with_google)

        self.offline_div_lbl = QLabel()
        self.offline_div_lbl.setAlignment(Qt.AlignCenter)
        self.offline_div_lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #64748b; margin: 4px 0;")

        self.prof_list = QListWidget()
        self.prof_list.setMinimumHeight(175)
        self.prof_list.setStyleSheet("font-size: 14px;")
        self.prof_list.itemDoubleClicked.connect(lambda _it: self._enter_selected_profile())
        self.prof_list.itemActivated.connect(lambda _it: self._enter_selected_profile())

        self.btn_enter = QPushButton()
        self.btn_enter.setObjectName("PrimaryBtn")
        self.btn_enter.setMinimumHeight(44)
        self.btn_enter.clicked.connect(self._enter_selected_profile)

        # Create New User Row
        add_row = QHBoxLayout()
        self.new_name_edit = QLineEdit()
        self.new_name_edit.returnPressed.connect(self._create_new_profile)
        self.btn_add = QPushButton()
        self.btn_add.clicked.connect(self._create_new_profile)
        add_row.addWidget(self.new_name_edit, 1)
        add_row.addWidget(self.btn_add)

        # Secondary Profile Management Row
        manage_row = QHBoxLayout()
        self.btn_rename = QPushButton()
        self.btn_rename.clicked.connect(self._rename_selected)
        self.btn_wiz = QPushButton()
        self.btn_wiz.clicked.connect(self._run_wizard_for_selected)
        self.btn_backup = QPushButton()
        self.btn_backup.clicked.connect(self._backup_selected)
        self.btn_delete = QPushButton()
        self.btn_delete.setObjectName("DangerBtn")
        self.btn_delete.clicked.connect(self._delete_selected)

        manage_row.addWidget(self.btn_rename)
        manage_row.addWidget(self.btn_wiz)
        manage_row.addWidget(self.btn_backup)
        manage_row.addWidget(self.btn_delete)

        self.chk_auto_start = QCheckBox()
        self.chk_auto_start.toggled.connect(self._on_auto_start_toggled)

        c_layout.addWidget(self.title_lbl)
        c_layout.addWidget(self.sub_lbl)
        c_layout.addWidget(self.btn_google_start)
        c_layout.addWidget(self.offline_div_lbl)
        c_layout.addWidget(self.prof_list, 1)
        c_layout.addWidget(self.btn_enter)
        c_layout.addSpacing(4)
        c_layout.addLayout(add_row)
        c_layout.addLayout(manage_row)
        c_layout.addWidget(self.chk_auto_start)

        center_row.addWidget(card, 3)
        center_row.addStretch(1)
        root.addStretch(1)
        root.addLayout(center_row)
        root.addStretch(1)

        outer.addWidget(wrap_in_scroll_area(content, self))
        self.retranslate_ui()
        self.refresh()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self.new_name_edit.hasFocus():
            if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
                self._enter_selected_profile()
                return
        super().keyPressEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.brand_lbl.setText(t("app_title"))
        self.lbl_lang.setText(t("set_lang"))
        self.lbl_theme.setText(t("set_theme"))
        self.theme_combo.blockSignals(True)
        for idx, (k, _) in enumerate(self._theme_items):
            self.theme_combo.setItemText(idx, t(k))
        self.theme_combo.blockSignals(False)
        refresh_combo_popup_width(self.lang_combo)
        refresh_combo_popup_width(self.theme_combo)

        self.title_lbl.setText(t("gate_title"))
        self.sub_lbl.setText(t("gate_subtitle"))
        lang = self.app_mgr.i18n.current_lang
        if lang == "ko":
            self.btn_google_start.setText("G  Google 로그인으로 시작 (Google DB 자동 동기화 · 명예의 전당)")
            self.offline_div_lbl.setText("────  또는 오프라인으로 개인 프로필 사용하기  ────")
        elif lang == "en":
            self.btn_google_start.setText("G  Sign in with Google (Auto Google DB Sync & Hall of Fame)")
            self.offline_div_lbl.setText("────  Or continue offline with a local profile  ────")
        else:
            self.btn_google_start.setText("G  Google ile Başla (Google DB Otomatik Senkronizasyon & Onur Listesi)")
            self.offline_div_lbl.setText("────  Veya çevrimdışı yerel profil ile devam et  ────")
        self.btn_enter.setText(t("gate_btn_start"))
        self.new_name_edit.setPlaceholderText(t("prof_name_placeholder"))
        self.btn_add.setText(f"+ {t('btn_prof_add')}")
        self.btn_rename.setText(t("btn_prof_rename"))
        self.btn_wiz.setText(t("btn_run_kb_wizard"))
        self.btn_backup.setText(t("btn_prof_backup"))
        self.btn_delete.setText(t("btn_prof_delete"))
        self.chk_auto_start.setText(t("chk_solo_auto_start"))
        self._reload_profiles()

    def refresh(self) -> None:
        self._syncing = True
        s = self.app_mgr.settings
        l_idx = self.lang_combo.findData(self.app_mgr.i18n.current_lang)
        if l_idx >= 0:
            self.lang_combo.setCurrentIndex(l_idx)
        t_idx = self.theme_combo.findData(s.get("theme", "light"))
        if t_idx >= 0:
            self.theme_combo.setCurrentIndex(t_idx)

        auto_flag = self.app_mgr.repo.get_dataset_metadata("skip_profile_selector") == "1" or bool(
            s.get("skip_profile_selector", False)
        )
        self.chk_auto_start.setChecked(auto_flag)
        self._syncing = False
        self._reload_profiles()

    def _reload_profiles(self) -> None:
        t = self.app_mgr.i18n.t
        self.prof_list.clear()
        cur_id = self.app_mgr.profile_id
        for p in self.app_mgr.repo.list_profiles():
            pid = int(p["id"])
            tot_min = self.app_mgr.repo.get_total_practice_minutes(pid)
            active_mark = "★ " if pid == cur_id else "   "
            line = t(
                "gate_profile_item_fmt",
                mark=active_mark,
                name=p["name"],
                stage=p["current_stage"],
                mins=tot_min,
                days=p.get("streak_days", 0),
            )
            it = QListWidgetItem(line)
            it.setData(Qt.UserRole, pid)
            it.setData(Qt.UserRole + 1, p["name"])
            self.prof_list.addItem(it)
            if pid == cur_id:
                self.prof_list.setCurrentItem(it)

    def _selected_id_and_name(self) -> tuple[Optional[int], str]:
        it = self.prof_list.currentItem()
        if not it:
            return None, ""
        return int(it.data(Qt.UserRole)), str(it.data(Qt.UserRole + 1))

    def _on_quick_lang(self) -> None:
        if self._syncing:
            return
        code = self.lang_combo.currentData()
        if code:
            self.app_mgr.update_settings({"ui_language": code})
            self.preferencesChanged.emit()

    def _on_quick_theme(self) -> None:
        if self._syncing:
            return
        th = self.theme_combo.currentData()
        if th:
            self.app_mgr.update_settings({"theme": th})
            self.preferencesChanged.emit()

    def _on_auto_start_toggled(self, checked: bool) -> None:
        if self._syncing:
            return
        self.app_mgr.repo.set_dataset_metadata("skip_profile_selector", "1" if checked else "0")
        self.app_mgr.update_settings({"skip_profile_selector": checked})

    def _start_with_google(self) -> None:
        """Start app directly with Google Login + automatic Google DB sync."""
        self.btn_google_start.setEnabled(False)
        lang = self.app_mgr.i18n.current_lang
        self.btn_google_start.setText(
            "G  브라우저에서 Google 로그인 진행 중..."
            if lang == "ko"
            else ("G  Signing in via browser..." if lang == "en" else "G  Tarayıcıda Google girişi bekleniyor...")
        )

        def _ok(auth_data: dict) -> None:
            def _ui() -> None:
                self.btn_google_start.setEnabled(True)
                self.retranslate_ui()
                g_name = str(auth_data.get("displayName") or auth_data.get("email") or "Google User").split("@")[0][:24]
                # Reuse matching profile or create a dedicated local profile for this Google account
                target_pid: Optional[int] = None
                for p in self.app_mgr.repo.list_profiles():
                    s_auth = (p.get("settings") or {}).get("cloud_auth") or {}
                    if s_auth.get("uid") == auth_data.get("uid") or p.get("name") == g_name:
                        target_pid = int(p["id"])
                        break
                if target_pid is None:
                    try:
                        created = self.app_mgr.repo.create_profile(
                            g_name,
                            {
                                "ui_language": self.app_mgr.i18n.current_lang,
                                "theme": self.app_mgr.settings.get("theme", "light"),
                                "cloud_auth": auth_data,
                            },
                        )
                        target_pid = int(created["id"])
                    except Exception:
                        target_pid = self.app_mgr.profile_id
                self.app_mgr.switch_profile(target_pid)
                self.app_mgr.update_settings({"cloud_auth": auth_data})
                self.app_mgr.repo.update_profile_progress(target_pid, onboarding_done=True)
                self.app_mgr.reload_profile()
                snap = self.app_mgr.build_cloud_backup_snapshot()
                self.app_mgr.sync_after_session_async(float(snap.get("bestCpm", 0.0)), 100.0)
                self.preferencesChanged.emit()
                self.enterWorkspace.emit()

            QTimer.singleShot(0, _ui)

        def _err(msg: str) -> None:
            def _ui() -> None:
                self.btn_google_start.setEnabled(True)
                self.retranslate_ui()
                QMessageBox.warning(self, "Google Login", f"{msg}")

            QTimer.singleShot(0, _ui)

        self.app_mgr.cloud.start_google_login(_ok, _err)

    def _enter_selected_profile(self) -> None:
        pid, _ = self._selected_id_and_name()
        if pid is None:
            return
        self.app_mgr.switch_profile(pid)
        if not bool(self.app_mgr.active_profile.get("onboarding_done", 0)):
            self.app_mgr.repo.update_profile_progress(pid, onboarding_done=True)
            self.app_mgr.reload_profile()
            wiz = KeyboardSetupWizardDialog(self.app_mgr, self)
            wiz.exec()
            guide = UserGuideDialog(self.app_mgr, self)
            guide.exec()
        self.preferencesChanged.emit()
        self.enterWorkspace.emit()

    def _create_new_profile(self) -> None:
        name = self.new_name_edit.text().strip()
        if not name:
            return
        try:
            p = self.app_mgr.repo.create_profile(
                name,
                {"ui_language": self.app_mgr.i18n.current_lang, "theme": self.app_mgr.settings.get("theme", "light")},
            )
            pid = int(p["id"])
            self.app_mgr.switch_profile(pid)
            self.app_mgr.repo.update_profile_progress(pid, onboarding_done=True)
            self.app_mgr.reload_profile()
            self.new_name_edit.clear()
            wiz = KeyboardSetupWizardDialog(self.app_mgr, self)
            wiz.exec()
            guide = UserGuideDialog(self.app_mgr, self)
            guide.exec()
            self.preferencesChanged.emit()
            self.enterWorkspace.emit()
        except Exception as e:
            QMessageBox.warning(self, self.app_mgr.i18n.t("msg_info_title"), str(e))

    def _rename_selected(self) -> None:
        pid, old_name = self._selected_id_and_name()
        if pid is None:
            return
        new_name, ok = QInputDialog.getText(self, self.app_mgr.i18n.t("btn_prof_rename"), "", text=old_name)
        if ok and new_name.strip():
            try:
                self.app_mgr.repo.rename_profile(pid, new_name.strip())
                self.app_mgr.reload_profile()
                self._reload_profiles()
                self.preferencesChanged.emit()
            except Exception as e:
                QMessageBox.warning(self, self.app_mgr.i18n.t("msg_info_title"), str(e))

    def _run_wizard_for_selected(self) -> None:
        pid, _ = self._selected_id_and_name()
        if pid is None:
            return
        self.app_mgr.switch_profile(pid)
        wiz = KeyboardSetupWizardDialog(self.app_mgr, self)
        if wiz.exec():
            self.preferencesChanged.emit()

    def _backup_selected(self) -> None:
        pid, uname = self._selected_id_and_name()
        if pid is None:
            return
        fp, _ = QFileDialog.getSaveFileName(self, "", f"profile_{uname}_backup.json", "JSON (*.json)")
        if fp:
            out = self.app_mgr.repo.export_profile_backup(pid, Path(fp))
            QMessageBox.information(
                self, self.app_mgr.i18n.t("msg_info_title"), self.app_mgr.i18n.t("msg_backup_saved", path=str(out))
            )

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
            self._reload_profiles()
            self.preferencesChanged.emit()
