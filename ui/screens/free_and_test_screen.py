"""Responsive, 100% localized Free Practice Screen & Standard Typing Certification Screen."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Set

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.lesson_generator import GeneratedLesson, load_text_file_safely
from core.session_manager import AppSessionManager
from core.turkish_text import ALL_TR_Q_LETTERS, normalize_tr, tr_lower, tr_upper
from ui.widgets.keyboard_widget import KeyboardWidget
from ui.widgets.ui_helpers import make_adaptive_combo, refresh_combo_popup_width, wrap_in_scroll_area


class FreePracticeScreen(QWidget):
    """Responsive Free Practice screen with dynamic reflow, adaptive dropdowns, and full i18n."""

    startGeneratedSession = Signal(str, object, str, str, object)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.custom_selected_chars: Set[str] = {"a", "s", "d", "f", "j", "k", "l", "ş", "i"}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        hdr_row = QBoxLayout(QBoxLayout.LeftToRight)
        self.hdr_row = hdr_row
        self.hdr_lbl = QLabel()
        self.hdr_lbl.setWordWrap(True)
        self.hdr_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        hdr_row.addWidget(self.hdr_lbl, 1)

        pre_bar = QHBoxLayout()
        self.lbl_preset = QLabel()
        self.preset_combo = make_adaptive_combo(self, 12)
        self.preset_combo.currentIndexChanged.connect(self._load_selected_preset)
        self.btn_save_pre = QPushButton()
        self.btn_save_pre.clicked.connect(self._save_preset)
        self.btn_del_pre = QPushButton()
        self.btn_del_pre.clicked.connect(self._delete_preset)
        pre_bar.addWidget(self.lbl_preset)
        pre_bar.addWidget(self.preset_combo)
        pre_bar.addWidget(self.btn_save_pre)
        pre_bar.addWidget(self.btn_del_pre)
        hdr_row.addLayout(pre_bar)
        root.addLayout(hdr_row)

        # Core 3 Settings Card (responsive grid)
        core_card = QFrame()
        core_card.setObjectName("Card")
        self.c_grid = QGridLayout(core_card)
        self.c_grid.setContentsMargins(16, 12, 16, 12)
        self.c_grid.setSpacing(10)

        self.lbl_type = QLabel()
        self.type_combo = make_adaptive_combo(self, 14)
        self._type_items = [
            ("ptype_words", "words"),
            ("ptype_key_drill", "key_drill"),
            ("ptype_combo", "combo"),
            ("ptype_same_repeat", "same_key_repeat"),
            ("ptype_sent_short", "sentences_short"),
            ("ptype_sent_long", "sentences_long"),
            ("ptype_paragraphs", "paragraphs"),
            ("ptype_custom_txt", "custom_text"),
        ]
        for _, code in self._type_items:
            self.type_combo.addItem("", code)
        self.type_combo.currentIndexChanged.connect(self._sync_field_visibility)

        self.lbl_scope = QLabel()
        self.scope_combo = make_adaptive_combo(self, 14)
        self._scope_items = [
            ("scope_full", "full"),
            ("scope_home_base8", "home_base8"),
            ("scope_home", "home"),
            ("scope_top_base8", "top_base8"),
            ("scope_top", "top"),
            ("scope_bottom_base8", "bottom_base8"),
            ("scope_bottom", "bottom"),
            ("scope_home_top", "home_top"),
            ("scope_home_bottom", "home_bottom"),
            ("scope_center6", "center_reach"),
            ("scope_special", "turkish_special"),
            ("scope_weak", "weak_focus"),
            ("scope_num_sym", "numbers_symbols"),
            ("scope_shift", "shift_upper"),
            ("scope_altgr", "altgr"),
            ("scope_left", "left_hand"),
            ("scope_right", "right_hand"),
            ("scope_f_l_idx", "finger:L_INDEX"),
            ("scope_f_r_idx", "finger:R_INDEX"),
            ("scope_f_r_pnk", "finger:R_PINKY"),
            ("scope_custom", "custom"),
        ]
        for _, code in self._scope_items:
            self.scope_combo.addItem("", code)
        self.scope_combo.currentIndexChanged.connect(self._sync_field_visibility)

        self.lbl_dur = QLabel()
        self.duration_combo = make_adaptive_combo(self, 12)
        self._dur_items = [("dur_unlimited", 0), ("dur_1m", 60), ("dur_3m", 180), ("dur_5m", 300)]
        for _, sec in self._dur_items:
            self.duration_combo.addItem("", sec)

        self.lbl_count = QLabel()
        self.drill_count_spin = QSpinBox()
        self.drill_count_spin.setRange(30, 100)
        self.drill_count_spin.setSingleStep(10)
        self.drill_count_spin.setValue(int(self.app_mgr.settings.get("drill_char_count", 60)))
        self.drill_count_spin.valueChanged.connect(lambda v: self.app_mgr.update_settings({"drill_char_count": int(v)}))

        self.word_count_spin = QSpinBox()
        self.word_count_spin.setRange(5, 80)
        self.word_count_spin.setSingleStep(3)
        self.word_count_spin.setValue(int(self.app_mgr.settings.get("lesson_word_count", 18)))
        self.word_count_spin.valueChanged.connect(lambda v: self.app_mgr.update_settings({"lesson_word_count": int(v)}))

        root.addWidget(core_card)

        # Collapsible Advanced Settings
        self.btn_toggle_adv = QPushButton()
        self.btn_toggle_adv.setCheckable(True)
        self.btn_toggle_adv.toggled.connect(self._toggle_advanced)
        root.addWidget(self.btn_toggle_adv)

        self.adv_card = QFrame()
        self.adv_card.setObjectName("Card")
        self.adv_card.setVisible(False)
        self.a_grid = QGridLayout(self.adv_card)
        self.a_grid.setContentsMargins(16, 12, 16, 12)
        self.a_grid.setSpacing(10)

        self.lbl_wlen = QLabel()
        self.len_combo = make_adaptive_combo(self, 10)
        self._len_items = [("len_mixed", "mixed"), ("len_short", "short"), ("len_med", "medium"), ("len_long", "long")]
        for _, c in self._len_items:
            self.len_combo.addItem("", c)

        self.lbl_freq = QLabel()
        self.freq_combo = make_adaptive_combo(self, 10)
        self._freq_items = [("freq_all", 0), ("freq_100", 100), ("freq_500", 500), ("freq_1000", 1000), ("freq_5000", 5000)]
        for _, v in self._freq_items:
            self.freq_combo.addItem("", v)

        self.lbl_cat = QLabel()
        self.cat_combo = make_adaptive_combo(self, 10)
        self._cat_items = [
            ("cat_all", "all"), ("cat_daily", "daily"), ("cat_food", "food"), ("cat_animal", "animal"),
            ("cat_nature", "nature"), ("cat_body", "body"), ("cat_color", "color"), ("cat_number", "number"),
            ("cat_verb", "verb"), ("cat_adj", "adj"), ("cat_tech", "tech"),
        ]
        for _, c in self._cat_items:
            self.cat_combo.addItem("", c)

        self.lbl_bot = QLabel()
        self.bottom_ratio_spin = QDoubleSpinBox()
        self.bottom_ratio_spin.setRange(0.20, 1.00)
        self.bottom_ratio_spin.setSingleStep(0.05)
        self.bottom_ratio_spin.setValue(float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)))

        self.lbl_tmode = QLabel()
        self.tmode_combo = make_adaptive_combo(self, 12)
        self._tmode_items = [("tmode_auto", "auto"), ("tmode_acc", "accuracy_first"), ("tmode_spd", "speed_first")]
        for _, c in self._tmode_items:
            self.tmode_combo.addItem("", c)

        self.chk_cap = QCheckBox()
        self.chk_manual_space = QCheckBox()
        self.chk_manual_space.setChecked(bool(self.app_mgr.settings.get("manual_space_advance", False)))
        self.chk_manual_space.toggled.connect(lambda v: self.app_mgr.update_settings({"manual_space_advance": v}))

        root.addWidget(self.adv_card)

        # Interactive Custom Key Selector
        self.custom_kb_box = QFrame()
        self.custom_kb_box.setObjectName("Card")
        ck_layout = QVBoxLayout(self.custom_kb_box)
        self.custom_keys_lbl = QLabel()
        self.custom_keys_lbl.setWordWrap(True)
        self.picker_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.picker_kb.configure(color_mode="mono", dashboard_full_active=True, show_finger_guide=False)
        self.picker_kb.keyClicked.connect(self._on_picker_key_clicked)
        ck_layout.addWidget(self.custom_keys_lbl)
        ck_layout.addWidget(self.picker_kb)
        root.addWidget(self.custom_kb_box)

        # Custom Text / TXT Loader Box
        self.custom_txt_box = QFrame()
        self.custom_txt_box.setObjectName("Card")
        ct_layout = QVBoxLayout(self.custom_txt_box)
        ct_top = QHBoxLayout()
        self.lbl_custom_txt = QLabel()
        self.lbl_custom_txt.setWordWrap(True)
        self.btn_load_file = QPushButton()
        self.btn_load_file.clicked.connect(self._load_txt_file)
        ct_top.addWidget(self.lbl_custom_txt, 1)
        ct_top.addWidget(self.btn_load_file)
        self.custom_text_edit = QPlainTextEdit()
        self.custom_text_edit.setMinimumHeight(90)
        ct_layout.addLayout(ct_top)
        ct_layout.addWidget(self.custom_text_edit)
        root.addWidget(self.custom_txt_box)

        # Insufficient Words Banner with 4 Explicit Alternatives
        self.insuff_card = QFrame()
        self.insuff_card.setObjectName("Card")
        self.insuff_card.setVisible(False)
        in_layout = QVBoxLayout(self.insuff_card)
        self.insuff_lbl = QLabel()
        self.insuff_lbl.setWordWrap(True)
        self.insuff_lbl.setStyleSheet("color: #DC2626; font-weight: bold;")
        alt_grid = QGridLayout()
        self.btn_alt_len = QPushButton()
        self.btn_alt_len.clicked.connect(lambda: (self.len_combo.setCurrentIndex(0), self._start_practice()))
        self.btn_alt_freq = QPushButton()
        self.btn_alt_freq.clicked.connect(lambda: (self.freq_combo.setCurrentIndex(0), self._start_practice()))
        self.btn_alt_scope = QPushButton()
        self.btn_alt_scope.clicked.connect(lambda: (self.scope_combo.setCurrentIndex(0), self._start_practice()))
        self.btn_alt_combo = QPushButton()
        self.btn_alt_combo.clicked.connect(lambda: (self.type_combo.setCurrentIndex(2), self._start_practice()))
        for idx, b in enumerate((self.btn_alt_len, self.btn_alt_freq, self.btn_alt_scope, self.btn_alt_combo)):
            alt_grid.addWidget(b, idx // 2, idx % 2)
        in_layout.addWidget(self.insuff_lbl)
        in_layout.addLayout(alt_grid)
        root.addWidget(self.insuff_card)

        root.addStretch(1)
        self.btn_start = QPushButton()
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setMinimumHeight(42)
        self.btn_start.clicked.connect(self._start_practice)
        root.addWidget(self.btn_start)

        outer.addWidget(wrap_in_scroll_area(content, self))
        self._compact_mode: Optional[bool] = None
        self._reflow_grids(compact=False)
        self.retranslate_ui()
        self.refresh()

    def _reflow_grids(self, compact: bool) -> None:
        if self._compact_mode is compact:
            return
        self._compact_mode = compact
        while self.c_grid.count():
            self.c_grid.takeAt(0)
        while self.a_grid.count():
            self.a_grid.takeAt(0)

        if compact:
            for r, (lbl, w) in enumerate([
                (self.lbl_type, self.type_combo),
                (self.lbl_scope, self.scope_combo),
                (self.lbl_dur, self.duration_combo),
            ]):
                self.c_grid.addWidget(lbl, r, 0)
                self.c_grid.addWidget(w, r, 1)
            cnt_box = QHBoxLayout()
            cnt_box.addWidget(self.drill_count_spin)
            cnt_box.addWidget(self.word_count_spin)
            self.c_grid.addWidget(self.lbl_count, 3, 0)
            self.c_grid.addLayout(cnt_box, 3, 1)

            for r, (lbl, w) in enumerate([
                (self.lbl_wlen, self.len_combo),
                (self.lbl_freq, self.freq_combo),
                (self.lbl_cat, self.cat_combo),
                (self.lbl_bot, self.bottom_ratio_spin),
                (self.lbl_tmode, self.tmode_combo),
            ]):
                self.a_grid.addWidget(lbl, r, 0)
                self.a_grid.addWidget(w, r, 1)
            self.a_grid.addWidget(self.chk_cap, 5, 0, 1, 2)
            self.a_grid.addWidget(self.chk_manual_space, 6, 0, 1, 2)
        else:
            self.c_grid.addWidget(self.lbl_type, 0, 0)
            self.c_grid.addWidget(self.type_combo, 0, 1)
            self.c_grid.addWidget(self.lbl_scope, 0, 2)
            self.c_grid.addWidget(self.scope_combo, 0, 3)
            self.c_grid.addWidget(self.lbl_dur, 1, 0)
            self.c_grid.addWidget(self.duration_combo, 1, 1)
            cnt_box = QHBoxLayout()
            cnt_box.addWidget(self.drill_count_spin)
            cnt_box.addWidget(self.word_count_spin)
            self.c_grid.addWidget(self.lbl_count, 1, 2)
            self.c_grid.addLayout(cnt_box, 1, 3)

            self.a_grid.addWidget(self.lbl_wlen, 0, 0)
            self.a_grid.addWidget(self.len_combo, 0, 1)
            self.a_grid.addWidget(self.lbl_freq, 0, 2)
            self.a_grid.addWidget(self.freq_combo, 0, 3)
            self.a_grid.addWidget(self.lbl_cat, 0, 4)
            self.a_grid.addWidget(self.cat_combo, 0, 5)
            self.a_grid.addWidget(self.lbl_bot, 1, 0)
            self.a_grid.addWidget(self.bottom_ratio_spin, 1, 1)
            self.a_grid.addWidget(self.lbl_tmode, 1, 2)
            self.a_grid.addWidget(self.tmode_combo, 1, 3)
            self.a_grid.addWidget(self.chk_cap, 1, 4, 1, 2)
            self.a_grid.addWidget(self.chk_manual_space, 2, 0, 1, 4)

    def resizeEvent(self, event: QResizeEvent) -> None:
        w = event.size().width()
        self._reflow_grids(compact=(w < 920))
        self.hdr_row.setDirection(QBoxLayout.TopToBottom if w < 720 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter) and not self.custom_text_edit.hasFocus():
            self._start_practice()
            return
        super().keyPressEvent(event)

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.hdr_lbl.setText(t("free_title"))
        self.lbl_preset.setText(t("preset_label"))
        self.btn_save_pre.setText(t("btn_save_preset"))
        self.btn_del_pre.setText(t("btn_del_preset"))

        self.lbl_type.setText(t("free_lbl_type"))
        self.lbl_scope.setText(t("free_lbl_scope"))
        self.lbl_dur.setText(t("free_lbl_duration"))
        self.lbl_count.setText(t("free_lbl_amount"))
        self.drill_count_spin.setSuffix(f" {t('unit_keystrokes')}")
        self.word_count_spin.setSuffix(f" {t('unit_words')}")

        for cb, items in [
            (self.type_combo, self._type_items),
            (self.scope_combo, self._scope_items),
            (self.duration_combo, self._dur_items),
            (self.len_combo, self._len_items),
            (self.freq_combo, self._freq_items),
            (self.cat_combo, self._cat_items),
            (self.tmode_combo, self._tmode_items),
        ]:
            cb.blockSignals(True)
            for idx, (k_i18n, _) in enumerate(items):
                cb.setItemText(idx, t(k_i18n))
            cb.blockSignals(False)
            refresh_combo_popup_width(cb)

        self.btn_toggle_adv.setText(t("adv_collapse") if self.btn_toggle_adv.isChecked() else t("adv_expand"))
        self.lbl_wlen.setText(t("lbl_word_len"))
        self.lbl_freq.setText(t("lbl_freq"))
        self.lbl_cat.setText(t("lbl_cat"))
        self.lbl_bot.setText(t("lbl_bottom_ratio"))
        self.lbl_tmode.setText(t("lbl_tmode"))
        self.chk_cap.setText(t("chk_cap_first"))
        self.chk_manual_space.setText(t("chk_manual_space"))

        self.lbl_custom_txt.setText(t("custom_txt_hint"))
        self.custom_text_edit.setPlaceholderText(t("custom_txt_placeholder"))
        self.btn_load_file.setText(t("btn_load_txt"))

        self.btn_alt_len.setText(t("alt_1_len"))
        self.btn_alt_freq.setText(t("alt_2_freq"))
        self.btn_alt_scope.setText(t("alt_3_scope"))
        self.btn_alt_combo.setText(t("alt_4_combo"))
        self.btn_start.setText(t("btn_start"))

        self._update_custom_keys_label()
        self._refresh_presets()

    def refresh(self) -> None:
        s = self.app_mgr.settings
        self.drill_count_spin.blockSignals(True)
        self.drill_count_spin.setValue(int(s.get("drill_char_count", 32)))
        self.drill_count_spin.blockSignals(False)
        self.word_count_spin.blockSignals(True)
        self.word_count_spin.setValue(int(s.get("lesson_word_count", 18)))
        self.word_count_spin.blockSignals(False)
        self.picker_kb.set_theme(s.get("theme", "light"))
        self.picker_kb.configure(physical_type=s.get("physical_keyboard", "ansi"))
        self.retranslate_ui()
        self._sync_field_visibility()

    def _toggle_advanced(self, checked: bool) -> None:
        self.adv_card.setVisible(checked)
        self.btn_toggle_adv.setText(self.app_mgr.i18n.t("adv_collapse" if checked else "adv_expand"))

    def _sync_field_visibility(self) -> None:
        ptype = self.type_combo.currentData()
        scope = self.scope_combo.currentData()
        is_custom_txt = ptype == "custom_text"
        is_sent = ptype in ("sentences_short", "sentences_long", "paragraphs")
        is_words = ptype == "words"

        self.scope_combo.setEnabled(not is_custom_txt and not is_sent)
        self.custom_kb_box.setVisible((not is_custom_txt and not is_sent) and scope == "custom")
        self.custom_txt_box.setVisible(is_custom_txt)

        is_drill = ptype in ("key_drill", "combo", "same_key_repeat") or scope in ("numbers_symbols", "altgr")
        self.drill_count_spin.setVisible(is_drill)
        self.word_count_spin.setVisible(not is_drill)
        self.drill_count_spin.setEnabled(not is_custom_txt and not is_sent)
        self.word_count_spin.setEnabled(is_words)
        self.len_combo.setEnabled(is_words)
        self.freq_combo.setEnabled(is_words)
        self.cat_combo.setEnabled(is_words)
        self.bottom_ratio_spin.setEnabled(is_words and scope == "bottom")
        self.insuff_card.setVisible(False)

    def _on_picker_key_clicked(self, _key_id: str, ch: str) -> None:
        c = tr_lower(ch) if ch.isalpha() else ch
        if c in self.custom_selected_chars:
            if len(self.custom_selected_chars) > 1:
                self.custom_selected_chars.remove(c)
        else:
            self.custom_selected_chars.add(c)
        self._update_custom_keys_label()

    def _update_custom_keys_label(self) -> None:
        ordered = ", ".join(sorted(self.custom_selected_chars))
        self.custom_keys_lbl.setText(self.app_mgr.i18n.t("custom_key_hint", keys=ordered))
        self.picker_kb.set_state(selected_custom_chars=set(self.custom_selected_chars))

    def _load_txt_file(self) -> None:
        t = self.app_mgr.i18n.t
        fp, _ = QFileDialog.getOpenFileName(self, t("btn_load_txt"), "", "Text Files (*.txt);;All Files (*)")
        if not fp:
            return
        try:
            text, used_enc = load_text_file_safely(Path(fp))
            self.custom_text_edit.setPlainText(text)
            QMessageBox.information(self, t("msg_info_title"), t("msg_txt_loaded", enc=used_enc))
        except Exception:
            QMessageBox.warning(self, t("msg_info_title"), t("msg_txt_err"))

    def _build_lesson(self) -> GeneratedLesson:
        ptype = self.type_combo.currentData()
        scope = self.scope_combo.currentData()
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        weights = self.app_mgr.settings.get("adaptive_weights")

        if ptype == "custom_text":
            txt = normalize_tr(self.custom_text_edit.toPlainText().strip())
            if not txt:
                return GeneratedLesson(ok=False, target_text="", insufficient_reason="custom_empty")
            txt_flat = " ".join(txt.split())
            return GeneratedLesson(
                ok=True,
                target_text=txt_flat,
                words=txt_flat.split(),
                active_chars=set(ALL_TR_Q_LETTERS) | {tr_upper(c) for c in ALL_TR_Q_LETTERS},
                is_key_drill=False,
            )

        if ptype in ("sentences_short", "sentences_long", "paragraphs"):
            lmap = {"sentences_short": "short", "sentences_long": "long", "paragraphs": "paragraph"}
            sents = self.app_mgr.repo.query_sentences(
                self.app_mgr.profile_id,
                length_type=lmap[ptype],
                filter_excluded_words=bool(self.app_mgr.settings.get("exclude_in_sentences", True)),
            )
            return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type=lmap[ptype])

        if ptype in ("key_drill", "combo", "same_key_repeat"):
            return self.app_mgr.lesson_gen.generate_key_drill(
                scope=scope,
                drill_style=ptype,
                custom_chars=self.custom_selected_chars,
                char_stats_map=cmap,
                adaptive_weights=weights,
                recent_error_chars=self.app_mgr.recent_error_chars,
                item_count=int(self.drill_count_spin.value()),
            )

        if scope in ("numbers_symbols", "altgr"):
            return self.app_mgr.lesson_gen.generate_key_drill(
                scope=scope, drill_style="key_drill", item_count=int(self.drill_count_spin.value())
            )

        pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
        freq_val = int(self.freq_combo.currentData() or 0)
        return self.app_mgr.lesson_gen.generate_word_lesson(
            words_pool=pool,
            scope=scope,
            length_filter=self.len_combo.currentData(),
            freq_limit=(freq_val if freq_val > 0 else None),
            category=self.cat_combo.currentData(),
            custom_chars=self.custom_selected_chars,
            bottom_min_ratio=float(self.bottom_ratio_spin.value()),
            char_stats_map=cmap,
            adaptive_weights=weights,
            recent_error_chars=self.app_mgr.recent_error_chars,
            word_count=int(self.word_count_spin.value()),
            capitalize_mode=self.chk_cap.isChecked(),
        )

    def _start_practice(self) -> None:
        t = self.app_mgr.i18n.t
        lesson = self._build_lesson()
        if not lesson.ok:
            if lesson.alternatives:
                self.insuff_lbl.setText(f"⚠ {t('insuff_banner_fmt', count=lesson.available_count)}")
                self.insuff_card.setVisible(True)
            else:
                QMessageBox.warning(self, t("msg_info_title"), t("msg_custom_empty"))
            return

        self.insuff_card.setVisible(False)
        dur = int(self.duration_combo.currentData() or 0)
        t_limit = dur if dur > 0 else None
        title = f"{t('free_title')} — {self.type_combo.currentText()} ({self.scope_combo.currentText()})"
        self.startGeneratedSession.emit(
            title,
            lesson,
            f"free:{self.type_combo.currentData()}:{self.scope_combo.currentData()}",
            self.tmode_combo.currentData(),
            t_limit,
        )

    def _refresh_presets(self) -> None:
        t = self.app_mgr.i18n.t
        presets = self.app_mgr.repo.list_presets(self.app_mgr.profile_id)
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItem(t("preset_placeholder"), None)
        for p in presets:
            self.preset_combo.addItem(p["name"], p["config"])
        self.preset_combo.blockSignals(False)
        refresh_combo_popup_width(self.preset_combo)

    def _save_preset(self) -> None:
        t = self.app_mgr.i18n.t
        name, ok = QInputDialog.getText(self, t("preset_prompt_title"), t("preset_prompt_label"))
        if not ok or not name.strip():
            return
        cfg = {
            "ptype": self.type_combo.currentData(),
            "scope": self.scope_combo.currentData(),
            "duration": self.duration_combo.currentData(),
            "length": self.len_combo.currentData(),
            "freq": self.freq_combo.currentData(),
            "cat": self.cat_combo.currentData(),
            "bottom_ratio": self.bottom_ratio_spin.value(),
            "tmode": self.tmode_combo.currentData(),
            "cap_first": self.chk_cap.isChecked(),
            "drill_count": int(self.drill_count_spin.value()),
            "word_count": int(self.word_count_spin.value()),
            "custom_chars": sorted(self.custom_selected_chars),
        }
        self.app_mgr.repo.save_preset(self.app_mgr.profile_id, name.strip(), cfg)
        self._refresh_presets()

    def _load_selected_preset(self) -> None:
        cfg: Optional[Dict[str, Any]] = self.preset_combo.currentData()
        if not cfg:
            return
        for combo, key in (
            (self.type_combo, "ptype"),
            (self.scope_combo, "scope"),
            (self.duration_combo, "duration"),
            (self.len_combo, "length"),
            (self.freq_combo, "freq"),
            (self.cat_combo, "cat"),
            (self.tmode_combo, "tmode"),
        ):
            idx = combo.findData(cfg.get(key))
            if idx >= 0:
                combo.setCurrentIndex(idx)
        if "bottom_ratio" in cfg:
            self.bottom_ratio_spin.setValue(float(cfg["bottom_ratio"]))
        if "cap_first" in cfg:
            self.chk_cap.setChecked(bool(cfg["cap_first"]))
        if "drill_count" in cfg:
            self.drill_count_spin.setValue(int(cfg["drill_count"]))
        if "word_count" in cfg:
            self.word_count_spin.setValue(int(cfg["word_count"]))
        if "custom_chars" in cfg and cfg["custom_chars"]:
            self.custom_selected_chars = set(cfg["custom_chars"])
            self._update_custom_keys_label()

    def _delete_preset(self) -> None:
        if self.preset_combo.currentIndex() <= 0:
            return
        t = self.app_mgr.i18n.t
        name = self.preset_combo.currentText()
        ans = QMessageBox.question(
            self, t("btn_del_preset"), t("preset_confirm_del_fmt", name=name),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            self.app_mgr.repo.delete_preset(self.app_mgr.profile_id, name)
            self._refresh_presets()


class TypingTestScreen(QWidget):
    """Fully localized, responsive 4. Standard Typing Certification Screen."""

    startCertification = Signal(str, object, int)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        self.hdr_lbl = QLabel()
        self.hdr_lbl.setWordWrap(True)
        self.hdr_lbl.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(self.hdr_lbl)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(18, 16, 18, 16)
        grid.setSpacing(12)

        self.lbl_dur = QLabel()
        self.dur_combo = make_adaptive_combo(self, 12)
        self._dur_items = [("act_cert_1m", 60), ("act_cert_3m", 180), ("act_cert_5m", 300)]
        for _, sec in self._dur_items:
            self.dur_combo.addItem("", sec)
        self.dur_combo.currentIndexChanged.connect(self._update_best_text)

        self.lbl_mat = QLabel()
        self.mat_combo = make_adaptive_combo(self, 18)
        self._mat_items = [("test_mat_para", "paragraphs"), ("test_mat_words", "words")]
        for _, c in self._mat_items:
            self.mat_combo.addItem("", c)

        self.best_lbl = QLabel()
        self.best_lbl.setWordWrap(True)
        self.best_lbl.setStyleSheet("font-weight: 600;")

        grid.addWidget(self.lbl_dur, 0, 0)
        grid.addWidget(self.dur_combo, 0, 1)
        grid.addWidget(self.lbl_mat, 1, 0)
        grid.addWidget(self.mat_combo, 1, 1)
        grid.addWidget(self.best_lbl, 2, 0, 1, 2)
        root.addWidget(card)

        self.btn_start = QPushButton()
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setMinimumHeight(42)
        self.btn_start.clicked.connect(self._launch)
        root.addWidget(self.btn_start)
        root.addStretch(1)

        outer.addWidget(wrap_in_scroll_area(content, self))
        self.retranslate_ui()
        self.refresh()

    def retranslate_ui(self) -> None:
        t = self.app_mgr.i18n.t
        self.hdr_lbl.setText(t("test_title"))
        self.lbl_dur.setText(t("test_lbl_dur"))
        self.lbl_mat.setText(t("test_lbl_mat"))
        for cb, items in ((self.dur_combo, self._dur_items), (self.mat_combo, self._mat_items)):
            cb.blockSignals(True)
            for idx, (k, _) in enumerate(items):
                cb.setItemText(idx, t(k))
            cb.blockSignals(False)
            refresh_combo_popup_width(cb)
        self.btn_start.setText(t("btn_start_test"))
        self._update_best_text()

    def _update_best_text(self) -> None:
        t = self.app_mgr.i18n.t
        sec = int(self.dur_combo.currentData() or 60)
        target_sub = f"cert_{sec}s"
        all_tests = [s for s in self.app_mgr.repo.list_sessions(self.app_mgr.profile_id, limit=500) if s["mode"] == "test"]
        dur_tests = [s for s in all_tests if s.get("sub_mode") == target_sub] or all_tests
        best_wpm = max((s["wpm"] for s in dur_tests), default=0.0)
        best_cpm = int(round(best_wpm * 5.0))
        best_acc = max((s["final_accuracy"] for s in dur_tests), default=0.0)
        self.best_lbl.setText(f"{t('test_best_fmt', wpm=f'{best_wpm:.1f}', acc=f'{best_acc:.2f}')}  ({t('metric_cpm_fmt', val=best_cpm)})")

    def refresh(self) -> None:
        self.retranslate_ui()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self._launch()
            return
        super().keyPressEvent(event)

    def _launch(self) -> None:
        sec = int(self.dur_combo.currentData() or 60)
        mat = self.mat_combo.currentData()
        if mat == "words":
            pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
            lesson = self.app_mgr.lesson_gen.generate_word_lesson(pool, scope="full", word_count=max(75, sec * 2))
        else:
            sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id, filter_excluded_words=True)
            para_cnt = max(4, (sec // 60) * 4)
            lesson = self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type="paragraph", count=para_cnt)
        if lesson.ok:
            self.startCertification.emit(f"{self.app_mgr.i18n.t('test_title')} ({self.dur_combo.currentText()})", lesson, sec)
