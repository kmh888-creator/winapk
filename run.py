"""NEXUE VM Windows Community Edition 启动入口。"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from winapk import __app_name__
from winapk.ui.andvm_window import AndVMMainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(__app_name__)
    window = AndVMMainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
