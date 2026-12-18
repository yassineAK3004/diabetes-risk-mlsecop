# Diabetes Risk MLSecOps

Projet pédagogique à cinq sur le jeu CDC UCI 891. Aucun usage clinique.

[Instructions des quatre Codex](docs/prompts.md) · [Issues](https://github.com/yassineAK3004/diabetes-risk-mlsecop/issues) · [Contrats](docs/contracts.md) · [Livraison](docs/architecture.md)

## Démarrage

Travailler depuis develop. Lire CONTRIBUTING.md et le fichier docs/tasks/ correspondant à son issue. Utiliser Python 3.12 dans un environnement virtuel.

    python -m pip install pytest
    python -m pytest -q

Le socle contient la CI, le contrôle de livraison et les tests de simulation. Les composants DVC, MLflow, API, Kubernetes et surveillance sont livrés séparément dans les issues 2 à 5. Le déploiement reste désactivé jusqu’à leur intégration et à la configuration des services.
