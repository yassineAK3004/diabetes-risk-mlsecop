# Sécurité et surveillance · Yasmina-Badi03

Issue #5 · feature/5-monitoring-security → develop

Créer security/ci.sh, ops/security.sh, src/monitoring/, tests/monitoring/, requirements/monitoring.txt et k8s/monitoring/. Gitleaks, pip-audit, Trivy sur le digest GHCR, échec sur HIGH/CRITICAL et en cas de scan indisponible. Bandit est déjà dans la CI. Produire security.json. Démontrer Evidently sur deux lots simulés, rapport agrégé sans données personnelles, CronJob et proposition de réentraînement soumise aux mêmes contrôles seulement si nouvelles données labellisées validées. Tester refus et dérive sans dépendance externe.

## Méthode

Lire docs/contracts.md. Travailler dans les chemins indiqués, sans modifier les composants voisins. Écrire les tests avec des fixtures locales dans ton dossier. Utiliser Python 3.12 et des dépendances compatibles dans requirements/. Les tests de PR ne doivent dépendre ni d’un service externe, ni d’un secret, ni du travail des autres membres.

Tester, documenter les limites et joindre les résultats dans la PR. Commits conventionnels en anglais. Ne jamais changer l’identité Git d’un autre compte. Aucun push forcé, aucune fusion directe sur develop ou main.
