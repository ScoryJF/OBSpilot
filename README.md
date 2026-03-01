# OBSpilot

Application de contrôle d'OBS Studio avec interface graphique (customtkinter) et interface web alternative.

## Prérequis

- Python 3.12+
- OBS Studio avec le plugin WebSocket activé (port 4455 par défaut)

## Installation

```bash
# Cloner le projet
git clone <url-du-repo>
cd OBSpilot

# Installer en mode développement
pip install -e ".[dev]"
```

## Configuration

Copier `.env.example` vers `.env` et renseigner vos paramètres :

```bash
cp .env.example .env
```

Variables disponibles :

| Variable       | Défaut      | Description               |
|---------------|-------------|---------------------------|
| `OBS_HOST`    | `localhost` | Adresse IP d'OBS Studio   |
| `OBS_PORT`    | `4455`      | Port WebSocket            |
| `OBS_PASSWORD`| *(vide)*    | Mot de passe WebSocket    |

## Utilisation

```bash
# Via la commande installée
obspilot

# Via le module Python
python -m obspilot

# Via le lanceur racine
python pilot.py
```

## Structure du projet

```
OBSpilot/
├── obspilot/
│   ├── __init__.py          # Version et exports
│   ├── __main__.py          # Point d'entrée (python -m obspilot)
│   ├── config.py            # Chargement .env + constantes
│   ├── source_types.py      # Dictionnaire des types de sources OBS
│   ├── app.py               # Classe OBSPilotApp (fenêtre principale)
│   ├── windows/
│   │   ├── __init__.py      # Exports des fenêtres
│   │   ├── connection.py    # ConnectionWindow
│   │   ├── scenes.py        # ScenesWindow + CreateSceneWindow
│   │   ├── sources.py       # SourcesWindow + CreateSourceWindow
│   │   └── actions.py       # ActionsWindow
│   └── web/
│       └── pilot.html       # Interface web alternative
├── tests/
│   ├── test_config.py       # Tests configuration
│   ├── test_source_types.py # Tests types de sources
│   └── test_app.py          # Smoke tests
├── v1_archive/              # Version originale monolithique
├── pilot.py                 # Lanceur simplifié
├── pyproject.toml           # Métadonnées et dépendances
├── .env.example             # Template de configuration
└── .gitignore
```

## Interface web

Ouvrir `obspilot/web/pilot.html` dans un navigateur pour utiliser l'interface web alternative (nécessite obs-websocket-js).

## Tests

```bash
python -m pytest tests/ -v
```

## Linter

```bash
ruff check obspilot/
```
