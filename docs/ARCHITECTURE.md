# ARCHITECTURE.md

## Structure du projet

obspilot/
core/
obs/
video/
learning/

tests/


---

## Modules

### core

Coordination du système.

Responsable de :

- logique principale
- orchestration
- règles de décision

---

### obs

Interface avec OBS.

Responsabilités :

- connexion WebSocket
- lecture de l’état OBS
- contrôle des scènes
- contrôle des sources

---

### video

Analyse vidéo.

Responsable de :

- qualité vidéo
- analyse d’image
- optimisation visuelle

---

### learning

Système d’apprentissage.

Responsable de :

- mémoriser les configurations
- analyser les comportements
- améliorer les recommandations

---

## Principe architectural

Les modules doivent rester **faiblement couplés**.

La logique vidéo ne doit pas dépendre directement d’OBS.

---

## Évolution

Le projet doit pouvoir évoluer vers :

- analyse temps réel
- optimisation automatique
- copilote de production