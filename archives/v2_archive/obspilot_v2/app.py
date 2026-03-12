"""Application principale OBSpilot."""

import threading
import time

import customtkinter as ctk
import obsws_python as obs

from obspilot.windows import (
    ActionsWindow,
    ConnectionWindow,
    ScenesWindow,
    SourcesWindow,
)

# Configuration thème
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class OBSPilotApp(ctk.CTk):
    """Fenêtre principale"""

    def __init__(self):
        super().__init__()

        self.title("OBSpilot")
        self.geometry("200x250")
        self.minsize(200, 250)

        self.obs_client = None
        self.connected = False
        self.polling_active = False
        self.always_on_top = False

        self.connection_window = None
        self.scenes_window = None
        self.sources_window = None
        self.actions_window = None

        self.create_widgets()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # Indicateur de statut
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=15, pady=(15, 10))

        self.status_indicator = ctk.CTkLabel(
            self.status_frame, text="●", text_color="gray", font=("", 16)
        )
        self.status_indicator.pack(side="left")

        self.status_label = ctk.CTkLabel(
            self.status_frame, text="Déconnecté", text_color="gray"
        )
        self.status_label.pack(side="left", padx=5)

        # Boutons
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=15, pady=5)

        self.conn_btn = ctk.CTkButton(
            buttons_frame, text="Connexion", width=80,
            command=self.open_connection_window
        )
        self.conn_btn.pack(side="left", padx=(0, 5))

        self.scenes_btn = ctk.CTkButton(
            buttons_frame, text="Scènes", width=80,
            command=self.open_scenes_window, state="disabled"
        )
        self.scenes_btn.pack(side="left")

        buttons_frame2 = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame2.pack(fill="x", padx=15, pady=5)

        self.sources_btn = ctk.CTkButton(
            buttons_frame2, text="Sources", width=80,
            command=self.open_sources_window, state="disabled"
        )
        self.sources_btn.pack(side="left", padx=(0, 5))

        self.actions_btn = ctk.CTkButton(
            buttons_frame2, text="Actions", width=80,
            command=self.open_actions_window, state="disabled"
        )
        self.actions_btn.pack(side="left")

        # Switch toujours devant
        self.topmost_switch = ctk.CTkSwitch(
            self, text="Toujours devant",
            command=self.toggle_always_on_top
        )
        self.topmost_switch.pack(pady=15)

    def toggle_always_on_top(self):
        self.always_on_top = self.topmost_switch.get()
        self.wm_attributes("-topmost", self.always_on_top)

    def open_connection_window(self):
        if self.connection_window is None or not self.connection_window.winfo_exists():
            self.connection_window = ConnectionWindow(self)
        else:
            self.connection_window.focus()

    def open_scenes_window(self):
        if not self.connected:
            return
        if self.scenes_window is None or not self.scenes_window.winfo_exists():
            self.scenes_window = ScenesWindow(self)
        else:
            self.scenes_window.focus()

    def open_sources_window(self):
        if not self.connected:
            return
        if self.sources_window is None or not self.sources_window.winfo_exists():
            self.sources_window = SourcesWindow(self)
        else:
            self.sources_window.focus()

    def open_actions_window(self):
        if not self.connected:
            return
        if self.actions_window is None or not self.actions_window.winfo_exists():
            self.actions_window = ActionsWindow(self)
        else:
            self.actions_window.focus()

    def connect_obs(self, ip, port, password):
        try:
            self.obs_client = obs.ReqClient(host=ip, port=port, password=password)
            self.connected = True

            self.status_indicator.configure(text_color="#4caf50")
            self.status_label.configure(text="Connecté", text_color="#4caf50")

            self.scenes_btn.configure(state="normal")
            self.sources_btn.configure(state="normal")
            self.actions_btn.configure(state="normal")

            self.polling_active = True
            threading.Thread(target=self.update_loop, daemon=True).start()

        except Exception as e:
            self.status_label.configure(text="Erreur", text_color="#f44336")
            print(f"Erreur connexion: {e}")

    def disconnect_obs(self):
        self.polling_active = False
        self.connected = False
        self.obs_client = None

        self.status_indicator.configure(text_color="gray")
        self.status_label.configure(text="Déconnecté", text_color="gray")

        self.scenes_btn.configure(state="disabled")
        self.sources_btn.configure(state="disabled")
        self.actions_btn.configure(state="disabled")

    def on_scene_changed(self, scene_name):
        if self.sources_window and self.sources_window.winfo_exists():
            self.sources_window.update_scene(scene_name)

    def update_loop(self):
        while self.polling_active and self.connected:
            try:
                self.update_all()
            except Exception:
                pass
            time.sleep(1)

    def update_all(self):
        if not self.obs_client or not self.connected:
            return

        try:
            scene_list = self.obs_client.get_scene_list()
            current_scene = scene_list.current_program_scene_name

            if self.scenes_window and self.scenes_window.winfo_exists():
                self.scenes_window.update_buttons(current_scene)

            if self.sources_window and self.sources_window.winfo_exists():
                self.sources_window.update_scene(current_scene)

            if self.actions_window and self.actions_window.winfo_exists():
                self.actions_window.update_status()

        except Exception:
            if self.connected:
                self.after(0, self.disconnect_obs)

    def on_closing(self):
        self.polling_active = False
        self.disconnect_obs()
        self.destroy()


def main():
    app = OBSPilotApp()
    app.mainloop()


if __name__ == "__main__":
    main()
