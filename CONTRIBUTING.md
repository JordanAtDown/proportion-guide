# Contribuer à Proportion Guide

## Prérequis

- [uv](https://docs.astral.sh/uv/), `make`, `git`
- Python 3.11 ou plus récent (`python3`), pour le script de release
- Sous Linux, les bibliothèques système installées dans le workflow [CI](.github/workflows/ci.yml)

Aucun Blender installé n'est nécessaire pour tester et construire l'extension.

## Démarrer

```bash
uv sync      # Ruff et autocomplétion de bpy dans l'éditeur
make check   # lint, tests et build
```

Les tests et le build utilisent Blender sous forme de module Python (`bpy`), téléchargé par uv au
premier lancement (environ 430 Mo).

## Commandes

| Commande                      | Effet                                          |
| ----------------------------- | ---------------------------------------------- |
| `make check`                  | `lint`, `test` et `build`, comme la CI         |
| `make lint`                   | Vérification du code avec Ruff                 |
| `make format`                 | Corrections et formatage automatiques          |
| `make test`                   | Tests                                          |
| `make build`                  | Valide, génère le zip dans `dist/` et le teste |
| `make install`                | Installe et active le zip dans votre Blender   |
| `make notes`                  | Affiche les nouveautés de la prochaine release |
| `make release VERSION=X.Y.Z`  | Publie une release GitHub                      |
| `make clean`                  | Supprime les fichiers générés                  |

Lancer un seul test, en filtrant sur son nom :

```bash
uv run --isolated --no-project --python 3.13 --with bpy==5.3.0 python -B -m unittest discover -s tests -k test_refusals -v
```

## Essayer dans Blender

`make install` modifie les préférences de votre Blender. La commande cherche `blender` dans le
`PATH` ; sinon, indiquer son chemin dans un fichier `local.mk`, ignoré par git :

```make
BLENDER := /chemin/vers/blender
```

Sous WSL, un `blender.exe` Windows convient : les chemins sont convertis automatiquement.

## Organisation du dépôt

| Dossier              | Contenu                                 |
| -------------------- | --------------------------------------- |
| `proportion_guide/`  | Code de l'extension, seul contenu du zip |
| `tests/`             | Tests                                   |
| `tools/`             | Build, contrôle du paquet et release    |
| `.github/workflows/` | CI et release                           |

## Conventions

- Dans `proportion_guide/`, utiliser des imports relatifs : Blender charge l'extension installée
  sous un autre nom de paquet.
- README, journal des changements, code, commentaires et interface Blender en anglais ; ce guide
  en français.

## Noter les changements

Tout changement visible par les utilisateurs ajoute une ligne dans [CHANGELOG.md](CHANGELOG.md),
sous « Unreleased », en anglais, dans le même commit :

```markdown
## [Unreleased]

### Added

- Description of the change, from the user's point of view.
```

Rubriques : `Added`, `Changed`, `Fixed`, `Removed`.

## Publier une version

Les versions suivent le format `X.Y.Z` : `X` pour une rupture de compatibilité, `Y` pour une
nouveauté, `Z` pour une correction.

Depuis `main`, à jour et sans modification en attente :

```bash
make notes                   # relire le texte de la release
make release VERSION=X.Y.Z
```

`make release` :

1. lance `make check` ;
2. écrit la version dans `proportion_guide/blender_manifest.toml` ;
3. classe la section « Unreleased » sous ce numéro, avec la date, et en ouvre une nouvelle ;
4. crée un commit et le tag `vX.Y.Z`, puis les pousse.

Le tag déclenche le workflow [Release](.github/workflows/release.yml), qui refait les
vérifications et crée la release GitHub avec le zip, la section du journal et les notes générées
par GitHub.

La publication est refusée si la section « Unreleased » est vide, si le tag existe déjà ou si la
version est antérieure à la version actuelle.

### En cas d'échec du workflow

- Incident passager : relancer le workflow depuis l'onglet *Actions*.
- Erreur dans le code : corriger et publier la version suivante, sans déplacer le tag.
