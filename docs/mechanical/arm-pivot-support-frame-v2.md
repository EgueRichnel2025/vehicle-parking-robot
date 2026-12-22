<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan 17 — berceau structurel des quatre pivots V2

Date : 10 décembre 2026

## 1. Décision d'architecture

La couronne de rouleaux croisés RB20035H reste le candidat de travail pour chaque pivot. Le défaut de la V1 ne venait pas du calcul de charge de la couronne, mais de son intégration : une bride isolée de 350 mm dépassait du châssis compact et n'avait pas de chemin de charge complet.

La V2 transforme donc le support en un berceau bilatéral par plateforme d'essieu :
- quatre nœuds de pivot par plateforme (deux bras pour chaque roue) ;
- deux longerons latéraux extérieurs ;
- traverses latérales et contreventements ;
- quatre sièges annulaires de palier intégrés au cadre ;
- sections des rails d'origine supprimées autour des sièges et remplacées par les nœuds annulaires.

Le berceau de l'essieu avant est dupliqué en miroir longitudinal pour l'essieu arrière. Le véhicule complet aurait donc huit pivots de ce type.

## 2. Données THK reprises

Candidat étudié : THK RB20035H, série RB-H à bague extérieure séparable et bague intérieure intégrée au corps principal.

| Paramètre | Valeur |
|---|---:|
| Alésage d | 200 mm |
| Diamètre extérieur D | 295 mm |
| Cercle primitif des rouleaux dp | 247,7 mm |
| Largeur B | 35 mm |
| Charge dynamique C | 175 kN |
| Charge statique C0 | 296 kN |
| Masse | 9,82 kg |
| Épaulement arbre ds (maximum) | 225 mm |
| Épaulement logement Dh (minimum) | 270 mm |

### Règles de montage THK appliquées

Le guide THK indique :
- épaisseur du logement au moins égale à 60 % de B, soit 21 mm ;
- épaisseur de la bride de pression F comprise entre 0,5B et 1,2B, soit 17,5 à 42 mm ;
- pour D compris entre 200 et 500 mm, 16 boulons de pression ou plus, tailles de référence M5 à M12, répartis équidistamment ;
- une bride de pression en acier est recommandée et la rigidité du logement/bride est importante pour éviter la déformation sous moment.

La CAO utilise donc :
- logement annulaire en acier : 25 mm ;
- bride de pression : 20 mm ;
- épaulement logement Dh : 275 mm ;
- épaulement du corps tournant ds : 220 mm ;
- 20 boulons M8 conceptuels sur PCD 312 mm ;
- diamètre extérieur des brides : 330 mm.

Les positions des trous et le PCD de 312 mm sont un motif de travail, pas le plan de perçage THK. Le modèle RB-H a une bague extérieure séparable ; le détail du bridage doit suivre le plan d'installation précis du fabricant. Les règles de montage sont documentées sur la page THK « Designing the Housing and the Presser Flange ».

## 3. Empilement vertical

| Élément | Z inférieur | Z supérieur | Épaisseur |
|---|---:|---:|---:|
| Logement / siège annulaire | 0 | 25 | 25 mm |
| RB20035H | 25 | 60 | 35 mm |
| Bride de pression | 60 | 80 | 20 mm |
| Référence robot | 0 | 90 | 90 mm |

Pile de support : 80 mm. Réserve nominale : 10 mm pour les autres éléments. Les bras tournants s'attachent au corps intérieur au-dessus du roulement sans dépasser le gabarit nominal de 90 mm dans cette représentation.

## 4. Implantation des quatre nœuds

Coordonnées locales de la plateforme d'essieu :

| Pivot | X | Y | Z |
|---|---:|---:|---:|
| Avant/gauche | -220 | +168 | 62 |
| Avant/droite | +220 | +168 | 62 |
| Arrière/gauche | -220 | -168 | 62 |
| Arrière/droite | +220 | -168 | 62 |

Les quatre brides de 330 mm ne se chevauchent pas :
- écart de bord à bord entre les deux positions Y : 6 mm ;
- écart de bord à bord entre les deux positions X : 110 mm.

Le diamètre de la bride a été réduit de 350 à 330 mm. Il conserve 17,5 mm de matière radiale autour de la couronne extérieure de 295 mm. Le PCD 312 mm laisse 9 mm entre l'axe des boulons et le bord extérieur de bride.

## 5. Refonte du châssis

L'enveloppe d'origine compacte était 620 × 384 × 90 mm. Elle ne peut pas reprendre directement les quatre nœuds RB20035H aux coordonnées du Plan 17.

La V2 conserve le noyau central et ajoute un cadre bilatéral :
- longerons latéraux extérieurs ;
- traverses reliant les longerons aux zones des nœuds ;
- nervures radiales sous les sièges annulaires ;
- portions centrales des rails d'origine conservées ;
- portions de rails situées sous les nœuds annulaires supprimées et remplacées par les logements de palier.

La section affichée pour les longerons et traverses est un tube rectangulaire RHS 80 × 40 × 6 mm. Ce choix sert au dessin d'encombrement et au chemin de charge ; il n'est pas dimensionné en résistance.

Nouvelle enveloppe de la plateforme d'essieu : **850 × 750 × 90 mm**.
- longueur : +37,1 % par rapport à 620 mm ;
- largeur : +95,3 % par rapport à 384 mm ;
- hauteur : conservée à 90 mm.

Le bord extérieur du cadre est à Y = ±375 mm. Le côté intérieur du pneu de référence est à Y = ±699 mm. La marge latérale géométrique est donc de 324 mm dans le modèle de référence.

Le tunnel central de 216 mm reste libre au-dessus de la hauteur du robot ; les traverses latérales s'arrêtent à l'extérieur de ce couloir. Certains renforts locaux approchent les bords du tunnel, ce qui devra être confronté à un scan de la ligne d'échappement réelle.

## 6. Contrôle d'encombrement sous caisse

Le contrôle utilise les 25 enveloppes dans cad/reports/robot/underbody_component_collision_report_v1_1.json et une AABB de cadre 850 × 750 × 90 mm, translatée aux deux positions d'essieu.

| Zone | Composants avec recouvrement en plan | Intersection AABB 3D | Garde verticale AABB minimale |
|---|---:|---:|---:|
| Essieu avant | 15 | 0 | 56 mm |
| Essieu arrière | 5 | 0 | 58 mm |

Les composants les plus proches à l'avant sont les bras inférieurs de suspension et la traverse arrière de berceau ; à l'arrière, c'est la ligne d'échappement centrale. Les positions et sections de plusieurs composants sont estimées ou seulement topologiquement supportées. La garde de 56/58 mm n'est pas une mesure réelle du véhicule et l'AABB ne remplace pas la détection de collision sur les meshes OEM.

Le contrôle porte sur l'enveloppe du cadre. Il ne constitue pas une analyse complète des trajectoires balayées des bras, des pneus déformés, du mouvement de suspension, de la caisse en charge ou du chemin d'entrée complet.

## 7. Livrables

- cad/robot/builders/build_arm_pivot_support_frame_v2.py
- cad/exports/robot/mechanisms/arm-pivots/arm_pivot_support_frame_v2.gltf
- cad/reports/robot/arm_pivot_support_frame_v2_report.json
- assets/renders/arm_pivot_support_frame_v2.png
- assets/renders/arm_pivot_support_frame_v2_top.png
- assets/renders/arm_pivot_support_frame_v2_board.png
- simulation/results/arm_pivot_support_frame_v2_underbody_clearance.csv

Le générateur passe 16 contrôles de géométrie, recommandations générales de montage THK et enveloppes de dégagement. Le rapport garde integration_ready=false.

## 8. Points non résolus avant intégration

1. Obtenir la confirmation THK de la sélection RB20035H pour les charges combinées, le faible mouvement oscillant et la lubrification.
2. Remplacer le motif M8/PCD312 par le plan de montage fabricant applicable au modèle RB20035H.
3. Calculer la flexion des sièges annulaires de 25 mm, la bride de pression de 20 mm, le pré-serrage des boulons et la rigidité locale.
4. Dimensionner les RHS, traverses, nervures, soudures, boulons et ancrages dans le châssis d'origine.
5. Vérifier la torsion de la plateforme, l'inégalité du partage des charges entre quatre pivots et la fatigue.
6. Scanner le dessous réel de la Hyundai et refaire les collisions sur les meshes, les trajectoires des bras et les mouvements de suspension.
7. Intégrer ces nœuds dans le modèle dynamique complet et vérifier l'absence de flexibilité excessive et de désynchronisation.

Cette version est un concept de support structurel et une vérification d'encombrement, pas un dossier de fabrication ou une validation physique.
