"""Procedural WAV sound synthesizer and zero-dependency async playback."""

from __future__ import annotations

import math
import os
import random
import struct
import subprocess
import wave
from pathlib import Path
from typing import Dict, Optional


class SoundManager:
    """
    Generates royalty-free, redistributable procedural WAV sounds (MIT/Public Domain)
    and plays them asynchronously without blocking the UI thread.
    - Keystroke sounds default to 'silent' (disabled).
    - General SFX default to enabled.
    """

    def __init__(self, sound_dir: Path) -> None:
        self.sound_dir = sound_dir
        self.sound_dir.mkdir(parents=True, exist_ok=True)
        self.muted: bool = False
        self._files: Dict[str, Path] = {}
        self._ensure_synthesized_assets()

    def _ensure_synthesized_assets(self) -> None:
        specs = {
            "key_mechanical": (950.0, 0.024, 0.28, True),
            "key_typewriter": (520.0, 0.032, 0.35, True),
            "key_electronic": (1320.0, 0.018, 0.18, False),
            "sfx_correct": (880.0, 0.045, 0.20, False),
            "sfx_error": (210.0, 0.095, 0.32, False),
            "sfx_game": (1046.0, 0.065, 0.25, False),
            "sfx_record": (1318.0, 0.160, 0.28, False),
        }
        rng = random.Random(42)
        for name, (freq, dur, vol, add_click) in specs.items():
            p = self.sound_dir / f"{name}.wav"
            self._files[name] = p
            if not p.exists():
                self._write_tone_wav(p, freq, dur, vol, add_click, rng)

    @staticmethod
    def _write_tone_wav(
        path: Path, freq: float, duration_sec: float, volume: float, add_noise: bool, rng: random.Random
    ) -> None:
        sample_rate = 22050
        n_samples = max(1, int(sample_rate * duration_sec))
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            # Fast exponential envelope so clicks feel crisp and unobtrusive
            env = math.exp(-t * (38.0 if duration_sec < 0.06 else 16.0))
            sig = math.sin(2.0 * math.pi * freq * t)
            if add_noise and i < int(sample_rate * 0.006):
                sig = 0.45 * sig + 0.55 * rng.uniform(-1.0, 1.0)
            val = int(max(-32767, min(32767, sig * env * volume * 32767)))
            frames.extend(struct.pack("<h", val))

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

    def play_key(self, theme: str) -> None:
        if self.muted or not theme or theme == "silent":
            return
        key = f"key_{theme}"
        if key in self._files:
            self._play_async(self._files[key])

    def play_sfx(self, sfx_name: str, enabled: bool = True) -> None:
        if self.muted or not enabled:
            return
        key = f"sfx_{sfx_name}"
        if key in self._files:
            self._play_async(self._files[key])

    @staticmethod
    def _play_async(wav_path: Path) -> None:
        if not wav_path.exists():
            return
        if os.name == "nt":
            try:
                import winsound
                winsound.PlaySound(
                    str(wav_path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
            except Exception:
                pass
        else:
            # Non-blocking lightweight fallback on Linux SBC/Desktop if aplay/paplay exists
            for cmd in (["paplay", str(wav_path)], ["aplay", "-q", str(wav_path)]):
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
                except OSError:
                    continue
