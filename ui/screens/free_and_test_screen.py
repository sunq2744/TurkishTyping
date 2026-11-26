"""Free Practice Screen (3 core controls + collapsible advanced + custom keys + TXT + 4 fallbacks) & Typing Test."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Set

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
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
    QVBoxLayout,
    QWidget,
)

from core.lesson_generator import GeneratedLesson, load_text_file_safely
from core.session_manager import AppSessionManager
from core.turkish_text import ALL_TR_Q_LETTERS, normalize_tr, tr_lower, tr_upper
from ui.widgets.keyboard_widget import KeyboardWidget


class FreePracticeScreen(QWidget):
    """
    Free Practice screen:
    - Simple upfront: Practice Type, Scope, Duration.
    - Collapsible Advanced Settings (hidden by default; hides irrelevant fields dynamically).
    - Interactive Virtual Keyboard key-click selection when 'custom' scope is selected.
    - Preset Save / Load / Delete + UTF-8 / Windows-1254 `.txt` file import.
    - Clear insufficient-word alert offering the 4 explicit alternatives without silently relaxing scope!
    """

    startGeneratedSession = Signal(str, object, str, str, object)  # (title, lesson, sub_mode, typing_mode, time_limit)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.custom_selected_chars: Set[str] = {"a", "s", "d", "f", "j", "k", "l", "ş", "i"}

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        hdr_row = QHBoxLayout()
        hdr = QLabel("자유 연습 — 원하는 조건을 자유롭게 조합하세요")
        hdr.setStyleSheet("font-size: 18px; font-weight: bold;")
        hdr_row.addWidget(hdr)
        hdr_row.addStretch(1)

        # Preset Bar
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(170)
        self.preset_combo.currentIndexChanged.connect(self._load_selected_preset)
        btn_save_pre = QPushButton("프리셋 저장")
        btn_save_pre.clicked.connect(self._save_preset)
        btn_del_pre = QPushButton("프리셋 삭제")
        btn_del_pre.clicked.connect(self._delete_preset)
        hdr_row.addWidget(QLabel("프리셋:"))
        hdr_row.addWidget(self.preset_combo)
        hdr_row.addWidget(btn_save_pre)
        hdr_row.addWidget(btn_del_pre)
        root.addLayout(hdr_row)

        # --- Core 3 Settings Card ---
        core_card = QFrame()
        core_card.setObjectName("Card")
        c_grid = QGridLayout(core_card)
        c_grid.setContentsMargins(16, 14, 16, 14)
        c_grid.setSpacing(12)

        self.type_combo = QComboBox()
        for label, code in [
            ("단어 연습 (실제 터키어 단어)", "words"),
            ("자리 연습 (개별 문자)", "single"),
            ("문자 조합 연습", "random"),
            ("짧은 문장 연습", "sentences_short"),
            ("긴 문장 연습", "sentences_long"),
            ("문단 연습", "paragraphs"),
            ("사용자 지정 텍스트 / TXT 파일 연습", "custom_text"),
        ]:
            self.type_combo.addItem(label, code)
        self.type_combo.currentIndexChanged.connect(self._sync_field_visibility)

        self.scope_combo = QComboBox()
        for label, code in [
            ("전체 키보드 혼합", "full"),
            ("ASDF 기본열 전용", "home"),
            ("QWER 윗열 전용", "top"),
            ("기본열 + 윗열 혼합", "home_top"),
            ("ZXCV 아랫열 집중 혼합 (비중 기준)", "bottom"),
            ("터키어 고유 문자 집중 (ç,ğ,ı,i,ö,ş,ü)", "turkish_special"),
            ("취약 자리 집중", "weak_focus"),
            ("숫자 및 기호", "numbers_symbols"),
            ("Shift 및 대문자", "shift_upper"),
            ("AltGr 조합 기호", "altgr"),
            ("왼손 전용", "left_hand"),
            ("오른손 전용", "right_hand"),
            ("왼손 검지 (R,T,F,G,V,B)", "finger:L_INDEX"),
            ("오른손 검지 (Y,U,H,J,N,M)", "finger:R_INDEX"),
            ("오른손 새끼손가락 (P,Ğ,Ü,Ş,İ)", "finger:R_PINKY"),
            ("사용자 지정 키 (아래 키보드 직접 클릭)", "custom"),
        ]:
            self.scope_combo.addItem(label, code)
        self.scope_combo.currentIndexChanged.connect(self._sync_field_visibility)

        self.duration_combo = QComboBox()
        for label, sec in [("무제한 (문제 완료 시 종료)", 0), ("1분", 60), ("3분", 180), ("5분", 300)]:
            self.duration_combo.addItem(label, sec)

        c_grid.addWidget(QLabel("1. 연습 종류"), 0, 0)
        c_grid.addWidget(self.type_combo, 0, 1)
        c_grid.addWidget(QLabel("2. 연습 범위"), 0, 2)
        c_grid.addWidget(self.scope_combo, 0, 3)
        c_grid.addWidget(QLabel("3. 연습 시간"), 0, 4)
        c_grid.addWidget(self.duration_combo, 0, 5)
        root.addWidget(core_card)

        # --- Collapsible Advanced Settings (Folded by default!) ---
        self.btn_toggle_adv = QPushButton("▸ 고급 설정 펼치기 (단어 길이 · 빈도 · 아랫열 최소 비중 · 판정 방식)")
        self.btn_toggle_adv.setCheckable(True)
        self.btn_toggle_adv.toggled.connect(self._toggle_advanced)
        root.addWidget(self.btn_toggle_adv)

        self.adv_card = QFrame()
        self.adv_card.setObjectName("Card")
        self.adv_card.setVisible(False)
        a_grid = QGridLayout(self.adv_card)
        a_grid.setContentsMargins(16, 12, 16, 12)
        a_grid.setSpacing(10)

        self.len_combo = QComboBox()
        for lbl, code in [("전체 길이 혼합", "mixed"), ("짧은 단어 (2~4글자)", "short"), ("중간 단어 (5~7글자)", "medium"), ("긴 단어 (8글자 이상)", "long")]:
            self.len_combo.addItem(lbl, code)

        self.freq_combo = QComboBox()
        for lbl, val in [("전체 단어", 0), ("상위 100개", 100), ("상위 500개", 500), ("상위 1,000개", 1000), ("상위 5,000개", 5000)]:
            self.freq_combo.addItem(lbl, val)

        self.cat_combo = QComboBox()
        for lbl, code in [
            ("전체 주제", "all"), ("일상생활", "daily"), ("음식", "food"), ("동물", "animal"),
            ("자연", "nature"), ("신체", "body"), ("색상", "color"), ("숫자", "number"),
            ("동사", "verb"), ("형용사", "adj"), ("기술·컴퓨터", "tech"),
        ]:
            self.cat_combo.addItem(lbl, code)

        self.bottom_ratio_spin = QDoubleSpinBox()
        self.bottom_ratio_spin.setRange(0.20, 1.00)
        self.bottom_ratio_spin.setSingleStep(0.05)
        self.bottom_ratio_spin.setValue(float(self.app_mgr.settings.get("bottom_row_min_ratio", 0.50)))

        self.tmode_combo = QComboBox()
        for lbl, code in [("자동 선택", "auto"), ("정확도 우선 (오타 시 정지)", "accuracy_first"), ("속도 우선 (진행 및 Backspace 교정)", "speed_first")]:
            self.tmode_combo.addItem(lbl, code)

        self.chk_cap = QCheckBox("첫 글자 대문자 변환 연습 (i→İ, ı→I)")

        a_grid.addWidget(QLabel("단어 길이:"), 0, 0)
        a_grid.addWidget(self.len_combo, 0, 1)
        a_grid.addWidget(QLabel("사용 빈도:"), 0, 2)
        a_grid.addWidget(self.freq_combo, 0, 3)
        a_grid.addWidget(QLabel("주제 분류:"), 0, 4)
        a_grid.addWidget(self.cat_combo, 0, 5)
        a_grid.addWidget(QLabel("아랫열 최소 비중:"), 1, 0)
        a_grid.addWidget(self.bottom_ratio_spin, 1, 1)
        a_grid.addWidget(QLabel("입력 판정 모드:"), 1, 2)
        a_grid.addWidget(self.tmode_combo, 1, 3)
        a_grid.addWidget(self.chk_cap, 1, 4, 1, 2)
        root.addWidget(self.adv_card)

        # --- Interactive Custom Key Selector ---
        self.custom_kb_box = QFrame()
        self.custom_kb_box.setObjectName("Card")
        ck_layout = QVBoxLayout(self.custom_kb_box)
        self.custom_keys_lbl = QLabel()
        self.picker_kb = KeyboardWidget(self.app_mgr.kb_engine, self)
        self.picker_kb.configure(color_mode="mono", dashboard_full_active=True)
        self.picker_kb.keyClicked.connect(self._on_picker_key_clicked)
        ck_layout.addWidget(self.custom_keys_lbl)
        ck_layout.addWidget(self.picker_kb)
        root.addWidget(self.custom_kb_box)

        # --- Custom Text / TXT Loader Box ---
        self.custom_txt_box = QFrame()
        self.custom_txt_box.setObjectName("Card")
        ct_layout = QVBoxLayout(self.custom_txt_box)
        ct_top = QHBoxLayout()
        ct_top.addWidget(QLabel("직접 연습할 터키어 문장을 붙여넣거나 로컬 TXT 파일(UTF-8 / Windows-1254)을 불러오세요:"))
        btn_load_file = QPushButton("TXT 파일 불러오기...")
        btn_load_file.clicked.connect(self._load_txt_file)
        ct_top.addStretch(1)
        ct_top.addWidget(btn_load_file)
        self.custom_text_edit = QPlainTextEdit()
        self.custom_text_edit.setPlaceholderText("여기에 터키어 텍스트를 입력하거나 붙여넣으세요 (외부 서버로 절대 전송되지 않습니다).")
        ct_layout.addLayout(ct_top)
        ct_layout.addWidget(self.custom_text_edit)
        root.addWidget(self.custom_txt_box)

        # --- Insufficient Words Banner with 4 Explicit Alternatives ---
        self.insuff_card = QFrame()
        self.insuff_card.setObjectName("Card")
        self.insuff_card.setVisible(False)
        in_layout = QVBoxLayout(self.insuff_card)
        self.insuff_lbl = QLabel()
        self.insuff_lbl.setStyleSheet("color: #DC2626; font-weight: bold;")
        alt_row = QHBoxLayout()
        btn_alt_len = QPushButton("대안 1: 단어 길이 혼합으로 확장")
        btn_alt_len.clicked.connect(lambda: (self.len_combo.setCurrentIndex(0), self._start_practice()))
        btn_alt_freq = QPushButton("대안 2: 빈도 제한 전체로 완화")
        btn_alt_freq.clicked.connect(lambda: (self.freq_combo.setCurrentIndex(0), self._start_practice()))
        btn_alt_scope = QPushButton("대안 3: 전체 키보드 범위로 확장")
        btn_alt_scope.clicked.connect(lambda: (self.scope_combo.setCurrentIndex(0), self._start_practice()))
        btn_alt_combo = QPushButton("대안 4: 해당 키 문자 조합 연습으로 전환")
        btn_alt_combo.clicked.connect(lambda: (self.type_combo.setCurrentIndex(2), self._start_practice()))
        for b in (btn_alt_len, btn_alt_freq, btn_alt_scope, btn_alt_combo):
            alt_row.addWidget(b)
        in_layout.addWidget(self.insuff_lbl)
        in_layout.addLayout(alt_row)
        root.addWidget(self.insuff_card)

        root.addStretch(1)
        self.btn_start = QPushButton("자유 연습 시작하기")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setMinimumHeight(44)
        self.btn_start.clicked.connect(self._start_practice)
        root.addWidget(self.btn_start)

        self.refresh()

    def refresh(self) -> None:
        self.picker_kb.set_theme(self.app_mgr.settings.get("theme", "light"))
        self.picker_kb.configure(physical_type=self.app_mgr.settings.get("physical_keyboard", "ansi"))
        self._update_custom_keys_label()
        self._refresh_presets()
        self._sync_field_visibility()

    def _toggle_advanced(self, checked: bool) -> None:
        self.adv_card.setVisible(checked)
        self.btn_toggle_adv.setText(
            "▾ 고급 설정 접기" if checked else "▸ 고급 설정 펼치기 (단어 길이 · 빈도 · 아랫열 최소 비중 · 판정 방식)"
        )

    def _sync_field_visibility(self) -> None:
        ptype = self.type_combo.currentData()
        scope = self.scope_combo.currentData()
        is_custom_txt = ptype == "custom_text"
        is_sent = ptype in ("sentences_short", "sentences_long", "paragraphs")
        is_words = ptype == "words"

        self.scope_combo.setEnabled(not is_custom_txt and not is_sent)
        self.custom_kb_box.setVisible((not is_custom_txt and not is_sent) and scope == "custom")
        self.custom_txt_box.setVisible(is_custom_txt)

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
        self.custom_keys_lbl.setText(f"키보드를 클릭해 포함할 키를 선택/해제하세요 — 현재 선택된 키: [{ordered}]")
        self.picker_kb.set_state(selected_custom_chars=set(self.custom_selected_chars))

    def _load_txt_file(self) -> None:
        fp, _ = QFileDialog.getOpenFileName(self, "터키어 텍스트 파일 선택", "", "Text Files (*.txt);;All Files (*)")
        if not fp:
            return
        try:
            text, used_enc = load_text_file_safely(Path(fp))
            self.custom_text_edit.setPlainText(text)
            QMessageBox.information(self, "파일 불러오기 완료", f"성공적으로 불러왔습니다 (감지된 인코딩: {used_enc}).")
        except Exception as e:
            QMessageBox.warning(self, "인코딩 / 파일 오류", str(e))

    def _build_lesson(self) -> GeneratedLesson:
        ptype = self.type_combo.currentData()
        scope = self.scope_combo.currentData()
        cmap = self.app_mgr.repo.get_char_stats_map(self.app_mgr.profile_id)
        weights = self.app_mgr.settings.get("adaptive_weights")

        if ptype == "custom_text":
            txt = normalize_tr(self.custom_text_edit.toPlainText().strip())
            if not txt:
                return GeneratedLesson(ok=False, target_text="", insufficient_reason="연습할 사용자 텍스트를 먼저 입력하거나 TXT 파일을 불러와 주세요.")
            txt_flat = " ".join(txt.split())
            return GeneratedLesson(
                ok=True,
                target_text=txt_flat,
                words=txt_flat.split(),
                active_chars=set(ALL_TR_Q_LETTERS) | {tr_upper(c) for c in ALL_TR_Q_LETTERS},
            )

        if ptype in ("sentences_short", "sentences_long", "paragraphs"):
            lmap = {"sentences_short": "short", "sentences_long": "long", "paragraphs": "paragraph"}
            sents = self.app_mgr.repo.query_sentences(
                self.app_mgr.profile_id,
                length_type=lmap[ptype],
                filter_excluded_words=bool(self.app_mgr.settings.get("exclude_in_sentences", True)),
            )
            return self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type=lmap[ptype])

        if ptype in ("single", "random"):
            return self.app_mgr.lesson_gen.generate_key_drill(
                scope=scope,
                drill_style=ptype,
                custom_chars=self.custom_selected_chars,
                char_stats_map=cmap,
                adaptive_weights=weights,
                recent_error_chars=self.app_mgr.recent_error_chars,
            )

        # Real Turkish Words mode
        if scope in ("numbers_symbols", "altgr"):
            return self.app_mgr.lesson_gen.generate_key_drill(scope=scope, drill_style="random")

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
            capitalize_mode=self.chk_cap.isChecked(),
        )

    def _start_practice(self) -> None:
        lesson = self._build_lesson()
        if not lesson.ok:
            if lesson.alternatives:
                self.insuff_lbl.setText(
                    f"⚠ {lesson.insufficient_reason} (현재 확보된 단어: {lesson.available_count}개) — "
                    "임의로 다른 키 단어나 무작위 문자열을 출제하지 않습니다. 아래 대안을 선택하세요:"
                )
                self.insuff_card.setVisible(True)
            else:
                QMessageBox.warning(self, "출제 안내", lesson.insufficient_reason)
            return

        self.insuff_card.setVisible(False)
        dur = int(self.duration_combo.currentData() or 0)
        t_limit = dur if dur > 0 else None
        title = f"자유 연습 — {self.type_combo.currentText()} ({self.scope_combo.currentText()})"
        self.startGeneratedSession.emit(
            title,
            lesson,
            f"free:{self.type_combo.currentData()}:{self.scope_combo.currentData()}",
            self.tmode_combo.currentData(),
            t_limit,
        )

    def _refresh_presets(self) -> None:
        presets = self.app_mgr.repo.list_presets(self.app_mgr.profile_id)
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItem("프리셋 선택...", None)
        for p in presets:
            self.preset_combo.addItem(p["name"], p["config"])
        self.preset_combo.blockSignals(False)

    def _save_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "프리셋 저장", "프리셋 이름을 입력하세요:")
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
        if "custom_chars" in cfg and cfg["custom_chars"]:
            self.custom_selected_chars = set(cfg["custom_chars"])
            self._update_custom_keys_label()

    def _delete_preset(self) -> None:
        if self.preset_combo.currentIndex() <= 0:
            return
        name = self.preset_combo.currentText()
        self.app_mgr.repo.delete_preset(self.app_mgr.profile_id, name)
        self._refresh_presets()


class TypingTestScreen(QWidget):
    """Dedicated 4. Typing Certification Screen (1m / 3m / 5m standardized tests)."""

    startCertification = Signal(str, object, int)  # (title, lesson, duration_sec)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        hdr = QLabel("타자 검정 — 표준 5문자 기준 WPM 및 정확도 공식 측정")
        hdr.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(hdr)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(20, 18, 20, 18)
        grid.setSpacing(12)

        self.dur_combo = QComboBox()
        for lbl, sec in [("1분 표준 검정", 60), ("3분 집중 검정", 180), ("5분 종합 검정", 300)]:
            self.dur_combo.addItem(lbl, sec)

        self.mat_combo = QComboBox()
        self.mat_combo.addItem("실전 문장 및 문단 검정 (대소문자·문장부호 포함)", "paragraphs")
        self.mat_combo.addItem("고빈도 실제 터키어 단어 연속 검정", "words")

        self.best_lbl = QLabel()
        self.best_lbl.setStyleSheet("font-weight: 600;")

        grid.addWidget(QLabel("검정 시간:"), 0, 0)
        grid.addWidget(self.dur_combo, 0, 1)
        grid.addWidget(QLabel("검정 유형:"), 1, 0)
        grid.addWidget(self.mat_combo, 1, 1)
        grid.addWidget(self.best_lbl, 2, 0, 1, 2)
        root.addWidget(card)

        btn = QPushButton("타자 검정 시작하기")
        btn.setObjectName("PrimaryBtn")
        btn.setMinimumHeight(44)
        btn.clicked.connect(self._launch)
        root.addWidget(btn)
        root.addStretch(1)
        self.refresh()

    def refresh(self) -> None:
        sessions = [s for s in self.app_mgr.repo.list_sessions(self.app_mgr.profile_id, limit=500) if s["mode"] == "test"]
        best_wpm = max((s["wpm"] for s in sessions), default=0.0)
        best_acc = max((s["final_accuracy"] for s in sessions), default=0.0)
        self.best_lbl.setText(f"역대 타자 검정 최고 기록:  {best_wpm:.1f} WPM  (최고 정확도 {best_acc:.1f}%)")

    def _launch(self) -> None:
        sec = int(self.dur_combo.currentData() or 60)
        mat = self.mat_combo.currentData()
        if mat == "words":
            pool = self.app_mgr.repo.query_words_pool(self.app_mgr.profile_id)
            lesson = self.app_mgr.lesson_gen.generate_word_lesson(pool, scope="full", word_count=max(60, sec * 2))
        else:
            sents = self.app_mgr.repo.query_sentences(self.app_mgr.profile_id, filter_excluded_words=True)
            lesson = self.app_mgr.lesson_gen.generate_sentence_lesson(sents, length_type="paragraph", count=3)
            # Repeat paragraphs if needed for 3m/5m endurance
            if lesson.ok and sec >= 180:
                lesson.target_text = " ".join([lesson.target_text] * (sec // 60))
                lesson.words = lesson.target_text.split()
        if lesson.ok:
            self.startCertification.emit(f"타자 검정 ({self.dur_combo.currentText()})", lesson, sec)
