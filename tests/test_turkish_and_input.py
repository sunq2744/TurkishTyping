"""TC-01 .. TC-04: Turkish i/İ/ı/I casing, special chars, Shift/CapsLock/AltGr, ISO/ANSI physical mapping."""

from core.input_mapper import InputMapper
from core.keyboard_engine import KeyboardEngine
from core.turkish_text import normalize_tr, tr_capitalize, tr_lower, tr_upper
from core.typing_engine import TypingEngine


def test_tc01_turkish_dotted_and_dotless_i_casing_and_judgment():
    assert tr_upper("i") == "İ"
    assert tr_lower("İ") == "i"
    assert tr_upper("ı") == "I"
    assert tr_lower("I") == "ı"
    assert tr_capitalize("istanbul") == "İstanbul"
    assert tr_capitalize("IĞDIR") == "Iğdır"

    eng = TypingEngine("iİıI", mode="accuracy_first")
    # Typing dotless 'ı' when dotted 'i' is expected MUST fail
    ev_wrong = eng.process_char("ı", now=1.0)
    assert ev_wrong is not None and not ev_wrong.is_correct
    assert eng.cursor == 0

    assert eng.process_char("i", now=1.2).is_correct
    assert not eng.process_char("I", now=1.4).is_correct
    assert eng.process_char("İ", now=1.6).is_correct
    assert eng.process_char("ı", now=1.8).is_correct
    assert eng.process_char("I", now=2.0).is_correct
    assert eng.is_completed


def test_tc02_all_turkish_special_chars_and_nfc():
    kb = KeyboardEngine()
    specials = ["ç", "Ç", "ğ", "Ğ", "ı", "I", "i", "İ", "ö", "Ö", "ş", "Ş", "ü", "Ü"]
    for ch in specials:
        req = kb.resolve_target_char(ch, physical_type="ansi")
        assert req is not None, f"Missing key mapping for {ch}"
    # Decomposed sequence normalization check
    assert normalize_tr("I\u0307") == "İ"


def test_tc03_internal_mapper_shift_capslock_and_altgr():
    mapper = InputMapper()
    # Physical US '[' -> 'ğ', Shift+'[' -> 'Ğ'
    assert mapper.map_key_press("[", ord("["), shift_pressed=False)[0] == "ğ"
    assert mapper.map_key_press("{", ord("{"), shift_pressed=True)[0] == "Ğ"
    # Physical US ';' -> 'ş', ''' -> 'i', Shift+''' -> 'İ'
    assert mapper.map_key_press(";", ord(";"), shift_pressed=False)[0] == "ş"
    assert mapper.map_key_press("'", ord("'"), shift_pressed=False)[0] == "i"
    assert mapper.map_key_press('"', ord('"'), shift_pressed=True)[0] == "İ"
    # Physical US 'i' -> Turkish dotless 'ı', CapsLock ON -> 'I'
    assert mapper.map_key_press("i", ord("I"), shift_pressed=False, caps_lock_on=False)[0] == "ı"
    assert mapper.map_key_press("i", ord("I"), shift_pressed=False, caps_lock_on=True)[0] == "I"
    # CapsLock ON with US ''' -> 'İ', CapsLock + Shift -> 'i'
    assert mapper.map_key_press("'", ord("'"), shift_pressed=False, caps_lock_on=True)[0] == "İ"
    assert mapper.map_key_press("'", ord("'"), shift_pressed=True, caps_lock_on=True)[0] == "i"

    # AltGr symbols (@, €, ₺, {, [, ], }, \, |)
    assert mapper.map_key_press("", ord("Q"), altgr_pressed=True)[0] == "@"
    assert mapper.map_key_press("", ord("E"), altgr_pressed=True)[0] == "€"
    assert mapper.map_key_press("", ord("T"), altgr_pressed=True)[0] == "₺"
    assert mapper.map_key_press("", ord("7"), altgr_pressed=True)[0] == "{"
    assert mapper.map_key_press("", ord("8"), altgr_pressed=True)[0] == "["
    assert mapper.map_key_press("", ord("9"), altgr_pressed=True)[0] == "]"
    assert mapper.map_key_press("", ord("0"), altgr_pressed=True)[0] == "}"
    assert mapper.map_key_press("", ord("-"), altgr_pressed=True)[0] == "\\"


def test_tc04_iso_vs_ansi_physical_layouts_and_fallbacks():
    kb = KeyboardEngine()
    mapper = InputMapper(kb)

    iso_ids = {k["id"] for k in kb.get_visible_keys("iso")}
    ansi_ids = {k["id"] for k in kb.get_visible_keys("ansi")}
    assert "LSGT" in iso_ids
    assert "LSGT" not in ansi_ids

    # On ISO physical keyboard, scancode 0x56 produces < / > / |
    assert mapper.map_key_press("<", 0, physical_type="iso", native_scan_code=0x56)[0] == "<"
    assert mapper.map_key_press(">", 0, shift_pressed=True, physical_type="iso", native_scan_code=0x56)[0] == ">"
    assert mapper.map_key_press("|", 0, altgr_pressed=True, physical_type="iso", native_scan_code=0x56)[0] == "|"

    # On ANSI physical keyboard (lacking scancode 0x56), AltGr+Z/X/C & number-row AltGr produce < / > / |
    assert mapper.map_key_press("", ord("Z"), altgr_pressed=True, physical_type="ansi")[0] == "<"
    assert mapper.map_key_press("", ord("X"), altgr_pressed=True, physical_type="ansi")[0] == ">"
    assert mapper.map_key_press("", ord("C"), altgr_pressed=True, physical_type="ansi")[0] == "|"

    # Hangul IME warning detection
    ch, warn = mapper.map_key_press("ㅁ", 0)
    assert ch is None and warn == "ime_hangul_detected"
