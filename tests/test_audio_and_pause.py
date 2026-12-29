"""Automated verification tests for real audio playback, per-channel volume scaling, and pause overlay."""

from __future__ import annotations

import array
import time
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

from core.lesson_generator import GeneratedLesson
from core.session_manager import AppSessionManager
from core.sound_manager import ERROR_SOUND_THEMES, KEY_SOUND_THEMES, SoundManager
from ui.screens.typing_session_screen import TypingSessionScreen


def test_sound_manager_real_playback_and_scaling(tmp_path: Path) -> None:
    sm = SoundManager(tmp_path / "sounds")

    # 1. Verify ALL 30 keystroke themes and ALL 30 error themes pass real OS playback self-test
    assert len(KEY_SOUND_THEMES) == 30
    assert len(ERROR_SOUND_THEMES) == 30
    for theme in KEY_SOUND_THEMES:
        ok, info = sm.verify_playback(key=f"key_{theme}", volume_pct=80)
        assert ok, f"Audio playback verification failed for key_{theme}: {info}"
        assert sm.last_error is None
    for eth in ERROR_SOUND_THEMES:
        ok, info = sm.verify_playback(key=f"err_{eth}", volume_pct=70)
        assert ok, f"Audio playback verification failed for err_{eth}: {info}"
        assert sm.last_error is None
    time.sleep(0.05)

    # 2. Verify 0% volume suppresses playback cleanly and 50% scales PCM amplitude by half
    assert sm.play_key("clack_abs", volume=0) is False
    assert sm.play_sfx("error", enabled=True, volume=0) is False

    w100 = sm._get_scaled_wav("key_clack_abs", 100)
    w50 = sm._get_scaled_wav("key_clack_abs", 50)
    assert w100 and w50
    p100 = array.array("h")
    p100.frombytes(w100[44:])
    p50 = array.array("h")
    p50.frombytes(w50[44:])
    ratio = max(abs(x) for x in p50) / max(abs(x) for x in p100)
    assert 0.48 <= ratio <= 0.52


def test_pause_overlay_visibility_and_space_resume(qtbot, tmp_path: Path) -> None:
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        screen = TypingSessionScreen(mgr)
        qtbot.addWidget(screen)
        screen.resize(1024, 680)
        screen.show()
        lesson = GeneratedLesson(
            ok=True,
            target_text="merhaba dünya",
            words=["merhaba", "dünya"],
            active_chars=set("merhabadüny"),
            is_key_drill=False,
        )
        screen.start_session("Test", lesson, mode="free", sub_mode="words")
        assert not screen.pause_overlay.isVisible()

        # Pause -> translucent overlay must be visible with Space resume hint
        screen.toggle_pause()
        assert screen.engine is not None and screen.engine.is_paused
        assert screen.pause_overlay.isVisible()
        assert "Space" in screen.pause_hint_lbl.text() or "스페이스" in screen.pause_hint_lbl.text()

        # Press Space -> resumes session and hides overlay immediately
        ev_space = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Space, Qt.NoModifier, " ")
        screen.keyPressEvent(ev_space)
        assert not screen.engine.is_paused
        assert not screen.pause_overlay.isVisible()
    finally:
        mgr.db.close()
