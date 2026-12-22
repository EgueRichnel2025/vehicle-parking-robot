# Détail V5 — capot rigide amovible et maintenance de cassette I1

Date : 14 décembre 2026

**Statut : concept CAO indépendant et validation géométrique échantillonnée. Aucune qualification structurelle ou libération pour fabrication.**

## 1. Objet et périmètre

Cette étude détaille une seule cassette représentative de l'interface I1 du bras télescopique twin-rail. Elle complète le dépistage V2 des jonctions de cassette : le clip ressort de la V4 ne doit pas constituer à lui seul l'arrêt axial de fonctionnement. Le concept étudié est un capot rigide amovible, repris par deux vis M3 dans deux joues latérales de 4 mm.

La scène V5 est un fichier Blender indépendant. La scène V4 et ses scripts, rapports, rendus et cassettes ne sont pas modifiés. Pour rendre les interfaces visibles, la scène V5 est une coupe de représentation : le toit du RHS hôte est omis. Cette omission ne constitue ni une proposition de découpe du tube en production, ni une ouverture à pratiquer sur le bras final.

L'étude n'est pas un dimensionnement final. Elle permet de vérifier l'encombrement local, les collisions géométriques échantillonnées, l'accès à l'outil et la séquence de remplacement du patin.

## 2. Base géométrique reprise de V4

| Élément I1 | Dimension nominale |
|---|---:|
| RHS hôte Base | 76 × 88 × 4,5 mm |
| RHS mobile Stage 1 | 60 × 72 × 4,0 mm |
| Insert de guidage | 50 × 56 × 2,0 mm |
| Tôle support de cassette | 62 × 56 × 1,0 mm |
| Débord du support par rapport à l'insert | 6 mm à chaque extrémité |
| Jeu nominal par face entre patin et RHS mobile | 0,50 mm |

Le matériau iglide G reste un candidat non approuvé : les références catalogues utilisées sont des données de bagues et ne qualifient pas automatiquement un patin plat.

## 3. Architecture détaillée

Le sous-ensemble représenté comprend :

- le support de cassette de 1 mm, l'insert amovible, deux rails latéraux en retrait et une butée axiale fixe ;
- un capot d'arrêt rigide transversal, avec deux pattes latérales ;
- deux joues externes de 4 mm, associées aux parois du RHS hôte ;
- deux vis M3 classe 8.8 représentées comme composants candidats ;
- deux lumières oblongues dans les pattes du capot, destinées à autoriser un petit déplacement axial ;
- deux volumes de contrôle d'accès à l'outil hexagonal M3 et un couloir de retrait de l'insert.

Les joues sont des pièces candidates, mais leur géométrie d'attache au RHS et leurs soudures ne sont pas calculées. La coupe locale du tube est une aide de lecture, pas une géométrie complète de fabrication.

## 4. Extrémité flottante et dilatation

La lumière est représentée avec une longueur totale de 3,50 mm et une largeur de 3,20 mm, pour une tige M3 nominale de 3,00 mm. La lumière seule offre ±0,25 mm autour de la tige. Mais le patin est déjà référencé par la butée fixe à l'autre extrémité : le capot ne peut donc pas se déplacer vers l'intérieur sans pousser l'insert contre cette butée. La course utile du capot flottant est **unidirectionnelle, de 0 à +0,25 mm vers l'extérieur (+X)**.

Le dépistage V2 estime la croissance différentielle libre du patin de 50 mm, par rapport à l'acier, à **0,156 mm** pour une hausse de température de +40 °C. La marge géométrique restante avant la limite extérieure est donc :

0,250 − 0,156 = **0,094 mm**.

Cette comparaison n'inclut pas les dispersions de fabrication, l'humidité, le fluage, les contraintes de montage ou l'environnement thermique réel. Le matériau du patin n'est pas encore approuvé.

**Point bloquant :** une vis M3 serrée de manière conventionnelle peut pincer la patte du capot contre la joue et empêcher le coulissement dans la lumière. Le jeu oblong visible dans la CAO ne prouve donc pas un fonctionnement flottant. Il faudra définir un épaulement, une entretoise ou une retenue glissante contrôlée, avec une procédure de serrage et un essai de déplacement. Cette pièce intermédiaire n'est pas encore conçue.

## 5. Premier dépistage des vis et des joues

La V2 donne pour I1 une charge axiale de calcul de mouvement à vide de 1 228,8 N (coefficient de frottement supposé 0,30 et facteur interne 2). Cette estimation reprend une sensibilité d'actionnement antérieure, qui n'a pas été recalibrée à la masse V4. Le déplacement du télescope sous charge véhicule est interdit.

Pour deux vis M3 classe 8.8 en cisaillement simple dans deux joues de 4 mm, le dépistage V2 donne :

| Indicateur I1 | Utilisation du comparateur |
|---|---:|
| Cisaillement des vis | 65,8 % |
| Matage des joues | 28,8 % |

Ces valeurs sont des comparaisons de premier ordre, pas une approbation de la liaison. Il reste à vérifier l'engagement des filets, la preuve des vis, le prying, la flexion des vis, l'arrachement aux bords, la fatigue, le dispositif anti-desserrage, les soudures des joues et la résistance locale de la paroi RHS. La CAO n'établit pas ces capacités.

## 6. Contrôles géométriques exécutés

Le validateur Blender utilise une vérification d'intersection triangulaire accélérée par BVH. Le tube Stage 1 a été comparé aux composants fixes et au capot à trois états : capot neutre, déplacement thermique +0,156 mm, puis limite extérieure +0,25 mm. Le capot a également été vérifié contre les composants fixes (patin, support, joues, vis, rails et butée) dans les trois mêmes états.

| Contrôle | Résultat |
|---|---:|
| Paires tube/composants examinées | 57 |
| Pénétrations triangulaires tube/composants | 0 |
| Paires capot/composants fixes examinées (3 états) | 210 |
| Candidats BVH sur paires capot/composants | 2 391 |
| Pénétrations triangulaires capot/composants | 0 |
| Enveloppes d'accès à l'outil examinées | 2 |
| Obstructions détectées dans les enveloppes | 0 |
| Jeu minimal tube/patin | 0,50 mm |
| Jeu minimal tube/capot | 0,50 mm |
| Dégagement capot/support | 0,20 mm |

Les trois états du capot correspondent à la position neutre, à la dilatation +0,156 mm et à la limite extérieure +0,25 mm. Les 2 391 candidats BVH sont des paires de triangles testées ; aucun n'a montré de pénétration volumique. Ces résultats qualifient uniquement les géométries modélisées et les positions échantillonnées. Ils ne couvrent pas les tolérances, déformations, vibrations, contacts sous charge, erreurs de montage, ni les autres interfaces I2/I3 ou l'environnement complet du robot et du véhicule.

## 7. Accessibilité de maintenance

Le remplacement du patin est conçu comme une intervention à l'arrêt, télescope déchargé :

1. retirer toute charge et sécuriser le bras ;
2. rétracter puis retirer le Stage 1 afin de libérer l'accès à la cassette ;
3. desserrer et retirer les deux vis M3 ;
4. retirer le capot rigide ;
5. faire coulisser l'insert dans la direction +X et poser le nouvel insert ;
6. réinstaller le capot et les vis suivant une procédure de serrage qui reste à définir.

Le support dépasse l'insert de 6 mm à son extrémité. L'insert doit donc se déplacer de 50 + 6 = **56 mm** pour libérer complètement ce débord. Le couloir de maintenance modélisé mesure **60 mm**, soit 4 mm de réserve géométrique. Le jeu latéral nominal entre le patin et les parois intérieures hôte est de **5,5 mm** par côté dans cette coupe.

Les premiers 6 mm du retrait restent en contact glissant sous le débord du support : ce n'est pas un passage dans l'air libre. L'état de surface, les bavures, les arêtes, les salissures, l'usure, la force d'extraction et le risque de coincement restent à tester sur une maquette. La procédure exige le retrait du Stage 1 ; le patin ne peut pas être remplacé dans la configuration opérationnelle assemblée.

## 8. Limites et actions avant toute fabrication

- Concevoir et calculer le détail d'épaulement/entretoise permettant le flottement sans perte de retenue.
- Finaliser les dimensions de lumière, les distances aux bords, la résistance d'appui en bout de lumière et la protection contre le desserrage.
- Dimensionner les joues, leurs soudures et la paroi RHS, puis déterminer le code de soudage, le WPS/PQR et les contrôles adaptés.
- Vérifier les tolérances réelles après soudage et usinage, puis la course de flottement sur des pièces physiques.
- Réaliser une maquette pour contrôler l'accès réel à l'outil, la force de retrait, le remplacement, la contamination, l'usure et les cycles de maintenance.
- Recalculer l'actionnement avec les masses et frottements V4 réels et valider le partage d'effort sur les rails.
- Compléter les analyses structurelles et les essais de sécurité du bras entier.

Aucune FEA, qualification de soudure, épreuve de charge, validation de fatigue/vibration, prototype ou essai physique n'a été réalisé dans cette étude. **Ne pas fabriquer sur la base de cette note et ne pas utiliser le bras pour lever un véhicule.**

## 9. Livrables

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v5_rigid_keeper_service_detail.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v5_rigid_keeper_service_detail.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_rigid_keeper_service_detail.blend`
- Rapport de construction : `cad/reports/robot/front_arm_v5_rigid_keeper_service_detail.json`
- Validation : `cad/reports/robot/front_arm_v5_rigid_keeper_service_detail_validation.json`
- Rendus : `assets/renders/front_arm_v5_rigid_keeper_service_detail/`

Rapports sources : `simulation/results/front_arm_v4_cassette_joint_screen_v2.json` et `docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md`.


## Addendum — évolution V6 du montage flottant

La V5 reste archivée comme étude initiale. Son point bloquant de serrage M3 direct est traité conceptuellement dans la scène indépendante V6 : deux entretoises tubulaires Ø4,00 × 3,20 mm dans des lumières 4,70 × 4,20 mm, rondelles Ø6 × 0,80 mm et vis M3×8. Le détail V6 donne 0,20 mm de jeu axial nominal et 0,10 mm de jeu radial par côté autour des entretoises. Voir `front-arm-v6-floating-keeper-spacer-detail.md` et son rapport de validation. La résistance du taraudage, la précharge, la flexion de vis, les soudures et les essais réels restent à qualifier.
