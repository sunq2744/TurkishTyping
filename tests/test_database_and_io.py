"""TC-17 .. TC-21: Multi-profile isolation, WAL persistence/recovery, migrations, UTF-8/CP1254 TXT & CSV, Portable mode."""

import sqlite3
from pathlib import Path
import pytest

from core.lesson_generator import load_text_file_safely
from core.session_manager import AppSessionManager
from core.typing_engine import TypingEngine
from database.db_manager import DatabaseManager, resolve_data_directory
from database.schema import LATEST_SCHEMA_VERSION, MIGRATIONS


def test_tc17_multi_profile_complete_isolation(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    try:
        p1_id = mgr.profile_id
        mgr.repo.add_excluded_word(p1_id, "elma", "p1_only")
        eng = TypingEngine("ada", mode="accuracy_first")
        for idx, c in enumerate("ada"):
            eng.process_char(c, now=1.0 + idx * 0.2)
        mgr.repo.record_completed_session(p1_id, "free", "drill", eng.get_metrics(now=2.0))

        p2 = mgr.repo.create_profile("두번째 학습자", {"theme": "dark"})
        mgr.switch_profile(p2["id"])

        assert mgr.settings["theme"] == "dark"
        assert "elma" not in mgr.repo.get_excluded_words_set(p2["id"])
        assert mgr.repo.get_char_stats_map(p2["id"]) == {}
    finally:
        mgr.shutdown()


def test_tc18_session_persistence_abrupt_reopen_and_backup_restore(tmp_path: Path):
    mgr = AppSessionManager(data_dir=tmp_path)
    pid = mgr.profile_id
    eng = TypingEngine("ışık", mode="accuracy_first")
    for idx, c in enumerate("ışık"):
        eng.process_char(c, now=1.0 + idx * 0.25)
    mgr.repo.record_completed_session(pid, "curriculum", "s4", eng.get_metrics(now=2.5), stage_no=4)
    backup_file = mgr.db.create_backup(tmp_path / "manual_snap.db", prefix="manual")

    # Simulate abrupt exit without calling shutdown(), then reopen fresh manager
    mgr.db.conn.close()

    mgr2 = AppSessionManager(data_dir=tmp_path)
    try:
        cmap = mgr2.repo.get_char_stats_map(pid)
        assert cmap["ı"]["attempts"] == 2
        assert cmap["ş"]["attempts"] == 1

        # Mutate and restore from backup
        mgr2.repo.add_excluded_word(pid, "ışık", "temp")
        mgr2.db.restore_backup(backup_file)
        assert "ışık" not in mgr2.repo.get_excluded_words_set(pid)
    finally:
        mgr2.shutdown()


def test_tc19_schema_migration_preserves_existing_user_data(tmp_path: Path):
    db_file = tmp_path / "turkish_typing.db"
    conn = sqlite3.connect(str(db_file))
    # Bootstrap ONLY schema v1 manually and insert user profile
    for stmt in MIGRATIONS[1]:
        conn.execute(stmt)
    conn.execute("INSERT INTO schema_migrations(version, applied_at) VALUES (1, '2026-01-01T00:00:00');")
    conn.execute(
        "INSERT INTO profiles(name, created_at, last_active_at, current_stage) VALUES ('기존사용자', '2026-01-01', '2026-01-01', 7);"
    )
    conn.commit()
    conn.close()

    # Opening DatabaseManager must migrate v1 -> v2 while keeping '기존사용자' at stage 7!
    dbm = DatabaseManager(data_dir=tmp_path)
    try:
        assert dbm.get_schema_version() == LATEST_SCHEMA_VERSION
        row = dbm.conn.execute("SELECT name, current_stage FROM profiles WHERE name='기존사용자';").fetchone()
        assert row is not None and int(row["current_stage"]) == 7
    finally:
        dbm.close()


def test_tc20_utf8_and_windows1254_txt_and_turkish_csv_roundtrip(tmp_path: Path):
    tr_sample = "Şemsiye ve yağmur: ılık rüzgâr, çözüm, gökyüzü, İSTANBUL!"

    f_utf8 = tmp_path / "sample_utf8.txt"
    f_utf8.write_text(tr_sample, encoding="utf-8")
    txt1, enc1 = load_text_file_safely(f_utf8)
    assert txt1 == tr_sample and "utf-8" in enc1

    f_1254 = tmp_path / "sample_1254.txt"
    f_1254.write_bytes(tr_sample.encode("cp1254"))
    txt2, enc2 = load_text_file_safely(f_1254)
    assert txt2 == tr_sample and enc2 == "cp1254"

    f_bin = tmp_path / "corrupt.txt"
    f_bin.write_bytes(b"\x00\xff\xfe\x00binary")
    with pytest.raises(ValueError):
        load_text_file_safely(f_bin)

    # CSV Turkish roundtrip
    mgr = AppSessionManager(data_dir=tmp_path / "csv_db")
    try:
        mgr.repo.add_user_word(mgr.profile_id, "gökkuşağı", "rainbow", "무지개")
        mgr.repo.toggle_favorite_word(mgr.profile_id, "gökkuşağı")
        csv_path = tmp_path / "exported_words.csv"
        cnt = mgr.repo.export_wordbook_csv(mgr.profile_id, csv_path)
        assert cnt >= 1

        p2 = mgr.repo.create_profile("가져오기테스트")
        added, _ = mgr.repo.import_wordbook_csv(p2["id"], csv_path)
        assert added >= 1
        assert "gökkuşağı" in mgr.repo.list_favorite_words(p2["id"])
    finally:
        mgr.shutdown()


def test_tc21_portable_directory_resolution(tmp_path: Path):
    custom_port = tmp_path / "usb_portable_data"
    resolved = resolve_data_directory(explicit_dir=custom_port)
    assert resolved == custom_port and resolved.exists()
