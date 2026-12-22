# V8 — raffinement ciblé de l'épaisseur de paroi RHS

**Date :** 14 décembre 2026  
**Statut :** cinq niveaux comparés ; le raffinement ciblé de la paroi RHS change les métriques locales de moins de 5 % par rapport au maillage uniforme1,40mm, mais la convergence globale des contraintes locales reste non acquise.

## 1. Objectif

Le comparatif V2 avait identifié une variation locale maximale de27,71 % entre les niveaux uniformes1,50 et1,40mm, alors que le déplacement global était stable. Pour isoler la résolution à travers l'épaisseur du RHS, un cinquième modèle conserve le pas global à1,40mm et réduit uniquement le pas dans les quatre intervalles représentant les parois RHS à0,90mm.

Il s'agit d'un raffinement ciblé de maillage, pas d'un changement de géométrie ou de liaison. La selle/RHS reste liée parfaitement par nœuds partagés ; il n'y a toujours ni cordon de soudure ni contact/vis M5 explicites.

## 2. Maillage ciblé

| Indicateur | Maillage uniforme1,40mm | Maillage ciblé1,40/0,90mm |
|---|---:|---:|
| Pas global maximal | 1,40 mm | 1,40 mm |
| Pas maximal dans les parois RHS | 1,40 mm | 0,90 mm |
| Éléments au travers de4,5mm | 4 | 5 |
| Éléments actifs | 90 424 | 104 956 |
| Nœuds | 110 124 | 125 091 |
| DDL | 330 372 | 375 273 |

Les quatre intervalles ciblés correspondent aux deux parois latérales (coordonnéeY) et aux parois supérieure/inférieure (coordonnéeZ) du RHS. Les autres zones de la pièce restent limitées à1,40mm au maximum. Le rapport JSON enregistre les deux résolutions distinctes ; le champ `max_element_edge_mm` ne doit donc pas être interprété comme le pas local de paroi.

## 3. Résolution numérique et résultats

Les deux distributions de charge convergent avec les tolérances d'origine et le préconditionneur diagonal de Jacobi. Budget maximal CG utilisé :16 000 itérations ; les résolutions terminent à5 191 itérations pour un côté plein et3 683 pour le partage symétrique.

| Cas haut2 175,532N | Résidu CG | Erreur d'équilibre des forces | Déplacement max | Pic selle | Pic RHS |
|---|---:|---:|---:|---:|---:|
| Un côté plein | 9,980×10⁻⁹ | 2,80×10⁻⁷ % | 0,011522 mm | 170,310 MPa | 95,975 MPa |
| Partage50/50 | 9,999×10⁻⁹ | 6,67×10⁻⁸ % | 0,004465 mm | 85,200 MPa | 43,813 MPa |

Pour le cas asymétrique, le pic RHS se situe vers **(X=2,31 ; Y=37,44 ; Z=43,63)mm**, près de l'extrémité de la selle. Le pic selle reste près du patch M5 substitut, vers **(X=16,50 ; Y=49,33 ; Z=42,88)mm**.

## 4. Effet isolé du raffinement de paroi

Comparaison entre les deux modèles ayant le même pas global1,40mm :

| Région / pièce, cas un côté plein | P95 | P99 | Pic maximal |
|---|---:|---:|---:|
| RHS global | −2,06 % | −0,42 % | +3,36 % |
| RHS, région X=3 à25mm | −1,59 % | +0,45 % | +2,99 % |
| Selle globale | −0,39 % | −1,38 % | −0,006 % |

Le déplacement maximal change de0,066 % entre ces deux modèles. Le raffinement à cinq éléments à travers la paroi modifie donc les métriques locales de moins de5 % par rapport au modèle uniforme1,40mm. Il permet de constater que le pic dans le RHS ne dépend pas uniquement du nombre d'éléments au travers de l'épaisseur.

Cependant, il ne règle pas la variation beaucoup plus forte (jusqu'à27,71 %) apparue lors du raffinement global uniforme de1,50 à1,40mm. Le comparatif V3 conserve donc le statut **`GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED`**. La variation du dernier raffinement ciblé (<5 %) est rapportée séparément et ne doit pas être confondue avec une convergence de l'ensemble du champ de contrainte.

Le rapport multi-niveaux v3 et son CSV contiennent104 lignes et conservent séparément le pas global et le pas local de paroi : `simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.json` et `.csv`. Le script reproductible est `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.py`.

## 5. Limites et décision

Ce raffinement ne modifie pas les autres hypothèses majeures :

- liaison selle/RHS parfaite par nœuds partagés, sans cordon, gorge, métal d'apport, pied/racine, HAZ, glissement ni séparation ;
- force M5 remplacée par une traction uniforme4×4mm, sans vis, filetage, précharge, matage ni contact ;
- matériau acier E=210GPa, ν=0,30, comparateur S355 proxy non certifié ;
- section proximale entièrement encastrée et effort haut2,1755kN hérité d'une ancienne sensibilité, non mesuré ni certifié stall/nominal ;
- pas de flambement, voilement, plasticité, fatigue, choc, vibrations, défaut de soudure ou validation indépendante du solveur.

La V8 reste non qualifiée pour fabrication. Aucun résultat n'autorise le dimensionnement d'un cordon, un déplacement télescopique sous charge véhicule ou un levage.

La prochaine étape de modélisation doit résoudre localement l'extrémité de la selle, le patch de charge et les rayons réels du RHS, puis remplacer la liaison parfaite par un assemblage défini (procédé soudé ou mécanique, géométrie/longueur des cordons ou fixations, matière et spécifications réelles). Sans ces entrées, un modèle de soudure supplémentaire resterait une hypothèse et non la représentation de la pièce prévue.
