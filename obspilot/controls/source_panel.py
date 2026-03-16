"""Panneau de sélection des sources OBS."""

from __future__ import annotations

import logging

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from obspilot.obs_client import OBSClient
from obspilot.services.setup_config import SetupConfig, save_config

logger = logging.getLogger("obspilot.source_panel")

_COMBO_STYLE = (
    "QComboBox { background: #3a3a3a; color: #ddd; "
    "padding: 4px; border: 1px solid #555; }"
)
_LABEL_STYLE = "color: #aaa;"


class SourcePanel(QWidget):
    """Widget avec 3 combos pour sélectionner les sources OBS."""

    sources_changed = Signal()

    def __init__(
        self,
        obs_client: OBSClient,
        setup_config: SetupConfig,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._obs_client = obs_client
        self._config = setup_config
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Ligne de titre + bouton refresh
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Sources OBS")
        title.setStyleSheet("color: #aaa; font-weight: bold;")
        header.addWidget(title)

        self._refresh_btn = QPushButton("↻")
        self._refresh_btn.setToolTip("Rafraîchir les sources OBS")
        self._refresh_btn.setStyleSheet(
            "QPushButton { background: #555; color: white; "
            "padding: 4px 8px; border: none; }"
        )
        self._refresh_btn.clicked.connect(self.refresh)
        header.addStretch()
        header.addWidget(self._refresh_btn)
        layout.addLayout(header)

        # Combos
        self._main_combo = self._make_row(layout, "Contenu principal :")
        self._camera_combo = self._make_row(layout, "Caméra :")
        self._top_right_combo = self._make_row(layout, "Overlay (opt.) :")

        # Connexion signaux
        self._main_combo.currentIndexChanged.connect(self._on_source_changed)
        self._camera_combo.currentIndexChanged.connect(self._on_source_changed)
        self._top_right_combo.currentIndexChanged.connect(self._on_source_changed)

    def _make_row(self, parent_layout: QVBoxLayout, label_text: str) -> QComboBox:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        label = QLabel(label_text)
        label.setStyleSheet(_LABEL_STYLE)
        label.setMinimumWidth(120)
        combo = QComboBox()
        combo.setStyleSheet(_COMBO_STYLE)
        combo.setMinimumWidth(200)
        combo.addItem("— Aucune —", "")
        row.addWidget(label)
        row.addWidget(combo)
        row.addStretch()
        parent_layout.addLayout(row)
        return combo

    def refresh(self):
        """Recharge les combos depuis les sources OBS disponibles."""
        sources: list[str] = []
        if self._obs_client.is_connected:
            sources = self._obs_client.get_input_list()

        for combo, current_value in [
            (self._main_combo, self._config.main_source),
            (self._camera_combo, self._config.camera_source),
            (self._top_right_combo, self._config.top_right_source),
        ]:
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("— Aucune —", "")
            for name in sources:
                combo.addItem(name, name)
            # Restaurer la sélection depuis le config
            if current_value:
                idx = combo.findData(current_value)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
            combo.blockSignals(False)

    def _on_source_changed(self, _index: int):
        """Met à jour le config et sauvegarde quand l'utilisateur change une source."""
        self._config.main_source = self._main_combo.currentData() or ""
        self._config.camera_source = self._camera_combo.currentData() or ""
        self._config.top_right_source = self._top_right_combo.currentData() or ""
        save_config(self._config)
        self.sources_changed.emit()

    @property
    def camera_source(self) -> str:
        return self._camera_combo.currentData() or ""

    @property
    def main_source(self) -> str:
        return self._main_combo.currentData() or ""

    @property
    def top_right_source(self) -> str:
        return self._top_right_combo.currentData() or ""
