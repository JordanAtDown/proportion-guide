# Proportion Guide

[![CI](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml/badge.svg)](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml)

Extension pour Blender qui affiche des guides de proportion très lisibles par-dessus la vue 3D,
pour sculpter une tête.

Un guide est une ligne seule, ou une découpe en moitiés ou en tiers entre deux bornes. Les guides
se superposent comme des calques, chacun avec sa couleur, et s'ajustent à la souris sur le modèle.
Ils apparaissent en vue de face, de profil ou de dessus, sans rien ajouter à la scène.

## Prérequis

Blender 5.3 ou plus récent.

## Installation

1. Télécharger `proportion_guide-X.Y.Z.zip` depuis la
   [dernière release](https://github.com/JordanAtDown/proportion-guide/releases/latest).
2. Dans Blender, ouvrir *Edit › Preferences › Get Extensions*.
3. Dans le menu *⌄* en haut à droite, choisir *Install from Disk* et sélectionner le zip.

Pour mettre à jour l'extension, installer de la même façon le zip de la nouvelle version.

## Pour commencer

1. Sélectionner la tête et se placer en vue de face (`1` du pavé numérique).
2. Ouvrir la barre latérale de la vue 3D (touche `N`), onglet *Proportion Guide*, et ajouter un
   guide.
3. Activer *Edit in View* pour l'ajuster avec les poignées ; le désactiver pour revenir au sculpt.

L'interface est en anglais ; chaque bouton et chaque poignée s'explique au survol.

## Nouveautés

Voir le [journal des changements](CHANGELOG.md) ou les
[releases](https://github.com/JordanAtDown/proportion-guide/releases).

## Contribuer

L'installation de l'environnement, les tests et la publication des versions sont décrits dans
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[GPL-3.0-or-later](LICENSE).
