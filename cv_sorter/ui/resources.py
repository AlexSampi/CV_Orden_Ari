
from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore, QtGui

from cv_sorter.utils import ruta_recurso


def asset_path(name: str) -> Path:
    candidates = [
        f"assets/{name}",
        f"cv_sorter/assets/{name}",
        name,
    ]
    for rel in candidates:
        p = ruta_recurso(rel)
        if p.exists():
            return p
    return ruta_recurso(f"assets/{name}")


def load_pixmap(name: str, max_size: QtCore.QSize | None = None) -> QtGui.QPixmap:
    pix = QtGui.QPixmap(str(asset_path(name)))
    if pix.isNull():
        return pix
    if max_size is not None:
        pix = pix.scaled(
            max_size,
            QtCore.Qt.KeepAspectRatio,
            QtCore.Qt.SmoothTransformation,
        )
    return pix
