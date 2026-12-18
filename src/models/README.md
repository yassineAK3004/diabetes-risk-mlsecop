# Registre DiabetesRisk

Depuis la racine, avec Python 3.12, installer les dépendances et lancer les tests locaux.

```bash
python -m pip install -r requirements/model.txt pytest
python -m pytest -q tests/model
```

Les tests créent un registre MLflow SQLite temporaire et des données synthétiques.
Ils vérifient notamment que le test final reste opaque et que les alias sont
restaurés même si une écriture réussit côté serveur avant de signaler une erreur.

## Entraînement

Exporter MLFLOW_TRACKING_URI, GITHUB_SHA, RUN_KEY et REPORT_DIR. Après
validation des partitions DVC dans data/processed et création de data.json,
exécuter `bash ops/model.sh`. L'empreinte couvre les octets de train,
validation et test dans cet ordre. Seuls les deux premiers CSV sont analysés.
Chaque pipeline ajuste son scaler sur train et publie ses mesures sur validation.
Les 21 entrées de la signature sont numériques (double). Le client doit
présenter les colonnes dans l'ordre du contrat, sans cible.

Le rappel doit atteindre celui de production réévalué sur validation, ou celui
de la régression logistique au premier passage. La précision doit atteindre
celle de la régression logistique. Les modèles admissibles sont départagés
par rappel, précision, F1 puis ROC AUC. Un échec laisse les traces MLflow
pour diagnostic et ne produit aucun nouveau rapport de réussite. Le gagnant
est enregistré sous candidate. Utiliser la version de model.json pour charger
`models:/DiabetesRisk/<version>`.

## Promotion et limites

Réserver `bash ops/promote.sh` à scripts/release.sh après le smoke test
de production. L'orchestrateur garantit cet ordre, car le contrat ne fournit
aucune attestation autonome de ce test. La promotion revérifie les preuves
de livraison, la version candidate et la production de référence. Elle
sauvegarde l'ancienne production sous previous et dans promote.json
(null au premier déploiement). Pour un retour arrière, redéployer la
version et le digest sauvegardés par le lot de déploiement.

Les alias MLflow ne sont pas transactionnels. Sérialiser les livraisons.
En cas d'échec de compensation, interrompre les promotions et vérifier
manuellement les deux alias dans le registre. Le registre doit être de
confiance. Les résultats synthétiques ne mesurent aucune performance clinique.
