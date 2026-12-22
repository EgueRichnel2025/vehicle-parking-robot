# Audit d'intégration racine / levage vertical du bras V5 — V1

## Conclusion

**L'interface racine et le levage vertical ne sont pas intégrés mécaniquement dans la scène V5 actuelle.** Deux défauts distincts empêchent de transférer l'ancienne étude du levage : le contact du bossage avec le bras n'est pas continu dans la cinématique V5, et le constructeur du chariot vertical V1 place ses pièces mobiles à environ 1,16 m de leur position prévue.

Cette note est un audit de géométrie et de repères. Elle ne sélectionne aucun montage et n'autorise ni mouvement chargé ni levage.

## 1. Interface réelle représentée dans la scène V5

Le bossage `Front_Compact_v2_deployed_35` est un maillage facetté d'enveloppe nominale **34 × 34 × 12 mm**, de Z=56 à68mm. Aucun alésage, rainure de clavette, piste de roulement, filetage, motif de boulons ou dispositif de retenue axiale n'est présent dans ce maillage.

La plaque inférieure du profilé U V5 occupe, en pose rangée, Z=62 à64mm. Le booléen Blender EXACT entre la plaque et le bossage donne :

| État | Z de la plaque inférieure | Intersection exacte | Écart vertical AABB |
|---|---:|---:|---:|
| Frame 1 — bras rangé | 62–64mm | **890,542257mm³** | 0mm (recouvrement) |
| Frame 16 — levage terminé | 98–100mm | **0mm³** | **30mm** |

Le contrôle `Front_Left_Lift_Control_V5` translate donc l'ensemble du rotor de lacet et du bras de **36mm** vers le haut, alors que le bossage reste fixe. Le fond plein du profilé intersecte le bossage au départ, puis s'en éloigne de30mm à la fin de la course.

Le validateur `validate_front_arm_deployment_sequence_v5.py` déclare pourtant ce bossage interface de montage intentionnelle dans `allowed_mount_interfaces`, puis l'exclut des obstacles statiques. Les résultats de collision système ne contrôlent donc pas cette interface locale. La scène V5 ne contient par ailleurs **aucun objet `LiftStage_*`** : le chariot, ses guidages et l'actionneur ne sont pas matérialisés dans cet assemblage.

Cela ne prouve pas qu'aucun mécanisme physique ne pourrait maintenir le bras ; cela établit que le chemin de liaison nécessaire n'est pas décrit ni vérifié par les modèles actuels.

## 2. Audit de l'ancien chariot vertical V1

L'étude `front_arm_vertical_lift_stage_v1` proposait une course de32mm, deux tiges verticales Ø8mm espacées de22mm, deux blocs de glissement, une vis M6 et une plaque de chariot122×42×6mm. Elle provient d'une scène source antérieure à V5 et ne constitue pas une intégration V5.

L'audit des transformations monde de cette scène a révélé une incohérence d'unités dans les fonctions `box_obj` et `cyl_obj` du constructeur : les coordonnées de pièce `c`/`p` et le pivot `PIVOT` sont utilisés dans une même soustraction alors que les premières sont en millimètres et le second a déjà été converti en mètres.

La forme actuelle, par exemple `(c + Vector(k)*s - PIVOT)*MM`, doit être remplacée par une soustraction dans une unité homogène : `c*MM - PIVOT`. Pour le cylindre, le même principe donne `p*MM - PIVOT`.

Résultats de l'audit indépendant :

- Plaque de chariot, deux blocs de glissement et bloc d'écrou : erreur de centre **1 158,731675mm** par rapport aux positions spécifiées dans les arguments du constructeur. Le vecteur d'erreur commun est approximativement (−1 150,848 ; −119,880 ; +61,938)mm.
- Le même écart persiste à la frame16 après prise en compte de la course verticale prévue de32mm : le déplacement animé ne corrige pas le mauvais repère local.
- Plaque de base, tiges fixes et vis M6 : décalage systématique plus faible, d'environ **1,159855mm** au centre, issu de la même confusion mm/m appliquée sans parent mobile.

L'ancien chariot V1 ne peut donc pas être importé ni utilisé comme preuve d'un montage fonctionnel. Son constructeur doit être corrigé puis son assemblage entièrement réévalué dans le repère de la scène V5.

## 3. Décision d'ingénierie

Aucune architecture racine n'est retenue dans cette étape. Les quatre variantes de dégagement de bossage de l'étude précédente répondent au recouvrement géométrique local, mais aucune ne fournit à elle seule un guidage vertical, une retenue axiale ou un chemin d'effort continu sur36mm.

La prochaine étude doit repartir de la scène V5 et :

1. corriger la conversion de coordonnées du constructeur historique et ajouter un test de repère sur les pièces parentes et non parentes ;
2. définir explicitement les pièces fixes, le chariot mobile et le rotor de lacet, avec des liaisons cinématiques distinctes ;
3. caractériser la fonction du bossage et de son bloc support (axe, surface de palier, retenue axiale, interfaces de fixation) avant de modéliser une bague, un roulement ou un adaptateur ;
4. contrôler le maintien géométrique pendant toute la course de36mm, puis rejouer les collisions globales et les mouvements complets ;
5. différer le dimensionnement structurel jusqu'à obtention des dimensions physiques, matériaux, fixations, efforts d'actionneur et conditions d'appui réels.

## 4. Reproduction et livrables

- Audit Blender : `simulation/experiments/mechanical-design/audit_front_arm_v5_vertical_lift_root_integration_v1.py`
- Rapport : `cad/reports/robot/front_arm_v5_vertical_lift_root_integration_v1.json`
- Test de non-régression du rapport : `tests/test_front_arm_v5_vertical_lift_root_integration.py`
- Scènes sources conservées :
  - `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend`
  - `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend`

Exécution :

```bash
blender -b --python simulation/experiments/mechanical-design/audit_front_arm_v5_vertical_lift_root_integration_v1.py
python -m pytest -q tests/test_front_arm_v5_vertical_lift_root_integration.py
```

## 5. Limites et autorisations

Les dimensions proviennent de maillages CAO nominaux et non de mesures physiques. Les volumes booléens et écarts de boîtes englobantes ne valident ni ajustement, ni pression de contact, ni rigidité, ni résistance, ni fatigue. Aucun matériau certifié, WPS/PQR, classe de vis fournisseur, précharge, couple d'actionneur, effort d'arrêt ou charge de levage n'est établi.

Aucune interface, retenue, capacité de charge ou architecture n'est approuvée. Aucun FEA n'est autorisé par cet audit ; aucune fabrication, aucun mouvement télescopique sous charge et aucun levage de véhicule ne sont autorisés.
