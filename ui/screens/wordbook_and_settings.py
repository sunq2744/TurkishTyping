"""Responsive, 100% localized Personal Wordbook & Consolidated Light/Dark Settings Screen."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.i18n import SUPPORTED_LANGUAGES
from core.session_manager import AppSessionManager
from ui.dialogs.key_detail_dialog import KeyboardSetupWizardDialog, ProfileManagerDialog, UserGuideDialog
from ui.themes.theme_manager import (
    ThemeManager,
    list_safe_typing_fonts,
    list_safe_ui_fonts,
    resolve_typing_font_family,
)
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width, wrap_in_scroll_area


class WordbookScreen(QWidget):
    """Responsive, fully localized Personal Wordbook & Excluded Words screen."""

    startWordSetPractice = Signal(str, object)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(10)

        top = QBoxLayout(QBoxLayout.LeftToRight)
        self.top_bar = top
        self.hdr_lbl = QLabel()
        self.hdr_lbl.setWordWrap(True)
        self.hdr_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.dataset_info_lbl = QLabel()
        self.dataset_info_lbl.setWordWrap(True)

        csv_btns = QHBoxLayout()
        self.btn_imp = QPushButton()
        self.btn_imp.clicked.connect(self._import_csv)
        self.btn_exp = QPushButton()
        self.btn_exp.clicked.connect(self._export_csv)
        csv_btns.addWidget(self.btn_imp)
        csv_btns.addWidget(self.btn_exp)

        top.addWidget(self.hdr_lbl)
        top.addWidget(self.dataset_info_lbl, 1)
        top.addLayout(csv_btns)
        root.addLayout(top)

        self.tabs = QTabWidget()

        # Tab 1: Favorites & Mistakes
        tab_prac = QWidget()
        self.tp_l = QBoxLayout(QBoxLayout.LeftToRight, tab_prac)

        fav_box = QVBoxLayout()
        self.lbl_fav_hdr = QLabel()
        self.lbl_fav_hdr.setWordWrap(True)
        self.fav_list = QListWidget()
        self.btn_prac_fav = QPushButton()
        self.btn_prac_fav.setObjectName("PrimaryBtn")
        self.btn_prac_fav.clicked.connect(self._practice_favorites)
        self.btn_unfav = QPushButton()
        self.btn_unfav.clicked.connect(self._remove_selected_fav)
        fav_box.addWidget(self.lbl_fav_hdr)
        fav_box.addWidget(self.fav_list, 1)
        fav_box.addWidget(self.btn_prac_fav)
        fav_box.addWidget(self.btn_unfav)

        err_box = QVBoxLayout()
        self.lbl_err_hdr = QLabel()
        self.lbl_err_hdr.setWordWrap(True)
        self.err_list = QListWidget()
        self.btn_prac_err = QPushButton()
        self.btn_prac_err.setObjectName("PrimaryBtn")
        self.btn_prac_err.clicked.connect(self._practice_mistakes)
        self.btn_excl_from_err = QPushButton()
        self.btn_excl_from_err.clicked.connect(self._exclude_from_err_list)
        err_box.addWidget(self.lbl_err_hdr)
        err_box.addWidget(self.err_list, 1)
        err_box.addWidget(self.btn_prac_err)
        err_box.addWidget(self.btn_excl_from_err)

        self.tp_l.addLayout(fav_box, 1)
        self.tp_l.addLayout(err_box, 1)
        self.tabs.addTab(tab_prac, "")

        # Tab 2: Custom Words (Add + Practice + Edit + Delete)
        tab_custom = QWidget()
        tc_l = QVBoxLayout(tab_custom)
        add_row = QHBoxLayout()
        self.in_word = QLineEdit()
        self.in_en = QLineEdit()
        self.in_ko = QLineEdit()
        self.btn_add_custom = QPushButton()
        self.btn_add_custom.setObjectName("PrimaryBtn")
        self.btn_add_custom.clicked.connect(self._add_custom_word)
        add_row.addWidget(self.in_word)
        add_row.addWidget(self.in_en)
        add_row.addWidget(self.in_ko)
        add_row.addWidget(self.btn_add_custom)
        self.custom_list = QListWidget()

        cust_act_row = QHBoxLayout()
        self.btn_prac_custom = QPushButton()
        self.btn_prac_custom.setObjectName("PrimaryBtn")
        self.btn_prac_custom.clicked.connect(self._practice_custom_words)
        self.btn_edit_custom = QPushButton()
        self.btn_edit_custom.clicked.connect(self._edit_selected_custom_word)
        self.btn_del_custom = QPushButton()
        self.btn_del_custom.setObjectName("DangerBtn")
        self.btn_del_custom.clicked.connect(self._delete_selected_custom_word)
        cust_act_row.addWidget(self.btn_prac_custom)
        cust_act_row.addWidget(self.btn_edit_custom)
        cust_act_row.addWidget(self.btn_del_custom)

        tc_l.addLayout(add_row)
        tc_l.addWidget(self.custom_list, 1)
        tc_l.addLayout(cust_act_row)
        self.tabs.addTab(tab_custom, "")

        # Tab 3: Excluded Words
        tab_excl = QWidget()
        te_l = QVBoxLayout(tab_excl)
        self.te_desc = QLabel()
        self.te_desc.setWordWrap(True)

        ex_row = QHBoxLayout()
        self.excl_search_edit = QLineEdit()
        self.excl_search_edit.textChanged.connect(self._refresh_excluded_list)
        self.excl_add_edit = QLineEdit()
        self.btn_add_excl = QPushButton()
        self.btn_add_excl.clicked.connect(self._manual_add_excluded)
        self.btn_rem_excl = QPushButton()
        self.btn_rem_excl.setObjectName("PrimaryBtn")
        self.btn_rem_excl.clicked.connect(self._remove_excluded)
        ex_row.addWidget(self.excl_search_edit)
        ex_row.addWidget(self.excl_add_edit)
        ex_row.addWidget(self.btn_add_excl)
        ex_row.addWidget(self.btn_rem_excl)

        self.chk_excl_sent = QCheckBox()
        self.chk_excl_sent.setChecked(bool(self.app_mgr.settings.get("exclude_in_sentences", True)))
        self.chk_excl_sent.toggled.connect(lambda v: self.app_mgr.update_settings({"exclude_in_sentences": v}))

        self.excl_list = QListWidget()
        te_l.addWidget(self.te_desc)
        te_l.addLayout(ex_row)
        te_l.addWidget(self.chk_excl_sent)
        te_l.addWidget(self.excl_list, 1)
        self.tabs.addTab(tab_excl, "")

        root.addWidget(self.tabs, 1)
        outer.addWidget(wrap_in_scroll_area(content, self))
        self.retranslate_ui()

    def resizeEvent(self, event: QResizeEvent) -> None:
        w = event.size().width()
        self.top_bar.setDirection(QBoxLayout.TopToBottom if w < 760 else QBoxLayout.LeftToRight)
        self.tp_l.setDirection(QBoxLayout.TopToBottom if w < 680 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.hdr_lbl.setText(t("wb_title"))
        self.btn_imp.setText(t("btn_csv_in"))
        self.btn_exp.setText(t("btn_csv_out"))
        self.tabs.setTabText(0, t("wb_tab_prac"))
        self.tabs.setTabText(1, t("wb_tab_custom"))
        self.tabs.setTabText(2, t("wb_tab_excl"))
        self.lbl_fav_hdr.setText(t("wb_fav_hdr"))
        self.btn_prac_fav.setText(t("btn_prac_fav"))
        self.btn_unfav.setText(t("btn_unfav"))
        self.lbl_err_hdr.setText(t("wb_err_hdr"))
        self.btn_prac_err.setText(t("btn_prac_err"))
        self.btn_excl_from_err.setText(t("btn_move_excl"))
        self.in_word.setPlaceholderText(t("wb_in_word"))
        self.in_en.setPlaceholderText(t("wb_in_en"))
        self.in_ko.setPlaceholderText(t("wb_in_ko"))
        self.btn_add_custom.setText(t("btn_add_word"))
        self.btn_prac_custom.setText(t("btn_prac_custom"))
        self.btn_edit_custom.setText(t("btn_edit_word"))
        self.btn_del_custom.setText(t("btn_del_word"))
        self.te_desc.setText(t("wb_excl_desc"))
        self.excl_search_edit.setPlaceholderText(t("wb_excl_search"))
        self.excl_add_edit.setPlaceholderText(t("wb_excl_input"))
        self.btn_add_excl.setText(t("btn_add_excl"))
        self.btn_rem_excl.setText(t("btn_rem_excl"))
        self.chk_excl_sent.setText(t("chk_excl_sent"))
        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        counts = self.app_mgr.repo.get_dataset_counts()
        self.dataset_info_lbl.setText(
            t(
                "wb_stats_fmt",
                total=f"{counts['total_words']:,}",
                en=f"{counts['verified_en_words']:,}",
                ko=f"{counts['verified_ko_words']:,}",
                sents=f"{counts['total_sentences']:,}",
            )
        )
        self.fav_list.clear()
        for w in self.app_mgr.repo.list_favorite_words(self.app_mgr.profile_id, respect_exclusions=True):
            it = QListWidgetItem(w)
            it.setData(Qt.UserRole, w)
            self.fav_list.addItem(it)

        self.err_list.clear()
        for st in self.app_mgr.repo.list_word_stats(self.app_mgr.profile_id, order_by="errors", limit=80):
            if st["is_excluded"]:
                continue
            it = QListWidgetItem(
                t("wb_err_item_fmt", word=st["word"], att=st["attempts"], err=st["error_count"], date=st["last_practiced_at"][:10])
            )
            it.setData(Qt.UserRole, st["word"])
            self.err_list.addItem(it)

        self.custom_list.clear()
        for uw in self.app_mgr.repo.list_user_words(self.app_mgr.profile_id):
            it = QListWidgetItem(f"{uw['word']}  —  EN: {uw['meaning_en'] or '-'}  /  KO: {uw['meaning_ko'] or '-'}")
            it.setData(Qt.UserRole, uw["word"])
            it.setData(Qt.UserRole + 1, uw["meaning_en"] or "")
            it.setData(Qt.UserRole + 2, uw["meaning_ko"] or "")
            self.custom_list.addItem(it)

        self._refresh_excluded_list()

    def _refresh_excluded_list(self) -> None:
        self.excl_list.clear()
        q = self.excl_search_edit.text()
        for ex in self.app_mgr.repo.list_excluded_words(self.app_mgr.profile_id, search_query=q):
            it = QListWidgetItem(f"{ex['word']}   ({ex['excluded_at'][:16]})")
            it.setData(Qt.UserRole, ex["word"])
            self.excl_list.addItem(it)

    def _practice_favorites(self) -> None:
        t = self.app_mgr.i18n.t
        favs = set(self.app_mgr.repo.list_favorite_words(self.app_mgr.profile_id, respect_exclusions=True))
        if not favs:
            QMessageBox.information(self, t("msg_info_title"), t("msg_no_favs"))
            return
        self.startWordSetPractice.emit(t("btn_prac_fav"), favs)

    def _practice_mistakes(self) -> None:
        t = self.app_mgr.i18n.t
        stats = [
            s["word"] for s in self.app_mgr.repo.list_word_stats(self.app_mgr.profile_id, order_by="errors", limit=30)
            if s["error_count"] > 0 and not s["is_excluded"]
        ]
        if not stats:
            QMessageBox.information(self, t("msg_info_title"), t("msg_no_errs"))
            return
        self.startWordSetPractice.emit(t("btn_prac_err"), set(stats))

    def _remove_selected_fav(self) -> None:
        it = self.fav_list.currentItem()
        if it:
            self.app_mgr.repo.toggle_favorite_word(self.app_mgr.profile_id, it.data(Qt.UserRole))
            self.refresh()

    def _exclude_from_err_list(self) -> None:
        it = self.err_list.currentItem()
        if it:
            self.app_mgr.repo.add_excluded_word(self.app_mgr.profile_id, it.data(Qt.UserRole), "wordbook")
            self.refresh()

    def _add_custom_word(self) -> None:
        t = self.app_mgr.i18n.t
        w = self.in_word.text().strip()
        if not w:
            return
        ok, _ = self.app_mgr.repo.add_user_word(
            self.app_mgr.profile_id, w, self.in_en.text(), self.in_ko.text()
        )
        if not ok:
            QMessageBox.warning(self, t("msg_info_title"), t("msg_dup_word"))
            return
        self.in_word.clear()
        self.in_en.clear()
        self.in_ko.clear()
        self.refresh()

    def _practice_custom_words(self) -> None:
        t = self.app_mgr.i18n.t
        words = {u["word"] for u in self.app_mgr.repo.list_user_words(self.app_mgr.profile_id)}
        excl = self.app_mgr.repo.get_excluded_words_set(self.app_mgr.profile_id)
        active = {w for w in words if w not in excl}
        if not active:
            QMessageBox.information(self, t("msg_info_title"), t("msg_no_custom_words"))
            return
        self.startWordSetPractice.emit(t("btn_prac_custom"), active)

    def _edit_selected_custom_word(self) -> None:
        from PySide6.QtWidgets import QInputDialog

        t = self.app_mgr.i18n.t
        it = self.custom_list.currentItem()
        if not it:
            QMessageBox.information(self, t("msg_info_title"), t("msg_select_word_first"))
            return
        old_w = str(it.data(Qt.UserRole))
        old_en = str(it.data(Qt.UserRole + 1))
        old_ko = str(it.data(Qt.UserRole + 2))
        nw, ok1 = QInputDialog.getText(self, t("btn_edit_word"), t("wb_in_word"), text=old_w)
        if not ok1 or not nw.strip():
            return
        nen, ok2 = QInputDialog.getText(self, t("btn_edit_word"), t("wb_in_en"), text=old_en)
        if not ok2:
            return
        nko, ok3 = QInputDialog.getText(self, t("btn_edit_word"), t("wb_in_ko"), text=old_ko)
        if not ok3:
            return
        if not self.app_mgr.repo.update_user_word(self.app_mgr.profile_id, old_w, nw, nen, nko):
            QMessageBox.warning(self, t("msg_info_title"), t("msg_dup_word"))
            return
        self.refresh()

    def _delete_selected_custom_word(self) -> None:
        t = self.app_mgr.i18n.t
        it = self.custom_list.currentItem()
        if not it:
            QMessageBox.information(self, t("msg_info_title"), t("msg_select_word_first"))
            return
        w = str(it.data(Qt.UserRole))
        self.app_mgr.repo.delete_user_word(self.app_mgr.profile_id, w)
        self.refresh()

    def _manual_add_excluded(self) -> None:
        w = self.excl_add_edit.text().strip()
        if w:
            self.app_mgr.repo.add_excluded_word(self.app_mgr.profile_id, w, "manual")
            self.excl_add_edit.clear()
            self.refresh()

    def _remove_excluded(self) -> None:
        it = self.excl_list.currentItem()
        if it:
            self.app_mgr.repo.remove_excluded_word(self.app_mgr.profile_id, it.data(Qt.UserRole))
            self.refresh()

    def _export_csv(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getSaveFileName(self, t("btn_csv_out"), "turkish_wordbook.csv", "CSV Files (*.csv)")
        if fp:
            cnt = self.app_mgr.repo.export_wordbook_csv(self.app_mgr.profile_id, Path(fp))
            QMessageBox.information(self, t("msg_info_title"), t("msg_csv_exported", n=cnt))

    def _import_csv(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getOpenFileName(self, t("btn_csv_in"), "", "CSV Files (*.csv)")
        if fp:
            try:
                added, skipped = self.app_mgr.repo.import_wordbook_csv(self.app_mgr.profile_id, Path(fp))
                self.refresh()
                QMessageBox.information(self, t("msg_info_title"), t("msg_csv_imported", added=added, skipped=skipped))
            except Exception as e:
                QMessageBox.warning(self, t("msg_info_title"), str(e))


class SettingsScreen(QWidget):
    """
    Responsive, 100% localized Settings Screen:
    - Consolidated Light & Dark themes ONLY (legacy 'friendly' migrated automatically)
    - Re-runnable Keyboard Setup Wizard button & Profile Manager button
    - Sound, Animation, Finger Guide, Resume Countdown, Backup/Restore & CSV Export
    """

    settingsUpdated = Signal()
    profileSwitched = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self._loading = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        self.hdr_lbl = QLabel()
        self.hdr_lbl.setWordWrap(True)
        self.hdr_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(self.hdr_lbl)

        # Intuitive 4-Tab Categorized Settings Layout
        self.settings_tabs = QTabWidget()
        root.addWidget(self.settings_tabs, 1)

        tab_display = QWidget()
        td_lay = QVBoxLayout(tab_display)
        td_lay.setContentsMargins(10, 10, 10, 10)
        td_lay.setSpacing(12)

        tab_kb = QWidget()
        tk_lay = QVBoxLayout(tab_kb)
        tk_lay.setContentsMargins(10, 10, 10, 10)
        tk_lay.setSpacing(12)

        tab_prac = QWidget()
        tp_lay = QVBoxLayout(tab_prac)
        tp_lay.setContentsMargins(10, 10, 10, 10)
        tp_lay.setSpacing(12)

        tab_prof = QWidget()
        tpr_lay = QVBoxLayout(tab_prof)
        tpr_lay.setContentsMargins(10, 10, 10, 10)
        tpr_lay.setSpacing(12)

        self.settings_tabs.addTab(tab_display, "")
        self.settings_tabs.addTab(tab_kb, "")
        self.settings_tabs.addTab(tab_prac, "")
        self.settings_tabs.addTab(tab_prof, "")

        # Card 1 (Tab 0: Display & Language)
        c1 = QFrame()
        c1.setObjectName("Card")
        self.g1 = QGridLayout(c1)
        self.g1.setContentsMargins(16, 12, 16, 12)
        self.g1.setSpacing(10)

        # Card KB (Tab 1: Keyboard & Input)
        c_kb = QFrame()
        c_kb.setObjectName("Card")
        self.g_kb = QGridLayout(c_kb)
        self.g_kb.setContentsMargins(16, 12, 16, 12)
        self.g_kb.setSpacing(10)

        self.lbl_lang = QLabel()
        self.lang_combo = make_adaptive_combo(self, 12)
        for code, lbl in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(f"{lbl} ({code})", code)
        self.lang_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_theme = QLabel()
        self.theme_combo = make_adaptive_combo(self, 12)
        self._theme_items = [("theme_light", "light"), ("theme_dark", "dark")]
        for _, code in self._theme_items:
            self.theme_combo.addItem("", code)
        self.theme_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_phys = QLabel()
        self.phys_combo = make_adaptive_combo(self, 16)
        self._phys_items = [("phys_ansi", "ansi"), ("phys_iso", "iso")]
        for _, code in self._phys_items:
            self.phys_combo.addItem("", code)
        self.phys_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_imode = QLabel()
        self.imode_combo = make_adaptive_combo(self, 16)
        self._imode_items = [("imode_internal", "internal_tr_q"), ("imode_os", "os_native")]
        for _, code in self._imode_items:
            self.imode_combo.addItem("", code)
        self.imode_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_kb_mode = QLabel()
        self.kb_color_combo = make_adaptive_combo(self, 14)
        self._kb_items = [
            ("kb_mode_mastery", "mastery"),
            ("kb_mode_finger", "finger"),
            ("kb_mode_scope", "scope"),
            ("kb_mode_mono", "mono"),
            ("kb_mode_hidden", "hidden"),
        ]
        for _, code in self._kb_items:
            self.kb_color_combo.addItem("", code)
        self.kb_color_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_mpos = QLabel()
        self.mpos_combo = make_adaptive_combo(self, 14)
        self._mpos_items = [
            ("mpos_beside", "beside"),
            ("mpos_below", "below"),
            ("mpos_current", "current_only"),
            ("mpos_after", "after_done"),
            ("mpos_hover", "hover"),
            ("mpos_off", "off"),
        ]
        for _, code in self._mpos_items:
            self.mpos_combo.addItem("", code)
        self.mpos_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_sent_tr = QLabel()
        self.sent_trans_combo = make_adaptive_combo(self, 12)
        self._str_items = [("meaning_off", "off"), ("meaning_en", "en"), ("meaning_ko", "ko"), ("meaning_en_ko", "en_ko")]
        for _, code in self._str_items:
            self.sent_trans_combo.addItem("", code)
        self.sent_trans_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_font = QLabel()
        self.font_spin = QSpinBox()
        self.font_spin.setRange(16, 36)
        self.font_spin.valueChanged.connect(self._apply_changes)

        td_lay.addWidget(c1)

        # Card 1.5: Verified Zero-Tofu Typography (UI Font vs Typing Font + Bold + Live Preview)
        font_card = QFrame()
        font_card.setObjectName("Card")
        fc_layout = QVBoxLayout(font_card)
        fc_layout.setContentsMargins(16, 12, 16, 12)
        fc_layout.setSpacing(8)

        self.font_card_title_lbl = QLabel()
        self.font_card_title_lbl.setStyleSheet("font-weight: 700;")
        fc_layout.addWidget(self.font_card_title_lbl)

        self.g_font = QGridLayout()
        self.g_font.setSpacing(8)

        self.lbl_ui_font = QLabel()
        self.ui_font_combo = make_adaptive_combo(self, 18)
        self.ui_font_combo.addItem("", "auto")
        for fam in list_safe_ui_fonts():
            self.ui_font_combo.addItem(fam, fam)
        self.ui_font_combo.currentIndexChanged.connect(self._apply_changes)

        self.chk_ui_bold = QCheckBox()
        self.chk_ui_bold.toggled.connect(self._apply_changes)

        self.lbl_typing_font = QLabel()
        self.typing_font_combo = make_adaptive_combo(self, 18)
        self.typing_font_combo.addItem("", "auto_mono")
        for fam in list_safe_typing_fonts():
            self.typing_font_combo.addItem(fam, fam)
        self.typing_font_combo.currentIndexChanged.connect(self._apply_changes)

        self.chk_typing_bold = QCheckBox()
        self.chk_typing_bold.toggled.connect(self._apply_changes)

        self.g_font.addWidget(self.lbl_ui_font, 0, 0)
        self.g_font.addWidget(self.ui_font_combo, 0, 1)
        self.g_font.addWidget(self.chk_ui_bold, 0, 2)
        self.g_font.addWidget(self.lbl_typing_font, 1, 0)
        self.g_font.addWidget(self.typing_font_combo, 1, 1)
        self.g_font.addWidget(self.chk_typing_bold, 1, 2)
        fc_layout.addLayout(self.g_font)

        self.font_preview_box = QFrame()
        self.font_preview_box.setObjectName("Card")
        fp_lay = QVBoxLayout(self.font_preview_box)
        fp_lay.setContentsMargins(14, 10, 14, 10)
        fp_lay.setSpacing(6)
        self.ui_font_preview_lbl = QLabel()
        self.ui_font_preview_lbl.setWordWrap(True)
        self.typing_font_preview_lbl = QLabel()
        self.typing_font_preview_lbl.setWordWrap(True)
        self.typing_font_preview_lbl.setLayoutDirection(Qt.LeftToRight)
        fp_lay.addWidget(self.ui_font_preview_lbl)
        fp_lay.addWidget(self.typing_font_preview_lbl)
        fc_layout.addWidget(self.font_preview_box)
        td_lay.addWidget(font_card)
        td_lay.addStretch(1)

        # Card 2: Goal, Adaptive Ratio, Sound & UX Toggles
        c2 = QFrame()
        c2.setObjectName("Card")
        self.g2 = QGridLayout(c2)
        self.g2.setContentsMargins(16, 12, 16, 12)
        self.g2.setSpacing(10)

        self.lbl_goal = QLabel()
        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(5, 120)
        self.goal_spin.valueChanged.connect(self._on_goal_changed)

        self.lbl_course_tier = QLabel()
        self.course_tier_combo = make_adaptive_combo(self, 20)
        self._tier_items = [
            ("tier_starter", "starter"),
            ("tier_beginner", "beginner"),
            ("tier_intermediate", "intermediate"),
            ("tier_advanced", "advanced"),
            ("tier_master", "master"),
        ]
        for _, tcode in self._tier_items:
            self.course_tier_combo.addItem("", tcode)
        self.course_tier_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_custom_cpm = QLabel()
        self.custom_cpm_spin = QSpinBox()
        self.custom_cpm_spin.setRange(0, 600)
        self.custom_cpm_spin.setSingleStep(10)
        self.custom_cpm_spin.valueChanged.connect(self._apply_changes)

        self.lbl_weak = QLabel()
        self.weak_ratio_spin = QSpinBox()
        self.weak_ratio_spin.setRange(20, 85)
        self.weak_ratio_spin.valueChanged.connect(self._apply_changes)

        self.lbl_snd = QLabel()
        self.key_snd_combo = make_adaptive_combo(self, 22)
        self._snd_items = [
            ("snd_silent", "silent"),
            ("snd_clack", "clack_abs"),
            ("snd_stone", "stone_pebble"),
            ("snd_creamy", "creamy_pom"),
            ("snd_marbly", "marbly_tile"),
            ("snd_mahjong", "mahjong_tile"),
            ("snd_raindrop", "raindrop_tap"),
            ("snd_thock", "thock_lubed"),
            ("snd_topre", "topre_electro"),
            ("snd_panda", "holy_panda"),
            ("snd_brown", "brown_tactile"),
            ("snd_red", "red_linear"),
            ("snd_mech", "mechanical"),
            ("snd_milk", "milk_linear"),
            ("snd_jade", "jade_stone"),
            ("snd_ceramic", "ceramic_keycap"),
            ("snd_bamboo", "bamboo_clack"),
            ("snd_wood", "wood_block"),
            ("snd_walnut", "walnut_tap"),
            ("snd_baduk", "baduk_stone"),
            ("snd_water", "water_drop"),
            ("snd_marimba", "marimba_tap"),
            ("snd_kalimba", "kalimba_pluck"),
            ("snd_xylo", "xylophone_tick"),
            ("snd_musicbox", "music_box"),
            ("snd_glass", "glass_clink"),
            ("snd_type", "typewriter"),
            ("snd_scissor", "laptop_scissor"),
            ("snd_bubble", "pop_bubble"),
            ("snd_castanet", "finger_snap"),
            ("snd_dewchime", "soft_rain_chime"),
        ]
        for _, code in self._snd_items:
            self.key_snd_combo.addItem("", code)
        self.key_snd_combo.currentIndexChanged.connect(self._on_key_sound_theme_changed)

        self.lbl_err_snd = QLabel()
        self.err_snd_combo = make_adaptive_combo(self, 22)
        self._err_snd_items = [
            ("snd_silent", "silent"),
            ("err_snd_marimba", "marimba_dip"),
            ("err_snd_xylo", "xylophone_soft"),
            ("err_snd_kalimba", "kalimba_drop"),
            ("err_snd_celesta", "celesta_chime"),
            ("err_snd_glock", "glockenspiel"),
            ("err_snd_musicbox", "music_box_dip"),
            ("err_snd_bell", "bell"),
            ("err_snd_crystal", "crystal_bell"),
            ("err_snd_windchime", "wind_chime"),
            ("err_snd_bowl", "singing_bowl"),
            ("err_snd_handpan", "handpan_tap"),
            ("err_snd_harp", "harp_pluck"),
            ("err_snd_pizz", "pizzicato"),
            ("err_snd_piano", "piano_soft"),
            ("err_snd_rhodes", "rhodes_warm"),
            ("err_snd_vibe", "vibraphone"),
            ("err_snd_plop", "water_plop"),
            ("err_snd_bubbledip", "bubble_dip"),
            ("err_snd_bamboo", "bamboo_double"),
            ("err_snd_wood", "wood_clack"),
            ("err_snd_knock", "double_knock"),
            ("err_snd_pebble", "pebble_double"),
            ("err_snd_ceramic", "ceramic_ding"),
            ("err_snd_temple", "temple_wood"),
            ("err_snd_rainecho", "raindrop_echo"),
            ("err_snd_flute", "flute_puff"),
            ("err_snd_ocarina", "ocarina_soft"),
            ("err_snd_thud", "thud"),
            ("err_snd_buzz", "buzz"),
            ("err_snd_retro", "retro_miss"),
        ]
        for _, ecode in self._err_snd_items:
            self.err_snd_combo.addItem("", ecode)
        self.err_snd_combo.currentIndexChanged.connect(self._on_error_sound_theme_changed)

        # Independent Keystroke Sound Volume slider (0..100%) + live preview
        self.lbl_key_vol = QLabel()
        self.key_vol_wrap = QWidget()
        kv_row = QHBoxLayout(self.key_vol_wrap)
        kv_row.setContentsMargins(0, 0, 0, 0)
        kv_row.setSpacing(6)
        self.key_vol_slider = QSlider(Qt.Horizontal)
        self.key_vol_slider.setRange(0, 100)
        self.key_vol_slider.setSingleStep(5)
        self.key_vol_slider.setMinimumWidth(110)
        self.key_vol_slider.valueChanged.connect(self._on_volume_sliders_changed)
        self.key_vol_slider.sliderReleased.connect(self._preview_key_sound)
        self.key_vol_val_lbl = QLabel("80%")
        self.key_vol_val_lbl.setMinimumWidth(38)
        self.btn_preview_key_snd = QPushButton("▶")
        self.btn_preview_key_snd.setFixedWidth(32)
        self.btn_preview_key_snd.clicked.connect(self._preview_key_sound)
        kv_row.addWidget(self.key_vol_slider, 1)
        kv_row.addWidget(self.key_vol_val_lbl)
        kv_row.addWidget(self.btn_preview_key_snd)

        # Independent Error Sound Volume slider (0..100%) + live preview
        self.lbl_err_vol = QLabel()
        self.err_vol_wrap = QWidget()
        ev_row = QHBoxLayout(self.err_vol_wrap)
        ev_row.setContentsMargins(0, 0, 0, 0)
        ev_row.setSpacing(6)
        self.err_vol_slider = QSlider(Qt.Horizontal)
        self.err_vol_slider.setRange(0, 100)
        self.err_vol_slider.setSingleStep(5)
        self.err_vol_slider.setMinimumWidth(110)
        self.err_vol_slider.valueChanged.connect(self._on_volume_sliders_changed)
        self.err_vol_slider.sliderReleased.connect(self._preview_error_sound)
        self.err_vol_val_lbl = QLabel("70%")
        self.err_vol_val_lbl.setMinimumWidth(38)
        self.btn_preview_err_snd = QPushButton("▶")
        self.btn_preview_err_snd.setFixedWidth(32)
        self.btn_preview_err_snd.clicked.connect(self._preview_error_sound)
        ev_row.addWidget(self.err_vol_slider, 1)
        ev_row.addWidget(self.err_vol_val_lbl)
        ev_row.addWidget(self.btn_preview_err_snd)

        self.lbl_fg_style = QLabel()
        self.lbl_fg_style.setVisible(False)
        self.fg_style_combo = make_adaptive_combo(self, 12)
        self.fg_style_combo.setVisible(False)
        self._fg_items = [
            ("fg_style_classic", "classic"),
            ("fg_style_off", "off"),
        ]
        for _, scode in self._fg_items:
            self.fg_style_combo.addItem("", scode)
        self.fg_style_combo.currentIndexChanged.connect(self._apply_changes)

        self.lbl_fg_op = QLabel()
        self.fg_op_spin = QSpinBox()
        self.fg_op_spin.setRange(0, 90)
        self.fg_op_spin.setSingleStep(5)
        self.fg_op_spin.setSuffix("%")
        self.fg_op_spin.valueChanged.connect(self._apply_changes)

        # Pastel Accuracy Key Color Opacity Slider (15%..100%)
        self.lbl_m_op = QLabel()
        self.m_op_wrap = QWidget()
        mop_row = QHBoxLayout(self.m_op_wrap)
        mop_row.setContentsMargins(0, 0, 0, 0)
        mop_row.setSpacing(8)
        self.m_op_slider = QSlider(Qt.Horizontal)
        self.m_op_slider.setRange(15, 100)
        self.m_op_slider.setValue(85)
        self.m_op_val_lbl = QLabel("85%")
        self.m_op_val_lbl.setMinimumWidth(42)
        self.m_op_slider.valueChanged.connect(self._on_pastel_sliders_changed)
        mop_row.addWidget(self.m_op_slider, 1)
        mop_row.addWidget(self.m_op_val_lbl)

        # Pastel Accuracy Key Color Saturation Slider (20%..160%)
        self.lbl_m_sat = QLabel()
        self.m_sat_wrap = QWidget()
        msat_row = QHBoxLayout(self.m_sat_wrap)
        msat_row.setContentsMargins(0, 0, 0, 0)
        msat_row.setSpacing(8)
        self.m_sat_slider = QSlider(Qt.Horizontal)
        self.m_sat_slider.setRange(20, 160)
        self.m_sat_slider.setValue(90)
        self.m_sat_val_lbl = QLabel("90%")
        self.m_sat_val_lbl.setMinimumWidth(42)
        self.m_sat_slider.valueChanged.connect(self._on_pastel_sliders_changed)
        msat_row.addWidget(self.m_sat_slider, 1)
        msat_row.addWidget(self.m_sat_val_lbl)

        self.lbl_drill_cnt = QLabel()
        self.drill_cnt_spin = QSpinBox()
        self.drill_cnt_spin.setRange(30, 100)
        self.drill_cnt_spin.setSingleStep(10)
        self.drill_cnt_spin.valueChanged.connect(self._apply_changes)

        self.lbl_word_cnt = QLabel()
        self.word_cnt_spin = QSpinBox()
        self.word_cnt_spin.setRange(5, 80)
        self.word_cnt_spin.setSingleStep(3)
        self.word_cnt_spin.valueChanged.connect(self._apply_changes)

        self.lbl_anim_mode = QLabel()
        self.anim_mode_combo = make_adaptive_combo(self, 16)
        self._anim_mode_items = [
            ("anim_full", "full"),
            ("anim_lightweight", "lightweight"),
            ("anim_off", "off"),
        ]
        for _, acode in self._anim_mode_items:
            self.anim_mode_combo.addItem("", acode)
        self.anim_mode_combo.currentIndexChanged.connect(self._apply_changes)

        self.chk_sfx = QCheckBox()
        self.chk_sfx.toggled.connect(self._apply_changes)
        self.chk_anim = QCheckBox()
        self.chk_anim.toggled.connect(self._apply_changes)
        self.chk_fg = QCheckBox()
        self.chk_fg.toggled.connect(self._apply_changes)
        self.chk_hide_spd_95 = QCheckBox()
        self.chk_hide_spd_95.toggled.connect(self._apply_changes)
        self.chk_game_kb = QCheckBox()
        self.chk_game_kb.toggled.connect(self._apply_changes)
        self.chk_game_hand = QCheckBox()
        self.chk_game_hand.toggled.connect(self._apply_changes)
        self.chk_cd = QCheckBox()
        self.chk_cd.toggled.connect(self._apply_changes)
        self.chk_solo_start = QCheckBox()
        self.chk_solo_start.toggled.connect(self._on_solo_toggled)

        tp_lay.addWidget(c2)
        tp_lay.addStretch(1)

        # Live Interactive Preview Card for Keyboard Colors, Transparency, Physical Layout & Hand Guide!
        preview_card = QFrame()
        preview_card.setObjectName("Card")
        pv_layout = QVBoxLayout(preview_card)
        pv_layout.setContentsMargins(16, 12, 16, 12)
        pv_layout.setSpacing(8)
        pv_top = QHBoxLayout()
        self.pv_title_lbl = QLabel()
        self.pv_title_lbl.setStyleSheet("font-weight: 700;")
        pv_top.addWidget(self.pv_title_lbl, 1)
        self._pv_target_char = "f"
        self.pv_row_btns: list[tuple[QPushButton, str, str]] = []
        for k_i18n, sample_ch in [
            ("pv_btn_top", "ğ"),
            ("pv_btn_home", "f"),
            ("pv_btn_bot", "ö"),
            ("pv_btn_shift", "İ"),
        ]:
            pb = QPushButton()
            pb.clicked.connect(lambda _c=False, ch=sample_ch: self._set_preview_target(ch))
            pv_top.addWidget(pb)
            self.pv_row_btns.append((pb, k_i18n, sample_ch))
        pv_layout.addLayout(pv_top)

        self.preview_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.preview_kb.setMaximumHeight(225)
        self._preview_sample_stats = {
            "a": {"attempts": 20, "correct": 20},
            "s": {"attempts": 20, "correct": 19},
            "d": {"attempts": 20, "correct": 18},
            "f": {"attempts": 20, "correct": 20},
            "g": {"attempts": 20, "correct": 17},
            "h": {"attempts": 20, "correct": 15},
            "j": {"attempts": 20, "correct": 20},
            "l": {"attempts": 20, "correct": 13},
            "ş": {"attempts": 20, "correct": 19},
            "q": {"attempts": 20, "correct": 20},
            "ğ": {"attempts": 20, "correct": 16},
            "ö": {"attempts": 20, "correct": 14},
        }
        pv_layout.addWidget(self.preview_kb)
        tk_lay.addWidget(c_kb)
        tk_lay.addWidget(preview_card)

        # Card 3 (Tab 3: Profile, Data Backup & Quick-Start Guide)
        c3 = QFrame()
        c3.setObjectName("Card")
        self.g3 = QGridLayout(c3)
        self.g3.setContentsMargins(16, 12, 16, 12)
        self.g3.setSpacing(10)

        self.btn_wiz = QPushButton()
        self.btn_wiz.setObjectName("PrimaryBtn")
        self.btn_wiz.clicked.connect(self._open_keyboard_wizard)
        tk_lay.addWidget(self.btn_wiz)
        tk_lay.addStretch(1)

        self.btn_open_guide = QPushButton()
        self.btn_open_guide.setObjectName("PrimaryBtn")
        self.btn_open_guide.clicked.connect(self._open_user_guide)

        self.btn_profiles = QPushButton()
        self.btn_profiles.clicked.connect(self._open_profile_manager)

        self.btn_backup = QPushButton()
        self.btn_backup.clicked.connect(self._backup_db)

        self.btn_restore = QPushButton()
        self.btn_restore.clicked.connect(self._restore_db)

        self.btn_csv = QPushButton()
        self.btn_csv.clicked.connect(self._export_stats_csv)

        tpr_lay.addWidget(self.chk_solo_start)
        tpr_lay.addWidget(c3)
        tpr_lay.addStretch(1)

        outer.addWidget(wrap_in_scroll_area(content, self))
        self._compact: Optional[bool] = None
        self._reflow(compact=False)
        self.retranslate_ui()

    def _reflow(self, compact: bool) -> None:
        if self._compact is compact:
            return
        self._compact = compact
        for g in (self.g1, self.g_kb, self.g2, self.g3):
            while g.count():
                g.takeAt(0)

        cols = 1 if compact else 2
        # Tab 0 (Display & Fonts): Language, Theme, Typing Font Size
        c1_pairs = [
            (self.lbl_lang, self.lang_combo),
            (self.lbl_theme, self.theme_combo),
            (self.lbl_font, self.font_spin),
        ]
        for idx, (l, w) in enumerate(c1_pairs):
            self.g1.addWidget(l, idx // cols, (idx % cols) * 2)
            self.g1.addWidget(w, idx // cols, (idx % cols) * 2 + 1)

        # Tab 1 (Keyboard & Input): Physical Layout, Input Mode, Color Mode, Guide Transparency, Pastel Sliders
        kb_pairs = [
            (self.lbl_phys, self.phys_combo),
            (self.lbl_imode, self.imode_combo),
            (self.lbl_kb_mode, self.kb_color_combo),
            (self.lbl_fg_op, self.fg_op_spin),
            (self.lbl_m_op, self.m_op_wrap),
            (self.lbl_m_sat, self.m_sat_wrap),
        ]
        for idx, (l, w) in enumerate(kb_pairs):
            self.g_kb.addWidget(l, idx // cols, (idx % cols) * 2)
            self.g_kb.addWidget(w, idx // cols, (idx % cols) * 2 + 1)
        kb_base_r = (len(kb_pairs) + cols - 1) // cols
        self.g_kb.addWidget(self.chk_fg, kb_base_r, 0, 1, 2)

        # Tab 2 (Audio, Practice & Animation)
        c2_pairs = [
            (self.lbl_course_tier, self.course_tier_combo),
            (self.lbl_custom_cpm, self.custom_cpm_spin),
            (self.lbl_snd, self.key_snd_combo),
            (self.lbl_err_snd, self.err_snd_combo),
            (self.lbl_key_vol, self.key_vol_wrap),
            (self.lbl_err_vol, self.err_vol_wrap),
            (self.lbl_anim_mode, self.anim_mode_combo),
            (self.lbl_goal, self.goal_spin),
            (self.lbl_weak, self.weak_ratio_spin),
            (self.lbl_drill_cnt, self.drill_cnt_spin),
            (self.lbl_word_cnt, self.word_cnt_spin),
            (self.lbl_mpos, self.mpos_combo),
            (self.lbl_sent_tr, self.sent_trans_combo),
        ]
        for idx, (l, w) in enumerate(c2_pairs):
            self.g2.addWidget(l, idx // cols, (idx % cols) * 2)
            self.g2.addWidget(w, idx // cols, (idx % cols) * 2 + 1)

        base_r = (len(c2_pairs) + cols - 1) // cols
        all_chks = (self.chk_hide_spd_95, self.chk_sfx, self.chk_anim, self.chk_game_kb, self.chk_game_hand, self.chk_cd)
        for idx, chk in enumerate(all_chks):
            self.g2.addWidget(chk, base_r + (idx // cols), (idx % cols) * 2, 1, 2)

        # Tab 3 (Profile, Data & Guide)
        btns = [self.btn_open_guide, self.btn_profiles, self.btn_backup, self.btn_restore, self.btn_csv]
        b_cols = 2 if compact else 3
        for idx, b in enumerate(btns):
            self.g3.addWidget(b, idx // b_cols, idx % b_cols)

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._reflow(compact=(event.size().width() < 860))
        super().resizeEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.hdr_lbl.setText(t("set_title"))
        self.settings_tabs.setTabText(0, t("set_tab_display"))
        self.settings_tabs.setTabText(1, t("set_tab_keyboard"))
        self.settings_tabs.setTabText(2, t("set_tab_practice"))
        self.settings_tabs.setTabText(3, t("set_tab_profile"))
        self.btn_open_guide.setText(t("btn_open_guide"))
        self.lbl_lang.setText(t("set_lang"))
        self.lbl_theme.setText(t("set_theme"))
        self.lbl_phys.setText(t("set_phys_kb"))
        self.lbl_imode.setText(t("set_imode"))
        self.lbl_kb_mode.setText(t("set_kb_mode"))
        self.lbl_mpos.setText(t("set_mpos"))
        self.lbl_sent_tr.setText(t("set_sent_trans"))
        self.lbl_font.setText(t("set_font_size"))
        self.font_card_title_lbl.setText(t("set_font_card_title"))
        self.lbl_ui_font.setText(t("set_ui_font"))
        self.lbl_typing_font.setText(t("set_typing_font"))
        self.chk_ui_bold.setText(t("chk_ui_bold"))
        self.chk_typing_bold.setText(t("chk_typing_bold"))
        self.ui_font_combo.blockSignals(True)
        self.ui_font_combo.setItemText(0, t("font_auto_ui"))
        self.ui_font_combo.blockSignals(False)
        refresh_combo_popup_width(self.ui_font_combo)
        self.typing_font_combo.blockSignals(True)
        self.typing_font_combo.setItemText(0, t("font_auto_mono"))
        self.typing_font_combo.blockSignals(False)
        refresh_combo_popup_width(self.typing_font_combo)
        self.ui_font_preview_lbl.setText(t("font_preview_ui_lbl"))
        self.typing_font_preview_lbl.setText(t("font_preview_typing_lbl"))
        self.lbl_goal.setText(t("set_goal"))
        self.lbl_course_tier.setText(t("lbl_course_tier"))
        self.lbl_custom_cpm.setText(t("set_custom_cpm"))
        self.custom_cpm_spin.setSpecialValueText(t("set_custom_cpm_auto"))
        self.custom_cpm_spin.setSuffix(f" {t('unit_cpm_short')}")
        self.lbl_weak.setText(t("set_weak_ratio"))
        self.lbl_drill_cnt.setText(t("set_drill_count"))
        self.lbl_word_cnt.setText(t("set_word_count"))
        self.drill_cnt_spin.setSuffix(f" {t('unit_keystrokes')}")
        self.word_cnt_spin.setSuffix(f" {t('unit_words')}")
        self.lbl_fg_style.setText(t("set_fg_style"))
        self.lbl_fg_op.setText(t("set_fg_transparency"))
        self.lbl_m_op.setText(t("set_mastery_opacity"))
        self.lbl_m_sat.setText(t("set_mastery_saturation"))
        self.lbl_snd.setText(t("set_key_snd"))
        self.lbl_err_snd.setText(t("set_err_snd"))
        self.lbl_key_vol.setText(t("set_key_sound_volume"))
        self.lbl_err_vol.setText(t("set_error_sound_volume"))
        self.btn_preview_key_snd.setToolTip(t("btn_sound_preview"))
        self.btn_preview_err_snd.setToolTip(t("btn_sound_preview"))
        self.lbl_anim_mode.setText(t("lbl_anim_mode"))
        self.pv_title_lbl.setText(t("set_preview_title"))
        for pb, k_i18n, _ in self.pv_row_btns:
            pb.setText(t(k_i18n))

        for cb, items in [
            (self.theme_combo, self._theme_items),
            (self.phys_combo, self._phys_items),
            (self.imode_combo, self._imode_items),
            (self.kb_color_combo, self._kb_items),
            (self.mpos_combo, self._mpos_items),
            (self.sent_trans_combo, self._str_items),
            (self.fg_style_combo, self._fg_items),
            (self.key_snd_combo, self._snd_items),
            (self.err_snd_combo, self._err_snd_items),
            (self.anim_mode_combo, self._anim_mode_items),
            (self.course_tier_combo, self._tier_items),
        ]:
            cb.blockSignals(True)
            for idx, (k, _) in enumerate(items):
                cb.setItemText(idx, t(k))
            cb.blockSignals(False)
            refresh_combo_popup_width(cb)
        refresh_combo_popup_width(self.lang_combo)

        self.chk_hide_spd_95.setText(t("chk_hide_speed_95"))
        self.chk_sfx.setText(t("chk_sfx"))
        self.chk_anim.setText(t("chk_anim"))
        self.chk_fg.setText(t("chk_finger_guide"))
        self.chk_game_kb.setText(t("chk_game_kb"))
        self.chk_game_hand.setText(t("chk_game_hand"))
        self.chk_cd.setText(t("chk_resume_cd"))
        self.chk_solo_start.setText(t("chk_solo_auto_start"))

        self.btn_wiz.setText(t("btn_run_kb_wizard"))
        self.btn_profiles.setText(t("btn_manage_profiles"))
        self.btn_backup.setText(t("btn_backup"))
        self.btn_restore.setText(t("btn_restore"))
        self.btn_csv.setText(t("btn_export_stats"))
        self.refresh()

    def refresh(self) -> None:
        self._loading = True
        s = self.app_mgr.settings
        for combo, val in [
            (self.lang_combo, self.app_mgr.i18n.current_lang),
            (self.theme_combo, s.get("theme", "light")),
            (self.phys_combo, s.get("physical_keyboard", "ansi")),
            (self.imode_combo, s.get("input_mode", "internal_tr_q")),
            (self.kb_color_combo, s.get("keyboard_color_mode", "mastery")),
            (self.mpos_combo, s.get("meaning_position", "beside")),
            (self.sent_trans_combo, s.get("sentence_translation", "off")),
            (self.fg_style_combo, s.get("finger_guide_style", "natural")),
            (self.key_snd_combo, s.get("key_sound_theme", "clack_abs")),
            (self.err_snd_combo, s.get("error_sound_theme", "marimba_dip")),
            (self.course_tier_combo, s.get("course_tier", "starter")),
            (self.anim_mode_combo, s.get("animation_mode", "full" if s.get("animations", True) else "off")),
            (self.ui_font_combo, s.get("ui_font_family", "auto")),
            (self.typing_font_combo, s.get("font_family", "auto_mono")),
        ]:
            idx = combo.findData(val)
            if idx >= 0:
                combo.setCurrentIndex(idx)

        self.chk_ui_bold.setChecked(bool(s.get("ui_font_bold", False)))
        self.chk_typing_bold.setChecked(bool(s.get("typing_font_bold", False)))
        self.font_spin.setValue(int(s.get("font_size", 22)))
        self.custom_cpm_spin.setValue(int(s.get("custom_target_cpm", 0)))
        self.goal_spin.setValue(int(self.app_mgr.active_profile.get("daily_goal_minutes", 15)))
        w_cfg = s.get("adaptive_weights", {"weak": 60, "normal": 30, "strong": 10})
        self.weak_ratio_spin.setValue(int(w_cfg.get("weak", 60)))
        self.drill_cnt_spin.setValue(int(s.get("drill_char_count", 32)))
        self.word_cnt_spin.setValue(int(s.get("lesson_word_count", 18)))
        self.fg_op_spin.setValue(int(s.get("finger_guide_transparency", 45)))
        m_op = int(s.get("mastery_color_opacity", 100 - int(s.get("mastery_color_transparency", 15))))
        m_sat = int(s.get("mastery_color_saturation", 90))
        self.m_op_slider.setValue(m_op)
        self.m_op_val_lbl.setText(f"{m_op}%")
        self.m_sat_slider.setValue(m_sat)
        self.m_sat_val_lbl.setText(f"{m_sat}%")
        k_vol = int(s.get("key_sound_volume", 80))
        e_vol = int(s.get("error_sound_volume", 70))
        self.key_vol_slider.setValue(k_vol)
        self.key_vol_val_lbl.setText(f"{k_vol}%")
        self.err_vol_slider.setValue(e_vol)
        self.err_vol_val_lbl.setText(f"{e_vol}%")
        self.chk_hide_spd_95.setChecked(bool(s.get("hide_speed_below_acc", True)))
        self.chk_sfx.setChecked(bool(s.get("sfx_error", True)))
        self.chk_anim.setChecked(bool(s.get("animations", True)))
        self.chk_fg.setChecked(bool(s.get("show_finger_guide", True)) and s.get("finger_guide_style", "natural") != "off")
        self.chk_game_kb.setChecked(bool(s.get("game_show_keyboard", True)))
        self.chk_game_hand.setChecked(bool(s.get("game_show_hand", True)))
        self.chk_cd.setChecked(bool(s.get("game_resume_countdown", True)))
        auto_flag = self.app_mgr.repo.get_dataset_metadata("skip_profile_selector") == "1" or bool(s.get("skip_profile_selector", False))
        self.chk_solo_start.setChecked(auto_flag)
        self._loading = False
        self._update_font_preview()
        self._update_preview_keyboard()

    def _update_font_preview(self) -> None:
        s = self.app_mgr.settings
        tokens = ThemeManager.get_tokens(s.get("theme", "light"))
        ui_fam = str(s.get("ui_font_family", "auto"))
        ui_bold = bool(s.get("ui_font_bold", False))
        tp_fam = resolve_typing_font_family(str(s.get("font_family", "auto_mono")))
        tp_bold = bool(s.get("typing_font_bold", False))
        tp_sz = int(s.get("font_size", 22))

        self.font_preview_box.setStyleSheet(
            f"background-color: {tokens.bg_elevated}; border: 1px solid {tokens.border}; border-radius: 8px;"
        )
        ui_css_fam = f"'{ui_fam}', 'Malgun Gothic', 'Segoe UI', sans-serif" if ui_fam != "auto" else "'Inter', 'Pretendard', 'Segoe UI', 'Malgun Gothic', sans-serif"
        self.ui_font_preview_lbl.setStyleSheet(
            f"font-family: {ui_css_fam}; font-size: 13px; font-weight: {'700' if ui_bold else '400'}; "
            f"color: {tokens.text_secondary}; background: transparent; border: none;"
        )
        self.typing_font_preview_lbl.setStyleSheet(
            f"font-family: '{tp_fam}', 'Consolas', monospace; font-size: {min(26, max(15, tp_sz))}px; "
            f"font-weight: {'700' if tp_bold else '400'}; color: {tokens.text_primary}; background: transparent; border: none;"
        )

    def _set_preview_target(self, ch: str) -> None:
        self._pv_target_char = ch
        self._update_preview_keyboard()

    def _on_pastel_sliders_changed(self) -> None:
        self.m_op_val_lbl.setText(f"{self.m_op_slider.value()}%")
        self.m_sat_val_lbl.setText(f"{self.m_sat_slider.value()}%")
        self._apply_changes()

    def _on_volume_sliders_changed(self) -> None:
        self.key_vol_val_lbl.setText(f"{self.key_vol_slider.value()}%")
        self.err_vol_val_lbl.setText(f"{self.err_vol_slider.value()}%")
        self._apply_changes()

    def _on_key_sound_theme_changed(self) -> None:
        self._apply_changes()
        if not self._loading:
            self._preview_key_sound()

    def _on_error_sound_theme_changed(self) -> None:
        self._apply_changes()
        if not self._loading:
            self._preview_error_sound()

    def _preview_key_sound(self) -> None:
        theme = str(self.key_snd_combo.currentData() or "mechanical")
        vol = int(self.key_vol_slider.value())
        if theme != "silent" and vol > 0:
            prev_muted = self.app_mgr.sound.muted
            self.app_mgr.sound.muted = False
            self.app_mgr.sound.play_key(theme, volume=vol)
            self.app_mgr.sound.muted = prev_muted

    def _preview_error_sound(self) -> None:
        theme = str(self.err_snd_combo.currentData() or "buzz")
        vol = int(self.err_vol_slider.value())
        if theme != "silent" and vol > 0:
            prev_muted = self.app_mgr.sound.muted
            self.app_mgr.sound.muted = False
            self.app_mgr.sound.play_error(theme=theme, enabled=True, volume=vol)
            self.app_mgr.sound.muted = prev_muted

    def _update_preview_keyboard(self) -> None:
        s = self.app_mgr.settings
        sel_style = str(s.get("finger_guide_style", "minimal"))
        fg_on = bool(s.get("show_finger_guide", True)) and sel_style != "off"
        cm = str(s.get("keyboard_color_mode", "mastery"))
        m_op = int(s.get("mastery_color_opacity", 100 - int(s.get("mastery_color_transparency", 15))))
        m_sat = int(s.get("mastery_color_saturation", 90))
        self.preview_kb.set_theme(s.get("theme", "light"))
        self.preview_kb.configure(
            physical_type=s.get("physical_keyboard", "ansi"),
            color_mode="mastery" if cm == "hidden" else cm,
            blind_level=1,
            dashboard_full_active=False,
            show_finger_guide=fg_on,
            finger_guide_style=sel_style,
            finger_guide_transparency=int(s.get("finger_guide_transparency", 45)),
            mastery_color_opacity=m_op,
            mastery_color_saturation=m_sat,
        )
        self.preview_kb.set_state(
            char_stats_map=self._preview_sample_stats,
            active_chars=set(),
            next_target_char=self._pv_target_char,
        )

    def _on_solo_toggled(self, checked: bool) -> None:
        if self._loading:
            return
        self.app_mgr.repo.set_dataset_metadata("skip_profile_selector", "1" if checked else "0")
        self.app_mgr.update_settings({"skip_profile_selector": checked})

    def _apply_changes(self) -> None:
        if self._loading:
            return
        weak_v = int(self.weak_ratio_spin.value())
        rem = max(0, 100 - weak_v)
        sfx_on = self.chk_sfx.isChecked()
        fg_on = self.chk_fg.isChecked()
        sel_style = "classic" if fg_on else "off"
        anim_mode = str(self.anim_mode_combo.currentData() or "full")
        anim_bool = self.chk_anim.isChecked() and anim_mode != "off"
        self.app_mgr.update_settings({
            "ui_language": self.lang_combo.currentData(),
            "theme": self.theme_combo.currentData(),
            "physical_keyboard": self.phys_combo.currentData(),
            "input_mode": self.imode_combo.currentData(),
            "keyboard_color_mode": self.kb_color_combo.currentData(),
            "meaning_position": self.mpos_combo.currentData(),
            "sentence_translation": self.sent_trans_combo.currentData(),
            "ui_font_family": self.ui_font_combo.currentData() or "auto",
            "ui_font_bold": self.chk_ui_bold.isChecked(),
            "font_family": self.typing_font_combo.currentData() or "auto_mono",
            "typing_font_bold": self.chk_typing_bold.isChecked(),
            "font_size": int(self.font_spin.value()),
            "adaptive_weights": {"weak": weak_v, "normal": int(rem * 0.75), "strong": rem - int(rem * 0.75)},
            "drill_char_count": int(self.drill_cnt_spin.value()),
            "lesson_word_count": int(self.word_cnt_spin.value()),
            "finger_guide_style": sel_style,
            "finger_guide_transparency": int(self.fg_op_spin.value()),
            "mastery_color_opacity": int(self.m_op_slider.value()),
            "mastery_color_transparency": 100 - int(self.m_op_slider.value()),
            "mastery_color_saturation": int(self.m_sat_slider.value()),
            "hide_speed_below_acc": self.chk_hide_spd_95.isChecked(),
            "key_sound_theme": self.key_snd_combo.currentData(),
            "error_sound_theme": self.err_snd_combo.currentData(),
            "course_tier": self.course_tier_combo.currentData() or "starter",
            "custom_target_cpm": int(self.custom_cpm_spin.value()),
            "key_sound_volume": int(self.key_vol_slider.value()),
            "error_sound_volume": int(self.err_vol_slider.value()),
            "sfx_correct": sfx_on,
            "sfx_error": sfx_on,
            "sfx_game": sfx_on,
            "sfx_record": sfx_on,
            "animations": anim_bool,
            "animation_mode": anim_mode,
            "show_finger_guide": fg_on,
            "game_show_keyboard": self.chk_game_kb.isChecked(),
            "game_show_hand": self.chk_game_hand.isChecked(),
            "game_resume_countdown": self.chk_cd.isChecked(),
        })
        self._update_font_preview()
        self._update_preview_keyboard()
        self.settingsUpdated.emit()

    def _on_goal_changed(self, val: int) -> None:
        if self._loading:
            return
        self.app_mgr.repo.update_profile_progress(self.app_mgr.profile_id, daily_goal_minutes=val)
        self.app_mgr.reload_profile()
        self.settingsUpdated.emit()

    def _open_user_guide(self) -> None:
        dlg = UserGuideDialog(self.app_mgr, self)
        dlg.exec()

    def _open_keyboard_wizard(self) -> None:
        dlg = KeyboardSetupWizardDialog(self.app_mgr, self)
        if dlg.exec():
            self.refresh()
            self.settingsUpdated.emit()

    def _open_profile_manager(self) -> None:
        dlg = ProfileManagerDialog(self.app_mgr, self)
        dlg.profileChanged.connect(self._on_profile_changed_from_dlg)
        dlg.exec()

    def _on_profile_changed_from_dlg(self) -> None:
        self.refresh()
        self.profileSwitched.emit()

    def _backup_db(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getSaveFileName(self, t("btn_backup"), "turkish_typing_backup.db", "SQLite DB (*.db)")
        if fp:
            out = self.app_mgr.db.create_backup(Path(fp), prefix="manual")
            QMessageBox.information(self, t("msg_info_title"), t("msg_backup_saved", path=str(out)))

    def _restore_db(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getOpenFileName(self, t("btn_restore"), "", "SQLite DB (*.db)")
        if fp:
            try:
                self.app_mgr.db.restore_backup(Path(fp))
                self.app_mgr.active_profile = self.app_mgr.repo.ensure_default_profile()
                self.refresh()
                self.profileSwitched.emit()
                QMessageBox.information(self, t("msg_info_title"), t("msg_backup_restored"))
            except Exception as e:
                QMessageBox.warning(self, t("msg_info_title"), str(e))

    def _export_stats_csv(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getSaveFileName(self, t("btn_export_stats"), "turkish_mastery_stats.csv", "CSV Files (*.csv)")
        if fp:
            n = self.app_mgr.repo.export_statistics_csv(self.app_mgr.profile_id, Path(fp))
            QMessageBox.information(self, t("msg_info_title"), t("msg_csv_exported", n=n))
