<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — écran des fenêtres libres autour des profilés de base

**Date :** 23 décembre 2026  
**Statut :** PLAN_ENVELOPE_EXCLUSION_SCREEN_ONLY_NO_ANCHOR_DESIGN  
**Décision :** DO_NOT_DRILL_OR_SELECT_ANCHORS_FROM_THIS_SCREEN

## 1. Entrées vérifiées

L'étude repart de la géométrie héritée du modèle : empreinte visuelle de pied de 160×650 mm, traverse transversale centrée sur X=0, deux longerons centrés sur Y=±270 mm et profilés carrés de base candidats SHS 50×50×4, 60×60×4 et 80×80×5.

La fiche de relevé atelier/dalle est présente dans simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json, mais son statut est UNSURVEYED. Aucun champ de géométrie, d'épaisseur, de résistance béton, d'armatures ou de réseaux incorporés n'est renseigné.

## 2. Résultat géométrique

En soustrayant les seules enveloppes extérieures nominales des profilés de l'empreinte visuelle, deux fenêtres latérales centrales restent libres de profilé pour chaque section :

| Profilé de base | Largeur brute de chaque fenêtre | Longueur brute centrale |
|---|---:|---:|
| SHS 50×50×4 | 55 mm | 490 mm |
| SHS 60×60×4 | 50 mm | 480 mm |
| SHS 80×80×5 | 40 mm | 460 mm |

Ces fenêtres sont des zones de plan potentiellement libres, pas des emplacements d'ancrage. La largeur de 40 mm pour le profilé le plus large est une contrainte géométrique importante avant de considérer le diamètre du trou, la tête/rondelle, les tolérances et les distances aux bords.

Les deux anciens marqueurs (0, −275) mm et (0, +275) mm chevauchent l'enveloppe de la traverse transversale et celle d'un longeron, pour les trois tailles de profilé. Ils ne sont ni des trous ni des positions d'ancrage utilisables.

## 3. Limites et portes restantes

Cette étude ne définit aucun trou, axe d'ancrage, diamètre, entraxe, profondeur, platine, soudure ou effort. Le choix d'un ancrage exige le produit et son agrément pour le béton concerné, les dimensions réelles de la platine, les distances aux bords et entraxes, les données vérifiées du béton, le relevé des armatures et réseaux, les efforts combinés traction/cisaillement et une revue indépendante.

Le plan libre ne prouve pas qu'un ancrage tient dans la fenêtre, ni que la dalle peut le recevoir. Aucune sélection, aucun perçage, aucune fabrication ou mise en charge n'est autorisé.

## 4. Fichiers reproductibles

- Générateur : simulation/experiments/mechanical-design/screen_tr24x5_foot_anchor_clearance_windows_v1.py
- Résultats JSON, CSV, SVG et Markdown : simulation/results/tr24x5_foot_anchor_clearance_windows_v1/
- Tests : tests/test_tr24x5_foot_anchor_clearance_windows_v1.py

Reproduction :

~~~bash
python3 simulation/experiments/mechanical-design/screen_tr24x5_foot_anchor_clearance_windows_v1.py
pytest -q tests/test_tr24x5_foot_anchor_clearance_windows_v1.py
~~~
