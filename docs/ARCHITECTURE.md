# ARCHITECTURE.md

## Objectif

Ce document décrit l’architecture actuelle de **OBSpilot**.

Il sert à guider les évolutions du projet sans casser la base existante.

L’architecture doit rester :

- simple
- lisible
- modulaire
- testable
- évolutive

Le projet ne doit pas être refondu massivement sans raison claire.

---

# Vue d’ensemble

OBSpilot est une application Python de pilotage de production vidéo avec **OBS Studio**.

L’application permet de :

- piloter OBS
- gérer des présentations
- afficher une fenêtre de présentation capturée par OBS
- organiser slides, caméra et contenu web
- structurer les workflows de production vidéo

Le projet est conçu pour évoluer progressivement vers un **assistant intelligent de production vidéo**.

---

# Organisation du projet

Le projet est organisé autour de plusieurs zones principales :
OBSpilot/
├── obspilot/ # Code principal
├── tests/ # Tests unitaires
├── docs/ # Documentation projet et IA
├── scripts/ # Scripts utilitaires
└── archives/ # Anciennes versions du projet


---

# Structure du module principal


obspilot/
├── controls/
├── db/
├── models/
├── presentation/
├── obs_client.py
├── app.py
├── config.py
├── source_types.py
├── init.py
└── main.py


Chaque dossier correspond à une responsabilité claire.

---

# Principe architectural

L’architecture repose sur une séparation claire des responsabilités :

| Module | Responsabilité |
|------|------|
| controls | interface de contrôle |
| presentation | rendu visuel |
| models | état métier |
| db | persistance |
| obs_client | communication OBS |
| app.py | orchestration |

Principe central :

**le métier ne doit pas dépendre directement de l’interface graphique.**

---

# Module `obspilot/app.py`

## Rôle

Point d’assemblage principal de l’application.

Responsabilités :

- créer l’application Qt
- initialiser la base de données
- créer les objets centraux
- connecter les composants
- lancer les fenêtres

`app.py` doit rester un **orchestrateur léger**.

Il ne doit pas contenir de logique métier importante.

---

# Module `obspilot/obs_client.py`

## Rôle

Interface entre OBSpilot et **OBS Studio**.

Responsabilités :

- gérer la connexion WebSocket
- exposer des opérations OBS
- fournir l’état OBS
- encapsuler la bibliothèque `obsws-python`

Règles importantes :

- ne pas exposer les détails internes du client OBS
- éviter l’accès direct aux attributs privés
- centraliser toutes les interactions OBS ici

---

# Module `obspilot/config.py`

## Rôle

Gestion de la configuration locale.

Responsabilités :

- chargement des variables `.env`
- centralisation des paramètres
- configuration de connexion OBS

Règles :

- ne pas disperser la lecture de `.env`
- garder ce module simple

---

# Module `obspilot/source_types.py`

## Rôle

Mapping des types de sources OBS.

Responsabilités :

- fournir des noms lisibles
- mapper les types OBS internes
- faciliter l’UI

Ce module peut évoluer pour supporter plusieurs plateformes.

---

# Dossier `models/`

## Rôle

Contient les objets métier centraux.

Responsabilités :

- représenter l’état de l’application
- structurer les objets métier
- servir de source de vérité

Les modèles doivent être :

- simples
- testables
- indépendants de l’UI

---

## `models/session.py`

Représente l’état global de l’application.

Responsabilités :

- connexion OBS
- layout actif
- slide courante
- état global de la session

Ce module agit comme **source de vérité centrale**.

---

## `models/slide_deck.py`

Gestion des collections de slides.

Responsabilités :

- charger des slides
- gérer l’ordre
- manipuler les slides
- stocker les notes associées

La logique de manipulation des slides ne doit pas être dispersée dans les widgets.

---

# Dossier `presentation/`

## Rôle

Gestion de la fenêtre de présentation.

Cette fenêtre est capturée par OBS pour la diffusion.

Responsabilités :

- affichage des slides
- affichage navigateur
- affichage caméra
- gestion du layout

---

## `presentation/window.py`

Fenêtre principale de présentation.

Responsabilités :

- conteneur principal d’affichage
- gestion de la fenêtre frameless
- interaction avec OBS

---

## `presentation/layout_manager.py`

Responsable du positionnement visuel.

Responsabilités :

- appliquer les layouts
- organiser slides / caméra / contenu

Exemples de layouts :

- contenu plein écran
- caméra plein écran
- split 50/50
- caméra en coin

---

## `presentation/slide_widget.py`

Affichage des slides.

Responsabilités :

- afficher une image
- adapter le rendu
- gérer le redimensionnement

---

## `presentation/camera_widget.py`

Affichage de la caméra.

Responsabilités :

- afficher un retour caméra
- récupérer un screenshot OBS
- rafraîchir l’image périodiquement

Point d’attention :

les appels OBS doivent rester **thread-safe**.

---

## `presentation/browser_widget.py`

Navigateur intégré.

Responsabilités :

- afficher du contenu web
- simuler différents viewports
- supporter plusieurs onglets

---

# Dossier `controls/`

## Rôle

Interface de contrôle de l’application.

Responsabilités :

- piloter l’application
- afficher les outils de production
- gérer les interactions utilisateur

---

## `controls/main_window.py`

Fenêtre principale de contrôle.

Responsabilités :

- assembler les panneaux
- gérer la navigation
- connecter les actions utilisateur

---

## `controls/recording_panel.py`

Gestion de l’enregistrement.

Responsabilités :

- démarrer l’enregistrement
- arrêter l’enregistrement
- afficher l’état
- afficher le chronomètre

---

## `controls/timeline_bar.py`

Navigation visuelle dans les slides.

Responsabilités :

- afficher les miniatures
- permettre la sélection
- permettre le drag-and-drop

---

## `controls/notes_panel.py`

Éditeur de notes.

Responsabilités :

- afficher les notes
- modifier les notes
- associer les notes aux slides

---

## `controls/bookmarks_panel.py`

Gestion des favoris.

Responsabilités :

- enregistrer des URLs utiles
- stocker les favoris
- faciliter l’accès rapide

---

## `controls/connection_dialog.py`

Dialogue de connexion OBS.

Responsabilités :

- saisir les paramètres de connexion
- tenter la connexion
- afficher les erreurs

---

## `controls/layout_selector.py`

Sélecteur de layout.

Responsabilités :

- choisir un layout
- appliquer le layout
- modifier l’état de session

---

# Dossier `db/`

## Rôle

Gestion de la persistance locale.

La base de données utilisée est **SQLite**.

Responsabilités :

- gestion de la connexion
- gestion du schéma
- gestion des données

---

## `db/connection.py`

Connexion à SQLite.

Responsabilités :

- ouvrir la base
- configurer SQLite
- centraliser la connexion

---

## `db/schema.py`

Définition du schéma.

Responsabilités :

- créer les tables
- gérer les migrations
- versionner la base

---

## `db/protocols.py`

Interfaces des repositories.

Responsabilités :

- définir les contrats
- améliorer la testabilité

---

## `db/repo_images.py`

Gestion des images.

Responsabilités :

- importer des images
- stocker les métadonnées
- supprimer des images

---

## `db/repo_exposes.py`

Gestion des exposés.

Responsabilités :

- créer des exposés
- gérer les slides
- gérer l’ordre

---

## `db/repo_favorites.py`

Gestion des favoris.

Responsabilités :

- stocker les URLs
- stocker les credentials

---

## `db/crypto.py`

Chiffrement local simple.

Responsabilités :

- protéger certaines données
- fournir un chiffrement léger

Ce chiffrement est **pragmatique et local**, pas destiné à une sécurité forte.

---

# Tests

Les tests se trouvent dans :
tests/


Objectifs :

- protéger la base existante
- vérifier les comportements critiques
- permettre des évolutions sûres

Les tests doivent être :

- rapides
- lisibles
- indépendants d’OBS réel

---

# Documentation

Le dossier `docs/` contient :


docs/
├── CLAUDE.md
├── VISION.md
├── ARCHITECTURE.md
├── LEARNING.md
├── VIDEO_KNOWLEDGE.md
├── OBS_DOMAIN.md
└── ROADMAP.md


Ces documents guident :

- le développement
- les connaissances métier
- l’évolution du projet

---

# Scripts

Le dossier `scripts/` contient des scripts utilitaires.

Ils doivent rester :

- simples
- courts
- sans logique métier importante.

---

# Archives

Le dossier `archives/` contient les anciennes versions.

Ces dossiers sont **historiques uniquement**.

Règle stricte :

**ne jamais modifier les archives sans demande explicite.**

---

# Dépendances entre couches

Organisation logique :


controls
↓
models
↓
obs_client
↓
db


presentation dépend principalement de :


presentation → models
presentation → obs_client


Principes :

- éviter les dépendances circulaires
- séparer UI et métier
- garder les modules indépendants

---

# Principes d’évolution

Toute évolution du projet doit respecter ces règles :

1. préserver la base actuelle
2. faire des changements petits
3. éviter les refontes massives
4. renforcer les interfaces existantes
5. garder la logique d’apprentissage séparée

---

# Architecture cible

Sans refonte brutale, OBSpilot doit évoluer vers :

- un système robuste de pilotage OBS
- un résumé métier de session
- une détection d’incohérences
- des recommandations
- une mémoire de workflow
- un apprentissage progressif

---

# Règle finale pour l’assistant

Quand tu proposes une modification :

- partir de l’architecture existante
- respecter les responsabilités
- proposer la solution la plus simple viable
- expliquer les changements
- éviter toute complexité prématurée