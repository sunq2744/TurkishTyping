"""TC-22 .. TC-27: Virtual keyboard active/inactive separation, Dashboard full mastery, Focus pause, 5 Games, 14 i18n RTL, Offline."""

import ast
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

from core.i18n import SUPPORTED_LANGUAGES
from core.session_manager import AppSessionManager
from games.balloon_pop import BalloonPopGame
from games.falling_letters import FallingWordsGame
from games.space_shooter import SpaceShooterGame
from games.typing_race import TypingRaceGame
from games.whack_a_mole import WhackAMoleGame
from ui.main_window import MainWindow


def test_tc22_tc23_keyboard_active_dimming_vs_dashboard_full_clarity(qtbot, tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    win = MainWindow(mgr, show_onboarding_if_new=False)
    qtbot.addWidget(win)
    try:
        # Pretend 'q' (top row) is already mastered in DB, while practicing home row ONLY
        cmap = {
            "q": {"mastery_level": "mastered", "attempts": 50, "correct": 50},
            "a": {"mastery_level": "unlearned", "attempts": 0, "correct": 0},
            "s": {"mastery_level": "unlearned", "attempts": 2, "correct": 2},
        }
        kb = win.session_screen.keyboard_widget
        kb.configure(dashboard_full_active=False)
        kb.set_state(char_stats_map=cmap, active_chars=set("asdfghjklşi"), next_target_char="f")

        key_a = kb.kb.key_by_id["AC01"]  # 'a' -> 0 attempts -> unlearned gray, crisp text!
        key_s = kb.kb.key_by_id["AC02"]  # 's' -> 2/2 (100% accuracy) -> pure accuracy blue ('mastered')!
        key_q = kb.kb.key_by_id["AD01"]  # 'q' -> out of home scope -> dimmed text, DB mastery preserved!
        key_f = kb.kb.key_by_id["AC04"]  # 'f' -> next target highlight!

        va = kb.get_key_visual_state(key_a)
        vs = kb.get_key_visual_state(key_s)
        vq = kb.get_key_visual_state(key_q)
        vf = kb.get_key_visual_state(key_f)

        assert va["is_in_scope"] is True and va["mastery_level"] == "unlearned" and va["text_opacity"] == 1.0
        assert vs["is_in_scope"] is True and vs["mastery_level"] == "mastered"
        assert vq["is_in_scope"] is False and vq["text_opacity"] < 0.5 and vq["mastery_level"] == "mastered"
        assert vf["is_next_target"] is True

        # TC-23: On Analytics Dashboard, ALL keys show actual mastery crisply without out-of-scope dimming!
        dash_kb = win.analytics_screen.heatmap_kb
        dash_kb.set_state(char_stats_map=cmap, active_chars=set())
        vq_dash = dash_kb.get_key_visual_state(key_q)
        assert vq_dash["is_in_scope"] is True and vq_dash["mastery_level"] == "mastered" and vq_dash["text_opacity"] == 1.0
    finally:
        win.close()


def test_tc24_tc26_tc27_focus_pause_themes_14_locales_arabic_rtl_and_f11(qtbot, tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    win = MainWindow(mgr, show_onboarding_if_new=False)
    qtbot.addWidget(win)
    try:
        # Start stage 1 lesson, type 1 keystroke, then trigger window deactivation -> auto-paused!
        win.launch_curriculum_activity(1, "s1_intro")
        sess = win.session_screen
        assert sess.engine is not None
        first_ch = sess.engine.current_expected_char
        sess.engine.process_char(first_ch, now=1.0)
        assert not sess.engine.is_paused

        sess.on_window_deactivated()
        assert sess.engine.is_paused is True

        # TC-26: Verify all 3 themes & all 14 languages switch cleanly without restart; Arabic sets RTL while keeping Turkish typing LTR
        for theme in ("light", "dark", "friendly"):
            mgr.update_settings({"theme": theme})
            win.apply_theme_and_locale()

        assert len(SUPPORTED_LANGUAGES) == 14
        for code, _ in SUPPORTED_LANGUAGES:
            mgr.update_settings({"ui_language": code})
            win.apply_theme_and_locale()
            if code == "ar":
                assert win.layoutDirection() == Qt.RightToLeft
                assert win.session_screen.display_widget.layoutDirection() == Qt.LeftToRight
                assert win.session_screen.keyboard_widget.layoutDirection() == Qt.LeftToRight
            else:
                assert win.layoutDirection() == Qt.LeftToRight

        # TC-27: F11 fullscreen toggle
        ev_f11 = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_F11, Qt.NoModifier)
        win.keyPressEvent(ev_f11)
        assert win.isFullScreen()
        win.keyPressEvent(ev_f11)
        assert not win.isFullScreen()
    finally:
        win.close()


def test_tc25_all_five_games_word_mode_lockon_and_tiebreaker(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        for cls in (FallingWordsGame, SpaceShooterGame, BalloonPopGame, TypingRaceGame, WhackAMoleGame):
            g = cls(mgr.lesson_gen, pool, {}, length_mode="short", scope="full", duration_sec=30)
            assert g.has_valid_supply
            g.tick(0.5)

        # Deterministic tie-breaker & target lock-on until word completion
        fg = FallingWordsGame(mgr.lesson_gen, pool, {}, length_mode="short", scope="home")
        fg.targets.clear()
        t_high = fg.spawn_target(x=0.3, y=0.20)
        t_low = fg.spawn_target(x=0.7, y=0.75)  # closer to bottom danger line!
        t_high.word = "ada"
        t_low.word = "al"

        fg.handle_char("a")
        assert fg.locked_target_id == t_low.target_id
        # Even if 'd' (second letter of 'ada') is typed, lock stays on 'al' and registers typo
        res_miss = fg.handle_char("d")
        assert not res_miss["hit"] and fg.locked_target_id == t_low.target_id
        res_done = fg.handle_char("l")
        assert res_done["completed"] and fg.locked_target_id is None

        # Balloon Pop gentle bounded expansion check
        bg = BalloonPopGame(mgr.lesson_gen, pool, {}, length_mode="short", scope="home")
        bt = bg.spawn_target(x=0.5, y=0.8)
        bt.word = "sal"
        bg.handle_char("s")
        for _ in range(10):
            bg.handle_char("z")  # repeated typos
        assert 1.0 < bt.scale <= 1.40
    finally:
        mgr.shutdown()


def test_tc27_strict_offline_no_network_imports_in_runtime():
    root = Path(__file__).resolve().parent.parent
    forbidden = {"urllib", "requests", "httpx", "aiohttp", "socket", "websocket"}
    allowed_cloud_modules = {"cloud_sync.py", "typing_session_screen.py"}
    for sub in ("core", "database", "games", "ui"):
        for py_file in (root / sub).rglob("*.py"):
            if py_file.name in allowed_cloud_modules:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert alias.name.split(".")[0] not in forbidden, f"Forbidden network import in {py_file}"
                elif isinstance(node, ast.ImportFrom) and node.module:
                    assert node.module.split(".")[0] not in forbidden, f"Forbidden network import in {py_file}"
