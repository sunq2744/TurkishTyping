"""Game 1: Falling Words (낙하 타자) — Speed & time-pressure adaptation training."""

from __future__ import annotations

from games.game_engine import BaseGameController, GameTarget


class FallingWordsGame(BaseGameController):
    """Words descend smoothly from top to bottom baseline; length-fair speed scaling."""

    GAME_TYPE = "falling_letters"

    def update_world(self, dt_sec: float) -> None:
        eff_dt = self.effective_dt(dt_sec)
        self._spawn_cooldown -= eff_dt
        max_concurrent = 4 if self.difficulty == "easy" else (6 if self.difficulty == "expert" else 5)
        if self._spawn_cooldown <= 0.0 and len(self.targets) < max_concurrent:
            x_pos = self.rng.uniform(0.14, 0.86)
            self.spawn_target(x=x_pos, y=0.10, speed=0.105)
            self._spawn_cooldown = max(0.85, 2.05 / self.base_speed_factor())

        survivors = []
        for t in self.targets:
            t.y += t.speed * eff_dt
            if t.y >= 0.92:
                self.take_damage(1, t.x, 0.90)
                if self.locked_target_id == t.target_id:
                    self.locked_target_id = None
            else:
                survivors.append(t)
        self.targets = survivors
