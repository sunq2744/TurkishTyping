"""Turkish Q keyboard geometry, ISO/ANSI physical layout adaptation, and reverse lookup."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from core.turkish_text import tr_lower, normalize_tr


@dataclass(frozen=True)
class KeyRequirement:
    """Describes which physical key and modifiers produce a target character."""
    key_id: str
    base_char: str
    need_shift: bool = False
    need_altgr: bool = False
    finger: str = "OTHER"
    hand: str = "B"
    is_ansi_fallback: bool = False


class KeyboardEngine:
    """Loads layouts/turkish_q.json and resolves ISO vs ANSI physical keys."""

    def __init__(self, layout_path: Optional[Path] = None) -> None:
        if layout_path is None:
            layout_path = Path(__file__).resolve().parent.parent / "layouts" / "turkish_q.json"
        with open(layout_path, "r", encoding="utf-8") as f:
            self.raw_data = json.load(f)

        self.keys: List[Dict] = self.raw_data["keys"]
        self.key_by_id: Dict[str, Dict] = {k["id"]: k for k in self.keys}
        self.rows_meta: Dict[str, List[str]] = self.raw_data["rows_meta"]

    def get_visible_keys(self, physical_type: str = "ansi") -> List[Dict]:
        """Return keys positioned for either 'iso' (105-key) or 'ansi' (104-key) layout."""
        is_iso = physical_type.lower() == "iso"
        result: List[Dict] = []
        for k in self.keys:
            if k.get("iso_only") and not is_iso:
                continue
            item = dict(k)
            if is_iso:
                if "iso_row" in item:
                    item["row"] = item["iso_row"]
                if "iso_col" in item:
                    item["col"] = item["iso_col"]
                if "iso_width" in item:
                    item["width"] = item["iso_width"]
            else:
                # On ANSI, ShiftL absorbs LSGT width (already 2.25 in default width)
                pass
            result.append(item)
        result.sort(key=lambda x: (x["row"], x["col"]))
        return result

    def resolve_target_char(self, ch: str, physical_type: str = "ansi") -> Optional[KeyRequirement]:
        """Find the physical key and modifier needed to type character `ch`."""
        ch = normalize_tr(ch)
        is_iso = physical_type.lower() == "iso"

        # First pass: normal & shift layers on active physical layout
        for k in self.keys:
            if k.get("iso_only") and not is_iso:
                continue
            if k.get("is_modifier") and k.get("normal") != "\n":
                continue
            normal = k.get("normal", "")
            shift = k.get("shift", "")
            if normal == ch and normal != "":
                return KeyRequirement(k["id"], normal, False, False, k.get("finger", "OTHER"), k.get("hand", "B"))
            if shift == ch and shift != "":
                return KeyRequirement(k["id"], normal or shift, True, False, k.get("finger", "OTHER"), k.get("hand", "B"))

        # Second pass: AltGr & Shift+AltGr layers (respecting ANSI fallback keys)
        for k in self.keys:
            if k.get("iso_only") and not is_iso:
                continue
            if k.get("ansi_altgr_only") and is_iso:
                continue
            altgr = k.get("altgr", "")
            shift_altgr = k.get("shift_altgr", "")
            base = k.get("normal", "")
            if altgr == ch and altgr != "":
                return KeyRequirement(
                    k["id"],
                    base,
                    False,
                    True,
                    k.get("finger", "OTHER"),
                    k.get("hand", "B"),
                    bool(k.get("ansi_altgr_only")),
                )
            if shift_altgr == ch and shift_altgr != "":
                return KeyRequirement(
                    k["id"],
                    base,
                    True,
                    True,
                    k.get("finger", "OTHER"),
                    k.get("hand", "B"),
                    bool(k.get("ansi_altgr_only")),
                )
        return None

    def get_scope_chars(self, scope: str, custom_chars: Optional[Set[str]] = None) -> List[str]:
        """Return ordered list of lowercase base characters belonging to a practice scope."""
        home = list(self.rows_meta["home"])
        top = list(self.rows_meta["top"])
        bottom = list(self.rows_meta["bottom"])
        numbers = list(self.rows_meta["number"])

        if scope == "home_left4":
            return ["a", "s", "d", "f"]
        if scope == "home_right4":
            return ["j", "k", "l", "ş"]
        if scope == "home_base8":
            return ["a", "s", "d", "f", "j", "k", "l", "ş"]
        if scope == "home_center2":
            return ["g", "h"]
        if scope == "home_rpinky2":
            return ["ş", "i"]
        if scope == "home":
            return home
        if scope == "center_left3":
            return ["t", "g", "b"]
        if scope == "center_right3":
            return ["y", "h", "n"]
        if scope == "center_reach":
            return ["t", "y", "g", "h", "b", "n"]
        if scope == "center_home_return":
            return ["f", "j", "t", "y", "g", "h", "b", "n"]
        if scope == "top_left4":
            return ["q", "w", "e", "r"]
        if scope == "top_right4":
            return ["u", "ı", "o", "p"]
        if scope == "top_base8":
            return ["q", "w", "e", "r", "u", "ı", "o", "p"]
        if scope == "top_center2":
            return ["t", "y"]
        if scope == "top_rpinky2":
            return ["ğ", "ü"]
        if scope == "top":
            return top
        if scope == "home_top_left8":
            return ["a", "s", "d", "f", "q", "w", "e", "r"]
        if scope == "home_top_right8":
            return ["j", "k", "l", "ş", "u", "ı", "o", "p"]
        if scope == "home_top_base16":
            return ["a", "s", "d", "f", "j", "k", "l", "ş", "q", "w", "e", "r", "u", "ı", "o", "p"]
        if scope == "home_top_base16_c6":
            return [
                "a", "s", "d", "f", "j", "k", "l", "ş",
                "q", "w", "e", "r", "u", "ı", "o", "p",
                "t", "y", "g", "h", "b", "n",
            ]
        if scope == "bottom_left4":
            return ["z", "x", "c", "v"]
        if scope == "bottom_right4":
            return ["m", "ö", "ç", "."]
        if scope == "bottom_base8":
            return ["z", "x", "c", "v", "m", "ö", "ç", "."]
        if scope == "bottom_center2":
            return ["b", "n"]
        if scope == "bottom":
            return bottom
        if scope == "home_bot_left8":
            return ["a", "s", "d", "f", "z", "x", "c", "v"]
        if scope == "home_bot_right8":
            return ["j", "k", "l", "ş", "m", "ö", "ç", "."]
        if scope == "home_bot_base16":
            return ["a", "s", "d", "f", "j", "k", "l", "ş", "z", "x", "c", "v", "m", "ö", "ç", "."]
        if scope == "home_bot_base16_c6":
            return [
                "a", "s", "d", "f", "j", "k", "l", "ş",
                "z", "x", "c", "v", "m", "ö", "ç", ".",
                "t", "y", "g", "h", "b", "n",
            ]
        if scope == "home_top":
            return home + top
        if scope == "home_bottom":
            return home + bottom
        if scope == "right_pinky_ext":
            return ["p", "ğ", "ü", "ş", "i", ",", "."]
        if scope == "tr_pairs":
            return ["i", "ı", "o", "ö", "u", "ü", "c", "ç", "s", "ş", "g", "ğ"]
        if scope == "all_letters" or scope == "full":
            return home + top + bottom
        if scope == "turkish_special":
            return ["ç", "ğ", "ı", "i", "ö", "ş", "ü"]
        if scope == "numbers_symbols":
            return numbers + [",", ".", ";", ":", "!", "?", "'", "(", ")", "+", "-", "=", "/", "*", "@", "€", "₺"]
        if scope == "shift_upper":
            return home + top + bottom
        if scope == "altgr":
            return ["@", "€", "₺", "<", ">", "|", "{", "[", "]", "}", "\\", "#", "$", "½"]
        if scope == "left_hand":
            return [k["normal"] for k in self.keys if k.get("is_letter") and k.get("hand") == "L"]
        if scope == "right_hand":
            return [k["normal"] for k in self.keys if k.get("is_letter") and k.get("hand") == "R"]
        if scope.startswith("finger:"):
            target_finger = scope.split(":", 1)[1]
            return [k["normal"] for k in self.keys if k.get("is_letter") and k.get("finger") == target_finger]
        if scope == "custom" and custom_chars:
            return [tr_lower(c) if c.isalpha() else c for c in custom_chars]
        return home + top + bottom

    def get_active_key_ids(self, active_chars: Set[str], physical_type: str = "ansi") -> Tuple[Set[str], bool, bool]:
        """Map a set of active target characters to physical key IDs and modifier flags."""
        key_ids: Set[str] = set()
        needs_shift = False
        needs_altgr = False
        for ch in active_chars:
            req = self.resolve_target_char(ch, physical_type)
            if req:
                key_ids.add(req.key_id)
                if req.need_shift:
                    needs_shift = True
                if req.need_altgr:
                    needs_altgr = True
            # Also mark lowercase base letter key
            req_low = self.resolve_target_char(tr_lower(ch), physical_type)
            if req_low:
                key_ids.add(req_low.key_id)
        return key_ids, needs_shift, needs_altgr
