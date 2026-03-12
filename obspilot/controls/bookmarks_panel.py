"""Panneau de favoris (URLs) pour le navigateur intégré."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    from obspilot.db.repo_favorites import FavoriteRepository


class BookmarksPanel(QWidget):
    """Liste d'URLs favorites cliquables, avec persistance DB optionnelle."""

    url_selected = Signal(str)

    DEFAULT_BOOKMARKS = [
        ("Google", "https://www.google.com"),
        ("Wikipedia", "https://www.wikipedia.org"),
        ("YouTube", "https://www.youtube.com"),
    ]

    def __init__(self, favorite_repo: FavoriteRepository | None = None, parent=None):
        super().__init__(parent)
        self._repo = favorite_repo

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QLabel("Favoris")
        header.setStyleSheet("color: white; font-weight: bold;")
        layout.addWidget(header)

        self._list = QListWidget()
        self._list.setStyleSheet("""
            QListWidget { background: #2a2a2a; color: #ddd; border: 1px solid #555; }
            QListWidget::item { padding: 4px; }
            QListWidget::item:hover { background: #3a3a3a; }
        """)
        self._list.itemDoubleClicked.connect(self._on_item_clicked)
        layout.addWidget(self._list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("+ Ajouter")
        add_btn.setStyleSheet(
            "QPushButton { background: #4caf50; color: white; border: none; padding: 4px 8px; }"
        )
        add_btn.clicked.connect(self._add_bookmark)

        remove_btn = QPushButton("- Supprimer")
        remove_btn.setStyleSheet(
            "QPushButton { background: #f44336; color: white; border: none; padding: 4px 8px; }"
        )
        remove_btn.clicked.connect(self._remove_bookmark)

        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(remove_btn)
        layout.addLayout(btn_layout)

        # Charger depuis DB ou défauts
        self._bookmarks: list[tuple[str, str, str]] = []  # (id_or_empty, name, url)
        self._load_bookmarks()

    def _load_bookmarks(self):
        """Charge les favoris depuis la DB ou utilise les défauts."""
        self._bookmarks = []
        if self._repo is not None:
            favs = self._repo.list_favorites()
            if favs:
                self._bookmarks = [(f.id, f.name, f.url) for f in favs]
            else:
                # Premier lancement : insérer les défauts dans la DB
                for name, url in self.DEFAULT_BOOKMARKS:
                    fav = self._repo.add(name, url)
                    self._bookmarks.append((fav.id, fav.name, fav.url))
        else:
            self._bookmarks = [("", name, url) for name, url in self.DEFAULT_BOOKMARKS]
        self._refresh_list()

    def _refresh_list(self):
        self._list.clear()
        for fav_id, name, url in self._bookmarks:
            item = QListWidgetItem(f"{name}\n{url}")
            item.setData(256, url)  # Qt.UserRole
            item.setData(257, fav_id)  # Qt.UserRole + 1
            self._list.addItem(item)

    def _on_item_clicked(self, item: QListWidgetItem):
        url = item.data(256)
        if url:
            self.url_selected.emit(url)

    def _add_bookmark(self):
        dialog = _AddFavoriteDialog(has_credentials=self._repo is not None, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        name = dialog.name_value
        url = dialog.url_value
        if not name or not url:
            return

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        if self._repo is not None:
            fav = self._repo.add(
                name, url,
                username=dialog.username_value,
                password=dialog.password_value,
            )
            self._bookmarks.append((fav.id, fav.name, fav.url))
        else:
            self._bookmarks.append(("", name, url))
        self._refresh_list()

    def _remove_bookmark(self):
        row = self._list.currentRow()
        if 0 <= row < len(self._bookmarks):
            fav_id, _name, _url = self._bookmarks.pop(row)
            if self._repo is not None and fav_id:
                self._repo.delete(fav_id)
            self._refresh_list()


class _AddFavoriteDialog(QDialog):
    """Dialogue d'ajout de favori avec champs optionnels username/password."""

    def __init__(self, has_credentials: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ajouter un favori")
        self.setMinimumWidth(350)

        form = QFormLayout(self)

        self._name_edit = QLineEdit()
        form.addRow("Nom :", self._name_edit)

        self._url_edit = QLineEdit()
        self._url_edit.setPlaceholderText("https://...")
        form.addRow("URL :", self._url_edit)

        self._username_edit = QLineEdit()
        self._password_edit = QLineEdit()
        self._password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        if has_credentials:
            form.addRow("Utilisateur :", self._username_edit)
            form.addRow("Mot de passe :", self._password_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    @property
    def name_value(self) -> str:
        return self._name_edit.text().strip()

    @property
    def url_value(self) -> str:
        return self._url_edit.text().strip()

    @property
    def username_value(self) -> str:
        return self._username_edit.text().strip()

    @property
    def password_value(self) -> str:
        return self._password_edit.text()
