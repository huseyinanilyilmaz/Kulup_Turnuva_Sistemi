"""Kulüp Turnuva Eşleştirme Sistemi

Çalıştırma:
    python main.py
"""

from __future__ import annotations

import sys

from PyQt5.QtWidgets import QApplication

from arayuz import AnaPencere


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Kulüp Turnuva Eşleştirme Sistemi")
    app.setStyle("Fusion")
    pencere = AnaPencere()
    pencere.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
