# GitFlow et livraison · yassineAK3004

Issue #1 · feature/0-bootstrap → develop

Maintenir scripts/, .github/workflows/, src/check_git.py et src/release_gate.py. Vérifier le contrat avec les quatre lots et conserver les preuves de CI. Après intégration, faire un essai sur Minikube et une PR release/X.Y.Z vers main.

## Méthode

Lire docs/contracts.md. Travailler dans les chemins indiqués, sans modifier les composants voisins. Écrire les tests avec des fixtures locales dans ton dossier. Utiliser Python 3.12 et des dépendances compatibles dans requirements/. Les tests de PR ne doivent dépendre ni d’un service externe, ni d’un secret, ni du travail des autres membres.

Tester, documenter les limites et joindre les résultats dans la PR. Commits conventionnels en anglais. Ne jamais changer l’identité Git d’un autre compte. Aucun push forcé, aucune fusion directe sur develop ou main.
