
from __future__ import annotations

from PySide6 import QtWidgets

from cv_sorter.utils import ruta_recurso


def load_stylesheet() -> str:
    qss_path = ruta_recurso("cv_sorter/ui/styles.qss")
    try:
        return qss_path.read_text(encoding="utf-8")
    except Exception:
        return ""


def apply_app_styles(app: QtWidgets.QApplication) -> None:
    app.setStyleSheet(load_stylesheet())
