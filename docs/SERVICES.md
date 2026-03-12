SERVICES.md
Objectif

Ce document décrit la couche de services métier utilisée par OBSpilot.

Le dossier services/ regroupe la logique métier du copilote de session.

Ces modules permettent d’analyser l’état de la session et d’assister l’utilisateur pendant une présentation.

Les services doivent rester :

simples

explicables

testables

indépendants de l’interface graphique

Rôle de la couche services

La couche services/ transforme l’état brut de l’application en informations utiles pour l’utilisateur.

Elle permet notamment :

de résumer l’état de la session

de détecter des incohérences

de proposer des recommandations

de déterminer l’action suivante

de comprendre le mode de présentation

de gérer les repères de présentation (cues)

Cette couche ne doit pas dépendre de l’UI.

Elle ne doit pas contenir :

de widgets Qt

de logique graphique

de code spécifique à la fenêtre de contrôle

Architecture générale

Le copilote repose sur un pipeline simple.

Session
   ↓
SessionSummary
   ↓
PresentationMode
   ↓
Cues
   ↓
NextAction
   ↓
Diagnostics
   ↓
Recommendations

Chaque module est responsable d’une étape précise.

session_summary.py
Rôle

Construire un résumé simple de l’état courant de la session.

Ce résumé est utilisé par tous les autres services.

Données incluses

Le SessionSummary contient notamment :

état de connexion OBS

scène active

état d’enregistrement

layout actif

nombre de slides

index de la slide courante

Principe

Ce module ne prend aucune décision.

Il sert uniquement à produire un snapshot cohérent de l’état système.

presentation_mode.py
Rôle

Déterminer le mode actuel de la présentation.

Les modes permettent de simplifier l’interprétation de l’état global.

Modes disponibles

IDLE — aucune slide chargée

PREPARING — slides chargées mais pas d’enregistrement

LIVE — enregistrement actif

PAUSED — enregistrement en pause

REVIEW — enregistrement terminé

Utilisation

Le mode est affiché dans le tooltip du copilote.

diagnostics.py
Rôle

Détecter des incohérences dans l’état de la session.

Les diagnostics représentent des problèmes techniques ou logiques.

Exemples de diagnostics

OBS déconnecté

scène manquante

index de slide invalide

layout incompatible avec l’état OBS

Structure

Chaque diagnostic contient :

un identifiant

un niveau de sévérité

un message explicatif

Les diagnostics sont affichés dans la status bar.

recommendations.py
Rôle

Proposer des actions utiles à l’utilisateur.

Contrairement aux diagnostics, les recommandations ne signalent pas des erreurs.

Elles suggèrent simplement des améliorations du workflow.

Exemples

connecter OBS

charger des slides

passer en layout contenu

activer la caméra

lancer l’enregistrement

Les recommandations apparaissent dans le tooltip du copilote.

next_action.py
Rôle

Déterminer l’action prioritaire à effectuer.

Cette action est calculée à partir :

des diagnostics

des recommandations

de l’état courant

Priorité

Les actions sont choisies selon l’ordre suivant :

erreur bloquante

alerte importante

recommandation utile

Utilisation

L’action suivante est :

affichée dans le tooltip

associée à un bouton d’action contextuel

cues.py
Rôle

Gérer les repères de présentation.

Les cues servent de conducteur de présentation.

Ils permettent de marquer certains moments importants dans les slides.

Types de cues

Exemples :

changement de layout

activation caméra

pause

repère libre

Structure

Les cues sont stockés dans un CueSheet.

Chaque cue contient :

le type de repère

l’index de slide

un label optionnel

Fonctionnalités

Le module fournit notamment :

formatage des repères

génération des notes de conduite

anticipation des repères de la slide suivante

Notes de conduite

Les notes de conduite sont générées à partir des cues.

Elles permettent d’afficher :

les repères de la slide courante

les repères de la slide suivante

Ces informations sont affichées dans le tooltip du copilote.

Persistance des cues

Les cues sont persistés dans la base SQLite.

La persistance est assurée par :

CueRepository

Les cues sont :

chargés lors de l’ouverture d’un exposé

sauvegardés lors du changement d’exposé

sauvegardés à la fermeture de l’application

Règles importantes

Les services doivent respecter plusieurs règles.

Pas de dépendance UI

Les services ne doivent jamais :

importer Qt

manipuler des widgets

dépendre de l’interface graphique

Fonctions pures

Autant que possible, les services doivent :

être déterministes

être testables facilement

ne pas modifier l’état global

Simplicité

La logique doit rester :

lisible

explicable

prévisible

Le copilote doit toujours rester compréhensible pour l’utilisateur.

Tests

Chaque service doit être couvert par des tests unitaires.

Les tests doivent vérifier :

le comportement normal

les cas limites

l’absence d’effets de bord

Les services constituent une grande partie de la couverture de tests du projet.

Résumé

La couche services/ constitue le cerveau du copilote OBSpilot.

Elle permet de transformer l’état technique de la session en informations utiles pour l’utilisateur.

Elle doit rester :

simple

robuste

indépendante de l’interface

facilement testable.