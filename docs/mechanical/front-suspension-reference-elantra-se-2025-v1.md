# Référence du train avant — Elantra SE 2025

Date : 13 décembre 2026

## Identité des composants

Le catalogue de pièces 2025 Elantra Gas distingue les bras inférieurs avant de la configuration à essieu arrière de torsion :
- LH / conducteur : **54500-AA100** ;
- RH / passager : **54501-AA100**.

Le même catalogue liste les références **54500-AAAA0 / 54501-AAAA0** pour une variante à suspension arrière multibras et bras tirés. Ces références alternatives ne sont pas utilisées dans notre définition SE 2.0L à essieu de torsion. Sources :
- https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/body/front_suspension_crossmember.html
- https://www.hyundaipartsdeal.com/genuine/hyundai-arm-complete-fr-lwr-lh~54500-aa100.html
- https://www.hyundaipartsdeal.com/genuine/hyundai-arm-complete-fr-lwr-rh~54501-aa100.html

Le manuel CN7 montre l'implantation du bras inférieur entre le sous-châssis et le porte-fusée, et indique que l'accès aux fixations nécessite la dépose de la roue et du cache inférieur moteur : https://www.helantra7.com/hyundai_elantra_cn7_front_lower_arm-3480.html.

## Géométrie visuelle créée

La scène Blender `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_front_suspension_robot_clearance_v1.blend` ajoute, de chaque côté, deux branches de bras inférieurs et des marqueurs de silentblocs/rotule. Le sous-châssis avant est également rendu. Les objets proviennent des centre-lines du rapport d'enveloppes existant, transformées dans le repère Blender.

**Important :** les références OEM confirment l'identité des pièces et la topologie, pas leurs cotes. Les longueurs, sections, coordonnées et marqueurs de joints restent des hypothèses de modélisation. Aucun recalage métrique des photos n'a été effectué.

## Relation avec le robot

Le point le plus proche rapporté par le balayage reste le patin avant à **31 mm** de l'enveloppe supposée du bras inférieur au moment de la montée du patin. Aucun chevauchement AABB 3D n'a été observé dans les 207 états du mouvement échantillonné. Cette distance est un résultat du modèle d'enveloppes actuel, pas une mesure réelle sur véhicule.

La prochaine amélioration dépend de dimensions installées fiables : soit une CAO OEM, soit un relevé sur un véhicule exact. En attendant, conserver les cotes comme inconnues et ne pas figer les hauteurs ou trajectoires mécaniques.

## Fichiers

- JSON de provenance : `cad/reports/robot/front_suspension_reference_2025_se_v1.json`
- Vue de dessus : `assets/renders/elantra_se_2025_front_suspension_robot_clearance_v1/front_suspension_robot_top_v1.png`
- Vue détaillée : `assets/renders/elantra_se_2025_front_suspension_robot_clearance_v1/front_suspension_robot_detail_v1.png`
