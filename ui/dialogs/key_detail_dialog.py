"""Onboarding wizard dialog & Individual Key Detailed Analytics dialog."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.i18n import SUPPORTED_LANGUAGES
from core.mastery_engine import MASTERY_BADGES
from core.session_manager import AppSessionManager


class OnboardingDialog(QDialog):
    """
    Zero-account first-run welcome screen:
    - Choose interface language (auto-detected default)
    - Choose physical keyboard (ANSI 104-key vs ISO 105-key)
    - Choose start path: Beginner Stage 1 / Skill Diagnosis / Free Practice
    """

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.selected_action: str = "beginner"
        self.setWindowTitle(self.app_mgr.i18n.t("onboard_title"))
        self.setMinimumWidth(540)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.sub_lbl = QLabel()
        self.sub_lbl.setWordWrap(True)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_grid = QGridLayout(form_card)
        form_grid.setContentsMargins(16, 14, 16, 14)
        form_grid.setSpacing(10)

        self.lang_lbl = QLabel()
        self.lang_combo = QComboBox()
        cur_lang = self.app_mgr.i18n.current_lang
        for idx, (code, label) in enumerate(SUPPORTED_LANGUAGES):
            self.lang_combo.addItem(f"{label} ({code})", code)
            if code == cur_lang:
                self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_changed)

        self.kb_lbl = QLabel()
        self.kb_combo = QComboBox()
        self.kb_combo.addItem("", "ansi")
        self.kb_combo.addItem("", "iso")
        if self.app_mgr.settings.get("physical_keyboard") == "iso":
            self.kb_combo.setCurrentIndex(1)

        form_grid.addWidget(self.lang_lbl, 0, 0)
        form_grid.addWidget(self.lang_combo, 0, 1)
        form_grid.addWidget(self.kb_lbl, 1, 0)
        form_grid.addWidget(self.kb_combo, 1, 1)

        btn_col = QVBoxLayout()
        btn_col.setSpacing(8)
        self.btn_beginner = QPushButton()
        self.btn_beginner.setObjectName("PrimaryBtn")
        self.btn_diag = QPushButton()
        self.btn_free = QPushButton()

        self.btn_beginner.clicked.connect(lambda: self._finish("beginner"))
        self.btn_diag.clicked.connect(lambda: self._finish("diagnosis"))
        self.btn_free.clicked.connect(lambda: self._finish("free"))

        btn_col.addWidget(self.btn_beginner)
        btn_col.addWidget(self.btn_diag)
        btn_col.addWidget(self.btn_free)

        root.addWidget(self.title_lbl)
        root.addWidget(self.sub_lbl)
        root.addWidget(form_card)
        root.addLayout(btn_col)

        self._retranslate()

    def _on_lang_changed(self) -> None:
        code = self.lang_combo.currentData()
        if code:
            self.app_mgr.update_settings({"ui_language": code})
            self._retranslate()

    def _retranslate(self) -> None:
        t = self.app_mgr.i18n.t
        self.setWindowTitle(t("onboard_title"))
        self.title_lbl.setText(t("onboard_title"))
        self.sub_lbl.setText(t("onboard_subtitle"))
        self.lang_lbl.setText(t("onboard_lang"))
        self.kb_lbl.setText(t("onboard_phys_kb"))
        self.kb_combo.setItemText(0, t("onboard_ansi"))
        self.kb_combo.setItemText(1, t("onboard_iso"))
        self.btn_beginner.setText(t("onboard_start_beginner"))
        self.btn_diag.setText(t("onboard_start_diag"))
        self.btn_free.setText(t("onboard_start_free"))

    def _finish(self, action: str) -> None:
        self.selected_action = action
        phys = self.kb_combo.currentData() or "ansi"
        lang = self.lang_combo.currentData() or "ko"
        self.app_mgr.update_settings({"physical_keyboard": phys, "ui_language": lang})
        self.app_mgr.repo.update_profile_progress(self.app_mgr.profile_id, onboarding_done=True)
        self.app_mgr.reload_profile()
        self.accept()


class KeyDetailDialog(QDialog):
    """
    Detailed single-key inspection modal triggered from the Analytics Dashboard keyboard:
    Shows total attempts, accuracy, mean/median reaction ms, confused keys, 7d/30d trends,
    mastery score, last practiced date, and launches immediate focused practice for that key!
    """

    startFocusedKeyPractice = Signal(str)

    def __init__(
        self,
        app_mgr: AppSessionManager,
        target_char: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr
        self.target_char = target_char
        self.setWindowTitle(f"키 상세 분석 — '{target_char}'")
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
        hdr = QLabel(f"키 [{target_char}]  ·  숙련도 상태: {st['mastery_level']} ({badge})")
        hdr.setStyleSheet("font-size: 18px; font-weight: bold;")
        root.addWidget(hdr)

        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(14, 12, 14, 12)
        grid.setSpacing(8)

        conf_str = ", ".join(f"'{c['typed_char']}'({c['count']}회)" for c in conf) if conf else "혼동 기록 없음"
        rows = [
            ("총 입력 횟수", f"{st['attempts']}회 (정답 {st['correct']} / 오타 {st['errors']})"),
            ("정확도", f"{st['accuracy']}%"),
            ("평균 / 중앙 반응시간", f"{st['mean_ms']} ms  /  {st['median_ms']} ms"),
            ("숙련도 점수", f"{st['mastery_score']} / 100"),
            ("가장 자주 혼동한 키", conf_str),
            ("최근 7일 변화", f"{d7['attempts']}회 입력 · 정확도 {d7['accuracy']}% ({d7['acc_delta']:+.1f}%p)"),
            ("최근 30일 변화", f"{d30['attempts']}회 입력 · 정확도 {d30['accuracy']}% ({d30['acc_delta']:+.1f}%p)"),
            ("마지막 연습 시각", str(st.get("last_practiced_at") or "-")),
            ("추천 집중 연습", f"'{target_char}' 포함 실제 단어 및 혼동 문자 교차 훈련"),
        ]
        for idx, (k_lbl, v_lbl) in enumerate(rows):
            lk = QLabel(k_lbl)
            lk.setStyleSheet("font-weight: 600;")
            lv = QLabel(v_lbl)
            lv.setWordWrap(True)
            grid.addWidget(lk, idx, 0)
            grid.addWidget(lv, idx, 1)

        root.addWidget(card)

        btn_row = QHBoxLayout()
        focus_btn = QPushButton(self.app_mgr.i18n.t("focus_this_key"))
        focus_btn.setObjectName("PrimaryBtn")
        focus_btn.clicked.connect(self._launch_focus)
        close_btn = QPushButton("닫기")
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(focus_btn)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

    def _launch_focus(self) -> None:
        self.startFocusedKeyPractice.emit(self.target_char)
        self.accept()
