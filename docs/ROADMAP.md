# ROADMAP.md

## Objectif

Ce document décrit les **évolutions prévues pour OBSpilot**.

La roadmap doit rester :

- réaliste
- progressive
- cohérente avec l’architecture actuelle
- orientée vers la stabilité

Les évolutions doivent privilégier :

- des **changements petits et testables**
- une **amélioration progressive du copilote**
- une **expérience utilisateur plus fluide**

---

# Version actuelle

**OBSpilot v3**

Fonctionnalités principales :

- studio de présentation piloté par OBS
- double fenêtre (contrôle + présentation)
- copilote de session
- timeline de slides
- repères de présentation (cues)
- notes de conduite
- anticipation de slide suivante
- persistance des cues

---

# Phase 1 — Consolidation (court terme)

Objectif : **stabiliser les fonctionnalités existantes**.

## Améliorations UI

- améliorer la lisibilité de la timeline
- affiner les indicateurs visuels des cues
- améliorer les tooltips du copilote
- ajuster les couleurs et la hiérarchie visuelle

## Workflow utilisateur

- faciliter l’ajout de cues
- simplifier certaines interactions dans la timeline
- améliorer les menus contextuels

## Qualité du code

- améliorer certains tests UI
- renforcer la couverture des services
- maintenir la simplicité de l’architecture

---

# Phase 2 — Copilote amélioré

Objectif : rendre le copilote **plus pertinent et plus utile**.

## Recommandations enrichies

Améliorer les règles de recommandation :

- proposer des layouts adaptés
- suggérer l’utilisation de la caméra
- détecter certains workflows typiques

## Influence des cues

Les repères de présentation pourront :

- influencer les recommandations
- influencer l’action suivante
- guider certaines transitions

Le système restera **non intrusif et explicable**.

## Contexte de présentation

Améliorer la compréhension du contexte :

- transitions entre slides
- rythme de présentation
- séquences logiques

---

# Phase 3 — Workflow de présentation

Objectif : transformer OBSpilot en **conducteur de présentation complet**.

## Timeline enrichie

Améliorations possibles :

- meilleure visualisation des cues
- aperçu visuel des repères à venir
- navigation facilitée dans la timeline

## Gestion avancée des cues

Possibilités :

- édition plus rapide
- duplication de cues
- gestion plus fine des repères

---

# Phase 4 — Mémoire de workflow

Objectif : introduire une **mémoire légère des habitudes utilisateur**.

Exemples :

- mémorisation de certains layouts préférés
- suggestions basées sur les usages
- recommandations adaptées aux présentations passées

Cette mémoire doit rester :

- locale
- simple
- explicable

---

# Phase 5 — Assistant de production

Objectif à plus long terme : faire évoluer OBSpilot vers un **assistant de production vidéo pour OBS**.

Possibilités :

- suggestions de mise en scène
- assistance pour les transitions
- aide à la préparation de présentation
- accompagnement en live

Ces évolutions doivent rester :

- progressives
- non intrusives
- contrôlées par l’utilisateur

---

# Principes de développement

Les évolutions doivent respecter plusieurs règles importantes.

## Évolutions progressives

Éviter :

- les refactorings massifs
- les réécritures complètes
- les changements risqués

Privilégier :

- petites améliorations
- code lisible
- architecture stable

---

## Simplicité

Le projet doit rester :

- compréhensible
- maintenable
- modulaire

La complexité doit être introduite **seulement si elle apporte une réelle valeur**.

---

## Robustesse

La priorité reste :

1. stabilité
2. clarté du code
3. fiabilité en utilisation réelle

Les nouvelles fonctionnalités ne doivent **jamais fragiliser l’existant**.

---

# Vision globale

À terme, OBSpilot doit devenir :

**un copilote intelligent pour la production vidéo avec OBS**

capable d’aider à :

- piloter une présentation
- structurer un workflow
- anticiper les transitions
- assister l’utilisateur en direct

tout en restant :

- simple
- explicable
- fiable