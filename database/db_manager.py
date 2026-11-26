"""SQLite connection manager, WAL crash protection, portable directory resolution, and backup."""

from __future__ import annotations

import os
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from database.schema import LATEST_SCHEMA_VERSION, MIGRATIONS


def resolve_data_directory(explicit_dir: Optional[Path] = None) -> Path:
    """
    Resolve user data directory cleanly separated from executable files.
    - If `explicit_dir` is given (e.g. tests), use it.
    - If `portable.flag` or `portable_data/` exists next to main.py / executable, use `./portable_data/`.
    - Otherwise use OS local app data directory (`%LOCALAPPDATA%/TurkishTypingTrainer` or `~/.local/share/TurkishTypingTrainer`).
    """
    if explicit_dir is not None:
        explicit_dir.mkdir(parents=True, exist_ok=True)
        return explicit_dir

    if getattr(sys, "frozen", False):
        app_root = Path(sys.executable).resolve().parent
    else:
        app_root = Path(__file__).resolve().parent.parent

    portable_flag = app_root / "portable.flag"
    portable_dir = app_root / "portable_data"
    if portable_flag.exists() or portable_dir.exists():
        portable_dir.mkdir(parents=True, exist_ok=True)
        return portable_dir

    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        target = base / "TurkishTypingTrainer"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
        target = base / "TurkishTypingTrainer"

    target.mkdir(parents=True, exist_ok=True)
    return target


class DatabaseManager:
    """Manages SQLite connection, WAL mode, schema migrations, and safe online backups."""

    def __init__(self, data_dir: Optional[Path] = None, db_filename: str = "turkish_typing.db") -> None:
        self.data_dir: Path = resolve_data_directory(data_dir)
        self.db_path: Path = self.data_dir / db_filename
        self.backup_dir: Path = self.data_dir / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        self.conn: sqlite3.Connection = self._connect()
        self.apply_migrations()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def get_schema_version(self) -> int:
        cur = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations';"
        )
        if cur.fetchone() is None:
            return 0
        row = self.conn.execute("SELECT COALESCE(MAX(version), 0) AS v FROM schema_migrations;").fetchone()
        return int(row["v"]) if row else 0

    def apply_migrations(self) -> int:
        """Apply pending schema migrations idempotently while preserving user data."""
        current = self.get_schema_version()
        if current > 0 and current < LATEST_SCHEMA_VERSION:
            # Create automatic pre-migration backup before altering schema
            self.create_backup(prefix="pre_migration")

        for ver in sorted(MIGRATIONS.keys()):
            if ver > current:
                with self.conn:
                    for stmt in MIGRATIONS[ver]:
                        self.conn.execute(stmt)
                    self.conn.execute(
                        "INSERT OR REPLACE INTO schema_migrations(version, applied_at) VALUES (?, ?);",
                        (ver, datetime.now().isoformat(timespec="seconds")),
                    )
                current = ver
        return current

    def create_backup(self, target_path: Optional[Path] = None, prefix: str = "auto") -> Path:
        """Use SQLite online backup API so WAL transactions are cleanly snapshotted."""
        if target_path is None:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target_path = self.backup_dir / f"{prefix}_backup_{stamp}.db"
        target_path.parent.mkdir(parents=True, exist_ok=True)

        dest_conn = sqlite3.connect(str(target_path))
        try:
            self.conn.backup(dest_conn)
        finally:
            dest_conn.close()

        # Rotate auto backups (keep latest 7)
        if prefix == "auto":
            autos = sorted(self.backup_dir.glob("auto_backup_*.db"))
            for old in autos[:-7]:
                try:
                    old.unlink()
                except OSError:
                    pass
        return target_path

    def restore_backup(self, backup_file: Path) -> None:
        """Validate backup integrity before safely replacing active database."""
        if not backup_file.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")

        check_conn = sqlite3.connect(str(backup_file))
        try:
            res = check_conn.execute("PRAGMA integrity_check;").fetchone()
            if not res or res[0] != "ok":
                raise ValueError("Invalid or corrupted SQLite backup file.")
        finally:
            check_conn.close()

        # Backup current state before overwriting
        self.create_backup(prefix="pre_restore")
        self.conn.close()
        for suffix in ("-wal", "-shm"):
            wal_file = Path(str(self.db_path) + suffix)
            if wal_file.exists():
                wal_file.unlink()
        shutil.copy2(str(backup_file), str(self.db_path))
        self.conn = self._connect()
        self.apply_migrations()

    def close(self) -> None:
        try:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        except sqlite3.Error:
            pass
        self.conn.close()
