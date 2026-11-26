"""Game 2: Space Shooter (우주 슈팅) — Continuous typing flow & streak combo retention."""

from __future__ import annotations

from typing import List, Tuple
from games.game_engine import BaseGameController, GameTarget


class SpaceShooterGame(BaseGameController):
    """
    Minimal geometric ships approach smoothly; completing words fires a clean laser pulse.
    Rewards sustained error-free combo multipliers without distracting explosions.
    """

    GAME_TYPE = "space_shooter"

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.laser_beams: List[Tuple[float, float, float]] = []  # (target_x, target_y, ttl_sec)

    def update_world(self, dt_sec: float) -> None:
        self.laser_beams = [(lx, ly, ttl - dt_sec) for lx, ly, ttl in self.laser_beams if ttl - dt_sec > 0]
        self._spawn_cooldown -= dt_sec
        if self._spawn_cooldown <= 0.0 and len(self.targets) < 5:
            lane = self.rng.randint(0, 4)
            x_pos = 0.15 + lane * 0.175
            self.spawn_target(x=x_pos, y=0.06, speed=0.095, lane=lane)
            self._spawn_cooldown = max(0.85, 1.9 / self.base_speed_factor())

        survivors = []
        for t in self.targets:
            t.y += t.speed * dt_sec
            if t.y >= 0.88:
                self.lives -= 1
                self.combo = 0
                if self.locked_target_id == t.target_id:
                    self.locked_target_id = None
            else:
                survivors.append(t)
        self.targets = survivors

    def on_word_completed(self, target: GameTarget) -> None:
        # Extra combo streak bonus unique to Space Shooter
        self.score += min(150, self.combo * 5)
        self.laser_beams.append((target.x, target.y, 0.18))
