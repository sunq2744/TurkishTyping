"""Game 1: Falling Words (낙하 타자) — Speed & time-pressure adaptation training."""

from __future__ import annotations

from games.game_engine import BaseGameController, GameTarget


class FallingWordsGame(BaseGameController):
    """Words descend smoothly from top to bottom baseline; length-fair speed scaling."""

    GAME_TYPE = "falling_letters"

    def update_world(self, dt_sec: float) -> None:
        self._spawn_cooldown -= dt_sec
        max_concurrent = 5 if self.difficulty != "easy" else 3
        if self._spawn_cooldown <= 0.0 and len(self.targets) < max_concurrent:
            x_pos = self.rng.uniform(0.14, 0.86)
            self.spawn_target(x=x_pos, y=0.04, speed=0.115)
            self._spawn_cooldown = max(0.75, 1.85 / self.base_speed_factor())

        survivors = []
        for t in self.targets:
            t.y += t.speed * dt_sec
            if t.y >= 0.92:
                self.lives -= 1
                self.combo = 0
                if self.locked_target_id == t.target_id:
                    self.locked_target_id = None
            else:
                survivors.append(t)
        self.targets = survivors
