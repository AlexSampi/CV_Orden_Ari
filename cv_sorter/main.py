
from __future__ import annotations

import sys
import traceback
from pathlib import Path

import yaml
from PySide6 import QtWidgets

from cv_sorter.ui.theme import apply_app_styles
from cv_sorter.ui_main import VentanaPrincipal
from cv_sorter.utils import asegurar_carpeta, raiz_proyecto, ruta_recurso, sello_fecha


def cargar_config(ruta_config: Path) -> dict:
    return yaml.safe_load(ruta_config.read_text(encoding="utf-8")) or {}


def main() -> None:
    raiz = raiz_proyecto()
    config = cargar_config(ruta_recurso("cv_sorter/config.yaml"))

    def _hook(exc_type, exc, tb):
        try:
            carpeta_logs = raiz / config["paths"]["logs"]
            asegurar_carpeta(carpeta_logs)
            (carpeta_logs / f"crash_{sello_fecha()}.txt").write_text(
                "".join(traceback.format_exception(exc_type, exc, tb)),
                encoding="utf-8",
                errors="ignore",
            )
        except Exception:
            pass

    sys.excepthook = _hook

    app = QtWidgets.QApplication(sys.argv)
    apply_app_styles(app)

    logo = str(ruta_recurso("logo.jpg"))
    ventana = VentanaPrincipal("Organización de CV", logo)

    carpeta_logs = raiz / config["paths"]["logs"]
    asegurar_carpeta(carpeta_logs)

    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
