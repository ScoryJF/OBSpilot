pi#!/usr/bin/env python3
"""
OBSpilot - Application de contrôle OBS Studio
Architecture modulaire avec fenêtres indépendantes
"""

import customtkinter as ctk
import obsws_python as obs
import threading
import time
from tkinter import messagebox

from constants import OBS_PASSWORD, OBS_HOST, OBS_PORT

# Configuration thème
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Types de sources OBS (Windows)
SOURCE_TYPES = {
    "Capture d'écran": "display_capture",
    "Capture de fenêtre": "window_capture",
    "Navigateur": "browser_source",
    "Image": "image_source",
    "Vidéo/Media": "ffmpeg_source",
    "Texte (GDI+)": "text_gdiplus",
    "Webcam": "dshow_input",
    "Capture audio entrée": "wasapi_input_capture",
    "Capture audio sortie": "wasapi_output_capture",
    "Couleur unie": "color_source_v3",
}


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


class CreateSceneWindow(ctk.CTkToplevel):
    """Fenêtre de création de scène"""

    def __init__(self, parent, scenes_window):
        super().__init__(parent)
        self.parent = parent
        self.scenes_window = scenes_window

        self.title("Nouvelle Scène")
        self.geometry("350x200")
        self.resizable(False, False)

        self.create_widgets()

    def create_widgets(self):
        # Nom de la scène
        name_frame = ctk.CTkFrame(self, fg_color="transparent")
        name_frame.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(name_frame, text="Nom:", width=50, anchor="w").pack(side="left")
        self.name_entry = ctk.CTkEntry(name_frame, placeholder_text="Ma nouvelle scène")
        self.name_entry.pack(side="left", fill="x", expand=True)

        # Option dupliquer
        self.duplicate_var = ctk.BooleanVar(value=False)
        self.duplicate_check = ctk.CTkCheckBox(
            self, text="Dupliquer depuis:",
            variable=self.duplicate_var,
            command=self.toggle_duplicate
        )
        self.duplicate_check.pack(anchor="w", padx=20, pady=(10, 5))

        # Liste des scènes à dupliquer
        self.scene_combo = ctk.CTkComboBox(self, values=[], state="disabled", width=200)
        self.scene_combo.pack(padx=20, pady=5)
        self.load_scenes_list()

        # Bouton créer
        self.create_btn = ctk.CTkButton(
            self, text="Créer", command=self.create_scene,
            fg_color="#4caf50", hover_color="#388e3c"
        )
        self.create_btn.pack(pady=20)

    def load_scenes_list(self):
        if not self.parent.obs_client:
            return
        try:
            response = self.parent.obs_client.get_scene_list()
            scene_names = [s.get("sceneName", "") for s in response.scenes]
            self.scene_combo.configure(values=scene_names)
            if scene_names:
                self.scene_combo.set(scene_names[0])
        except Exception as e:
            print(f"Erreur chargement scènes: {e}")

    def toggle_duplicate(self):
        if self.duplicate_var.get():
            self.scene_combo.configure(state="readonly")
        else:
            self.scene_combo.configure(state="disabled")

    def create_scene(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Attention", "Veuillez entrer un nom de scène")
            return

        try:
            if self.duplicate_var.get():
                # Dupliquer une scène existante
                source_scene = self.scene_combo.get()
                self.parent.obs_client.create_scene(name)
                # Copier les sources
                response = self.parent.obs_client.get_scene_item_list(source_scene)
                for item in response.scene_items:
                    source_name = item.get("sourceName", "")
                    try:
                        self.parent.obs_client.create_scene_item(name, source_name)
                    except:
                        pass
            else:
                self.parent.obs_client.create_scene(name)

            # Rafraîchir la liste des scènes
            self.scenes_window.load_scenes()
            self.destroy()

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur création scène: {e}")


class CreateSourceWindow(ctk.CTkToplevel):
    """Fenêtre de création de source"""

    def __init__(self, parent, sources_window, scene_name):
        super().__init__(parent)
        self.parent = parent
        self.sources_window = sources_window
        self.scene_name = scene_name

        self.title("Nouvelle Source")
        self.geometry("400x350")
        self.resizable(False, False)

        self.options_widgets = []
        self.create_widgets()

    def create_widgets(self):
        # Nom de la source
        name_frame = ctk.CTkFrame(self, fg_color="transparent")
        name_frame.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(name_frame, text="Nom:", width=60, anchor="w").pack(side="left")
        self.name_entry = ctk.CTkEntry(name_frame, placeholder_text="Ma source")
        self.name_entry.pack(side="left", fill="x", expand=True)

        # Type de source
        type_frame = ctk.CTkFrame(self, fg_color="transparent")
        type_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(type_frame, text="Type:", width=60, anchor="w").pack(side="left")
        self.type_combo = ctk.CTkComboBox(
            type_frame,
            values=list(SOURCE_TYPES.keys()),
            command=self.on_type_changed,
            width=200
        )
        self.type_combo.pack(side="left", fill="x", expand=True)
        self.type_combo.set("Capture d'écran")

        # Frame pour les options dynamiques
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.pack(fill="both", expand=True, padx=20, pady=10)

        ctk.CTkLabel(
            self.options_frame, text="Options", font=("", 12, "bold")
        ).pack(pady=5)

        self.options_container = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        self.options_container.pack(fill="both", expand=True, padx=10, pady=5)

        # Afficher les options pour le type par défaut
        self.on_type_changed("Capture d'écran")

        # Bouton créer
        self.create_btn = ctk.CTkButton(
            self, text="Créer", command=self.create_source,
            fg_color="#4caf50", hover_color="#388e3c"
        )
        self.create_btn.pack(pady=15)

    def clear_options(self):
        for widget in self.options_widgets:
            widget.destroy()
        self.options_widgets = []

    def on_type_changed(self, type_name):
        self.clear_options()

        if type_name == "Navigateur":
            # URL
            frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text="URL:", width=60, anchor="w").pack(side="left")
            self.url_entry = ctk.CTkEntry(frame, placeholder_text="https://example.com")
            self.url_entry.pack(side="left", fill="x", expand=True)
            self.options_widgets.append(frame)

            # Dimensions
            dim_frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            dim_frame.pack(fill="x", pady=2)
            ctk.CTkLabel(dim_frame, text="Largeur:", width=60, anchor="w").pack(side="left")
            self.width_entry = ctk.CTkEntry(dim_frame, width=80)
            self.width_entry.insert(0, "1920")
            self.width_entry.pack(side="left", padx=(0, 10))
            ctk.CTkLabel(dim_frame, text="Hauteur:").pack(side="left")
            self.height_entry = ctk.CTkEntry(dim_frame, width=80)
            self.height_entry.insert(0, "1080")
            self.height_entry.pack(side="left")
            self.options_widgets.append(dim_frame)

        elif type_name == "Image":
            frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text="Fichier:", width=60, anchor="w").pack(side="left")
            self.file_entry = ctk.CTkEntry(frame, placeholder_text="C:\\chemin\\image.png")
            self.file_entry.pack(side="left", fill="x", expand=True)
            self.options_widgets.append(frame)

        elif type_name == "Vidéo/Media":
            frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text="Fichier:", width=60, anchor="w").pack(side="left")
            self.file_entry = ctk.CTkEntry(frame, placeholder_text="C:\\chemin\\video.mp4")
            self.file_entry.pack(side="left", fill="x", expand=True)
            self.options_widgets.append(frame)

            loop_frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            loop_frame.pack(fill="x", pady=2)
            self.loop_var = ctk.BooleanVar(value=True)
            ctk.CTkCheckBox(loop_frame, text="Lecture en boucle", variable=self.loop_var).pack(anchor="w")
            self.options_widgets.append(loop_frame)

        elif type_name == "Texte (GDI+)":
            frame = ctk.CTkFrame(self.options_container, fg_color="transparent")
            frame.pack(fill="x", pady=2)
            ctk.CTkLabel(frame, text="Texte:", width=60, anchor="w").pack(side="left")
            self.text_entry = ctk.CTkEntry(frame, placeholder_text="Mon texte")
            self.text_entry.pack(side="left", fill="x", expand=True)
            self.options_widgets.append(frame)

        else:
            # Message par défaut pour les types sans options
            label = ctk.CTkLabel(
                self.options_container,
                text="Configuration automatique\n(paramétrable dans OBS)",
                text_color="gray"
            )
            label.pack(pady=20)
            self.options_widgets.append(label)

    def create_source(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Attention", "Veuillez entrer un nom de source")
            return

        type_name = self.type_combo.get()
        source_kind = SOURCE_TYPES.get(type_name, "")

        try:
            # Créer les paramètres selon le type
            settings = {}

            if type_name == "Navigateur":
                settings = {
                    "url": self.url_entry.get(),
                    "width": int(self.width_entry.get() or 1920),
                    "height": int(self.height_entry.get() or 1080),
                }
            elif type_name == "Image":
                settings = {"file": self.file_entry.get()}
            elif type_name == "Vidéo/Media":
                settings = {
                    "local_file": self.file_entry.get(),
                    "looping": self.loop_var.get(),
                }
            elif type_name == "Texte (GDI+)":
                settings = {"text": self.text_entry.get()}

            # Créer l'input (source)
            self.parent.obs_client.create_input(
                self.scene_name, name, source_kind, settings, True
            )

            # Rafraîchir la liste des sources
            self.sources_window.load_sources(self.scene_name)
            self.destroy()

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur création source: {e}")


class ScenesWindow(ctk.CTkToplevel):
    """Fenêtre des scènes"""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        self.title("Scènes")
        self.geometry("280x450")
        self.minsize(200, 250)

        self.scene_buttons = []
        self.selected_scene = None
        self.create_widgets()
        self.load_scenes()

    def create_widgets(self):
        # Container des scènes
        self.scenes_container = ctk.CTkScrollableFrame(self)
        self.scenes_container.pack(fill="both", expand=True, padx=10, pady=10)

        # Boutons ajouter/supprimer
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.add_btn = ctk.CTkButton(
            buttons_frame, text="+ Ajouter", width=100,
            fg_color="#4caf50", hover_color="#388e3c",
            command=self.open_create_window
        )
        self.add_btn.pack(side="left", padx=(0, 5))

        self.delete_btn = ctk.CTkButton(
            buttons_frame, text="- Supprimer", width=100,
            fg_color="#f44336", hover_color="#d32f2f",
            command=self.delete_scene
        )
        self.delete_btn.pack(side="left")

    def load_scenes(self):
        self.clear_scenes()

        if not self.parent.obs_client:
            return

        try:
            response = self.parent.obs_client.get_scene_list()
            scenes = response.scenes
            current_scene = response.current_program_scene_name

            for scene in reversed(scenes):
                name = scene.get("sceneName", "")
                is_active = name == current_scene

                btn = ctk.CTkButton(
                    self.scenes_container,
                    text=name,
                    fg_color="#4caf50" if is_active else "#555555",
                    hover_color="#388e3c" if is_active else "#666666",
                    command=lambda n=name: self.change_scene(n)
                )
                btn.pack(fill="x", pady=2)
                btn.bind("<Button-3>", lambda e, n=name: self.select_for_delete(n))
                self.scene_buttons.append((name, btn))

        except Exception as e:
            print(f"Erreur chargement scènes: {e}")

    def clear_scenes(self):
        for _, btn in self.scene_buttons:
            btn.destroy()
        self.scene_buttons = []

    def change_scene(self, scene_name):
        if not self.parent.obs_client:
            return

        try:
            self.parent.obs_client.set_current_program_scene(scene_name)
            self.update_buttons(scene_name)
            self.parent.on_scene_changed(scene_name)
        except Exception as e:
            print(f"Erreur changement scène: {e}")

    def select_for_delete(self, scene_name):
        """Sélectionner une scène pour suppression (clic droit)"""
        self.selected_scene = scene_name
        for name, btn in self.scene_buttons:
            if name == scene_name:
                btn.configure(border_width=2, border_color="#f44336")
            else:
                btn.configure(border_width=0)

    def update_buttons(self, active_scene):
        for name, btn in self.scene_buttons:
            if name == active_scene:
                btn.configure(fg_color="#4caf50", hover_color="#388e3c")
            else:
                btn.configure(fg_color="#555555", hover_color="#666666")

    def open_create_window(self):
        CreateSceneWindow(self.parent, self)

    def delete_scene(self):
        if not self.selected_scene:
            messagebox.showinfo("Info", "Clic droit sur une scène pour la sélectionner")
            return

        if messagebox.askyesno("Confirmer", f"Supprimer la scène '{self.selected_scene}' ?"):
            try:
                self.parent.obs_client.remove_scene(self.selected_scene)
                self.selected_scene = None
                self.load_scenes()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur suppression: {e}")


class SourcesWindow(ctk.CTkToplevel):
    """Fenêtre des sources de la scène active"""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        self.title("Sources")
        self.geometry("320x450")
        self.minsize(250, 250)

        self.source_buttons = []
        self.current_scene = None
        self.selected_source = None
        self.selected_source_id = None
        self.create_widgets()
        self.load_sources()

    def create_widgets(self):
        # Titre de la scène
        self.scene_label = ctk.CTkLabel(
            self, text="Aucune scène", font=("", 14, "bold")
        )
        self.scene_label.pack(pady=(10, 5))

        # Container des sources
        self.sources_container = ctk.CTkScrollableFrame(self)
        self.sources_container.pack(fill="both", expand=True, padx=10, pady=5)

        # Boutons ajouter/supprimer
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=10, pady=10)

        self.add_btn = ctk.CTkButton(
            buttons_frame, text="+ Ajouter", width=100,
            fg_color="#4caf50", hover_color="#388e3c",
            command=self.open_create_window
        )
        self.add_btn.pack(side="left", padx=(0, 5))

        self.delete_btn = ctk.CTkButton(
            buttons_frame, text="- Supprimer", width=100,
            fg_color="#f44336", hover_color="#d32f2f",
            command=self.delete_source
        )
        self.delete_btn.pack(side="left")

    def load_sources(self, scene_name=None):
        self.clear_sources()

        if not self.parent.obs_client:
            self.scene_label.configure(text="Non connecté")
            return

        try:
            if not scene_name:
                response = self.parent.obs_client.get_scene_list()
                scene_name = response.current_program_scene_name

            self.current_scene = scene_name
            self.title(f"Sources - {scene_name}")
            self.scene_label.configure(text=scene_name)

            response = self.parent.obs_client.get_scene_item_list(scene_name)
            sources = response.scene_items

            for source in reversed(sources):
                source_name = source.get("sourceName", "")
                source_id = source.get("sceneItemId", 0)
                is_visible = source.get("sceneItemEnabled", True)

                frame = ctk.CTkFrame(self.sources_container, fg_color="transparent")
                frame.pack(fill="x", pady=2)

                visibility_icon = "●" if is_visible else "○"
                visibility_color = "#4caf50" if is_visible else "#888888"

                vis_label = ctk.CTkLabel(
                    frame, text=visibility_icon, width=20,
                    text_color=visibility_color, font=("", 14)
                )
                vis_label.pack(side="left", padx=(0, 5))

                btn_color = "#555555" if is_visible else "#333333"
                btn = ctk.CTkButton(
                    frame,
                    text=source_name,
                    fg_color=btn_color,
                    hover_color="#666666",
                    command=lambda sid=source_id, sn=scene_name: self.toggle_source(sn, sid)
                )
                btn.pack(side="left", fill="x", expand=True)
                btn.bind("<Button-3>", lambda e, sid=source_id, sn=source_name: self.select_for_delete(sid, sn))

                self.source_buttons.append((source_id, source_name, frame, vis_label, btn))

        except Exception as e:
            print(f"Erreur chargement sources: {e}")
            self.scene_label.configure(text="Erreur")

    def clear_sources(self):
        for item in self.source_buttons:
            item[2].destroy()  # frame
        self.source_buttons = []

    def toggle_source(self, scene_name, source_id):
        if not self.parent.obs_client:
            return

        try:
            response = self.parent.obs_client.get_scene_item_enabled(scene_name, source_id)
            is_enabled = response.scene_item_enabled

            self.parent.obs_client.set_scene_item_enabled(
                scene_name, source_id, not is_enabled
            )

            self.load_sources(scene_name)

        except Exception as e:
            print(f"Erreur toggle source: {e}")

    def select_for_delete(self, source_id, source_name):
        """Sélectionner une source pour suppression (clic droit)"""
        self.selected_source_id = source_id
        self.selected_source = source_name
        for sid, sname, frame, vis_label, btn in self.source_buttons:
            if sid == source_id:
                btn.configure(border_width=2, border_color="#f44336")
            else:
                btn.configure(border_width=0)

    def update_scene(self, scene_name):
        if scene_name != self.current_scene:
            self.selected_source = None
            self.selected_source_id = None
            self.load_sources(scene_name)

    def open_create_window(self):
        if self.current_scene:
            CreateSourceWindow(self.parent, self, self.current_scene)

    def delete_source(self):
        if not self.selected_source_id:
            messagebox.showinfo("Info", "Clic droit sur une source pour la sélectionner")
            return

        if messagebox.askyesno("Confirmer", f"Retirer '{self.selected_source}' de la scène ?"):
            try:
                self.parent.obs_client.remove_scene_item(
                    self.current_scene, self.selected_source_id
                )
                self.selected_source = None
                self.selected_source_id = None
                self.load_sources(self.current_scene)
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur suppression: {e}")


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
        except:
            pass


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
            except:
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

        except Exception as e:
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
