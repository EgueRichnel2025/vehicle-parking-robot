<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Criblage V1 de l'arbre transversal avec deux réductions latérales 20/47

**Statut : recalcul poutre, torsion et charges minimales de roulements sur la géométrie CAO V3. Ce document ne valide ni l'arbre, ni les roulements, ni les engrenages pour fabrication.**

## 1. Pourquoi ce recalcul

La V3 a remplacé les deux sorties 20/20 de la V2 par deux réductions latérales 20/47, une par vis, tout en conservant le renvoi central 20/20. Le nouvel arbre transversal a été prolongé à 516,5 mm. Il faut donc recalculer les réactions de ses quatre paliers, sa torsion et sa déformation avec les efforts de denture propres à cette architecture.

Le calcul reprend les fonctions de poutre Euler–Bernoulli et de criblage SKF des versions précédentes, mais prend désormais les stations géométriques de l'assemblage V3 et les efforts de denture du candidat 20/47 m1,5 / 20/20 central m2,5.

## 2. Géométrie et transmission

| Paramètre | Valeur V3 |
|---|---:|
| Longueur physique de l'arbre | 516,5 mm |
| Limites X | −478,25 à +38,25 mm |
| Diamètre supposé | 18 mm |
| Supports NU204 d'extrémité | X = −420 et −20 mm |
| Paire fixe 7204 DB/O centrale | X = −250 et −236 mm |
| Engrènement latéral gauche | X = −440 mm |
| Engrènement central d'entrée | X = −220 mm |
| Engrènement latéral droit | X = 0 mm |
| Longueur de chaque branche de couple | 220 mm |
| Rapport des sorties latérales | 47/20 = 2,35:1 |
| Rapport de l'entrée centrale | 1:1 |

Le chemin de couple comprend deux branches de 220 mm entre le pignon central et chaque pignon de sortie. Le couple total reçu au pignon central est la somme des deux branches. **À l'intérieur de chaque demi-arbre, le couple de torsion est celui d'une seule branche**, pas la somme des deux branches.

Avec une efficacité par maillage hypothétique de `√0,85 = 92,20 %`, les couples calculés deviennent :

| Cas | Couple côté vis par branche | Couple interne d'une branche transversale | Couple total reçu au centre |
|---|---:|---:|---:|
| MuJoCo 420 kg, SF=2 inclus | 1,931 N·m | 0,891 N·m | 1,782 N·m |
| MuJoCo 720 kg, SF=2 inclus | 2,808 N·m | 1,296 N·m | 2,592 N·m |
| Analytique bras défavorable | 3,423 N·m | 1,580 N·m | 3,160 N·m |
| MuJoCo 720 kg + damping 0,02 | 5,491 N·m | 2,534 N·m | 5,069 N·m |

L'efficacité de 85 % reste une hypothèse globale héritée ; elle n'a pas été mesurée. Le facteur de service 2 est déjà présent dans les deux lignes MuJoCo ; le scénario analytique défavorable ne reçoit pas de facteur moteur supplémentaire.

## 3. Charges des engrenages utilisées

Les efforts transversaux sur l'arbre sont établis séparément à chaque position :
- les deux petits pignons latéraux 20 dents reçoivent les efforts du pignon de chaque couple 20/47 ;
- la roue centrale 20 dents reçoit les efforts côté roue du couple d'entrée 20/20 ;
- les composantes tangentielles et radiales sont combinées en résultantes transversales ; les composantes axiales sont traitées séparément.

Pour le cas analytique défavorable, les résultantes transversales calculées sont environ :
- 102,41 N sur chacun des deux pignons latéraux ;
- 130,51 N sur la roue centrale d'entrée.

Pour le cas MuJoCo 720 kg, elles sont environ 84,02 N aux deux sorties et 107,08 N au centre.

Toutes les composantes transversales de denture sont supposées alignées dans le même plan dans cette sensibilité, ce qui constitue une enveloppe simplifiée. Les vecteurs réels dépendront du sens de rotation, de l'orientation des dentures et de leur géométrie finale.

## 4. Réactions des quatre paliers

### 4.1 Cas MuJoCo 720 kg/roue, SF=2 inclus

| Support | Position X | Réaction radiale calculée |
|---|---:|---:|
| NU204 gauche | −420 mm | 98,66 N |
| 7204 A centrale | −250 mm | 119,73 N |
| 7204 B centrale | −236 mm | 199,67 N |
| NU204 droit | −20 mm | 96,67 N |

La résultante externe radiale du couple fixe 7204 vaut environ **79,99 N**. La réaction locale maximale aux deux stations fixes est de **199,67 N**. Ces nombres sont distincts : les réactions des deux rangées fixes sont opposées en partie et créent un couple de reprise du moment, de sorte que leur résultante externe est beaucoup plus petite que la réaction locale maximale.

### 4.2 Cas analytique bras défavorable

| Support | Position X | Réaction radiale calculée |
|---|---:|---:|
| NU204 gauche | −420 mm | 120,23 N |
| 7204 A centrale | −250 mm | 145,92 N |
| 7204 B centrale | −236 mm | 243,33 N |
| NU204 droit | −20 mm | 117,81 N |

La résultante radiale externe de la paire 7204 vaut environ **97,44 N**, alors que la réaction locale maximale de la poutre atteint **243,33 N**.

### 4.3 Comparaison avec le criblage de l'ancienne sortie 1:1

Au même scénario analytique de 3,423 N·m par vis, l'écran V3 des anciens couples de sortie 20/20 donnait environ 539,26 N sur la station 7204 la plus chargée et 235,48 N de résultante externe de la paire centrale. Le nouveau calcul latéral 20/47 donne respectivement environ 243,33 N et 97,44 N.

La baisse provient de la réduction du couple transmis dans chaque branche transversale et de la nouvelle répartition des efforts de denture. C'est un résultat de ce modèle poutre et de cette efficacité supposée, pas une mesure de charge réelle.

## 5. Efforts axiaux — deux bornes nécessaires

Le sens des poussées axiales dépend du sens de rotation et de l'orientation réelle des deux couples coniques miroirs. Les solides CAO actuels sont sans denture et ne fixent pas encore ces signes. Le calcul conserve donc deux cas limites pour la paire fixe 7204 centrale :

1. **Annulation des poussées latérales en miroir :** les deux efforts axiaux des petits pignons latéraux s'annulent entre eux ; il reste la poussée axiale du couple central 20/20.
2. **Poussées toutes alignées :** la poussée du couple central et les deux poussées latérales s'additionnent dans le même sens.

Pour le cas MuJoCo 720 kg :

| Cas axial | Fa externe sur la paire 7204 | P dynamique équivalente paire | P0 statique équivalente paire |
|---|---:|---:|---:|
| Latérales annulées, central conservé | 26,69 N | 94,66 N | 93,86 N |
| Toutes alignées | 49,40 N | 107,15 N | 105,67 N |

Pour le cas analytique défavorable :

| Cas axial | Fa externe sur la paire 7204 | P dynamique équivalente paire | P0 statique équivalente paire | s0 indicatif |
|---|---:|---:|---:|---:|
| Latérales annulées, central conservé | 32,53 N | 115,33 N | 114,36 N | 142,54 |
| Toutes alignées | 60,21 N | 130,56 N | 128,75 N | 126,60 |

Ces charges équivalentes appliquent les facteurs de la référence SKF reprise pour le montage 7204 BEGAP DB/O. Elles ne résolvent pas le partage interne entre les rangées. Une borne locale séparée applique la poussée axiale totale au roulement ayant la réaction radiale maximale ; cette borne reste volontairement conservative et n'est pas le calcul réel du contact interne.

## 6. Charge minimale des NU204 d'extrémité

Le renvoi central reste 1:1 : la vitesse de l'arbre transversal est donc estimée à environ **1 504,9 tr/min** au pic de la trajectoire actuelle. Avec l'équation de charge minimale reprise pour le SKF NU204 ECP, le minimum radial estimé à cette vitesse est d'environ **106,96 N**.

| Cas | NU204 gauche | NU204 droit | Minimum estimé | Résultat du critère |
|---|---:|---:|---:|---|
| MuJoCo 420 kg, SF=2 | 67,85 N | 66,49 N | 106,96 N | Non atteint aux deux extrémités |
| MuJoCo 720 kg, SF=2 | 98,66 N | 96,67 N | 106,96 N | Non atteint aux deux extrémités |
| Analytique bras défavorable | 120,23 N | 117,81 N | 106,96 N | Atteint dans ce modèle |
| MuJoCo 720 kg + damping 0,02 | 192,84 N | 188,95 N | 106,96 N | Atteint, mais damping non calibré |

Le cas de conception MuJoCo 720 kg reste donc environ 8 à 10 % sous la charge minimale calculée. Le cas de 420 kg est plus largement sous-chargé. Cela ne signifie pas à lui seul que le roulement est détruit ou qu'il ne peut jamais fonctionner, mais le critère de charge minimale n'est pas satisfait par le modèle actuel. Il faut revoir le choix ou le montage du support d'extrémité, ou démontrer par des données fabricant et un modèle plus complet que la solution est acceptable.

Il ne faut pas augmenter artificiellement les charges dans le modèle uniquement pour « faire passer » la formule. Une éventuelle alternative avec roulement à billes et bague coulissante impose elle aussi une étude du fluage, du fretting, de l'usure, de l'ajustement et de la rigidité radiale.

## 7. Torsion de la barre Ø18 mm

La sensibilité torsionnelle utilise une barre pleine circulaire Ø18 mm, deux branches de 220 mm et un module de cisaillement générique de 79 GPa. Dans le cas analytique défavorable :

| Grandeur | Résultat par branche |
|---|---:|
| Couple interne | 1,580 N·m |
| Contrainte de cisaillement nominale | 1,380 MPa |
| Torsion sur 220 mm | 0,02446° |
| Retard linéaire équivalent d'une vis, pas 5 mm | 0,000340 mm |
| Différence de torsion gauche/droite en borne symétrique | 0,04892° sur l'arbre |
| Erreur linéaire différentielle équivalente aux vis après rapport 2,35 | 0,000289 mm |

La sensibilité au module de cisaillement 70, 79 et 82 GPa est enregistrée dans les résultats JSON. Ces chiffres sont de la torsion de Saint-Venant pure ; ils ne valident pas la résistance combinée de la barre ou ses concentrations de contrainte.

## 8. Déformation de flexion de premier passage

Le modèle poutre Euler–Bernoulli est résolu avec quatre appuis radiaux, un plan de charge des engrenages et un plan orthogonal de poids propre. Pour le cas MuJoCo 720 kg :

- flèche maximale du plan d'engrenage : environ 0,00531 mm ;
- flèche maximale due au poids seul : environ 0,000113 mm ;
- résultante vectorielle maximale échantillonnée : environ **0,00531 mm**, près de l'extrémité `X = +38,25 mm`.

Il s'agit d'une réponse de poutre idéale avec supports de translation sans rotation contrainte. La flexibilité des roulements, des carters, des assemblages, des retenues et des engrenages n'est pas incluse. L'échantillonnage Hermite est une estimation de déformation, pas une analyse par éléments finis.

## 9. Conclusions de conception

1. La réduction latérale 20/47 divise le couple interne de chaque branche transversale par le rapport 2,35 (puis rendement de maillage) ; le couple de torsion du cas analytique devient environ 1,58 N·m par branche.
2. Les réactions locales du couple fixe 7204 et la résultante externe de la paire diminuent par rapport à l'ancienne sortie 1:1, mais restent dépendantes de l'orientation réelle des efforts.
3. Les poussées axiales des engrenages miroirs doivent rester encadrées tant que le sens de denture et les rotations ne sont pas spécifiés.
4. Les NU204 d'extrémité ne satisfont pas la formule de charge minimale dans les cas MuJoCo 420 et 720 kg au régime calculé d'environ 1 505 tr/min.
5. La torsion pure Ø18 est faible dans ce modèle, mais cela ne clôt pas le dimensionnement : la flexion combinée, la fatigue, la vitesse critique, les paliers, les épaulements et les engrenages restent ouverts.

## 10. Limites

- Efforts de denture basés sur un écran Lewis et des cônes primitifs, pas sur une denture produite ni sur un calcul ISO 10300/AGMA.
- Vecteurs transversaux alignés de manière conservatrice dans un plan ; sens et phases axiales encore inconnus.
- Charge axiale de paire encadrée par annulation ou somme alignée des poussées latérales ; pas de modèle de contact interne DB/O.
- Appuis poutre radiaux idéalisés ; raideur de roulement, jeu, précharge, logement et carter non calculés.
- Poids propre limité à une barre pleine Ø18 mm ; les roues, pignons, bagues, épaulements, accouplements et retenues sont omis.
- Torsion pure uniquement ; aucune contrainte combinée, fatigue, concentration, flambage, vitesse critique, vibration ou choc.
- Le critère de charge minimale NU204 est un écran SKF simplifié ; aucun L10h, vie modifiée ISO 281, lubrification, température, contamination ou validation fournisseur.
- Aucun prototype ni essai de transmission, aucune fabrication et aucun levage de véhicule.

## 11. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_reduced_cross_shaft_v1.py`
- Résultats JSON : `simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json`
- Réactions : `simulation/results/tr24x5_reduced_cross_shaft_v1/crossshaft_reactions_v1.csv`
- Résumé torsion/roulements : `simulation/results/tr24x5_reduced_cross_shaft_v1/crossshaft_torsion_bearing_summary_v1.csv`
- Tests : `tests/test_tr24x5_reduced_cross_shaft_v1.py`

## 12. Références internes

- `docs/mechanical/tr24x5-dual-support-module-v3-gear-integration.md`
- `docs/mechanical/tr24x5-bearing-load-screen-v3.md`
- `docs/mechanical/tr24x5-bevel-ratio-architecture-screen-v1.md`
- `docs/mechanical/tr24x5-cross-shaft-torsion-v1.md`


## 11. Mise à jour — comparaison du palier flottant 6204

Une étude complémentaire a été ajoutée dans `docs/mechanical/tr24x5-crossshaft-floating-bearing-comparison-v1.md`. Elle compare le NU204 ECP actuel à un SKF 6204 utilisé comme candidat de palier radial flottant, avec la paire centrale 7204 DB/O conservée comme localisation axiale.

À 1 504,9 tr/min, l'estimation SKF du minimum radial du 6204 dépend de la viscosité cinématique de l'huile de base à la température réelle :
- 68 cSt : minimum estimé ≈ 61,4 N ;
- 100 cSt : minimum estimé ≈ 79,4 N ;
- 125 cSt : minimum estimé ≈ 92,1 N ;
- 150 cSt : minimum estimé ≈ 104,0 N.

La viscosité maximale compatible avec le critère aux deux extrémités est estimée à 76,7 cSt dans le cas MuJoCo 420 kg et 134,4 cSt dans le cas MuJoCo 720 kg. Ces seuils sont calculés à partir des réactions de poutre déjà documentées.

**Le 6204 n'est pas retenu à ce stade.** Ses capacités catalogue C et C0 sont inférieures à celles du NU204. Surtout, le coulissement d'une bague doit être conçu sans fluage ni fretting, avec ajustements, maintien, dilatation et rigidité du logement vérifiés. Aucun changement CAO n'est effectué avant cette étude de montage.

 
## Mise à jour V3 — audit géométrique réel des portées

L'inspection directe du fichier Blender V3 complète les dimensions du seul champ `cross_shaft_dimensions_mm`. La barre centrale est bien Ø18 mm, mais la scène contient aussi quatre objets séparés représentant des portées Ø20 × 14 mm aux stations X = −420, −250, −236 et −20 mm. Les deux portées extérieures coïncident nominalement avec les alésages de 20 mm des NU204/6204.

Cette représentation ne définit pas encore si les portées sont usinées d'une seule pièce avec l'arbre ou réalisées comme manchons assemblés. Les tolérances de portée, la continuité mécanique, les ajustements, les surfaces et le transfert de couple ne sont pas spécifiés. Les épaulements Ø28 et entretoises OD25 montrent des jeux axiaux positifs, à clarifier avant de conclure à la retenue des bagues.

La géométrie de montage est documentée dans `docs/mechanical/tr24x5-floating-bearing-mount-audit-v1.md`. Le modèle poutre réduit V1 conserve une barre uniforme Ø18 pour son calcul de rigidité et ne modélise pas les détails locaux des portées Ø20.


## Erratum — réactions et contraintes recalculées avec les efforts de denture corrigés

Les charges de denture V1 reprises dans ce rapport proviennent de l'écran architecture V1, qui utilisait le diamètre primitif extérieur au lieu du diamètre moyen et une largeur de face par défaut de 6 mm pour les couples latéraux 20/47. La V3 réelle utilise 8 mm latéralement et 10 mm au renvoi central 20/20. Les réactions, charges de paliers et contraintes dérivées de ces forces ne sont donc plus la base de dimensionnement recommandée.

Le calcul V2 corrige Ft = 2T/dm avec dm = d − b·sin(δ), vérifie les largeurs avec la CAO V3 et balaie les signes radiaux/axiaux ainsi que les partages de couple 50/50, 60/40 et 70/30. Les résultats sont documentés dans `docs/mechanical/tr24x5-nu202-signed-bevel-loads-v2.md` et enregistrés dans `simulation/results/tr24x5_nu202_signed_bevel_loads_v2/`. Les valeurs V2 doivent être utilisées pour les études suivantes, sous réserve des limites de denture sans dents et du modèle poutre idéal.
