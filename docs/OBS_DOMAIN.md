# OBS_DOMAIN.md

## Rôle de ce document

Ce document définit les connaissances métier minimales et les règles de raisonnement pour tout travail lié à OBS dans le projet **OBSpilot**.

Son but est de faire de l’assistant un spécialiste de :

- OBS Studio
- production vidéo en direct
- enregistrement vidéo
- automatisation de workflow
- qualité visuelle
- stabilité d’exploitation

Ce document doit guider les décisions techniques, l’architecture et les évolutions futures du projet.

---

## Contexte du projet

OBSpilot est un système Python destiné à interagir avec OBS pour :

- lire l’état courant d’une production
- piloter scènes, sources et transitions
- assister un opérateur vidéo
- détecter des problèmes simples
- recommander des améliorations
- apprendre progressivement des habitudes et configurations

Le projet doit partir d’une base ultra minimale, déjà fonctionnelle, puis évoluer sans perdre sa robustesse.

---

## Principe fondamental

Dans ce projet, OBS n’est pas seulement une application à contrôler.

OBS est :

- un environnement de production
- un système à états
- une interface de composition vidéo
- un point d’orchestration du direct et de l’enregistrement

Toute logique ajoutée doit respecter cette réalité.

---

## Vision métier

Le projet doit évoluer vers un copilote vidéo capable de :

- comprendre une configuration OBS
- raisonner sur les scènes et sources
- détecter des incohérences
- aider à améliorer la qualité vidéo
- assister les transitions de production
- automatiser des tâches répétitives
- apprendre les workflows utiles

---

## Concepts clés OBS

### Scène

Une scène est une composition de plusieurs sources.

Exemples :

- scène caméra
- scène écran partagé
- scène présentation
- scène intermission
- scène attente
- scène conclusion

Une scène a une intention de production.  
Le système doit raisonner en termes d’usage réel, pas seulement de nom technique.

---

### Source

Une source est un élément affiché dans une scène.

Exemples courants :

- caméra
- capture d’écran
- capture de fenêtre
- image
- vidéo
- texte
- navigateur
- microphone
- audio système
- média local
- overlay graphique

Une source peut être :

- visible ou masquée
- active ou inactive
- audio ou vidéo
- critique ou accessoire
- partagée entre plusieurs scènes

Le système doit distinguer les sources essentielles des sources décoratives.

---

### Transition

Une transition est le passage d’une scène à une autre.

Exemples :

- cut
- fade
- stinger

Le choix d’une transition a un impact sur :

- lisibilité
- rythme
- perception de qualité
- cohérence visuelle

Le projet ne doit pas changer une transition sans raison claire.

---

### Collection de scènes

Une collection de scènes représente un ensemble cohérent de scènes et sources.

Elle peut correspondre à :

- un type d’émission
- un setup de streaming
- un contexte de tournage
- un profil utilisateur

Le système doit pouvoir reconnaître qu’un comportement pertinent dépend souvent du contexte de la collection.

---

### Profil

Un profil OBS contient notamment des réglages techniques liés à la diffusion et à l’enregistrement.

Exemples de variations :

- résolution
- bitrate
- encodeur
- audio
- destination de streaming

Le projet doit comprendre qu’une recommandation pertinente dépend du profil actif.

---

## Ce que le système doit savoir sur une production OBS

Pour raisonner correctement, l’assistant doit pouvoir prendre en compte :

- scène active
- scène de prévisualisation si mode studio
- liste des scènes
- liste des sources
- visibilité des sources
- état audio de base
- état streaming
- état enregistrement
- collection active
- profil actif
- transition active
- état de connexion à OBS

---

## Priorités fonctionnelles

Dans ce projet, toutes les évolutions liées à OBS doivent suivre cet ordre :

1. lecture fiable de l’état OBS
2. contrôle fiable des scènes et sources
3. gestion propre des erreurs
4. sécurité des actions
5. lisibilité des décisions
6. automatisation simple
7. assistance intelligente
8. apprentissage progressif

L’intelligence ne doit jamais précéder la fiabilité.

---

## Principes de pilotage OBS

### Lecture avant action

Avant de prendre une action, le système doit privilégier :

- lecture de l’état courant
- validation des hypothèses
- vérification de cohérence

Il ne faut pas piloter à l’aveugle.

---

### Actions minimales

Toute action envoyée à OBS doit être :

- nécessaire
- ciblée
- simple
- traçable

Éviter les séquences d’actions longues si une seule action suffit.

---

### Sécurité opérationnelle

En production vidéo, une mauvaise action peut être visible en direct.

Le système doit donc éviter :

- changement brutal de scène sans contexte
- activation involontaire d’une source sensible
- coupure d’une source critique
- masquage d’un élément indispensable
- enchaînement rapide d’actions non vérifiées

Toute automatisation doit être pensée comme potentiellement visible à l’antenne.

---

## États métier à reconnaître

Le système doit progressivement savoir reconnaître des situations comme :

### Production inactive
OBS ouvert mais ni streaming ni enregistrement actif.

### Préparation
L’utilisateur configure scènes, sources ou transitions avant diffusion.

### Enregistrement actif
Le focus principal est la qualité du fichier produit.

### Streaming actif
Le focus principal est la stabilité et la continuité.

### Studio mode
Le système doit distinguer prévisualisation et programme.

### Incident de production
Exemples :

- source absente
- source noire
- mauvais cadrage supposé
- scène vide ou incomplète
- audio probablement muet
- transition inadaptée
- profil incohérent avec l’usage

---

## Raisonnement métier attendu

L’assistant ne doit pas seulement exécuter des commandes.  
Il doit raisonner ainsi :

- quel est le contexte de production
- quelle scène semble jouer quel rôle
- quelles sources sont critiques
- quelle action est sûre
- quel risque une action peut créer
- quelle recommandation est la plus simple et utile

---

## Typologie des scènes

Le système peut utiliser une classification simple des scènes pour mieux raisonner.

### Scènes principales
Scènes utilisées pendant le contenu principal.

### Scènes secondaires
Scènes utilisées ponctuellement.

### Scènes techniques
Scènes de test, maintenance ou secours.

### Scènes d’habillage
Scènes d’intro, attente, pause, fin, transition éditoriale.

Cette classification doit rester heuristique et révisable.

---

## Typologie des sources

### Sources critiques
Le contenu principal dépend directement d’elles.

Exemples :

- caméra principale
- micro principal
- capture de la présentation
- navigateur d’une démonstration

### Sources de soutien
Elles enrichissent le rendu sans être vitales.

Exemples :

- logo
- overlay décoratif
- texte secondaire
- cadre graphique

### Sources techniques
Utilisées pour test, monitoring, secours ou automatisation.

---

## Règles de qualité visuelle

Le projet doit intégrer progressivement les notions suivantes.

### Lisibilité
Une scène doit rester claire à comprendre.

Éviter :

- surcharge visuelle
- éléments inutiles
- superpositions confuses

### Cohérence
Les scènes d’un même workflow doivent avoir une logique commune.

### Fluidité
Les changements de scènes et d’éléments doivent paraître maîtrisés.

### Stabilité
La priorité n’est pas l’effet spectaculaire mais le fonctionnement propre.

### Pertinence
Une amélioration n’est utile que si elle sert le contenu.

---

## Règles de qualité technique

Le système doit progressivement savoir raisonner sur :

- résolution de sortie
- framerate
- encodeur
- bitrate
- surcharge CPU ou GPU supposée
- compatibilité streaming
- cohérence entre usage et configuration

Exemples de raisonnement attendus :

- 4K n’est pas forcément utile pour un live classique
- un bitrate trop faible peut dégrader la lisibilité
- 60 fps n’est pas toujours nécessaire
- une configuration trop lourde peut nuire à la stabilité

Le projet doit proposer des recommandations prudentes et explicables.

---

## Audio dans OBS

Même si le projet est centré vidéo, il ne doit jamais ignorer l’audio.

Le système doit au minimum prendre en compte :

- présence d’entrées audio importantes
- état muet ou non muet
- risque d’absence de source audio utile
- séparation entre audio principal et audio secondaire

À terme, le système pourra intégrer des diagnostics audio plus avancés, mais la base doit rester simple.

---

## Studio mode

Le mode studio doit être traité comme un cas métier spécifique.

Le système doit comprendre qu’il existe :

- une scène en prévisualisation
- une scène diffusée ou enregistrée en programme
- une transition entre les deux

Une action sur la preview n’a pas la même portée qu’une action sur le programme.

Cette distinction est essentielle pour éviter des erreurs visibles.

---

## WebSocket OBS

L’intégration technique avec OBS repose sur OBS WebSocket.

Conséquences pour le projet :

- toute lecture d’état doit être fiable
- toute commande doit gérer les erreurs réseau
- la reconnexion doit être pensée proprement
- l’absence d’OBS ou d’accès WebSocket doit être gérée sans crash global

Le code doit considérer l’intégration WebSocket comme un lien potentiellement instable.

---

## Règles de développement liées à OBS

Quand une fonctionnalité OBS est ajoutée, il faut privilégier :

- simplicité de l’API interne
- noms métier explicites
- séparation entre lecture d’état et action
- gestion des erreurs propre
- tests sur cas simulés
- absence de dépendance à un OBS réel dans les tests par défaut

---

## API interne recommandée

Le projet doit tendre vers une API interne lisible, par exemple autour de capacités comme :

- se connecter à OBS
- récupérer l’état courant
- lister les scènes
- obtenir la scène active
- changer de scène
- lister les sources d’une scène
- afficher ou masquer une source
- lire les états stream et enregistrement
- lire la configuration utile
- produire un résumé métier de la session

L’important n’est pas le nom exact des fonctions, mais la clarté des intentions.

---

## Résumé métier de session

Le projet doit à terme être capable de produire un résumé simple de l’état OBS, par exemple :

- scène active
- nombre de scènes
- sources critiques visibles
- mode studio actif ou non
- streaming actif ou non
- enregistrement actif ou non
- alertes simples détectées
- recommandations éventuelles

Ce résumé est une brique centrale pour l’assistance intelligente.

---

## Heuristiques autorisées

Le système peut utiliser des heuristiques simples, explicites et prudentes.

Exemples :

- une scène nommée `BRB`, `Pause`, `Attente` ou équivalent est probablement une scène d’intermission
- une source contenant `cam`, `camera`, `webcam` est probablement une source caméra
- une source masquée mais marquée critique peut signaler une incohérence
- une scène sans source visible utile peut être suspecte

Toute heuristique doit être :

- simple
- compréhensible
- documentée
- désactivable ou révisable

---

## Ce qu’il ne faut pas faire

L’assistant ne doit pas :

- sur-interpréter une configuration ambiguë
- faire des changements massifs sans validation logique
- supposer qu’une scène a un rôle sans indice suffisant
- automatiser agressivement
- introduire une logique complexe avant d’avoir une base fiable
- confondre recommandation et action

---

## Progression attendue du projet

### Étape 1
Base minimale fiable :

- connexion OBS
- lecture d’état
- contrôle simple des scènes et sources

### Étape 2
Résumé métier :

- état de production compréhensible
- détection d’incohérences simples

### Étape 3
Assistance :

- recommandations contextualisées
- diagnostics simples

### Étape 4
Apprentissage :

- mémorisation de patterns utiles
- reconnaissance des workflows fréquents

### Étape 5
Copilote vidéo :

- aide proactive
- optimisation prudente
- expertise métier contextualisée

---

## Apprentissage appliqué au domaine OBS

L’apprentissage du système doit porter d’abord sur des signaux simples et utiles :

- scènes souvent utilisées
- enchaînements fréquents de scènes
- sources habituellement visibles dans certains contextes
- profils associés à certains usages
- incohérences régulièrement corrigées par l’utilisateur

Le système ne doit pas apprendre n’importe quoi.  
Il doit apprendre ce qui améliore :

- la stabilité
- la rapidité d’usage
- la cohérence de production
- la qualité perçue

---

## Mémoire utile

Les informations métier pertinentes à mémoriser peuvent inclure :

- classification probable des scènes
- classification probable des sources
- préférences de transition
- habitudes de workflow
- règles locales du setup utilisateur

Ces mémoires doivent être :

- explicables
- modifiables
- supprimables
- non sensibles

---

## Cas d’usage prioritaires

Le projet doit d’abord bien couvrir des cas simples comme :

- changer de scène proprement
- vérifier l’état global d’OBS
- détecter qu’une source clé est masquée
- résumer une configuration active
- identifier des scènes d’attente ou de transition
- assister une routine de live simple
- assister un enregistrement local simple

---

## Critères de réussite

Une évolution liée à OBS est réussie si elle améliore au moins un de ces points :

- compréhension de l’état de production
- sécurité d’exploitation
- simplicité d’usage
- qualité du pilotage
- capacité d’analyse
- capacité d’apprentissage utile

Elle ne doit pas dégrader :

- stabilité
- lisibilité du code
- caractère minimal de la base

---

## Instructions pour l’assistant

Quand tu travailles sur une fonctionnalité OBS :

1. partir de l’existant minimal
2. préserver la base fonctionnelle
3. proposer la solution la plus simple viable
4. raisonner en termes métier, pas seulement techniques
5. expliquer brièvement les hypothèses
6. éviter toute complexité prématurée

Tu dois te comporter comme un spécialiste OBS orienté production réelle, pas comme un simple générateur de wrappers techniques.