# Architecture

## Idée directrice

Un guide stocké dans la scène n'est que de la **donnée** (`ProportionGuideGuide`, un `PropertyGroup`).
Tout ce qu'un guide sait faire (se placer autour d'un objet, se dessiner, se déplacer à la souris,
nommer ses lignes) est demandé à son **type**, un objet Python sans état, trouvé avec
`kinds.of(guide)`. Le reste de l'extension ne teste jamais « de quel type est ce guide » : il lit des
capacités (`kind.uses_bar`, `kind.uses_views`, …) et appelle des méthodes. Voir [guide-kinds.md](guide-kinds.md).

## Dossiers

```
proportion_guide/
├── __init__.py          enregistre les modules, dans l'ordre
├── properties.py        les données stockées dans la scène (bpy)
├── operators.py         ajouter, supprimer, ordonner, tourner les guides (bpy)
├── placement.py         placer autour d'un objet et le suivre (bpy)
├── core/                outils sans bpy partagés par tous les types
│   ├── geometry.py      les six vues, plans, intersection rayon/plan, suivi d'une boîte
│   ├── view.py          quelle vue d'un guide plat montre une vue 3D ; `Sight`
│   ├── screen.py        formes en pixels de la région (traits, flèches)
│   └── pictograms.py    icônes des boutons, en polygones
├── kinds/               les types de guides, sans bpy
│   ├── base.py          classes abstraites, valeurs échangées, registre
│   ├── lines.py         guides en lignes : ligne, moitié, tiers, personnalisé
│   ├── rounds.py        le cercle (2D) et ce que partagent les types ronds (médianes, côtés, contour)
│   ├── spheres.py       la sphère (volume) : étirable en ellipsoïde, médianes et côtés
│   ├── sizes.py         trois tailles et leurs poignées, partagées par la sphère et le cube
│   ├── crosses.py       la croix (2D) : deux lignes qui se croisent
│   ├── cubes.py         le cube (volume) : une boîte alignée sur les axes
│   └── tilts.py         la ligne inclinée (2D) : une ligne et son angle
└── ui/                  affichage et interaction dans la vue 3D (bpy)
    ├── draw.py          le seul dessinateur, appelé par `SpaceView3D`
    ├── handles.py       poignées à glisser, opérateur de glisser
    ├── paint.py         appels GPU, shaders intégrés de Blender
    ├── compat.py        ce qui diffère d'une version de Blender à l'autre
    └── panel.py         l'onglet de la barre latérale
```

### Sens des dépendances

```
ui  ──►  kinds  ──►  core
 │         ▲           ▲
 └─► properties, placement, operators ─┘
```

- `core/` et `kinds/` n'importent **jamais** `bpy` : tout ce qui est géométrique y vit et est testé
  sans Blender (`tests/` les charge dans un `bpy` fourni, mais n'a pas besoin d'une fenêtre).
- `kinds/` ne connaît ni `properties` ni `ui`. Un type lit les champs d'un guide par leur nom
  (`guide.center`, `guide.start`…) : un `SimpleNamespace` suffit dans les tests.
- `ui/` ne connaît aucun type précis : uniquement l'interface `GuideKind`.
- `kinds/__init__.py` importe `lines`, `rounds`, `spheres`, `crosses`, `cubes` puis `tilts` : cet ordre est celui de l'enum `kind`
  (les imports sont séparés par `# isort: skip` pour que l'outil de tri ne les réordonne pas).

## Le chemin d'un guide

1. **Ajout** : `operators.guide_add` crée un `ProportionGuideGuide`, règle les valeurs communes
   (couleur, nom, verrou) puis `placement.frame` appelle `kind.frame(guide, guides, boîte)`, qui écrit
   les champs propres au type.
2. **Affichage** : `ui/draw.py` parcourt les guides (le premier de la liste est dessiné en dernier).
   Pour chacun : `kinds.sight_of_region(guide, region_3d)` dit ce que cette vue en voit (ou rien), puis
   `kind.drawing(guide, sight)` renvoie un `Drawing` en coordonnées monde ; `draw.py` le projette en pixels
   et le peint. Les poignées sont peintes après les traits. La poignée survolée ou glissée
   (`handles.stressed_handle`) met en évidence les traits qu'elle change (`kind.lines_of`) et, pendant
   le glissé, estompe les autres.
3. **Poignées** : `ui/handles.py` demande `kind.handles` (clés → points monde), place un gizmo par clé,
   et le glisser appelle `kind.snapshot`, `kind.drag_plane`, `kind.drag`, `kind.restore`. Il ajoute
   lui-même, pour tous les types, le grip `RECENTER` (opérateur `guide_center` → `kind.recenter`).
4. **Suivi de l'objet cible** : `placement.follow_targets` (handler du depsgraph) appelle `kind.follow`
   quand l'objet bouge ; changer seulement sa forme (sculpter) ne déplace rien.
5. **Panneau** : `ui/panel.py` construit les boutons d'ajout depuis `kinds.by_dimension()` et affiche
   les sections selon les capacités du type.

## Versions de Blender

Les mêmes sources servent de Blender 3.6 à la dernière version, en deux paquets : l'extension (4.2
et plus, décrite par `blender_manifest.toml`) et l'add-on classique (3.6 à 4.1, décrit par le
`bl_info` qu'ajoute `tools/legacy_zip.py`).

- Python 3.10 au plus : c'est celui de Blender 3.6.
- Aucun module ne teste la version : ce qui diffère passe par `ui/compat.py`. La classe abstraite
  `Blender` liste ce que l'extension demande ; une classe par génération (`Blender36`, `Blender41`…)
  y répond, hérite de la précédente et ne redéfinit que ce qui a changé. `compat.blender` est
  l'implémentation du Blender en cours.
- Une nouvelle différence s'ajoute comme méthode de `Blender` ; une nouvelle génération comme classe,
  en tête de `GENERATIONS`. `tests/test_compat.py` vérifie toutes les générations, quel que soit le
  Blender qui lance les tests.

## Données et compatibilité des fichiers

- `kind` est une `EnumProperty` dont les items viennent du registre. Blender stocke l'enum **par
  position** : on ajoute des types à la fin de `kinds/__init__.py`, on n'insère ni ne réordonne jamais.
- Les propriétés ajoutées ont un défaut que les guides des anciens fichiers peuvent prendre sans
  changer d'aspect. Ce qui doit différer pour un guide neuf est écrit par `operators.guide_add`.
- `properties.upgrade` migre les anciens fichiers ; il est idempotent (détecte avec `is_property_set`).
- L'identifiant `proportion_guide` (paquet, `bl_idname`, `scene.proportion_guide`) ne change pas.
- Les guides ne sont jamais des objets de la scène et ne sont pas sélectionnables ; les lignes calculées
  ne sont jamais stockées.

## Tests

- `tests/test_kinds.py` : le registre (ordre, icônes, capacités, un type factice ajouté sans rien toucher d'autre).
- `tests/test_geometry.py`, `test_view.py`, `test_screen.py`, `test_pictograms.py` : `core/` et `lines`.
- `tests/test_rounds.py` : cercle et lignes intérieures, croix, médianes et côtés, recentrage.
- `tests/test_cubes.py` : le cube (arêtes, médianes, poignées, glisser, placement).
- `tests/test_spheres.py` : la sphère étirable (contour exact en ortho et en perspective, coupes, noms, côtés, poignées, redevenir ronde).
- `tests/test_tilts.py` : la ligne inclinée (angle à l'écran, texte, poignée, glisser, placement).
- `tests/test_properties.py` : opérateurs, suivi d'objet, sauvegarde et rechargement d'un `.blend`.
- Le dessin, les poignées et le panneau ne sont pas couverts : on les vérifie dans un Blender lancé
  avec des préférences temporaires (voir CLAUDE.md).
