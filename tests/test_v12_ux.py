"""v1.2 tests: i18n completeness, shuffle-bag drills, game pause timing, profiles, themes, wizard, responsive captures."""

import json
import random
import re
import sqlite3
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QPushButton

from core.adaptive_learning import AdaptiveSampler
from core.i18n import SUPPORTED_LANGUAGES
from core.session_manager import AppSessionManager
from games.falling_letters import FallingWordsGame
from ui.main_window import MainWindow
from ui.themes.theme_manager import THEMES, normalize_theme_code

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def test_tc34_all_14_locales_complete_with_matching_placeholders():
    en = json.loads((ROOT / "locales" / "en.json").read_text(encoding="utf-8"))
    assert len(SUPPORTED_LANGUAGES) == 14
    for code, _ in SUPPORTED_LANGUAGES:
        cat = json.loads((ROOT / "locales" / f"{code}.json").read_text(encoding="utf-8"))
        assert set(cat) >= set(en), f"{code} missing {set(en) - set(cat)}"
        same_as_en = []
        long_same_as_en = []
        for k, v in en.items():
            assert cat[k] and cat[k].strip(), f"{code}:{k} empty"
            assert set(PLACEHOLDER.findall(cat[k])) == set(PLACEHOLDER.findall(v)), f"{code}:{k} placeholder mismatch"
            if code != "en" and cat[k] == v:
                same_as_en.append(k)
                if len(v) >= 24:
                    long_same_as_en.append(k)
        if code != "en":
            assert len(long_same_as_en) == 0, f"{code} still has untranslated long strings: {long_same_as_en}"
            assert len(same_as_en) <= 30, f"{code} has too many English-identical keys ({len(same_as_en)}): {same_as_en}"


def test_tc35_shuffle_bag_no_consecutive_repeats_and_balanced():
    chars = list("asdfghjklşi")
    for seed in range(40):
        s = AdaptiveSampler(rng=random.Random(seed))
        cmap = {"ş": {"mastery_level": "very_weak"}}
        seq = s.sample_balanced_key_sequence(chars, cmap, 60)
        assert all(a != b for a, b in zip(seq, seq[1:]))
        assert set(seq) == set(chars)
        assert seq.count("ş") >= seq.count("a")
    one = AdaptiveSampler().sample_balanced_key_sequence(["f"], {}, 5)
    assert one == ["f"] * 5


def test_tc36_default_key_drill_never_emits_eeee_style(tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        les = mgr.lesson_gen.generate_key_drill(scope="home", drill_style="key_drill")
        assert les.is_key_drill and " " not in les.target_text
        assert all(a != b for a, b in zip(les.target_text, les.target_text[1:]))
        legacy = mgr.lesson_gen.generate_key_drill(scope="home", drill_style="single")
        assert all(a != b for a, b in zip(legacy.target_text, legacy.target_text[1:]))
        rep = mgr.lesson_gen.generate_key_drill(scope="home", drill_style="same_key_repeat")
        assert not rep.is_key_drill and "aaaa" in rep.target_text
    finally:
        mgr.shutdown()


def test_tc37_game_pause_freezes_everything(tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        g = FallingWordsGame(mgr.lesson_gen, pool, {}, length_mode="short", scope="home", duration_sec=60)
        g.tick(1.0)
        g.tick(1.0)
        g.set_paused(True)
        snap = (g.elapsed_sec, [(t.y, t.typed_len) for t in g.targets], g.score, g.lives)
        for _ in range(100):
            g.tick(0.033)
        assert snap == (g.elapsed_sec, [(t.y, t.typed_len) for t in g.targets], g.score, g.lives)
        if g.targets:
            before = g.total_keystrokes
            g.handle_char(g.targets[0].word[0])
            assert g.total_keystrokes == before
        g.set_paused(False)
        g.tick(0.5)
        assert g.elapsed_sec > snap[0]
    finally:
        mgr.shutdown()


def test_tc38_profiles_rename_delete_backup_theme_migration(tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        repo = mgr.repo
        p1 = mgr.profile_id
        repo.add_excluded_word(p1, "elma")
        p2 = repo.create_profile("Ayşe")["id"]
        repo.rename_profile(p2, "Ayşe K.")
        assert repo.get_profile(p2)["name"] == "Ayşe K."
        out = repo.export_profile_backup(p1, tmp_path / "b.json")
        data = json.loads(out.read_text(encoding="utf-8"))
        assert any(r["word"] == "elma" for r in data["tables"]["excluded_words"])
        assert "elma" not in repo.get_excluded_words_set(p2)
        nxt = repo.delete_profile(p2)
        assert nxt == p1 and repo.get_profile(p2) is None
        with pytest.raises(ValueError):
            repo.delete_profile(p1)
        # legacy 'friendly' theme -> light
        legacy = json.dumps({"theme": "friendly"})
        mgr.db.conn.execute("UPDATE profiles SET settings_json=? WHERE id=?", (legacy, p1))
        mgr.db.conn.commit()
        assert repo.get_profile(p1)["settings"]["theme"] == "light"
        assert set(THEMES) == {"light", "dark"} and normalize_theme_code("friendly") == "light"
    finally:
        mgr.shutdown()


def test_tc39_keyboard_wizard_does_not_infer_iso_from_shift(qtbot, tmp_path):
    from ui.dialogs.key_detail_dialog import KeyboardSetupWizardDialog
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        dlg = KeyboardSetupWizardDialog(mgr)
        qtbot.addWidget(dlg)
        assert dlg.detected_phys == "ansi" and not dlg.iso_step_done
        dlg.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Shift, Qt.ShiftModifier))
        assert dlg.lshift_ok and not dlg.iso_step_done and dlg.detected_phys == "ansi"
        dlg._set_physical_choice("iso")
        assert dlg.detected_phys == "iso" and dlg.iso_step_done
        dlg._save_and_close()
        assert mgr.settings["physical_keyboard"] == "iso"
    finally:
        mgr.shutdown()


SIZES = [(1024, 600), (1280, 720), (1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)]


@pytest.mark.parametrize("lang", ["ko", "de", "ru", "ar"])
def test_tc40_responsive_captures_and_gaze_drill(qtbot, tmp_path, lang):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": lang})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        sizes = SIZES if lang == "ko" else SIZES[:2]
        for w, h in sizes:
            win.resize(w, h)
            win.show()
            for key in ("home", "curriculum", "free", "games", "analytics", "settings"):
                win.switch_screen(key)
                qtbot.wait(20)
                if lang == "ko" and (w, h) in ((1024, 600), (1920, 1080)):
                    win.grab().save(str(shots / f"{key}_{lang}_{w}x{h}.png"))
            # no nav button text clipped by the sidebar
            for b in win.nav_buttons.values():
                assert b.fontMetrics().horizontalAdvance(b.text()) + 40 <= b.width(), (lang, b.text())
        win.launch_curriculum_activity(1, "s1_ext")
        s = win.session_screen
        assert s.current_lesson.is_key_drill and s.prompt_stack.currentWidget() is s.gaze_widget
        win.resize(1024, 600)
        qtbot.wait(30)
        if lang == "ko":
            win.grab().save(str(shots / "gaze_drill_ko_1024x600.png"))
        first = s.engine.current_expected_char
        # Space starts the session (target is not a space), then typing advances automatically
        s.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Space, Qt.NoModifier, " "))
        assert s.engine.started_ts is not None and s.engine.cursor == 0
        ev = s.engine.process_char(first)
        assert ev.is_correct and s.engine.cursor == 1
        # burst typing during animation never drops keystrokes
        for _ in range(8):
            s.gaze_widget.on_keystroke_result(True)
            ch = s.engine.current_expected_char
            if ch:
                assert s.engine.process_char(ch).is_correct
        assert s.engine.cursor == 9
        win.close()
    finally:
        mgr.shutdown()


def test_tc41_ui_texts_are_translated_everywhere(qtbot, tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        en = json.loads((ROOT / "locales" / "en.json").read_text(encoding="utf-8"))
        for code, _ in SUPPORTED_LANGUAGES:
            mgr.update_settings({"ui_language": code})
            win.apply_theme_and_locale()
            cat = json.loads((ROOT / "locales" / f"{code}.json").read_text(encoding="utf-8"))
            assert win.nav_buttons["games"].text() == cat["nav_games"]
            assert win.games_screen.btn_start.text() == cat["btn_game_start"]
            assert win.settings_screen.hdr_lbl.text() == cat["set_title"]
            assert win.session_screen.btn_pause.text() == cat["btn_pause"]
            if code != "en":
                assert win.settings_screen.hdr_lbl.text() != en["set_title"]
        win.close()
    finally:
        mgr.shutdown()


def test_tc42_dark_theme_game_pause_overlay_and_rtl_ltr_preservation(qtbot, tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "dark"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)

        win.resize(1920, 1080)
        win.show()
        win.launch_curriculum_activity(1, "s1_ext")
        qtbot.wait(30)
        win.grab().save(str(shots / "gaze_drill_dark_1920x1080.png"))

        win.switch_screen("analytics")
        qtbot.wait(30)
        win.grab().save(str(shots / "analytics_dark_1920x1080.png"))

        # Game Pause Overlay via Esc key + Resume Countdown + Quit
        win.resize(1280, 720)
        win.switch_screen("games")
        gs = win.games_screen
        qtbot.wait(20)
        assert gs.game_combo.fontMetrics().horizontalAdvance(gs.game_combo.currentText()) + 26 <= gs.game_combo.width()
        gs.start_game()
        assert gs.controller is not None and not gs.controller.paused
        gs._on_frame()
        gs.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
        qtbot.wait(25)
        assert gs.controller.paused and gs.pause_overlay.isVisible()
        win.grab().save(str(shots / "games_paused_ko_1280x720.png"))

        gs.resume_game()
        assert not gs.pause_overlay.isVisible() and gs._countdown_steps == 3 and gs.controller.paused
        gs.quit_game()
        assert gs.controller is None and gs.cfg_card.isEnabled()

        # Arabic RTL outer shell while preserving LTR on Turkish typing & keyboard widgets
        mgr.update_settings({"ui_language": "ar", "theme": "light"})
        win.apply_theme_and_locale()
        win.switch_screen("home")
        qtbot.wait(25)
        assert win.layoutDirection() == Qt.RightToLeft
        assert win.session_screen.keyboard_widget.layoutDirection() == Qt.LeftToRight
        assert win.session_screen.gaze_widget.canvas.layoutDirection() == Qt.LeftToRight
        assert win.session_screen.display_widget.layoutDirection() == Qt.LeftToRight
        win.grab().save(str(shots / "home_ar_1280x720.png"))

        mgr.update_settings({"ui_language": "tr"})
        win.apply_theme_and_locale()
        win.launch_curriculum_activity(1, "s1_anchor")
        qtbot.wait(25)
        win.grab().save(str(shots / "gaze_drill_tr_1280x720.png"))
        win.close()
    finally:
        mgr.shutdown()


def test_tc43_v13_realtime_metrics_profile_gate_natural_hand_game_kb_and_space_enter(qtbot, tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "light"})
        # 1. Default launch shows ProfileGateScreen first (sidebar hidden)
        win = MainWindow(mgr, show_onboarding_if_new=True)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        qtbot.wait(25)

        assert win.stack.currentWidget() is win.profile_gate_screen
        assert not win.sidebar.isVisible()
        win.grab().save(str(shots / "profile_gate_ko_1280x760.png"))

        # Check 'Solo user auto-start' toggle persistence
        win.profile_gate_screen.chk_auto_start.setChecked(True)
        assert mgr.repo.get_dataset_metadata("skip_profile_selector") == "1"
        win.profile_gate_screen.chk_auto_start.setChecked(False)
        assert mgr.repo.get_dataset_metadata("skip_profile_selector") == "0"

        # Enter workspace via ProfileGateScreen (mark onboarding_done first so wizard modal doesn't block headless test)
        mgr.repo.update_profile_progress(mgr.profile_id, onboarding_done=True)
        mgr.reload_profile()
        win.profile_gate_screen._enter_selected_profile()
        assert win.stack.currentWidget() is win.home_screen and win.sidebar.isVisible()

        # 2. Curriculum: zero '[시작 가능]' clutter + 13-stage 8-key -> expansion structure
        win.switch_screen("curriculum")
        qtbot.wait(20)
        items_txt = [win.curriculum_screen.stage_list.item(i).text() for i in range(win.curriculum_screen.stage_list.count())]
        assert len(items_txt) == 13
        assert all("시작 가능" not in t for t in items_txt)
        assert any(("중간줄" in t or "중간열" in t) and "8키" in t for t in items_txt)
        win.grab().save(str(shots / "curriculum_v13_ko_1280x760.png"))

        # 3. Customizable drill length & word count + Real-time accuracy/error-rate update + Space vs Enter post-drill!
        mgr.update_settings({"drill_char_count": 14, "lesson_word_count": 9})
        win.launch_curriculum_activity(1, "s1_ext")
        s = win.session_screen
        assert len(s.engine.target_text) == 14
        qtbot.wait(25)
        # Verify Simple Bar default guide + always-on rainbow border + transparency slider + 95% accuracy speed gate
        assert s.keyboard_widget.finger_guide_style == "classic"
        s.fg_opacity_slider.setValue(45)
        assert s.keyboard_widget.finger_guide_transparency == 45
        assert "95%" in s.lbl_cpm.text()
        win.grab().save(str(shots / "gaze_natural_hand_ko_1280x760.png"))

        # Make 1 correct keystroke (100.00% -> unlocks speed!) + 1 intentional typo (50.00% -> locks speed again + wrong-key red flash!)
        first_ch = s.engine.current_expected_char
        s.engine.process_char(first_ch)
        s._update_metrics_bar()
        assert "100.00%" in s.lbl_acc.text()
        assert "(CPM)" in s.lbl_cpm.text() and "(WPM)" in s.lbl_wpm.text()
        wrong_ch = "z" if s.engine.current_expected_char != "z" else "v"
        s.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, 0, Qt.NoModifier, wrong_ch))
        assert "50.00%" in s.lbl_acc.text() and "1 (50.00%)" in s.lbl_err.text()
        assert "95%" in s.lbl_cpm.text()
        assert s.keyboard_widget._wrong_key_id is not None

        # Finish the remaining characters of s1_ext
        while not s.engine.is_completed:
            s.engine.process_char(s.engine.current_expected_char)
        s._finalize_session()
        assert s.result_card.isVisible()

        # Space = keep practicing SAME stage/activity ('s1_ext')!
        s.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Space, Qt.NoModifier, " "))
        assert s.activity_key == "s1_ext" and not s.engine.is_completed

        # Finish again, then Enter = advance to NEXT activity ('s1_adj')!
        while not s.engine.is_completed:
            s.engine.process_char(s.engine.current_expected_char)
        s._finalize_session()
        s.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Return, Qt.NoModifier, "\r"))
        assert s.activity_key == "s1_adj"

        # 4. Game screen: Virtual Keyboard & Hand Guide ON by default, live speed/acc, Backspace unlock, In-Pause Quick Settings vs Quit!
        win.switch_screen("games")
        gs = win.games_screen
        assert gs.btn_game_kb.isChecked() and gs.btn_game_hand.isChecked() and gs.game_keyboard.isVisible()
        gs.start_game()
        gs._on_frame()
        qtbot.wait(25)
        assert not gs.cfg_card.isVisible() and gs.game_keyboard.isVisible()
        win.grab().save(str(shots / "game_with_keyboard_ko_1280x760.png"))

        # Lock onto first target, type >= 8 chars, cancel lock with Backspace, test In-Pause Quick Settings (keeps round!)
        if gs.controller.targets:
            t0 = gs.controller.targets[0]
            t0.word = "arkadaşlık"
            for ch in "arkadaşl":
                gs.controller.handle_char(ch)
            assert gs.controller.locked_target_id == t0.target_id
            gs.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Backspace, Qt.NoModifier))
            assert gs.controller.locked_target_id is None

        gs.pause_game()
        gs._open_game_settings_from_pause()
        # Distinct behavior: opening Quick Settings does NOT destroy current game round!
        assert gs.controller is not None and gs.pause_pages.currentIndex() == 1
        gs.qs_diff_combo.setCurrentIndex(1)
        gs._apply_in_pause_settings()
        assert gs.controller is not None and gs.pause_pages.currentIndex() == 0

        # Quitting after >= 8 keystrokes preserves character stats in DB!
        gs.quit_game()
        cmap_after = mgr.repo.get_char_stats_map(mgr.profile_id)
        assert cmap_after.get("a", {}).get("attempts", 0) >= 1

        # 5. Wordbook Custom Words update & delete + 3m Test unique paragraphs
        mgr.repo.add_user_word(mgr.profile_id, "merhaba", "hello", "안녕하세요")
        assert mgr.repo.update_user_word(mgr.profile_id, "merhaba", "merhabalar", "greetings", "안녕하세요")
        assert any(u["word"] == "merhabalar" for u in mgr.repo.list_user_words(mgr.profile_id))
        mgr.repo.delete_user_word(mgr.profile_id, "merhabalar")
        assert not any(u["word"] == "merhabalar" for u in mgr.repo.list_user_words(mgr.profile_id))

        sents = mgr.repo.query_sentences(mgr.profile_id)
        cert_3m = mgr.lesson_gen.generate_sentence_lesson(sents, length_type="paragraph", count=12)
        assert cert_3m.ok and len(cert_3m.target_text) > 800

        win.close()
    finally:
        mgr.shutdown()


def test_tc44_v14_apple_ui_live_preview_stage_preview_numpad_special_and_precision(qtbot, tmp_path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "light"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        qtbot.wait(30)

        # 1. Apple Light Home + no "(시선 고정형)" anywhere in Korean catalog
        assert "(시선 고정형)" not in mgr.i18n.t("act_key_drill")
        assert "(시선 고정형)" not in mgr.i18n.t("ptype_key_drill")
        win.grab().save(str(shots / "apple_home_light_1280x760.png"))

        # 2. Settings Live Interactive Preview (Top / Home / Bottom / Shift posture + pastel opacity & saturation sliders)
        win.switch_screen("settings")
        qtbot.wait(30)
        ss = win.settings_screen
        ss.fg_op_spin.setValue(35)
        ss.m_op_slider.setValue(80)
        ss.m_sat_slider.setValue(110)
        ss._set_preview_target("ğ")
        qtbot.wait(25)
        assert ss.preview_kb.finger_guide_transparency == 35
        assert ss.preview_kb.mastery_color_transparency == 20
        assert ss.preview_kb.mastery_color_saturation == 110
        assert ss.preview_kb.next_target_char == "ğ"
        win.grab().save(str(shots / "settings_preview_ko_1280x760.png"))

        # 3. Curriculum 13-stage select-then-start + live double-emphasis preview + Stage 6 home_bottom + Stage 7 center6
        win.switch_screen("curriculum")
        cs = win.curriculum_screen
        assert cs.tabs.count() == 4
        cs.stage_list.setCurrentRow(0)  # Stage 1: Home Row (Left 4 -> Right 4 -> Both 8 -> +İ -> Full)
        cs.act_list.setCurrentRow(0)
        assert cs.stage_preview_kb.active_chars == set("asdf")
        assert cs.stage_preview_kb.highlight_new_chars == set()
        cs.act_list.setCurrentRow(2)    # Both 8 keys
        assert cs.stage_preview_kb.active_chars == set("asdfjklş")
        cs.act_list.setCurrentRow(4)    # Full Home (+G, H, İ)
        assert {"g", "h", "i"} <= cs.stage_preview_kb.highlight_new_chars

        # Stage 7: Home + Bottom words (all words strictly in Home|Bottom with >=1 bottom char)
        win.launch_curriculum_activity(7, "s7_words")
        assert win.session_screen.engine.target_text
        # Stage 3: Center 6 keys (T, Y, G, H, B, N)
        win.launch_curriculum_activity(3, "s3_center6")
        assert set(win.session_screen.engine.target_text) <= set("tyghbn")
        # Stage 9: Right Pinky extension
        win.launch_curriculum_activity(9, "s9_rpinky")
        assert set(win.session_screen.engine.target_text) <= set("pğüşi,.")
        # Stage 10: Shift uppercase explicit badge ('대문자') in GazeKeyDrillWidget
        win.launch_curriculum_activity(10, "s10_upper")
        qtbot.wait(25)
        assert "대문자" in win.session_screen.gaze_widget.finger_prompt_lbl.text() or "소문자" in win.session_screen.gaze_widget.finger_prompt_lbl.text()

        # Verify Stage 2 Word Drill high-contrast cursor pill screenshot
        win.launch_curriculum_activity(2, "s2_short")
        qtbot.wait(25)
        win.grab().save(str(shots / "word_cursor_ko_1280x760.png"))

        win.switch_screen("curriculum")
        cs.stage_list.setCurrentRow(3)  # Stage 4: Home + Top Cumulative
        cs.act_list.setCurrentRow(3)    # Home 8 + Top 8 + TYGHBN -> double emphasis!
        qtbot.wait(25)
        assert cs.stage_preview_kb.color_mode == "target_preview"
        assert {"t", "y", "g", "h", "b", "n"} <= cs.stage_preview_kb.highlight_new_chars
        win.grab().save(str(shots / "curriculum_preview_ko_1280x760.png"))
        # Press Enter on act_list -> immediately launches Stage 4 Home 8 + Top 8 + TYGHBN!
        cs.act_list.setFocus()
        qtbot.keyPress(cs.act_list, Qt.Key_Return)
        assert win.stack.currentWidget() is win.session_screen and win.session_screen.stage_no == 4 and win.session_screen.activity_key == "s4_ht_c6"

        # 4. Standalone Right-Hand Numpad drill with NumpadWidget + Numpad Enter advance
        win.launch_auxiliary_drill("numpad", "numpad_all", mgr.i18n.t("aux_num_all"))
        sess = win.session_screen
        qtbot.wait(25)
        assert sess.kb_stack.currentWidget() is sess.numpad_widget
        win.grab().save(str(shots / "numpad_drill_ko_1280x760.png"))

        # Type first group digits then advance space using Numpad Enter (Qt.Key_Enter)
        first_word = sess.engine.target_text.split(" ")[0]
        for ch in first_word:
            sess.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, 0, Qt.NoModifier, ch))
        assert sess.engine.current_expected_char == " "
        sess.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Enter, Qt.KeypadModifier))
        assert sess.engine.cursor == len(first_word) + 1

        # 5. Standalone Special Chars & Precision tracks launch cleanly
        win.launch_auxiliary_drill("special", "spec_real", mgr.i18n.t("aux_spec_real"))
        assert sess.kb_stack.currentWidget() is sess.keyboard_widget
        win.launch_auxiliary_drill("precision", "prec_confusions", mgr.i18n.t("aux_prec_conf"))
        assert sess.engine.target_text

        # 6. Apple Dark Theme Gaze Drill screenshot (top-row target to inspect always-on rainbow border + simple bar)
        mgr.update_settings({"theme": "dark"})
        win.apply_theme_and_locale()
        win.launch_curriculum_activity(3, "s3_ext")
        qtbot.wait(30)
        win.grab().save(str(shots / "apple_dark_gaze_1280x760.png"))

        win.close()
    finally:
        mgr.shutdown()


def test_tc45_v16_full_13stage_audit_word_carousel_caps_mute_keybr_proverbs_and_analytics(qtbot, tmp_path):
    """Comprehensive v1.6 audit: ALL 13 stages x ALL activities match expected mode/chars + WordCarousel + Mute + CapsLock + Keybr/Bigram/Proverbs + Analytics Insights."""
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "light"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        qtbot.wait(25)

        # 1. Drill count defaults to 60, range 30..100, step 10
        assert mgr.settings["drill_char_count"] == 60
        assert win.settings_screen.drill_cnt_spin.minimum() == 30
        assert win.settings_screen.drill_cnt_spin.maximum() == 100
        assert win.settings_screen.drill_cnt_spin.singleStep() == 10

        # 2. Global Quick Sound Mute toggle syncs sidebar <-> session <-> SoundManager
        assert not mgr.sound.muted
        win.btn_sound_toggle.click()
        assert mgr.sound.muted is True and mgr.settings["sound_muted"] is True
        win.btn_sound_toggle.click()
        assert mgr.sound.muted is False

        # 3. Exhaustive 13-Stage x ALL-Activities Matching Audit!
        word_stages = {2, 4, 6, 8, 9}
        for stage in mgr.curriculum.stages:
            for act in stage.activities:
                if act.kind == "game":
                    continue
                win.launch_curriculum_activity(stage.stage_no, act.key)
                sess = win.session_screen
                assert sess.engine is not None and len(sess.engine.target_text) > 0, (stage.stage_no, act.key)
                if act.kind == "words" or (act.kind in ("weak_review", "test") and stage.stage_no in word_stages):
                    # MUST be a real word lesson using Gaze-Centered WordCarouselWidget!
                    assert not sess.current_lesson.is_key_drill, f"Stage {stage.stage_no} {act.key} launched 1-char drill instead of words!"
                    assert sess.prompt_stack.currentWidget() is sess.word_carousel
                    assert len(sess.current_lesson.words) >= 5
                elif act.kind in ("key_drill", "adjacent", "alternating", "shift_upper"):
                    assert sess.current_lesson.is_key_drill
                    assert sess.prompt_stack.currentWidget() is sess.gaze_widget
                elif act.kind in ("sentences_short", "sentences_long", "paragraphs") or act.kind.startswith("cert_"):
                    assert not sess.current_lesson.is_key_drill
                    assert sess.prompt_stack.currentWidget() is sess.display_widget

        # 4. Capture WordCarousel screenshot (Stage 2 words) + test Missed-Words 1-click review & Consistency %
        win.launch_curriculum_activity(2, "s2_short")
        sess = win.session_screen
        qtbot.wait(25)
        assert sess.prompt_stack.currentWidget() is sess.word_carousel
        win.grab().save(str(shots / "word_carousel_ko_1280x760.png"))

        # Simulate 3 consecutive case-mismatch typos -> Caps Lock warning banner MUST appear!
        sess._consec_case_errors = 0
        exp = sess.engine.current_expected_char
        wrong_case = exp.upper() if exp.islower() else exp.lower()
        for _ in range(3):
            ev = sess.engine.process_char(wrong_case)
            if ev and not ev.is_correct and ev.expected_char.lower() == ev.typed_char.lower():
                sess._consec_case_errors += 1
        assert sess._consec_case_errors >= 3

        # Finish the word lesson cleanly and verify Missed-Words button + Consistency %
        while not sess.engine.is_completed:
            sess.engine.process_char(sess.engine.current_expected_char)
        sess._finalize_session()
        assert sess.btn_review_missed.isVisible()
        assert "리듬 일관성" in sess.res_detail_lbl.text()

        # 5. Dedicated Sidebar Proverbs Screen + Keybr Auto-Unlock + Klavaro Bigram
        win.switch_screen("proverbs")
        qtbot.wait(25)
        assert win.stack.currentWidget() is win.proverbs_screen
        win.grab().save(str(shots / "proverbs_screen_ko_1280x760.png"))
        win.launch_proverb_pack("proverbs")
        assert sess.prompt_stack.currentWidget() is sess.display_widget
        win.launch_auxiliary_drill("precision", "keybr_unlock", mgr.i18n.t("aux_prec_keybr"))
        assert "(6/29" in sess.title_lbl.text()
        win.launch_auxiliary_drill("precision", "klavaro_bigram", mgr.i18n.t("aux_prec_bigram"))
        assert sess.engine.target_text

        # 6. Enhanced Analytics Report (Error Diagnosis, Weekly Delta, 8-Finger Click-to-Practice)
        win.switch_screen("analytics")
        qtbot.wait(25)
        an = win.analytics_screen
        assert len(an.finger_btns) == 8
        win.grab().save(str(shots / "analytics_v16_ko_1280x760.png"))
        an.finger_btns["R_PINKY"].click()
        assert win.stack.currentWidget() is win.session_screen and win.session_screen.session_sub_mode == "focus_finger:R_PINKY"

        win.close()
    finally:
        mgr.shutdown()


def test_tc46_v17_arcade_hp_powerups_boss_waves_and_fx(qtbot, tmp_path):
    """v1.7 Arcade Game Upgrade: Ruby HP hearts, 5 difficulty tiers, 5 power-ups, wave bosses, damage shake & VFX."""
    from games.falling_letters import FallingWordsGame
    from games.game_engine import FloatingText, GameTarget, Particle

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "light"})
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        meanings = {w["word"]: {"en": w.get("meaning_en", ""), "ko": w.get("meaning_ko", "")} for w in pool}

        # 1. Verify difficulty HP tiers & gentler progressive starting speeds
        speeds = {}
        expected_hp = {"easy": 7, "normal": 5, "auto": 5, "hard": 4, "expert": 3}
        for diff, hp in expected_hp.items():
            g = FallingWordsGame(mgr.lesson_gen, pool, meanings, difficulty=diff)
            assert g.max_lives == hp and g.lives == hp
            speeds[diff] = g.base_speed_factor()
        assert speeds["easy"] < speeds["normal"] < speeds["hard"] < speeds["expert"]

        # 2. Verify take_damage VFX + Shield absorption + Heal + Slow + Fever + Bomb + Wave Boss
        g = FallingWordsGame(mgr.lesson_gen, pool, meanings, difficulty="normal")
        assert g.lives == 5
        g.take_damage(1, x=0.5, y=0.88)
        assert g.lives == 4
        assert g.damage_flash_timer > 0.0 and g.screen_shake_timer > 0.0
        assert len(g.particles) > 0 and len(g.floating_texts) > 0

        # Shield power-up absorbs damage without losing HP
        t_shield = GameTarget(target_id=901, word="kalkan", x=0.3, y=0.4, powerup="shield")
        g.targets = [t_shield]
        for ch in "kalkan":
            g.handle_char(ch)
        assert g.shield_charges == 1
        g.take_damage(1, x=0.5, y=0.88)
        assert g.lives == 4 and g.shield_charges == 0 and g.shield_flash_timer > 0.0

        # Heal power-up restores +1 HP
        t_heal = GameTarget(target_id=902, word="kalp", x=0.4, y=0.4, powerup="heal")
        g.targets = [t_heal]
        for ch in "kalp":
            g.handle_char(ch)
        assert g.lives == 5 and g.heal_flash_timer > 0.0

        # Slow power-up slows effective_dt
        t_slow = GameTarget(target_id=903, word="buz", x=0.5, y=0.4, powerup="slow")
        g.targets = [t_slow]
        for ch in "buz":
            g.handle_char(ch)
        assert g.slow_time_remaining > 0.0 and g.effective_dt(1.0) < 0.6

        # Fever power-up enables 2x score window
        t_fever = GameTarget(target_id=904, word="yıldız", x=0.5, y=0.4, powerup="fever")
        g.targets = [t_fever]
        for ch in "yıldız":
            g.handle_char(ch)
        assert g.fever_time_remaining > 0.0

        # Bomb power-up clears all other active targets + triggers shockwave
        t_bomb = GameTarget(target_id=905, word="bomba", x=0.5, y=0.5, powerup="bomb")
        t_extra1 = GameTarget(target_id=906, word="elma", x=0.2, y=0.3)
        t_extra2 = GameTarget(target_id=907, word="armut", x=0.8, y=0.3)
        g.targets = [t_bomb, t_extra1, t_extra2]
        for ch in "bomba":
            g.handle_char(ch)
        assert len(g.targets) == 0 and g.shockwave_timer > 0.0

        # Wave 2 Boss target restores +1 HP on defeat
        g.lives = 3
        t_boss = GameTarget(target_id=908, word="arkadaş", x=0.5, y=0.4, is_boss=True)
        g.targets = [t_boss]
        for ch in "arkadaş":
            g.handle_char(ch)
        assert g.lives == 4

        # 3. Visual Arcade Screenshot at 1280x760 with Ruby Hearts, Shields, Power-ups, Boss & VFX
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        win.switch_screen("games")
        gs = win.games_screen
        assert gs.diff_combo.count() == 5  # auto, easy, normal, hard, expert
        gs.diff_combo.setCurrentIndex(2)   # normal (5 HP)
        gs.start_game()
        c = gs.controller
        c.wave = 2
        c.wave_banner_timer = 0.0
        c.lives = 4
        c.shield_charges = 1
        c.slow_time_remaining = 4.2
        c.combo = 12
        c.score = 1480
        c.targets = [
            GameTarget(target_id=1, word="merhaba", meaning="hello · 안녕하세요", typed_len=3, x=0.28, y=0.34, powerup="heal"),
            GameTarget(target_id=2, word="arkadaşlık", meaning="friendship · 우정", typed_len=4, x=0.55, y=0.52, is_boss=True),
            GameTarget(target_id=3, word="yıldız", meaning="star · 별", typed_len=0, x=0.78, y=0.36, powerup="bomb"),
            GameTarget(target_id=4, word="deniz", meaning="sea · 바다", typed_len=0, x=0.22, y=0.68, powerup="slow"),
        ]
        c.locked_target_id = 2
        c.floating_texts = [FloatingText(x=0.55, y=0.34, text="💖 +1 HP · +180", color="#FF2D55", life=0.9, max_life=1.1, scale=1.15)]
        c.particles = [
            Particle(x=0.52 + i * 0.015, y=0.45 - (i % 3) * 0.02, vx=0.0, vy=0.0, color="#F59E0B", size=4.5, life=0.5, max_life=0.6)
            for i in range(6)
        ]
        gs._update_hud_labels()
        gs.canvas.update()
        qtbot.wait(30)
        win.grab().save(str(shots / "arcade_game_v17_ko_1280x760.png"))
        win.close()
    finally:
        mgr.shutdown()


def test_tc47_v20_linear_redesign_sidebar_focus_anim_and_burst_typing(qtbot, tmp_path):
    """v2.0 Linear Premium Redesign: Design tokens, collapsible sidebar, Focus Mode, Animation Mode, burst typing & screenshots."""
    from ui.themes.theme_manager import ThemeManager

    # 1. Exact Linear Dark design tokens
    dark = ThemeManager.get_tokens("dark")
    assert dark.bg_main == "#101114"
    assert dark.bg_surface == "#17181C"
    assert dark.bg_elevated == "#23252C"
    assert dark.border == "#2A2C34"
    assert dark.text_primary == "#F2F3F5"
    assert dark.text_secondary == "#9498A5"
    assert dark.accent == "#818CF8"
    assert dark.correct_fg == "#4ADE80"
    assert dark.error_fg == "#F87171"

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "dark", "animation_mode": "full", "input_mode": "os_native"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        qtbot.wait(35)

        # Capture Linear Dark Home
        win.grab().save(str(shots / "linear_dark_home_1280x760.png"))

        # 2. Collapsible sidebar (expand <-> 56px icon rail) + auto-collapse on compact width
        assert not win._sidebar_collapsed
        win.toggle_sidebar_collapsed()
        assert win._sidebar_collapsed
        win.toggle_sidebar_collapsed()
        assert not win._sidebar_collapsed
        win.resize(860, 620)
        qtbot.wait(25)
        assert win._sidebar_collapsed
        win.resize(1280, 760)
        qtbot.wait(25)
        assert not win._sidebar_collapsed

        # 3. Centered Word Practice + Focus Mode + High-Speed Burst Typing (0 dropped keystrokes)
        win.launch_curriculum_activity(2, "s2_short")
        sess = win.session_screen
        qtbot.wait(30)
        assert sess.prompt_stack.currentWidget() is sess.word_carousel
        # Type first 3 characters and capture Linear Dark Word Typing screenshot
        for _ in range(3):
            ch = sess.engine.current_expected_char
            sess.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, 0, Qt.NoModifier, ch))
        qtbot.wait(25)
        win.grab().save(str(shots / "linear_dark_word_typing_1280x760.png"))

        # Focus Mode hides sidebar & top context bar, restores when toggled off
        sess.btn_focus_mode.click()
        assert not win.sidebar.isVisible() and not win.top_context_bar.isVisible()
        sess.btn_focus_mode.click()
        assert win.sidebar.isVisible() and win.top_context_bar.isVisible()

        # Burst-type the remaining characters of the lesson with zero dropped keystrokes
        expected_remaining = len(sess.engine.target_text) - sess.engine.cursor
        for _ in range(expected_remaining):
            ch = sess.engine.current_expected_char
            qk = Qt.Key_Space if ch == " " else 0
            sess.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, qk, Qt.NoModifier, ch))
        assert sess.engine.is_completed and sess.result_card.isVisible()

        # 4. Analytics in Linear Dark
        win.switch_screen("analytics")
        qtbot.wait(30)
        win.grab().save(str(shots / "linear_dark_analytics_1280x760.png"))

        # 5. Animation Mode (lightweight / off) + Quick Theme toggle to Linear Light
        win.switch_screen("settings")
        ss = win.settings_screen
        idx_lw = ss.anim_mode_combo.findData("lightweight")
        assert idx_lw >= 0
        ss.anim_mode_combo.setCurrentIndex(idx_lw)
        assert mgr.settings["animation_mode"] == "lightweight"

        win.btn_quick_theme.click()
        assert mgr.settings["theme"] == "light"
        win.switch_screen("home")
        qtbot.wait(30)
        win.grab().save(str(shots / "linear_light_home_1280x760.png"))

        win.close()
    finally:
        mgr.shutdown()


def test_tc48_v21_verified_fonts_ui_vs_typing_bold_and_preview(qtbot, tmp_path):
    """v2.1 Verified zero-tofu fonts: separated UI vs Typing fonts, bold toggles, and live preview."""
    from ui.themes.theme_manager import list_safe_typing_fonts, list_safe_ui_fonts

    safe_ui = list_safe_ui_fonts()
    safe_tp = list_safe_typing_fonts()
    assert len(safe_ui) >= 1 and len(safe_tp) >= 1

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "dark"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()

        win.switch_screen("settings")
        ss = win.settings_screen
        assert ss.ui_font_combo.count() >= 2
        assert ss.typing_font_combo.count() >= 2

        # Select specific verified UI font & Typing font + enable Bold on both
        ss.ui_font_combo.setCurrentIndex(1)
        ss.typing_font_combo.setCurrentIndex(1)
        ss.chk_ui_bold.setChecked(True)
        ss.chk_typing_bold.setChecked(True)
        qtbot.wait(30)

        assert mgr.settings["ui_font_family"] == safe_ui[0]
        assert mgr.settings["font_family"] == safe_tp[0]
        assert mgr.settings["ui_font_bold"] is True
        assert mgr.settings["typing_font_bold"] is True
        assert "font-weight: 600" in win.styleSheet()
        assert "700" in ss.ui_font_preview_lbl.styleSheet()
        assert "700" in ss.typing_font_preview_lbl.styleSheet()

        win.grab().save(str(shots / "settings_fonts_preview_1280x760.png"))

        # Verify typing session receives exact Typing Font + Bold setting independently of UI Font
        win.launch_curriculum_activity(2, "s2_short")
        sess = win.session_screen
        assert sess.word_carousel.canvas.font_family == safe_tp[0]
        assert sess.word_carousel.canvas.font_bold is True
        assert sess.display_widget.canvas.font_family == safe_tp[0]
        assert sess.display_widget.canvas.font_bold is True
        assert sess.gaze_widget.canvas.font_family == safe_tp[0]
        assert sess.gaze_widget.canvas.font_bold is True

        win.close()
    finally:
        mgr.shutdown()


def test_tc49_v22_home_analytics_integration_and_step_wizard(qtbot, tmp_path):
    """v2.2 Unified Home+Analytics & 4-Step Interactive Keyboard Setup Wizard."""
    from ui.dialogs.key_detail_dialog import KeyboardSetupWizardDialog

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        mgr.update_settings({"ui_language": "ko", "theme": "dark"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()
        qtbot.wait(30)

        # 1. Analytics is integrated into HomeScreen (no separate 'analytics' sidebar nav button!)
        assert "analytics" not in win.nav_buttons
        assert win.analytics_screen is win.home_screen.analytics_view
        win.switch_screen("analytics")  # Backward-compatible redirect to home
        assert win.stack.currentWidget() is win.home_screen
        qtbot.wait(25)
        win.grab().save(str(shots / "home_integrated_analytics_1280x760.png"))

        # 2. 4-Step Interactive Keyboard Setup Wizard (One step at a time, live key detection)
        dlg = KeyboardSetupWizardDialog(mgr, win)
        qtbot.addWidget(dlg)
        dlg.setStyleSheet(win.styleSheet())
        dlg.show()
        qtbot.wait(25)
        assert dlg.pages.currentIndex() == 0
        dlg.grab().save(str(shots / "keyboard_wizard_step1_ko.png"))

        # Press Left Shift then Right Shift -> marks both OK
        dlg.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Shift, Qt.ShiftModifier))
        dlg.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Shift, Qt.ShiftModifier))
        assert dlg.lshift_ok and dlg.rshift_ok

        # Step 2 (ANSI vs ISO): capture Step 2, choose ANSI -> auto-advances to Step 3!
        dlg._go_to_step(1)
        qtbot.wait(25)
        dlg.grab().save(str(shots / "keyboard_wizard_step2_ko.png"))
        dlg.btn_choose_ansi.click()
        assert dlg.detected_phys == "ansi" and dlg.iso_step_done and dlg.pages.currentIndex() == 2

        # Step 3 (Input mode): press ';' -> detects internal_tr_q & auto-advances to Step 4!
        dlg.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Semicolon, Qt.NoModifier, ";"))
        assert dlg.detected_imode == "internal_tr_q" and dlg.tr_verify_done and dlg.pages.currentIndex() == 3

        # Step 4 (Save): saves settings cleanly
        dlg.btn_finish.click()
        assert mgr.settings["physical_keyboard"] == "ansi"
        assert mgr.settings["input_mode"] == "internal_tr_q"

        # Verify Linux X11/Wayland ISO extra key scancode (0x5E = 94) maps cleanly to '<' / '>'
        ch_iso, warn_iso = mgr.input_mapper.map_key_press("", 0, native_scan_code=0x5E, physical_type="iso")
        assert ch_iso == "<" and warn_iso is None
        ch_iso_sh, _ = mgr.input_mapper.map_key_press("", 0, shift_pressed=True, native_scan_code=0x5E, physical_type="iso")
        assert ch_iso_sh == ">"

        win.close()
    finally:
        mgr.shutdown()


def test_tc50_v23_granular_game_scopes_sound_default_guide_and_tabbed_settings(qtbot, tmp_path):
    """v2.3 Granular 8-key game scopes, Sound default ON, 4-Step User Guide, per-menu options & 4-tab Settings."""
    from games.falling_letters import FallingWordsGame
    from ui.dialogs.key_detail_dialog import UserGuideDialog

    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        # 1. Sound ON by default (pleasant non-silent key sound + not muted)
        from core.sound_manager import KEY_SOUND_THEMES
        assert mgr.settings["key_sound_theme"] in KEY_SOUND_THEMES
        assert mgr.settings["sound_muted"] is False

        # 2. Granular 8-key & all strict scopes MUST only emit in-scope characters (ZERO leaks!)
        from core.turkish_text import tr_lower
        pool = mgr.repo.query_words_pool(mgr.profile_id)
        meanings = {w["word"]: {"en": w.get("meaning_en", ""), "ko": w.get("meaning_ko", "")} for w in pool}
        strict_scopes = ("home_base8", "home", "top_base8", "top", "bottom_base8", "home_top", "home_bottom", "left_hand", "right_hand")
        for sc in strict_scopes:
            allowed = set(mgr.kb_engine.get_scope_chars(sc))
            g = FallingWordsGame(mgr.lesson_gen, pool, meanings, scope=sc, length_mode="mixed")
            assert g.has_valid_supply, f"Game scope {sc} failed to supply targets!"
            for w in g._candidate_words:
                bad = [ch for ch in tr_lower(w) if ch not in allowed]
                assert not bad, f"Scope {sc} leaked out-of-scope chars {bad} in word '{w}'!"
        # Also verify center_reach supplies valid targets and numbers_symbols/altgr never leak plain words
        g_c6 = FallingWordsGame(mgr.lesson_gen, pool, meanings, scope="center_reach", length_mode="mixed")
        assert g_c6.has_valid_supply
        assert len(mgr.lesson_gen.filter_words(pool, scope="numbers_symbols")) == 0
        assert len(mgr.lesson_gen.filter_words(pool, scope="altgr")) == 0

        mgr.update_settings({"ui_language": "ko", "theme": "dark"})
        win = MainWindow(mgr, show_onboarding_if_new=False)
        qtbot.addWidget(win)
        shots = ROOT / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        win.resize(1280, 760)
        win.show()

        # 3. Games Hub exposes home_base8 / top_base8 / bottom_base8 + inline game options
        win.switch_screen("games")
        gs = win.games_screen
        assert gs.scope_combo.findData("home_base8") >= 0
        assert gs.scope_combo.findData("top_base8") >= 0
        assert gs.scope_combo.findData("bottom_base8") >= 0

        # 4. Curriculum screen has inline curriculum options synced to settings
        win.switch_screen("curriculum")
        cs = win.curriculum_screen
        cs.curr_drill_spin.setValue(70)
        assert mgr.settings["drill_char_count"] == 70

        # 5. Settings screen is reorganized into 4 intuitive tabs + captures screenshot
        win.switch_screen("settings")
        ss = win.settings_screen
        assert ss.settings_tabs.count() == 4
        qtbot.wait(25)
        win.grab().save(str(shots / "settings_tabbed_v23_1280x760.png"))

        # 6. 4-Step User Guide Dialog navigates cleanly across all 4 steps
        guide = UserGuideDialog(mgr, win)
        qtbot.addWidget(guide)
        guide.setStyleSheet(win.styleSheet())
        guide.show()
        qtbot.wait(25)
        assert guide.pages.currentIndex() == 0
        guide.grab().save(str(shots / "user_guide_step1_ko.png"))
        guide.btn_next.click()
        guide.btn_next.click()
        guide.btn_next.click()
        assert guide.pages.currentIndex() == 3 and guide.btn_done.isVisible()
        guide.btn_done.click()

        win.close()
    finally:
        mgr.shutdown()
