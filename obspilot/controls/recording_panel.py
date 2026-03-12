"""Panneau d'enregistrement avec chronomètre."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from obspilot.obs_client import OBSClient


class RecordingPanel(QWidget):
    """Contrôles REC / PAUSE / STOP avec chronomètre."""

    STYLE_BTN = """
        QPushButton {{
            background-color: {bg}; color: white; border: none;
            padding: 8px 16px; font-weight: bold; font-size: 13px;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:disabled {{ background-color: #555; color: #888; }}
    """

    def __init__(self, obs_client: OBSClient, parent=None):
        super().__init__(parent)
        self._obs_client = obs_client
        self._elapsed_seconds = 0
        self._recording = False
        self._paused = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Chronomètre
        self._time_label = QLabel("00:00:00")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._time_label.setStyleSheet(
            "color: #ccc; font-size: 24px; font-family: monospace;"
        )
        layout.addWidget(self._time_label)

        # Boutons
        btn_layout = QHBoxLayout()

        self._rec_btn = QPushButton("● REC")
        self._rec_btn.setStyleSheet(self.STYLE_BTN.format(bg="#c0392b", hover="#e74c3c"))
        self._rec_btn.clicked.connect(self._on_record)
        btn_layout.addWidget(self._rec_btn)

        self._pause_btn = QPushButton("⏸ PAUSE")
        self._pause_btn.setStyleSheet(self.STYLE_BTN.format(bg="#e67e22", hover="#f39c12"))
        self._pause_btn.setEnabled(False)
        self._pause_btn.clicked.connect(self._on_pause)
        btn_layout.addWidget(self._pause_btn)

        self._stop_btn = QPushButton("■ STOP")
        self._stop_btn.setStyleSheet(self.STYLE_BTN.format(bg="#7f8c8d", hover="#95a5a6"))
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._on_stop)
        btn_layout.addWidget(self._stop_btn)

        layout.addLayout(btn_layout)

        # Timer chrono
        self._chrono_timer = QTimer(self)
        self._chrono_timer.setInterval(1000)
        self._chrono_timer.timeout.connect(self._tick)

    def _on_record(self):
        self._obs_client.start_record()
        self._recording = True
        self._paused = False
        self._elapsed_seconds = 0
        self._chrono_timer.start()
        self._update_buttons()

    def _on_pause(self):
        if self._paused:
            self._obs_client.resume_record()
            self._paused = False
            self._chrono_timer.start()
        else:
            self._obs_client.pause_record()
            self._paused = True
            self._chrono_timer.stop()
        self._update_buttons()

    def _on_stop(self):
        self._obs_client.stop_record()
        self._recording = False
        self._paused = False
        self._chrono_timer.stop()
        self._update_buttons()

    def _tick(self):
        self._elapsed_seconds += 1
        h = self._elapsed_seconds // 3600
        m = (self._elapsed_seconds % 3600) // 60
        s = self._elapsed_seconds % 60
        self._time_label.setText(f"{h:02d}:{m:02d}:{s:02d}")

    def _update_buttons(self):
        self._rec_btn.setEnabled(not self._recording)
        self._pause_btn.setEnabled(self._recording)
        self._stop_btn.setEnabled(self._recording)
        if self._paused:
            self._pause_btn.setText("▶ REPRENDRE")
        else:
            self._pause_btn.setText("⏸ PAUSE")

    def trigger_record(self):
        if not self._recording:
            self._on_record()

    def trigger_pause(self):
        if self._recording:
            self._on_pause()

    def trigger_stop(self):
        if self._recording:
            self._on_stop()

    def sync_with_obs(self):
        """Synchronise l'état avec OBS."""
        status = self._obs_client.get_record_status()
        if status is None:
            return
        self._recording = status["active"]
        self._paused = status["paused"]
        self._update_buttons()
