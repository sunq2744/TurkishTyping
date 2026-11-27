"""Game 3: Balloon Pop (풍선 터뜨리기) — Accuracy-first training with gentle, bounded expansion on typo."""

from __future__ import annotations

from typing import Optional
from games.game_engine import BaseGameController, GameTarget


class BalloonPopGame(BaseGameController):
    """
    Balloons float upward from bottom to top.
    - Emphasizes clean, error-free typing.
    - On typo, the active balloon gently expands (+0.10 scale, capped at 1.40x so it never blocks the screen)
      and drifts slightly faster rather than applying harsh instant-fail penalties.
    """

    GAME_TYPE = "balloon_pop"

    def urgency_score(self, target: GameTarget):
        # Rising balloons: smaller `y` is closer to top ceiling!
        return (-target.y, -target.target_id)

    def update_world(self, dt_sec: float) -> None:
        eff_dt = self.effective_dt(dt_sec)
        self._spawn_cooldown -= eff_dt
        if self._spawn_cooldown <= 0.0 and len(self.targets) < 5:
            x_pos = self.rng.uniform(0.16, 0.84)
            self.spawn_target(x=x_pos, y=0.90, speed=0.086)
            self._spawn_cooldown = max(1.0, 2.2 / self.base_speed_factor())

        survivors = []
        for t in self.targets:
            t.y -= t.speed * eff_dt
            if t.y <= 0.12:
                self.take_damage(1, t.x, 0.14)
                if self.locked_target_id == t.target_id:
                    self.locked_target_id = None
            else:
                survivors.append(t)
        self.targets = survivors

    def on_typo(self, target: Optional[GameTarget]) -> None:
        if target is not None:
            target.scale = min(1.40, round(target.scale + 0.10, 2))
            target.speed = min(0.22, target.speed * 1.08)

    def on_word_completed(self, target: GameTarget) -> None:
        if target.mistakes_on_word == 0:
            self.score += 35  # Precision bonus
