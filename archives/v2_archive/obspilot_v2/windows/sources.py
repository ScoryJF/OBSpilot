"""Fenêtres de gestion des sources OBS."""

from tkinter import messagebox

import customtkinter as ctk

from obspilot.source_types import SOURCE_TYPES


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
            cb = ctk.CTkCheckBox(loop_frame, text="Lecture en boucle", variable=self.loop_var)
            cb.pack(anchor="w")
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
                btn.bind(
                    "<Button-3>",
                    lambda e, sid=source_id, sn=source_name: self.select_for_delete(sid, sn),
                )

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
