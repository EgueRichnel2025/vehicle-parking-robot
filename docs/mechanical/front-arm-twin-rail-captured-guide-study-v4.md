# Maquette CAO V4 — Cassettes de patins remplaçables à retenue par clip

Date : 14 décembre 2026
Statut : scène Blender indépendante ; géométrie d'interface échantillonnée validée sans intersection sur les paires contrôlées ; qualification mécanique non réalisée.

## 1. Pourquoi la V4 remplace la V3

L'audit de la V3 a montré que sa tôle arrière de 0,30 mm ne constituait pas une base crédible pour les fixations fraisées M3 représentées. L'assemblage M3/doublers externes a donc été abandonné dans cette variante. La V3 reste conservée comme étude intermédiaire, mais la V4 est le candidat de disposition actuel.

La V4 adopte :
- une tôle support continue de 1,00 mm, conceptuellement soudée au tube hôte ;
- deux rails de retenue latéraux en bande inox de 0,30 mm, dont la crête est en retrait de 0,15 mm par rapport à la face de glissement ;
- une butée d'extrémité fixe ;
- un clip d'extrémité en ressort avec deux oreilles à libération par outil ;
- aucun perçage ni aucune vis dans les faces de glissement ou la tôle support.

Le clip ne verrouille pas les étages télescopiques et ne reprend pas la charge du véhicule. Il retient uniquement le patin dans sa cassette. Sa résistance aux vibrations, au relâchement accidentel et à la fatigue n'est pas qualifiée.

## 2. Fichiers

- Scène : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v4.blend
- Constructeur : simulation/experiments/mechanical-design/build_front_arm_twin_rail_captured_guide_study_v4.py
- Validateur : simulation/experiments/mechanical-design/validate_front_arm_twin_rail_captured_guide_study_v4.py
- Finaliseur : simulation/experiments/mechanical-design/finalize_front_arm_twin_rail_captured_guide_study_v4.py
- Rapport consolidé : cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4.json
- Rapport de collisions : cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4_collision_validation.json
- Nomenclature des 48 cassettes/insert : cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4_cassette_schedule.csv
- Rendus : assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v4/deployed.png et stowed.png
- Étude matière recalculée : docs/mechanical/guide-liner-material-screen-v2.md

Les fichiers V1, V2, V3 et V5 restent distincts et non écrasés.

## 3. Sections télescopiques V4

| Étage | Section RHS extérieure (largeur × hauteur × paroi) |
|---|---:|
| Base | 76 × 88 × 4,5 mm |
| Stage 1 | 60 × 72 × 4,0 mm |
| Stage 2 | 47 × 59 × 4,5 mm |
| Stage 3 | 34 × 46 × 4,5 mm |

Les profils sont des sections RHS fermées conceptuelles, deux rails par étage, axes Y = ±40 mm. Les cotes de nesting ont été recalculées récursivement pour loger la tôle support de 1,00 mm et le patin tout en conservant les jeux de fonctionnement nominaux de la V2 :

| Interface | Insert iglide G candidat | Jeu nominal par face |
|---|---:|---:|
| I1 — Base / Stage 1 | 2,0 mm | 0,50 mm |
| I2 — Stage 1 / Stage 2 | 1,2 mm | 0,30 mm |
| I3 — Stage 2 / Stage 3 | 0,7 mm | 0,30 mm |

Chaque insert a une longueur active de 50 mm. L'écartement des stations reste de 100 mm et le recouvrement complet est de 172,368 mm. Le recouvrement géométrique minimum retenu est 150 mm, soit une réserve de 22,368 mm.

La portée nominale reste 563,897 mm ; la course relative de chaque étage est 88,632 mm. Les positions des étages et l'animation de la V2 sont conservées.

## 4. Architecture de cassette

Le modèle comporte 12 ensembles rail/station (3 interfaces × 2 rails × 2 stations). Chacun reçoit les quatre faces de guidage, soit :

| Élément | Quantité par bras |
|---|---:|
| Inserts polymères remplaçables | 48 |
| Tôles support de 1,00 mm | 48 |
| Rails de retenue latéraux | 96 |
| Butées fixes d'insert | 48 |
| Clips d'extrémité à ressort | 48 |
| Oreilles de clip | 96 |
| Vis M3 de cassette | 0 |
| Doublers externes | 0 |

La longueur hors-tout du support est de 62 mm pour un insert de 50 mm, avec 6 mm de prolongement à chaque extrémité. Les lèvres latérales et le clip sont en retrait de 0,15 mm par rapport à la face de glissement afin de ne pas devenir la surface normale de contact avec le rail mobile.

### Méthode de maintenance représentée

1. Décharger le bras et retirer le verrou mécanique de service selon une procédure à définir.
2. Retirer le stage mobile imbriqué pour accéder aux cassettes.
3. Comprimer les deux oreilles du clip à l'aide d'un outil non marquant.
4. Retirer le clip d'extrémité.
5. Faire coulisser l'insert usé hors de son support.
6. Nettoyer et inspecter la tôle support, les lèvres, le clip et la contre-face.
7. Installer un insert neuf et confirmer le verrouillage du clip avant remontage.

Cette procédure est une proposition d'entretien, pas une procédure industrielle approuvée. Les jeux, l'accès à l'outil, la rétention après contamination et le risque de mauvais remontage restent à tester.

## 5. Contre-face acier

Le patin glisse directement sur la face du RHS mobile. Aucune bande rapportée n'est ajoutée : elle consommerait le jeu déjà nécessaire au nesting. La cible de finition de la face acier est Ra = 0,8 µm comme point de départ tiré des recommandations igus pour des coussinets polymères sur arbre acier. Cette référence est indicative pour le couple de glissement mais ne qualifie pas nos patins plats.

La nuance d'acier, la dureté, le traitement de surface, l'épaisseur disponible, la corrosion et l'état de surface final ne sont pas sélectionnés. Ils devront être confirmés par le fournisseur du polymère et par un essai représentatif sur la géométrie plane réelle.

Le matériau des inserts reste igus iglide G (anciennement G300), candidat non approuvé. Les données catalogues de pression et PV sont fondées sur des géométries de bagues, pas sur les patins plats de la V4. Voir l'étude matière séparée.

## 6. Encombrement mesuré et marge restante

Les bornes des maillages mécaniques (cassettes incluses) sont :

| État | Étendue X × Y × Z |
|---|---:|
| Replié | 310 × 160 × 88 mm |
| Déployé | 575,897 × 160 × 88 mm |

Comparaison aux limites nominales de l'enveloppe : largeur Y = 160 mm et hauteur Z = 90 mm.

- Marge latérale Y : 0 mm. La plaque de montage de base atteint déjà la limite de 160 mm.
- Marge verticale Z : 2 mm. Cette marge est avant la fermeture des tolérances de fabrication, de revêtement, d'alignement, de dilatation et de déformation.

La V4 respecte donc mathématiquement la boîte nominale, mais elle ne possède pas de réserve latérale et sa réserve verticale est faible. L'intégration est un point de décision bloquant : si les tolérances et déformations ne tiennent pas dans les 2 mm, il faudra réduire l'enveloppe ou augmenter le volume nominal du robot.

## 7. Dépistage structurel et masse

Les contraintes ci-dessous sont issues du calcul de poutres isolées, avec la charge provisoire de 6,178 kN sur un seul rail, le comparateur S355/FOS2 de 177,5 MPa. Ce ne sont pas des résultats FEA ou une vérification de l'assemblage complet.

| Étage | Contrainte de flexion isolée | Flèche isolée |
|---|---:|---:|
| Base | 98,06 MPa | 1,125 mm |
| Stage 1 | 133,37 MPa | 1,128 mm |
| Stage 2 | 139,13 MPa | 0,728 mm |
| Stage 3 | 155,15 MPa | 0,370 mm |

Le maximum du modèle isolé reste sur Stage 3, à 87,4 % du comparateur. Les soudures des traverses et web, la torsion, les charges excentrées, les interactions d'étages, les flambements locaux/globaux et la fatigue ne sont pas pris en compte.

Masse-proxy calculée par volumes :
- profils RHS : 16,161 kg/bras ;
- traverses, web, plaque de base et éléments de retenue conservés : 1,731 kg/bras ;
- tôles et éléments métalliques de cassette : 1,172 kg/bras ;
- 48 inserts iglide G candidats : 0,241 kg/bras ;
- total acier-proxy + inserts candidats : 19,305 kg/bras, soit 154,44 kg pour huit bras.

Les masses sont des estimations de volumes conceptuels avec densités supposées. Les actionneurs, câbles, soudures, capteurs, visserie hors cassette et matériel non modélisé sont exclus. Les recouvrements d'assemblage peuvent provoquer un léger double comptage.

## 8. Validation géométrique

Blender 5.2.5 a exécuté :

| Vérification | Résultat |
|---|---:|
| Paires rail / patin / composants de cassette | 3 510 |
| Intersections exactes sur ces paires | 0 |
| Paires bossage / cage de retenue | 840 |
| Intersections exactes sur les paires de retenue | 0 |
| Erreur maximale d'alignement des repères | 0,0000149 mm |
| Inserts avec métadonnées iglide G candidat | 48/48 |
| Groupes rail/station de cassette | 12 |

Les interfaces principales ont été vérifiées sur neuf frames (1, 10, 18, 27, 35, 44, 52, 61, 70). La retenue a été vérifiée sur les 70 frames entières. Les assemblages volontairement en contact (tôle support/RHS, lèvres/tôle, clip/rails) ne constituent pas des paires de collision et ne font pas partie d'une validation de résistance.

Cette validation n'est ni continue entre toutes les frames ni structurelle. Elle ne couvre pas le châssis complet, le véhicule, les suspensions, les câbles, les bras voisins ou les déformations.

## 9. Points bloquants avant intégration

1. Dimensionner et tester les cordons de soudure de la tôle support, leur distortion et leur tenue en fatigue.
2. Tester le maintien du clip à ressort en vibration, sous contamination, corrosion et cycles répétés ; définir un contrôle visuel de verrouillage.
3. Valider l'insert iglide G sur patin plat avec igus ou par essai représentatif, contre la nuance et la dureté réelles de la face RHS.
4. Spécifier la dureté, le traitement et le Ra de la contre-face ; mesurer la température des patins en fonctionnement.
5. Fermer la tolérance de nesting avec un budget complet incluant revêtement, planéité, rectitude, désalignement, température et flexion.
6. Récupérer une marge latérale positive et vérifier la marge verticale de 2 mm dans l'intégration complète.
7. Analyser le transfert des efforts dans les traverses, web, tôle support et clips ; les contacts et soudures ne sont pas qualifiés.
8. Dimensionner les verrous d'étages indépendants, les butées, l'actionneur et son limiteur de poussée.
9. Réaliser FEA, essais de glissement/fluage/usure et qualification mécanique représentative avec charges mesurées.

La V4 est une maquette de maintenance et de packaging, pas un dispositif validé pour fabrication ou levage. Aucun véhicule ne doit être levé avec cette architecture à ce stade.


## 10. Addendum V1 — soudures, clip à ressort et tolérances

Le dépistage complémentaire est enregistré dans docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v1.md.

- Avec une gorge de soudure illustrative de 0,70 mm et un comparateur de cisaillement S355/FOS2, deux cordons longitudinaux de 50 mm ne passent pas la sensibilité de glissement sous charge μ=0,30 sur I1/I2 ; ils passent le calcul moyen simplifié sur I3. Ce déplacement sous charge reste interdit. Un cordon périphérique passe le comparateur moyen dans ce modèle, mais n'est pas retenu comme détail avant étude du retrait thermique et des tolérances.
- La géométrie de clip V4 ne définit pas de longueur de poutre élastique ni de véritable encoche d'accrochage. Elle n'est pas validée comme ressort. Candidat analytique : ressort feuille 301 demi-dur, deux doigts 20 × 14 × 0,50 mm, préflèche 0,50 mm et course de libération 0,80 mm. Le modèle de poutre donne environ 10,55 N de précharge totale et 289,5 MPa à la libération maximale, sous le comparateur limite élastique/FOS2 ; ce calcul ne qualifie ni la fatigue ni l'arrachement du crochet.
- Le plus gros insert pèse environ 9,86 g. Le cas hypothétique 20 g × facteur de retenue 4 demande 7,74 N de capacité mécanique de retenue. Les crochets positifs doivent porter cette charge ; la précharge du ressort sert seulement à maintenir le clip engagé.
- Le worst-case EN 10219-2 illustratif donne des jeux négatifs : I1 −0,83 mm ; I2 −0,85 mm ; I3 −0,85 mm. Le tube RHS standard ne permet donc pas de garantir les jeux 0,50/0,30/0,30 mm.
- Une route de précision proposée, avec usinage/rectification après soudage et contrôles dimensionnels, cible ±0,05 mm sur ID hôte et OD enfant, ±0,03 mm sur support et insert et ±0,05 mm de forme/parallélisme résiduel. Le jeu radial minimal calculé serait 0,34 mm à I1 et 0,14 mm à I2/I3. Ces objectifs ne sont pas encore démontrés par un fournisseur.
- Aucun cordon de soudure, clip, encoche ou chaîne de tolérances n'est libéré pour fabrication. La géométrie V4 d'origine n'a pas été modifiée par cette étude analytique.

## Complément de qualification préliminaire

Le dépistage consolidé des soudures, du clip, de l'arrêt axial démontable, des tolérances et de la dilatation est documenté dans docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md. Cette étude ne modifie pas la scène V4 et n'autorise ni fabrication ni levage.


## Addendum — jonctions, ressort et tolérances V2

Le dépistage complémentaire est documenté dans docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md, avec les calculs détaillés dans simulation/results/front_arm_v4_cassette_joint_screen_v2.json et le tableau CSV associé.

Décisions supplémentaires :
- Le clip à ressort de la V4 est une retenue secondaire anti-vibration et de maintenance. Il n'est pas retenu comme arrêt axial opérationnel.
- Le candidat pour l'arrêt axial à vide est un capot démontable avec deux vis M3 classe 8.8 dans des joues latérales de 4 mm, fixées au RHS hôte. Cette solution n'est pas encore modélisée dans la scène et doit être détaillée (filetage, arrachement, prying, fatigue, soudures et accessibilité).
- La route de tolérances demande une reprise/mesure après soudage ; le RHS standard seul ne garantit pas les jeux nominaux de 0,3–0,5 mm.
- Une extrémité flottante du patin est à prévoir pour sa croissance thermique relative à l'acier.

Le choix du code de soudage dépend du joint réel : AWS D1.3/D1.3M:2025 limite l'inclusion explicite des HSS à des parois de moins de 3 mm ; les RHS V4 font 4,0–4,5 mm. AWS D1.1/D1.1M:2025-AMD1 est donc également à examiner par l'ingénieur soudage, sans préjuger du code finalement applicable. Aucun code, WPS/PQR ou calcul de résistance n'est validé par ce dépistage.
