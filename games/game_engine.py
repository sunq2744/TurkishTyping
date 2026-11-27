"""Shared 2D typing game engine: word supply, first-char target lock-on, fair timing, unified mastery."""

from __future__ import annotations

from dataclasses import dataclass, field
import random
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from core.lesson_generator import LessonGenerator
from core.reaction_analyzer import ReactionAnalyzer
from core.turkish_text import normalize_tr, tr_lower
from core.typing_engine import KeystrokeEvent, SessionMetrics


@dataclass
class Particle:
    """Lightweight 2D arcade particle (normalized 0..1 coordinates)."""
    x: float
    y: float
    vx: float
    vy: float
    color: str
    size: float
    life: float
    max_life: float


@dataclass
class FloatingText:
    """Floating score / combo / power-up callout."""
    x: float
    y: float
    text: str
    color: str
    life: float
    max_life: float
    scale: float = 1.0


@dataclass
class GameTarget:
    """Active word/char entity on the 2D canvas."""
    target_id: int
    word: str
    meaning: str = ""
    typed_len: int = 0
    x: float = 0.5          # normalized 0.0 .. 1.0
    y: float = 0.0          # normalized 0.0 .. 1.0
    speed: float = 0.12     # normalized units / sec
    spawned_ts: float = 0.0
    ttl_sec: float = 8.0
    scale: float = 1.0      # used gently by Balloon Pop on error (bounded <= 1.48)
    lane: int = 0
    mistakes_on_word: int = 0
    powerup: str = ""       # '', 'heal', 'slow', 'bomb', 'shield', 'fever'
    is_boss: bool = False
    shake_timer: float = 0.0

    @property
    def completed_part(self) -> str:
        return self.word[: self.typed_len]

    @property
    def current_char(self) -> str:
        return self.word[self.typed_len] if self.typed_len < len(self.word) else ""

    @property
    def remaining_part(self) -> str:
        return self.word[self.typed_len + 1 :] if self.typed_len < len(self.word) else ""

    @property
    def is_done(self) -> bool:
        return self.typed_len >= len(self.word)


class BaseGameController:
    """
    Common logic shared by all 5 games:
    - Uses identical word filtering & profile `excluded_words` via `words_pool`.
    - Supports 'single_char', 'short' (2-4), 'medium' (5-7), 'long' (8+), 'mixed'.
    - First-letter lock-on; ties broken deterministically by `urgency_key` (closest to deadline/baseline).
    - Fair word-length time scaling so long words do not unfairly penalize beginners.
    - Emits unified `SessionMetrics` so all game typing feeds character mastery & confusion analysis!
    """

    GAME_TYPE = "base"

    def __init__(
        self,
        lesson_gen: LessonGenerator,
        words_pool: List[Dict[str, Any]],
        word_meanings: Dict[str, Dict[str, str]],
        char_stats_map: Optional[Dict[str, Dict[str, Any]]] = None,
        length_mode: str = "mixed",         # 'single_char', 'short', 'medium', 'long', 'mixed'
        scope: str = "full",
        difficulty: str = "normal",         # 'easy', 'normal', 'hard', 'auto'
        duration_sec: int = 60,             # 30, 60, 180, 300, 0 (unlimited)
        meaning_mode: str = "en",           # 'off', 'en', 'ko', 'en_ko'
        custom_chars: Optional[Set[str]] = None,
        bottom_min_ratio: float = 0.50,
        ghost_timeline: Optional[List[float]] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.lesson_gen = lesson_gen
        self.words_pool = words_pool
        self.word_meanings = word_meanings
        self.char_stats_map = char_stats_map or {}
        self.length_mode = length_mode
        self.scope = scope
        self.difficulty = difficulty
        self.duration_sec = duration_sec
        self.meaning_mode = meaning_mode
        self.custom_chars = custom_chars
        self.bottom_min_ratio = bottom_min_ratio
        self.ghost_timeline = ghost_timeline or []
        self.rng = rng or random.Random()

        self.condition_key = f"{self.GAME_TYPE}|{length_mode}|{scope}|{difficulty}|{duration_sec}"
        self._candidate_words: List[str] = self._prepare_word_supply()

        self.targets: List[GameTarget] = []
        self.locked_target_id: Optional[int] = None
        self._next_id = 1

        self.score: int = 0
        self.words_cleared: int = 0
        self.combo: int = 0
        self.max_combo: int = 0
        hp_by_diff = {"easy": 7, "normal": 5, "auto": 5, "hard": 4, "expert": 3}
        self.max_lives: int = hp_by_diff.get(self.difficulty, 5)
        self.lives: int = self.max_lives
        self.shield_charges: int = 0

        # Arcade Wave, Power-Up & Visual Juice State
        self.wave: int = 1
        self.wave_banner_timer: float = 1.6
        self._boss_spawned_for_wave: int = 1
        self.slow_time_remaining: float = 0.0
        self.fever_time_remaining: float = 0.0
        self.damage_flash_timer: float = 0.0
        self.heal_flash_timer: float = 0.0
        self.shield_flash_timer: float = 0.0
        self.screen_shake_timer: float = 0.0
        self.shockwave_timer: float = 0.0
        self.shockwave_origin: Tuple[float, float] = (0.5, 0.5)
        self.particles: List[Particle] = []
        self.floating_texts: List[FloatingText] = []

        self.total_keystrokes: int = 0
        self.correct_keystrokes: int = 0
        self.error_keystrokes: int = 0
        self.events: List[KeystrokeEvent] = []
        self.word_outcomes: List[Tuple[str, bool]] = []
        self.reaction_analyzer = ReactionAnalyzer()

        self.elapsed_sec: float = 0.0
        self.active_typing_sec: float = 0.0
        self.paused: bool = False
        self.is_over: bool = False
        self._last_key_ts: Optional[float] = None
        self._spawn_cooldown: float = 0.0
        self.progress_timeline: List[float] = []
        self._timeline_accum: float = 0.0

    def _prepare_word_supply(self) -> List[str]:
        if self.length_mode == "single_char":
            # In single-char mode, even pure bottom-row (`zxcvbnmöç`) is directly selectable!
            chars = self.lesson_gen.kb.get_scope_chars(self.scope, self.custom_chars)
            return chars if chars else list("asdfghjklşi")

        res = self.lesson_gen.generate_word_lesson(
            words_pool=self.words_pool,
            scope=self.scope,
            length_filter=self.length_mode,
            custom_chars=self.custom_chars,
            bottom_min_ratio=self.bottom_min_ratio,
            char_stats_map=self.char_stats_map,
            word_count=120,
            min_required_unique=1,
        )
        if res.ok and res.words:
            return res.words
        # For narrow granular key-position scopes (e.g. 8-key rows or center 6-key), fall back to single-char targets
        if self.scope in ("home_base8", "top_base8", "bottom_base8", "center_reach", "right_pinky_ext"):
            chars = self.lesson_gen.kb.get_scope_chars(self.scope, self.custom_chars)
            if chars:
                return chars
        # Otherwise do NOT invent fake strings
        return []

    @property
    def has_valid_supply(self) -> bool:
        return len(self._candidate_words) > 0

    def format_meaning(self, word: str) -> str:
        if self.meaning_mode == "off":
            return ""
        m = self.word_meanings.get(word) or self.word_meanings.get(tr_lower(word))
        if not m:
            return ""
        en, ko = m.get("en", ""), m.get("ko", "")
        if self.meaning_mode == "en":
            return en
        if self.meaning_mode == "ko":
            return ko
        if self.meaning_mode == "en_ko":
            return " · ".join(p for p in (en, ko) if p)
        return ""

    def base_speed_factor(self) -> float:
        """Gentler, fair starting speeds per difficulty tier that ramp up smoothly with Wave progression."""
        wave_mul = min(1.50, 1.0 + (self.wave - 1) * 0.07)
        if self.difficulty == "easy":
            return 0.56 * wave_mul
        if self.difficulty == "hard":
            return 1.02 * wave_mul
        if self.difficulty == "expert":
            return 1.26 * wave_mul
        if self.difficulty == "auto":
            acc = self.correct_keystrokes / max(1, self.total_keystrokes)
            dyn = max(0.56, min(1.22, 0.66 + (self.combo * 0.009) + (acc - 0.90) * 0.6))
            return dyn * wave_mul
        return 0.76 * wave_mul  # 'normal' — fairer starting pace!

    def effective_dt(self, dt_sec: float) -> float:
        """Slow-Time power-up slows all enemy/target motion by 52% cleanly."""
        return dt_sec * (0.48 if self.slow_time_remaining > 0.0 else 1.0)

    def spawn_particles(self, x: float, y: float, color: str, count: int = 12) -> None:
        for _ in range(count):
            ang = self.rng.uniform(0.0, 6.28318)
            spd = self.rng.uniform(0.08, 0.32)
            import math
            self.particles.append(
                Particle(
                    x=x, y=y,
                    vx=math.cos(ang) * spd, vy=math.sin(ang) * spd - 0.05,
                    color=color, size=self.rng.uniform(3.0, 6.5),
                    life=self.rng.uniform(0.32, 0.62), max_life=0.62,
                )
            )
        if len(self.particles) > 140:
            self.particles = self.particles[-140:]

    def add_floating_text(self, x: float, y: float, text: str, color: str, scale: float = 1.0) -> None:
        self.floating_texts.append(FloatingText(x=x, y=y, text=text, color=color, life=0.95, max_life=0.95, scale=scale))
        if len(self.floating_texts) > 24:
            self.floating_texts = self.floating_texts[-24:]

    def take_damage(self, amount: int = 1, x: float = 0.5, y: float = 0.85) -> bool:
        """Apply damage with Shield absorption, screen shake, red vignette & heart-shatter particles."""
        if self.shield_charges > 0:
            self.shield_charges -= 1
            self.shield_flash_timer = 0.42
            self.spawn_particles(x, y, "#60A5FA", count=14)
            self.add_floating_text(x, max(0.18, y - 0.06), "🛡 SHIELD!", "#3B82F6", scale=1.15)
            return False
        self.lives = max(0, self.lives - amount)
        self.combo = 0
        self.damage_flash_timer = 0.40
        self.screen_shake_timer = 0.28
        self.spawn_particles(x, y, "#FF3B30", count=16)
        self.spawn_particles(0.10, 0.07, "#FF3B30", count=10)
        self.add_floating_text(x, max(0.18, y - 0.06), "💔 -1 HP", "#FF3B30", scale=1.18)
        return True

    def _roll_powerup(self) -> str:
        if self.GAME_TYPE == "typing_race":
            return ""
        if self.rng.random() > 0.17:
            return ""
        bag: List[str] = ["slow", "fever"]
        if self.lives < self.max_lives:
            bag.extend(["heal", "heal"])
        if len(self.targets) >= 2:
            bag.append("bomb")
        if self.shield_charges == 0:
            bag.append("shield")
        return self.rng.choice(bag)

    @staticmethod
    def length_fairness_factor(word: str) -> float:
        """Longer words move slower / stay longer so beginners have fair completion time."""
        n = max(1, len(word))
        if n <= 4:
            return 1.0
        return max(0.42, 4.5 / (n + 0.8))

    def pick_next_word(self, prefer_long: bool = False) -> str:
        if not self._candidate_words:
            return ""
        active_initials = {t.word[0] for t in self.targets if t.word}
        non_colliding = [w for w in self._candidate_words if w and w[0] not in active_initials]
        pool = non_colliding if non_colliding else self._candidate_words
        if prefer_long:
            long_ones = [w for w in pool if len(w) >= 6]
            if long_ones:
                return self.rng.choice(long_ones)
        return self.rng.choice(pool)

    def spawn_target(
        self,
        x: float = 0.5,
        y: float = 0.05,
        speed: float = 0.12,
        ttl_sec: float = 8.0,
        lane: int = 0,
        force_powerup: Optional[str] = None,
        force_boss: bool = False,
    ) -> Optional[GameTarget]:
        want_boss = force_boss or (
            self.GAME_TYPE != "typing_race"
            and self.length_mode != "single_char"
            and self.wave >= 2
            and self._boss_spawned_for_wave < self.wave
            and not any(t.is_boss for t in self.targets)
        )
        w = self.pick_next_word(prefer_long=want_boss)
        if not w:
            return None
        powerup = force_powerup if force_powerup is not None else ("" if want_boss else self._roll_powerup())
        if want_boss:
            self._boss_spawned_for_wave = self.wave
        fair = self.length_fairness_factor(w)
        boss_slow = 0.62 if want_boss else 1.0
        adj_speed = speed * self.base_speed_factor() * fair * boss_slow
        adj_ttl = (ttl_sec * (1.45 if want_boss else 1.0)) / max(0.35, self.base_speed_factor() * fair)
        t = GameTarget(
            target_id=self._next_id,
            word=w,
            meaning=self.format_meaning(w),
            x=x,
            y=y,
            speed=adj_speed,
            spawned_ts=self.elapsed_sec,
            ttl_sec=adj_ttl,
            lane=lane,
            powerup=powerup,
            is_boss=want_boss,
        )
        self._next_id += 1
        self.targets.append(t)
        return t

    def get_locked_target(self) -> Optional[GameTarget]:
        if self.locked_target_id is None:
            return None
        for t in self.targets:
            if t.target_id == self.locked_target_id:
                return t
        self.locked_target_id = None
        return None

    def urgency_score(self, target: GameTarget) -> Tuple[float, int]:
        """Deterministic tie-breaker when multiple targets start with the same first character."""
        return (target.y, -target.target_id)

    def set_paused(self, paused: bool) -> None:
        """Freeze/unfreeze game cleanly and clear inter-keystroke reference so pause duration never leaks into IKI or WPM."""
        if self.is_over:
            return
        self.paused = bool(paused)
        self._last_key_ts = None

    def cancel_lock(self) -> bool:
        """Release current locked target (e.g. Backspace/Tab) so player can switch to a more urgent word."""
        locked = self.get_locked_target()
        if locked is None:
            return False
        locked.typed_len = 0
        self.locked_target_id = None
        return True

    def get_guide_target_char(self) -> Optional[str]:
        """Return the exact next character to highlight on the game virtual keyboard & hand guide."""
        locked = self.get_locked_target()
        if locked is not None and not locked.is_done:
            return locked.current_char
        active = [t for t in self.targets if not t.is_done and t.current_char]
        if not active:
            return None
        active.sort(key=self.urgency_score, reverse=True)
        return active[0].current_char

    def handle_Backspace(self) -> None:
        self.cancel_lock()

    def handle_char(self, typed_char: str, now_ts: Optional[float] = None) -> Dict[str, Any]:
        """Process a typed character against locked target or lock onto a matching target."""
        if self.paused or self.is_over or not typed_char:
            return {"hit": False, "completed": False}

        typed_char = normalize_tr(typed_char)
        now = now_ts if now_ts is not None else time.perf_counter()
        iki_ms: Optional[float] = None
        if self._last_key_ts is not None:
            delta = (now - self._last_key_ts) * 1000.0
            if 20.0 <= delta <= 5000.0:
                iki_ms = delta
                self.reaction_analyzer.record_iki(delta)
        self._last_key_ts = now

        locked = self.get_locked_target()

        # Acquire lock on first matching character if not currently locked
        if locked is None:
            matching = [t for t in self.targets if not t.is_done and t.current_char == typed_char]
            if matching:
                matching.sort(key=self.urgency_score, reverse=True)
                locked = matching[0]
                self.locked_target_id = locked.target_id
                # Record visual target recognition -> first keystroke reaction time!
                acq_ms = max(0.0, (self.elapsed_sec - locked.spawned_ts) * 1000.0)
                self.reaction_analyzer.record_target_acquisition(acq_ms)
            else:
                # Miss when no target starts with `typed_char`
                self.total_keystrokes += 1
                self.error_keystrokes += 1
                self.combo = 0
                exp_hint = self.targets[0].current_char if self.targets else typed_char
                self.events.append(KeystrokeEvent(0, exp_hint, typed_char, False, iki_ms, None))
                self.on_typo(None)
                return {"hit": False, "completed": False}

        # Evaluate against locked target
        expected = locked.current_char
        prev_ch = locked.word[locked.typed_len - 1] if locked.typed_len > 0 else None
        self.total_keystrokes += 1

        if typed_char == expected:
            self.correct_keystrokes += 1
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            self.events.append(KeystrokeEvent(locked.typed_len, expected, typed_char, True, iki_ms, prev_ch))
            locked.typed_len += 1
            self.on_correct_char(locked)

            if locked.is_done:
                self.words_cleared += 1
                self.word_outcomes.append((locked.word, locked.mistakes_on_word == 0))
                pts = self._score_completed_target(locked)
                self.targets = [t for t in self.targets if t.target_id != locked.target_id]
                self.locked_target_id = None
                self._trigger_target_rewards(locked, pts)
                self.on_word_completed(locked)
                return {"hit": True, "completed": True, "word": locked.word, "powerup": locked.powerup, "is_boss": locked.is_boss}
            return {"hit": True, "completed": False}
        else:
            self.error_keystrokes += 1
            locked.mistakes_on_word += 1
            locked.shake_timer = 0.24
            self.combo = 0
            self.events.append(KeystrokeEvent(locked.typed_len, expected, typed_char, False, iki_ms, prev_ch))
            self.on_typo(locked)
            return {"hit": False, "completed": False}

    def _score_completed_target(self, target: GameTarget) -> int:
        base = len(target.word) * 15
        if target.is_boss:
            base += 200
        combo_bonus = min(120, self.combo * 3)
        clean_bonus = 20 if target.mistakes_on_word == 0 else 0
        mult = 2.0 if (self.fever_time_remaining > 0.0 or self.combo >= 20) else (1.5 if self.combo >= 10 else 1.0)
        pts = int(round((base + combo_bonus + clean_bonus) * mult))
        self.score += pts
        return pts

    def _trigger_target_rewards(self, target: GameTarget, pts: int) -> None:
        pu_colors = {
            "heal": "#EC4899",
            "slow": "#38BDF8",
            "bomb": "#F97316",
            "shield": "#8B5CF6",
            "fever": "#EAB308",
        }
        pcol = "#F59E0B" if target.is_boss else pu_colors.get(target.powerup, "#34C759")
        self.spawn_particles(target.x, target.y, pcol, count=22 if (target.is_boss or target.powerup) else 12)
        self.add_floating_text(target.x, max(0.14, target.y - 0.03), f"+{pts}", pcol, scale=1.25 if target.is_boss else 1.0)

        if target.is_boss:
            if self.lives < self.max_lives:
                self.lives += 1
                self.heal_flash_timer = 0.45
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), "👑 BOSS CLEAR! +1 HP", "#F59E0B", scale=1.25)
        elif target.powerup == "heal":
            if self.lives < self.max_lives:
                self.lives += 1
            self.heal_flash_timer = 0.45
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), "💖 +1 HP", "#EC4899", scale=1.2)
        elif target.powerup == "slow":
            self.slow_time_remaining = 5.5
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), "❄️ SLOW TIME!", "#0EA5E9", scale=1.2)
        elif target.powerup == "bomb":
            cleared_n = len(self.targets)
            for other in self.targets:
                self.spawn_particles(other.x, other.y, "#F97316", count=10)
            self.targets.clear()
            self.locked_target_id = None
            self.shockwave_timer = 0.48
            self.shockwave_origin = (target.x, target.y)
            if cleared_n > 0:
                self.score += cleared_n * 45
                self.words_cleared += cleared_n
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), f"💣 ALL CLEAR! (+{cleared_n})", "#F97316", scale=1.28)
        elif target.powerup == "shield":
            self.shield_charges = min(2, self.shield_charges + 1)
            self.shield_flash_timer = 0.35
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), "🛡️ SHIELD +1", "#8B5CF6", scale=1.2)
        elif target.powerup == "fever":
            self.fever_time_remaining = 6.5
            self.add_floating_text(target.x, max(0.10, target.y - 0.09), "⭐ 2× FEVER!", "#EAB308", scale=1.25)

    def tick(self, dt_sec: float) -> None:
        if self.paused or self.is_over or not self.has_valid_supply:
            return
        self.elapsed_sec += dt_sec
        if self.targets:
            self.active_typing_sec += dt_sec
        self._timeline_accum += dt_sec
        if self._timeline_accum >= 1.0:
            self._timeline_accum -= 1.0
            self.progress_timeline.append(round(float(self.correct_keystrokes), 1))

        # Advance Wave every 25s or 10 cleared words for smooth arcade ramp-up
        new_wave = 1 + max(int(self.elapsed_sec // 25.0), self.words_cleared // 10)
        if new_wave > self.wave:
            self.wave = new_wave
            self.wave_banner_timer = 1.8

        # Decay visual & power-up timers
        self.wave_banner_timer = max(0.0, self.wave_banner_timer - dt_sec)
        self.slow_time_remaining = max(0.0, self.slow_time_remaining - dt_sec)
        self.fever_time_remaining = max(0.0, self.fever_time_remaining - dt_sec)
        self.damage_flash_timer = max(0.0, self.damage_flash_timer - dt_sec)
        self.heal_flash_timer = max(0.0, self.heal_flash_timer - dt_sec)
        self.shield_flash_timer = max(0.0, self.shield_flash_timer - dt_sec)
        self.screen_shake_timer = max(0.0, self.screen_shake_timer - dt_sec)
        self.shockwave_timer = max(0.0, self.shockwave_timer - dt_sec)

        for t in self.targets:
            if t.shake_timer > 0.0:
                t.shake_timer = max(0.0, t.shake_timer - dt_sec)

        # Update particles & floating texts
        alive_p = []
        for p in self.particles:
            p.life -= dt_sec
            if p.life > 0:
                p.x += p.vx * dt_sec
                p.y += p.vy * dt_sec
                p.vy += 0.35 * dt_sec
                alive_p.append(p)
        self.particles = alive_p

        alive_ft = []
        for ft in self.floating_texts:
            ft.life -= dt_sec
            if ft.life > 0:
                ft.y -= 0.11 * dt_sec
                alive_ft.append(ft)
        self.floating_texts = alive_ft

        if self.duration_sec > 0 and self.elapsed_sec >= self.duration_sec:
            self.is_over = True
            return

        self.update_world(dt_sec)
        if self.lives <= 0:
            self.is_over = True

    def update_world(self, dt_sec: float) -> None:
        """Implemented by each specific game subclass."""

    def on_correct_char(self, target: GameTarget) -> None:
        pass

    def on_word_completed(self, target: GameTarget) -> None:
        pass

    def on_typo(self, target: Optional[GameTarget]) -> None:
        pass

    def _effective_active_ms(self) -> float:
        base_sec = self.active_typing_sec if self.active_typing_sec >= 0.25 else self.elapsed_sec
        if self.correct_keystrokes <= 0:
            return max(0.0, base_sec * 1000.0)
        if self.correct_keystrokes == 1 and base_sec < 0.45:
            return 500.0
        return max(250.0, base_sec * 1000.0)

    def get_live_metrics(self) -> Dict[str, float]:
        active_ms = self._effective_active_ms()
        mins = active_ms / 60000.0
        cpm = (self.correct_keystrokes / mins) if (self.correct_keystrokes > 0 and mins > 0) else 0.0
        wpm = ((self.correct_keystrokes / 5.0) / mins) if (self.correct_keystrokes > 0 and mins > 0) else 0.0
        acc = (self.correct_keystrokes / self.total_keystrokes) * 100.0 if self.total_keystrokes > 0 else 100.0
        err_rate = (self.error_keystrokes / self.total_keystrokes) * 100.0 if self.total_keystrokes > 0 else 0.0
        rx = self.reaction_analyzer.summary()["game_target_reaction"]["mean_ms"]
        return {
            "cpm": round(cpm, 1),
            "wpm": round(wpm, 1),
            "accuracy": round(acc, 1),
            "error_rate": round(err_rate, 1),
            "reaction_ms": round(rx, 0),
        }

    def build_metrics(self) -> Tuple[SessionMetrics, float]:
        active_ms = max(250.0, self._effective_active_ms())
        mins = active_ms / 60000.0
        cpm = self.correct_keystrokes / mins if (self.correct_keystrokes > 0 and mins > 0) else 0.0
        wpm = (self.correct_keystrokes / 5.0) / mins if (self.correct_keystrokes > 0 and mins > 0) else 0.0
        acc = (self.correct_keystrokes / self.total_keystrokes) * 100.0 if self.total_keystrokes > 0 else 100.0
        err_rate = (self.error_keystrokes / self.total_keystrokes) * 100.0 if self.total_keystrokes > 0 else 0.0
        rx = self.reaction_analyzer.summary()["game_target_reaction"]["mean_ms"]

        m = SessionMetrics(
            wpm=round(wpm, 2),
            cpm=round(cpm, 2),
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
            error_keystrokes=self.error_keystrokes,
            correction_count=0,
            first_accuracy=round(acc, 2),
            final_accuracy=round(acc, 2),
            active_ms=round(active_ms, 1),
            paused_ms=0.0,
            is_completed=self.is_over,
            prompt_hash=self.condition_key[:16],
            char_events=list(self.events),
            keystroke_accuracy=round(acc, 2),
            error_rate=round(err_rate, 2),
        )
        return m, rx
