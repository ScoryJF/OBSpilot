# OBSpilot

OBSpilot est une application Python permettant de **contrôler OBS Studio** via son API WebSocket.

Le projet propose :

- une **interface graphique** basée sur `customtkinter`
- une **interface web alternative**
- une architecture modulaire permettant d'évoluer vers un **assistant intelligent pour la production vidéo**

Le projet vise à devenir un **copilote OBS capable d'analyser et d'optimiser un workflow de production vidéo**.

---

# Fonctionnalités

- connexion à OBS Studio via WebSocket
- gestion des scènes
- gestion des sources
- exécution d'actions OBS
- interface graphique desktop
- interface web alternative
- architecture extensible pour automatisation et analyse

---

# Prérequis

- Python **3.12+**
- OBS Studio
- Plugin **obs-websocket** activé

Par défaut OBS utilise :
Port : 4455

---

# Installation

Cloner le projet :

```bash
git clone <url-du-repo>
cd OBSpilot

Installer le projet en mode développement :
pip install -e ".[dev]"

Configuration

Créer un fichier .env à partir du modèle :
cp .env.example .env

Variables disponibles :

| Variable     | Défaut    | Description            |
| ------------ | --------- | ---------------------- |
| OBS_HOST     | localhost | Adresse IP d'OBS       |
| OBS_PORT     | 4455      | Port WebSocket         |
| OBS_PASSWORD | *(vide)*  | Mot de passe WebSocket |

Exemple :
OBS_HOST=localhost
OBS_PORT=4455
OBS_PASSWORD=

Lancement

Via la commande installée
obspilot

Via le module Python
python -m obspilot

Via le script utilitaire
python scripts/pilot.py

Structure du projet
OBSpilot/
├── obspilot/                 # Code principal
│   ├── __init__.py
│   ├── __main__.py           # Point d'entrée python -m obspilot
│   ├── config.py             # Chargement configuration .env
│   ├── source_types.py       # Types de sources OBS
│   ├── app.py                # Application principale
│   │
│   ├── controls/             # Logique de contrôle OBS
│   ├── db/                   # Persistance / mémoire
│   ├── models/               # Modèles métier
│   └── presentation/         # Interface graphique
│
├── scripts/                  # Scripts utilitaires
│   └── pilot.py
│
├── tests/                    # Tests pytest
│
├── docs/                     # Documentation du projet
│   ├── CLAUDE.md
│   ├── VISION.md
│   ├── ARCHITECTURE.md
│   ├── LEARNING.md
│   ├── VIDEO_KNOWLEDGE.md
│   ├── OBS_DOMAIN.md
│   └── ROADMAP.md
│
├── archives/                 # Anciennes versions du projet
│   ├── v1_archive/
│   └── v2_archive/
│
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md

Interface web

Une interface web alternative est disponible :

obspilot/web/pilot.html

Ouvrir ce fichier dans un navigateur pour utiliser l'interface web.

Cette interface nécessite la bibliothèque :

obs-websocket-js
Tests

Exécuter les tests avec :

python -m pytest tests/ -v
Linter

Vérifier le code avec :

ruff check obspilot/
Objectif du projet

OBSpilot a pour objectif d'évoluer vers un assistant intelligent pour la production vidéo avec OBS.

À terme le système devra pouvoir :

analyser une configuration OBS

détecter des problèmes

suggérer des améliorations

automatiser certaines actions

apprendre des workflows utilisateur

La documentation d'architecture et de vision est disponible dans :

docs/
Sécurité

Les informations sensibles ne doivent jamais être commitées.

Le fichier .env est ignoré par Git.

Utiliser .env.example comme modèle de configuration.

Licence

Projet open-source.