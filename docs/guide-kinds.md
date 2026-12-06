# Les types de guides

Un **type de guide** (`GuideKind`) est un objet sans état, enregistré une fois, qui sait tout faire
pour les guides qui lui appartiennent. Ce document décrit le contrat, les types existants et comment
en ajouter un. Le code de référence est `proportion_guide/kinds/base.py` ; ses docstrings font foi.

## Patterns utilisés

| Pattern                 | Où                                                                                          |
| ----------------------- | ------------------------------------------------------------------------------------------- |
| Stratégie / polymorphisme | Chaque type implémente la même interface ; `draw`, `handles`, `placement`, `operators` et `panel` l'appellent sans connaître le type. |
| Registre                | `@register` ajoute une instance à un dictionnaire ordonné ; `get`, `of`, `all_kinds`, `by_dimension` l'interrogent. |
| Méthode gabarit         | Les familles (`FlatKind`, `VolumeKind`, `LineKind`, `CenteredMixin`, `PlaneMixin`) fournissent le commun ; un type ne déclare que sa différence. |
| Objets-valeurs          | `Sight`, `Drawing`, `Segment`, `Curve`, `Text` : seul langage entre un type et `draw.py`.    |
| Capacités               | Attributs booléens (`uses_views`, …) lus par l'interface ; aucun `if kind == "…"` ailleurs.  |

## Hiérarchie

```
GuideKind (ABC)
├── FlatKind (ABC)           2D : posé dans un plan face à l'une des six vues
│   ├── LineKind             lignes et divisions entre deux bornes            kinds/lines.py
│   │   ├── SingleLine       LINE    0 partie
│   │   ├── Half             HALF    2 parties
│   │   ├── Thirds           THIRDS  3 parties
│   │   └── Custom           PARTS   `guide.parts` parties (2 à 6)
│   ├── Circle               CIRCLE  cercle, anneaux, lignes à l'intérieur  kinds/rounds.py
│   ├── Cross                CROSS   deux lignes qui se croisent          kinds/crosses.py
│   └── Tilt                 TILT    une ligne inclinée, avec un angle     kinds/tilts.py
└── VolumeKind (ABC)         volume : identique de partout
    ├── Sphere               SPHERE         sphère étirable, médianes, côtés  kinds/spheres.py
    └── Cube                 CUBE           boîte, arêtes, médianes      kinds/cubes.py
```

Mixins : `CenteredMixin` (centre + taille : `frame`, `recenter`, `follow`, `snapshot`/`restore` ; la taille
passe par les crochets `_fit` et `_scale`) pour le cercle, la croix, la ligne inclinée, la sphère et le cube ;
`ThreeSizesMixin` (`kinds/sizes.py` ; `guide.half_size` : une demi-largeur, profondeur et hauteur, avec leurs
poignées et leur glisser, qui redéfinit `_fit`, `_scale`, `snapshot`/`restore`) pour la sphère et le cube ;
`MedianMixin` (médianes : `slice_count`, noms et intitulés) pour la sphère et le cube ;
`SidesMixin` (côtés coupés par deux plans : `has_side_cut`, `side_curves`) pour la sphère ; `PlaneMixin` (posé dans le plan d'une vue : profondeur, `_point`, glisser dans le plan)
pour le cercle et la croix.

- **Dimension** (`Dimension.FLAT` « 2D » ou `VOLUME` « Volume ») : sert à titrer les blocs de boutons d'ajout.
- **Famille** (`family`) : deux types de même famille stockent leurs guides de la même façon et peuvent se
  convertir l'un en l'autre (la rangée *Type* du guide actif ne propose que `siblings()`). Le panneau
  affiche une rangée de boutons d'ajout par famille (`kinds.rows(dimension)`). Les familles sont :
  `lines`, `circle`, `cross`, `tilt`, `sphere`, `cube`. Les types seuls dans leur famille (cercle, croix, ligne inclinée ; sphère, cube) se partagent
  une rangée (`kinds.rows`).

## Le contrat

### Identité (attributs de classe)

`id` (clé stockée dans les fichiers, ne change jamais), `label`, `description`, `family`, `dimension`
(fixée par `FlatKind` ou `VolumeKind`).

### Capacités (booléens, faux par défaut)

| Capacité         | Effet dans l'interface                                          | Vrai pour                  |
| ---------------- | --------------------------------------------------------------- | -------------------------- |
| `uses_views`     | sections *Shown In* et *View* (Free/Fixed, angle, distance)     | `FlatKind`                 |
| `uses_direction` | rangée *Direction* ; opérateur `guide_direction`                | `LineKind`                 |
| `uses_bar`       | rangée *Bar* ; opérateur `guide_bar` ; poignées de barre        | `LineKind` sauf `LINE`     |
| `uses_parts`     | champ *Parts* sous la rangée *Type*                             | `Custom`                   |
| `uses_median`    | bloc *Median* (None, Half, Thirds, Custom) et noms des médianes | `Sphere`, `Cube`            |
| `uses_rings`     | champ *Rings*                                                   | `Circle`                   |
| `uses_inner`     | bloc *Inside* (None, Half, Thirds, Cross)                       | `Circle`                   |
| `uses_angle`     | champ *Angle*                                                   | `Tilt`                     |
| `uses_shape`     | bloc *Shape* (Sphere, Ellipsoid)                                 | `Sphere`                   |
| `uses_sides`     | bloc *Sides* (None, Loomis) et curseur *Cut* (`has_side_cut`)    | `Sphere`                   |

`axis_handles` (ensemble de clés) liste les poignées que l'on peut aussi glisser sur un axe du monde :
`VolumeKind` y met `CENTER`, un volume n'ayant pas de plan à lui où se déplacer, et `Cross` et `Tilt` aussi (voir
*Glisser sur un axe*).

Autres informations déclaratives : `handle_help` (clé de poignée → infobulle), `vertical_handles` (poignées
dont les flèches sont verticales ; `vertical_grips(guide, sight)` les donne selon la vue, pour un type dont
les flèches tournent avec elle), `recenter_anchor` (poignée à côté de laquelle se place le grip de
recentrage : `CENTER`, ou `START` pour les lignes), `names_title` (titre du bloc de noms),
`default_name(axis_label)`, `has_fractions(guide)`, `has_parts_field(guide)` (le champ du nombre de parties
est-il demandé pour ce guide : faux, sauf `Custom` et une sphère à médianes *Custom*).

### Méthodes abstraites à écrire

| Méthode                                    | Rôle                                                              |
| ------------------------------------------ | ----------------------------------------------------------------- |
| `sight(guide, direction, eye)`             | Ce que voit un spectateur, ou `None` (fourni par `FlatKind`/`VolumeKind`) |
| `frame(guide, guides, box)`                | Placer le guide autour d'une boîte monde                          |
| `recenter(guide, box)`                     | Centrer le guide sur une boîte monde en gardant sa taille         |
| `follow(guide, before, after)`             | Suivre l'objet quand sa boîte passe de `before` à `after`         |
| `drawing(guide, sight)`                    | Renvoyer le `Drawing` en coordonnées monde                        |
| `label_fields(guide)` / `label_titles(guide)` | Champs de noms et leurs intitulés                              |
| `handles(guide, sight)`                    | Clé → point monde de chaque poignée                               |
| `snapshot` / `restore`                     | Tout ce qu'un glisser change, pour le mesurer et l'annuler        |
| `drag_plane(guide, sight, anchor)`         | Plan dans lequel glisse une poignée : (point, normale)            |
| `drag(guide, sight, handle, saved, moved)` | Appliquer le glisser de `moved` (vecteur monde) depuis `saved`    |
| `lines_of(handle)`                         | Étiquettes des traits que cette poignée change (fourni : `handle_lines`) |

**Traits mis en évidence** : quand une poignée est survolée ou glissée, `draw.py` met en évidence les traits
qu'elle change (cœur blanc dans un halo de la couleur du guide) et, pendant le glissé, estompe les autres du
guide actif. C'est le type qui sait lesquels : `handle_lines` (clé de poignée → ensemble d'étiquettes) ne
liste que les poignées qui ne changent pas tout ; les autres valent `ALL`. Chaque trait du `Drawing` reçoit son
étiquette. Exemples : la croix (`RADIUS` → `across`, `TOP` → `up`), le cube (`WIDTH` → `x`, `HEIGHT` → `z` et
`cut`), la sphère (`WIDTH` et `DEPTH` → `ring` et `outline`, `HEIGHT` → tout sauf `ring`).

**Traits d'une autre couleur** : `accent_colors` (étiquette → champ du guide qui porte la couleur) liste les
traits que `draw.py` peint dans une couleur à eux plutôt que celle du guide, sans que `draw.py` connaisse le
type : la sphère y met ses coupes de côtés (`side` → `side_color`).

Méthodes facultatives : `main_segment` (deux points monde dans le sens du guide, pour orienter les grips)
et `bar_segment` (la barre, pour le bouton d'inversion).

### Glisser sur un axe

Pendant le glisser d'une poignée de `axis_handles`, comme dans Blender, la touche `X`, `Y` ou `Z` tient le
déplacement sur cet axe du monde ; la même touche le libère, une autre touche change d'axe. L'en-tête de la
zone dit où l'on en est. C'est `ui/handles.py` (`handle_drag`) qui le gère : il lit la position de la souris
sur la droite de l'axe passant par la poignée (`geometry.along_line`, le point de la droite le plus proche du
rayon de la souris, mesuré depuis le point saisi) et passe à `kind.drag` le vecteur `moved` ainsi contraint.
Un type n'a donc rien à écrire : il lui suffit de déclarer la poignée dans `axis_handles`. Quand l'axe est dans
la ligne de visée, il n'y a rien à lire et la poignée ne bouge pas ; pour un guide plat comme la croix, qui
ne se déplace que dans son plan, l'axe perpendiculaire à la vue ne fait de même rien.

### Palier et glisser fin

Une poignée de `snapped_handles` (clé → taille du palier, telle qu'on la dit : `{"TILT": "5°"}`) avance par
paliers, sauf si Maj est tenue : `handle_drag` appelle `kind.drag` (qui suit la souris au plus fin), puis
`kind.snap(guide, handle)` qui arrondit au palier. Maj (appuyée ou relâchée en cours de glisser) remet la
poignée là où la souris est, avec ou sans palier ; l'en-tête de la zone dit où l'on en est. Seule la
poignée `TILT` de la ligne inclinée en a, avec `ANGLE_STEP` : 5°, et seul l'angle est arrondi, pas la longueur.

### Valeurs échangées

- **`Sight(side, direction, eye)`** : `side` est la vue plate (`FRONT`… `BOTTOM`), `None` pour un volume ;
  `direction` va de la scène au spectateur ; `eye` est sa position, `None` en orthographique.
- **`Drawing(segments, curves, texts)`**, tout en coordonnées monde, projeté par `draw.py` :
  - `Segment(start, end, before, after, tag)` : trait droit ; `before`/`after` l'allongent à l'écran d'une
    demi-largeur pour qu'il rejoigne un autre trait sur le même pixel (lignes et barre).
  - `Curve(points, closed, tag)` : polyligne, peinte en traits lissés.
  - `tag` nomme ce qu'est le trait (`line`, `bar`, `across`, `up`, `x`/`y`/`z`, `cut`, `outline`, `meridian`,
    `ring`, `side`…) ; `Drawing.stressed(tags)` sépare les traits qui portent l'une des étiquettes (tous pour
    `ALL`) des autres.
  - `Text(text, is_name, anchor, other, by_screen)` : écrit au-delà de `anchor`, en s'éloignant de `other` ;
    avec `by_screen`, c'est l'écran qui choisit le point le plus à droite ou le plus haut.

## Les types existants

### Lignes (`kinds/lines.py`)

Un guide coupe l'intervalle entre deux bornes (`start`, `end`) en parties égales et trace une ligne à
chaque coupe. Une barre peut les joindre par une extrémité. Les bornes et les extrémités (`extent_min`,
`extent_max`) sont stockées selon la hauteur ou la largeur et prennent la même place proportionnelle
dans la profondeur du modèle. Les fonctions du module (`guide_lines`, `bounds`, `reach`, `segment`,
`drag`, …) sont pures et testées ; `LineKind` les expose via l'interface. Poignées : `START`, `END`, `MIN`,
`MAX`, `BAR`.

### Cercle (`kinds/rounds.py`)

Centre (`guide.center`) et rayon (`guide.radius`) en coordonnées monde, `rings` anneaux concentriques
(1 = juste le contour). Posé dans le plan face à chaque vue où il est affiché, à la profondeur du centre,
ou devant le modèle (mode Free) : le même disque apparaît donc dans toutes les vues. Le réglage `guide.inner` (*Inside* : `NONE`, `HALF`, `THIRDS`, `CROSS`) ajoute des lignes à l'intérieur,
**horizontales à l'écran** dans toutes les vues : `INNER_CHORDS` donne leur position en fraction du rayon
depuis le centre (Half : `0`, Thirds : `±1/3`, donc trois bandes de même hauteur) et la corde est limitée
au cercle ; Cross ajoute le diamètre vertical. Poignées : `CENTER` (déplacer dans le plan) et `RADIUS`
(à droite du centre à l'écran) : agrandir le rayon agrandit aussi les lignes.

### Croix (`kinds/crosses.py`)

Deux lignes qui se croisent au centre, dans le plan de la vue comme le cercle : une horizontale à l'écran
(`guide.radius`, de part et d'autre du centre) et une verticale (`guide.radius_up`). Poignées : `CENTER`,
`RADIUS` (bout de la ligne horizontale) et `TOP` (bout de la verticale, flèches verticales).

### Sphère (`kinds/spheres.py`)

Une sphère que l'on peut étirer en ellipsoïde : un seul type pour les deux. Données : `guide.center` et
`guide.half_size` (trois demi-tailles, comme le cube), vue de partout, quelle que soit la projection. À
l'ajout elle est **ronde** et en forme *Sphere* (`_fit` : la plus grande dimension de l'objet, avec la marge),
quelles que soient les proportions de l'objet ; on la passe en *Ellipsoid* pour l'étirer. Le réglage `guide.median` (`NONE`, `HALF`,
`THIRDS`, `CUSTOM`) la coupe en tranches horizontales de même hauteur : 0, 2, 3 ou `guide.parts` tranches
(`slice_count`). `drawing` renvoie le **contour**, un **méridien**, puis soit l'**équateur** (sans médiane),
soit les **coupes** :

- Le contour est exact (`outline`) : l'ellipsoïde est une sphère unité étirée par ses demi-axes ; la direction
  de visée et l'œil sont ramenés dans l'espace de cette sphère, où `silhouette` donne un cercle (en
  orthographique un grand cercle perpendiculaire à la vue ; en perspective, avec `d` la distance de l'œil au
  centre, un cercle de rayon `r·√(1−r²/d²)` avancé de `r²/d` vers l'œil), que l'on étire de nouveau. Le contour
  touche l'ellipsoïde et la ligne de visée y est tangente (c'est testé). Depuis l'intérieur : pas de contour,
  ni de nom de guide.
- Le méridien choisi est celui dont le plan, celui de `Z` et de l'axe horizontal le moins aligné avec la
  vue, s'ouvre le plus vers le spectateur.
- La coupe `i` sur `n` est l'ellipse à la hauteur `c·(2i/n − 1)`, de demi-axes `a·√(1−t²)` et `b·√(1−t²)`
  avec `t = 2i/n − 1`.
- **Noms** : chaque médiane a son champ (`label_first`…`label_fifth`, comme les lignes intérieures d'un guide
  à lignes) et s'écrit au point de sa coupe le plus à droite à l'écran, `(a'²·rx, b'²·ry)/hypot(a'·rx,
  b'·ry)` avec `(rx, ry)` la droite de l'écran à plat ; le nom de la sphère (`label_start`) s'écrit au point
  le plus haut du contour. Dans le panneau *Texts* ils sont listés du haut vers le bas, le nom de la sphère
  en dernier, avec pour intitulés *Median* (2 tranches) ou `1/n`, `2/n`…
- **Côtés (Loomis)** : le réglage `guide.sides` (`NONE`, `LOOMIS`, via `SidesMixin`) coupe les côtés par deux
  plans verticaux perpendiculaires à X, à `guide.side_cut` fois le demi-axe du centre (de 0,2 à 0,95, 0,75 par
  défaut : une valeur de départ, pas une mesure). `side_cuts(center, half, fraction)` renvoie leurs deux
  sections, des ellipses de demi-axes `half[1,2]·√(1−fraction²)` : de face elles font deux verticales, de
  côté deux disques. Elles s'ajoutent aux courbes, avec ou sans médianes. Elles ont leur propre couleur,
  `guide.side_color` (champ *Color* sous *Cut*, choisie à l'ajout dans la palette, la plus éloignée de celle du
  guide), pour ne pas les confondre avec les médianes : voir `accent_colors`.
- **Forme** : le réglage `guide.shape` (`SHAPES` : `SPHERE`, `ELLIPSOID`, capacité `uses_shape`) choisit les
  poignées. En *Sphere* il n'y a que `CENTER` et `SIZE` ; en *Ellipsoid*, `CENTER`, `WIDTH`, `DEPTH`, `HEIGHT`
  et `SIZE` (`ThreeSizesMixin`, comme le cube). `SIZE` redimensionne tout le volume (voir *Cube*) : son
  point (`size_anchor`) est celui du contour le plus haut et à droite à l'écran (rien depuis l'intérieur).
  `_scale` garde la sphère ronde quand son objet est redimensionné. Choisir *Sphere* appelle `make_round`
  (`properties._shape_changed`) : les trois tailles deviennent leur moyenne. `drag_plane` est le plan
  perpendiculaire à la vue.

### Ligne inclinée (`kinds/tilts.py`)

Une seule ligne, dans le plan de la vue comme le cercle et la croix, autour de son centre
(`guide.center`) : demi-longueur `guide.radius` et angle `guide.angle` (de −180° à 180°, compté **à l'écran**
depuis l'horizontale, dans le sens inverse des aiguilles d'une montre, dans toutes les vues). Le texte écrit
au bout droit (ou haut) est le nom suivi de l'angle replié dans ]−90°, 90°] (`angle_text`) : une ligne n'a pas
de sens, mais la poignée, elle, n'est pas repliée, pour qu'elle suive la souris.

- **Poignées** : `CENTER` (glisser dans le plan, ou sur un axe avec `X`/`Y`/`Z`) et `TILT`, au bout `+` : son angle
  va par paliers de 5° et, avec Maj, au plus fin (voir *Palier et glisser fin*). Glisser
  `TILT` lit la position de la souris en composantes d'écran (`screen_axes`) : `angle = atan2(haut, droite)` et
  `radius` = la distance au centre. Sur le centre, l'angle précédent est gardé. Ses flèches sont verticales
  quand la ligne est plus proche de la verticale que de l'horizontale (`vertical_grips`).
- `snapshot` / `restore` incluent l'angle ; `frame` et `follow` ne le touchent pas.

### Cube (`kinds/cubes.py`)

Une boîte dont les faces sont parallèles aux axes du monde (pas de rotation), vue de partout comme la
sphère. Données : `guide.center` et `guide.half_size`, les demi-largeur, demi-profondeur et demi-hauteur :
le guide peut donc être un cube comme une boîte. `drawing` renvoie les **douze arêtes** (`corners`, `edges`)
et, avec le réglage `guide.median` (mêmes valeurs que la sphère, via `MedianMixin`), les **coupes** : le
rectangle de la boîte à la hauteur `h·(2i/n − 1)`. Un nom de médiane s'écrit au-delà du côté droit de sa
coupe, vu du spectateur (`farthest` : le point le plus à droite, ou le milieu de l'arête si deux sont à
égalité) ; le nom du cube s'écrit au-dessus de son sommet.

- **Poignées** : `CENTER`, puis `WIDTH` (X), `DEPTH` (Y) et `HEIGHT` (Z), au centre de la face `+` de
  chaque dimension. Celle d'une dimension presque dans l'axe de visée (`ALONG_SIGHT`) n'est pas montrée :
  elle serait sur le centre. Leurs flèches suivent l'écran (`vertical_grips`) : par exemple la profondeur
  monte à l'écran vue de dessus.
- `SIZE` redimensionne toute la boîte : elle est au sommet le plus haut et à droite à l'écran (`size_anchor`,
  `diagonal`), avec un pictogramme à part (deux flèches en diagonale) pour ne pas la prendre pour un réglage
  d'une dimension. Les trois demi-tailles sont multipliées par le même facteur, le rapport entre la distance
  de la souris au centre, à plat dans le plan de la vue, et celle de la poignée (`ThreeSizesMixin._resize`).
- Glisser une poignée de dimension ne change que celle-ci (`moved` projeté sur son axe) ; `drag_plane` est le
  plan perpendiculaire à la vue.
- `frame` donne à chaque dimension la marge du modèle ; `follow` met chacune à l'échelle de la dimension
  correspondante de l'objet, sauf si celle-ci devient plate.

### Recentrer (tous les types)

Chaque guide a un grip `RECENTER` dans la vue (cliqué, comme le grip qui inverse la barre) qui lance
l'opérateur `proportion_guide.guide_center` : `kind.recenter(guide, boîte)` avec la boîte du modèle autour
duquel le guide a été placé (`box_min`/`box_max`, suivie avec l'objet cible). Les lignes se centrent sur la
boîte le long de leur axe (leur longueur et leur barre ne bougent pas) ; les guides ronds et la croix
prennent le centre de la boîte (le cube aussi). Le grip se place à côté de `recenter_anchor`.

## Ajouter un type de guide

1. **Choisir la classe parente** : `FlatKind` (plan face à une vue), `VolumeKind` (visible de partout),
   ou une classe existante (`LineKind`, `CenteredMixin`, `PlaneMixin`) si le stockage est le même.
2. **Écrire la classe** dans un module de `kinds/` (ou un nouveau), sans `bpy` : `id`, `label`,
   `description`, `family`, capacités, `handle_help`, puis les méthodes abstraites. Décorer avec `@register`.
3. **Déclarer l'ordre** : importer le module dans `kinds/__init__.py`, **à la fin**. Une variante ajoutée
   plus tard à un module existant reste à la fin de l'enum : l'ordre est celui de l'enregistrement.
4. **Données** : si le type a besoin d'un champ qu'aucun n'a, l'ajouter à `ProportionGuideGuide`
   (`properties.py`) avec un défaut inoffensif pour les anciens fichiers ; ce qui doit être autre chose pour
   un guide neuf se règle dans `operators.guide_add`.
5. **Poignées** : toute nouvelle clé de `handle_help` a besoin d'un grip dans `ui/handles.py` (`GRIP_OF`).
   Le grip de recentrage est ajouté par `ui/handles.py` pour tous les types : un type n'a qu'à écrire `recenter`.
6. **Pictogramme** : ajouter `kind.<ID>` dans `core/pictograms.py`. Il doit être distinct des autres et
   tenir dans la grille de 16.
7. **Tests** : un fichier `tests/test_<module>.py` sur un `SimpleNamespace` (voir `test_rounds.py`),
   et mettre à jour les attendus de `tests/test_kinds.py` (ordre, capacités).
8. **Documenter** : compléter ce fichier, ajouter une ligne dans `CHANGELOG.md` sous `[Unreleased]`.
9. **Vérifier** : `make check`, puis dans Blender avec des préférences temporaires (voir CLAUDE.md).

Une capacité nouvelle (une section du panneau qu'aucun type n'a) s'ajoute à `GuideKind` avec `False` par
défaut, et le panneau ou l'opérateur la lit ; ne jamais comparer `guide.kind` à une chaîne en dehors de `kinds/`.

## Pièges

- **Ne pas réordonner** les types ni changer un `id` : l'enum est stocké par position.
- Les calculs de vue (`view.of_guide`, `FlatKind.sight`) supposent `guide.axis` et les six `show_*` ; un guide
  plat sans axe (le cercle) garde `axis = "HEIGHT"`, ignoré.
- Une poignée dont le glisser dépend du point de départ le relit via `handles(...)` après `restore`, pour
  que le glisser reste mesuré depuis l'état de départ.
- Les types doivent rester sans état : tout ce qui varie est dans le guide.
