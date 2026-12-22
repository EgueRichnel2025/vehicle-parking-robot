# Interfaces télescopiques du bras avant gauche — V1

## Architecture

Le bras comporte quatre profils en U emboîtés de 180 mm. Chaque étage se déplace ensuite de 127,966 mm; le recouvrement nominal à pleine extension est de 52,034 mm. La portée déployée totale est conservée à 563,897 mm.

La chaîne est hiérarchique : chaque profil intérieur reste emboîté dans son parent jusqu'à la fin de la course de celui-ci. Les trois courses sont séquencées et verrouillées l'une après l'autre.

## Guides et patins POM

Deux stations de guidage sont centrées à X = −168 et −142 mm dans chaque profil parent, espacées de 26 mm. Les deux stations restent dans la zone de recouvrement minimale de 52,034 mm.

| Interface | Jeu libre latéral | Épaisseur patin latéral | Jeu par côté | Patin inférieur |
|---|---:|---:|---:|---:|
| Base → Étage 1 | 2,0 mm | 1,7 mm | 0,30 mm | 1,5 mm |
| Étage 1 → Étage 2 | 2,4 mm | 2,1 mm | 0,30 mm | 1,3 mm |
| Étage 2 → Étage 3 | 2,6 mm | 2,3 mm | 0,30 mm | 1,5 mm |

Chaque interface possède deux stations, chacune comprenant un patin inférieur et deux guides latéraux. Des lèvres anti-soulèvement couvrent les parois intérieures avec 0,10 mm de jeu vertical nominal. Les surfaces de contact POM sont des dimensions conceptuelles; la compression, la planéité et les tolérances de fabrication ne sont pas validées.

## Butées et verrouillage

Chaque interface reçoit un pont de butée sur le profil parent et un taquet d'arrêt sur le profil intérieur. Les faces d'arrêt coïncident à pleine course avec un écart axial nominal de 0,00 mm.

Chaque étage est verrouillé par une goupille captive :
- Goupille : Ø6,0 mm.
- Alésages traversants : Ø6,4 mm.
- Jeu radial nominal : 0,20 mm.
- Bagues annulaires : Ø10 mm extérieur, Ø6,4 mm intérieur, 0,6 mm d'épaisseur.
- Retrait de la goupille : 12 mm vers le haut.
- La goupille est réinsérée lorsque le profil atteint sa butée.

Les alésages sont réellement découpés par opérations booléennes dans les semelles des profils. Les goupilles comportent une tête de retenue et un anneau de traction. Le ressort/détent, le clip de sécurité indépendant et le dimensionnement au cisaillement restent à définir.

## Rangement coordonné

La semelle opposée V3 est déplacée de 125 mm vers l'intérieur et abaissée de 5 mm dans son logement. Ce déplacement élimine les interférences avec le profil replié et le terminal plié dans la séquence contrôlée. La semelle V6 déployée est présentée au terminal après la sortie des trois étages; le mécanisme physique de transfert entre logement et porte-patin n'est pas encore conçu.

## Séquence cinématique

| Image | Phase |
|---|---|
| 1 | Profils emboîtés, goupilles retirées vers le haut |
| 16 | Bras levé de 36 mm |
| 34 | Pivot de 90° avec télescope replié |
| 40 | Glissière de rangement du terminal rentrée |
| 54 | Étage 1 à sa butée, goupille IF1 insérée |
| 80 | Étage 2 à sa butée, goupille IF2 insérée |
| 104 | Étage 3 à sa butée, goupille IF3 insérée |
| 108 | Alignement vertical du terminal |
| 112 | Terminal déplié |
| 158 | Patin descendu localement de 36 mm |

## Validation géométrique

Le validateur Blender utilise la génération de candidats BVH suivie d'un test SAT exact triangle-triangle. Chaque membre mobile est testé contre les obstacles statiques du véhicule et du robot. La seule pièce statique exclue est le support de pivot existant Front_Compact_v2_deployed_35, utilisé comme interface intentionnelle de montage.

| Phase | États contrôlés | Intersections exactes |
|---|---:|---:|
| Levée, 0–36 mm par 1 mm | 37 | 0 |
| Pivot, 0–90° par 1° | 91 | 0 |
| Glissière terminale, 70–0 mm par 5 mm | 15 | 0 |
| Extension télescopique séquencée | 69 | 0 |
| Insertion des trois goupilles | 39 | 0 |
| Alignement vertical du terminal, 13 mm par 1 mm | 14 | 0 |
| Dépliage, −90–0° par 1° | 91 | 0 |
| Descente locale du patin, 0–36 mm par 1 mm | 37 | 0 |
| **Total** | **393** | **0** |

Les jeux internes ne sont pas validés par un balayage SAT des profils entre eux. Ils sont contrôlés analytiquement à partir des dimensions nominales : 52,034 mm de recouvrement, 26 mm d'espacement des stations, 0,30 mm de jeu latéral par côté, 0,10 mm au niveau des lèvres de retenue, 0,20 mm de jeu radial de goupille et 0,00 mm de jeu axial aux butées. Ce contrôle ne constitue pas une analyse de tolérances de fabrication.

## Enveloppe repliée mesurée

L'enveloppe calculée du bras et des semelles rangées est :

| Axe | Minimum | Maximum | Étendue |
|---|---:|---:|---:|
| X | −1437,35 mm | −1152,17 mm | 285,18 mm |
| Y | −147,00 mm | 45,565 mm | 192,565 mm |
| Z | 33,50 mm | 85,50 mm | 52,00 mm |

L'ensemble reste dans l'enveloppe nominale compacte X[−1670;−1050], Y[−192;192], Z[0;90] mm. La marge verticale géométrique nominale est de 4,5 mm. Ce résultat est un contrôle de géométrie discrète, pas une marge de tolérance ou de déformation garantie.

## Limites restantes

- Vérifier les contacts et jeux entre membres mobiles par une analyse de tolérances détaillée; le contrôle actuel traite les profils emboîtés par dimensions nominales.
- Concevoir les retenues mécaniques des patins POM, le ressort/détent des goupilles, le clip de sécurité et les fixations des bagues.
- Dimensionner les goupilles au cisaillement, les pressions de contact POM, les butées, les charges d'impact et les actionneurs.
- Concevoir le transfert mécanique réel de la semelle stockée vers le terminal V6.
- Vérifier le mouvement continu entre les états échantillonnés et les jeux sous charge.
- Réaliser les analyses de résistance, flambement, fatigue, flèche, usure, déformation du pneu, suspension et sécurité de levage avant tout essai chargé.

Aucune capacité de charge, aptitude à fabriquer ou sécurité de levage du véhicule n'est revendiquée.

## Livrables

- Scène Blender : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_telescope_interfaces_v1.blend
- Constructeur : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_telescope_interfaces_v1.py
- Validateur : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_telescope_interfaces_v1.py
- Rapport de conception : cad/reports/robot/front_arm_telescope_interfaces_v1.json
- Rapport de validation : cad/reports/robot/front_arm_telescope_interfaces_v1_collision_validation.json
- Rendus et planche de synthèse : assets/renders/elantra_se_2025_compact_v2_telescope_interfaces_v1/
