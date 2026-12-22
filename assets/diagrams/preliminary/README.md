<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Schémas préliminaires

Ce répertoire regroupe les schémas SVG éditables utilisés pour expliquer l'enveloppe sous caisse, les dégagements et le principe d'implantation du système. Ils constituent des supports de conception préliminaire, pas des plans de fabrication cotés.

## Fichiers

- `01-underbody-schematic.svg` — cartographie schématique des zones sous caisse.
- `02-side-clearance-schematic.svg` — profil latéral et lecture de la garde au sol.
- `03-two-robot-layout-schematic.svg` — implantation conceptuelle de deux robots, un par essieu.
- `04-tire-lifting-mechanism-v1.svg` — schéma du mécanisme de levage des pneus associé à la conception CAO.

## Régénération

Depuis la racine du dépôt, les trois premières vues sont régénérées avec :

```bash
python3 tools/diagrams/generate_preliminary_views.py
```

Le quatrième schéma est associé au générateur CAO `cad/robot/builders/build_tire_lift_mechanism_v1.py`. Les silhouettes et emprises d'organes sous caisse restent indicatives. Seules les cotes explicitement identifiées comme telles s'appuient sur les documents de référence décrits dans `docs/mechanical/geometric-envelope-preliminary.md`. Aucun de ces schémas ne remplace une définition géométrique validée pour la fabrication.
