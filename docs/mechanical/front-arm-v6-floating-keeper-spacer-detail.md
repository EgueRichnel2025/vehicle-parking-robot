# Détail V6 — retenue flottante par entretoise et rondelle

**Date :** 14 décembre 2026
**Statut :** étude CAO indépendante, contrôle géométrique échantillonné réussi ; conception non qualifiée pour fabrication.

## 1. Objet et périmètre

La V6 reprend le détail I1 de la V5 dans une nouvelle scène Blender indépendante. Elle traite le point bloquant identifié en V5 : les vis M3 ne doivent pas serrer directement les pattes du capot, sinon le frottement de serrage peut supprimer le flottement axial.

La scène est un détail local en coupe du RHS hôte, pas le robot complet. Le toit du RHS est masqué dans cette représentation pour rendre le guide visible ; aucune découpe de production du tube n'est définie. La V4, la V5 et leurs scènes sources restent conservées.

## 2. Principe de retenue retenu pour l'étude

Chaque vis M3x8 traverse une rondelle et une entretoise tubulaire. En serrant la vis, l'effort de serrage passe par la rondelle, l'entretoise puis la joue fixe de 4 mm. La patte du capot est autour de l'entretoise, dans une lumière oblongue ; elle n'est donc pas prise dans la pile de serrage nominale.

| Élément | Géométrie nominale |
|---|---:|
| Patte du capot | épaisseur 3,00 mm |
| Lumière oblongue | 4,70 × 4,20 mm |
| Entretoise tubulaire | Ø extérieur 4,00 mm ; alésage Ø3,20 mm ; longueur 3,20 mm |
| Rondelle de retenue | Ø extérieur 6,00 mm ; alésage Ø3,20 mm ; épaisseur 0,80 mm |
| Vis candidate | M3 × 8, classe 8.8, proxy entièrement fileté |
| Joue fixe | épaisseur 4,00 mm |

La vis et l'entretoise sont deux pièces distinctes. L'entretoise est immobilisée axialement par la vis ; la patte du capot coulisse autour de son diamètre extérieur et reste retenue sous la rondelle.

## 3. Jeux et course

- Jeu radial nominal entre entretoise Ø4,00 et lumière de 4,20 mm : **0,10 mm par côté**.
- Jeu axial nominal entre l'entretoise de 3,20 mm et la patte de 3,00 mm : **0,20 mm**. La rondelle prend appui sur l'entretoise, pas sur la patte.
- Course géométrique nominale autour de l'entretoise : (4,70 − 4,00) / 2 = **±0,35 mm**.
- Course de service retenue dans l'étude : **0 à +0,25 mm vers l'extérieur (+X)** ; la réserve géométrique nominale au bout de lumière est de 0,10 mm.
- La rondelle Ø6,00 mm recouvre nominalement la largeur de lumière de 0,90 mm par côté. À la limite +0,25 mm, le recouvrement axial nominal au bout de lumière est de 0,40 mm.

La croissance différentielle du patin, reprise du dépistage V4/V2 pour un insert candidat iglide G de 50 mm à +40 °C, est de **0,156 mm**. La marge à l'intérieur de la course de service de 0,25 mm est donc **0,094 mm**. Le matériau reste candidat non approuvé ; humidité, fluage, état de surface et température réelle ne sont pas intégrés.

## 4. Contrôle de sensibilité aux tolérances — objectifs uniquement

Un empilement cible a été ajouté au validateur, sans prétendre représenter la capacité d'un atelier : lumière ±0,05 mm, diamètre extérieur d'entretoise ±0,02 mm, longueur d'entretoise ±0,02 mm, épaisseur de patte ±0,05 mm et diamètre extérieur de rondelle ±0,10 mm.

| Vérification à l'empilement cible | Minimum estimé |
|---|---:|
| Jeu radial entre lumière et entretoise, par côté | 0,065 mm |
| Course géométrique disponible dans chaque sens | 0,315 mm |
| Réserve au-dessus de la course opérationnelle +0,25 mm | 0,065 mm |
| Jeu axial entre entretoise et patte | 0,130 mm |
| Recouvrement latéral rondelle/lumière, par côté | 0,825 mm |
| Recouvrement au bout de lumière à +0,25 mm | 0,325 mm |

Tous les jeux calculés restent positifs dans cet empilement proposé. Ces valeurs sont des **objectifs de tolérancement à confirmer par l'atelier**, pas des tolérances normatives ni des capacités mesurées. Les bavures, revêtements, ovalisation, parallélisme, planéité, compression et usure ne sont pas modélisés.

## 5. Pile de vis et limites de filetage

Avec une vis de longueur sous tête 8,00 mm, une entretoise de 3,20 mm et une rondelle de 0,80 mm, il reste géométriquement **4,00 mm** dans la joue de 4,00 mm ; la pointe est alignée sur la face intérieure théorique de la joue, sans pénétrer dans le volume du RHS dans le modèle nominal.

Ce contrôle est géométrique seulement. Il ne démontre pas la résistance du taraudage, la longueur de filet réellement utile après chanfrein et sortie de taraud, la précharge, le desserrage, la fatigue, le matage, le prying ou la résistance locale de la joue. La nuance des entretoises, leur dureté, leur résistance à l'écrasement et leur protection anticorrosion restent à spécifier.

Le dépistage V4/V2 antérieur (utilisation comparative de cisaillement M3 65,8 % et matage de joue 28,8 % sur I1) n'est pas une qualification de cette nouvelle pile entretoise-vis. Il faut refaire le calcul avec la géométrie réelle, la flexion de la vis sur le stand-off et les efforts de contact en bout de lumière.

## 6. Vérifications Blender

Le constructeur V6 a produit une scène et deux rendus. Le validateur indépendant contrôle les objets triangulés aux positions de capot neutre, +0,156 mm et +0,25 mm.

| Contrôle | Résultat |
|---|---:|
| Paires Stage 1 / composants et capot | 69 |
| Paires capot / composants fixes sur 3 états | 270 |
| Candidats de paires de triangles BVH pour capot/fixes | 862 |
| Pénétrations détectées | **0** |
| Enveloppes d'accès outil contrôlées | 2 |
| Obstructions d'accès | **0** |
| Jeu tube/patin | 0,50 mm |
| Jeu tube/capot | 0,50 mm |
| Dégagement capot/support | 0,20 mm |

Les 862 candidats BVH sont des paires de triangles examinées, pas 862 collisions. Les trois positions sont discrètes ; ce n'est pas une preuve de mouvement continu, de comportement sous charge ou de tolérances réelles.

## 7. Maintenance

La procédure reste une intervention à l'arrêt et télescope déchargé : retirer le Stage 1, déposer les deux vis M3, retirer les rondelles/entretoises et le capot, puis extraire l'insert en +X. La course d'extraction calculée reste de 56 mm pour un couloir représenté de 60 mm, soit 4 mm de réserve géométrique ; le dégagement latéral nominal est de 5,5 mm par côté.

Le remplacement n'est pas possible dans la configuration opérationnelle assemblée. L'effort d'extraction, le glissement sous le débord du support, l'accès réel à l'outil, la contamination et les cycles de maintenance doivent être vérifiés sur maquette.

## 8. Limites et conditions avant fabrication

- Mesurer les dimensions et la masse réelles ; recalibrer l'actionnement avec la masse V4 et les patins réels.
- Dimensionner les vis, le taraudage, les entretoises, rondelles, joues, paroi RHS et assemblages soudés ; vérifier aussi la flexion due au déport, les chocs en bout de lumière, le desserrage et la fatigue.
- Définir matériaux, états de surface, tolérances, protections anticorrosion, procédure de serrage et contrôle de déplacement libre après serrage.
- Vérifier les tolérances après soudage/usinage et réaliser une maquette instrumentée : couple de serrage, effort de glissement, course, répétabilité, vibrations, contamination et maintenance.
- Qualifier les soudures et réaliser les calculs structurels/essais de sécurité du bras complet.

Aucune FEA, qualification de soudure, preuve de charge, endurance, prototype ni essai physique n'a été réalisé. Le mouvement du télescope sous charge véhicule reste interdit. **Ne pas fabriquer ni utiliser le bras pour lever un véhicule sur la base de cette étude.**

## 9. Livrables

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v6_floating_keeper_spacer_detail.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v6_floating_keeper_spacer_detail.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v6_floating_keeper_spacer_detail.blend`
- Rapports : `cad/reports/robot/front_arm_v6_floating_keeper_spacer_detail.json` et `cad/reports/robot/front_arm_v6_floating_keeper_spacer_detail_validation.json`
- Rendus : `assets/renders/front_arm_v6_floating_keeper_spacer_detail/isometric_keeper_detail.png` et `external_cheeks_and_fasteners.png`


## Addendum — dépistage structurel de la liaison V6

Le dépistage indépendant `front-arm-v6-keeper-joint-strength-screen-v1.md` a examiné la barre transversale, les M3, les entretoises, les joues, les lumières et un groupe de soudure hypothétique. Résultat : **V6 non passée structurellement**. La barre 1,5 × 1,8 mm dépasse le comparateur S355/FOS2 de 66,7 fois même sous charge uniformément répartie de 1,229 kN sur sa portée libre de 52 mm ; les entretoises OD4/ID3,2 échouent en flexion si un côté prend toute la charge et en compression sous une précharge illustrative ; une joue de 4 mm échoue sous charge excentrée à un seul côté. La sensibilité d'actionnement antérieure de 2,176 kN aggrave les résultats. La validation géométrique V6 ne doit pas être interprétée comme une validation de résistance. Voir le rapport JSON/CSV et le journal technique.


## Addendum — architecture V7 retenue

Le détail de manchon M4/contre-alésage présenté comme étape intermédiaire n'est pas retenu comme architecture de référence. La sélection V7 compare les deux chemins d'effort et retient le capot en L à âme profonde avec vis épaulées ISO 7379 DS6.5/M5. Voir `front-arm-v7-keeper-architecture-selection-v1.md` pour les calculs, les contrôles, les sources et les conditions avant fabrication.
