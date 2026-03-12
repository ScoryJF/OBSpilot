"""Fenêtre des actions (stream/record)."""

import customtkinter as ctk


class ActionsWindow(ctk.CTkToplevel):
    """Fenêtre des actions (stream/record)"""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        self.title("Actions")
        self.geometry("250x150")
        self.resizable(False, False)

        self.create_widgets()
        self.update_status()

    def create_widgets(self):
        self.stream_btn = ctk.CTkButton(
            self,
            text="Start Stream",
            fg_color="#f44336",
            hover_color="#d32f2f",
            command=self.toggle_stream,
            height=40
        )
        self.stream_btn.pack(fill="x", padx=20, pady=(20, 10))

        self.record_btn = ctk.CTkButton(
            self,
            text="Start Record",
            fg_color="#2196f3",
            hover_color="#1976d2",
            command=self.toggle_record,
            height=40
        )
        self.record_btn.pack(fill="x", padx=20, pady=10)

    def toggle_stream(self):
        if not self.parent.obs_client:
            return
        try:
            self.parent.obs_client.toggle_stream()
        except Exception as e:
            print(f"Erreur toggle stream: {e}")

    def toggle_record(self):
        if not self.parent.obs_client:
            return
        try:
            self.parent.obs_client.toggle_record()
        except Exception as e:
            print(f"Erreur toggle record: {e}")

    def update_status(self):
        if not self.parent.obs_client or not self.parent.connected:
            return

        try:
            stream_status = self.parent.obs_client.get_stream_status()
            if stream_status.output_active:
                self.stream_btn.configure(
                    text="Stop Stream", fg_color="#ff9800", hover_color="#f57c00"
                )
            else:
                self.stream_btn.configure(
                    text="Start Stream", fg_color="#f44336", hover_color="#d32f2f"
                )

            record_status = self.parent.obs_client.get_record_status()
            if record_status.output_active:
                self.record_btn.configure(
                    text="Stop Record", fg_color="#ff5722", hover_color="#e64a19"
                )
            else:
                self.record_btn.configure(
                    text="Start Record", fg_color="#2196f3", hover_color="#1976d2"
                )
        except Exception:
            pass
