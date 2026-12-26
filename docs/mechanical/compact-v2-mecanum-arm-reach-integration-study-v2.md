<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — intégration de portée télescopique avec les patins V6

**Statut : `REOPENED_DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_PASSED_STUDY_ONLY`.** Cette étude couvre une configuration déployée statique (pose V5, image 51). Elle ne valide pas le mouvement complet, le levage d'un véhicule ou une fabrication.

## Géométrie intégrée

La scène part de la variante V5 du pivot de lacet et réutilise, pour les huit modules, les géométries de patins de la prototype V6 : caoutchouc, backing, tige et siège sphérique. Le point de référence du siège est conservé dans le repère du pivot afin de calculer la portée.

- Poutre racine proxy : 146 × 54 × 16 mm.
- Canal longitudinal usiné dans la géométrie : 40 × 10 mm.
- Coulisseau intérieur : 30 × 6 mm ; recouvrement nominal dans la poutre : 30 mm.
- Jeux géométriques nominaux du coulisseau dans le canal : 5 mm latéral, 1 mm sous le coulisseau et 3 mm au-dessus.
- Chute distale nominale : 83,5 mm, puis support déporté raccordé au stem V6.
- Coulissement calculé : environ 396,9 mm sur les modules avant et 401,3–401,4 mm sur les modules arrière.
- Extension du coulisseau au-delà de la pointe de la poutre : environ 398,9–403,4 mm.
- Le coulisseau avant droit comporte une découpe de dégagement Ø76 mm, suivant les deux segments du modèle conceptuel du bras inférieur RH. Cela correspond à un rayon de découpe supérieur de 4 mm au rayon proxy supposé de 34 mm.

Les patins conservent la distance nominale de 2 mm au pneu de la prototype V6. Ils ne sont donc pas en contact physique dans cette étude.

## Validation indépendante

Le validateur rouvre la scène Blender et effectue les contrôles suivants :

- 64 maillages de racine, portée et contact fermés, connexes et de volume positif ;
- 8 coulisseaux de longueur positive avec recouvrement nominal de 30 mm ;
- 24 interfaces entre poutre/coulisseau, coulisseau/support distal et support distal/stem ;
- contrôles BVH des 8 paires de surfaces de patins et pneus idéalisés, sans paire de triangles en intersection ;
- aucun recouvrement AABB avec les 176 maillages de l'entraînement Mecanum ;
- aucun recouvrement avec les rails latéraux ou leurs couvercles d'accès ;
- aucun conflit détecté avec les 25 enveloppes de sous-caisse : segments de tubes testés par distance exacte segment/boîte orientée après prise en compte du rayon supposé, boîtes par SAT et ellipsoïdes par enveloppe AABB.

La marge minimale conservative vers les enveloppes de sous-caisse dans ce modèle est d'environ **0,981 mm**. Elle concerne l'enveloppe conceptuelle du bras inférieur RH avant et ne constitue pas une mesure OEM. Les autres dégagements sont consignés dans le JSON de validation.

## Limites de conception

- Pose déployée uniquement : aucune trajectoire complète de sortie, de rentrée ou de rangement n'est validée.
- Les pneus 195/65 R15, les positions d'échappement et les bras de suspension restent des géométries idéalisées ou des enveloppes dont certaines positions sont supposées.
- Le contrôle de portée est géométrique : le coulisseau, le canal, la chute et le support distal ne sont pas dimensionnés aux efforts.
- Aucun dispositif de retenue positive du coulisseau, de verrouillage en extension, de fixation boulonnée qualifiée, d'actionneur ou de palier anti-rotation n'est défini.
- Le chemin de charge, la fatigue, la flexion, les matériaux, les tolérances, la stabilité et la répartition de charge entre patins ne sont pas calculés.
- Aucune FEA, aucun mouvement en charge, aucun levage de véhicule et aucune libération de fabrication ne sont autorisés.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_reach_integration_study_v2.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py
python3 -m pytest -q tests/test_compact_v2_mecanum_arm_reach_integration_study_v2.py
```
