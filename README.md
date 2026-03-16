# OBSpilot

OBSpilot est un **studio intégré de présentation piloté par OBS Studio**.

L'application propose une architecture à **double fenêtre** :

- une **fenêtre de présentation** (frameless, capturée par OBS)
- une **fenêtre de contrôle** (pilotage, navigation, notes, favoris)

L'interface est construite avec **PySide6** et communique avec OBS via **WebSocket**.

---

## Fonctionnalités

- connexion à OBS Studio via WebSocket
- affichage de slides (depuis un dossier ou un exposé en base de données)
- navigateur web intégré (multi-onglets, simulation viewport)
- - aperçu caméra via screenshots OBS (fonctionnalité en cours de fiabilisation)
- 4 modes de layout (caméra plein écran, caméra en coin, contenu plein écran, split 50/50)
- panneau d'enregistrement (REC / PAUSE / STOP)
- barre de miniatures avec drag-and-drop et multi-sélection
- panneau de notes par slide
- gestion de favoris (URLs avec stockage optionnel de mots de passe)
- raccourcis clavier (navigation slides, enregistrement, layouts, plein écran)
- base de données locale SQLite (exposés, images, favoris)

---

## Prérequis

- Python **3.12+**
- OBS Studio avec **obs-websocket** activé (port par défaut : 4455)

---

## Installation

Cloner le projet :

```bash
git clone https://github.com/ScoryJF/OBSpilot.git
cd OBSpilot
```

Installer en mode développement :

```bash
pip install -e ".[dev]"
```

---

## Configuration

Créer un fichier `.env` à partir du modèle :

```bash
Copy-Item .env.example .env
```

Variables disponibles :

| Variable     | Défaut    | Description            |
| ------------ | --------- | ---------------------- |
| OBS_HOST     | localhost | Adresse IP d'OBS       |
| OBS_PORT     | 4455      | Port WebSocket         |
| OBS_PASSWORD | *(vide)*  | Mot de passe WebSocket |

---

## Lancement

Via la commande installée :

```bash
obspilot
```

Via le module Python :

```bash
python -m obspilot
```

Via le script utilitaire :

```bash
python scripts/pilot.py
```

---

## Structure du projet

```
OBSpilot/
├── obspilot/                     # Code principal
│   ├── __init__.py
│   ├── __main__.py               # Point d'entrée python -m obspilot
│   ├── app.py                    # Orchestrateur : crée les fenêtres et câble les signaux
│   ├── config.py                 # Chargement configuration .env
│   ├── obs_client.py             # Client OBS WebSocket (wrapper obsws-python)
│   ├── source_types.py           # Mapping des types de sources OBS
│   │
│   ├── models/                   # État métier
│   │   ├── session.py            # État global (layout, slide, connexion) avec signaux Qt
│   │   └── slide_deck.py         # Collection de slides (dossier ou exposé DB)
│   │
│   ├── presentation/             # Fenêtre de présentation (capturée par OBS)
│   │   ├── window.py             # Fenêtre frameless draggable et redimensionnable
│   │   ├── slide_widget.py       # Affichage slide avec mise à l'échelle
│   │   ├── camera_widget.py      # Aperçu caméra via screenshots OBS
│   │   ├── browser_widget.py     # Navigateur web multi-onglets
│   │   └── layout_manager.py     # Positionnement des widgets selon le layout actif
│   │
│   ├── controls/                 # Fenêtre de contrôle
│   │   ├── main_window.py        # Fenêtre principale de contrôle
│   │   ├── recording_panel.py    # Panneau enregistrement (REC/PAUSE/STOP + chrono)
│   │   ├── timeline_bar.py       # Barre de miniatures (sélection, drag-and-drop)
│   │   ├── notes_panel.py        # Éditeur de notes par slide
│   │   ├── bookmarks_panel.py    # Gestion de favoris URL
│   │   ├── connection_dialog.py  # Dialogue de connexion OBS
│   │   └── layout_selector.py    # Sélecteur de layout (4 modes)
│   │
│   └── db/                       # Persistance locale (SQLite)
│       ├── connection.py         # Connexion et initialisation DB
│       ├── schema.py             # Migrations versionnées
│       ├── protocols.py          # Interfaces des repositories
│       ├── repo_images.py        # Repository images
│       ├── repo_exposes.py       # Repository exposés
│       ├── repo_favorites.py     # Repository favoris
│       └── crypto.py             # Chiffrement local des mots de passe
│
├── tests/                        # Tests pytest + pytest-qt
├── scripts/                      # Scripts utilitaires
│   └── pilot.py
├── docs/                         # Documentation projet
├── archives/                     # Anciennes versions (v1, v2)
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

---

## Dépendances

| Package        | Rôle                          |
| -------------- | ----------------------------- |
| PySide6        | Interface graphique Qt        |
| obsws-python   | Communication WebSocket OBS   |
| python-dotenv  | Chargement fichier .env       |
| Pillow         | Manipulation d'images         |
| cryptography   | Chiffrement local (Fernet)    |

Dépendances de développement : `pytest`, `pytest-qt`, `ruff`

---

## Tests

```bash
python -m pytest tests/ -v
```

## Linter

```bash
ruff check obspilot/
```

---

## Sécurité

Les informations sensibles ne doivent jamais être commitées.

Le fichier `.env` est ignoré par Git. Utiliser `.env.example` comme modèle.

Les mots de passe des favoris sont chiffrés localement (Fernet, clé dérivée de la machine).

---

## Documentation

La documentation détaillée est disponible dans `docs/` :

- `ARCHITECTURE.md` — Architecture et responsabilités des modules
- `ROADMAP.md` — Plan d'évolution progressif
- `VISION.md` — Vision long terme du projet
- `OBS_DOMAIN.md` — Connaissances métier OBS
- `VIDEO_KNOWLEDGE.md` — Connaissances techniques vidéo
- `LEARNING.md` — Système d'apprentissage progressif
- `PROJECT_STATE.md` — État actuel du projet
- `CLAUDE.md` — Instructions pour l'assistant IA

---

## Licence

À définir.


