# Cinq propositions d’issues GitHub

Chaque section peut être copiée dans une issue. Remplacer N par son numéro réel.
Les responsables sont proposés selon l’ordre des comptes fournis. Le fichier
CODEOWNERS indique à qui demander une revue. Choisir un autre relecteur si
la personne proposée est aussi l’auteur de la PR.

## Automatiser le Release Gate dans GitHub Actions

Responsable proposé @yassineAK3004 — branche `feature/N-release-gate`

- [ ] Relier les contrôles GitFlow, pytest, qualité du modèle, sécurité et staging au gate.
- [ ] Vérifier que les rapports concernent le même commit, la même image et la même version MLflow.
- [ ] Joindre deux résultats CI, un refus pour rapport absent et une validation complète.

## Reproduire la préparation du jeu CDC avec DVC

Responsable proposée @OurraiAsmae — branche `feature/N-data-pipeline`

- [ ] Charger UCI 891 et contrôler les 21 variables et la cible Diabetes_binary.
- [ ] Produire des partitions reproductibles et versionner dvc.yaml et dvc.lock.
- [ ] Montrer un second dvc repro sans changement et un test de rejet de colonne manquante.

## Comparer les modèles et enregistrer le candidat MLflow

Responsable proposée @Marwamhaya — branche `feature/N-model-registry`

- [ ] Utiliser les mêmes partitions DVC pour la régression logistique et la forêt aléatoire.
- [ ] Tracer rappel, précision, F1, ROC AUC, commit et version des données.
- [ ] Tester le rejet d’une régression et conserver l’alias production jusqu’à la validation du déploiement.

## Déployer FastAPI sur Minikube

Responsable proposé @Whosredais — branche `feature/N-api-kubernetes`

- [ ] Servir une version précise du modèle avec /predict, /health et /ready.
- [ ] Construire une image Docker non-root et tester les probes en staging.
- [ ] Démontrer le retour à la dernière paire image/modèle validée après un échec.

## Surveiller la dérive et intégrer les contrôles de sécurité

Responsable proposée @Yasmina-Badi03 — branche `feature/N-monitoring-security`

- [ ] Comparer des lots simulés avec Evidently sans journaliser de données individuelles.
- [ ] Exécuter Gitleaks, Bandit et Trivy et transmettre leurs résultats au Release Gate.
- [ ] Joindre une alerte de dérive simulée et un test de blocage sur rapport de sécurité négatif.
