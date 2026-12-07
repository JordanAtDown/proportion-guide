# Contribuer à Sculpt Guides

## Prérequis

- [uv](https://docs.astral.sh/uv/), `make`, `git`
- Python 3.11 ou plus récent (`python3`), pour le script de release
- Sous Linux, les bibliothèques système installées dans le workflow [CI](.github/workflows/ci.yml)

Aucun Blender installé n'est nécessaire pour tester et construire l'extension.

## Démarrer

```bash
uv sync      # Ruff et autocomplétion de bpy dans l'éditeur
make check   # lint, tests, build et anciennes versions
make hooks   # lance `make check` avant chaque commit
```

Le hook [pre-commit](.githooks/pre-commit) refuse le commit si `make check` échoue (une vingtaine
de secondes). Il vérifie les fichiers tels qu'ils sont sur le disque, y compris les changements non
ajoutés au commit. Pour s'en passer une fois : `git commit --no-verify`.

Les tests et le build utilisent Blender sous forme de module Python (`bpy`), téléchargé par uv au
premier lancement, en trois versions (350 à 430 Mo chacune) : 5.3 pour développer, 4.2 LTS, la
plus ancienne de l'extension, et 3.6 LTS, la plus ancienne de l'add-on classique. PyPI ne propose
plus cette dernière : elle vient de <https://download.blender.org/pypi/>.

## Commandes

| Commande                      | Effet                                          |
| ----------------------------- | ---------------------------------------------- |
| `make check`                  | `ci` puis `compat-legacy`                      |
| `make ci`                     | `lint`, `test`, `build`, `compat`, comme la CI |
| `make lint`                   | Vérification du code avec Ruff                 |
| `make format`                 | Corrections et formatage automatiques          |
| `make hooks`                  | Active le hook pre-commit dans ce clone        |
| `make test`                   | Tests                                          |
| `make build`                  | Génère les deux zips dans `dist/`              |
| `make compat`                 | Tests et zips sur Blender 4.2                  |
| `make compat-legacy`          | Tests et zip classique sur Blender 3.6         |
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

## Les deux zips

Blender ne connaît les extensions que depuis la 4.2. `make build` produit donc :

| Zip                              | Blender      | Diffusion                      |
| -------------------------------- | ------------ | ------------------------------ |
| `sculpt-guides-X.Y.Z.zip`        | 4.2 et plus  | GitHub et extensions.blender.org |
| `legacy-sculpt-guides-X.Y.Z.zip` | 3.6 à 4.1    | GitHub                         |

Le second est un add-on classique, construit par `tools/legacy_zip.py` à partir des mêmes sources :
il y ajoute le `bl_info`, qui n'a pas sa place dans les sources de l'extension. Le code doit donc
rester compatible avec Python 3.10 et l'API de Blender 3.6.

La CI ne teste pas la 3.6 : `download.blender.org` refuse les machines de GitHub. Seul
`make check`, lancé aussi par `make release`, le fait.

Le module `bpy` 4.2 plante à la fermeture de Python, après les tests : `make compat` les lance par
`tools/exit_early.py`, qui quitte avant, en gardant leur résultat.

## Organisation du dépôt

| Dossier              | Contenu                                 |
| -------------------- | --------------------------------------- |
| `proportion_guide/`  | Code de l'extension, seul contenu des zips |
| `docs/`              | Architecture et types de guides         |
| `tests/`             | Tests                                   |
| `tools/`             | Build, contrôle du paquet et release    |
| `marketplace/`       | Texte et images de la fiche Blender     |
| `.github/workflows/` | CI et release                           |

## Conventions

- Dans `proportion_guide/`, utiliser des imports relatifs : Blender charge l'extension installée
  sous un autre nom de paquet.
- README, journal des changements, code, commentaires et interface Blender en anglais ; ce guide
  et `docs/` en français.
- Le code est rangé en `core/` et `kinds/` (sans `bpy`, testés sans fenêtre) et `ui/` : voir
  [docs/architecture.md](docs/architecture.md). Pour ajouter un type de guide, suivre
  [docs/guide-kinds.md](docs/guide-kinds.md).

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
vérifications et crée la release GitHub avec les deux zips, la section du journal et les notes générées
par GitHub. Il envoie ensuite la version sur extensions.blender.org, si le dépôt a un jeton
(voir ci-dessous).

La publication est refusée si la section « Unreleased » est vide, si le tag existe déjà ou si la
version est antérieure à la version actuelle.

## Marketplace Blender (extensions.blender.org)

### Première publication, à la main

La fiche se crée sur le site, avec un compte Blender ID :

1. envoyer sur <https://extensions.blender.org/> le zip `sculpt-guides-*` de la dernière release
   GitHub ;
2. compléter la fiche avec le contenu de [`marketplace/`](marketplace/) : la description, l'icône,
   l'image de mise en avant, les captures et la vidéo ;
3. soumettre et attendre la validation des modérateurs.

Relire avant cela les [conditions d'utilisation](https://extensions.blender.org/terms-of-service/).

### Versions suivantes, automatiques

Une fois l'extension validée, créer un jeton d'API depuis son compte sur extensions.blender.org,
puis l'enregistrer comme secret du dépôt (la commande le demande sans l'afficher) :

```bash
gh secret set BLENDER_EXTENSIONS_TOKEN
```

Chaque `make release` envoie alors aussi la version sur la marketplace, avec la section du journal
comme notes. Sans ce secret, cette étape ne fait rien. Voir la
[documentation CI/CD](https://developer.blender.org/docs/features/extensions/ci_cd/) de Blender.

## En cas d'échec du workflow

- Incident passager : relancer le workflow depuis l'onglet *Actions*.
- Erreur dans le code : corriger et publier la version suivante, sans déplacer le tag.
