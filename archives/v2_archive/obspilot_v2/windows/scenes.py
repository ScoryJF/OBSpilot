"""Fenêtres de gestion des scènes OBS."""

from tkinter import messagebox

import customtkinter as ctk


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
                    except Exception:
                        pass
            else:
                self.parent.obs_client.create_scene(name)

            # Rafraîchir la liste des scènes
            self.scenes_window.load_scenes()
            self.destroy()

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur création scène: {e}")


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
