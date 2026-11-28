"""Dual-mode Turkish Q input mapper (OS Native Turkish Q vs App-Internal US->TR-Q mapping)."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from core.keyboard_engine import KeyboardEngine
from core.turkish_text import normalize_tr, tr_upper, tr_lower


class InputMapper:
    """
    Translates key events into Turkish Q characters without touching OS-wide settings.

    Modes:
    - 'internal_tr_q': Maps physical US/ANSI or ISO keys to Turkish Q characters internally.
                       If the OS is already sending a native Turkish character (e.g. 'ş', 'ğ'),
                       passes it through cleanly as well.
    - 'os_native': Uses the character produced by the OS Turkish Q IME directly, while
                   providing optional ANSI `< > |` AltGr fallback if physical key 0x56 is absent.
    """

    def __init__(self, keyboard_engine: Optional[KeyboardEngine] = None) -> None:
        self.kb = keyboard_engine or KeyboardEngine()
        self._us_map: Dict[str, Dict] = {}
        for k in self.kb.keys:
            us_k = k.get("us_key")
            us_s = k.get("us_shift")
            if us_k:
                self._us_map[us_k] = k
            if us_s and us_s not in self._us_map:
                self._us_map[us_s] = k

    def map_key_press(
        self,
        raw_text: str,
        qt_key: int,
        shift_pressed: bool = False,
        altgr_pressed: bool = False,
        caps_lock_on: bool = False,
        input_mode: str = "internal_tr_q",
        physical_type: str = "ansi",
        native_virtual_key: int = 0,
        native_scan_code: int = 0,
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Convert a single key press into (mapped_char, warning_code).
        Returns (None, None) for pure modifier keys or non-printable navigation keys.
        """
        raw_text = normalize_tr(raw_text or "")

        # Detect Hangul Jamo / Syllables accidentally typed when Korean IME is active!
        if raw_text and ("\u3130" <= raw_text[0] <= "\u318F" or "\uAC00" <= raw_text[0] <= "\uD7A3"):
            return None, "ime_hangul_detected"

        # Handle ISO extra key: Windows scancode 0x56 (86) / VK_OEM_102 (0xE2), Linux X11/Wayland scancode 94 (0x5E)
        if native_scan_code in (0x56, 0x5E) or native_virtual_key == 0xE2:
            iso_key = self.kb.key_by_id["LSGT"]
            if altgr_pressed:
                return iso_key["altgr"], None
            if shift_pressed:
                return iso_key["shift"], None
            return iso_key["normal"], None

        if input_mode == "os_native":
            # In OS native mode, still support ANSI AltGr fallback for < > | if user lacks ISO key
            if physical_type.lower() == "ansi" and altgr_pressed and raw_text.lower() in ("z", "x", "c"):
                fb = {"z": "<", "x": ">", "c": "|"}[raw_text.lower()]
                return fb, None
            if raw_text and (raw_text == "\n" or raw_text == "\r" or raw_text.isprintable()):
                return ("\n" if raw_text == "\r" else raw_text), None
            return None, None

        # --- Internal Turkish Q Mapping Mode ('internal_tr_q') ---
        # Determine physical US key symbol from Qt keycode first (so Ctrl+Alt / AltGr when raw_text is empty still works!)
        us_base = self._qt_key_to_us_base(qt_key, raw_text)
        if us_base == "\n":
            return "\n", None
        if us_base == " ":
            return " ", None

        # If OS already has Turkish Q active and sent a Turkish-specific char directly (ğ, ü, ş, ı, İ, ö, ç), accept it!
        if raw_text in ("ğ", "Ğ", "ü", "Ü", "ş", "Ş", "ı", "İ", "ö", "Ö", "ç", "Ç", "₺", "€"):
            return raw_text, None

        if us_base and us_base in self._us_map:
            key_def = self._us_map[us_base]
            is_iso = physical_type.lower() == "iso"

            if altgr_pressed:
                if key_def.get("ansi_altgr_only") and is_iso:
                    return None, None
                out = key_def.get("shift_altgr") if shift_pressed else key_def.get("altgr")
                if not out and shift_pressed:
                    out = key_def.get("altgr")
                return (out if out else None), None

            is_letter = bool(key_def.get("is_letter"))
            if is_letter:
                # CapsLock inverts letter case using strict Turkish casing (i<->İ, ı<->I)
                effective_upper = shift_pressed ^ caps_lock_on
                base_lower = key_def["normal"]
                return (tr_upper(base_lower) if effective_upper else tr_lower(base_lower)), None
            else:
                out = key_def.get("shift") if shift_pressed else key_def.get("normal")
                return (out if out else None), None

        if raw_text and raw_text.isprintable():
            return raw_text, None
        return None, None

    @staticmethod
    def _qt_key_to_us_base(qt_key: int, raw_text: str) -> Optional[str]:
        """Map Qt.Key integer constants (ASCII-aligned for printable US keys) to base US key."""
        # Qt.Key_Return = 0x01000004, Qt.Key_Enter = 0x01000005
        if qt_key in (0x01000004, 0x01000005) or raw_text in ("\r", "\n"):
            return "\n"
        if qt_key == 0x20 or raw_text == " ":
            return " "
        # Qt.Key_A (0x41) .. Qt.Key_Z (0x5A)
        if 0x41 <= qt_key <= 0x5A:
            return chr(qt_key).lower()
        # Qt.Key_0 (0x30) .. Qt.Key_9 (0x39)
        if 0x30 <= qt_key <= 0x39:
            return chr(qt_key)
        # Shifted US number/symbol keys back to physical US base key
        us_punct_from_qt = {
            0x60: "`", 0x7E: "`",   # ` ~
            0x21: "1", 0x40: "2", 0x23: "3", 0x24: "4", 0x25: "5",
            0x5E: "6", 0x26: "7", 0x2A: "8", 0x28: "9", 0x29: "0",
            0x2D: "-", 0x5F: "-",   # - _
            0x3D: "=", 0x2B: "=",   # = +
            0x5B: "[", 0x7B: "[",   # [ {
            0x5D: "]", 0x7D: "]",   # ] }
            0x5C: "\\", 0x7C: "\\", # \ |
            0x3B: ";", 0x3A: ";",   # ; :
            0x27: "'", 0x22: "'",   # ' "
            0x2C: ",", 0x3C: ",",   # , <
            0x2E: ".", 0x3E: ".",   # . >
            0x2F: "/", 0x3F: "/",   # / ?
        }
        if qt_key in us_punct_from_qt:
            return us_punct_from_qt[qt_key]
        if raw_text and len(raw_text) == 1 and ord(raw_text) in us_punct_from_qt:
            return us_punct_from_qt[ord(raw_text)]
        if raw_text and len(raw_text) == 1 and "a" <= raw_text.lower() <= "z":
            return raw_text.lower()
        return None
