# Modèles et MLflow · Marwamhaya

Issue #3 · feature/3-model-registry → develop

Créer src/models/, tests/model/, requirements/model.txt, params.yaml, ops/model.sh et ops/promote.sh. Comparer régression logistique et forêt aléatoire sur les mêmes partitions. Tracer paramètres, rappel, précision, F1, ROC AUC, empreinte des données et SHA dans MLflow. Conserver le test final indépendant. Enregistrer DiabetesRisk, écrire model.json, ne modifier production que dans promote.sh après smoke test. Mémoriser la version précédente pour rollback. Tester avec MLflow local et données synthétiques.

## Méthode

Lire docs/contracts.md. Travailler dans les chemins indiqués, sans modifier les composants voisins. Écrire les tests avec des fixtures locales dans ton dossier. Utiliser Python 3.12 et des dépendances compatibles dans requirements/. Les tests de PR ne doivent dépendre ni d’un service externe, ni d’un secret, ni du travail des autres membres.

Tester, documenter les limites et joindre les résultats dans la PR. Commits conventionnels en anglais. Ne jamais changer l’identité Git d’un autre compte. Aucun push forcé, aucune fusion directe sur develop ou main.
