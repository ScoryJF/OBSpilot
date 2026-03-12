# ROADMAP.md

## Objectif

Faire évoluer OBSpilot progressivement vers un assistant intelligent de production vidéo pour OBS, sans casser la base actuelle.

Le développement doit toujours suivre une logique de progression simple :

1. stabiliser
2. fiabiliser
3. améliorer l’usage
4. analyser
5. recommander
6. apprendre

---

## Règle générale

Toujours privilégier :

- les petits changements
- la robustesse
- la compatibilité avec l’existant
- la simplicité

Ne jamais lancer de refonte massive sans nécessité claire.

---

## Phase 1 — Stabilisation de la base existante

Objectif : rendre la base actuelle solide et fiable.

Priorités :

- fiabiliser la connexion OBS
- sécuriser l’accès à OBS depuis l’interface
- éviter les accès concurrents fragiles
- corriger les bugs visibles
- compléter les tests manquants
- garder l’architecture actuelle simple et lisible

Exemples de travaux attendus :

- corriger les problèmes de thread-safety
- ajouter une reconnexion OBS simple
- améliorer la gestion des erreurs
- synchroniser les états critiques avec OBS réel

Aucune logique d’apprentissage ne doit être introduite avant que cette phase soit stable.

---

## Phase 2 — Amélioration du pilotage

Objectif : rendre l’application plus utile en usage réel.

Priorités :

- améliorer le contrôle des scènes et sources
- améliorer la sélection et la prévisualisation caméra
- améliorer les panneaux de contrôle
- rendre les informations d’état plus claires
- améliorer la fluidité de l’usage

Exemples de travaux attendus :

- sélection de source caméra
- meilleur affichage de l’état de connexion
- meilleur suivi de l’enregistrement
- sauvegarde simple de préférences UI

---

## Phase 3 — Résumé métier de session

Objectif : permettre au système de comprendre et résumer une session OBS.

Le projet doit pouvoir produire un résumé simple de l’état courant :

- connexion OBS
- scène active
- source caméra active
- layout actif
- état de l’enregistrement
- exposé chargé
- slide courante
- signaux d’alerte simples

Ce résumé doit être lisible par un humain et exploitable par le code.

Cette phase est une base essentielle pour toute future intelligence métier.

---

## Phase 4 — Détection d’incohérences simples

Objectif : identifier automatiquement des problèmes évidents.

Exemples :

- aucune source caméra sélectionnée
- OBS déconnecté
- enregistrement supposé actif mais état incohérent
- contenu manquant
- slide introuvable
- configuration incomplète
- panneau ou workflow bloquant

Les heuristiques doivent être :

- simples
- explicables
- prudentes
- faciles à désactiver ou corriger

---

## Phase 5 — Recommandations

Objectif : proposer des suggestions utiles sans automatisation agressive.

Exemples :

- proposer une source caméra valide
- signaler une incohérence de configuration
- recommander un layout adapté au contexte
- suggérer une amélioration du workflow

Les recommandations doivent rester :

- contextuelles
- explicables
- non intrusives

Le système recommande avant d’automatiser.

---

## Phase 6 — Mémoire utile

Objectif : mémoriser des informations locales utiles au workflow.

Exemples :

- dernière source caméra utilisée
- préférences de layout
- derniers exposés ouverts
- habitudes simples de navigation
- favoris utiles

Cette mémoire doit être :

- locale
- modifiable
- réversible
- non sensible

---

## Phase 7 — Apprentissage progressif

Objectif : commencer l’auto-amélioration du système.

L’apprentissage doit porter d’abord sur des signaux simples :

- séquences d’actions fréquentes
- layouts souvent utilisés dans certains contextes
- habitudes d’ouverture d’exposés
- transitions fréquentes entre slides ou modes d’affichage

L’apprentissage doit rester :

- explicable
- prudent
- désactivable
- secondaire par rapport à la robustesse

---

## Phase 8 — Copilote OBS

Objectif long terme : faire d’OBSpilot un assistant intelligent de production vidéo.

Capacités visées :

- compréhension du contexte de session
- résumé automatique
- détection d’anomalies
- recommandations utiles
- adaptation au workflow utilisateur
- aide proactive mais prudente

Le copilote ne doit jamais sacrifier la stabilité à l’intelligence.

---

## Priorités permanentes

À toutes les phases, respecter cet ordre :

1. stabilité
2. sécurité d’exploitation
3. simplicité
4. lisibilité
5. testabilité
6. utilité métier
7. intelligence progressive

---

## Ce qu’il ne faut pas faire trop tôt

Tant que les phases 1 à 3 ne sont pas stabilisées, éviter :

- l’auto-apprentissage complexe
- les abstractions massives
- la refonte complète de l’architecture
- les dépendances lourdes
- les automatismes agressifs
- les fonctionnalités “IA” mal définies

---

## Règle de contribution pour l’assistant

Quand tu proposes une évolution :

- indiquer à quelle phase de la roadmap elle appartient
- expliquer pourquoi cette étape est prioritaire
- proposer la solution la plus simple viable
- préserver la base existante
- éviter tout changement massif non demandé