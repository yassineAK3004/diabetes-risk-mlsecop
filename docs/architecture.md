# Vérification et livraison

## Contrôles d’intégration

Le [workflow CI](../.github/workflows/ci.yml) s’exécute sur les demandes de fusion vers `develop` ou `main` et sur les envois directs vers ces deux branches. Pour une demande de fusion, il vérifie aussi le nom de branche et les messages de commit.

Sous Linux, activer l’environnement Python 3.12 décrit dans le [README](../README.md). Prévoir Git, Bash, uv, un accès réseau et Gitleaks ou Docker. Depuis la racine du dépôt, exécuter les contrôles sans déployer l’application.

```bash
bash scripts/checks.sh
```

Le script vérifie les dépendances, lance Ruff, Bandit et pytest, puis recherche les secrets et les dépendances vulnérables. Le contrôle DVC utilise un environnement PyPy distinct. Dans GitHub Actions, une étape supplémentaire construit les images de l’API et de la surveillance, puis teste cette dernière sans accès réseau. Les rapports simulés des tests ne constituent pas des preuves de livraison.

## Livraison

Préparer la branche `release/X.Y.Z` depuis `develop` et ouvrir une demande de fusion vers `main`. Avant toute publication, vérifier que les rapports exigés par le [contrôle de livraison](../src/release_gate.py) correspondent à la version visée.

Le workflow Release est désactivé tant que RELEASE_ENABLED ne vaut pas true. Il démarre sur main ou manuellement depuis main. Configurer l’environnement production limité à main, les secrets KUBE_CONFIG_B64 (configuration de service à droits minimaux), MLFLOW_TRACKING_URI et si nécessaire MLFLOW_TRACKING_TOKEN. DVC_REMOTE_URL désigne un stockage accessible au runner. Le cluster doit pouvoir lire GHCR. Ne pas exposer Minikube sur Internet.

Le runner hébergé doit joindre le cluster, MLflow et les données. Pour un Minikube privé, laisser le workflow distant désactivé. Depuis un terminal Bash local sur le commit validé, avec kubectl configuré, Docker connecté à GHCR et les variables de service définies, exécuter :

    bash scripts/checks.sh && bash scripts/release.sh

Cette commande peut modifier le cluster. Utiliser un environnement de démonstration dédié. L’ordre est data → model → build → security → staging → smoke → gate → production → smoke → promotion. Un échec avant production bloque la livraison. Un échec pendant le déploiement ou la promotion déclenche rollback.sh et laisse le job en échec. Examiner les rapports et l’état réel du cluster avant de relancer.
