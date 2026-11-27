"""Unified real-time typing evaluation engine shared across lessons, tests, and games."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from core.turkish_text import normalize_tr, tr_lower


MAX_VALID_IKI_MS = 5000.0  # Clip idle pauses above 5s from per-char reaction samples


@dataclass
class KeystrokeEvent:
    """Single evaluated keystroke record."""
    index: int
    expected_char: str
    typed_char: str
    is_correct: bool
    reaction_ms: Optional[float]
    prev_char: Optional[str] = None


@dataclass
class SessionMetrics:
    """Consistent metrics summary emitted at any point or end of a session."""
    wpm: float
    cpm: float
    total_keystrokes: int
    correct_keystrokes: int
    error_keystrokes: int
    correction_count: int
    first_accuracy: float
    final_accuracy: float
    active_ms: float
    paused_ms: float
    is_completed: bool
    prompt_hash: str
    char_events: List[KeystrokeEvent] = field(default_factory=list)
    keystroke_accuracy: float = 100.0
    error_rate: float = 0.0
    consistency_pct: float = 100.0


class TypingEngine:
    """
    Shared typing engine.
    - Evaluates ONLY `target_text` (translations/glosses are never passed into target_text).
    - Supports 'accuracy_first' (blocks cursor on error until right key or backspace)
      and 'speed_first' (advances cursor while marking error; Backspace corrects).
    - Cleanly excludes paused / window-deactivated intervals from active time & reaction times.
    """

    def __init__(
        self,
        target_text: str,
        mode: str = "accuracy_first",
        time_limit_sec: Optional[int] = None,
    ) -> None:
        self.target_text: str = normalize_tr(target_text)
        self.mode: str = mode if mode in ("accuracy_first", "speed_first") else "accuracy_first"
        self.time_limit_sec: Optional[int] = time_limit_sec
        self.prompt_hash: str = hashlib.sha256(self.target_text.encode("utf-8")).hexdigest()[:16]

        self.reset()

    def reset(self) -> None:
        self.cursor: int = 0
        self.typed_buffer: List[str] = []
        self.position_first_attempt: Dict[int, bool] = {}
        self.blocked_on_error: bool = False
        self.last_wrong_char: Optional[str] = None

        self.total_keystrokes: int = 0
        self.correct_keystrokes: int = 0
        self.error_keystrokes: int = 0
        self.correction_count: int = 0

        self.started_ts: Optional[float] = None
        self.ended_ts: Optional[float] = None
        self.last_input_ts: Optional[float] = None
        self.is_paused: bool = False
        self.pause_started_ts: Optional[float] = None
        self.accumulated_paused_ms: float = 0.0

        self.events: List[KeystrokeEvent] = []

    @property
    def current_expected_char(self) -> Optional[str]:
        if self.cursor < len(self.target_text):
            return self.target_text[self.cursor]
        return None

    @property
    def is_completed(self) -> bool:
        if self.ended_ts is not None:
            return True
        return len(self.target_text) > 0 and self.cursor >= len(self.target_text) and not self.blocked_on_error

    def pause(self, now: Optional[float] = None) -> None:
        """Pause session timer (e.g. Esc or window focus lost)."""
        if self.started_ts is None or self.ended_ts is not None or self.is_paused:
            return
        t = now if now is not None else time.perf_counter()
        self.is_paused = True
        self.pause_started_ts = t

    def resume(self, now: Optional[float] = None) -> None:
        """Resume session timer and reset inter-keystroke reference so pause duration isn't counted as reaction time."""
        if not self.is_paused:
            return
        t = now if now is not None else time.perf_counter()
        if self.pause_started_ts is not None:
            self.accumulated_paused_ms += max(0.0, (t - self.pause_started_ts) * 1000.0)
        self.is_paused = False
        self.pause_started_ts = None
        self.last_input_ts = t

    def finish(self, now: Optional[float] = None) -> SessionMetrics:
        """Force-complete session (e.g. timer expired)."""
        t = now if now is not None else time.perf_counter()
        if self.is_paused:
            self.resume(t)
        if self.started_ts is not None and self.ended_ts is None:
            self.ended_ts = t
        return self.get_metrics(t)

    def handle_backspace(self, now: Optional[float] = None) -> bool:
        """Handle Backspace correction. Returns True if state changed."""
        if self.is_paused or self.ended_ts is not None:
            return False
        t = now if now is not None else time.perf_counter()
        self.last_input_ts = t

        if self.mode == "accuracy_first":
            if self.blocked_on_error:
                self.blocked_on_error = False
                self.last_wrong_char = None
                self.correction_count += 1
                return True
            if self.cursor > 0:
                self.cursor -= 1
                if self.typed_buffer:
                    self.typed_buffer.pop()
                self.correction_count += 1
                return True
            return False

        # speed_first mode
        if self.cursor > 0 and self.typed_buffer:
            prev_typed = self.typed_buffer.pop()
            prev_expected = self.target_text[self.cursor - 1]
            self.cursor -= 1
            if prev_typed != prev_expected:
                self.correction_count += 1
            return True
        return False

    def process_char(self, typed_char: str, now: Optional[float] = None) -> Optional[KeystrokeEvent]:
        """Evaluate a single typed character at current cursor."""
        if not typed_char or self.is_paused or self.is_completed:
            return None

        typed_char = normalize_tr(typed_char)
        t = now if now is not None else time.perf_counter()

        if self.started_ts is None:
            self.started_ts = t
            reaction_ms: Optional[float] = None
        else:
            if self.last_input_ts is not None:
                delta_ms = max(0.0, (t - self.last_input_ts) * 1000.0)
                reaction_ms = delta_ms if delta_ms <= MAX_VALID_IKI_MS else None
            else:
                reaction_ms = None
        self.last_input_ts = t

        # Check time limit expiry before accepting
        if self.time_limit_sec and self.get_active_ms(t) >= self.time_limit_sec * 1000.0:
            self.ended_ts = t
            return None

        expected = self.target_text[self.cursor]
        prev_expected = self.target_text[self.cursor - 1] if self.cursor > 0 else None
        is_correct = (typed_char == expected)

        self.total_keystrokes += 1
        if self.cursor not in self.position_first_attempt:
            self.position_first_attempt[self.cursor] = is_correct

        ev = KeystrokeEvent(
            index=self.cursor,
            expected_char=expected,
            typed_char=typed_char,
            is_correct=is_correct,
            reaction_ms=reaction_ms,
            prev_char=prev_expected,
        )
        self.events.append(ev)

        if is_correct:
            self.correct_keystrokes += 1
            if self.mode == "accuracy_first":
                if self.blocked_on_error:
                    self.correction_count += 1
                self.blocked_on_error = False
                self.last_wrong_char = None
                self.typed_buffer.append(typed_char)
                self.cursor += 1
            else:
                self.typed_buffer.append(typed_char)
                self.cursor += 1
        else:
            self.error_keystrokes += 1
            if self.mode == "accuracy_first":
                self.blocked_on_error = True
                self.last_wrong_char = typed_char
            else:
                self.typed_buffer.append(typed_char)
                self.cursor += 1

        if self.cursor >= len(self.target_text) and not self.blocked_on_error:
            self.ended_ts = t

        return ev

    def get_active_ms(self, now: Optional[float] = None) -> float:
        if self.started_ts is None:
            return 0.0
        end_ref = self.ended_ts if self.ended_ts is not None else (now if now is not None else time.perf_counter())
        paused_extra = 0.0
        if self.is_paused and self.pause_started_ts is not None and self.ended_ts is None:
            paused_extra = max(0.0, (end_ref - self.pause_started_ts) * 1000.0)
        raw_ms = max(0.0, (end_ref - self.started_ts) * 1000.0)
        return max(0.0, raw_ms - self.accumulated_paused_ms - paused_extra)

    def get_metrics(self, now: Optional[float] = None) -> SessionMetrics:
        active_ms = self.get_active_ms(now)
        minutes = active_ms / 60000.0
        # Instant yet realistic speed feedback even on the very first keystroke (before 2nd key delta arrives)
        if self.correct_keystrokes <= 0:
            effective_minutes = 0.0
        elif self.correct_keystrokes == 1 and active_ms < 450.0:
            effective_minutes = max(minutes, 0.50 / 60.0)
        else:
            effective_minutes = max(minutes, 1.0 / 240.0)

        cpm = (self.correct_keystrokes / effective_minutes) if effective_minutes > 0 else 0.0
        wpm = ((self.correct_keystrokes / 5.0) / effective_minutes) if effective_minutes > 0 else 0.0

        attempted_positions = len(self.position_first_attempt)
        if attempted_positions > 0:
            first_hits = sum(1 for ok in self.position_first_attempt.values() if ok)
            first_acc = (first_hits / attempted_positions) * 100.0
        else:
            first_acc = 100.0

        if self.total_keystrokes > 0:
            keystroke_acc = (self.correct_keystrokes / self.total_keystrokes) * 100.0
            err_rate = (self.error_keystrokes / self.total_keystrokes) * 100.0
        else:
            keystroke_acc = 100.0
            err_rate = 0.0

        # In accuracy_first mode, wrong chars block cursor and never enter typed_buffer,
        # so final_accuracy MUST reflect real keystroke accuracy (never falsely stuck at 100%!).
        if self.mode == "accuracy_first":
            final_acc = keystroke_acc
        elif len(self.typed_buffer) > 0:
            matched = sum(
                1 for idx, ch in enumerate(self.typed_buffer)
                if idx < len(self.target_text) and ch == self.target_text[idx]
            )
            final_acc = (matched / len(self.typed_buffer)) * 100.0
        elif self.total_keystrokes > 0:
            final_acc = keystroke_acc
        else:
            final_acc = 100.0

        # Compute Rhythm Consistency % from inter-keystroke intervals (IKI CV)
        ikis = [ev.reaction_ms for ev in self.events if ev.is_correct and ev.reaction_ms is not None and 25.0 <= ev.reaction_ms <= 2500.0]
        if len(ikis) >= 3:
            mean_iki = sum(ikis) / len(ikis)
            if mean_iki > 0:
                var = sum((x - mean_iki) ** 2 for x in ikis) / len(ikis)
                cv = (var ** 0.5) / mean_iki
                consistency_pct = max(0.0, min(100.0, (1.0 - min(1.0, cv)) * 100.0))
            else:
                consistency_pct = 100.0
        else:
            consistency_pct = 100.0

        return SessionMetrics(
            wpm=round(wpm, 2),
            cpm=round(cpm, 2),
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
            error_keystrokes=self.error_keystrokes,
            correction_count=self.correction_count,
            first_accuracy=round(first_acc, 2),
            final_accuracy=round(final_acc, 2),
            active_ms=round(active_ms, 1),
            paused_ms=round(self.accumulated_paused_ms, 1),
            is_completed=self.is_completed,
            prompt_hash=self.prompt_hash,
            char_events=list(self.events),
            keystroke_accuracy=round(keystroke_acc, 2),
            error_rate=round(err_rate, 2),
            consistency_pct=round(consistency_pct, 2),
        )
