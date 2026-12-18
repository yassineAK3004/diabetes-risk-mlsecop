# Travailler a cinq

Chaque membre utilise son propre compte et son identite Git. Creer une issue
avant de choisir le numero de branche. Exemple avec l'issue 12 :

    git fetch origin
    git switch -c feature/12-data-validation origin/develop
    git add src/validation.py tests/test_validation.py
    git commit -m "feat(data): validate CDC indicators"
    git push -u origin HEAD

Ouvrir une PR vers develop avec Closes #12 et les resultats des tests.
Demander la revue d'un autre membre. Utiliser une fusion avec commit de merge.
Les branches feature et bugfix partent de develop.
release/X.Y.Z part de develop, hotfix/X.Y.Z de main. Fusionner ces branches
vers main, poser le tag vX.Y.Z puis reintegrer la branche dans develop.
Proteger main et develop sur GitHub avec CI requise et une approbation.

## Lots proposes et preuves a joindre aux PR

1. GitFlow et securite : montrer un controle CI bloque puis corrige.
2. Donnees : produire dvc.yaml, dvc.lock et verifier dvc repro sur UCI 891.
3. MLflow : comparer regression logistique et foret, enregistrer la version candidate.
4. API et deploiement : tester /predict et les probes sur Minikube avec Docker.
5. Monitoring et release : simuler une derive Evidently, tester le refus et le rollback.

Le relecteur peut documenter sa verification dans la PR. Reserver Co-authored-by
aux contributions communes effectives. Ne jamais partager de jetons.
