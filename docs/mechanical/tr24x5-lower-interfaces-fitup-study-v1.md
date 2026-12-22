<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — études d'ajustage montant–base et pied–sol

**Date :** 22 décembre 2026  
**Statut :** `LOWER_INTERFACE_FITUP_STUDIES_NO_CONNECTION_OR_ANCHOR_DESIGN`  
**Décision :** `ALL_SECTION_OPTIONS_UNSELECTED_NO_FABRICATION_OR_LOADING`

## 1. Périmètre

Cette étape complète la pré-étude géométrique des trois interfaces du portique : le raccord supérieur traverse–montant avait été traité séparément ; ce document couvre maintenant le raccord montant–traverse de base et le pied au sol.

Les candidats de section sont ceux du modèle poutres 3D V2. Les géométries sont des sections creuses idéales à angles vifs, sans rayon de coin. Les pièces de liaison, ancrages et trous ne sont pas conçus.

## 2. Raccord montant–traverse de base

Neuf paires de profilés ont été générées : 3 bases SHS × 3 montants SHS. Le modèle conserve le nœud de référence FEM à Z=60 mm, l'axe physique de la traverse à Z=35 mm et le déport rigide vertical de −25 mm. Les deux demi-traverses arrivent au plan Y=0 de part et d'autre du montant.

| Profil de base | Haut extérieur du profil (Z) | Interférence verticale nominale avec le bas du montant à Z=60 |
|---|---:|---:|
| SHS 50×50×4 | 60 mm | 0 mm : plans extérieurs coplanaires |
| SHS 60×60×4 | 65 mm | 5 mm |
| SHS 80×80×5 | 75 mm | 15 mm |

Les débords latéraux du montant par côté dépendent aussi de la largeur : par exemple, avec une base 50×50, ils valent 5 mm pour un montant 60×60, 15 mm pour 80×80 et 25 mm pour 100×100. À l'inverse, une base 80×80 sous un montant 60×60 laisse une saillie d'enveloppe de 10 mm de chaque côté.

Ces valeurs détectent uniquement les recouvrements des enveloppes extérieures. Elles ne définissent ni surface portante réelle, ni tolérance, ni cope/découpe, ni capacité.

## 3. Pied et interface au sol

L'étude reprend le volume visuel hérité de la maquette initiale : 160×650×20 mm, centré à Z=15 mm, avec le plan de référence sol à Z=5 mm. Cette enveloppe est dessinée en filaire et reste explicitement un repère, pas une platine retenue.

| Profil base | Bas extérieur du tube | Position par rapport au plan sol Z=5 | Interférence de l'enveloppe de platine avec l'enveloppe du tube |
|---|---:|---:|---:|
| SHS 50×50×4 | Z=10 mm | 5 mm au-dessus | 15 mm |
| SHS 60×60×4 | Z=5 mm | coplanaire | 20 mm |
| SHS 80×80×5 | Z=−5 mm | 10 mm sous le plan sol | 30 mm |

Les traverses longitudinales et transversales se croisent deux fois autour du pied. Leur recouvrement indiqué dans les manifestes est celui de leurs boîtes extérieures, pas un volume de matière ni une analyse de collision des parois creuses. Les coupes, onglets, continuités, diaphragmes et séquences de soudage restent inconnus.

Les repères d'ancrage rouges hérités sont situés à (x=0, y=±275 mm) dans le repère local de la platine. Ils sont sur l'axe de la traverse transversale, à 5 mm de l'axe de la traverse longitudinale, à l'intérieur de l'enveloppe extérieure de cette dernière, et à 20 mm de l'extrémité physique de la traverse transversale. Ils traversent donc les enveloppes de membres et exigeraient des pénétrations dans des parois, dont aucune n'est définie. **Ce ne sont ni des trous ni des positions d'ancrage approuvées.**

Les marges en plan du volume de pied existant sont de 55/50/40 mm par côté en X selon le profil 50/60/80 et de 30 mm à chaque extrémité en Y pour les trois cas.

## 4. Exports et reproduction

Générateur commun : `cad/robot/builders/build_tr24x5_lower_interfaces_fitup_study_v1.py`

Raccord montant–base :
- `cad/assemblies/test-benches/tr24x5_base_column_fitup_study_v1/`
- 9 configurations ; fichiers `.blend`, `.glb`, rendu PNG et manifeste JSON.

Pied–sol :
- `cad/assemblies/test-benches/tr24x5_floor_foot_interface_fitup_study_v1/`
- 3 configurations ; fichiers `.blend`, `.glb`, rendu PNG et manifeste JSON.

Tests : `tests/test_tr24x5_lower_interfaces_fitup_study_v1.py`

```bash
blender -b -t 2 --python cad/robot/builders/build_tr24x5_lower_interfaces_fitup_study_v1.py
pytest -q tests/test_tr24x5_lower_interfaces_fitup_study_v1.py
```

## 5. Limites

Aucune section, orientation ou interface n'est retenue. Il manque les références réelles des profilés (rayons et tolérances), la géométrie réelle de la dalle, les données béton/ferraillage, les ancrages, les matériaux, le procédé de liaison, les exigences de montage et les détails de fabrication. Il ne s'agit ni d'une vérification de stabilité, ni d'une FEA locale, ni d'un calcul de résistance de platine, de tube, de soudure ou d'ancrage. **Ne pas fabriquer ou mettre en charge à partir de ces études.**
