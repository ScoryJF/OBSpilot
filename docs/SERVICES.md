SERVICES.md
Objectif

Ce document décrit les services métier d’OBSpilot.

Les services constituent la logique du copilote de présentation.

Ils permettent de :

analyser l’état de la session

détecter des incohérences

proposer des recommandations

déterminer l’action la plus pertinente

comprendre le moment de la présentation

Les services sont conçus pour être :

simples

testables

indépendants de l’interface graphique

Ils ne doivent jamais dépendre directement de l’UI.

Organisation

Les services sont situés dans :

obspilot/services/

Structure actuelle :

services/
│
├── session_summary.py
├── diagnostics.py
├── recommendations.py
├── next_action.py
└── presentation_mode.py

Chaque module a une responsabilité spécifique.

Principe général

Les services fonctionnent sous forme de pipeline d’analyse.

Session
   │
   ▼
SessionSummary
   │
   ▼
Diagnostics
   │
   ▼
Recommendations
   │
   ▼
NextAction
   │
   ▼
PresentationMode
   │
   ▼
Interface utilisateur

Chaque étape transforme ou enrichit la compréhension de la session.

Session Summary

Module :

services/session_summary.py

Responsabilité :

Construire un résumé structuré de l’état actuel de la session.

Ce résumé sert de base aux autres services.

Informations incluses :

connexion OBS

scène active

état d’enregistrement

layout actif

nombre de slides

index de slide courant

Le résumé est représenté par une dataclass immuable.

Exemple simplifié :

SessionSummary(
    obs_connected=True,
    recording_active=False,
    layout="CONTENT_FULL",
    slide_index=0,
    slide_count=12,
)

Ce résumé est sans effet de bord.

Diagnostics

Module :

services/diagnostics.py

Responsabilité :

Détecter des incohérences ou situations problématiques.

Chaque diagnostic est produit par une règle indépendante.

Principe :

SessionSummary → DiagnosticWarning | None

Exemples de diagnostics :

OBS non connecté

aucune scène active

index de slide invalide

layout incompatible avec l’état OBS

Structure :

DiagnosticWarning(
    rule_id="obs_disconnected",
    severity="ERROR",
    message="OBS n'est pas connecté"
)

Les diagnostics sont affichés dans la status bar.

Recommendations

Module :

services/recommendations.py

Responsabilité :

Proposer des actions utiles à l’utilisateur.

Chaque recommandation est générée par une règle.

Principe :

SessionSummary → Recommendation | None

Exemples :

connecter OBS

charger des slides

changer de layout

ajouter la caméra

lancer l’enregistrement

Structure :

Recommendation(
    rule_id="start_recording",
    message="Lancer l'enregistrement",
    reason="Slides chargées et OBS connecté"
)

Les recommandations sont affichées dans le tooltip de la status bar.

Next Action

Module :

services/next_action.py

Responsabilité :

Déterminer l’action la plus pertinente à effectuer.

Priorité :

erreur bloquante

alerte importante

recommandation utile

Structure :

NextAction(
    source_id="start_recording",
    kind="recommendation",
    message="Lancer l'enregistrement"
)

Cette action peut être :

affichée dans l’interface

exécutée via un bouton contextuel

Presentation Mode

Module :

services/presentation_mode.py

Responsabilité :

Déterminer le mode courant de la présentation.

Modes possibles :

IDLE
PREPARING
LIVE
PAUSED
REVIEW

Signification :

Mode	Description
IDLE	aucune slide chargée
PREPARING	slides chargées, pas d’enregistrement
LIVE	enregistrement actif
PAUSED	enregistrement en pause
REVIEW	enregistrement terminé

Deux fonctions existent :

determine_mode()

Détermine le mode à partir de l’état courant uniquement.

determine_mode_with_history()

Détermine le mode en prenant en compte la transition précédente.

Cela permet de détecter :

LIVE → REVIEW
Intégration dans l’interface

Les services sont utilisés dans :

controls/main_window.py

Le flux est :

Session
   ↓
build_session_summary()
   ↓
run_diagnostics()
   ↓
get_recommendations()
   ↓
determine_next_action()
   ↓
determine_presentation_mode()

Les résultats sont affichés dans :

la status bar

le tooltip

Certaines actions peuvent être exécutées directement via un bouton.

Principes de conception

Les services doivent respecter plusieurs règles.

Fonctions pures

Les services ne doivent pas modifier l’état de l’application.

Ils doivent fonctionner comme :

entrée → analyse → sortie
Pas de dépendance UI

Les services ne doivent pas :

importer PySide6

manipuler des widgets

dépendre de l’interface

Testabilité

Chaque règle doit être :

testable indépendamment

simple

explicable

Le projet dispose d’une suite de tests importante couvrant ces modules.

Extension du système

Ajouter une nouvelle règle doit être simple.

Exemple pour les diagnostics :

def check_xxx(summary) -> DiagnosticWarning | None

Puis l’ajouter dans :

DEFAULT_RULES

Même principe pour :

recommandations

actions

modes

Rôle dans l’architecture

Les services constituent le cerveau du copilote OBSpilot.

Ils permettent de transformer l’application :

d’un simple outil de contrôle OBS
en assistant intelligent de production vidéo.