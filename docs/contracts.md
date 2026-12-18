# Contrats d’intégration

Chaque lot peut démarrer avec des données synthétiques. Python 3.12, scripts Bash exécutés depuis la racine. Tests unitaires hors ligne. Un fichier requirements/<lot>.txt par lot. Aucun secret, modèle, CSV ou log individuel dans Git ou les artefacts CI.

## Échanges

- Données CDC UCI 891. data/processed/{train,validation,test}.csv en UTF-8 sans index. Colonnes dans cet ordre : HighBP, HighChol, CholCheck, BMI, Smoker, Stroke, HeartDiseaseorAttack, PhysActivity, Fruits, Veggies, HvyAlcoholConsump, AnyHealthcare, NoDocbcCost, GenHlth, MentHlth, PhysHlth, DiffWalk, Sex, Age, Education, Income, Diabetes_binary. Normaliser les noms à l’import. Seed 42. Cible 0/1, exclue de l’inférence. Empreinte SHA-256 des octets des trois fichiers concaténés dans cet ordre.
- MLflow via MLFLOW_TRACKING_URI. Modèle DiabetesRisk avec prétraitement inclus, signature DataFrame des 21 champs. Alias candidate, production et previous. Charger models:/DiabetesRisk/<version> en déploiement. Aucun changement de production pendant l’entraînement.
- POST /predict reçoit les 21 champs JSON à plat avec X-API-Key. Réponse JSON avec prediction (0 ou 1), model_version (chaîne). Service de démonstration uniquement. Kubernetes staging et production sur le même cluster, application diabetes-api.

## Preuves de livraison

Chaque adaptateur ops/<étape>.sh doit retourner un code non nul sur erreur et produire un JSON UTF-8 dans REPORT_DIR. Ne pas fabriquer une réussite si un composant manque. Chaque rapport reprend les identifiants précédents, sans recopier les métriques. Les identifiants sont des chaînes.

| Étape | Fichier | Champs obligatoires |
|---|---|---|
| data | data.json | sha = GITHUB_SHA, run = RUN_KEY, data_hash, data_validation booléen |
| model | model.json | sha, run, data_hash, model_version, model_registered booléen et recall, reference_recall, precision, baseline_precision numériques entre 0 et 1 |
| build | build.json | sha, run, data_hash, model_version, image = IMAGE_REPO@sha256:<64 hex> |
| security | security.json | identifiants de build et security booléen |
| staging | staging.json | identifiants de build et staging_ready booléen |
| orchestration | ci.json | identifiants de staging et tests booléen |

Comparer le rappel au modèle de production réévalué sur la validation courante, ou à la régression logistique au premier lancement. Comparer la précision à cette régression. Aucune baisse acceptée. smoke.sh reçoit staging ou production. production.sh déploie uniquement le digest et la version de staging.json. rollback.sh restaure l’état sauvegardé avant déploiement. promote.sh est la dernière opération et doit restaurer les alias en cas d’échec partiel.
