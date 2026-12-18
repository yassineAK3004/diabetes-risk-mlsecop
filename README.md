# Diabetes Risk MLSecOps

Projet pedagogique sur les indicateurs CDC (UCI 891). Aucun usage clinique.
Le depot demarre sur develop. Les fonctionnalites sont integrees par pull request.
Voir CONTRIBUTING.md pour le travail en equipe.

## Cible du projet

DVC et validation des donnees -> entrainement et suivi MLflow -> Model Registry
-> API FastAPI et Docker -> Kubernetes staging -> release gate -> production.
Evidently doit surveiller la derive sur donnees simulees.
Ne jamais publier de donnees individuelles, de secrets ou de modeles dans Git.
