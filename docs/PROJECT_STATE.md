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

Le projet intègre désormais une logique de **copilote léger** capable de :

- analyser l’état de la session
- détecter des incohérences
- proposer des recommandations
- suggérer l’action suivante la plus pertinente
- déterminer le mode de présentation courant

---

# Fonctionnalités actuellement stables

Les fonctionnalités suivantes sont considérées comme **fonctionnelles et relativement stables**.

---

## Connexion OBS

- connexion WebSocket
- reconnexion automatique en cas de perte
- récupération d’informations OBS
- récupération de screenshots pour l’aperçu caméra
- récupération de la liste des sources OBS

---

## Présentation

La fenêtre de présentation permet :

- affichage de slides
- affichage d’un navigateur web intégré
- affichage caméra
- gestion de layouts dynamiques

### Layouts disponibles

- caméra plein écran
- caméra en coin
- contenu plein écran
- split 50/50

---

## Interface de contrôle

La fenêtre de contrôle permet :

- navigation entre slides
- gestion de l’enregistrement
- affichage et édition des notes
- gestion de favoris
- sélection de layouts
- sélection de la source caméra
- accès à la connexion OBS

---

## Navigation des slides

Les slides peuvent être :

- chargées depuis un **dossier**
- chargées depuis un **exposé stocké en base**

La timeline permet :

- sélection
- multi-sélection
- drag-and-drop
- menu contextuel

---

# Repères de présentation (Cues)

OBSpilot permet maintenant d’associer des **repères de présentation (cues)** aux slides.

Ces repères servent de **conducteur de présentation**.

Fonctionnalités :

- ajout de repères depuis la timeline
- affichage visuel dans la timeline
- mise en évidence du **prochain repère**
- affichage dans les **notes de conduite**
- anticipation de la **slide suivante**
- persistance en base SQLite

Les repères peuvent représenter par exemple :

- changement de layout
- activation ou désactivation caméra
- lancement d’une démo
- pause dans la présentation
- repère libre

Les cues sont persistés dans la base SQLite via `CueRepository`.

---

# Base de données

Une base SQLite locale stocke :

- exposés
- images
- favoris
- **repères de présentation (cues)**

La persistance est organisée via un **pattern repository**.

Repositories principaux :

- `ImageRepository`
- `ExposeRepository`
- `FavoritesRepository`
- `CueRepository`

---

# Synchronisation de l’enregistrement

Le panneau d’enregistrement est synchronisé avec l’état réel d’OBS :

- détection d’un enregistrement déjà actif
- synchronisation du timecode OBS
- correction de dérive du chronomètre local

---

# Copilote de session

Le projet dispose désormais d’une **logique d’assistance progressive**.

Cette logique repose sur plusieurs modules métier situés dans `services/`.

---

## Résumé de session

Le module `session_summary` construit un snapshot de l’état courant :

- connexion OBS
- scène active
- état d’enregistrement
- layout actif
- slides chargées
- index courant

---

## Diagnostics

Le module `diagnostics` détecte certaines incohérences :

- OBS déconnecté
- scène manquante
- incohérence d’index de slide
- layout incompatible avec l’état OBS

Les diagnostics sont affichés dans la **status bar**.

---

## Recommandations

Le module `recommendations` propose des conseils contextuels :

- connecter OBS
- charger des slides
- changer de layout
- ajouter une caméra
- lancer l’enregistrement

---

## Action suivante

Le module `next_action` détermine **l’action prioritaire à effectuer**.

Priorité :

1. erreur bloquante
2. alerte importante
3. recommandation utile

Cette action est affichée dans :

- le **tooltip de la status bar**
- un **bouton d’action contextuel**

---

## Mode de présentation

Le module `presentation_mode` détermine le mode courant :

- **IDLE** — aucune slide chargée
- **PREPARING** — slides chargées, pas d’enregistrement
- **LIVE** — enregistrement actif
- **PAUSED** — enregistrement en pause
- **REVIEW** — fin d’enregistrement avec slides présentes

Le mode est affiché dans le **tooltip de la status bar**.

---

## Notes de conduite

Les **notes de conduite** sont générées à partir des cues.

Elles affichent :

- les repères de la slide courante
- les repères de la slide suivante
- l’anticipation de la présentation

Ces notes apparaissent dans le **tooltip du copilote**.

---

# Robustesse du système

Plusieurs améliorations ont été apportées à la stabilité.

---

## OBSClient

- API publique pour les screenshots
- suppression des accès aux attributs privés
- gestion de perte de connexion
- reconnexion automatique
- journalisation via `logging`

---

## CameraWidget

- appels OBS sécurisés
- worker thread dédié
- redimensionnement correct
- sélection dynamique de la source caméra

---

# Gestion des préférences

Certaines préférences utilisateur sont persistées via **QSettings** :

- layout utilisé
- source caméra sélectionnée
- dernier dossier de slides ouvert
- géométrie des fenêtres

---

# Limitations connues

Certaines limitations sont connues et acceptées.

---

## Aperçu caméra basé sur screenshots

L’aperçu caméra utilise actuellement :

`GetSourceScreenshot`

Cela peut être :

- moins fluide
- dépendant du polling

Cette solution reste acceptable pour la v3.

---

## Dépendance à OBS

Certaines fonctionnalités nécessitent :

- OBS actif
- WebSocket correctement configuré

---

# Priorités techniques actuelles

Les évolutions doivent rester **petites et progressives**.

Priorités recommandées :

1. consolidation de l’interface utilisateur
2. amélioration progressive du copilote
3. enrichissement des recommandations
4. amélioration du workflow utilisateur
5. documentation continue

La **stabilité du projet reste prioritaire**.

---

# Orientation du projet

OBSpilot vise à devenir progressivement un **copilote de production vidéo pour OBS**.

Objectifs à moyen terme :

- meilleure compréhension de l’état de session
- recommandations plus pertinentes
- assistance au workflow de présentation
- mémoire légère des habitudes utilisateur

Ces capacités doivent rester :

- explicables
- non intrusives
- progressives

---

# Architecture actuelle (résumé)

Le projet repose sur plusieurs composants principaux :

- `Session` — état global partagé
- `OBSClient` — interface WebSocket OBS
- `controls/` — interface de pilotage
- `presentation/` — rendu visuel
- `db/` — persistance locale
- `services/` — logique métier (copilote)

L’orchestration est réalisée par **app.py**.

---

# Tests

Le projet dispose d’une **couverture de tests importante**.

Les tests couvrent notamment :

- la couche base de données
- les repositories
- le client OBS
- certains widgets critiques
- les services métier

Le projet compte actuellement **plus de 320 tests automatisés**.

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
- rester cohérentes avec l’architecture existante