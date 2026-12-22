<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — étude d'ajustage des profilés au raccord traverse–montant

**Date :** 22 décembre 2026  
**Statut :** `UNTRIMMED_SECTION_FITUP_STUDY_NO_CONNECTOR_DESIGN`  
**Décision :** `ALL_SECTION_PAIRS_UNSELECTED_NO_FABRICATION_OR_LOADING`

## 1. Objectif et périmètre

Cette étape affine la géométrie des membres au raccord supérieur du portique. Elle reprend les trois RHS candidats de traverse et les trois SHS candidats de montant déjà définis dans le modèle poutres 3D V2. Les deux orientations des RHS non carrés sont conservées comme variantes séparées. Cela produit 5 variantes d'orientation de traverse × 3 sections de montant = **15 configurations**.

Le modèle CAO représente des sections creuses théoriques à angles vifs, avec les épaisseurs nominales des candidats. Les extrémités restent non détourées et non ajustées. Aucune pièce de liaison, coupe, soudure, boulonnerie, platine, gousset ou diaphragme n'est proposée.

## 2. Référentiel géométrique conservé

Le point local (0, 0, 0) est le nœud FEM de la jonction haute. Les déports existants sont conservés exactement :

| Référence | Coordonnée locale |
|---|---:|
| Nœud FEM | (0, 0, 0) mm |
| Extrémité physique supérieure du montant | (0, 0, +40) mm |
| Extrémité physique de la traverse | (−30, 0, 0) mm |

La traverse suit l'axe X global et le montant l'axe Z global. Pour les RHS non carrés, l'atlas montre l'orientation largeur globale Y / hauteur globale Z et la variante tournée de 90°.

## 3. Résultats du pré-contrôle géométrique

Le pré-contrôle est une intersection de boîtes enveloppes extérieures alignées. Il sert à repérer des recouvrements et des plans de coupe à résoudre ; il ne réalise ni booléen de découpe, ni ajustement de faces, ni calcul de contact ou de contrainte.

- Avec SHS 60×60, le plan de coupe physique de la traverse à X = −30 mm coïncide avec la face extérieure côté extérieur du montant.
- Avec SHS 80×80, le même plan est à **10 mm à l'intérieur** de l'enveloppe extérieure du montant.
- Avec SHS 100×100, il est à **20 mm à l'intérieur** de cette enveloppe.
- RHS 80×60 orienté avec 60 mm en hauteur : l'extrémité du montant à Z = +40 dépasse la face supérieure de la traverse de **10 mm**.
- RHS 80×60 tourné, ou RHS 80×80 : les deux repères sont coplanaires dans ce modèle nominal.
- RHS 100×80 tourné avec 100 mm en hauteur : l'extrémité du montant se trouve **10 mm sous** la face supérieure de la traverse.

Ces valeurs sont des constats sur les enveloppes théoriques issues du modèle, pas des tolérances ni des prescriptions de fabrication. Les rayons de coins, tolérances fournisseur, préparation des extrémités, orientation réellement disponible et stratégie de coupe ne sont pas encore connus.

## 4. Contenu des exports

- Générateur : `cad/robot/builders/build_tr24x5_top_joint_section_fitup_study_v1.py`
- Scène Blender : `cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/tr24x5_top_joint_section_fitup_study_v1.blend`
- GLB : `cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/tr24x5_top_joint_section_fitup_study_v1.glb`
- Aperçu : `cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/renders/tr24x5_top_joint_section_fitup_study_v1_overview.png`
- Manifeste et résultats par configuration : `cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/tr24x5_top_joint_section_fitup_study_v1.json`
- Tests : `tests/test_tr24x5_top_joint_section_fitup_study_v1.py`

Reproduction :

```bash
blender -b -t 2 --python cad/robot/builders/build_tr24x5_top_joint_section_fitup_study_v1.py
pytest -q tests/test_tr24x5_top_joint_section_fitup_study_v1.py
```

## 5. Décision et données encore nécessaires

Les 15 variantes restent non sélectionnées. Il faut obtenir les fiches réelles des profilés (rayons de coins, tolérances, norme produit), choisir les sections et leur orientation, puis décider comment les extrémités se rencontrent et quel procédé d'assemblage est disponible. La topologie de liaison ne peut être détaillée avant ces décisions et les exigences d'accès, de maintenance et d'inspection.

Ce document ne valide aucune capacité de liaison, résistance de paroi, soudure, boulon, platine, stabilité ou aptitude à la charge. **Ne pas fabriquer ni mettre en charge à partir de cette étude.**
