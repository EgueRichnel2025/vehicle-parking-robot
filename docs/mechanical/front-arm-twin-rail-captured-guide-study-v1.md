# Étude CAO V1 — Bras télescopique à deux rails captifs

Date : 14 décembre 2026
Statut : maquette CAO indépendante générée ; validation géométrique échantillonnée ; aucune qualification structurelle.

## 1. Objectif et séparation de versions

Cette étude matérialise dans une nouvelle scène Blender le concept retenu après la comparaison des architectures de guidage captif. Elle ne modifie pas la scène de séquence V5. Le nouveau fichier est créé depuis une scène Blender vide, avec ses propres collections, contrôles d'étage et matériaux de présentation.

Le concept utilise deux profils RHS fermés et parallèles par étage, trois interfaces télescopiques, des blocs de guidage opposés haut/bas et des blocs latéraux. Les blocs verts sont des volumes de liner conceptuels ; aucun matériau de palier n'est encore sélectionné.

## 2. Architecture géométrique

| Élément | Dimensions nominales |
|---|---:|
| Nombre de rails par étage | 2 |
| Entraxe des deux rails | 80 mm |
| Largeur extérieure maximale du groupe de rails | 150 mm |
| Largeur de la traverse distale | 160 mm |
| Longueur de chaque profil | 264 mm |
| Longueur des blocs de guidage | 50 mm |
| Écart entre centres des deux stations | 100 mm |
| Recouvrement à pleine extension | 165,368 mm |
| Course de translation de chaque étage | 98,632 mm |
| Portée nominale du bras depuis le repère de base | 563,897 mm |

Le recouvrement minimal géométrique nécessaire pour des blocs de 50 mm séparés de 100 mm est 150 mm. La maquette conserve environ 15,368 mm de réserve de recouvrement.

Les rails sont disposés à Y = −40 mm et +40 mm. À chaque interface, chaque rail possède deux stations, chacune avec des faces de guidage supérieure et inférieure et des faces latérales opposées. La capture haut/bas représente le mécanisme permettant de reprendre les deux sens de réaction verticale.

## 3. Sections proposées

| Étage | RHS largeur Y × hauteur Z × épaisseur |
|---|---:|
| Base | 70 × 82 × 5 mm |
| Étage 1 | 56 × 68 × 4,5 mm |
| Étage 2 | 45 × 57 × 4,5 mm |
| Étage 3 | 34 × 46 × 5 mm |

Jeux nominaux après insertion des liners :
- Interface I1 : 0,50 mm par face en Y et en Z.
- Interfaces I2 et I3 : 0,30 mm par face en Y et en Z.

Ces valeurs sont des jeux géométriques nominaux seulement. Elles ne prennent pas en compte les tolérances de fabrication, revêtements, défauts de rectitude, dilatation thermique, poussières, lubrification ou déformation sous charge.

## 4. Encombrement mesuré dans Blender

Les bornes sont issues des sommets des maillages mécaniques, pas d'une estimation du paquet :

| État | Bornes X (mm) | Bornes Y (mm) | Bornes Z (mm) | Étendue X × Y × Z (mm) |
|---|---:|---:|---:|---:|
| Replié | [−277 ; 12] | [−80 ; 80] | [−41 ; 41] | 289 × 160 × 82 |
| Déployé | [−563,897 ; 12] | [−80 ; 80] | [−41 ; 41] | 575,897 × 160 × 82 |

Bornes XYZ exactes enregistrées dans le rapport JSON de validation. La portée nominale de 563,897 mm se mesure de l'origine du profil de base jusqu'à la face extrême de la traverse distale ; la largeur totale en X inclut aussi la plaque de montage racine. L'estimation précédente de 277 mm pour le paquet replié a été remplacée par la mesure des maillages : 289 mm.

## 5. Dépistage analytique de flexion

Base de charge provisoire, conservée pour comparer les solutions :
- 420 kg par coin de roue issus de l'hypothèse du modèle V10 ; aucune mesure physique.
- Multiplicateur de dépistage : 1,5.
- Cas conservateur : une semelle et un rail isolé reprennent la charge calculée de 6,178 kN.
- Comparaison matière seulement : S355, E = 210 GPa, Fy = 355 MPa, FOS de comparaison = 2, donc contrainte comparative 177,5 MPa.

| Étage | Contrainte de flexion isolée (MPa) | Flèche de poutre isolée (mm) | Masse des deux rails (kg) |
|---|---:|---:|---:|
| Base | 105,80 | 1,302 | 5,886 |
| Étage 1 | 138,75 | 1,242 | 4,290 |
| Étage 2 | 151,42 | 0,820 | 3,469 |
| Étage 3 | 144,76 | 0,345 | 2,901 |

Les contraintes isolées sont sous le repère comparatif S355/FOS2. Cela ne prouve pas que l'assemblage télescopique complet résiste à la charge : les profils ne sont pas des poutres encastrées indépendantes dans la machine réelle, les réactions et rigidités des trois interfaces se couplent, et la raideur des joints n'est pas connue.

La masse des huit profils (deux rails × quatre étages) est d'environ 16,546 kg par bras, soit 132,368 kg pour huit bras, profils uniquement. Traverses, attaches, patins, actionneurs, axes, câblage et carters ne sont pas inclus. Cette masse est élevée et doit être traitée comme un problème d'optimisation avant de poursuivre.

## 6. Réactions idéalisées sur les blocs de guidage

Pour le cas où une seule semelle reprend le coin de roue, avec 6,178 kN et 100 mm entre stations :

| Interface | Réaction totale par station (kN) | Pression moyenne si les deux rails partagent également (MPa) | Pression moyenne si un rail reprend tout (MPa) |
|---|---:|---:|---:|
| I1 Base / Étage 1 | 34,84 | 6,70 | 13,40 |
| I2 Étage 1 / Étage 2 | 27,05 | 6,60 | 13,20 |
| I3 Étage 2 / Étage 3 | 19,27 | 6,42 | 12,85 |

Ces pressions sont des moyennes de demande calculées sur la surface nominale d'un bloc actif de chaque rail. Elles ne sont ni les contraintes de contact locales ni des admissibles. Le matériau des liners, sa tenue à la compression/au fluage, l'arête de contact et le partage de charge entre rails doivent être déterminés.

## 7. Validation géométrique

Le validateur Blender effectue cinq coupes temporelles (frames 1, 18, 35, 52 et 70) :
- trois interfaces ;
- deux rails par interface ;
- comparaison RHS hôte / RHS enfant ;
- comparaison RHS enfant / blocs de guidage de l'hôte correspondants.

Résultat : 270 comparaisons de paires, zéro candidat BVH et zéro intersection triangle-triangle exacte.

Cette validation est limitée aux interfaces correspondantes et aux cinq poses échantillonnées. Les traverses sont volontairement jointives avec les extrémités des rails et exclues de ce test de collision. Les mouvements continus entre échantillons, les collisions entre étages non correspondants, les autres bras, le véhicule, la suspension, le châssis, les câbles et les actionneurs ne sont pas vérifiés.

## 8. Limites de conception restantes

1. Les traverses distales des trois étages mobiles sont des concepts de joints bout à bout ; les soudures, leur géométrie, leur dimensionnement et leur fatigue ne sont pas conçus.
2. Aucun joug proximal ni liaison d'entraînement ne synchronise encore chaque paire de rails mobiles. Le chemin de torsion, le maintien parallèle et la répartition réelle de charge entre les deux rails restent indéterminés.
3. Les guides, liners et butées n'ont pas de matière admissible ni de durée de vie assignées.
4. Aucune analyse cumulée de flèche multi-étage, torsion, cisaillement, flambement local/global, fatigue, concentration de contrainte, assemblage ou efforts d'actionnement.
5. Aucune intégration ni vérification d'enveloppe contre la Hyundai Elantra, sa suspension, le châssis du robot, les pneus, les autres bras, les câbles et les composants terminaux.
6. Les charges réelles par essieu/coin, GVWR/GAWR et la pression admissible du flanc de pneu restent à relever ou à mesurer.

Cette maquette est un support d'architecture et de discussion, pas un plan de fabrication. Elle ne doit pas servir à lever un véhicule ni à définir une charge admissible.

## 9. Fichiers

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_twin_rail_captured_guide_study_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_twin_rail_captured_guide_study_v1.py`
- Scène Blender : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend`
- Rapport : `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1.json`
- Collision validation : `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1_collision_validation.json`
- Rendus : `assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v1/deployed.png` et `stowed.png`


## 9. Mesure exacte de l'enveloppe et seconde validation

Après génération finale de la scène, le validateur Blender a calculé les boîtes englobantes à partir des sommets des maillages mécaniques, crossheads et plaque de montage inclus :

| État | Min X / Y / Z (mm) | Max X / Y / Z (mm) | Étendue X × Y × Z |
|---|---|---|---|
| Replié, frame 1 | −277 / −80 / −41 | 12 / 80 / 41 | 289 × 160 × 82 mm |
| Déployé, frame 70 | −563,897 / −80 / −41 | 12 / 80 / 41 | 575,897 × 160 × 82 mm |

La première estimation de 277 mm sur X correspondait à la coordonnée du bord distal sans inclure l'étendue complète jusqu'à la plaque de montage. Elle est remplacée par l'étendue mesurée de 289 mm. La portée nominale de sortie reste 563,897 mm entre le repère de la base et le plan distal du crosshead.

Deux diagnostics d'interfaces sont conservés : le contrôle dense sur 36 frames et 1 944 paires (216 recouvrements AABB, zéro candidat BVH, zéro intersection triangulaire) et le contrôle de reproductibilité après reconstruction sur les cinq frames 1, 18, 35, 52 et 70 (270 paires, zéro candidat BVH, zéro intersection exacte). Le rapport reproductible courant est `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1_collision_validation.json`. Le rapport dense complémentaire est `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1_validation.json`.

Cette mesure porte sur les maillages de la maquette indépendante, pas sur le gabarit disponible du robot complet. Elle ne prouve donc pas que le bras rentre dans l'enveloppe du véhicule ou dans le châssis existant.

## 10. Dépistage séparé des traverses et broches — V1

Une étude analytique indépendante compare six traverses RHS sur 80 mm et 36 combinaisons effort/diamètre pour une broche de retenue. Le RHS 25×24×3 mm présente 75,8 MPa de flexion et 0,0160 mm de flèche sous 6,178 kN dans le modèle simplifié de poutre simplement appuyée. Pour la broche, le diamètre calculé en double cisaillement idéal sous 6,178 kN est 8,59 mm avec le comparateur indicatif retenu; cette valeur n'intègre pas la flexion, le matage, l'arrachement au bord ni le choc.

Aucun diamètre de broche n'est choisi, car la poussée maximale/stall de l'actionneur n'est pas connue et les joues de retenue ne sont pas définies. Voir docs/mechanical/crosshead-and-retention-pin-screen-v1.md et les résultats sous simulation/results/crosshead_and_retention_pin_screen_v1.*. Ce dépistage ne valide ni la structure complète ni un usage de levage.
