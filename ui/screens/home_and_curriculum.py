"""Main Home Dashboard (5 core menus + Daily Goal + Auto Diagnosis) & 14-Stage Curriculum Screen."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.curriculum_engine import CurriculumStage, StageActivity
from core.session_manager import AppSessionManager


class HomeScreen(QWidget):
    """
    Minimal, clean main menu centering on the 5 primary destinations:
    1. Guided Step-by-Step Course (Hero priority + Continue button)
    2. Free Practice
    3. Typing Games
    4. Typing Certification Test
    5. Progress & Full Keyboard Analytics
    """

    navigateTo = Signal(str)           # 'curriculum', 'free', 'games', 'test', 'analytics', 'wordbook', 'settings'
    continueLastLesson = Signal()
    startWeakDiagnosisDrill = Signal()

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # --- Hero Card: Recommended Step-by-Step Learning ---
        hero = QFrame()
        hero.setObjectName("Card")
        h_layout = QVBoxLayout(hero)
        h_layout.setContentsMargins(22, 18, 22, 18)
        h_layout.setSpacing(10)

        top_row = QHBoxLayout()
        self.stage_title_lbl = QLabel()
        self.stage_title_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.streak_lbl = QLabel()
        self.streak_lbl.setStyleSheet("font-weight: bold;")
        top_row.addWidget(self.stage_title_lbl)
        top_row.addStretch(1)
        top_row.addWidget(self.streak_lbl)

        self.stage_desc_lbl = QLabel()
        self.stage_desc_lbl.setWordWrap(True)

        goal_row = QHBoxLayout()
        self.goal_lbl = QLabel()
        self.goal_bar = QProgressBar()
        self.goal_bar.setMaximumWidth(280)
        goal_row.addWidget(self.goal_lbl)
        goal_row.addWidget(self.goal_bar)
        goal_row.addStretch(1)

        hero_btns = QHBoxLayout()
        self.btn_continue = QPushButton()
        self.btn_continue.setObjectName("PrimaryBtn")
        self.btn_continue.setMinimumHeight(40)
        self.btn_continue.clicked.connect(self.continueLastLesson.emit)

        self.btn_all_stages = QPushButton("전체 14단계 교육과정 보기")
        self.btn_all_stages.setMinimumHeight(40)
        self.btn_all_stages.clicked.connect(lambda: self.navigateTo.emit("curriculum"))

        hero_btns.addWidget(self.btn_continue, 2)
        hero_btns.addWidget(self.btn_all_stages, 1)

        h_layout.addLayout(top_row)
        h_layout.addWidget(self.stage_desc_lbl)
        h_layout.addLayout(goal_row)
        h_layout.addLayout(hero_btns)
        root.addWidget(hero)

        # --- Daily Auto Diagnosis Card ---
        diag_card = QFrame()
        diag_card.setObjectName("Card")
        d_layout = QHBoxLayout(diag_card)
        d_layout.setContentsMargins(18, 12, 18, 12)
        self.diag_lbl = QLabel()
        self.diag_lbl.setWordWrap(True)
        self.btn_weak_drill = QPushButton("취약 자리 집중 보충 시작")
        self.btn_weak_drill.clicked.connect(self.startWeakDiagnosisDrill.emit)
        d_layout.addWidget(self.diag_lbl, 1)
        d_layout.addWidget(self.btn_weak_drill)
        root.addWidget(diag_card)

        # --- Core Menu Grid (Menus 2..5 + Wordbook) ---
        grid = QGridLayout()
        grid.setSpacing(12)
        self.menu_cards = [
            ("free", "nav_free", "원하는 행·손가락·단어 길이·사용자 키를 자유롭게 조합해 연습합니다."),
            ("games", "nav_games", "낙하 타자, 우주 슈팅, 풍선, 레이싱, 두더지 잡기 5종 미니멀 게임"),
            ("test", "nav_test", "1분 · 3분 · 5분 표준 터키어 Q 타자 속도(WPM) 및 정확도 검정"),
            ("analytics", "nav_analytics", "전체 키보드 숙련도 히트맵, 혼동 문자 분석 및 성장 그래프 확인"),
        ]
        self._card_btns = {}
        for idx, (dest, title_key, desc) in enumerate(self.menu_cards):
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 14, 16, 14)
            btn = QPushButton()
            btn.setStyleSheet("font-size: 15px; font-weight: bold; text-align: left;")
            btn.clicked.connect(lambda _c=False, d=dest: self.navigateTo.emit(d))
            lbl = QLabel(desc)
            lbl.setWordWrap(True)
            cl.addWidget(btn)
            cl.addWidget(lbl)
            self._card_btns[dest] = (btn, title_key)
            grid.addWidget(card, idx // 2, idx % 2)

        root.addLayout(grid, 1)
        self.refresh()

    def refresh(self) -> None:
        t = self.app_mgr.i18n.t
        prof = self.app_mgr.active_profile
        stage_no = int(prof.get("current_stage", 1))
        stage = self.app_mgr.curriculum.get_stage(stage_no)

        self.stage_title_lbl.setText(f"{t('nav_curriculum')}  —  {stage.title_ko}")
        self.stage_desc_lbl.setText(stage.description_ko)
        self.btn_continue.setText(f"▶ {t('hero_continue')} ({stage.title_ko})")

        done_min = self.app_mgr.repo.get_today_practice_minutes(self.app_mgr.profile_id)
        goal_min = max(1, int(prof.get("daily_goal_minutes", 15)))
        self.goal_lbl.setText(t("daily_goal", done=done_min, goal=goal_min))
        self.goal_bar.setRange(0, goal_min * 10)
        self.goal_bar.setValue(min(goal_min * 10, int(done_min * 10)))
        self.streak_lbl.setText(t("streak_label", days=prof.get("streak_days", 0)))

        diag = self.app_mgr.refresh_daily_diagnosis()
        weak_str = ", ".join(diag["weakest_keys"]) if diag["weakest_keys"] else "아직 충분한 표본 없음 (연습을 시작해 보세요)"
        slow_str = ", ".join(diag["slowest_keys"][:3]) if diag["slowest_keys"] else "-"
        stale_str = f" · 재점검 권장 키: {', '.join(diag['stale_keys'][:4])}" if diag["stale_keys"] else ""
        self.diag_lbl.setText(
            f"[일일 자동 진단]  주요 취약 키: [{weak_str}]  |  반응이 느린 키: [{slow_str}]{stale_str}"
        )

        for dest, (btn, tkey) in self._card_btns.items():
            btn.setText(t(tkey))


class CurriculumScreen(QWidget):
    """
    Displays all 14 recommended curriculum stages unlocked from the start.
    Allows picking any stage and launching any activity (drill, real words, weak review, game, stage test).
    """

    launchStageActivity = Signal(int, str)  # (stage_no, activity_key)
    launchRecommendedGame = Signal(str, str, str)  # (game_type, scope, length_filter)

    def __init__(self, app_mgr: AppSessionManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_mgr = app_mgr

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(16)

        # Left: 14 Stages list (all unlocked!)
        left_card = QFrame()
        left_card.setObjectName("Card")
        l_layout = QVBoxLayout(left_card)
        l_hdr = QLabel("추천 단계별 교육 과정 (1~14단계 전 구간 자유 선택)")
        l_hdr.setStyleSheet("font-size: 15px; font-weight: bold;")
        self.stage_list = QListWidget()
        self.stage_list.currentRowChanged.connect(self._on_stage_selected)
        l_layout.addWidget(l_hdr)
        l_layout.addWidget(self.stage_list, 1)

        # Right: Selected Stage Details & Activity Launchers
        right_card = QFrame()
        right_card.setObjectName("Card")
        self.r_layout = QVBoxLayout(right_card)
        self.r_title = QLabel()
        self.r_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.r_desc = QLabel()
        self.r_desc.setWordWrap(True)
        self.r_stats = QLabel()
        self.r_stats.setStyleSheet("font-weight: 600;")

        self.act_container = QVBoxLayout()
        self.act_container.setSpacing(8)

        self.r_layout.addWidget(self.r_title)
        self.r_layout.addWidget(self.r_desc)
        self.r_layout.addWidget(self.r_stats)
        self.r_layout.addSpacing(8)
        self.r_layout.addLayout(self.act_container)
        self.r_layout.addStretch(1)

        root.addWidget(left_card, 5)
        root.addWidget(right_card, 6)
        self.refresh()

    def refresh(self) -> None:
        prog_map = self.app_mgr.repo.get_stage_progress_map(self.app_mgr.profile_id)
        cur_stage = int(self.app_mgr.active_profile.get("current_stage", 1))

        self.stage_list.blockSignals(True)
        self.stage_list.clear()
        for st in self.app_mgr.curriculum.stages:
            p = prog_map.get(st.stage_no)
            badge = "★ 졸업" if (p and p.get("graduated")) else ("진행 중" if p else "시작 가능")
            item = QListWidgetItem(f"{st.title_ko}   [{badge}]")
            item.setData(Qt.UserRole, st.stage_no)
            self.stage_list.addItem(item)
        self.stage_list.blockSignals(False)
        self.stage_list.setCurrentRow(max(0, min(13, cur_stage - 1)))
        self._on_stage_selected(self.stage_list.currentRow())

    def _on_stage_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.app_mgr.curriculum.stages):
            return
        stage: CurriculumStage = self.app_mgr.curriculum.stages[row]
        prog = self.app_mgr.repo.get_stage_progress_map(self.app_mgr.profile_id).get(stage.stage_no)

        self.r_title.setText(stage.title_ko)
        self.r_desc.setText(stage.description_ko)
        if prog:
            done_acts = set(prog.get("completed_activities", []))
            self.r_stats.setText(
                f"최고 속도: {prog['best_wpm']:.1f} WPM  |  최고 정확도: {prog['best_accuracy']:.1f}%  |  "
                f"상태: {'졸업 완료 (언제든 재연습 가능)' if prog['graduated'] else '학습 중'}"
            )
        else:
            done_acts = set()
            self.r_stats.setText("아직 기록이 없습니다. 아래 활동 중 원하는 항목을 눌러 바로 시작하세요.")

        while self.act_container.count():
            child = self.act_container.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        for act in stage.activities:
            mark = "✓ " if act.key in done_acts else "▶ "
            btn = QPushButton(f"{mark}{act.title_ko}")
            if act.key == stage.activities[0].key:
                btn.setObjectName("PrimaryBtn")
            btn.setMinimumHeight(36)
            if act.kind == "game" and act.recommended_game:
                btn.clicked.connect(
                    lambda _c=False, g=act.recommended_game, sc=act.scope, lf=act.length_filter:
                    self.launchRecommendedGame.emit(g, sc, lf)
                )
            else:
                btn.clicked.connect(
                    lambda _c=False, sno=stage.stage_no, akey=act.key:
                    self.launchStageActivity.emit(sno, akey)
                )
            self.act_container.addWidget(btn)
