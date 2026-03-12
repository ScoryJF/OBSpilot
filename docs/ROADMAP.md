ROADMAP.md
Objectif

Ce document décrit les étapes d’évolution prévues pour OBSpilot.

La roadmap doit rester :

réaliste

progressive

alignée avec l’architecture actuelle

Les évolutions doivent privilégier :

stabilité

simplicité

robustesse

amélioration progressive de l’expérience utilisateur

État actuel

La version actuelle dispose déjà de :

contrôle OBS fonctionnel

fenêtre de présentation

fenêtre de contrôle

gestion des slides

base de données locale

aperçu caméra

reconnexion OBS automatique

synchronisation de l’enregistrement

diagnostics système

recommandations utilisateur

détermination d’une action suivante

Le projet dispose également d’une suite de tests importante (>230 tests).

Phase 1 — Stabilisation de l’intégration OBS

Statut : largement terminé

Objectif : fiabiliser la communication avec OBS.

Fonctionnalités :

client OBS robuste

reconnexion automatique

gestion correcte des erreurs

API publique claire

récupération d’inputs OBS

screenshots thread-safe

Résultat attendu :

interaction stable avec OBS

absence de crash lors de pertes de connexion

Phase 2 — Robustesse de l’interface

Statut : terminé

Objectif : rendre l’interface fiable et cohérente.

Fonctionnalités :

CameraWidget corrigé

gestion correcte du redimensionnement

sélection de source caméra

persistance de la géométrie des fenêtres

persistance de préférences utilisateur

Résultat :

interface stable

meilleure expérience utilisateur

Phase 3 — Résumé de session

Statut : terminé

Objectif : comprendre l’état global de la session.

Module :

services/session_summary.py

Responsabilités :

construire un snapshot de l’état courant

centraliser les informations utiles

Exemples :

connexion OBS

état enregistrement

layout actif

slides chargées

scène active

Phase 4 — Diagnostics

Statut : terminé

Objectif : détecter automatiquement des incohérences.

Module :

services/diagnostics.py

Exemples de détection :

OBS non connecté

scène manquante

incohérence de slide

layout incompatible

Les diagnostics sont affichés dans la status bar.

Phase 5 — Recommandations

Statut : terminé

Objectif : proposer des conseils utiles.

Module :

services/recommendations.py

Exemples :

connecter OBS

charger des slides

changer de layout

ajouter une caméra

lancer l’enregistrement

Les recommandations sont affichées dans le tooltip de la status bar.

Phase 6 — Action suivante

Statut : terminé

Objectif : déterminer l’action la plus pertinente à effectuer.

Module :

services/next_action.py

Priorité :

erreurs

warnings

recommandations

Cette action est affichée en tête du tooltip.

Phase 7 — Amélioration du copilote

Statut : en cours

Objectif : rendre l’assistant plus utile sans complexité excessive.

Évolutions possibles :

recommandations plus contextuelles

suggestions de workflow

suggestions de layout selon contenu

amélioration de la lisibilité des conseils

Principe :

le copilote doit rester simple et explicable.

Phase 8 — Mémoire de workflow

Statut : à venir

Objectif : mémoriser certains comportements utilisateur.

Exemples :

layouts utilisés fréquemment

caméras utilisées

transitions entre slides

Applications possibles :

recommandations personnalisées

automatisation légère

Cette mémoire doit rester locale et simple.

Phase 9 — Actions assistées

Statut : futur

Objectif : permettre à l’utilisateur d’exécuter directement certaines actions suggérées.

Exemples :

bouton “Connecter OBS”

bouton “Lancer l’enregistrement”

bouton “Changer de layout”

Le système doit rester non intrusif.

Vision long terme

OBSpilot vise à devenir un copilote de production vidéo pour OBS.

Ce copilote doit être :

fiable

explicable

discret

utile

Il ne doit pas remplacer l’utilisateur, mais l’aider à piloter sa production.

Principe de développement

Les évolutions doivent :

rester petites

être testées

respecter l’architecture existante

éviter les refactorings massifs

La priorité reste :

stabilité avant nouvelles fonctionnalités.