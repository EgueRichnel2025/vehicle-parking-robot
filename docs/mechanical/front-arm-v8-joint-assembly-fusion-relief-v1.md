<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — variante de selle avec relief géométrique correspondant aux cordons C

**Statut :** `INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_ENGINEERING_RELEASE`  
**Date :** 24 décembre 2026.  
**Rôle :** variante géométrique isolée, conservée à côté de l'assemblage V8 de référence. Elle ne remplace pas la selle de base et ne règle pas la compatibilité avec le bras V5.

## Défaut source et correction géométrique

Le modèle V8 précédent présentait environ **4,725329 mm³ d'intersection par côté** entre chaque cordon C et la paroi latérale de la selle. Le contrôle par coordonnées trouvait 62 sommets de cordon par côté à l'intérieur de cette paroi. La source est `front_arm_v8_joint_assembly_v1.blend` ; elle est préservée sans modification.

La nouvelle variante construit les mêmes trois familles de pièces sous forme de solides séparés : RHS, selle et deux cordons C. Puis elle applique deux opérations Blender Exact Boolean `DIFFERENCE` à une copie de la selle, en utilisant les solides des deux cordons comme outils de coupe. Les cordons restent des solides séparés et occupent ensuite les poches correspondantes. La forme de la poche est donc dérivée du même scénario de cordon, au lieu de corriger visuellement la pénétration à la main.

| Mesure géométrique | Valeur |
|---|---:|
| Volume initial de selle | 40 321,2145 mm³ |
| Volume de selle après relief | 40 311,7639 mm³ |
| Volume soustrait total | 9,4507 mm³ |
| Volume soustrait moyen par côté | 4,7253 mm³ |
| V / E / F de la selle modifiée | 1 197 / 1 897 / 702 |
| Arêtes de bord / non-manifold | 0 / 0 |
| Composantes connexes de la selle | 1 |

## Validation après réouverture

Le validateur indépendant réouvre le nouveau `.blend` et recalcule les intersections par Boolean Exact sur des copies temporaires. Les volumes obtenus sont :

| Paire | Volume d'intersection recalculé |
|---|---:|
| RHS / selle | 1,51 × 10⁻¹⁰ mm³ |
| Selle / cordon gauche | 1,08 × 10⁻⁸ mm³ |
| Selle / cordon droit | 2,72 × 10⁻⁸ mm³ |
| Cordon gauche / cordon droit | 0 mm³ |

Les quatre valeurs sont sous le seuil de dépistage de `1e-6 mm³`. Les deux cordons restent également du côté extérieur des plans latéraux RHS Y=±38 mm selon le contrôle analytique de demi-espace. Les quatre maillages réouverts ont un volume positif, sont fermés/manifold ; la selle modifiée reste une composante unique.

Le rapport de validation passe tous les contrôles géométriques enregistrés. Le statut doit néanmoins être lu comme un succès de construction et de topologie du scénario tessellé, pas comme une approbation de soudure.

## Limites et conséquences

- Les dimensions RHS 76×88×4,5 mm, rayon 4,5 mm, selle 12 mm, patte égale 3 mm, rayon de raccord 2 mm et run-out 3 mm restent des hypothèses de scénario, pas des valeurs mesurées ou sélectionnées.
- La poche correspond exactement à l'enveloppe du cordon proxy ; elle ne prouve ni pénétration, ni fusion métallurgique, ni préparation de joint conforme.
- La matière soustraite change localement la section de la selle ; aucune résistance résiduelle, rigidité, fatigue, tolérance, déformation de soudage ou contrôle CND n'est calculé.
- L'interface RHS/selle reste un contact nominal à jeu zéro. Le Boolean ne démontre pas une interface de maillage conforme ou une tolérance d'ajustement.
- Aucun WPS/PQR, code de soudage, taille admissible, matériau certifié, fixation ou chargement n'est établi.
- Le joint V8 reste un scénario RHS isolé : le rapport de recalage confirme qu'il n'est pas directement compatible avec l'hôte V5. Cette variante ne corrige donc pas le gate V5/V8 et ne peut pas être fusionnée au robot comme pièce acceptée.

**Décision :** conserver cette scène comme une variante de géométrie propre pour comparaison et revue. FEA, dimensionnement de soudure, fabrication, mouvement télescopique sous charge et levage restent non autorisés.

## Fichiers

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v8_joint_assembly_fusion_relief_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v8_joint_assembly_fusion_relief_v1.py`
- Scène native : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_fusion_relief_v1.blend`
- Rapport de construction : `cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json`
- Validation indépendante : `cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1_validation.json`
- Aperçu : `assets/renders/front_arm_v8_joint_assembly_fusion_relief_v1/joint_assembly_fusion_relief.png`

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_front_arm_v8_joint_assembly_fusion_relief_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_front_arm_v8_joint_assembly_fusion_relief_v1.py
python3 -m pytest -q tests/test_front_arm_v8_joint_assembly_fusion_relief.py
```
