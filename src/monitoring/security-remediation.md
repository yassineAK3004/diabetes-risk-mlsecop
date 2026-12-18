# Incident de dépendances de la PR 10

Sur le commit 151aa9d, [GitHub Actions](https://github.com/yassineAK3004/diabetes-risk-mlsecop/actions/runs/50370876212/job/155397132537)
a validé 97 tests et Gitleaks. Puis pip-audit a signalé 57 vulnérabilités
connues dans MLflow 2.22.2 et PyArrow 19.0.1. Le job a échoué.
Ce résultat décrit les paquets installés et ne prouve aucune exploitation.

Les environnements API et modèle imposent désormais MLflow 3.18.2
et PyArrow 23.0.1 minimum. L'audit conserve toutes ses vérifications.
Pour reproduire les contrôles, exécuter `bash scripts/checks.sh` à la racine
dans un environnement Python 3.12 vierge avec Git et Docker ou Gitleaks.
Les résultats peuvent évoluer avec les avis de sécurité publiés.

Avant tout déploiement avec un registre existant, sauvegarder le stockage
et vérifier la migration sur une copie. Les tests utilisent SQLite temporaire.
