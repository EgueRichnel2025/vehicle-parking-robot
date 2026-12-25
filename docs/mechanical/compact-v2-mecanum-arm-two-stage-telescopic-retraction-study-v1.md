<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — rétraction télescopique séquentielle à deux étages

**Statut : `REOPENED_FULL_SWEEP_TWO_STAGE_RETRACTION_SCREEN_PASSED_STUDY_ONLY`.** Cette étude ajoute une cinématique de rétraction en deux étages au raccord bras/patin V2. La scène Blender est enregistrée en position repliée (image 1) ; les images de rendu montrent aussi l'étage 1 sorti et la portée maximale.

## Architecture de la glissière

Chaque bras utilise trois éléments axiaux : la poutre racine fixe, un premier étage extérieur à canal ouvert et un second étage intérieur. Les deux éléments mobiles ont une longueur nominale de 259 mm et sont emboîtés dans la position repliée.

| Élément | Dimensions nominales de l'étude |
|---|---:|
| Canal de la poutre racine | 40 × 12 mm |
| Étage 1 extérieur | 259 × 34 × 7 mm |
| Canal de l'étage 1 | 259 × 28 × 5,5 mm |
| Étage 2 intérieur | 259 × 22 × 3 mm |
| Recouvrement minimal racine/étage 1 | 50 mm |
| Recouvrement minimal étage 1/étage 2 | 69 mm |

Le canal racine de 40 × 12 mm est décalé de 1 mm sous l'axe vertical de la poutre, pour libérer la course basse des coulisseaux. Les deux étages restent centrés dans le plan latéral du guide ; l'étage intérieur est abaissé de 0,5 mm par rapport au canal de l'étage 1. Les jeux consignés dans le rapport sont des hypothèses géométriques, pas des tolérances de fabrication.

## Loi de mouvement

La séquence est volontairement ordonnée pour conserver l'engagement des guides :

1. De l'image 1 à l'image 61, l'étage extérieur sort de 96 mm ; l'étage intérieur reste replié.
2. De l'image 61 à l'image 121, l'étage intérieur se déplace de 190 mm par rapport à l'étage extérieur. Sa translation cumulée par rapport à la poutre racine est de 286 mm.
3. La rentrée inverse la séquence : l'étage intérieur revient d'abord (image 181), puis l'étage extérieur (image 241).

La pointe du support distal se rétracte de 286 mm entre les configurations déployée et repliée. Elle reste cependant environ 124 mm au-delà de la pointe de la poutre racine en position repliée : il s'agit d'une rétraction partielle, pas d'un rangement intégral à l'intérieur du châssis.

## Validation indépendante de la course

Le validateur rouvre la scène et contrôle 21 images réparties sur les 241 images de la séquence :

- 24 maillages mobiles (8 étages extérieurs, 8 étages intérieurs, 8 supports distaux), tous fermés, connexes et de volume positif ;
- recouvrement racine/étage 1 jamais inférieur à 50 mm et recouvrement étage 1/étage 2 jamais inférieur à 69 mm ;
- 56 contrôles booléens d'interfaces sur les positions repliée et déployée ;
- 40 poses d'ensembles mobiles vérifiées par BVH contre les pneus idéalisés ;
- aucune collision AABB avec les 176 maillages Mecanum, aucune collision avec les rails/couvercles et aucune collision détectée avec les 25 enveloppes de sous-caisse ;
- distance minimale entre surfaces échantillonnées et enveloppes de tubes : environ 3,03 mm ; jeu AABB minimal vers les maillages Mecanum : environ 50 mm.

La marge de 3,03 mm est issue d'échantillons de sommets, milieux d'arêtes et centres de faces comparés à une ligne médiane de tube et à son rayon supposé. Ce n'est pas une mesure OEM, une garantie de distance continue ni une validation de mouvement de suspension.

## Limites non résolues

- Les déplacements sont des clés d'animation linéaires imposées. Aucun actionneur, moteur, réducteur, vis, câble, courroie, chaîne ou mécanisme de synchronisation n'est dimensionné.
- Aucun arrêt mécanique, verrouillage positif des étages, anti-rotation, retenue contre la sortie complète, racleur, patin d'usure ou système de lubrification n'est conçu.
- Les étages sont des géométries proxy à canal ouvert ; ils ne représentent pas des profilés télescopiques industriels sélectionnés.
- Les sections, jeux, recouvrements et longueurs sont des hypothèses de packaging. Ils ne sont pas dimensionnés à la flexion, au flambement, à l'usure ou à la fatigue.
- Le modèle de suspension, les enveloppes sous caisse et les pneus restent en partie idéalisés ; la suspension en débattement et les tolérances de l'auto ne sont pas qualifiées.
- Aucun chemin de charge, matériau, boulon, répartition des efforts entre patins ou stabilité n'est qualifié.
- Aucune FEA, aucun mouvement en charge, aucun levage de véhicule et aucune libération de fabrication ne sont autorisés.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py
```
