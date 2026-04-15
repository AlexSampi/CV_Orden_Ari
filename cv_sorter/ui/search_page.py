
from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets


class SearchPage(QtWidgets.QWidget):
    back_requested = QtCore.Signal()
    choose_folder_requested = QtCore.Signal()
    search_requested = QtCore.Signal()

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

        title = QtWidgets.QLabel("Buscar CVs")
        title.setObjectName("PageTitle")

        subtitle = QtWidgets.QLabel("Búsqueda con índice. La estética está fuera en QSS.")
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)

        self.folder_title = QtWidgets.QLabel("Sin carpeta activa")
        self.folder_title.setObjectName("FolderTitle")

        self.folder_meta = QtWidgets.QLabel("Selecciona una carpeta para empezar.")
        self.folder_meta.setObjectName("FolderMeta")
        self.folder_meta.setWordWrap(True)

        controls_top = QtWidgets.QHBoxLayout()
        controls_top.setSpacing(10)

        self.btn_back = QtWidgets.QPushButton("Volver")
        self.btn_back.setObjectName("GhostButton")

        self.btn_choose_folder = QtWidgets.QPushButton("Elegir carpeta")
        self.btn_choose_folder.setObjectName("SecondaryButton")

        controls_top.addWidget(self.btn_back)
        controls_top.addWidget(self.btn_choose_folder)
        controls_top.addStretch(1)

        search_row = QtWidgets.QHBoxLayout()
        search_row.setSpacing(10)

        self.input_terms = QtWidgets.QLineEdit()
        self.input_terms.setPlaceholderText('Ejemplo: "python sql"')

        self.combo_mode = QtWidgets.QComboBox()
        self.combo_mode.addItems(["AND", "OR", "NOT"])
        self.combo_mode.setMinimumWidth(110)

        self.btn_search = QtWidgets.QPushButton("Buscar")
        self.btn_search.setObjectName("PrimaryButton")
        self.btn_search.setMinimumWidth(140)

        search_row.addWidget(self.input_terms, 1)
        search_row.addWidget(self.combo_mode)
        search_row.addWidget(self.btn_search)

        self.results_info = QtWidgets.QLabel("Sin resultados todavía")
        self.results_info.setObjectName("HelperText")

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(False)
        self.tree.setUniformRowHeights(False)
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Nombre", "Ruta", "Coincidencias"])
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        self.tree.setMinimumHeight(320)

        bottom_row = QtWidgets.QHBoxLayout()
        bottom_row.setSpacing(10)

        self.btn_open = QtWidgets.QPushButton("Abrir seleccionado")
        self.btn_open.setObjectName("SecondaryButton")

        self.btn_open_folder = QtWidgets.QPushButton("Abrir carpeta contenedora")
        self.btn_open_folder.setObjectName("GhostButton")

        self.btn_clear = QtWidgets.QPushButton("Limpiar")
        self.btn_clear.setObjectName("GhostButton")

        bottom_row.addWidget(self.btn_open)
        bottom_row.addWidget(self.btn_open_folder)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.btn_clear)

        card_layout.addLayout(controls_top)
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(self.folder_title)
        card_layout.addWidget(self.folder_meta)
        card_layout.addLayout(search_row)
        card_layout.addWidget(self.results_info)
        card_layout.addWidget(self.tree, 1)
        card_layout.addLayout(bottom_row)

        root.addWidget(card, 1)

        self.btn_back.clicked.connect(self.back_requested)
        self.btn_choose_folder.clicked.connect(self.choose_folder_requested)
        self.btn_search.clicked.connect(self.search_requested)
        self.btn_clear.clicked.connect(self.clear_results)
        self.input_terms.returnPressed.connect(self.search_requested)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_selected_file())
        self.btn_open.clicked.connect(self.open_selected_file)
        self.btn_open_folder.clicked.connect(self.open_selected_parent)

    def set_active_folder(self, folder: Path | None) -> None:
        if folder:
            self.folder_title.setText("Carpeta activa")
            self.folder_meta.setText(str(folder))
        else:
            self.folder_title.setText("Sin carpeta activa")
            self.folder_meta.setText("Selecciona una carpeta para empezar.")

    def set_busy(self, busy: bool, text: str = "") -> None:
        self.btn_search.setEnabled(not busy)
        self.btn_choose_folder.setEnabled(not busy)
        self.input_terms.setEnabled(not busy)
        self.combo_mode.setEnabled(not busy)
        self.results_info.setText(text or ("Buscando..." if busy else self.results_info.text()))

    def clear_results(self) -> None:
        self.tree.clear()
        self.results_info.setText("Resultados limpiados")

    def set_results(self, rows: list[dict]) -> None:
        self.tree.clear()
        for row in rows:
            path = Path(row["path"])
            matched = ", ".join(row.get("matched", []))
            item = QtWidgets.QTreeWidgetItem([path.name, str(path), matched or "—"])
            item.setData(0, QtCore.Qt.UserRole, str(path))
            self.tree.addTopLevelItem(item)

        if rows:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
            self.results_info.setText(f"{len(rows)} resultado(s)")
        else:
            self.results_info.setText("No se han encontrado resultados")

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

    def open_selected_parent(self) -> None:
        path = self.selected_path()
        if path is None:
            return
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(path.parent)))
