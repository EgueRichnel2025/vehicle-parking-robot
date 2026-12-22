# Audit du positionnement des plateformes et du contact pneu — compact v2

**Date :** 13 décembre 2026  
**Statut :** alignement des essieux validé géométriquement ; contact des patins non validé.

## 1. Résultat général

Les deux robots sont correctement positionnés longitudinalement sous les essieux de l'Elantra de référence. En revanche, les patins plats ne créent pas une surface de contact suffisamment étendue avec les pneus. Le problème est plus marqué à l'arrière.

**Décision : conserver le placement des bases, mais ne pas figer la géométrie actuelle des patins.**

## 2. Alignement des essieux

Les stations robot sont à X = −1 360 mm (avant) et +1 360 mm (arrière). Les centres des roues du modèle sont à X = −1 360,17 mm et +1 360,17 mm.

L'écart absolu mesuré est donc de **0,17 mm**. Le centrage longitudinal des bases par rapport aux essieux est satisfaisant dans cette maquette.

Chaque roue du modèle mesure 634,5 × 195 × 634,5 mm. Les robots repliés mesurent 620 × 384 × 90 mm par essieu ; les robots déployés atteignent environ 620 × 1 406 × 115 mm.

## 3. Disposition des patins

Chaque essieu comporte quatre patins : deux par pneu, disposés de part et d'autre du centre de roue. Chaque patin mesure environ 90 × 16 × 70 mm. Leur centre est à 80 mm au-dessus du sol et leur plage verticale va de 45 à 115 mm.

Les centres longitudinaux sont à ±208 mm du centre d'essieu. La disposition avant/arrière est symétrique, mais la portée latérale actuelle est fixée à 699 mm pour les deux essieux.

## 4. Mesure de proximité réelle des maillages

Le contrôle a été fait sur les maillages Blender en coordonnées monde : construction de BVH sur les triangles des pneus et des patins, recherche du point de surface le plus proche, puis échantillonnage d'une grille de 31 × 25 points sur la face externe de chaque patin.

| Zone | Distance minimale patin-pneu | Distance au centre de la face | Points de face à moins de 5 mm (sur 775) |
|---|---:|---:|---:|
| Avant gauche | 1,19 à 1,25 mm | 30,5 à 30,7 mm | 34 à 36 |
| Avant droit | 1,19 à 1,25 mm | 30,5 à 30,7 mm | 34 à 36 |
| Arrière gauche | 6,13 à 6,18 mm | 33,8 à 33,9 mm | 0 |
| Arrière droit | 6,13 à 6,18 mm | 33,8 à 33,9 mm | 0 |

Aucune intersection de triangles patin-pneu n'a été détectée.

Ces résultats ne signifient pas que le contact est bon : la distance minimale se produit près d'un coin du patin, tandis que le centre de sa face reste à environ 30 à 34 mm du pneu. La grande face rectangulaire ne suit donc pas correctement le profil du flanc du pneu. À l'arrière, aucun point de la grille n'est même à moins de 5 mm.

La différence de voie fait aussi apparaître un écart de portée : le flanc intérieur arrière du pneu se trouve à environ 703,87 mm de l'axe, contre 698,79 mm à l'avant. La portée des patins est pourtant de 699 mm dans les deux cas. L'arrière est donc sous-atteint d'environ 4,87 mm selon cette coordonnée nominale.

## 5. Dégagement sous la voiture

La maquette de carrosserie `SE2025_Lower_Body_With_Wheel_Arches` commence à Z = 317,25 mm. Ce maillage stylisé ne représente pas le véritable soubassement ni son point le plus bas. Il ne peut donc pas servir à déclarer les jeux sous caisse validés.

Les contrôles AABB précédents donnent, sur les enveloppes de composants sous caisse supposées :
- robot replié installé : 65 mm à l'avant et 75 mm à l'arrière ;
- trajectoire d'entrée repliée : 58 mm aux deux essieux ;
- balayage des bras : minimum 31 mm pendant la montée des patins à l'avant, puis 33 mm pendant leur descente ;
- 207 états échantillonnés et aucune intersection AABB 3D détectée.

Ces jeux sont des estimations issues de proxies, pas des mesures d'une Elantra réelle. Les 31 mm à l'avant sont le point à mesurer en priorité.

## 6. Décision et suite

1. Garder les stations des bases à ±1 360 mm : l'alignement longitudinal est bon.
2. Ne pas valider les patins plats actuels comme solution de contact.
3. Redessiner les patins avec une surface de contact adaptée au profil du pneu, éventuellement articulée, et une portée indépendante à l'avant et à l'arrière.
4. Refaire le contrôle BVH de la zone de contact et le balayage de collision sous caisse avant de figer la géométrie.

## 7. Livrables

- Rapport récapitulatif : `cad/reports/robot/wheel_platform_fitment_audit_v1.json`
- Géométrie des roues et robots : `cad/reports/robot/wheel_platform_fitment_geometry_audit_v1.json`
- Intersection et proximité BVH : `cad/reports/robot/wheel_platform_contact_bvh_audit_v1.json`
- Échantillonnage des faces : `cad/reports/robot/wheel_platform_contact_face_grid_audit_v1.json`
- Aire de proximité des faces : `cad/reports/robot/wheel_platform_contact_area_audit_v1.json`
- Dépistage carrosserie : `cad/reports/robot/wheel_platform_body_clearance_aabb_audit_v1.json`

Aucune géométrie robot n'a été modifiée pendant cet audit. Aucune suppression, aucun commit ni push Git n'a été effectué.
