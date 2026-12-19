# Diabetes Risk MLSecOps

Ce projet pédagogique suit une version de modèle depuis les réponses au [questionnaire CDC hébergé par UCI](https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators) jusqu’à une prédiction sous Kubernetes. La cible correspond au statut déclaré dans l’enquête. L’application ne fournit aucun diagnostic médical.

## Architecture

| Étape | Fonction | Documentation |
| --- | --- | --- |
| Données | DVC suit les fichiers et reproduit le découpage entre entraînement, validation et test. | [Pipeline de données](docs/data-pipeline.md) |
| Modèle | MLflow conserve les expériences et identifie la version candidate. | [Registre](src/models/README.md) |
| Prédiction | FastAPI valide les 21 entrées et renvoie la classe prédite et la version utilisée. | [API](api/README.md) |
| Déploiement | Docker construit les images et Kubernetes exécute les services. | [Exploitation](docs/architecture.md) |
| Surveillance | Evidently compare les distributions des données à une référence. | [Monitoring](src/monitoring/README.md) |

## Lancer les tests sous Linux

Depuis la racine du dépôt, avec Python 3.12 et Bash, créer un environnement isolé et installer les dépendances des composants.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install pytest==9.2.0 -r requirements/api.txt -r requirements/data.txt -r requirements/model.txt -r requirements/monitoring.txt
python -m pytest -q
```

Pour inclure les contrôles de qualité et de sécurité, suivre le [guide de vérification](docs/architecture.md). Les tests locaux ne publient aucune image.

## Validation et livraison

La démonstration locale utilise une régression logistique enregistrée comme candidate. La surveillance a été testée sur un lot simulé. Une prédiction réussie dans Minikube ne suffit pas à autoriser la publication.

Le [contrôle de livraison](src/release_gate.py) vérifie la cohérence des rapports de données, de modèle, de construction, de sécurité, de préproduction et d’intégration continue. Le [workflow de livraison](.github/workflows/release.yml) exige la branche `main` et la variable `RELEASE_ENABLED` à `true`. Créer une branche `release/*` ne déclenche pas ce déploiement.

## Travail en équipe

[Guide de contribution](CONTRIBUTING.md) · [Contrats entre composants](docs/contracts.md) · [Suivi des tâches](https://github.com/yassineAK3004/diabetes-risk-mlsecop/issues)

L’équipe a utilisé Codex pour l’aider à développer et à documenter le projet.
