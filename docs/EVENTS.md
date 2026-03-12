# EVENTS.md

## Objectif

Ce document décrit les **événements importants** dans OBSpilot.

Le projet repose sur une logique largement **pilotée par événements** :

- signaux Qt
- callbacks utilisateur
- rafraîchissements explicites
- mises à jour dérivées du copilote

Documenter ces événements permet de comprendre :

- quand l’interface se met à jour
- quand le copilote se recalcule
- quelles actions déclenchent quelles réactions
- où ajouter de nouveaux branchements sans casser l’existant

---

# Vue d’ensemble

OBSpilot fonctionne comme un système réactif.

Un changement utilisateur ou système provoque :

1. une mise à jour d’état
2. éventuellement une émission de signal
3. un rafraîchissement de l’interface
4. un recalcul du copilote

Schéma simplifié :

```text
Utilisateur / OBS
      ↓
 changement d'état
      ↓
 signaux Qt / appel direct
      ↓
 mise à jour UI
      ↓
 refresh copilote
      ↓
 diagnostics / recommandations / action suivante / mode
Types d’événements

Le projet utilise principalement quatre familles d’événements.

1. Événements de session

Ils représentent des changements de l’état métier partagé.

Exemples :

changement de connexion

changement de slide

changement de layout

Ces événements sont portés principalement par Session.

2. Événements OBS

Ils viennent de l’intégration avec OBS.

Exemples :

connexion réussie

perte de connexion

état enregistrement changé

liste d’inputs récupérée

screenshot récupéré

Ces événements sont portés par OBSClient.

3. Événements UI

Ils viennent de l’utilisateur.

Exemples :

clic sur la timeline

sélection d’un layout

choix d’une caméra

ouverture d’un exposé

chargement d’un dossier

clic sur le bouton d’action

Ces événements sont gérés principalement dans controls/.

4. Rafraîchissements explicites

Certains changements ne déclenchent pas naturellement tous les signaux nécessaires.

Dans ce cas, l’interface appelle explicitement un rafraîchissement.

Exemple :

chargement d’un exposé

chargement d’un dossier de slides

rechargement de timeline

Ces cas sont importants pour garder le copilote synchronisé.

Événements principaux
Session.connection_changed

Origine :

connexion OBS réussie

perte de connexion OBS

déconnexion volontaire

Effets possibles :

mise à jour de l’interface de connexion

mise à jour du statut

démarrage ou arrêt de certains timers

recalcul du copilote

Session.slide_changed

Origine :

navigation clavier

clic dans la timeline

sélection programmée de slide

Effets possibles :

mise à jour du slide affiché

mise à jour des notes

recalcul du copilote

Important :

si la valeur ne change pas, le signal peut ne pas être émis.
Dans ce cas, un rafraîchissement explicite peut être nécessaire.

Session.layout_changed

Origine :

clic sur le sélecteur de layout

action recommandée appliquée

restauration de préférence

Effets possibles :

repositionnement des widgets

mise à jour visuelle de la présentation

recalcul du copilote

OBSClient.connected

Origine :

connexion OBS réussie

reconnexion automatique réussie

Effets possibles :

mise à jour de l’état de session

rafraîchissement des sources caméra

démarrage de synchronisation enregistrement

recalcul du copilote

OBSClient.disconnected

Origine :

perte de connexion

erreur de communication

fermeture volontaire

Effets possibles :

passage en état dégradé

arrêt de synchronisations dépendantes d’OBS

mise à jour du statut

lancement éventuel de reconnexion automatique

recalcul du copilote

OBSClient.screenshot_fetched

Origine :

demande de screenshot OBS

Effets possibles :

mise à jour du CameraWidget

Remarque :

la logique caméra doit utiliser l’API publique d’OBSClient, pas d’accès à des attributs privés.

Rafraîchissement du copilote

Le copilote est recalculé dans la logique de :

MainWindow._refresh_diagnostics()

Ce nom historique couvre maintenant plus que les diagnostics.

Ce rafraîchissement met à jour :

le résumé de session

les diagnostics

les recommandations

l’action suivante

le mode de présentation

l’affichage du label de status bar

le tooltip

le bouton d’action contextuel

Déclencheurs du recalcul copilote

Le recalcul doit se produire au minimum lors de :

changement de connexion

changement de slide

changement de layout

chargement d’un dossier de slides

ouverture d’un exposé

rechargement de la timeline

Cette liste est importante.

Un bug déjà rencontré venait d’un recalcul absent après chargement de slides, alors que la timeline avait bien été mise à jour.

Flux événementiels importants
1. Chargement d’un dossier de slides

Flux :

Utilisateur
  ↓
_open_slide_folder()
  ↓
SlideDeck chargé
  ↓
Timeline rechargée
  ↓
_refresh_diagnostics()
  ↓
copilote mis à jour

Point important :

le recalcul copilote doit être explicite si aucun signal métier naturel ne couvre correctement ce changement.

2. Ouverture d’un exposé

Flux :

Utilisateur
  ↓
_open_expose()
  ↓
SlideDeck chargé depuis DB
  ↓
Timeline rechargée
  ↓
_refresh_diagnostics()
3. Changement de slide

Flux :

Timeline / clavier
  ↓
Session.current_slide
  ↓
slide_changed
  ↓
mise à jour slide + notes
  ↓
_refresh_diagnostics()
4. Changement de layout

Flux :

Utilisateur / action recommandée
  ↓
Session.layout
  ↓
layout_changed
  ↓
LayoutManager.apply_layout()
  ↓
_refresh_diagnostics()
5. Connexion OBS

Flux :

Dialogue connexion
  ↓
OBSClient.connect()
  ↓
connected
  ↓
Session.connection_changed
  ↓
refresh sources caméra
  ↓
sync enregistrement
  ↓
_refresh_diagnostics()
6. Perte de connexion OBS

Flux :

appel OBS échoue
  ↓
_handle_connection_lost()
  ↓
disconnected
  ↓
Session.connection_changed
  ↓
timer de reconnexion éventuel
  ↓
_refresh_diagnostics()
7. Action suivante appliquée

Flux :

Bouton action contextuel
  ↓
_apply_next_action()
  ↓
action UI / Session / OBS
  ↓
état modifié
  ↓
_refresh_diagnostics()

Le système doit toujours revenir vers un état cohérent après exécution.

Principes à respecter
1. Préférer les signaux métier

Quand c’est possible, utiliser un signal exprimant un vrai changement métier plutôt qu’un rafraîchissement arbitraire.

Exemples :

slide_changed

layout_changed

connection_changed

2. Rafraîchir explicitement si nécessaire

Si un changement important n’émet pas naturellement le bon signal, appeler explicitement le recalcul dérivé.

Exemple typique :

chargement de slides alors que current_slide reste à 0

3. Éviter les doubles sources de vérité

La timeline, le copilote et la présentation doivent refléter le même état logique.

Si une zone se met à jour “en direct” sans passer par les chemins attendus, il faut vérifier que les couches dérivées sont aussi rafraîchies.

4. Garder les services purs

Les services du copilote ne doivent pas déclencher eux-mêmes d’événements UI.

Ils prennent un état en entrée et produisent un résultat.

entrée → analyse → sortie

Ils ne doivent pas :

manipuler des widgets

émettre des signaux Qt

déclencher des actions

5. Éviter les effets de bord cachés

Quand une méthode fait à la fois :

chargement de contenu

mise à jour timeline

mise à jour status bar

persistance

cela devient fragile.

Préférer une séquence lisible d’étapes explicites.

Points sensibles connus
Chargement de slides sans changement d’index

Cas connu :

des slides sont chargées

current_slide reste à 0

slide_changed ne s’émet pas

la timeline est correcte

le copilote reste sur un ancien état

Solution actuelle :

appel explicite à _refresh_diagnostics() après certains chargements

Reconnexion OBS

Le retour de connexion doit déclencher correctement :

mise à jour de session

refresh caméra

sync enregistrement

copilote

Sinon, l’UI risque de rester dans un état partiellement ancien.

Bouton d’action

Le bouton contextuel dépend de :

diagnostics

recommandations

next action

Il doit être recalculé avec le reste, jamais séparément.

Bonnes pratiques pour les évolutions futures

Quand tu ajoutes une nouvelle fonctionnalité, pose-toi toujours ces questions :

quel état métier change ?

quel signal existe déjà ?

faut-il un nouveau signal ?

faut-il un refresh explicite ?

le copilote doit-il être recalculé ?

Règle simple pour l’assistant

Avant d’ajouter une logique réactive :

identifier l’événement source

identifier l’état concerné

identifier les composants dérivés

vérifier si un signal existant suffit

sinon ajouter un déclenchement explicite minimal

Ne pas multiplier les événements si un flux simple existe déjà.