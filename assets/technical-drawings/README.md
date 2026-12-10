# Technical drawings — preliminary

Ce répertoire contient des schémas SVG éditables, générés par `generate_preliminary_views.py`.

Fichiers :
- `01-underbody-schematic.svg` — vue de dessous et zones à inspecter.
- `02-side-clearance-schematic.svg` — profil latéral et garde au sol minimale.
- `03-two-robot-layout-schematic.svg` — implantation de principe des deux robots, un à chaque essieu.

Régénérer les vues depuis la racine du dépôt :

```bash
python3 assets/technical-drawings/generate_preliminary_views.py
```

Les dessins sont schématiques. Les silhouettes et emprises d'organes sous caisse ne sont pas des plans cotés constructeur. Seules les cotes explicitement indiquées sont issues des documents référencés dans `docs/mechanical-design/geometric-envelope-preliminary.md`.
