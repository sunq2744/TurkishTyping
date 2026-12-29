"""Psychoacoustically tuned physical & modal WAV synthesizer with per-channel volume."""

from __future__ import annotations

import array
import math
import os
import random
import struct
import subprocess
import wave
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# 30 curated pleasant, non-fatiguing keystroke themes (+ 'silent' handled in UI)
KEY_SOUND_THEMES: List[str] = [
    "clack_abs",        # 01. Crisp ABS Clack (경쾌한 ABS 클랙)
    "stone_pebble",     # 02. River Pebble Click (조약돌 클릭)
    "creamy_pom",       # 03. Creamy POM Switch (크리미 POM 스위치)
    "marbly_tile",      # 04. Glass Marble Click (마블 유리구슬)
    "mahjong_tile",     # 05. Mahjong Tile Clack (마작패 딸깍)
    "raindrop_tap",     # 06. Raindrop Tap (빗방울 톡톡)
    "thock_lubed",      # 07. Deep Lubed Thock (윤활 딥톡)
    "topre_electro",    # 08. Topre Electrostatic (토프레 무접점)
    "holy_panda",       # 09. Holy Panda Tactile (홀리 판다 택타일)
    "brown_tactile",    # 10. Brown Tactile (기계식 갈축)
    "red_linear",       # 11. Red Linear (기계식 적축)
    "mechanical",       # 12. Blue Clicky (기계식 청축)
    "milk_linear",      # 13. Milky Yellow Linear (밀키 옐로우)
    "jade_stone",       # 14. Jade Stone Click (옥돌 클릭)
    "ceramic_keycap",   # 15. Ceramic Keycap (세라믹 키캡)
    "bamboo_clack",     # 16. Bamboo Clack (대나무 톡톡)
    "wood_block",       # 17. Hollow Wood Block (우드 블록)
    "walnut_tap",       # 18. Walnut Wood Tap (호두나무 탭)
    "baduk_stone",      # 19. Go Stone Snap (바둑알 착수)
    "water_drop",       # 20. Water Droplet (물방울 똑)
    "marimba_tap",      # 21. Soft Marimba Tap (마림바 톡)
    "kalimba_pluck",    # 22. Kalimba Pluck (칼림바 튕김)
    "xylophone_tick",   # 23. Warm Xylophone Tick (실로폰 틱)
    "music_box",        # 24. Music Box Pin (오르골 팁)
    "glass_clink",      # 25. Soft Glass Clink (유리잔 톡)
    "typewriter",       # 26. Classic Typewriter (클래식 타자기)
    "laptop_scissor",   # 27. Scissor Switch (노트북 팬터그래프)
    "pop_bubble",       # 28. Soft Bubble Pop (말랑 버블 팝)
    "finger_snap",      # 29. Wood Castanet (우드 캐스터네츠)
    "soft_rain_chime",  # 30. Dewdrop Chime (이슬 풍경)
]

# Backward-compatible aliases for any previously saved profile theme IDs
KEY_SOUND_ALIASES: Dict[str, str] = {
    "buckling_spring": "mechanical",
    "electronic": "marimba_tap",
    "retro_8bit": "pop_bubble",
}

# 30 curated pleasant, clear, non-fatiguing error earcon themes (+ 'silent' handled in UI)
ERROR_SOUND_THEMES: List[str] = [
    "marimba_dip",      # 01. Warm Marimba Dip (마림바 톡톡)
    "xylophone_soft",   # 02. Soft Xylophone Cue (실로폰 딩동)
    "kalimba_drop",     # 03. Kalimba Soft Drop (칼림바 두 음)
    "celesta_chime",    # 04. Celesta Chime (첼레스타 차임)
    "glockenspiel",     # 05. Glockenspiel Bell (글로켄슈필 벨)
    "music_box_dip",    # 06. Music Box Dip (오르골 알림)
    "bell",             # 07. Clear Desk Bell (맑은 데스크 벨)
    "crystal_bell",     # 08. Crystal Bell (크리스탈 벨)
    "wind_chime",       # 09. Glass Wind Chime (유리 풍경)
    "singing_bowl",     # 10. Warm Singing Bowl (싱잉볼 울림)
    "handpan_tap",      # 11. Handpan Soft Tap (핸드팬 둥)
    "harp_pluck",       # 12. Soft Harp Pluck (하프 튕김)
    "pizzicato",        # 13. Gentle Pizzicato (피치카토 톡)
    "piano_soft",       # 14. Felt Piano Note (펠트 피아노)
    "rhodes_warm",      # 15. Warm Electric Piano (일렉 피아노)
    "vibraphone",       # 16. Warm Vibraphone (비브라폰 톤)
    "water_plop",       # 17. Water Plop (물방울 퐁당)
    "bubble_dip",       # 18. Bubble Pop Dip (비눗방울 뽕)
    "bamboo_double",    # 19. Bamboo Double Tap (대나무 두 번)
    "wood_clack",       # 20. Soft Wood Clack (우드 블록 알림)
    "double_knock",     # 21. Gentle Double Knock (나무 노크 두 번)
    "pebble_double",    # 22. Pebble Double Tap (조약돌 두 번)
    "ceramic_ding",     # 23. Ceramic Clink (도자기 팅)
    "temple_wood",      # 24. Calm Woodblock (목어 톡)
    "raindrop_echo",    # 25. Raindrop Echo (빗방울 메아리)
    "flute_puff",       # 26. Soft Wood Flute (우드 플루트)
    "ocarina_soft",     # 27. Gentle Ocarina (오카리나 톤)
    "thud",             # 28. Soft Cushion Thud (포근한 퍽음)
    "buzz",             # 29. Soft Low Tone (부드러운 로우 톤)
    "retro_miss",       # 30. Gentle Retro Chime (레트로 칩튠)
]


class _BiquadBandpass:
    """2nd-order resonant bandpass filter for organic physical impact synthesis."""

    def __init__(self, sample_rate: float, freq: float, q: float) -> None:
        w0 = 2.0 * math.pi * max(20.0, min(freq, sample_rate * 0.45)) / sample_rate
        alpha = math.sin(w0) / (2.0 * max(0.1, q))
        cos_w0 = math.cos(w0)
        a0 = 1.0 + alpha
        self.b0 = alpha / a0
        self.b1 = 0.0
        self.b2 = -alpha / a0
        self.a1 = (-2.0 * cos_w0) / a0
        self.a2 = (1.0 - alpha) / a0
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0

    def process(self, x: float) -> float:
        y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2 - self.a1 * self.y1 - self.a2 * self.y2
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, y
        return y


class _OnePoleLowpass:
    """Gentle 1-pole lowpass filter to remove harsh high-frequency ear fatigue."""

    def __init__(self, sample_rate: float, cutoff_hz: float) -> None:
        rc = 1.0 / (2.0 * math.pi * max(100.0, cutoff_hz))
        dt = 1.0 / sample_rate
        self.alpha = dt / (rc + dt)
        self.y = 0.0

    def process(self, x: float) -> float:
        self.y += self.alpha * (x - self.y)
        return self.y


class SoundManager:
    """
    Synthesizes 30 pleasant keystroke sounds and 30 pleasant error earcons
    using physical impact modeling (filtered noise impulses + body resonances)
    and acoustic mallet/bell/pluck modal synthesis (marimba, kalimba, celesta,
    xylophone, water droplets, ceramic, jade, pebble, creamy/marbly switches).
    """

    _ASSET_VERSION = "v5_pleasant_30keys_30errs_44k"
    _SR = 44100

    def __init__(self, sound_dir: Path) -> None:
        self.sound_dir = sound_dir
        self.sound_dir.mkdir(parents=True, exist_ok=True)
        self.muted: bool = False
        self.key_volume: int = 80
        self.error_volume: int = 70
        self.error_theme: str = "marimba_dip"
        self.last_error: Optional[str] = None
        self._files: Dict[str, Path] = {}
        self._wav_bytes: Dict[str, bytes] = {}
        self._scaled_cache: Dict[Tuple[str, int], bytes] = {}
        self._scaled_files: Dict[Tuple[str, int], Path] = {}
        self._ensure_synthesized_assets()

    def set_volumes(self, key_volume: Optional[int] = None, error_volume: Optional[int] = None) -> None:
        if key_volume is not None:
            self.key_volume = max(0, min(100, int(key_volume)))
        if error_volume is not None:
            self.error_volume = max(0, min(100, int(error_volume)))

    def set_error_theme(self, theme: str) -> None:
        if theme in ERROR_SOUND_THEMES or theme == "silent":
            self.error_theme = theme

    def _ensure_synthesized_assets(self) -> None:
        ver_file = self.sound_dir / ".sound_pack_version"
        need_regen = not ver_file.exists() or ver_file.read_text(encoding="utf-8").strip() != self._ASSET_VERSION

        if need_regen:
            for old in self.sound_dir.glob(".scaled_*.wav"):
                try:
                    old.unlink()
                except OSError:
                    pass

        all_names = (
            [f"key_{t}" for t in KEY_SOUND_THEMES]
            + [f"err_{t}" for t in ERROR_SOUND_THEMES]
            + ["sfx_correct", "sfx_error", "sfx_game", "sfx_record"]
        )
        for idx, name in enumerate(all_names):
            p = self.sound_dir / f"{name}.wav"
            self._files[name] = p
            if need_regen or not p.exists():
                samples = self._synthesize_asset(name, seed=200 + idx * 23)
                self._write_pcm_wav(p, samples)
            try:
                self._wav_bytes[name] = p.read_bytes()
            except OSError:
                pass

        if need_regen:
            try:
                ver_file.write_text(self._ASSET_VERSION, encoding="utf-8")
            except OSError:
                pass

    @classmethod
    def _normalize_soft(cls, buf: List[float], peak_norm: float = 0.80, lpf_hz: float = 7500.0) -> List[float]:
        """Apply gentle anti-fatigue lowpass + smooth peak normalization + click-free fade-out."""
        lp = _OnePoleLowpass(cls._SR, lpf_hz)
        out = [lp.process(v) for v in buf]
        n = len(out)
        fade = min(n // 8, int(cls._SR * 0.008))
        if fade > 1:
            for i in range(fade):
                out[n - 1 - i] *= i / fade
        mx = max((abs(v) for v in out), default=1e-6)
        if mx > 1e-6:
            scale = peak_norm / mx
            out = [math.tanh(v * scale * 1.05) * (peak_norm / math.tanh(peak_norm * 1.05)) for v in out]
        return out

    @classmethod
    def _render_percussive_click(
        cls,
        rng: random.Random,
        duration_sec: float,
        click_freq: float,
        click_q: float,
        click_decay: float,
        click_gain: float,
        body_freq: float,
        body_q: float,
        body_decay: float,
        body_gain: float,
        second_hit_ms: float = 0.0,
        second_gain: float = 0.0,
        ring_freq: float = 0.0,
        ring_gain: float = 0.0,
        ring_decay: float = 55.0,
        lpf_hz: float = 7200.0,
        peak_norm: float = 0.80,
    ) -> List[float]:
        """Physical impact synthesizer: filtered impulse + resonant body knock + optional harmonic ring."""
        sr = cls._SR
        n = max(1, int(sr * duration_sec))
        delay2 = int(sr * (second_hit_ms / 1000.0))
        f_click = _BiquadBandpass(sr, click_freq, click_q)
        f_body = _BiquadBandpass(sr, body_freq, body_q)
        buf = [0.0] * n

        for i in range(n):
            t = i / sr
            exc1 = rng.uniform(-1.0, 1.0) * math.exp(-t * click_decay)
            exc_body = rng.uniform(-1.0, 1.0) * math.exp(-t * body_decay)
            if i < 4:
                exc1 += 1.6 * (1.0 - i / 4.0)

            if delay2 > 0 and i >= delay2:
                t2 = (i - delay2) / sr
                exc_body += second_gain * rng.uniform(-1.0, 1.0) * math.exp(-t2 * (body_decay * 0.85))
                if i - delay2 < 5:
                    exc_body += second_gain * 1.25

            sig = click_gain * f_click.process(exc1) + body_gain * f_body.process(exc_body)

            pitch_drop = body_freq * (0.68 + 0.50 * math.exp(-t * 135.0))
            sig += (body_gain * 0.24) * math.sin(2.0 * math.pi * pitch_drop * t) * math.exp(-t * (body_decay * 1.05))

            if ring_freq > 0.0 and ring_gain > 0.0:
                sig += ring_gain * math.sin(2.0 * math.pi * ring_freq * t) * math.exp(-t * ring_decay)

            buf[i] = sig

        return cls._normalize_soft(buf, peak_norm=peak_norm, lpf_hz=lpf_hz)

    @classmethod
    def _render_modal_notes(
        cls,
        rng: random.Random,
        duration_sec: float,
        notes: Sequence[Tuple[float, float, float]],  # (start_sec, freq_hz, gain)
        partials: Sequence[Tuple[float, float, float]],  # (ratio, rel_amp, decay_rate)
        attack_ms: float = 4.0,
        mallet_freq: float = 0.0,
        mallet_gain: float = 0.0,
        lpf_hz: float = 6800.0,
        peak_norm: float = 0.72,
    ) -> List[float]:
        """Acoustic mallet/pluck/bell synthesizer using damped modal partials + soft mallet transient."""
        sr = cls._SR
        n = max(1, int(sr * duration_sec))
        buf = [0.0] * n
        att_samples = max(1.0, sr * (attack_ms / 1000.0))

        for start_sec, base_freq, note_gain in notes:
            start_i = int(sr * start_sec)
            if start_i >= n:
                continue
            f_mallet = _BiquadBandpass(sr, mallet_freq, 2.2) if mallet_freq > 0.0 else None
            for i in range(start_i, n):
                dt_i = i - start_i
                t = dt_i / sr
                att = min(1.0, dt_i / att_samples)
                # Smooth raised-cosine attack to avoid harsh clicks
                att = 0.5 - 0.5 * math.cos(math.pi * att) if dt_i < att_samples else 1.0
                val = 0.0
                for ratio, rel_amp, decay in partials:
                    val += rel_amp * math.sin(2.0 * math.pi * (base_freq * ratio) * t) * math.exp(-t * decay)
                if f_mallet is not None and mallet_gain > 0.0 and t < 0.025:
                    m_exc = rng.uniform(-1.0, 1.0) * math.exp(-t * 380.0)
                    val += mallet_gain * f_mallet.process(m_exc)
                buf[i] += note_gain * att * val

        return cls._normalize_soft(buf, peak_norm=peak_norm, lpf_hz=lpf_hz)

    @classmethod
    def _render_water_drop(
        cls,
        duration_sec: float,
        f_start: float,
        f_end: float,
        sweep_rate: float,
        decay: float,
        second_start_sec: float = 0.0,
        second_scale: float = 0.80,
        peak_norm: float = 0.72,
    ) -> List[float]:
        """Minnaert-bubble inspired water droplet with smooth upward pitch chirp."""
        sr = cls._SR
        n = max(1, int(sr * duration_sec))
        buf = [0.0] * n
        drops = [(0.0, f_start, f_end, 1.0)]
        if second_start_sec > 0.0:
            drops.append((second_start_sec, f_start * second_scale, f_end * second_scale, 0.75))

        for start_sec, fs, fe, g in drops:
            si = int(sr * start_sec)
            phase = 0.0
            for i in range(si, n):
                dt_i = i - si
                t = dt_i / sr
                f = fs + (fe - fs) * (1.0 - math.exp(-t * sweep_rate))
                phase += 2.0 * math.pi * f / sr
                att = min(1.0, dt_i / (sr * 0.003))
                env = att * math.exp(-t * decay)
                buf[i] += g * math.sin(phase) * env
        return cls._normalize_soft(buf, peak_norm=peak_norm, lpf_hz=6500.0)

    @classmethod
    def _synthesize_asset(cls, name: str, seed: int) -> List[float]:
        rng = random.Random(seed)
        sr = cls._SR

        # =====================================================================
        # 30 PLEASANT KEYSTROKE SOUNDS
        # =====================================================================
        if name == "key_clack_abs":
            # Crisp high ABS clack ('닥-닥-닥!')
            return cls._render_percussive_click(
                rng, 0.078, 4200.0, 2.0, 460.0, 1.35, 1520.0, 2.5, 150.0, 1.15, second_hit_ms=3.2, second_gain=0.85
            )
        if name == "key_stone_pebble":
            # Dense river pebble click ('딱-딱')
            return cls._render_percussive_click(
                rng, 0.075, 5200.0, 3.4, 500.0, 1.40, 2100.0, 4.2, 185.0, 1.10, lpf_hz=7600.0
            )
        if name == "key_creamy_pom":
            # Creamy POM linear switch: smooth, buttery, zero scratchiness
            return cls._render_percussive_click(
                rng, 0.088, 1280.0, 1.7, 290.0, 0.65, 340.0, 2.8, 92.0, 1.55,
                second_hit_ms=4.5, second_gain=0.72, lpf_hz=4800.0
            )
        if name == "key_marbly_tile":
            # Marbly glass marble click: bright, rounded, playful bouncy resonance
            return cls._render_percussive_click(
                rng, 0.084, 3100.0, 3.6, 360.0, 1.10, 980.0, 4.5, 125.0, 1.30,
                second_hit_ms=4.0, second_gain=0.80, ring_freq=1480.0, ring_gain=0.22, ring_decay=95.0
            )
        if name == "key_mahjong_tile":
            # Mahjong tile clack: crisp acrylic-resin double knock
            return cls._render_percussive_click(
                rng, 0.086, 3650.0, 2.9, 390.0, 1.25, 1180.0, 3.8, 118.0, 1.35,
                second_hit_ms=5.2, second_gain=1.05, ring_freq=1860.0, ring_gain=0.18, ring_decay=88.0
            )
        if name == "key_raindrop_tap":
            # Raindrop keyboard profile: soft, crisp-yet-rounded patter
            return cls._render_percussive_click(
                rng, 0.080, 2450.0, 2.4, 370.0, 0.90, 620.0, 3.4, 130.0, 1.35,
                second_hit_ms=3.6, second_gain=0.65, ring_freq=1120.0, ring_gain=0.16, ring_decay=110.0, lpf_hz=5800.0
            )
        if name == "key_thock_lubed":
            # Deep lubed PBT thock: warm low-frequency '도골-도골'
            return cls._render_percussive_click(
                rng, 0.090, 920.0, 1.5, 250.0, 0.45, 185.0, 2.7, 78.0, 1.65,
                second_hit_ms=4.2, second_gain=0.72, lpf_hz=4200.0
            )
        if name == "key_topre_electro":
            # Topre electrostatic rubber dome ('도각-도각')
            return cls._render_percussive_click(
                rng, 0.086, 1150.0, 1.6, 310.0, 0.65, 220.0, 2.5, 88.0, 1.50,
                second_hit_ms=5.4, second_gain=0.68, lpf_hz=4800.0
            )
        if name == "key_holy_panda":
            # Holy Panda: rounded poppy tactile double-pop
            return cls._render_percussive_click(
                rng, 0.086, 2750.0, 2.5, 370.0, 1.10, 450.0, 2.9, 102.0, 1.38,
                second_hit_ms=6.2, second_gain=1.08, lpf_hz=6400.0
            )
        if name == "key_brown_tactile":
            # Brown tactile: balanced gentle bump + warm PBT body
            return cls._render_percussive_click(
                rng, 0.084, 2150.0, 1.7, 350.0, 0.85, 315.0, 2.3, 108.0, 1.25,
                second_hit_ms=4.8, second_gain=0.78, lpf_hz=6000.0
            )
        if name == "key_red_linear":
            # Red linear: soft, smooth low thud
            return cls._render_percussive_click(
                rng, 0.082, 1300.0, 1.4, 300.0, 0.55, 240.0, 2.1, 95.0, 1.45,
                second_hit_ms=3.0, second_gain=0.52, lpf_hz=5000.0
            )
        if name == "key_mechanical":
            # Blue clicky switch: crisp jacket snap + plate knock (de-harshed)
            return cls._render_percussive_click(
                rng, 0.082, 3650.0, 2.2, 410.0, 1.25, 390.0, 1.9, 118.0, 1.05,
                second_hit_ms=4.5, second_gain=0.92, lpf_hz=6800.0
            )
        if name == "key_milk_linear":
            # Milky Yellow linear: creamy warm mid-low cushion
            return cls._render_percussive_click(
                rng, 0.086, 1550.0, 1.8, 310.0, 0.72, 285.0, 2.6, 94.0, 1.48,
                second_hit_ms=3.8, second_gain=0.64, lpf_hz=4600.0
            )
        if name == "key_jade_stone":
            # Jade stone click: clearer, slightly brighter mineral chime than pebble
            return cls._render_percussive_click(
                rng, 0.082, 4600.0, 4.5, 420.0, 1.20, 2680.0, 6.2, 145.0, 1.20,
                ring_freq=2680.0, ring_gain=0.28, ring_decay=82.0, lpf_hz=7600.0
            )
        if name == "key_ceramic_keycap":
            # Ceramic keycap: smooth glazed porcelain resonance
            return cls._render_percussive_click(
                rng, 0.088, 2850.0, 3.8, 340.0, 0.95, 860.0, 5.2, 98.0, 1.38,
                second_hit_ms=4.2, second_gain=0.72, ring_freq=1320.0, ring_gain=0.24, ring_decay=72.0
            )
        if name == "key_bamboo_clack":
            # Hollow bamboo clack: airy, crisp, refreshing wooden '똑-딱'
            return cls._render_percussive_click(
                rng, 0.084, 2400.0, 5.8, 260.0, 0.95, 1080.0, 6.8, 105.0, 1.35,
                ring_freq=1080.0, ring_gain=0.24, ring_decay=78.0
            )
        if name == "key_wood_block":
            # Hollow wood block ('똑-똑')
            return cls._render_percussive_click(
                rng, 0.084, 1750.0, 5.5, 220.0, 0.90, 760.0, 6.2, 92.0, 1.42
            )
        if name == "key_walnut_tap":
            # Warm walnut wood tap: deeper, cozier wood resonance
            return cls._render_percussive_click(
                rng, 0.088, 1250.0, 4.2, 230.0, 0.78, 510.0, 5.2, 82.0, 1.50, lpf_hz=4800.0
            )
        if name == "key_baduk_stone":
            # Go stone snap on kaya wood board ('딱!')
            return cls._render_percussive_click(
                rng, 0.085, 3900.0, 3.0, 440.0, 1.30, 820.0, 3.6, 110.0, 1.40,
                second_hit_ms=2.6, second_gain=0.90, ring_freq=1640.0, ring_gain=0.14, ring_decay=115.0
            )
        if name == "key_water_drop":
            # Clear water droplet ('똑!')
            return cls._render_water_drop(0.085, 420.0, 1380.0, 62.0, 38.0, peak_norm=0.72)
        if name == "key_marimba_tap":
            # Short warm marimba key tap (C5)
            return cls._render_modal_notes(
                rng, 0.105, [(0.0, 523.25, 1.0)],
                partials=[(1.0, 1.0, 26.0), (4.0, 0.22, 65.0)],
                attack_ms=2.5, mallet_freq=1400.0, mallet_gain=0.35, lpf_hz=5500.0, peak_norm=0.72
            )
        if name == "key_kalimba_pluck":
            # Warm kalimba tine pluck (E5)
            return cls._render_modal_notes(
                rng, 0.115, [(0.0, 659.25, 1.0)],
                partials=[(1.0, 1.0, 22.0), (2.92, 0.28, 48.0), (5.4, 0.08, 85.0)],
                attack_ms=2.0, mallet_freq=2200.0, mallet_gain=0.22, lpf_hz=6200.0, peak_norm=0.70
            )
        if name == "key_xylophone_tick":
            # Crisp warm wooden xylophone tick (G5)
            return cls._render_modal_notes(
                rng, 0.095, [(0.0, 783.99, 1.0)],
                partials=[(1.0, 1.0, 34.0), (3.0, 0.30, 72.0)],
                attack_ms=1.8, mallet_freq=2600.0, mallet_gain=0.38, lpf_hz=6400.0, peak_norm=0.72
            )
        if name == "key_music_box":
            # Delicate music box pin (C6)
            return cls._render_modal_notes(
                rng, 0.120, [(0.0, 1046.5, 1.0)],
                partials=[(1.0, 1.0, 20.0), (2.0, 0.32, 36.0), (3.98, 0.12, 60.0)],
                attack_ms=1.5, mallet_freq=3400.0, mallet_gain=0.14, lpf_hz=6800.0, peak_norm=0.66
            )
        if name == "key_glass_clink":
            # Clear crystal glass tap
            return cls._render_modal_notes(
                rng, 0.110, [(0.0, 1567.98, 1.0)],
                partials=[(1.0, 1.0, 26.0), (2.32, 0.30, 52.0), (3.85, 0.10, 80.0)],
                attack_ms=1.2, mallet_freq=4200.0, mallet_gain=0.22, lpf_hz=7200.0, peak_norm=0.66
            )
        if name == "key_typewriter":
            # Classic mechanical typewriter (warmed, less harsh)
            return cls._render_percussive_click(
                rng, 0.095, 3050.0, 1.8, 340.0, 1.35, 295.0, 2.2, 88.0, 1.35,
                second_hit_ms=7.2, second_gain=1.15, ring_freq=1820.0, ring_gain=0.15, ring_decay=68.0, lpf_hz=6400.0
            )
        if name == "key_laptop_scissor":
            # Crisp slim laptop scissor switch
            return cls._render_percussive_click(
                rng, 0.070, 4800.0, 2.0, 560.0, 1.30, 920.0, 1.9, 205.0, 0.88, lpf_hz=7000.0
            )
        if name == "key_pop_bubble":
            # Soft playful bubble pop ('뽁!')
            return cls._render_water_drop(0.080, 290.0, 1120.0, 54.0, 40.0, peak_norm=0.74)
        if name == "key_finger_snap":
            # Crisp wooden castanet click
            return cls._render_percussive_click(
                rng, 0.078, 2850.0, 4.4, 340.0, 1.25, 1340.0, 5.0, 145.0, 1.25,
                second_hit_ms=2.8, second_gain=0.75, lpf_hz=6800.0
            )
        if name == "key_soft_rain_chime":
            # Dewdrop mini wind chime (A5 + E6 shimmer)
            return cls._render_modal_notes(
                rng, 0.125, [(0.0, 880.0, 0.85), (0.012, 1318.5, 0.45)],
                partials=[(1.0, 1.0, 22.0), (2.75, 0.18, 48.0)],
                attack_ms=2.5, lpf_hz=6500.0, peak_norm=0.65
            )

        # =====================================================================
        # 30 PLEASANT, NON-FATIGUING ERROR EARCON SOUNDS
        # =====================================================================
        if name in ("err_marimba_dip", "sfx_error"):
            # Warm Marimba gentle two-note descent (E4 -> D4) — psychoacoustic gold standard
            return cls._render_modal_notes(
                rng, 0.210, [(0.0, 329.63, 0.90), (0.068, 293.66, 0.82)],
                partials=[(1.0, 1.0, 18.0), (4.0, 0.18, 48.0)],
                attack_ms=5.0, mallet_freq=1100.0, mallet_gain=0.22, lpf_hz=4800.0, peak_norm=0.72
            )
        if name == "err_xylophone_soft":
            # Clear warm mid-register xylophone cue (G5 -> E5)
            return cls._render_modal_notes(
                rng, 0.195, [(0.0, 783.99, 0.88), (0.062, 659.25, 0.78)],
                partials=[(1.0, 1.0, 24.0), (3.0, 0.22, 58.0)],
                attack_ms=3.5, mallet_freq=2200.0, mallet_gain=0.25, lpf_hz=5800.0, peak_norm=0.70
            )
        if name == "err_kalimba_drop":
            # Intimate kalimba two-note descent (F5 -> D5)
            return cls._render_modal_notes(
                rng, 0.220, [(0.0, 698.46, 0.88), (0.070, 587.33, 0.82)],
                partials=[(1.0, 1.0, 16.0), (2.92, 0.24, 38.0), (5.4, 0.06, 70.0)],
                attack_ms=3.5, mallet_freq=1800.0, mallet_gain=0.16, lpf_hz=5600.0, peak_norm=0.70
            )
        if name == "err_celesta_chime":
            # Magical clear celesta dip (A5 -> F#5)
            return cls._render_modal_notes(
                rng, 0.230, [(0.0, 880.0, 0.85), (0.075, 739.99, 0.78)],
                partials=[(1.0, 1.0, 15.0), (2.0, 0.30, 28.0), (3.0, 0.10, 48.0)],
                attack_ms=4.5, lpf_hz=6200.0, peak_norm=0.68
            )
        if name == "err_glockenspiel":
            # Sparkling soft glockenspiel bell (C6 -> A5)
            return cls._render_modal_notes(
                rng, 0.230, [(0.0, 1046.5, 0.82), (0.068, 880.0, 0.76)],
                partials=[(1.0, 1.0, 16.0), (2.76, 0.20, 36.0)],
                attack_ms=3.0, lpf_hz=6500.0, peak_norm=0.66
            )
        if name == "err_music_box_dip":
            # Gentle music box two-pin cue (E6 -> C6)
            return cls._render_modal_notes(
                rng, 0.220, [(0.0, 1318.5, 0.80), (0.072, 1046.5, 0.75)],
                partials=[(1.0, 1.0, 17.0), (2.0, 0.28, 32.0), (3.98, 0.08, 55.0)],
                attack_ms=2.5, lpf_hz=6400.0, peak_norm=0.64
            )
        if name == "err_bell":
            # Clear pleasant desk/service bell (D6 single clear ring)
            return cls._render_modal_notes(
                rng, 0.220, [(0.0, 1174.66, 1.0)],
                partials=[(1.0, 1.0, 15.0), (2.0, 0.38, 24.0), (2.98, 0.14, 42.0)],
                attack_ms=2.5, lpf_hz=6600.0, peak_norm=0.66
            )
        if name == "err_crystal_bell":
            # Pure crystal chime (B5 + F#6 shimmer)
            return cls._render_modal_notes(
                rng, 0.240, [(0.0, 987.77, 0.88), (0.035, 1479.98, 0.42)],
                partials=[(1.0, 1.0, 13.0), (2.56, 0.22, 30.0)],
                attack_ms=3.5, lpf_hz=6800.0, peak_norm=0.65
            )
        if name == "err_wind_chime":
            # Airy glass wind chime triplet (D6 -> B5 -> A5)
            return cls._render_modal_notes(
                rng, 0.250, [(0.0, 1174.66, 0.75), (0.048, 987.77, 0.68), (0.095, 880.0, 0.62)],
                partials=[(1.0, 1.0, 15.0), (2.32, 0.20, 34.0)],
                attack_ms=3.0, lpf_hz=6600.0, peak_norm=0.65
            )
        if name == "err_singing_bowl":
            # Calming Tibetan singing bowl resonance (C4 + slight harmonic beat)
            return cls._render_modal_notes(
                rng, 0.280, [(0.0, 261.63, 0.85), (0.0, 264.2, 0.45)],
                partials=[(1.0, 1.0, 9.5), (2.756, 0.35, 16.0), (5.404, 0.10, 28.0)],
                attack_ms=10.0, lpf_hz=5200.0, peak_norm=0.68
            )
        if name == "err_handpan_tap":
            # Warm meditative handpan tap (A3 -> G3)
            return cls._render_modal_notes(
                rng, 0.240, [(0.0, 220.0, 0.90), (0.075, 196.0, 0.82)],
                partials=[(1.0, 1.0, 13.0), (2.0, 0.42, 22.0), (3.0, 0.18, 36.0)],
                attack_ms=7.0, mallet_freq=650.0, mallet_gain=0.18, lpf_hz=4200.0, peak_norm=0.72
            )
        if name == "err_harp_pluck":
            # Graceful harp downward pair (G4 -> E4)
            return cls._render_modal_notes(
                rng, 0.230, [(0.0, 392.0, 0.88), (0.068, 329.63, 0.82)],
                partials=[(1.0, 1.0, 14.0), (2.0, 0.48, 22.0), (3.0, 0.20, 34.0), (4.0, 0.08, 48.0)],
                attack_ms=4.0, lpf_hz=5400.0, peak_norm=0.70
            )
        if name == "err_pizzicato":
            # Playful muted string pizzicato (D4 -> C4)
            return cls._render_modal_notes(
                rng, 0.180, [(0.0, 293.66, 0.92), (0.062, 261.63, 0.84)],
                partials=[(1.0, 1.0, 22.0), (2.0, 0.50, 36.0), (3.0, 0.22, 54.0)],
                attack_ms=3.0, mallet_freq=900.0, mallet_gain=0.18, lpf_hz=4600.0, peak_norm=0.72
            )
        if name == "err_piano_soft":
            # Cozy felt piano soft interval (E4 -> C4)
            return cls._render_modal_notes(
                rng, 0.240, [(0.0, 329.63, 0.88), (0.072, 261.63, 0.82)],
                partials=[(1.0, 1.0, 12.0), (2.0, 0.36, 20.0), (3.0, 0.12, 34.0)],
                attack_ms=7.0, lpf_hz=3800.0, peak_norm=0.70
            )
        if name == "err_rhodes_warm":
            # Smooth Rhodes electric piano bell-tine (F4 -> D4)
            return cls._render_modal_notes(
                rng, 0.240, [(0.0, 349.23, 0.88), (0.074, 293.66, 0.82)],
                partials=[(1.0, 1.0, 12.5), (2.0, 0.22, 22.0), (7.0, 0.10, 52.0)],
                attack_ms=5.5, lpf_hz=4800.0, peak_norm=0.70
            )
        if name == "err_vibraphone":
            # Mellow vibraphone pair (A4 -> F4)
            return cls._render_modal_notes(
                rng, 0.250, [(0.0, 440.0, 0.88), (0.076, 349.23, 0.80)],
                partials=[(1.0, 1.0, 11.5), (4.0, 0.16, 30.0)],
                attack_ms=6.5, lpf_hz=5000.0, peak_norm=0.70
            )
        if name == "err_water_plop":
            # Clear double water plop ('퐁당')
            return cls._render_water_drop(0.200, 360.0, 920.0, 48.0, 26.0, second_start_sec=0.068, second_scale=0.78, peak_norm=0.72)
        if name == "err_bubble_dip":
            # Cute descending bubble pop ('뽕-뿡')
            n = int(sr * 0.180)
            buf = [0.0] * n
            for start_s, f1, f2, g in [(0.0, 640.0, 340.0, 0.90), (0.068, 480.0, 250.0, 0.82)]:
                si = int(sr * start_s)
                phase = 0.0
                for i in range(si, n):
                    dt_i = i - si
                    t = dt_i / sr
                    f = f1 + (f2 - f1) * (1.0 - math.exp(-t * 36.0))
                    phase += 2.0 * math.pi * f / sr
                    env = min(1.0, dt_i / (sr * 0.004)) * math.exp(-t * 28.0)
                    buf[i] += g * math.sin(phase) * env
            return cls._normalize_soft(buf, peak_norm=0.72, lpf_hz=5200.0)
        if name == "err_bamboo_double":
            # Refreshing bamboo double tap ('똑-독')
            return cls._render_percussive_click(
                rng, 0.165, 2200.0, 5.4, 240.0, 0.92, 920.0, 6.2, 95.0, 1.32,
                second_hit_ms=56.0, second_gain=0.95, ring_freq=780.0, ring_gain=0.22, ring_decay=65.0, peak_norm=0.74
            )
        if name == "err_wood_clack":
            # Rounded hollow woodblock cue
            return cls._render_percussive_click(
                rng, 0.125, 1380.0, 4.6, 200.0, 0.95, 520.0, 5.5, 72.0, 1.42, lpf_hz=5400.0, peak_norm=0.76
            )
        if name == "err_double_knock":
            # Friendly soft wood double knock ('똑-똑')
            return cls._render_percussive_click(
                rng, 0.155, 1120.0, 3.4, 220.0, 0.88, 390.0, 4.4, 82.0, 1.28,
                second_hit_ms=54.0, second_gain=1.08, lpf_hz=5000.0, peak_norm=0.76
            )
        if name == "err_pebble_double":
            # Crisp river pebble double tap ('딱-독')
            return cls._render_percussive_click(
                rng, 0.150, 4200.0, 3.5, 420.0, 1.15, 1650.0, 4.5, 145.0, 1.15,
                second_hit_ms=52.0, second_gain=0.95, lpf_hz=6800.0, peak_norm=0.76
            )
        if name == "err_ceramic_ding":
            # Delicate teacup ceramic clink ('팅')
            return cls._render_modal_notes(
                rng, 0.190, [(0.0, 1760.0, 0.85), (0.055, 1479.98, 0.68)],
                partials=[(1.0, 1.0, 22.0), (2.42, 0.24, 48.0)],
                attack_ms=2.0, mallet_freq=3800.0, mallet_gain=0.18, lpf_hz=6600.0, peak_norm=0.66
            )
        if name == "err_temple_wood":
            # Calm single moktak/woodblock strike
            return cls._render_modal_notes(
                rng, 0.175, [(0.0, 415.3, 1.0)],
                partials=[(1.0, 1.0, 22.0), (2.48, 0.34, 44.0)],
                attack_ms=2.5, mallet_freq=1450.0, mallet_gain=0.35, lpf_hz=4800.0, peak_norm=0.74
            )
        if name == "err_raindrop_echo":
            # Gentle raindrop echo pair
            return cls._render_water_drop(0.190, 560.0, 1280.0, 56.0, 32.0, second_start_sec=0.062, second_scale=0.82, peak_norm=0.70)
        if name == "err_flute_puff":
            # Soft airy wooden flute two-note sigh (E5 -> D5)
            return cls._render_modal_notes(
                rng, 0.220, [(0.0, 659.25, 0.84), (0.075, 587.33, 0.78)],
                partials=[(1.0, 1.0, 16.0), (2.0, 0.18, 28.0)],
                attack_ms=12.0, mallet_freq=2400.0, mallet_gain=0.10, lpf_hz=4600.0, peak_norm=0.68
            )
        if name == "err_ocarina_soft":
            # Warm breathy ocarina cue (G5 -> E5)
            return cls._render_modal_notes(
                rng, 0.225, [(0.0, 783.99, 0.85), (0.075, 659.25, 0.78)],
                partials=[(1.0, 1.0, 15.0), (2.0, 0.12, 26.0), (3.0, 0.05, 40.0)],
                attack_ms=10.0, lpf_hz=4400.0, peak_norm=0.68
            )
        if name == "err_thud":
            # Soft cushioned low tap
            return cls._render_percussive_click(
                rng, 0.120, 420.0, 1.6, 175.0, 0.65, 138.0, 2.4, 52.0, 1.60, lpf_hz=3200.0, peak_norm=0.76
            )
        if name == "err_buzz":
            # Softened classic low warm tone (rounded, non-harsh)
            return cls._render_modal_notes(
                rng, 0.160, [(0.0, 220.0, 0.85), (0.050, 185.0, 0.78)],
                partials=[(1.0, 1.0, 20.0), (2.0, 0.22, 34.0)],
                attack_ms=6.0, lpf_hz=3400.0, peak_norm=0.70
            )
        if name == "err_retro_miss":
            # Gentle triangle-wave retro two-note chime (less harsh than square)
            n = int(sr * 0.160)
            buf = [0.0] * n
            for start_s, freq, g in [(0.0, 440.0, 0.85), (0.062, 349.23, 0.80)]:
                si = int(sr * start_s)
                for i in range(si, n):
                    dt_i = i - si
                    t = dt_i / sr
                    tri = (2.0 / math.pi) * math.asin(math.sin(2.0 * math.pi * freq * t))
                    env = min(1.0, dt_i / (sr * 0.004)) * math.exp(-t * 22.0)
                    buf[i] += g * tri * env
            return cls._normalize_soft(buf, peak_norm=0.68, lpf_hz=4800.0)

        # =====================================================================
        # GENERAL UI / GAME SFX
        # =====================================================================
        if name == "sfx_correct":
            return cls._render_modal_notes(
                rng, 0.130, [(0.0, 880.0, 0.85), (0.035, 1318.5, 0.65)],
                partials=[(1.0, 1.0, 22.0), (2.0, 0.25, 42.0)],
                attack_ms=3.0, lpf_hz=6400.0, peak_norm=0.62
            )
        if name == "sfx_game":
            return cls._render_modal_notes(
                rng, 0.130, [(0.0, 1046.5, 0.85), (0.035, 1567.98, 0.65)],
                partials=[(1.0, 1.0, 22.0), (2.0, 0.22, 42.0)],
                attack_ms=3.0, lpf_hz=6400.0, peak_norm=0.62
            )
        # sfx_record
        return cls._render_modal_notes(
            rng, 0.260, [(0.0, 783.99, 0.78), (0.055, 1046.5, 0.82), (0.110, 1318.5, 0.88)],
            partials=[(1.0, 1.0, 14.0), (2.0, 0.24, 28.0)],
            attack_ms=4.0, lpf_hz=6600.0, peak_norm=0.66
        )

    @classmethod
    def _write_pcm_wav(cls, path: Path, samples: List[float]) -> None:
        frames = bytearray(len(samples) * 2)
        for i, s in enumerate(samples):
            val = int(max(-32767, min(32767, s * 32767.0)))
            struct.pack_into("<h", frames, i * 2, val)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(cls._SR)
            wf.writeframes(bytes(frames))

    def _get_scaled_wav(self, key: str, volume_pct: int) -> Optional[bytes]:
        vol = max(0, min(100, int(volume_pct)))
        if vol <= 0:
            return None
        raw = self._wav_bytes.get(key)
        if not raw:
            p = self._files.get(key)
            if p and p.exists():
                raw = p.read_bytes()
                self._wav_bytes[key] = raw
            else:
                return None
        if vol >= 100:
            return raw

        cache_key = (key, vol)
        cached = self._scaled_cache.get(cache_key)
        if cached is not None:
            return cached

        if len(raw) <= 44:
            return raw
        header = raw[:44]
        pcm = array.array("h")
        pcm.frombytes(raw[44:])
        gain = vol / 100.0
        for i in range(len(pcm)):
            v = int(round(pcm[i] * gain))
            pcm[i] = 32767 if v > 32767 else (-32767 if v < -32767 else v)
        scaled = header + pcm.tobytes()
        if len(self._scaled_cache) > 192:
            self._scaled_cache.clear()
        self._scaled_cache[cache_key] = scaled
        return scaled

    def _get_playback_wav_path(self, key: str, volume_pct: int) -> Optional[Path]:
        vol = max(0, min(100, int(volume_pct)))
        if vol <= 0:
            return None
        base_path = self._files.get(key)
        if not base_path or not base_path.exists():
            return None
        if vol >= 100:
            return base_path

        cache_key = (key, vol)
        existing = self._scaled_files.get(cache_key)
        if existing and existing.exists():
            return existing

        scaled_bytes = self._get_scaled_wav(key, vol)
        if not scaled_bytes:
            return None

        target_path = self.sound_dir / f".scaled_{key}_{vol}.wav"
        if not target_path.exists():
            try:
                target_path.write_bytes(scaled_bytes)
            except OSError as exc:
                self.last_error = str(exc)
                return base_path
        self._scaled_files[cache_key] = target_path
        return target_path

    def play_key(self, theme: str, volume: Optional[int] = None) -> bool:
        if self.muted or not theme or theme == "silent":
            return False
        vol = self.key_volume if volume is None else max(0, min(100, int(volume)))
        if vol <= 0:
            return False
        resolved = KEY_SOUND_ALIASES.get(theme, theme)
        key = f"key_{resolved}"
        if key in self._files:
            return self._play_async(key, vol)
        return False

    def play_error(self, theme: Optional[str] = None, enabled: bool = True, volume: Optional[int] = None) -> bool:
        if self.muted or not enabled:
            return False
        th = self.error_theme if theme is None else theme
        if not th or th == "silent":
            return False
        vol = self.error_volume if volume is None else max(0, min(100, int(volume)))
        if vol <= 0:
            return False
        key = f"err_{th}" if f"err_{th}" in self._files else "sfx_error"
        return self._play_async(key, vol)

    def play_sfx(self, sfx_name: str, enabled: bool = True, volume: Optional[int] = None, theme: Optional[str] = None) -> bool:
        if self.muted or not enabled:
            return False
        if sfx_name == "error":
            return self.play_error(theme=theme, enabled=enabled, volume=volume)
        vol = 100 if volume is None else max(0, min(100, int(volume)))
        if vol <= 0:
            return False
        key = f"sfx_{sfx_name}"
        if key in self._files:
            return self._play_async(key, vol)
        return False

    def _play_async(self, key: str, volume_pct: int = 100) -> bool:
        target_path = self._get_playback_wav_path(key, volume_pct)
        if not target_path or not target_path.exists():
            self.last_error = f"Missing WAV asset for {key}"
            return False
        if os.name == "nt":
            try:
                import ctypes
                ok = int(ctypes.windll.winmm.PlaySoundW(str(target_path), None, 0x00020003))
                if ok == 0:
                    self.last_error = f"winmm.PlaySoundW returned 0 for {target_path.name}"
                    return False
                self.last_error = None
                return True
            except Exception as exc:
                self.last_error = repr(exc)
                return False
        else:
            for cmd in (["paplay", str(target_path)], ["aplay", "-q", str(target_path)]):
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self.last_error = None
                    return True
                except OSError:
                    continue
            self.last_error = "No Linux audio player (paplay/aplay) found"
            return False

    def verify_playback(self, key: str = "key_clack_abs", volume_pct: int = 80) -> Tuple[bool, str]:
        """Self-test audio pipeline: validates WAV structure, non-zero PCM energy, audio device, and OS playback."""
        target = self._get_playback_wav_path(key, volume_pct)
        if not target or not target.exists():
            return False, f"WAV asset missing: {key}"
        try:
            with wave.open(str(target), "rb") as wf:
                sr = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
            pcm = array.array("h")
            pcm.frombytes(frames)
            peak = max((abs(x) for x in pcm), default=0)
            dur_ms = (len(pcm) / max(1, sr)) * 1000.0
            if peak < 500 or dur_ms < 50.0:
                return False, f"WAV too weak/short: peak={peak}, dur={dur_ms:.1f}ms"
        except Exception as exc:
            return False, f"WAV parse failed: {exc}"

        if os.name == "nt":
            try:
                import ctypes
                devs = int(ctypes.windll.winmm.waveOutGetNumDevs())
                if devs <= 0:
                    return False, "No Windows waveOut audio devices found"
            except Exception as exc:
                return False, f"waveOut device check failed: {exc}"

        ok = self._play_async(key, volume_pct)
        if not ok:
            return False, f"Playback failed: {self.last_error}"
        return True, f"OK ({target.name}, {sr}Hz, {dur_ms:.1f}ms, peak={peak})"
