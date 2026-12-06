# Documentation développeur

Ces documents décrivent comment Sculpt Guides est construit. Ils sont écrits pour les
contributeurs et pour les agents : lisez celui qui correspond à votre tâche avant de modifier le code.

| Document                           | À lire pour                                                              |
| ---------------------------------- | ------------------------------------------------------------------------ |
| [architecture.md](architecture.md) | Comprendre les dossiers, le sens des dépendances et le chemin d'un guide |
| [guide-kinds.md](guide-kinds.md)   | Comprendre les types de guides (formes) et en ajouter un                 |

Autres documents du dépôt : [CONTRIBUTING.md](../CONTRIBUTING.md) (outillage, release),
[CLAUDE.md](../CLAUDE.md) (règles de travail pour les agents), [CHANGELOG.md](../CHANGELOG.md).

## Tenir la documentation à jour

- Un changement de structure (dossier, dépendance, contrat d'une classe de base) met à jour le document
  correspondant dans le même commit.
- Les documents expliquent le *pourquoi* et le contrat ; le détail du code reste dans les docstrings
  (par exemple `proportion_guide/kinds/base.py`). Ne pas recopier le code ici : il vieillit.
