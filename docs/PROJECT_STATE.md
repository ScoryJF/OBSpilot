# PROJECT_STATE.md

## Objectif

Ce document décrit **l’état actuel du projet OBSpilot**.

Il permet de comprendre rapidement :

- ce qui fonctionne aujourd’hui
- ce qui est stable
- ce qui est en développement
- les priorités techniques actuelles

Ce document doit rester **factuel, court et régulièrement mis à jour**.

---

# Version actuelle

**OBSpilot v3**

Le projet est actuellement un **studio de présentation piloté par OBS Studio**.

L’architecture repose sur :

- une **fenêtre de présentation** capturée par OBS
- une **fenêtre de contrôle** permettant de piloter la session

L’application est développée avec **PySide6** et communique avec OBS via **WebSocket**.

---

# Fonctionnalités actuellement stables

Les fonctionnalités suivantes sont considérées comme **fonctionnelles et relativement stables**.

## Connexion OBS

- connexion WebSocket
- récupération de certaines informations OBS
- pilotage de l’enregistrement
- récupération de screenshots pour l’aperçu caméra

## Présentation

La fenêtre de présentation permet :

- affichage de slides
- affichage navigateur web
- affichage caméra
- gestion de layouts dynamiques

Layouts disponibles :

- caméra plein écran
- caméra en coin
- contenu plein écran
- split 50/50

## Interface de contrôle

La fenêtre de contrôle permet :

- navigation entre slides
- gestion de l’enregistrement
- affichage et édition des notes
- gestion de favoris
- sélection de layouts
- accès à la connexion OBS

## Navigation slides

Les slides peuvent être :

- chargées depuis un **dossier**
- chargées depuis un **exposé stocké en base**

La timeline permet :

- sélection
- multi-sélection
- drag-and-drop
- menu contextuel

## Base de données

Une base SQLite locale stocke :

- exposés
- images
- favoris

La persistance est organisée via un **pattern repository**.

---

# Fonctionnalités en développement

Certaines parties du projet fonctionnent mais nécessitent des améliorations.

## Aperçu caméra

Le widget caméra fonctionne via **screenshots OBS périodiques**.

Améliorations prévues :

- sécuriser les appels OBS
- éviter l’accès aux attributs privés du client OBS
- améliorer la gestion du redimensionnement
- ajouter une sélection de source caméra dans l’UI

## Gestion de l’enregistrement

Le panneau d’enregistrement affiche actuellement un **chronomètre local**.

Amélioration prévue :

- synchronisation avec l’état réel OBS

## Robustesse de la connexion OBS

La connexion actuelle est simple.

Amélioration prévue :

- reconnexion automatique en cas de perte de connexion

---

# Limitations connues

Certaines limitations sont connues et acceptées temporairement.

## Aperçu caméra dépendant de screenshots

L’aperçu caméra utilise actuellement des screenshots OBS.

Cela peut être :

- moins fluide
- dépendant du polling

Cette solution reste acceptable pour la v3.

## Chronomètre local

Le chronomètre d’enregistrement n’est pas encore synchronisé avec OBS.

Cela peut provoquer un décalage dans certains cas.

## Reconnexion OBS

La reconnexion automatique n’est pas encore implémentée.

Une perte de connexion nécessite actuellement une reconnexion manuelle.

---

# Priorités techniques actuelles

Ordre de priorité recommandé :

1. fiabiliser l’intégration OBS
2. rendre l’aperçu caméra robuste
3. ajouter une reconnexion OBS simple
4. synchroniser l’état d’enregistrement
5. améliorer l’expérience utilisateur

Les évolutions doivent rester **petites et progressives**.

---

# Orientation du projet

OBSpilot vise à devenir progressivement un **copilote de production vidéo pour OBS**.

Objectifs à moyen terme :

- résumé de session
- détection d’incohérences
- recommandations utiles
- mémoire de workflow

Ces capacités doivent être introduites **progressivement**.

La priorité reste :

1. stabilité
2. simplicité
3. robustesse

---

# Architecture actuelle (résumé)

Le projet repose sur cinq piliers :

- `Session` — état global partagé
- `OBSClient` — interface OBS WebSocket
- `controls/` — interface de pilotage
- `presentation/` — rendu visuel
- `db/` — persistance locale

L’orchestration est réalisée par `app.py`.

---

# Tests

Les tests couvrent principalement :

- la couche base de données
- les repositories
- certains comportements métier

Les tests doivent rester :

- rapides
- lisibles
- indépendants d’OBS réel

---

# Règle importante pour l’assistant

Avant toute modification :

1. lire ce document
2. lire `ARCHITECTURE.md`
3. lire `ROADMAP.md`
4. comprendre le code existant

Les modifications doivent :

- préserver la base fonctionnelle
- éviter les refactorings massifs
- privilégier les solutions simples