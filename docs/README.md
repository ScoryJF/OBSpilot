Documentation du projet

Le dossier docs/ contient les documents décrivant :

la vision du projet

l’architecture technique

la logique métier

le fonctionnement du copilote

les règles de contribution

Ces documents doivent rester courts, clairs et cohérents avec le code.

Carte des documents
CLAUDE.md

Rôle :
Définir les règles de travail de l’assistant IA.

Contenu :

mission de l’assistant

principes de modification

règles d’évolution du projet

style de code attendu

domaines d’expertise

Ce document doit être lu avant toute modification automatisée.

PROJECT_STATE.md

Rôle :
Décrire l’état actuel réel du projet.

Contenu :

fonctionnalités stables

composants en place

limites connues

priorités techniques

orientation du projet

Ce document doit être mis à jour régulièrement.

ROADMAP.md

Rôle :
Décrire les étapes d’évolution du projet.

Contenu :

phases techniques

priorités futures

progression du copilote

objectifs à moyen terme

La roadmap doit rester réaliste et progressive.

ARCHITECTURE.md

Rôle :
Décrire l’architecture globale du code.

Contenu :

structure du projet

responsabilités des modules

couches logiques

flux principaux

Ce document aide à éviter les refactorings destructifs.

SERVICES.md

Rôle :
Décrire la logique du copilote OBSpilot.

Contenu :

session_summary

diagnostics

recommendations

next_action

presentation_mode

Il explique le pipeline :

Session
 → SessionSummary
 → Diagnostics
 → Recommendations
 → NextAction
 → PresentationMode
EVENTS.md

Rôle :
Documenter le système d’événements du projet.

Contenu :

signaux Qt

événements OBS

actions utilisateur

rafraîchissement du copilote

Ce document est important pour comprendre la logique réactive de l’application.

OBS_DOMAIN.md

Rôle :
Documenter les connaissances métier OBS.

Contenu :

scènes

sources

inputs

enregistrement

fonctionnement du WebSocket OBS

Ce document sert de base technique pour l’intégration OBS.

VIDEO_KNOWLEDGE.md

Rôle :
Rassembler les connaissances techniques liées à la vidéo.

Contenu possible :

codecs

streaming

formats vidéo

workflow OBS

Ce document permet au projet d’intégrer progressivement une expertise vidéo réelle.

LEARNING.md

Rôle :
Décrire le système d’apprentissage progressif du projet.

Contenu :

mémoire de session

analyse de workflows

amélioration progressive des recommandations

Ce document prépare les capacités futures du copilote.

Ordre de lecture recommandé

Pour comprendre le projet rapidement :

1️⃣ PROJECT_STATE.md
2️⃣ ARCHITECTURE.md
3️⃣ SERVICES.md
4️⃣ EVENTS.md

Puis :

5️⃣ ROADMAP.md

Ensuite seulement :

6️⃣ OBS_DOMAIN.md
7️⃣ VIDEO_KNOWLEDGE.md
8️⃣ LEARNING.md

Règle importante

Quand une fonctionnalité importante est ajoutée :

mettre à jour PROJECT_STATE.md

vérifier ROADMAP.md

vérifier ARCHITECTURE.md

vérifier SERVICES.md si le copilote évolue

vérifier EVENTS.md si de nouveaux flux apparaissent

La documentation doit toujours refléter l’état réel du projet.

Philosophie de documentation

Les documents doivent rester :

courts

lisibles

factuels

synchronisés avec le code

Le but n’est pas de produire beaucoup de documentation, mais la documentation juste nécessaire pour comprendre le système.