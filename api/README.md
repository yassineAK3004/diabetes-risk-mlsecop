# DiabetesRisk sur Minikube

Démonstration pédagogique uniquement. Exécuter les commandes Bash depuis la
racine, dans un environnement Python 3.12. Les tests n'appellent ni Docker,
ni Kubernetes, ni un registre distant.

```bash
python -m pip install -r requirements/api.txt pytest
python -m pytest -q tests/api
python -m pytest -q tests/api/test_release.py -k rollback
```

Le scénario de panne simule une production validée en version 12 et une
nouvelle image en version 17. Après une erreur de prédiction, il vérifie
le rétablissement **du digest et de la version 12**, puis le nouveau contrôle
du service. Les fichiers de simulation restent dans le dossier temporaire de
pytest et ne fournissent aucune preuve de livraison.

## Contrat HTTP

Pour un essai local, exporter `API_KEY`, `MLFLOW_TRACKING_URI`, au besoin
`MLFLOW_TRACKING_TOKEN`, et une `MODEL_VERSION` numérique enregistrée.
Le registre et les artefacts doivent être accessibles depuis le conteneur.
Lancer `docker compose up --build`. Le port 8000 écoute sur la boucle locale.
Le modèle inclut son prétraitement et la signature ordonnée des 21 colonnes.
Le déploiement charge uniquement `models:/DiabetesRisk/<version>`.
Un changement de version requiert le redémarrage du service.

- `GET /health` répond 200 si le serveur répond. `GET /ready` répond 503
  tant que la configuration, la signature ou le chargement ne permettent
  pas de servir. Après un échec de chargement, corriger la cause et recréer le pod.
- `GET /model/info` et `POST /predict` exigent `X-API-Key` (401 si absente
  ou invalide). Les données sont à plat, sans cible, champ en plus ni valeur
  manquante. Un format invalide renvoie 422. Une inférence indisponible ou
  non binaire renvoie 503.
- Les indicateurs sont des entiers 0 ou 1. Les autres bornes inclusives
  sont 1–99 pour BMI (entier arrondi), 1–5 pour GenHlth, 0–30 pour MentHlth
  et PhysHlth, 1–13 pour Age (classe), 1–6 pour Education et 1–8 pour Income.
  Le service adapte le type numérique à la signature MLflow avant l'inférence.

Exemple synthétique depuis un second terminal avec la même clé exportée.

```bash
python - <<'PY'
import os, httpx
from k8s.smoke import SAMPLE
with httpx.Client(base_url="http://127.0.0.1:8000",
                  headers={"X-API-Key": os.environ["API_KEY"]}) as client:
    print(client.get("/model/info").raise_for_status().json())
    print(client.post("/predict", json=SAMPLE).raise_for_status().json())
PY
```

Une réponse possible est `{"prediction":0,"model_version":"17"}`.
Ne pas consigner les requêtes, les enregistrements ou les clés.

## Préparer un cluster de démonstration privé

Utiliser un Minikube Linux amd64 dédié, avec provisionnement de volumes,
un registre MLflow de confiance et un accès à GHCR. Vérifier le contexte
avant de créer les namespaces. Les deux environnements partagent le cluster.

```bash
minikube start
kubectl config current-context
kubectl apply -f k8s/namespaces.yaml
```

Provisionner en dehors de Git un Secret `diabetes-api-secrets` dans chaque
namespace. Utiliser un fichier par environnement, protégé et hors du dépôt,
contenant les variables `API_KEY`, `MLFLOW_TRACKING_URI` et éventuellement
`MLFLOW_TRACKING_TOKEN`, une par ligne au format `NOM=valeur`. Employer des
clés distinctes et le même registre que l'entraînement. Par exemple, avec
`SECRET_DIR` pointant vers ces fichiers et la création initiale des Secrets
autorisée sur le cluster de démonstration, exécuter

```bash
for ns in staging production; do
  kubectl -n "$ns" create secret generic diabetes-api-secrets \
    --from-env-file="${SECRET_DIR:?}/$ns.env"
done
```

Pour une image privée, configurer la lecture GHCR sur le compte de service
par défaut de chaque namespace. Garder le Service interne. Le compte de
livraison doit pouvoir gérer les ressources du lot dans ces deux namespaces,
lire les pods, suivre les rollouts et utiliser `pods/exec` pour les tests.
Ce droit est sensible. Le réserver au runner de confiance. La clé est lue
dans le pod, jamais recopiée dans les rapports. Le PVC est dédié au cache
temporaire, sans dépendance au modèle d'un déploiement précédent.

## Livraison et reprise

Suivre [la procédure commune](../docs/architecture.md) une fois les lots
intégrés et les accès configurés. Conserver le workflow distant désactivé
pour un cluster local. L'orchestrateur définit `GITHUB_SHA`, `RUN_KEY`,
`REPORT_DIR` et `IMAGE_REPO`. Utiliser un seul déploiement à la fois.

1. Après `model.json`, `ops/build.sh` publie sur GHCR avec Buildx et inscrit
   le digest du manifeste Linux amd64 dans `build.json`. Conserver les images
   validées et les versions MLflow pour permettre le retour arrière.
2. Après `security.json`, `ops/staging.sh` applique les ressources et attend
   le rollout. Le contrôleur compare le Deployment et le digest de l'image
   active, puis interroge le Service depuis le pod sur les quatre routes.
   `staging_ready` reste faux si ces contrôles échouent. Pour les répéter,
   lancer `bash ops/smoke.sh staging`.
3. Après le gate commun, `ops/production.sh` vérifie la paire active et écrit
   `previous.json` avant modification. Il reprend exclusivement la paire
   de `staging.json` et refait les contrôles. L'orchestrateur relance
   `bash ops/smoke.sh production` avant la promotion des alias.
4. En cas d'échec de déploiement, de smoke ou de promotion, l'orchestrateur
   appelle `bash ops/rollback.sh` avec les identifiants du même run.
   Le script refuse un autre run ou une paire concurrente, réapplique la
   paire sauvegardée et la vérifie. Au premier déploiement, il retire le
   Deployment défaillant sans supprimer le PVC ou les Secrets. En l'absence
   de sauvegarde vérifiée, il s'arrête sans modifier le cluster. Examiner
   `previous.json`, `rollback.json` et l'état des pods avant toute relance.

La stratégie Recreate et le volume ReadWriteOnce privilégient la simplicité
sur un nœud unique et impliquent une interruption. Le retour arrière couvre
l'image et le modèle, sans restaurer les Secrets ni les données du volume.
Un runtime qui ne fournit pas le digest du manifeste dans `imageID` bloque
la livraison. Les tests hors ligne ne vérifient ni ces particularités du
cluster, ni les autorisations, ni la compatibilité d'un vrai modèle entraîné.
