# Surveillance et sécurité

Depuis la racine avec Python 3.12 et Git Bash, dans un environnement virtuel actif

    python -m pip install -r requirements/monitoring.txt pytest bandit==1.8.6
    python -m pytest -q tests/monitoring
    python -m src.monitoring.drift

Evidently compare 200 BMI synthétiques à une copie décalée de 10 unités.
Une variable détectée suffit à déclencher l'alerte. Sortie agrégée observée

    {"simulated": true, "drifted_columns": 1, "alert": true, "propose_retraining": false}

La dérive ne mesure pas la performance clinique. Aucun export de lignes.
Seul un processus de validation de confiance doit fournir à decision les trois
confirmations de nouveauté, labellisation et validation. La démo les laisse
désactivées. Une proposition nécessite ensuite revue, pipeline de données,
entraînement candidat, CI, scans, staging, smoke tests et Release Gate.
Aucune promotion automatique par le CronJob.

## Minikube local

    minikube image build -t diabetes-monitoring:demo -f k8s/monitoring/Dockerfile .
    kubectl --context minikube apply -f k8s/monitoring/cronjob.yaml
    kubectl --context minikube create job --from=cronjob/diabetes-drift-demo drift-test
    kubectl --context minikube logs job/drift-test

Exécution quotidienne à 02 h selon le contrôleur. Image locale requise.

## Contrôles

Le script de CI appelle Gitleaks sur Git (binaire ou Docker) et pip-audit
sur l'environnement installé. Bandit est déjà exécuté par scripts/checks.sh.
La livraison réexécute ces contrôles puis utilise le binaire Trivy sur
le digest distant de build.json. Prévoir un accès GHCR externe au dépôt.
Un outil absent, une erreur ou une vulnérabilité HIGH ou CRITICAL de
l'image bloque la livraison. Les tests simulent les outils dans un dossier
temporaire et passent le JSON au véritable Release Gate.
