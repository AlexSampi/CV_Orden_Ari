
from __future__ import annotations

from pathlib import Path

import yaml
from PySide6 import QtCore, QtWidgets

from cv_sorter.buscar_indice import buscar_terminos, recrear_indice
from cv_sorter.clasificacion import compilar_sinonimos, puntuar_categorias
from cv_sorter.extraer_texto import extraer_texto
from cv_sorter.taxonomia import construir_taxonomia
from cv_sorter.utils import carpeta_datos_usuario, raiz_proyecto, ruta_recurso

from .classify_page import ClassifyPage
from .home_page import HomePage
from .search_page import SearchPage


def _cargar_config() -> dict:
    ruta = ruta_recurso("cv_sorter/config.yaml")
    return yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}


class _WorkerSignals(QtCore.QObject):
    finished = QtCore.Signal(list)
    error = QtCore.Signal(str)


class SearchWorker(QtCore.QRunnable):
    def __init__(self, folder: Path, terms: list[str], mode: str):
        super().__init__()
        self.folder = Path(folder)
        self.terms = [x.strip() for x in terms if x and x.strip()]
        self.mode = (mode or "AND").upper()
        self.signals = _WorkerSignals()

    def _listar_archivos(self, cfg: dict) -> list[Path]:
        include_ext = {e.lower() for e in (cfg.get("files", {}) or {}).get("include_ext", [])}
        if not include_ext:
            include_ext = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}

        files: list[Path] = []
        for p in self.folder.rglob("*"):
            try:
                if not p.is_file():
                    continue
                if p.name.endswith(".notas.txt"):
                    continue
                if p.suffix.lower() not in include_ext:
                    continue
                files.append(p)
            except Exception:
                continue
        return files

    def run(self) -> None:
        try:
            cfg = _cargar_config()
            files = self._listar_archivos(cfg)

            if not files:
                self.signals.finished.emit([])
                return

            index_name = ((cfg.get("paths", {}) or {}).get("index_dir", ".cv_index") or ".cv_index").strip()
            index_dir = carpeta_datos_usuario() / index_name
            index_dir.mkdir(parents=True, exist_ok=True)
            db_path = index_dir / "search_cvs.sqlite3"

            recrear_indice(db_path, files, cfg)

            if not self.terms:
                rows = [{"path": str(p), "matched": []} for p in files[:200]]
                self.signals.finished.emit(rows)
                return

            if self.mode == "NOT":
                hits = buscar_terminos(db_path, self.terms, mode="OR", max_results=50000)
                excluded = {str(Path(x["path"]).resolve()) for x in hits}
                rows = []
                for p in files:
                    key = str(p.resolve())
                    if key in excluded:
                        continue
                    rows.append({"path": str(p), "matched": []})
                    if len(rows) >= 200:
                        break
                self.signals.finished.emit(rows)
                return

            rows = buscar_terminos(db_path, self.terms, mode=self.mode, max_results=200)
            self.signals.finished.emit(rows)

        except Exception as exc:
            self.signals.error.emit(str(exc))


class ClassificationWorker(QtCore.QRunnable):
    def __init__(self, folder: Path):
        super().__init__()
        self.folder = Path(folder)
        self.signals = _WorkerSignals()

    def run(self) -> None:
        try:
            cfg = _cargar_config()
            paths_cfg = cfg.get("paths", {}) or {}
            taxonomy_root = raiz_proyecto()

            carpetas_superiores = [
                paths_cfg.get("universidad", "01_Universidad"),
                paths_cfg.get("fp", "02_FP"),
                paths_cfg.get("otras", "03_Otras certificaciones"),
            ]
            categorias = construir_taxonomia(taxonomy_root, carpetas_superiores)
            if not categorias:
                self.signals.error.emit(
                    "No se encontró taxonomía. Revisa que existan las carpetas 01_Universidad, 02_FP y 03_Otras certificaciones."
                )
                return

            sinonimos = compilar_sinonimos(cfg)
            include_ext = {e.lower() for e in (cfg.get("files", {}) or {}).get("include_ext", [])}
            if not include_ext:
                include_ext = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}

            threshold = float((cfg.get("classification", {}) or {}).get("min_confidence_to_accept", 0.55))
            rows: list[dict] = []

            for p in self.folder.rglob("*"):
                try:
                    if not p.is_file():
                        continue
                    if p.name.endswith(".notas.txt") or p.name.endswith(".clientes.txt"):
                        continue
                    if p.suffix.lower() not in include_ext:
                        continue

                    text = extraer_texto(p, cfg) or p.name
                    ranked = puntuar_categorias(text, categorias, sinonimos)

                    if ranked and float(ranked[0].get("score", 0.0)) >= threshold:
                        category = ranked[0]["ruta_relativa"]
                        score = float(ranked[0]["score"])
                    else:
                        category = "No clasificable"
                        score = 0.0

                    rows.append({
                        "path": str(p),
                        "category": category,
                        "score": score,
                    })
                except Exception:
                    continue

            rows.sort(key=lambda x: (x["category"], x["path"]))
            self.signals.finished.emit(rows)

        except Exception as exc:
            self.signals.error.emit(str(exc))


class VentanaPrincipal(QtWidgets.QMainWindow):
    def __init__(self, titulo_app: str, ruta_logo: str):
        super().__init__()
        self.setWindowTitle(titulo_app)
        self.resize(1280, 820)
        self.setMinimumSize(900, 620)

        self._threadpool = QtCore.QThreadPool.globalInstance()
        self._active_folder: Path | None = None

        central = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(central)

        self.stack = QtWidgets.QStackedWidget()
        layout.addWidget(self.stack)

        self.home_page = HomePage(ruta_logo)
        self.search_page = SearchPage()
        self.classify_page = ClassifyPage()

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.search_page)
        self.stack.addWidget(self.classify_page)

        self.statusBar().showMessage("Listo")

        self.home_page.search_requested.connect(self.open_search)
        self.home_page.classify_requested.connect(self.open_classify)
        self.home_page.choose_folder_requested.connect(self.select_folder)

        self.search_page.back_requested.connect(self.open_home)
        self.search_page.choose_folder_requested.connect(self.select_folder)
        self.search_page.search_requested.connect(self.run_search)

        self.classify_page.back_requested.connect(self.open_home)
        self.classify_page.choose_folder_requested.connect(self.select_folder)
        self.classify_page.analyze_requested.connect(self.run_classification)

        self.open_home()

    def open_home(self) -> None:
        self.stack.setCurrentWidget(self.home_page)

    def open_search(self) -> None:
        if self._active_folder is None:
            self.select_folder()
        self.stack.setCurrentWidget(self.search_page)

    def open_classify(self) -> None:
        if self._active_folder is None:
            self.select_folder()
        self.stack.setCurrentWidget(self.classify_page)

    def select_folder(self) -> None:
        start = str(self._active_folder) if self._active_folder else str(Path.home())
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Selecciona una carpeta", start)
        if not folder:
            return
        self.set_active_folder(Path(folder))

    def set_active_folder(self, folder: Path | None) -> None:
        self._active_folder = folder
        self.home_page.set_active_folder(folder)
        self.search_page.set_active_folder(folder)
        self.classify_page.set_active_folder(folder)
        self.statusBar().showMessage(f"Carpeta activa: {folder}" if folder else "Sin carpeta activa")

    def run_search(self) -> None:
        if self._active_folder is None:
            self.statusBar().showMessage("Selecciona una carpeta antes de buscar")
            return

        terms = self.search_page.input_terms.text().strip().split()
        mode = self.search_page.combo_mode.currentText().strip()

        worker = SearchWorker(self._active_folder, terms, mode)
        worker.signals.finished.connect(self._on_search_finished)
        worker.signals.error.connect(self._on_worker_error)

        self.search_page.set_busy(True, "Buscando...")
        self.statusBar().showMessage("Buscando...")
        self._threadpool.start(worker)

    def _on_search_finished(self, rows: list[dict]) -> None:
        self.search_page.set_busy(False)
        self.search_page.set_results(rows)
        self.statusBar().showMessage(f"Búsqueda completada: {len(rows)} resultado(s)")

    def run_classification(self) -> None:
        if self._active_folder is None:
            self.statusBar().showMessage("Selecciona una carpeta antes de analizar")
            return

        worker = ClassificationWorker(self._active_folder)
        worker.signals.finished.connect(self._on_classification_finished)
        worker.signals.error.connect(self._on_worker_error)

        self.classify_page.set_busy(True, "Analizando...")
        self.statusBar().showMessage("Analizando clasificación...")
        self._threadpool.start(worker)

    def _on_classification_finished(self, rows: list[dict]) -> None:
        self.classify_page.set_busy(False)
        self.classify_page.set_results(rows)
        self.statusBar().showMessage(f"Clasificación completada: {len(rows)} archivo(s)")

    def _on_worker_error(self, message: str) -> None:
        self.search_page.set_busy(False)
        self.classify_page.set_busy(False)
        self.statusBar().showMessage(message)
        QtWidgets.QMessageBox.warning(self, "Buscador de CVs", message)
