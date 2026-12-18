# API, Docker et Kubernetes · Whosredais

Issue #4 · feature/4-api-kubernetes → develop

Créer api/, tests/api/, requirements/api.txt, docker/, docker-compose.yml, k8s/ hors monitoring et ops/{build,staging,production,smoke,rollback}.sh. FastAPI avec clé API, validation des 21 champs, /predict, /health, /ready, /model/info. Docker non-root, image GHCR par digest, Minikube, deux namespaces, Service, ConfigMap, Secret externe, PVC, probes. Charger la version MLflow exacte. Vérifier le digest et la version active en staging puis production. Sauvegarder et restaurer la dernière paire image/modèle en cas d’échec. Tester avec un modèle factice.

## Méthode

Lire docs/contracts.md. Travailler dans les chemins indiqués, sans modifier les composants voisins. Écrire les tests avec des fixtures locales dans ton dossier. Utiliser Python 3.12 et des dépendances compatibles dans requirements/. Les tests de PR ne doivent dépendre ni d’un service externe, ni d’un secret, ni du travail des autres membres.

Tester, documenter les limites et joindre les résultats dans la PR. Commits conventionnels en anglais. Ne jamais changer l’identité Git d’un autre compte. Aucun push forcé, aucune fusion directe sur develop ou main.
