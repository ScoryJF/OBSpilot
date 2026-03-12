"""Dialogue de connexion OBS."""

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from obspilot.config import OBS_HOST, OBS_PASSWORD, OBS_PORT


class ConnectionDialog(QDialog):
    """Dialogue pour configurer et établir la connexion OBS WebSocket."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connexion OBS")
        self.setFixedSize(320, 200)
        self.setStyleSheet("""
            QDialog { background: #2b2b2b; }
            QLabel { color: #ddd; }
            QLineEdit, QSpinBox {
                background: #3a3a3a; color: white; border: 1px solid #555; padding: 4px;
            }
        """)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.host_input = QLineEdit(OBS_HOST)
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(OBS_PORT)
        self.password_input = QLineEdit(OBS_PASSWORD)
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Hôte :", self.host_input)
        form.addRow("Port :", self.port_input)
        form.addRow("Mot de passe :", self.password_input)
        layout.addLayout(form)

        self._status_label = QLabel("")
        self._status_label.setStyleSheet("color: #888;")
        layout.addWidget(self._status_label)

        btn_layout = QHBoxLayout()
        self._connect_btn = QPushButton("Connecter")
        self._connect_btn.setStyleSheet(
            "QPushButton { background: #2196f3; color: white; padding: 8px; border: none; }"
            "QPushButton:hover { background: #42a5f5; }"
        )
        self._connect_btn.clicked.connect(self.accept)

        self._cancel_btn = QPushButton("Annuler")
        self._cancel_btn.setStyleSheet(
            "QPushButton { background: #555; color: white; padding: 8px; border: none; }"
        )
        self._cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self._connect_btn)
        btn_layout.addWidget(self._cancel_btn)
        layout.addLayout(btn_layout)

    @property
    def host(self) -> str:
        return self.host_input.text().strip()

    @property
    def port(self) -> int:
        return self.port_input.value()

    @property
    def password(self) -> str:
        return self.password_input.text()
