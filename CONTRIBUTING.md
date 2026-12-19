# Contribuer au projet

Utiliser son propre compte GitHub et son identité Git. Créer une issue avant de nommer la branche. Pour l’issue 12, par exemple, adapter les chemins aux fichiers modifiés.

    git fetch origin
    git switch -c feature/12-data-validation origin/develop
    git add src/data/validation.py tests/data/test_validation.py
    git commit -m "feat(data): validate CDC indicators"
    git push -u origin HEAD

Ouvrir une demande de fusion vers `develop` avec la mention `Closes #12` et les résultats des tests. Consulter les [responsables des composants](.github/CODEOWNERS) pour la revue.

## Branches et revues

- Créer les branches `feature/*` et `bugfix/*` depuis `develop`.
- Préparer `release/X.Y.Z` depuis `develop` et `hotfix/X.Y.Z` depuis `main`.
- Après validation et fusion dans `main`, étiqueter la version validée avec `vX.Y.Z` et reporter les changements dans `develop`.

La CI est obligatoire sur les deux branches. Une revue est requise sur `main` et facultative sur `develop`. Réserver `Co-authored-by` aux contributions communes effectives. Ne jamais partager de jetons.
