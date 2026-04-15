
from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets


class ClassifyPage(QtWidgets.QWidget):
    back_requested = QtCore.Signal()
    choose_folder_requested = QtCore.Signal()
    analyze_requested = QtCore.Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("PageRoot")

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(18)

        card = QtWidgets.QFrame()
        card.setObjectName("Card")
        card_layout = QtWidgets.QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(14)

        title = QtWidgets.QLabel("Clasificar CVs")
        title.setObjectName("PageTitle")

        subtitle = QtWidgets.QLabel(
            "Vista de previsualización segura. Muestra la categoría sugerida y la puntuación; no mueve archivos automáticamente."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)

        self.folder_title = QtWidgets.QLabel("Sin carpeta activa")
        self.folder_title.setObjectName("FolderTitle")

        self.folder_meta = QtWidgets.QLabel("Selecciona una carpeta con CVs para analizar.")
        self.folder_meta.setObjectName("FolderMeta")
        self.folder_meta.setWordWrap(True)

        controls_top = QtWidgets.QHBoxLayout()
        controls_top.setSpacing(10)

        self.btn_back = QtWidgets.QPushButton("Volver")
        self.btn_back.setObjectName("GhostButton")

        self.btn_choose_folder = QtWidgets.QPushButton("Elegir carpeta")
        self.btn_choose_folder.setObjectName("SecondaryButton")

        self.btn_analyze = QtWidgets.QPushButton("Analizar")
        self.btn_analyze.setObjectName("PrimaryButton")
        self.btn_analyze.setMinimumWidth(140)

        controls_top.addWidget(self.btn_back)
        controls_top.addWidget(self.btn_choose_folder)
        controls_top.addStretch(1)
        controls_top.addWidget(self.btn_analyze)

        self.info = QtWidgets.QLabel("Sin resultados todavía")
        self.info.setObjectName("HelperText")

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(["Nombre", "Categoría sugerida", "Score", "Ruta"])
        self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(3, QtWidgets.QHeaderView.Stretch)
        self.tree.setMinimumHeight(320)

        bottom_row = QtWidgets.QHBoxLayout()
        bottom_row.setSpacing(10)

        self.btn_open = QtWidgets.QPushButton("Abrir seleccionado")
        self.btn_open.setObjectName("SecondaryButton")

        self.btn_clear = QtWidgets.QPushButton("Limpiar")
        self.btn_clear.setObjectName("GhostButton")

        bottom_row.addWidget(self.btn_open)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.btn_clear)

        card_layout.addLayout(controls_top)
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(self.folder_title)
        card_layout.addWidget(self.folder_meta)
        card_layout.addWidget(self.info)
        card_layout.addWidget(self.tree, 1)
        card_layout.addLayout(bottom_row)

        root.addWidget(card, 1)

        self.btn_back.clicked.connect(self.back_requested)
        self.btn_choose_folder.clicked.connect(self.choose_folder_requested)
        self.btn_analyze.clicked.connect(self.analyze_requested)
        self.btn_clear.clicked.connect(self.clear_results)
        self.btn_open.clicked.connect(self.open_selected_file)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_selected_file())

    def set_active_folder(self, folder: Path | None) -> None:
        if folder:
            self.folder_title.setText("Carpeta activa")
            self.folder_meta.setText(str(folder))
        else:
            self.folder_title.setText("Sin carpeta activa")
            self.folder_meta.setText("Selecciona una carpeta con CVs para analizar.")

    def set_busy(self, busy: bool, text: str = "") -> None:
        self.btn_analyze.setEnabled(not busy)
        self.btn_choose_folder.setEnabled(not busy)
        self.info.setText(text or ("Analizando..." if busy else self.info.text()))

    def clear_results(self) -> None:
        self.tree.clear()
        self.info.setText("Resultados limpiados")

    def set_results(self, rows: list[dict]) -> None:
        self.tree.clear()
        for row in rows:
            path = Path(row["path"])
            score = row.get("score", 0.0)
            item = QtWidgets.QTreeWidgetItem([
                path.name,
                row.get("category", "No clasificable"),
                f"{score:.2f}",
                str(path),
            ])
            item.setData(0, QtCore.Qt.UserRole, str(path))
            self.tree.addTopLevelItem(item)

        if rows:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
            self.info.setText(f"{len(rows)} archivo(s) analizado(s)")
        else:
            self.info.setText("No se han encontrado archivos clasificables")

    def selected_path(self) -> Path | None:
        item = self.tree.currentItem()
        if item is None:
            return None
        raw = item.data(0, QtCore.Qt.UserRole)
        return Path(raw) if raw else None

    def open_selected_file(self) -> None:
        path = self.selected_path()
        if path is None:
            return
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(path)))
