---
paths:
  - "proportion_guide/kinds/**"
  - "proportion_guide/ui/**"
  - "proportion_guide/properties.py"
  - "proportion_guide/placement.py"
  - "proportion_guide/operators.py"
  - "tests/test_kinds.py"
  - "tests/test_rounds.py"
  - "tests/test_cubes.py"
  - "tests/test_tilts.py"
  - "tests/test_spheres.py"
---

# Types de guides

Avant de modifier ces fichiers, lire `docs/guide-kinds.md` (contrat, types existants, comment en ajouter
un) et `docs/architecture.md` (dossiers, sens des dépendances).

- Ne jamais comparer `guide.kind` à une chaîne hors de `proportion_guide/kinds/` : lire une capacité de
  `kinds.of(guide)` (`uses_bar`, `uses_views`, …) ou appeler une de ses méthodes. Une capacité nouvelle
  s'ajoute à `GuideKind`, faux par défaut.
- `core/` et `kinds/` n'importent pas `bpy` ; `kinds/` n'importe ni `properties` ni `ui`.
- L'ordre des imports de `kinds/__init__.py` est l'ordre de l'enum `kind` stocké dans les fichiers :
  ajouter à la fin, ne jamais réordonner ni changer un `id`.
- Un type ajouté ou changé met à jour `docs/guide-kinds.md`, `tests/test_kinds.py` et le pictogramme
  `kind.<ID>` dans le même commit.
