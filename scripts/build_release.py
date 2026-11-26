"""
Packaging helper script for Windows Portable (`--onedir`, LGPLv3 compliant) & Standard Distribution.
Copies `THIRD_PARTY_NOTICES.md`, `LICENSE`, `README.md`, `layouts/`, `dictionaries/`, and `locales/`
alongside dynamic PySide6 shared libraries so end users retain full LGPLv3 replacement rights.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build_onedir(portable: bool = True) -> Path:
    dist_name = "TurkishTypingTrainer_Portable" if portable else "TurkishTypingTrainer"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",          # LGPLv3 compliant directory mode (never monolithic --onefile)
        "--windowed",
        "--name", dist_name,
        "--add-data", f"{ROOT / 'layouts'};layouts",
        "--add-data", f"{ROOT / 'dictionaries'};dictionaries",
        "--add-data", f"{ROOT / 'locales'};locales",
        str(ROOT / "main.py"),
    ]
    subprocess.run(cmd, cwd=str(ROOT), check=True)
    out_dir = ROOT / "dist" / dist_name
    for doc in ("LICENSE", "THIRD_PARTY_NOTICES.md", "README.md"):
        src = ROOT / doc
        if src.exists():
            shutil.copy2(src, out_dir / doc)
    if portable:
        (out_dir / "portable.flag").write_text("portable=1\n", encoding="utf-8")
        (out_dir / "portable_data").mkdir(exist_ok=True)
    return out_dir


if __name__ == "__main__":
    is_port = "--standard" not in sys.argv
    built = build_onedir(portable=is_port)
    print("Built package at:", built)
