# Front-left arm deployment sequence V5 — guided four-stage telescope

## Architecture

Four nested 186 mm U-channel sections preserve the 563.897 mm deployed reach while increasing the engagement overlap to 60 mm per interface. Retracted start offsets are 0, −3, −6 and −9 mm, giving a 195 mm package. Deployed starts are 0, −126, −252 and −378 mm. Each moving stage travels 123 mm relative to its host.

## Guide interfaces

Each nested interface has two longitudinal guide stations at host-local X = −173 and −139 mm. Four POM side pads are installed per interface (two stations on each cheek), with 18 mm longitudinal length. Two POM floor pads per interface are centred on Y = 0 at the same X stations; each is 18 × 14 × 0.58 mm. The moving floor has 0.05 mm nominal clearance above the pads; the pad underside has 0.02 mm relief above the host floor.

| Interface | Side gap per side before pad | POM side-pad thickness | Residual running clearance |
|---|---:|---:|---:|
| Base → Stage 1 | 2.00 mm | 1.70 mm | 0.25 mm |
| Stage 1 → Stage 2 | 2.40 mm | 2.10 mm | 0.25 mm |
| Stage 2 → Stage 3 | 2.60 mm | 2.30 mm | 0.25 mm |

The side-pad retainer heads are 3.2 mm diameter × 0.30 mm thick and finish flush with the outer face of each host cheek. The floor-pad retainers are low-profile and contained within the POM pads. This keeps the nested side-clearance envelope free of protruding screw heads.

## Retention and travel stops

Each moving stage has a Ø4 mm underside retention stud running through a 131 × 5.2 mm longitudinal slot in its host floor. An Ø8 × 0.30 mm washer captures the stud below the floor with 0.05 mm nominal vertical clearance. The stud centre moves from host-local X = −63 mm (stowed) to −186 mm (fully extended). The slot runs from X = −190 to −59 mm, leaving 2 mm emergency overtravel at both ends and 0.60 mm radial clearance on each side of the stud.

The three retention lanes are staggered laterally to prevent the captured studs from colliding: I1 at Y = +16 mm, I2 at Y = −12 mm, and I3 at Y = +10.5 mm. The floor pads are centred at Y = 0 to leave those lanes clear.

## Positive locking

Each interface uses two removable transverse indexing pins, one per cheek: Ø3 mm pins in Ø3.5 mm bores (0.25 mm radial clearance). The fixed host bore is at X = −156 mm. The moving child stage has holes at local X = −153 mm (stowed) and −30 mm (deployed). This aligns the holes at both endpoints because the stage-to-host offsets are −3 and −126 mm.

The pins are manually withdrawn before the stage moves and reinserted when the corresponding end position is reached. The animation hides each pin during travel and shows it at the indexed endpoints; it does not represent an operator, sensor or powered actuator.

Twelve endpoint shaft checks (three interfaces × two sides × two states) confirm a maximum X/Z alignment error of 0.000098 mm, 0.25 mm nominal radial clearance and sufficient shaft reach through the host wall, child wall and lock bosses. These are geometric fit checks, not shear or fatigue calculations.

## Motion sequence

| Frame | Phase | Stage starts (mm) | Lock state |
|---:|---|---|---|
| 1 | Stowed | −3 / −6 / −9 | I1, I2, I3 engaged |
| 16 | Raised | −3 / −6 / −9 | All engaged |
| 34 | Pivoted 90° | −3 / −6 / −9 | All engaged |
| 40 | Tip stow slide retracted | −3 / −6 / −9 | Ready to extend |
| 46 | Stage 1 extended | −126 / −129 / −132 | I1 engaged |
| 58 | Stage 2 extended | −126 / −252 / −255 | I2 engaged |
| 70 | Fully extended | −126 / −252 / −378 | I3 engaged; 60 mm overlap each |
| 72 | Tip vertical alignment | Terminal raised 13 mm from compacted datum | — |
| 76 | Tip unfolded | V6 shoe shown at terminal | — |
| 158 | Contact position | 36 mm local shoe drop | — |

## Collision and fit validation

The updated validator screens each moving member against static vehicle obstacles using BVH candidate generation and exact triangle–triangle SAT tests. It also checks each child-stage assembly against its host-stage assembly at every sampled telescope position, including the channels, POM pads, pad retainers, retention studs/washers and lock bosses.

| Validation | Samples/checks | Exact intersections |
|---|---:|---:|
| Lift | 37 | 0 |
| Yaw, 0–90° | 91 | 0 |
| Tip stow slide | 15 | 0 |
| Telescope extension | 127 | 0 |
| Tip vertical alignment | 14 | 0 |
| Tip unfold | 91 | 0 |
| Tip drop | 37 | 0 |
| Static-obstacle phase samples | 412 | 0 |
| Interstage: 3 interfaces × 127 states | 381 pair checks | 0 |

The 12 lock-pin endpoint states are checked dimensionally. The existing pivot block Front_Compact_v2_deployed_35 is the sole static-object exclusion because it is the intentional bolted mounting interface.

## Stowed envelope

| Axis | Min (mm) | Max (mm) | Span (mm) |
|---|---:|---:|---:|
| X | −1356.01 | −1152.17 | 203.84 |
| Y | −147.90 | 45.56 | 193.46 |
| Z | 33.50 | 85.00 | 51.50 |

The assembly remains inside the nominal 620 × 384 × 90 mm compact envelope, with 5 mm nominal vertical headroom.

## Remaining engineering limits

The sections, POM pads, retention studs and manual pins are still a CAD concept. Material grade, polymer creep/wear, lubrication, contamination, thermal tolerance, tolerance stack, fastener preload, pin shear, slot bearing, stud bending, tube buckling, fatigue and dynamic deflection are not validated. The animation does not model a powered actuator, automatic lock actuation or the physical transfer of the stored V3 shoe to the deployed V6 carrier. Continuous motion between discrete samples is not proven. No load rating or vehicle-lifting safety is claimed.

## Files

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_deployment_sequence_v5.py
- Validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v5.py
- Reports: cad/reports/robot/front_arm_deployment_sequence_v5.json and cad/reports/robot/front_arm_deployment_sequence_v5_collision_validation.json
- Renders and contact sheet: assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v5/


## 2026-12-14 — Pré-étude structurelle V1

La V5 reste validée uniquement comme séquence géométrique/cinématique. Le dépistage structurel préliminaire montre que les profils U actuels ne sont pas acceptables comme éléments porteurs sous l'hypothèse de charge du modèle dynamique V10 (420 kg provisoires par coin de roue, deux semelles par roue, multiplicateur de dépistage 1,5). La charge de comparaison est de 3,089 kN par semelle en partage égal, avec un cas de déséquilibre à 6,178 kN si une seule semelle reprend le coin de roue.

Deux variantes RHS emboîtées ont été comparées sous hypothèse S355/E=210 GPa et FOS de comparaison 2 :
- RHS 86 mm : contrainte de flexion isolée maximale 83,6 MPa en partage égal et 167,3 MPa dans le cas une semelle supporte le coin entier; mais seulement 4 mm de réserve dans le gabarit nominal de 90 mm avant les patins et le terminal. Non conditionné.
- RHS 70 mm : contrainte maximale 163,1 MPa en partage égal, mais 326,1 MPa si une seule semelle porte le coin; candidat uniquement si le partage des charges est garanti et surveillé.

Ces résultats sont des dépistages analytiques de poutres isolées, pas une analyse des quatre sections emboîtées. Ils excluent notamment la torsion, le flambement local, les réactions des patins, les efforts normaux de serrage du flanc, les joints, la fatigue et les tolérances. Aucun profil RHS n'a été importé dans la scène V5 et aucune charge admissible n'est revendiquée.

Voir docs/mechanical/front-arm-telescope-structural-screen-v1.md et les sorties CSV/JSON correspondantes. Les charges GVWR/GAWR de la voiture réelle restent à relever sur l'étiquette de certification et les charges par essieu/roue doivent être mesurées. Aucun essai physique chargé, commit ni push.


## 2026-12-14 — Réactions de guidage et retenue verticale

Un dépistage analytique supplémentaire a été ajouté après le calcul des sections. Avec deux stations de patins séparées de 34 mm, le moment du bras exige des réactions idéales de couple de 28,3 à 51,2 kN par station dans le cas de partage égal à 3,089 kN par semelle. L'empreinte nominale d'un patin inférieur (18 × 14 mm, 252 mm²) correspondrait à 112–203 MPa de pression moyenne si un seul patin reprend toute la réaction. Même en portant théoriquement l'écartement des centres à 42 mm dans le recouvrement de 60 mm, la pression calculée reste de 91–165 MPa.

Il ne s'agit pas d'une limite POM : le grade, la température, la durée, la vitesse et la lubrification ne sont pas spécifiés. Ces nombres sont des demandes d'appui idéalisées. Le constructeur V5 ne modélise pas de couvercle anti-soulèvement continu ni une paire de surfaces de roulement opposées clairement dimensionnée. Le chemin qui doit reprendre la réaction opposée du couple vertical n'est donc pas établi.

Conséquence : les profils U et les petits patins POM V5 ne constituent pas un chemin de charge structurel validé. La prochaine architecture devra intégrer un guidage capturé, une portée plus longue et des surfaces d'appui dimensionnées dans les deux directions; le modèle devra vérifier la perte d'un appui et l'excentration. Aucun profil RHS candidat n'est encore intégré dans Blender.


## 2026-12-14 — Comparaison d'architectures de guidage captif V1

Une comparaison distincte des chemins de charge a été réalisée sans modifier la scène Blender V5. Quatre concepts ont été comparés : U ouvert de référence, caisson fermé avec cassettes, deux rails captifs à 100 mm d'entraxe et deux rails captifs à 120 mm. Dans le cas d'une semelle reprenant le coin entier (6,178 kN avec le multiplicateur 1,5), le maximum de pression moyenne idéale sur la première interface passe de 406,61 MPa pour l'approximation de patin V5 à 18,15 MPa pour le caisson 80 mm, 8,71 MPa pour deux rails à 100 mm et 5,81 MPa pour deux rails à 120 mm. Les deux blocs par station sont supposés partager la réaction également; aucune limite admissible de matériau n'a été définie.

Le concept prioritaire à étudier en CAO est celui de deux rails fermés captifs avec 100 mm entre stations, deux blocs latéralement séparés par station, et faces de roulement opposées supérieure/inférieure pour empêcher le soulèvement. Avec des blocs de 20 mm, il requiert environ 120 mm de recouvrement. Maintenir la course de 123 mm conduit à une longueur de profil estimée de 246 mm contre 186 mm en V5. Le proxy de rangement unidimensionnel est de 263,84 mm, sans valoir validation d'encombrement.

La pression de 8,71 MPa est uniquement une demande moyenne idéale : elle ne valide ni les matériaux ni la raideur, les tolérances, l'edge loading, l'usure, la fatigue ou les fixations. Le concept reste hors de la scène V5 et ne peut servir à fabriquer ou lever un véhicule. Voir docs/mechanical/front-arm-captured-guide-architecture-screen-v1.md et les sorties simulation/results/captured_telescope_guide_architecture_screen_v1.{json,csv}. Aucun commit/push.


## 2026-12-14 — Étude CAO indépendante à deux rails captifs V1

Une maquette Blender séparée a été créée pour matérialiser le concept à deux rails RHS fermés par étage, sans ouvrir ni modifier la scène de déploiement V5. Chaque étage comprend deux rails espacés de 80 mm; les trois interfaces utilisent deux stations de guidage espacées de 100 mm, avec blocs de 50 mm présentant des faces supérieures, inférieures et latérales opposées.

Le détail CAO remplace le bloc de 20 mm utilisé comme hypothèse dans la comparaison d'architecture par un bloc de 50 mm. Le recouvrement minimal correspondant devient donc 150 mm; la géométrie déployée utilise environ 165,368 mm, avec 15,368 mm de réserve. Les profils font 264 mm et les origines des étages sont séparées de 98,632 mm en extension, en conservant une portée nominale de 563,897 mm. L'enveloppe repliée rapportée (277 × 160 × 82 mm) reste une estimation non basée sur une mesure exacte de tous les composants.

Les calculs de poutres isolées, sous l'hypothèse provisoire de 420 kg par coin et le cas où un seul rail reprend la charge de semelle, donnent 105,8 à 151,4 MPa en comparaison S355/FOS2. Les réactions de guidage donnent 6,42 à 6,70 MPa en pression moyenne idéale si les deux rails partagent également l'appui, et jusqu'à 12,85–13,40 MPa si un seul rail reprend toute la réaction. Aucune valeur admissible des matériaux de patins ou des liaisons n'a été définie. La masse des huit profils est 16,546 kg par bras, soit 132,368 kg pour huit bras, sans crossheads, plaques, fixations ni actionneurs.

Un validateur indépendant ouvre le fichier .blend et teste 1 944 paires de rails hôtes/enfants et blocs de guidage sur 36 frames échantillonnées (1 à 70, pas 2). Parmi celles-ci, 216 paires présentent des AABB en recouvrement; aucun candidat BVH ni aucune intersection triangulaire exacte n'a été détecté. Ce contrôle ne couvre pas les crossheads, la plaque de base, le robot/voiture, l'actionneur, les câbles ou les mouvements continus entre frames.

La scène utilise une animation linéaire simultanée des positions de ses quatre étages pour visualiser le déploiement; elle ne constitue pas encore une logique de séquence avec butées, verrous et synchronisation d'actionneurs. Les crossheads proximaux, la retenue d'extraction, les joints/soudures, la torsion, le flambement, les tolérances, les matériaux, la fatigue et la validation complète restent à concevoir. La maquette demeure un concept non autorisé à la fabrication ou au levage. Voir docs/mechanical/front-arm-twin-rail-captured-guide-study-v1.md. Aucun commit/push.


## 2026-12-14 — Maquette indépendante à deux rails captifs V1

Une nouvelle scène Blender indépendante a été créée pour matérialiser le concept à deux rails RHS fermés par étage, sans ouvrir ni modifier la scène de production V5. Les profils mesurent 264 mm, avec des centres d'étage espacés de 98,632 mm en déploiement, ce qui préserve la portée nominale de 563,897 mm et donne environ 165,368 mm de recouvrement par interface. Les stations de guidage sont séparées de 100 mm et leurs blocs font 50 mm de longueur; la réserve de recouvrement est d'environ 15,368 mm.

Sections proposées (largeur Y × hauteur Z × épaisseur) : base 70×82×5 mm; étage 1 56×68×4,5 mm; étage 2 45×57×4,5 mm; étage 3 34×46×5 mm. Deux rails par étage sont espacés de 80 mm. Les guides comprennent des faces supérieures/inférieures opposées et des faces latérales. Les jeux nominaux après liner sont 0,50 mm par face à I1, puis 0,30 mm à I2/I3.

Les maillages donnent un encombrement replié de 289×160×82 mm et déployé de 575,897×160×82 mm. L'estimation antérieure de 277 mm pour la longueur repliée a été corrigée par les bornes réelles, notamment la plaque de montage racine et les traverses distales.

Le dépistage d'une poutre RHS isolée sous le cas conservateur d'un seul rail reprenant 6,178 kN (hypothèse 420 kg/coin × 1,5, non mesurée) donne 105,8 / 138,75 / 151,42 / 144,76 MPa pour les quatre étages, comparé à 177,5 MPa pour S355/FOS2. Flèches isolées : 1,302 / 1,242 / 0,820 / 0,345 mm. Ces résultats ne représentent pas la réponse cumulée de l'assemblage télescopique. Masse des profils seuls : 16,546 kg/bras, 132,368 kg pour huit bras.

Réactions idéalisées par station pour le même cas une semelle/coin entier : 34,84 / 27,05 / 19,27 kN aux interfaces I1/I2/I3. Pressions moyennes à partage égal entre deux rails : 6,70 / 6,60 / 6,42 MPa; si un rail prend seul la réaction : 13,40 / 13,20 / 12,85 MPa. Aucun admissible de liner n'est choisi.

Validation géométrique échantillonnée à cinq frames (1,18,35,52,70) : 270 comparaisons correspondant aux profils hôte/enfant et aux blocs de guidage associés; zéro candidat BVH, zéro intersection triangle-triangle exacte. Limites du test : traverses jointives exclues, étages non correspondants et obstacles externes non testés, cinq poses discrètes seulement.

Scène : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend. Voir docs/mechanical/front-arm-twin-rail-captured-guide-study-v1.md, le rapport JSON et son rapport de collisions. Aucun matériau structurel réel, joug proximal de synchronisation, actionneur, soudure qualifiée, FEA ou essai physique. La maquette ne peut pas être utilisée pour fabriquer ou lever un véhicule. V5 reste intacte; aucun commit/push.


## 2026-12-14 — Mesure d'enveloppe de la maquette à rails captifs

La scène d'étude indépendante a été reconstruite dans Blender 5.2.5, puis contrôlée sur les cinq frames 1, 18, 35, 52 et 70. Les 270 paires d'interfaces échantillonnées donnent zéro candidat BVH et zéro intersection triangulaire exacte. Les boîtes englobantes calculées à partir des sommets de maillage mesurent 289 × 160 × 82 mm replié (frame 1) et 575,897 × 160 × 82 mm déployé (frame 70). L'estimation antérieure de 277 mm en X replié ne tenait pas compte de la plaque de montage; 289 mm est la mesure exacte du modèle CAO actuel. Elle ne constitue pas un test de fit dans le châssis/voiture. Voir le rapport `front_arm_twin_rail_captured_guide_study_v1_collision_validation.json`. Aucun changement à la scène V5.
