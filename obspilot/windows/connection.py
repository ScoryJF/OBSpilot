"""Fenêtre de connexion OBS."""

import customtkinter as ctk

from obspilot.config import OBS_HOST, OBS_PASSWORD, OBS_PORT


class ConnectionWindow(ctk.CTkToplevel):
    """Fenêtre de connexion OBS"""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        self.title("Connexion OBS")
        self.geometry("300x200")
        self.resizable(False, False)

        self.create_widgets()

    def create_widgets(self):
        # IP
        ip_frame = ctk.CTkFrame(self, fg_color="transparent")
        ip_frame.pack(fill="x", padx=20, pady=(20, 5))
        ctk.CTkLabel(ip_frame, text="IP:", width=70, anchor="w").pack(side="left")
        self.ip_entry = ctk.CTkEntry(ip_frame)
        self.ip_entry.pack(side="left", fill="x", expand=True)
        self.ip_entry.insert(0, OBS_HOST)

        # Port
        port_frame = ctk.CTkFrame(self, fg_color="transparent")
        port_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(port_frame, text="Port:", width=70, anchor="w").pack(side="left")
        self.port_entry = ctk.CTkEntry(port_frame)
        self.port_entry.pack(side="left", fill="x", expand=True)
        self.port_entry.insert(0, str(OBS_PORT))

        # Password
        pwd_frame = ctk.CTkFrame(self, fg_color="transparent")
        pwd_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(pwd_frame, text="Password:", width=70, anchor="w").pack(side="left")
        self.password_entry = ctk.CTkEntry(pwd_frame, show="*")
        self.password_entry.pack(side="left", fill="x", expand=True)
        self.password_entry.insert(0, OBS_PASSWORD)

        # Bouton connexion
        self.connect_btn = ctk.CTkButton(
            self, text="Connecter", command=self.toggle_connection
        )
        self.connect_btn.pack(pady=20)

        self.update_button_state()

    def update_button_state(self):
        if self.parent.connected:
            self.connect_btn.configure(text="Déconnecter", fg_color="#f44336")
        else:
            self.connect_btn.configure(text="Connecter", fg_color="#3a96dd")

    def toggle_connection(self):
        if self.parent.connected:
            self.parent.disconnect_obs()
        else:
            ip = self.ip_entry.get() or OBS_HOST
            port = int(self.port_entry.get() or OBS_PORT)
            password = self.password_entry.get() or OBS_PASSWORD
            self.parent.connect_obs(ip, port, password)

        self.update_button_state()
