# V7 — concept de retenue structurelle à voile profond et vis à épaulement

**Date :** 14 décembre 2026
**Statut :** concept CAO indépendant ; validation géométrique échantillonnée réussie ; dépistage de résistance préliminaire sans échec sur les contrôles disposant d'un comparateur, mais liaison non qualifiée pour fabrication.

## 1. Pourquoi une V7 ?

Le dépistage V6 a montré que sa barre transversale 1,5 × 1,8 mm ne pouvait pas servir d'arrêt axial structurel. Le détail V6 est conservé comme archive. La V7 modifie le chemin d'effort plutôt que de simplement agrandir les vis : le petit nez de contact pousse un voile profond transversal, deux goussets reprennent le voile et le transmettent aux deux pattes latérales, puis aux vis à épaulement et aux joues externes du RHS hôte.

La scène est indépendante et locale à l'interface I1. Le toit du RHS est absent dans la coupe pour révéler les pièces internes ; ce masquage n'est pas une découpe de production. Les assemblages soudés et les surfaces d'appui internes restent des interfaces conceptuelles, pas des joints de fabrication qualifiés.

## 2. Architecture CAO

| Sous-ensemble | Géométrie nominale |
|---|---:|
| Nez de contact axial | longueur X 6,5 mm ; hauteur Z 1,8 mm ; largeur Y 88 mm |
| Voile transversal profond | épaisseur X 12 mm ; hauteur Z 16 mm ; largeur Y 88 mm |
| Portée de calcul du voile | 68 mm entre régions de support représentées par les goussets |
| Goussets latéraux | 2 blocs, un par côté, recouvrant le voile et la patte |
| Joues externes | 2 plaques de 22 × 24 × 12 mm ; face intérieure à fleur de la face externe du RHS |
| Pattes latérales | 40 × 16 × 9,5 mm |
| Lumières oblongues | 7,2 × 6,8 mm |
| Vis de guidage | ISO 7379 DS6,5 / M5 × 0,8 ; épaulement 10 mm ; filetage 9,5 mm ; classe 12.9 proxy |
| Trous taraudés | M5 × 0,8 ; engagement nominal 9,5 mm dans la joue de 12 mm |

La norme ISO 7379 définit des vis à épaulement avec un diamètre d'épaulement DS6,5 dans la plage dimensionnelle vérifiée de 6,451 à 6,487 mm. Le diamètre de tête nominal du modèle est 10 mm ; la version fournisseur exacte et les tolérances de longueur doivent être confirmées avant achat. citeturn815423search1turn815423search2turn815423search3

## 3. Maintien flottant et tolérances

La vis à épaulement prend appui sur la joue fixe. L'épaulement lisse traverse la patte ; la tête retient cette patte sans la serrer contre la joue. La différence entre épaulement 10 mm et patte 9,5 mm laisse un jeu axial nominal de **0,50 mm**. La patte coulisse autour du diamètre épaulement de 6,5 mm dans une lumière de 6,8 mm, soit **0,15 mm de jeu radial par côté**.

- Course géométrique de la lumière : (7,2 − 6,5)/2 = **0,35 mm** dans chaque sens.
- Course opérationnelle conservée : **0 à +0,25 mm vers +X**.
- Recouvrement nominal de la tête à la limite extérieure : **1,15 mm** au bout de la lumière.
- Dilatation différentielle candidate du patin à +40 °C : **0,156 mm** ; réserve nominale dans la course opérationnelle : **0,094 mm**.

Le dépistage des tolérances combine la plage de diamètre d'épaulement de la série ISO 7379 et des tolérances de fabrication proposées pour les lumières et la patte (±0,05 mm). Les minima estimés restent positifs :

| Contrôle | Minimum estimé |
|---|---:|
| Jeu radial épaulement/lumière, par côté | 0,1315 mm |
| Course géométrique | 0,3315 mm |
| Réserve au-dessus de +0,25 mm | 0,0815 mm |
| Jeu axial sous tête | 0,45 mm |
| Recouvrement de tête en largeur | 1,465 mm par côté |
| Recouvrement de tête au bout de lumière à +0,25 mm | 1,015 mm |

Les tolérances ±0,05 mm de la lumière et de la patte sont des objectifs de fabrication, pas des capacités d'atelier garanties. La tolérance de longueur réelle de la vis à épaulement doit être prise sur le plan fournisseur de la référence commandée.

## 4. Géométrie interne et maintenance

Le modèle maintient les jeux nominaux suivants : 0,50 mm entre stage et patin, 0,50 mm entre stage et nez de contact, 0,20 mm entre le nez et le support arrière, 0,50 mm entre le voile profond et le dessus du stage, et 0,50 mm entre le voile et la fin du support de cassette.

Pour remplacer le patin, le Stage 1 doit être entièrement retiré, les deux vis à épaulement déposées, puis la retenue retirée avant extraction de l'insert en +X. Le retrait requis reste **56 mm**, pour un couloir modélisé de **60 mm** (4 mm de marge). Le dégagement latéral du patin dans le RHS est **5,5 mm par côté**. Ces valeurs ne représentent pas une procédure de maintenance sous charge ; le bras doit être déchargé et sécurisé.

## 5. Validation géométrique Blender

| Contrôle | Résultat |
|---|---:|
| Paires Stage 1 / composants et retenue examinées | 66 |
| Paires capot / composants fixes sur 3 positions | 288 |
| Candidats de paires de triangles BVH | 787 |
| Pénétrations détectées | **0** |
| Enveloppes d'accès hexagonal contrôlées | 2 |
| Obstructions d'accès | **0** |

Les positions échantillonnées sont neutre, +0,156 mm (dilatation candidate à +40 °C) et +0,25 mm (limite opérationnelle). Le résultat certifie uniquement les géométries modélisées aux états vérifiés ; il ne prouve ni mouvement continu, ni résistance, ni tolérances réelles, ni absence de déformation sous effort.

## 6. Dépistage analytique de résistance

Le dépistage séparé `front-arm-v7-keeper-strength-screen-v1.md` examine 37 contrôles. Résultat actuel : **35 contrôles sous leur comparateur simplifié, aucun dépassement calculé, et 2 contrôles de pression polymère sans admissible attribué**.

Les deux charges sont des sensibilités de conception, pas des charges d'exploitation certifiées :

- 1 228,8 N : ancienne sensibilité d'actionnement V4/V2, μ=0,30 et facteur 2, non recalibrée pour la masse finale V4/V7.
- 2 175,5 N : ancienne sensibilité haute I1, μ=0,30, inclinaison 5°, charge latérale hypothétique 500 N, course 2 s et facteur 2. Ce n'est pas la poussée de blocage réelle de l'actionneur.

Au scénario de 2,176 kN, le voile transversal 12 × 16 mm est à **96,3 MPa** en flexion de poutre simplifiée, soit 54,3 % du comparateur S355/FOS2 (177,5 MPa). Une seule vis à épaulement reprenant toute la charge donne une interaction cisaillement/flexion de **408,7 MPa**, soit 74,3 % du comparateur classe 12.9/FOS2 utilisé (550 MPa). Une seule joue prenant la charge donne 70,8 MPa en contrainte directe + flexion excentrée simplifiée, soit 39,9 % du comparateur S355/FOS2.

La charge de pression moyenne calculée sur la face de patin de 56 × 1,8 mm atteint **21,6 MPa** dans le scénario haut. Aucun admissible n'est appliqué : iglide G reste un candidat catalogue pour bague, non qualifié pour ce patin plat. Cette vérification est donc explicitement **sans conclusion de résistance**.

Le groupe de soudure de joue a été estimé avec une gorge hypothétique de 2 mm, donnant 29,0 MPa au scénario haut. Cette gorge n'est pas sélectionnée : la paroi RHS locale de 4,5 mm, la préparation, le type de joint, le code de soudage, WPS/PQR, la distorsion et la fatigue ne sont pas vérifiés. Les recouvrements voile/goussets/pattes sont des surfaces idéalisées ; les soudures ou l'usinage monobloc qui doivent les relier restent à définir.

## 7. Décision et blocages avant fabrication

La V7 corrige l'échec géométrique de taille du voile de la V6 dans les deux sensibilités de charge retenues. C'est un progrès de conception et de dépistage, **pas une qualification structurelle**.

Il faut encore :

1. Mesurer ou obtenir la poussée maximale et la poussée de blocage de l'actionneur, son réglage de limite et les efforts de butée ; la sensibilité de 2,176 kN ne peut pas remplacer cette donnée.
2. Fixer les nuances certifiées du voile, goussets, joues et RHS, la référence commerciale ISO 7379 classe 12.9, les dimensions/tolérances réelles d'épaulement et les propriétés du taraudage.
3. Concevoir les soudures ou la fabrication monobloc du capot ; vérifier la flexion locale de la paroi RHS, les goussets, les transitions, les filets, l'arrachement aux bords et la fatigue.
4. Qualifier le patin plat et le contact par le fournisseur et par essais à température/humidité réelles.
5. Réaliser calculs détaillés/FEA, WPS/PQR si soudé, essai de preuve, vibration/endurance, contrôle de flottement après serrage et essais de maintenance.

Le déplacement télescopique sous charge véhicule demeure interdit. **Ne pas fabriquer et ne pas utiliser ce bras pour lever un véhicule sur la base de cette étude.**

## 8. Livrables

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v7_structural_keeper_concept.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v7_structural_keeper_concept.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend`
- Rapports CAO : `cad/reports/robot/front_arm_v7_structural_keeper_concept.json` et `_validation.json`
- Rendus : `assets/renders/front_arm_v7_structural_keeper_concept/`
- Dépistage : `simulation/experiments/mechanical-design/front_arm_v7_keeper_strength_screen_v1.py`, JSON/CSV dans `simulation/results/`
- Note analytique : `docs/mechanical/front-arm-v7-keeper-strength-screen-v1.md`

## Addendum — 14 décembre 2026 : attache locale de joue au RHS

Le dépistage séparé `front-arm-v7-rhs-cheek-attachment-screen-v1.md` a révélé que la joue de 22 × 24 mm ne recouvre le flanc plat du RHS que sur 7 mm de hauteur. Le groupe de cordon périphérique de 22 × 24 mm utilisé dans le premier screen est donc une hypothèse optimiste non soutenue par le contact plat réellement dessiné. Le nouveau modèle d'attache 22 × 7 mm donne un indicateur de groupe de soudure de 97,0 MPa au scénario haut, mais aucun admissible n'est attribué et aucun verdict de conformité n'est donné.

Une variante V8 indépendante a été créée : selle en U de 12 mm qui recouvre le toit et descend de 26 mm sur les flancs. Voir `front-arm-v8-rhs-wraparound-saddle-concept.md`. La V7 reste conservée comme archive ; la V8 reste un concept non qualifié.
