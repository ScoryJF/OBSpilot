ARCHITECTURE.md
Objectif

Ce document décrit l’architecture actuelle de OBSpilot.

Il sert à :

comprendre l’organisation du projet

guider les évolutions futures

éviter les refactorings destructifs

L’architecture doit rester :

simple

lisible

modulaire

testable

évolutive

Les changements doivent rester progressifs et prudents.

Vue d’ensemble

OBSpilot est une application Python permettant de piloter une présentation vidéo via OBS Studio.

Le système repose sur deux fenêtres principales :

Fenêtre de présentation

capturée par OBS

affiche le contenu vidéo

gère les layouts visuels

Fenêtre de contrôle

pilotage de la session

navigation slides

enregistrement

diagnostics et recommandations

L’application est développée avec PySide6 et communique avec OBS via WebSocket.

Structure du projet
OBSpilot/
│
├── obspilot/
│   │
│   ├── app.py
│   ├── config.py
│   ├── obs_client.py
│   ├── source_types.py
│   │
│   ├── models/
│   │   ├── session.py
│   │   └── slide_deck.py
│   │
│   ├── presentation/
│   │   ├── window.py
│   │   ├── slide_widget.py
│   │   ├── camera_widget.py
│   │   ├── browser_widget.py
│   │   └── layout_manager.py
│   │
│   ├── controls/
│   │   ├── main_window.py
│   │   ├── recording_panel.py
│   │   ├── timeline_bar.py
│   │   ├── notes_panel.py
│   │   ├── bookmarks_panel.py
│   │   ├── connection_dialog.py
│   │   └── layout_selector.py
│   │
│   ├── db/
│   │   ├── connection.py
│   │   ├── schema.py
│   │   ├── protocols.py
│   │   ├── repo_images.py
│   │   ├── repo_exposes.py
│   │   ├── repo_favorites.py
│   │   └── crypto.py
│   │
│   └── services/
│       ├── session_summary.py
│       ├── diagnostics.py
│       ├── recommendations.py
│       ├── next_action.py
│       └── presentation_mode.py
│
├── tests/
├── scripts/
├── docs/
└── archives/
Architecture logique

L’architecture repose sur six couches principales :

UI (controls / presentation)
            │
            ▼
         models
            │
            ▼
        services
            │
            ▼
        obs_client
            │
            ▼
            db

Chaque couche a une responsabilité claire.

Modules principaux
app.py

Point d’entrée de l’application.

Responsabilités :

créer QApplication

initialiser les composants

connecter les signaux

lancer les fenêtres

Ce fichier doit rester simple et court.

models/

Les modèles représentent l’état métier de l’application.

Ils ne doivent pas dépendre fortement de l’interface graphique.

session.py

Objet central représentant l’état global :

connexion OBS

layout actif

slide courante

La session agit comme source de vérité.

slide_deck.py

Représente la collection de slides :

chargement depuis dossier

chargement depuis base

opérations de manipulation

presentation/

Contient la fenêtre capturée par OBS.

Responsabilités :

affichage visuel

layout des éléments

rendu caméra / slides / navigateur

window.py

Fenêtre principale de présentation.

layout_manager.py

Gère les positions des widgets selon le layout actif.

slide_widget.py

Affiche les slides.

camera_widget.py

Affiche l’aperçu caméra via OBS.

browser_widget.py

Navigateur web intégré.

controls/

Contient l’interface utilisateur principale.

Responsabilités :

pilotage de la session

interactions utilisateur

affichage des diagnostics et recommandations

main_window.py

Fenêtre principale de contrôle.

recording_panel.py

Contrôle de l’enregistrement.

timeline_bar.py

Navigation visuelle entre les slides.

notes_panel.py

Éditeur de notes.

bookmarks_panel.py

Gestion des favoris.

connection_dialog.py

Dialogue de connexion OBS.

layout_selector.py

Sélecteur de layouts.

services/

Les services contiennent la logique métier du copilote.

Ils sont :

purs

testables

indépendants de l’UI

session_summary.py

Construit un snapshot de l’état courant de la session.

diagnostics.py

Détecte des incohérences dans la session.

recommendations.py

Produit des conseils contextuels.

next_action.py

Détermine l’action prioritaire à effectuer.

presentation_mode.py

Détermine le mode courant de la présentation.

obs_client.py

Encapsule la communication avec OBS.

Responsabilités :

connexion WebSocket

récupération des scènes

récupération des sources

screenshots

contrôle de l’enregistrement

Ce module doit rester le point unique d’accès à OBS.

db/

Couche de persistance locale.

Responsabilités :

connexion SQLite

migrations

repositories

Repositories :

images

exposés

favoris

Flux de fonctionnement
Exemple : navigation slide
Utilisateur → Timeline
      │
      ▼
Session.current_slide
      │
      ▼
Signal Qt
      │
      ▼
PresentationWindow.update_slide
Exemple : copilote
Session
   │
   ▼
session_summary
   │
   ▼
diagnostics / recommendations
   │
   ▼
next_action
   │
   ▼
UI (status bar)
Principes d’évolution

Les évolutions doivent respecter :

petits changements

tests systématiques

pas de refactoring massif

respect de la structure existante

La logique du copilote doit rester :

explicable

progressive

non intrusive

Règle importante pour l’assistant

Avant toute modification :

lire PROJECT_STATE.md

lire ARCHITECTURE.md

lire ROADMAP.md

comprendre le code existant

Les modifications doivent :

préserver la base fonctionnelle

éviter les refactorings massifs

rester cohérentes avec l’architecture