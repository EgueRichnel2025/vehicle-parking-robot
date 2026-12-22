# Chariot transversal Y100 du levage vertical V5 — concept de packaging V1

**État : concept géométrique construit et contrôlé sur 412 poses discrètes. Aucune architecture mécanique sélectionnée.**

## Objet de l'itération

Le dépistage précédent a retenu l'orientation transversale Y100 comme meilleur comparateur de packaging parmi les scénarios testés. Cette itération remplace, dans une scène Blender dérivée, l'ancien ensemble de guidage à entraxe 30 mm par une paire de rails proxy espacés de 100 mm, deux blocs de guidage, une traverse mobile, deux montants de liaison au porte-pivot et une zone de passage pour la vis centrale.

La scène d'origine **front_arm_v5_vertical_lift_carriage_v1.blend** n'est pas écrasée. Le nouveau modèle est enregistré dans un fichier distinct.

## Implantation nominale

Toutes les coordonnées ci-dessous sont des coordonnées monde nominales issues de la CAO existante ; elles ne sont pas des mesures physiques.

| Élément | Dimensions / position nominale | Rôle |
|---|---:|---|
| Rails A/B | 20 × 20 mm, Z56–140 mm | Enveloppes de packaging uniquement |
| Centres rails | X = −1099 mm ; Y = −170 et −70 mm | Entraxe transversal 100 mm |
| Pieds adaptateurs | 22 × 24 × 8 mm ; Z48–56 mm | Transition géométrique vers la traverse CAO |
| Blocs mobiles | 34 × 34 × 16 mm ; fenêtre 21 × 21 mm | Enveloppes génériques autour des rails |
| Traverse mobile | 52 × 128 × 8 mm | Relie les deux blocs et reçoit les deux montants |
| Fenêtres de traverse | 21,5 × 21,5 mm | Passage nominal des rails |
| Passage vis | Ø6,6 mm | Alignement avec le proxy de vis centrale |
| Montants A/B | 12 × 6 × 22 mm chacun | Liaison conceptuelle au porte-pivot |
| Bloc écrou / cale | 10 × 10 × 8 mm / 12 × 12 × 2 mm | Enveloppes de liaison à la vis |

Le plan supérieur nominal de la traverse châssis **Front_Compact_v2_deployed_06** est à Z≈48 mm. Les pieds adaptateurs commencent à Z48 et se terminent à Z56 : la marche géométrique entre la traverse et le pied du rail vaut donc 8 mm. En projection XY, environ 99,9995 % de l'empreinte de chaque pied recouvre le bloc CAO de la traverse, et chaque empreinte rail 20 × 20 mm tient dans son pied 22 × 24 mm.

Ce recouvrement reste une relation géométrique avec un solide CAO de présentation. La vraie section de traverse, son épaisseur, sa matière, les soudures/perçages permis et sa capacité ne sont pas connues. Le pied ne constitue donc pas encore un sous-châssis ni un chemin de charge.

## Liaison au porte-pivot

La plaque porte-pivot existante présente un plan supérieur nominal à Z60 mm. Deux montants 12 × 6 × 22 mm sont placés sur ses bords latéraux, puis viennent au contact de la face inférieure de la traverse mobile à Z82 mm.

Le contrôle AABB conserve un écart nominal de 1 mm selon X et 2 mm selon Y entre les montants et le bossage central. Cette vérification ne démontre ni la qualité de contact, ni la résistance des montants, ni la tenue des attaches. Les interfaces sont des faces en contact sans vis, goussets, cordons, tolérances ou calcul de joint.

La traverse fait 52 × 128 × 8 mm dans cette maquette et possède deux ouvertures pour les rails ainsi qu'un passage central Ø6,6 mm pour le proxy de vis. Ces dimensions sont des choix de disposition et ne sont pas dimensionnées en rigidité, résistance, flambement ou fatigue.

## Mouvement, guidage et verrouillage

Les deux blocs suivent le degré de liberté Z existant du contrôleur **Front_Left_Lift_Control_V5**. La rotation de lacet reste distincte et continue d'être commandée par **Front_Left_Yaw_Control_V5**. Les guides sont représentés par des enveloppes 20 × 20 mm et des blocs génériques 34 × 34 × 16 mm avec des fenêtres carrées 21 × 21 mm ; aucun rail profilé ni patin fournisseur n'est choisi.

Le proxy de vis centrale reste lisse, Ø6 mm, sans filet, sans palier de butée, moteur ou réducteur modélisé. La petite cale d'écrou ne constitue pas une définition de l'engagement fileté ou de l'anti-retour.

Quatre repères vides sont présents dans la scène :
- deux zones potentielles de verrouillage positif statique de service, une par côté ;
- deux zones de principe pour une protection anti-chute indépendante sur toute la course.

Ces repères ne sont ni des pièces ni des solutions. Aucun verrou de service n'est dimensionné, et aucun mécanisme de protection sur toute la course n'est défini. Un frein moteur seul ne doit pas être traité comme substitut à ces fonctions indépendantes.

## Vérifications exécutées

Le constructeur réalise les contrôles sur le modèle en mémoire avant de sauvegarder la nouvelle scène. Un second script rouvre le fichier Blender résultant et refait les contrôles à partir des données enregistrées.

| Contrôle | Résultat |
|---|---:|
| États de levage | 37 |
| États de lacet | 91 |
| États de rangement | 15 |
| États d'extension télescopique | 127 |
| États d'alignement vertical de l'embout | 14 |
| États de déploiement de l'embout | 91 |
| États de descente de l'embout | 37 |
| Total des états vérifiés | **412** |
| Intersections triangulaires mobile / scène fixe | **0** |
| Intersections triangulaires mobile / bras mobile | **0** |
| Maillages mobiles fermés, connexes et manifold | **7/7** |

Le test mobile/bras mobile exclut la plaque porte-pivot comme paire de collision, car les deux montants doivent précisément venir en contact avec cette plaque. Le bossage reste une géométrie obstacle et conserve les jeux AABB indiqués plus haut. Les fenêtres de rails dans les blocs sont des ouvertures de passage : les enveloppes de rails ne sont donc pas traitées comme des solides en collision avec le volume des blocs.

Les 412 états restent un échantillonnage discret. Il ne démontre pas l'absence de collision entre les états, sous déformation, avec jeux de fabrication, ou pendant un mouvement chargé.

## Décision et portes restantes

**Décision : conserver Y100 comme comparateur de packaging uniquement. Ne pas le présenter comme architecture mécanique validée.**

Avant toute suite de conception, il faut obtenir la métrologie réelle du châssis et des interfaces, confirmer les zones d'attache et les charges, choisir des rails/patins réels avec leurs ratings et conditions de montage, puis concevoir le sous-châssis, les attaches, la transmission et les deux fonctions indépendantes de verrouillage/protection. Le chemin de charge et le pivot doivent ensuite être revus par calculs de résistance et de rigidité appropriés.

Aucun calcul de capacité, de résistance, de fatigue ou de flambement n'est fourni ici. Aucune FEA, fabrication, mouvement sous charge ou levage de véhicule n'est autorisé par ce concept.

## Fichiers

- Constructeur Blender : simulation/experiments/mechanical-design/build_front_arm_v5_y100_transverse_carriage_concept_v1.py
- Validateur Blender indépendant : simulation/experiments/mechanical-design/validate_front_arm_v5_y100_transverse_carriage_concept_v1.py
- Rapport du constructeur : cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json
- Rapport de validation indépendante : cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1_validation.json
- Scène Blender distincte : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend
- Rendu : assets/renders/front_arm_v5_y100_transverse_carriage_concept_v1/y100_transverse_carriage.png
- Schéma : assets/diagrams/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.svg
- Tests : tests/test_front_arm_v5_y100_transverse_carriage_concept_v1.py
