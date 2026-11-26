"""Personal Wordbook (Favorites, Mistakes, Custom Words, Excluded Words Manager, CSV) & Settings Screen."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Set

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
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
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.i18n import SUPPORTED_LANGUAGES
from core.session_manager import AppSessionManager


class WordbookScreen(QWidget):
    """
    Personal Wordbook & Excluded Words Management (strictly for typing practice, zero vocab quizzes):
    - Favorites list & Favorites-only practice
    - Recent & Frequently Mistaken words + Mistake-focused practice
    - Add custom word + EN/KO meaning with automatic duplicate detection
    - Profile-specific Excluded Words manager (search, add, restore; overrides favorites on conflict)
    - UTF-8 / Windows-1254 CSV Import & Export
    """

    startWordSetPractice = Signal(str, object)  # (title, Set[str])

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(10)

        top = QHBoxLayout()
        hdr = QLabel("개인 단어장 및 제외 단어 관리")
        hdr.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.dataset_info_lbl = QLabel()
        btn_imp = QPushButton("CSV 단어장 가져오기")
        btn_imp.clicked.connect(self._import_csv)
        btn_exp = QPushButton("CSV 단어장 내보내기")
        btn_exp.clicked.connect(self._export_csv)
        top.addWidget(hdr)
        top.addSpacing(12)
        top.addWidget(self.dataset_info_lbl)
        top.addStretch(1)
        top.addWidget(btn_imp)
        top.addWidget(btn_exp)
        root.addLayout(top)

        self.tabs = QTabWidget()

        # Tab 1: Favorites & Mistake Words
        tab_prac = QWidget()
        tp_l = QHBoxLayout(tab_prac)

        fav_box = QVBoxLayout()
        fav_box.addWidget(QLabel("★ 즐겨찾기 단어 (제외 설정된 단어는 자동 배제됨)"))
        self.fav_list = QListWidget()
        btn_prac_fav = QPushButton("즐겨찾기 단어만 타자 연습")
        btn_prac_fav.setObjectName("PrimaryBtn")
        btn_prac_fav.clicked.connect(self._practice_favorites)
        btn_unfav = QPushButton("선택 단어 즐겨찾기 해제")
        btn_unfav.clicked.connect(self._remove_selected_fav)
        fav_box.addWidget(self.fav_list, 1)
        fav_box.addWidget(btn_prac_fav)
        fav_box.addWidget(btn_unfav)

        err_box = QVBoxLayout()
        err_box.addWidget(QLabel("오타가 많았던 단어 / 최근 연습 단어"))
        self.err_list = QListWidget()
        btn_prac_err = QPushButton("자주 틀리는 단어 집중 연습")
        btn_prac_err.setObjectName("PrimaryBtn")
        btn_prac_err.clicked.connect(self._practice_mistakes)
        btn_excl_from_err = QPushButton("선택 단어 출제 제외로 이동")
        btn_excl_from_err.clicked.connect(self._exclude_from_err_list)
        err_box.addWidget(self.err_list, 1)
        err_box.addWidget(btn_prac_err)
        err_box.addWidget(btn_excl_from_err)

        tp_l.addLayout(fav_box, 1)
        tp_l.addLayout(err_box, 1)
        self.tabs.addTab(tab_prac, "즐겨찾기 · 오타 단어 연습")

        # Tab 2: Custom Words
        tab_custom = QWidget()
        tc_l = QVBoxLayout(tab_custom)
        add_row = QHBoxLayout()
        self.in_word = QLineEdit()
        self.in_word.setPlaceholderText("터키어 단어 (예: merhaba)")
        self.in_en = QLineEdit()
        self.in_en.setPlaceholderText("영어 뜻 (선택)")
        self.in_ko = QLineEdit()
        self.in_ko.setPlaceholderText("한국어 뜻 (선택)")
        btn_add_custom = QPushButton("사용자 단어 추가")
        btn_add_custom.setObjectName("PrimaryBtn")
        btn_add_custom.clicked.connect(self._add_custom_word)
        add_row.addWidget(self.in_word)
        add_row.addWidget(self.in_en)
        add_row.addWidget(self.in_ko)
        add_row.addWidget(btn_add_custom)
        self.custom_list = QListWidget()
        tc_l.addLayout(add_row)
        tc_l.addWidget(self.custom_list, 1)
        self.tabs.addTab(tab_custom, "사용자 지정 단어 추가")

        # Tab 3: Excluded Words Manager (v1.1 Core Requirement)
        tab_excl = QWidget()
        te_l = QVBoxLayout(tab_excl)
        te_desc = QLabel(
            "제외 등록된 단어는 원본 사전 DB를 삭제하지 않고 현재 프로필의 추천 학습, 자유 연습, 단어장, 5종 게임 자동 출제에서 공통 제외됩니다."
        )
        te_desc.setWordWrap(True)

        ex_row = QHBoxLayout()
        self.excl_search_edit = QLineEdit()
        self.excl_search_edit.setPlaceholderText("제외 단어 검색...")
        self.excl_search_edit.textChanged.connect(self._refresh_excluded_list)
        self.excl_add_edit = QLineEdit()
        self.excl_add_edit.setPlaceholderText("직접 제외할 터키어 단어 입력")
        btn_add_excl = QPushButton("제외 단어 등록")
        btn_add_excl.clicked.connect(self._manual_add_excluded)
        btn_rem_excl = QPushButton("선택 단어 제외 해제")
        btn_rem_excl.setObjectName("PrimaryBtn")
        btn_rem_excl.clicked.connect(self._remove_excluded)
        ex_row.addWidget(self.excl_search_edit)
        ex_row.addWidget(self.excl_add_edit)
        ex_row.addWidget(btn_add_excl)
        ex_row.addWidget(btn_rem_excl)

        self.chk_excl_sent = QCheckBox("문장 연습에서도 제외 단어가 포함된 사전 등록 문장을 출제하지 않기")
        self.chk_excl_sent.setChecked(bool(self.app_mgr.settings.get("exclude_in_sentences", True)))
        self.chk_excl_sent.toggled.connect(lambda v: self.app_mgr.update_settings({"exclude_in_sentences": v}))

        self.excl_list = QListWidget()
        te_l.addWidget(te_desc)
        te_l.addLayout(ex_row)
        te_l.addWidget(self.chk_excl_sent)
        te_l.addWidget(self.excl_list, 1)
        self.tabs.addTab(tab_excl, "제외 단어 관리")

        root.addWidget(self.tabs, 1)
        self.refresh()

    def refresh(self) -> None:
        counts = self.app_mgr.repo.get_dataset_counts()
        self.dataset_info_lbl.setText(
            f"(수록 사전: 총 {counts['total_words']:,}단어 · 영어뜻 {counts['verified_en_words']:,} · "
            f"한국어뜻 {counts['verified_ko_words']:,} · 문장/문단 {counts['total_sentences']:,}건)"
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
                f"{st['word']}   —  연습 {st['attempts']}회 / 오타 {st['error_count']}회  (최근: {st['last_practiced_at'][:10]})"
            )
            it.setData(Qt.UserRole, st["word"])
            self.err_list.addItem(it)

        self.custom_list.clear()
        for uw in self.app_mgr.repo.list_user_words(self.app_mgr.profile_id):
            self.custom_list.addItem(f"{uw['word']}  —  EN: {uw['meaning_en'] or '-'}  /  KO: {uw['meaning_ko'] or '-'}")

        self._refresh_excluded_list()

    def _refresh_excluded_list(self) -> None:
        self.excl_list.clear()
        q = self.excl_search_edit.text()
        for ex in self.app_mgr.repo.list_excluded_words(self.app_mgr.profile_id, search_query=q):
            it = QListWidgetItem(f"{ex['word']}   (등록일: {ex['excluded_at'][:16]})")
            it.setData(Qt.UserRole, ex["word"])
            self.excl_list.addItem(it)

    def _practice_favorites(self) -> None:
        favs = set(self.app_mgr.repo.list_favorite_words(self.app_mgr.profile_id, respect_exclusions=True))
        if not favs:
            QMessageBox.information(self, "안내", "출제 가능한 즐겨찾기 단어가 없습니다.")
            return
        self.startWordSetPractice.emit("즐겨찾기 단어 집중 연습", favs)

    def _practice_mistakes(self) -> None:
        stats = [
            s["word"] for s in self.app_mgr.repo.list_word_stats(self.app_mgr.profile_id, order_by="errors", limit=30)
            if s["error_count"] > 0 and not s["is_excluded"]
        ]
        if not stats:
            QMessageBox.information(self, "안내", "아직 오타가 기록된 단어가 없습니다.")
            return
        self.startWordSetPractice.emit("자주 틀리는 단어 집중 연습", set(stats))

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
        w = self.in_word.text().strip()
        ok, code = self.app_mgr.repo.add_user_word(
            self.app_mgr.profile_id, w, self.in_en.text(), self.in_ko.text()
        )
        if not ok:
            msg = "이미 사전 또는 사용자 단어장에 존재하는 중복 단어입니다." if code == "duplicate" else "단어를 입력해 주세요."
            QMessageBox.warning(self, "중복 / 입력 확인", msg)
            return
        self.in_word.clear()
        self.in_en.clear()
        self.in_ko.clear()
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
        fp, _ = QFileDialog.getSaveFileName(self, "단어장 CSV 내보내기", "turkish_wordbook.csv", "CSV Files (*.csv)")
        if fp:
            cnt = self.app_mgr.repo.export_wordbook_csv(self.app_mgr.profile_id, Path(fp))
            QMessageBox.information(self, "내보내기 완료", f"총 {cnt}개 단어 기록을 UTF-8 CSV로 저장했습니다.")

    def _import_csv(self) -> None:
        fp, _ = QFileDialog.getOpenFileName(self, "단어장 CSV 가져오기", "", "CSV Files (*.csv)")
        if fp:
            try:
                added, skipped = self.app_mgr.repo.import_wordbook_csv(self.app_mgr.profile_id, Path(fp))
                self.refresh()
                QMessageBox.information(self, "가져오기 완료", f"새 단어 {added}개 추가 완료 (중복 건너뜀: {skipped}개).")
            except Exception as e:
                QMessageBox.warning(self, "CSV 오류", str(e))


class SettingsScreen(QWidget):
    """Comprehensive Preferences, Multi-Profile Manager, Sound Themes, Backup/Restore & CSV Export."""

    settingsUpdated = Signal()
    profileSwitched = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(12)

        hdr = QLabel("환경 설정 · 사용자 프로필 · 백업 관리")
        hdr.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(hdr)

        # Card 1: Language, Theme, Keyboard & Display
        c1 = QFrame()
        c1.setObjectName("Card")
        g1 = QGridLayout(c1)
        g1.setContentsMargins(16, 12, 16, 12)
        g1.setSpacing(10)

        self.lang_combo = QComboBox()
        for code, lbl in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(f"{lbl} ({code})", code)
        self.lang_combo.currentIndexChanged.connect(self._apply_changes)

        self.theme_combo = QComboBox()
        for lbl, code in [("라이트 테마 (미니멀)", "light"), ("다크 테마 (눈부심 방지)", "dark"), ("친근한 학습 테마 (둥근 스타일)", "friendly")]:
            self.theme_combo.addItem(lbl, code)
        self.theme_combo.currentIndexChanged.connect(self._apply_changes)

        self.phys_combo = QComboBox()
        self.phys_combo.addItem("ANSI 104키 (일반 한국/미국 키보드 — < > | 대체키 자동 지원)", "ansi")
        self.phys_combo.addItem("ISO 105키 (터키/유럽 표준 물리 키보드)", "iso")
        self.phys_combo.currentIndexChanged.connect(self._apply_changes)

        self.imode_combo = QComboBox()
        self.imode_combo.addItem("앱 내부 터키어 Q 자동 변환 (OS 영문 상태 유지 — 권장)", "internal_tr_q")
        self.imode_combo.addItem("운영체제(OS) 터키어 Q 입력기 직접 사용", "os_native")
        self.imode_combo.currentIndexChanged.connect(self._apply_changes)

        self.kb_color_combo = QComboBox()
        for lbl, code in [
            ("숙련도 색상 모드 (기본)", "mastery"),
            ("손가락별 색상 안내 모드", "finger"),
            ("현재 연습 범위 강조 모드", "scope"),
            ("단색 모드", "mono"),
            ("가상 키보드 숨김", "hidden"),
        ]:
            self.kb_color_combo.addItem(lbl, code)
        self.kb_color_combo.currentIndexChanged.connect(self._apply_changes)

        self.mpos_combo = QComboBox()
        for lbl, code in [
            ("단어 옆에 뜻 표시", "beside"),
            ("단어 아래에 뜻 표시", "below"),
            ("현재 입력 중인 단어만 뜻 표시", "current_only"),
            ("입력 완료 후 뜻 표시", "after_done"),
            ("마우스 오버 시 툴팁 표시", "hover"),
            ("뜻 표시 안 함", "off"),
        ]:
            self.mpos_combo.addItem(lbl, code)
        self.mpos_combo.currentIndexChanged.connect(self._apply_changes)

        self.sent_trans_combo = QComboBox()
        for lbl, code in [("문장 번역 숨김 (기본)", "off"), ("영어 번역 표시", "en"), ("한국어 번역 표시", "ko"), ("영어+한국어 동시 표시", "en_ko")]:
            self.sent_trans_combo.addItem(lbl, code)
        self.sent_trans_combo.currentIndexChanged.connect(self._apply_changes)

        self.font_spin = QSpinBox()
        self.font_spin.setRange(16, 36)
        self.font_spin.valueChanged.connect(self._apply_changes)

        g1.addWidget(QLabel("인터페이스 언어 (14종):"), 0, 0)
        g1.addWidget(self.lang_combo, 0, 1)
        g1.addWidget(QLabel("디자인 테마:"), 0, 2)
        g1.addWidget(self.theme_combo, 0, 3)
        g1.addWidget(QLabel("물리 키보드 배열:"), 1, 0)
        g1.addWidget(self.phys_combo, 1, 1)
        g1.addWidget(QLabel("터키어 입력 처리:"), 1, 2)
        g1.addWidget(self.imode_combo, 1, 3)
        g1.addWidget(QLabel("키보드 표시 모드:"), 2, 0)
        g1.addWidget(self.kb_color_combo, 2, 1)
        g1.addWidget(QLabel("단어 뜻 위치:"), 2, 2)
        g1.addWidget(self.mpos_combo, 2, 3)
        g1.addWidget(QLabel("문장 번역 표시:"), 3, 0)
        g1.addWidget(self.sent_trans_combo, 3, 1)
        g1.addWidget(QLabel("타자 글꼴 크기:"), 3, 2)
        g1.addWidget(self.font_spin, 3, 3)
        root.addWidget(c1)

        # Card 2: Adaptive Learning, Daily Goal & Sound
        c2 = QFrame()
        c2.setObjectName("Card")
        g2 = QGridLayout(c2)
        g2.setContentsMargins(16, 12, 16, 12)
        g2.setSpacing(10)

        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(5, 120)
        self.goal_spin.setSuffix(" 분")
        self.goal_spin.valueChanged.connect(self._on_goal_changed)

        self.weak_ratio_spin = QSpinBox()
        self.weak_ratio_spin.setRange(20, 85)
        self.weak_ratio_spin.setSuffix(" %")
        self.weak_ratio_spin.valueChanged.connect(self._apply_changes)

        self.key_snd_combo = QComboBox()
        for lbl, code in [("무음 (기본 비활성)", "silent"), ("기계식 키보드", "mechanical"), ("클래식 타자기", "typewriter"), ("부드러운 전자음", "electronic")]:
            self.key_snd_combo.addItem(lbl, code)
        self.key_snd_combo.currentIndexChanged.connect(self._apply_changes)

        self.chk_sfx = QCheckBox("정답 · 오타 · 게임 · 최고기록 효과음 활성화")
        self.chk_sfx.toggled.connect(self._apply_changes)

        g2.addWidget(QLabel("일일 연습 목표:"), 0, 0)
        g2.addWidget(self.goal_spin, 0, 1)
        g2.addWidget(QLabel("취약 문자 우선 출제 비중:"), 0, 2)
        g2.addWidget(self.weak_ratio_spin, 0, 3)
        g2.addWidget(QLabel("타건음 테마:"), 1, 0)
        g2.addWidget(self.key_snd_combo, 1, 1)
        g2.addWidget(self.chk_sfx, 1, 2, 1, 2)
        root.addWidget(c2)

        # Card 3: Multi-User Profiles & Backup / CSV Export
        c3 = QFrame()
        c3.setObjectName("Card")
        g3 = QHBoxLayout(c3)
        g3.setContentsMargins(16, 12, 16, 12)

        self.prof_combo = QComboBox()
        self.prof_combo.currentIndexChanged.connect(self._on_profile_selected)
        btn_new_prof = QPushButton("새 사용자 프로필 추가")
        btn_new_prof.clicked.connect(self._create_profile)
        btn_backup = QPushButton("데이터 백업 저장")
        btn_backup.clicked.connect(self._backup_db)
        btn_restore = QPushButton("백업 복원")
        btn_restore.clicked.connect(self._restore_db)
        btn_csv = QPushButton("숙련도 통계 CSV 내보내기")
        btn_csv.clicked.connect(self._export_stats_csv)

        g3.addWidget(QLabel("현재 프로필:"))
        g3.addWidget(self.prof_combo, 1)
        g3.addWidget(btn_new_prof)
        g3.addWidget(btn_backup)
        g3.addWidget(btn_restore)
        g3.addWidget(btn_csv)
        root.addWidget(c3)
        root.addStretch(1)

        self._loading = False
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
            (self.key_snd_combo, s.get("key_sound_theme", "silent")),
        ]:
            idx = combo.findData(val)
            if idx >= 0:
                combo.setCurrentIndex(idx)

        self.font_spin.setValue(int(s.get("font_size", 22)))
        self.goal_spin.setValue(int(self.app_mgr.active_profile.get("daily_goal_minutes", 15)))
        w_cfg = s.get("adaptive_weights", {"weak": 60, "normal": 30, "strong": 10})
        self.weak_ratio_spin.setValue(int(w_cfg.get("weak", 60)))
        self.chk_sfx.setChecked(bool(s.get("sfx_error", True)))

        self.prof_combo.blockSignals(True)
        self.prof_combo.clear()
        for p in self.app_mgr.repo.list_profiles():
            self.prof_combo.addItem(f"{p['name']} ({p['current_stage']}단계)", p["id"])
            if p["id"] == self.app_mgr.profile_id:
                self.prof_combo.setCurrentIndex(self.prof_combo.count() - 1)
        self.prof_combo.blockSignals(False)
        self._loading = False

    def _apply_changes(self) -> None:
        if self._loading:
            return
        weak_v = int(self.weak_ratio_spin.value())
        rem = max(0, 100 - weak_v)
        sfx_on = self.chk_sfx.isChecked()
        self.app_mgr.update_settings({
            "ui_language": self.lang_combo.currentData(),
            "theme": self.theme_combo.currentData(),
            "physical_keyboard": self.phys_combo.currentData(),
            "input_mode": self.imode_combo.currentData(),
            "keyboard_color_mode": self.kb_color_combo.currentData(),
            "meaning_position": self.mpos_combo.currentData(),
            "sentence_translation": self.sent_trans_combo.currentData(),
            "font_size": int(self.font_spin.value()),
            "adaptive_weights": {"weak": weak_v, "normal": int(rem * 0.75), "strong": rem - int(rem * 0.75)},
            "key_sound_theme": self.key_snd_combo.currentData(),
            "sfx_correct": sfx_on,
            "sfx_error": sfx_on,
            "sfx_game": sfx_on,
            "sfx_record": sfx_on,
        })
        self.settingsUpdated.emit()

    def _on_goal_changed(self, val: int) -> None:
        if self._loading:
            return
        self.app_mgr.repo.update_profile_progress(self.app_mgr.profile_id, daily_goal_minutes=val)
        self.app_mgr.reload_profile()
        self.settingsUpdated.emit()

    def _on_profile_selected(self) -> None:
        if self._loading:
            return
        pid = self.prof_combo.currentData()
        if pid and int(pid) != self.app_mgr.profile_id:
            self.app_mgr.switch_profile(int(pid))
            self.refresh()
            self.profileSwitched.emit()

    def _create_profile(self) -> None:
        name, ok = QInputDialog.getText(self, "새 프로필 추가", "새 사용자 프로필 이름:")
        if ok and name.strip():
            try:
                p = self.app_mgr.repo.create_profile(name.strip())
                self.app_mgr.switch_profile(int(p["id"]))
                self.refresh()
                self.profileSwitched.emit()
            except Exception as e:
                QMessageBox.warning(self, "프로필 생성 실패", f"이미 존재하는 이름이거나 생성할 수 없습니다: {e}")

    def _backup_db(self) -> None:
        fp, _ = QFileDialog.getSaveFileName(self, "데이터베이스 백업 저장", "turkish_typing_backup.db", "SQLite DB (*.db)")
        if fp:
            out = self.app_mgr.db.create_backup(Path(fp), prefix="manual")
            QMessageBox.information(self, "백업 완료", f"백업 파일이 저장되었습니다:\n{out}")

    def _restore_db(self) -> None:
        fp, _ = QFileDialog.getOpenFileName(self, "백업 파일 선택", "", "SQLite DB (*.db)")
        if fp:
            try:
                self.app_mgr.db.restore_backup(Path(fp))
                self.app_mgr.active_profile = self.app_mgr.repo.ensure_default_profile()
                self.refresh()
                self.profileSwitched.emit()
                QMessageBox.information(self, "복원 완료", "백업 데이터를 안전하게 복원했습니다.")
            except Exception as e:
                QMessageBox.warning(self, "복원 실패", str(e))

    def _export_stats_csv(self) -> None:
        fp, _ = QFileDialog.getSaveFileName(self, "숙련도 통계 CSV 내보내기", "turkish_mastery_stats.csv", "CSV Files (*.csv)")
        if fp:
            n = self.app_mgr.repo.export_statistics_csv(self.app_mgr.profile_id, Path(fp))
            QMessageBox.information(self, "내보내기 완료", f"문자별 숙련도 {n}개 항목을 UTF-8 CSV로 저장했습니다.")
