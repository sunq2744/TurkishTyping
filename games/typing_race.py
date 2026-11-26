"""Game 4: Typing Race (타자 레이싱) — Sustained typing pace & past best Ghost competition."""

from __future__ import annotations

from typing import Optional
from games.game_engine import BaseGameController, GameTarget


class TypingRaceGame(BaseGameController):
    """
    Pure typing pace race (no arrow keys or mouse steering required).
    - Keeps a queue of upcoming track words so the user maintains steady rhythm.
    - Competes directly against the user's past best ghost record (`ghost_timeline`) under the same condition.
    """

    GAME_TYPE = "typing_race"

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.goal_chars: int = max(80, int((self.duration_sec or 60) * 3.2))
        self.player_progress: float = 0.0   # 0.0 .. 1.0
        self.ghost_progress: float = 0.0    # 0.0 .. 1.0
        self.current_speed_kph: float = 0.0
        self._ensure_queue()

    def _ensure_queue(self) -> None:
        while len(self.targets) < 3 and self.has_valid_supply:
            idx = len(self.targets)
            t = self.spawn_target(x=0.25 + idx * 0.25, y=0.55, speed=0.0)
            if t and self.locked_target_id is None:
                self.locked_target_id = t.target_id

    def update_world(self, dt_sec: float) -> None:
        self._ensure_queue()
        # Smooth speed decay when idle
        self.current_speed_kph = max(0.0, self.current_speed_kph - 25.0 * dt_sec)
        self.player_progress = min(1.0, self.correct_keystrokes / max(1, self.goal_chars))

        # Interpolate ghost car position from past best timeline under identical condition
        sec_idx = int(self.elapsed_sec)
        if self.ghost_timeline:
            if sec_idx < len(self.ghost_timeline):
                ghost_chars = self.ghost_timeline[sec_idx]
            else:
                ghost_chars = self.ghost_timeline[-1]
            self.ghost_progress = min(1.0, ghost_chars / max(1, self.goal_chars))
        else:
            # Default steady pacer when no past record exists yet
            pacer_cps = 2.2 * self.base_speed_factor()
            self.ghost_progress = min(1.0, (self.elapsed_sec * pacer_cps) / max(1, self.goal_chars))

        if self.duration_sec > 0 and self.player_progress >= 1.0:
            # Finished track early -> time bonus!
            remaining = max(0.0, self.duration_sec - self.elapsed_sec)
            self.score += int(remaining * 12)
            self.is_over = True

    def on_correct_char(self, target: GameTarget) -> None:
        self.current_speed_kph = min(180.0, self.current_speed_kph + 18.0)

    def on_word_completed(self, target: GameTarget) -> None:
        self._ensure_queue()
        # Reposition queue smoothly and auto-focus next word for seamless pace
        for idx, t in enumerate(self.targets):
            t.x = 0.25 + idx * 0.25
        if self.targets:
            self.locked_target_id = self.targets[0].target_id

    def on_typo(self, target: Optional[GameTarget]) -> None:
        self.current_speed_kph = max(0.0, self.current_speed_kph - 22.0)
