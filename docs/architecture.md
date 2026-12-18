# Fonctionnement et exploitation

Une PR vers develop déclenche le job checks sur un runner GitHub sans accès au cluster. Le job vérifie la branche, les commits, les dépendances, Ruff, Bandit, pytest et les contrôles security/ci.sh lorsqu’ils existent. Les quatre lots peuvent avancer en parallèle. Les mocks de tests ne fournissent jamais de preuve de livraison.

## Livraison

Après les quatre PR, vérifier les neuf scripts ops/ et le contrat. Préparer release/X.Y.Z depuis develop, ouvrir une PR vers main, obtenir une revue, puis taguer le commit validé et reporter la release dans develop. Un hotfix part de main et revient dans les deux branches.

Le workflow Release est désactivé tant que RELEASE_ENABLED ne vaut pas true. Il démarre sur main ou manuellement depuis main. Configurer l’environnement production limité à main, les secrets KUBE_CONFIG_B64 (configuration de service à droits minimaux), MLFLOW_TRACKING_URI et si nécessaire MLFLOW_TRACKING_TOKEN. DVC_REMOTE_URL désigne un stockage accessible au runner. Le cluster doit pouvoir lire GHCR. Ne pas exposer Minikube sur Internet.

Le runner hébergé doit joindre le cluster, MLflow et les données. Pour un Minikube privé, laisser le workflow distant désactivé. Depuis un terminal Bash local sur le commit validé, avec kubectl configuré, Docker connecté à GHCR et les variables de service définies, exécuter :

    bash scripts/checks.sh && bash scripts/release.sh

Cette commande peut modifier le cluster. Utiliser un environnement de démonstration dédié. L’ordre est data → model → build → security → staging → smoke → gate → production → smoke → promotion. Un échec avant production bloque la livraison. Un échec pendant le déploiement ou la promotion déclenche rollback.sh et laisse le job en échec. Examiner les rapports et l’état réel du cluster avant de relancer.

## Tests isolés

Installer pytest et lancer python -m pytest -q. Sous Windows définir TEST_BASH vers Git/bin/bash.exe pour inclure les quatre simulations du script de livraison. Les tests ne lancent aucun conteneur.
