"""Entry point for Turkish Typing Trainer (100% Offline Desktop Application)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from core.session_manager import AppSessionManager
from ui.main_window import MainWindow
from ui.themes.icons import get_app_icon


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Turkish Typing Trainer (Offline Turkish Q)")
    parser.add_argument("--data-dir", type=str, default=None, help="Explicit data directory override")
    parser.add_argument("--skip-onboarding", action="store_true", help="Skip first-run dialog (for automated checks)")
    parser.add_argument("--smoke-exit-ms", type=int, default=0, help="Auto-close after N ms for GUI smoke verification")
    args = parser.parse_args(argv)

    # Set Windows AppUserModelID before QApplication so Windows Taskbar uses our custom keyboard icon!
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TurkishTypingTrainer.TurkishQ.2")
        except Exception:
            pass

    # Enable crisp High-DPI scaling across FHD / QHD / 4K displays
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Turkish Typing Trainer")
    app.setApplicationVersion("2.3.2")
    app.setWindowIcon(get_app_icon())

    explicit_dir = Path(args.data_dir) if args.data_dir else None
    app_mgr = AppSessionManager(data_dir=explicit_dir)

    win = MainWindow(app_mgr, show_onboarding_if_new=(not args.skip_onboarding))
    win.show()

    if args.smoke_exit_ms > 0:
        QTimer.singleShot(args.smoke_exit_ms, win.close)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
