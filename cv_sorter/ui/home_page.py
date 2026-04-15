
from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets

from .resources import load_pixmap


class HomePage(QtWidgets.QWidget):
    search_requested = QtCore.Signal()
    classify_requested = QtCore.Signal()
    choose_folder_requested = QtCore.Signal()

    def __init__(self, ruta_logo: str):
        super().__init__()
        self.setObjectName("PageRoot")

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(18)

        topbar = QtWidgets.QFrame()
        topbar.setObjectName("TopBar")
        topbar_layout = QtWidgets.QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(12, 10, 12, 10)
        topbar_layout.setSpacing(10)

        logo = QtWidgets.QLabel()
        logo.setFixedSize(34, 34)
        pix_logo = QtGui.QPixmap(ruta_logo)
        if not pix_logo.isNull():
            logo.setPixmap(
                pix_logo.scaled(
                    34, 34,
                    QtCore.Qt.KeepAspectRatio,
                    QtCore.Qt.SmoothTransformation,
                )
            )

        topbar_title = QtWidgets.QLabel("OVEUN  |  Organización de CV")
        topbar_title.setObjectName("TopBarTitle")

        topbar_layout.addWidget(logo)
        topbar_layout.addWidget(topbar_title)
        topbar_layout.addStretch(1)
        root.addWidget(topbar)

        self.hero_layout = QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.LeftToRight)
        self.hero_layout.setSpacing(18)

        left_card = QtWidgets.QFrame()
        left_card.setObjectName("Card")
        left_layout = QtWidgets.QVBoxLayout(left_card)
        left_layout.setContentsMargins(28, 28, 28, 28)
        left_layout.setSpacing(14)

        title = QtWidgets.QLabel("Organización de CV")
        title.setObjectName("PageTitle")

        subtitle = QtWidgets.QLabel("Interfaz limpia, sin overlays raros, y con estilo separado en QSS.")
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)

        badge = QtWidgets.QLabel("Home")
        badge.setObjectName("Badge")
        badge.setAlignment(QtCore.Qt.AlignCenter)
        badge.setMaximumWidth(92)

        self.folder_title = QtWidgets.QLabel("Sin carpeta activa")
        self.folder_title.setObjectName("FolderTitle")

        self.folder_meta = QtWidgets.QLabel("Selecciona una carpeta para buscar o previsualizar clasificaciones.")
        self.folder_meta.setObjectName("FolderMeta")
        self.folder_meta.setWordWrap(True)

        button_row = QtWidgets.QHBoxLayout()
        button_row.setSpacing(10)

        self.btn_search = QtWidgets.QPushButton("Buscar CVs")
        self.btn_search.setObjectName("PrimaryButton")
        self.btn_search.setMinimumHeight(52)

        self.btn_classify = QtWidgets.QPushButton("Clasificar CVs")
        self.btn_classify.setObjectName("SecondaryButton")
        self.btn_classify.setMinimumHeight(52)

        button_row.addWidget(self.btn_search)
        button_row.addWidget(self.btn_classify)

        self.btn_choose_folder = QtWidgets.QPushButton("Elegir carpeta")
        self.btn_choose_folder.setObjectName("GhostButton")
        self.btn_choose_folder.setMinimumHeight(46)

        notes = QtWidgets.QLabel(
            "Qué cambia: la estética vive en un archivo QSS, la home usa layouts normales y el robot ya no se monta encima de nada."
        )
        notes.setObjectName("BodyText")
        notes.setWordWrap(True)

        left_layout.addWidget(badge, 0, QtCore.Qt.AlignLeft)
        left_layout.addWidget(title)
        left_layout.addWidget(subtitle)
        left_layout.addSpacing(8)
        left_layout.addWidget(self.folder_title)
        left_layout.addWidget(self.folder_meta)
        left_layout.addSpacing(6)
        left_layout.addLayout(button_row)
        left_layout.addWidget(self.btn_choose_folder)
        left_layout.addStretch(1)
        left_layout.addWidget(notes)

        right_card = QtWidgets.QFrame()
        right_card.setObjectName("IlloCard")
        right_layout = QtWidgets.QVBoxLayout(right_card)
        right_layout.setContentsMargins(22, 22, 22, 22)
        right_layout.setSpacing(12)

        self.robot_label = QtWidgets.QLabel()
        self.robot_label.setAlignment(QtCore.Qt.AlignCenter)
        robot = load_pixmap("robot_home_welcome.png", QtCore.QSize(300, 300))
        if not robot.isNull():
            self.robot_label.setPixmap(robot)

        illo_title = QtWidgets.QLabel("Interfaz estable")
        illo_title.setObjectName("SectionTitle")

        illo_text = QtWidgets.QLabel(
            "La imagen va en un bloque independiente. Si la ventana se hace estrecha, este panel baja debajo del contenido principal."
        )
        illo_text.setObjectName("BodyText")
        illo_text.setWordWrap(True)

        right_layout.addWidget(self.robot_label, 1, QtCore.Qt.AlignCenter)
        right_layout.addWidget(illo_title)
        right_layout.addWidget(illo_text)

        self.hero_layout.addWidget(left_card, 3)
        self.hero_layout.addWidget(right_card, 2)

        hero_container = QtWidgets.QWidget()
        hero_container.setLayout(self.hero_layout)
        root.addWidget(hero_container, 1)

        self.btn_search.clicked.connect(self.search_requested)
        self.btn_classify.clicked.connect(self.classify_requested)
        self.btn_choose_folder.clicked.connect(self.choose_folder_requested)

    def set_active_folder(self, folder: Path | None) -> None:
        if folder:
            self.folder_title.setText("Carpeta activa")
            self.folder_meta.setText(str(folder))
            self.btn_choose_folder.setText("Cambiar carpeta")
        else:
            self.folder_title.setText("Sin carpeta activa")
            self.folder_meta.setText("Selecciona una carpeta para buscar o previsualizar clasificaciones.")
            self.btn_choose_folder.setText("Elegir carpeta")

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        if self.width() < 980:
            self.hero_layout.setDirection(QtWidgets.QBoxLayout.TopToBottom)
        else:
            self.hero_layout.setDirection(QtWidgets.QBoxLayout.LeftToRight)
