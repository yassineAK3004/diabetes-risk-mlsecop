# Travailler a cinq

Chaque membre utilise son propre compte et son identite Git. Creer une issue
avant de choisir le numero de branche. Exemple avec l'issue 12 :

    git fetch origin
    git switch -c feature/12-data-validation origin/develop
    git add src/data/validation.py tests/data/test_validation.py
    git commit -m "feat(data): validate CDC indicators"
    git push -u origin HEAD

Ouvrir une PR vers develop avec Closes #12 et les resultats des tests.
Proposer une revue si nécessaire. Utiliser une fusion avec commit de merge.
Les branches feature et bugfix partent de develop.
release/X.Y.Z part de develop, hotfix/X.Y.Z de main. Fusionner ces branches
vers main, poser le tag vX.Y.Z puis reintegrer la branche dans develop.
CI obligatoire sur les deux branches. Revue requise sur main, facultative sur develop.

## Lots et revues

Voir les [cinq propositions d'issues](docs/prompts.md) et [.github/CODEOWNERS](.github/CODEOWNERS).

Le relecteur peut documenter sa verification dans la PR. Reserver Co-authored-by
aux contributions communes effectives. Ne jamais partager de jetons.
