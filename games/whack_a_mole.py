"""Game 5: Whack-a-Mole (두더지 잡기) — Visual target recognition & initial keystroke reaction training."""

from __future__ import annotations

from games.game_engine import BaseGameController, GameTarget


class WhackAMoleGame(BaseGameController):
    """
    Targets pop up on a clean 3x3 grid with fair length-scaled lifetimes (`ttl_sec`).
    Specifically trains target scanning and immediate keystroke reaction speed (`avg_target_reaction_ms`).
    """

    GAME_TYPE = "whack_a_mole"

    GRID_COORDS = [
        (0.22, 0.24), (0.50, 0.24), (0.78, 0.24),
        (0.22, 0.52), (0.50, 0.52), (0.78, 0.52),
        (0.22, 0.80), (0.50, 0.80), (0.78, 0.80),
    ]

    def urgency_score(self, target: GameTarget):
        # Target closest to expiring gets priority on same-initial tie
        rem = (target.spawned_ts + target.ttl_sec) - self.elapsed_sec
        return (-rem, -target.target_id)

    def update_world(self, dt_sec: float) -> None:
        eff_dt = self.effective_dt(dt_sec)
        self._spawn_cooldown -= eff_dt
        max_active = 3 if self.difficulty in ("easy", "normal") else 4
        if self._spawn_cooldown <= 0.0 and len(self.targets) < max_active:
            used_lanes = {t.lane for t in self.targets}
            free_lanes = [i for i in range(9) if i not in used_lanes]
            if free_lanes:
                slot = self.rng.choice(free_lanes)
                gx, gy = self.GRID_COORDS[slot]
                base_ttl = 4.8 if self.length_mode == "single_char" else 6.8
                self.spawn_target(x=gx, y=gy, speed=0.0, ttl_sec=base_ttl, lane=slot)
                self._spawn_cooldown = max(0.65, 1.55 / self.base_speed_factor())

        survivors = []
        for t in self.targets:
            if (self.elapsed_sec - t.spawned_ts) >= t.ttl_sec:
                self.take_damage(1, t.x, t.y)
                if self.locked_target_id == t.target_id:
                    self.locked_target_id = None
            else:
                survivors.append(t)
        self.targets = survivors
