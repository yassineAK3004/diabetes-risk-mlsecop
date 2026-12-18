# Données et DVC · OurraiAsmae

Issue #2 · feature/2-data-pipeline → develop

Créer src/data/, tests/data/, requirements/data.txt, .dvc/, dvc.yaml, dvc.lock et ops/data.sh. Télécharger UCI 891, vérifier la cible et les 21 variables, les valeurs manquantes et le schéma. Séparer les données avant tout apprentissage. Produire les trois CSV, le hash et data.json. Versionner les métadonnées DVC sans les données. Prouver qu’un second dvc repro est reproductible et qu’une colonne absente bloque le pipeline. Fournir de petits jeux synthétiques pour tes tests.

## Méthode

Lire docs/contracts.md. Travailler dans les chemins indiqués, sans modifier les composants voisins. Écrire les tests avec des fixtures locales dans ton dossier. Utiliser Python 3.12 et des dépendances compatibles dans requirements/. Les tests de PR ne doivent dépendre ni d’un service externe, ni d’un secret, ni du travail des autres membres.

Tester, documenter les limites et joindre les résultats dans la PR. Commits conventionnels en anglais. Ne jamais changer l’identité Git d’un autre compte. Aucun push forcé, aucune fusion directe sur develop ou main.
