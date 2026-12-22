# Maquette CAO V2 — Rails captifs, traverses, jougs et retenue configurable

Date : 14 décembre 2026
Statut : scène Blender indépendante enregistrée ; validation géométrique échantillonnée sans intersection sur les paires contrôlées ; aucune qualification structurelle.

## 1. Périmètre et séparation des versions

La V2 est construite dans un fichier Blender distinct. Les scènes twin-rail V1 et séquence mécanique V5 sont conservées sans modification. Le constructeur recrée la scène depuis un fichier vide.

- Scène : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v2.blend
- Constructeur : simulation/experiments/mechanical-design/build_front_arm_twin_rail_captured_guide_study_v2.py
- Validateur : simulation/experiments/mechanical-design/validate_front_arm_twin_rail_captured_guide_study_v2.py
- Rapport géométrique : cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2.json
- Rapport de collision : cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2_collision_validation.json
- Rendus : assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v2/deployed.png et stowed.png

## 2. Rails et course

Deux RHS fermés sont montés en parallèle à chaque étage, avec axes à Y = ±40 mm. Les dimensions sont largeur Y × hauteur Z × épaisseur :

| Étage | Section RHS (mm) |
|---|---:|
| Base | 70 × 82 × 4,5 |
| Stage 1 | 56 × 68 × 4,0 |
| Stage 2 | 45 × 57 × 4,5 |
| Stage 3 | 34 × 46 × 4,5 |

Chaque profil mesure 264 mm. Deux stations de guidage espacées de 100 mm utilisent des patins de 50 mm. Les doublures géométriques sont 2,0 mm à I1, 1,2 mm à I2 et 0,7 mm à I3 ; les jeux visés restent 0,5 mm à I1 et 0,3 mm aux interfaces I2/I3.

Les positions de déploiement ont été ajustées pour que le nouveau crosshead de 25 mm de profondeur axiale conserve la portée nominale. Les contrôles Base / Stage 1 / Stage 2 / Stage 3 sont à 0 / −91,632 / −183,265 / −274,897 mm au déploiement. Le mouvement relatif de chaque étage par rapport à son hôte est 88,632 mm depuis la pose repliée. Le recouvrement nominal à extension complète est 172,368 mm, pour 150 mm requis (100 mm d'écartement des stations + 50 mm de longueur de patin), soit 22,368 mm de réserve.

La portée nominale jusqu'à l'extrémité distale est 563,897 mm. Les bornes des maillages mécaniques validées sont :

| État | Étendue X × Y × Z |
|---|---:|
| Replié | 310 × 160 × 82 mm |
| Déployé | 575,897 × 160 × 82 mm |

Ces bornes incluent les crossheads et la plaque de montage ; elles ne représentent pas un contrôle d'intégration dans le châssis du robot ou autour du véhicule.

## 3. Traverses et jougs

Trois traverses distales RHS sont modélisées sur les étages mobiles : section X × Z de 25 × 24 mm, paroi 3 mm, longueur transversale 150 mm. Elles sont positionnées contre les faces terminales des rails. Les joints sont des interfaces conceptuelles : soudures et transfert d'efforts non dimensionnés.

Huit web de liaison (deux par paire de rails, Base comprise) sont modélisés en blocs 26 × 12 × 20 mm aux positions locales X = −180 et −24 mm. Ils pontent l'espace intérieur de 10 mm entre les rails, avec un recouvrement géométrique nominal de 1 mm sur chaque paroi intérieure. Ces pièces représentent une possibilité de synchronisation et de transfert de torsion, pas un joug d'entraînement qualifié.

Important : l'étude analytique précédente de la traverse RHS 25 × 24 × 3 utilisait 80 mm comme portée simplement appuyée entre axes de rails. La pièce CAO s'étend sur 150 mm hors-tout ; les appuis, les porte-à-faux, les assemblages et les efforts réellement transmis ne sont pas suffisamment définis pour appliquer directement le résultat de 75,8 MPa. Une étude spécifique de cette traverse et de ses joints reste requise.

## 4. Enveloppe de retenue configurable

Chaque interface reçoit :
- un bossage annulaire mobile de diamètre extérieur 20 mm et épaisseur 8 mm ;
- un alésage de 10 mm affiché uniquement comme placeholder configurable, non dimensionné ;
- une cage hôte avec deux rails longitudinaux et deux butées de fin de course ;
- deux repères d'alignement pour les poses repliée et déployée.

La cage occupe l'espace central entre les rails. La hauteur de passage géométrique est de 21 mm, ce qui laisse 0,5 mm par face autour du bossage de 20 mm. La longueur de cage est 112,632 mm pour la course relative prévue. Les butées sont des volumes de fin de course, sans capacité d'impact définie.

Aucune broche n'est modélisée. Aucun récepteur de broche, oreilles de clevis, perçages de verrouillage ou procédure de verrouillage manuel ne sont définis. Cette cage guide l'enveloppe de déplacement du bossage ; elle ne constitue pas à elle seule un verrou positif qualifié.

## 5. Masse et dépistage matière

La masse calculée des profils RHS uniquement est de 15,298 kg par bras, soit 122,388 kg pour huit bras. Une estimation des volumes des éléments supplémentaires modélisés (traverses, web de liaison, plaque de base et pièces de cage) ajoute environ 1,731 kg par bras, soit environ 17,029 kg par bras et 136,23 kg pour huit bras. Cette estimation suppose des pièces solides non fusionnées à une densité de 7 850 kg/m³ ; les recouvrements d'assemblage peuvent conduire à un léger double comptage. Doublures de guidage, visserie, cordons de soudure, actionneurs, câbles et autres composants sont exclus du proxy principal. Si l'on applique la matière candidate iglide G à 48 patins (16 par interface), la masse estimée des patins est d'environ 0,229 kg par bras ; le total acier-proxy + patins candidats devient 17,259 kg par bras, soit 138,07 kg pour huit bras. Cette nomenclature reste estimative et les patins ne sont pas approuvés.

Le dépistage isolé des sections RHS conserve l'hypothèse provisoire d'une charge complète de 6,178 kN sur un seul rail, issue du modèle de 420 kg/coin × 1,5. Avec S355/FOS2 comme simple comparateur (177,5 MPa), les contraintes et flèches isolées sont :

| Étage | Flexion isolée (MPa) | Flèche isolée (mm) |
|---|---:|---:|
| Base | 115,30 | 1,419 |
| Stage 1 | 152,46 | 1,365 |
| Stage 2 | 151,42 | 0,820 |
| Stage 3 | 155,15 | 0,370 |

Le maximum est 155,15 MPa, soit environ 87,4 % du comparateur. Ce n'est ni une sélection matière ni une vérification de l'assemblage multi-étages. Les pressions moyennes idéalisées sur les blocs de guidage sont de 6,70 / 6,60 / 6,42 MPa si les deux rails partagent également la réaction, ou environ le double si un seul rail la reprend ; aucun admissible de conception n'est validé pour un patin plat.

La masse du candidat iglide G est estimée à partir du volume des 48 pads de la V2 et de la densité catalogue ; les vis de retenue, éventuels inserts et revêtements sont exclus. Les recouvrements des joints structurels dans l'estimation des composants métalliques peuvent entraîner un léger double comptage.

## 6. Validation géométrique

Le validateur Blender 5.2.5 a effectué :

| Contrôle | Résultat |
|---|---:|
| Paires rail hôte / rail enfant et patins correspondants | 486 |
| Intersections triangulaires sur ces paires | 0 |
| Paires bossage / rails de cage / butées | 840 |
| Intersections triangulaires sur la cage de retenue | 0 |
| Alignement des centres aux repères de fin de course | erreur max. 0,000015 mm |

Les interfaces principales sont échantillonnées sur neuf poses (frames 1, 10, 18, 27, 35, 44, 52, 61 et 70). Le bossage et la cage sont contrôlés sur les 70 frames entières de l'animation. Les paires structurellement jointives (soudures conceptuelles crosshead/rails, web/parois et col de bossage/joug) sont exclues de l'analyse de collision, car elles représentent des surfaces d'assemblage intentionnelles.

Cette validation est géométrique et échantillonnée. Elle ne prouve ni l'absence de collision continue entre frames, ni l'aptitude mécanique des assemblages, ni le dégagement avec le robot complet ou le véhicule.

## 7. Matière candidate des patins

Les 48 objets de guidage de la scène (16 par interface) sont maintenant étiquetés avec le candidat **igus iglide G (anciennement G300)**. Cette étiquette est une métadonnée de pré-sélection, pas une assignation matière approuvée ni une autorisation de fabrication. Le shader Blender reste une visualisation.

Le constructeur annonce pour iglide G une pression statique admissible de 80 MPa à 20 °C, abaissée à 40 MPa à 130 °C, un frottement dynamique sec contre acier de 0,08–0,15, et une limite PV sèche d'environ 0,420 MPa·m/s à 20 °C. Il annonce également 0,7 % d'absorption d'humidité à 50 % HR et 4 % au maximum à saturation. Ces valeurs de catalogue décrivent des bagues lisses, pas les patins plats de cette conception ; leur transfert direct à la géométrie V2 n'est donc pas validé.

Sous la charge service provisoire, la pression moyenne au cas un rail seul est de 13,40 / 13,20 / 12,85 MPa pour I1/I2/I3. Avec seulement 50 % de la surface nominale en contact, elle atteint 26,80 / 26,39 / 25,69 MPa. En appliquant un facteur de comparaison interne 2, cela reste dans le repère de 40 MPa à 20 °C, mais dépasse le repère de 20 MPa correspondant à 130 °C. La température réelle des patins doit donc être mesurée ; le maximum de température du matériau ne doit pas être interprété comme une condition de pression garantie.

Le scénario de glissement à vide (500 N latéraux hypothétiques, μ = 0,30, axe à 5°, course en 2 s) donne un PV de 0,0655 MPa·m/s au cas I1 un rail seul, soit 15,6 % du repère PV constructeur. Le calcul utilise la vitesse de pointe et une pression moyenne sur une aire projetée idéale ; ce résultat ne qualifie pas l'usure, les températures ni une semelle plate.

Le contre-matériau est laissé ouvert, mais il devra être une contre-face acier résistante à l'usure et à la corrosion, avec dureté et état de surface confirmés par igus pour la charge réelle. Le fabricant indique que l'usure augmente sur les arbres trop tendres lorsque la charge augmente. L'absorption d'humidité et le jeu de montage doivent également être vérifiés dans l'environnement réel.

Masse candidate des patins : 0,229 kg par bras (I1 0,135 kg, I2 0,065 kg, I3 0,029 kg), calculée à partir des volumes des objets de guidage et de la densité catalogue 1,45 g/cm³. Les vis de fixation, retenues mécaniques, revêtements, tolérances, fluage et usure restent à dimensionner.

Référence détaillée : docs/mechanical/guide-liner-material-screen-v1.md.

Sources constructeur :
- iglide G : https://www.igus.com/plastic-bearings/resources/iglide-material-g300
- pression de surface des bagues iglide : https://www.igus.com/plastic-bearings/resources/plain-bearings-iglide-plastic-bushings-pressure-ca

## 8. Points bloquants avant intégration

1. Dimensionner les soudures et liaisons des traverses distales et des web de liaison.
2. Définir un véritable joug d'entraînement/synchronisation et son chemin d'effort.
3. Interdire le mouvement télescopique dès qu'une charge véhicule est détectée ; le déploiement et la rétraction se font à vide.
4. Compléter le dépistage paramétrique d'actionnement dans docs/mechanical/twin-rail-v2-actuator-force-screen-v1.md et obtenir la poussée maximale/stall, la vitesse et le cycle de service du candidat actionneur.
5. Concevoir les récepteurs de verrouillage et dimensionner la broche en cisaillement, flexion, matage, section nette et arrachement au bord.
6. Dimensionner les butées et leur absorption d'énergie, y compris le défaut de commande et la poussée stall limitée.
7. Qualifier les liners (pression, fluage, usure, température, lubrification et contamination).
8. Fermer les tolérances de fabrication/alignement et contrôler la rectitude des profils.
9. Analyser la raideur multi-étages, la torsion, le flambement, la fatigue, les concentrations de contrainte et les charges excentrées.
10. Réaliser une intégration complète avec châssis, suspensions, pneus, câbles, autres bras et véhicule, puis une qualification FEA/physique appropriée.

**Interdiction de fabrication ou d'utilisation pour soulever un véhicule à ce stade.** La V2 est une maquette de disposition et de cinématique, pas un dispositif de levage homologué.
