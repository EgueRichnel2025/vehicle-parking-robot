# V8 — extension de convergence FEM sur quatre maillages

**Date :** 14 décembre 2026  
**Statut :** déplacements globaux stables sur les deux derniers raffinements ; contraintes locales toujours non convergées. Ce rapport reste un dépistage numérique d'un assemblage idéalement lié, pas une qualification structurelle.

## 1. Pourquoi une extension

Le premier rapport V8 comparait deux maillages (2,25 et 1,75 mm). Le déplacement maximal changeait peu, mais les P95/P99 et les pics locaux de von Mises variaient encore de 7 à 15 %. Une troisième et une quatrième discrétisation ont donc été calculées, sans modifier la géométrie, le matériau proxy, l'appui, le patch de charge ni l'idéalisation de liaison. Le but est de mesurer l'effet du raffinement ; ce n'est pas une représentation plus réaliste de la soudure.

## 2. Maillages et résolution

| Pas maximal | Éléments actifs | Nœuds | DDL | Éléments au travers de la paroi RHS 4,5 mm | Résidu CG maximal |
|---:|---:|---:|---:|---:|---:|
| 2,25 mm | 20 016 | 27 804 | 83 412 | 2 | 9,90×10⁻⁹ |
| 1,75 mm | 44 040 | 57 000 | 171 000 | 3 | 9,74×10⁻⁹ |
| 1,50 mm | 59 820 | 76 858 | 230 574 | 3 | 9,89×10⁻⁹ |
| 1,40 mm | 90 424 | 110 124 | 330 372 | 4 | 9,98×10⁻⁹ |

L'équilibre global des forces reste inférieur à 1×10⁻⁶ % pour les quatre niveaux. Au maillage 1,40 mm, le plafond initial de 4 000 itérations n'a pas suffi : le résidu était3,15×10⁻⁷ à la limite. Le calcul a été relancé avec un budget configurable de 12 000 itérations, sans relâcher les tolérances ; les solutions finales ont convergé en4 555 itérations (un côté plein) et3 325 (partage symétrique), avec des résidus inférieurs à1×10⁻⁸. Le premier essai incomplet n'a produit aucun rapport et n'est pas compté comme un résultat.

## 3. Pics locaux dans le cas asymétrique

Charge historique haute2 175,532 N, avec un côté qui reprend100 % de l'effort :

| Pas maximal | Pic selle V8 | Pic RHS hôte | Déplacement maximal |
|---:|---:|---:|---:|
| 2,25 mm | 136,05 MPa | 66,90 MPa | 0,01125 mm |
| 1,75 mm | 152,14 MPa | 76,44 MPa | 0,011367 mm |
| 1,50 mm | 163,01 MPa | 79,50 MPa | 0,011451 mm |
| 1,40 mm | 170,31 MPa | 92,86 MPa | 0,011515 mm |

Au maillage1,40mm, le pic selle est localisé vers **(X=16,50 ; Y=49,33 ; Z=42,88)mm**, près du patch de traction qui remplace le transfert M5. Le pic global du RHS se trouve vers **(X=2,31 ; Y=37,44 ; Z=43,63)mm**, au voisinage immédiat de l'extrémité proximale de la selle et du changement brusque de rigidité. La position et l'amplitude de ces maxima restent dépendantes de la discrétisation et des détails idéalisés.

Pour le partage symétrique à2 175,532N, le maillage1,40mm donne des pics de85,20MPa dans la selle et42,40MPa dans le RHS ; le déplacement maximal est0,004462mm.

## 4. Comparaison automatisée de quatre niveaux

Le rapport v2 compare successivement2,25→1,75,1,75→1,50 et1,50→1,40mm. Il conserve les variations de déplacement, P95, P99 et maximum élémentaire pour les deux répartitions de charge, les deux pièces et les régions globale et joint.

| Critère | Maximum observé sur les deux derniers raffinements | Seuil de stabilité utilisé | Conclusion |
|---|---:|---:|---|
| Déplacement maximal | 0,90 % | 2 % | Stable pour ce modèle |
| P95/P99 et pics locaux combinés | 27,71 % | 5 % | Non convergé |
| Pic global selle,1,50→1,40mm | +4,48 % | 5 % | Variation encore sensible |
| Pic global RHS,1,50→1,40mm | +16,81 % | 5 % | Non convergé |
| Pic RHS dans la région X=3 à25mm,1,50→1,40mm | +27,71 % | 5 % | Non convergé |

Les P95/P99 dans la selle augmentent encore de9,66 % et8,23 % entre1,50 et1,40mm. Dans le RHS global, les P95/P99 changent de4,82 % et4,40 %, mais le pic change de16,81 %. Dans la région de joint du RHS, le P99 change de5,31 % et le pic de27,71 %. La stabilité du déplacement ne permet donc pas de conclure à la convergence des contraintes locales.

**Statut du comparatif :** `GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED`. Le rapport est produit dans `simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v2.json` et `.csv` ; le script reproductible est `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_mesh_convergence_v2.py`.

## 5. Portée physique inchangée — limites majeures

Les quatre maillages représentent exactement la même idéalisation :

- continuité parfaite par nœuds partagés entre selle et RHS, donc aucune séparation, glissement ou compliance de cordon ; aucun volume de métal d'apport, gorge, racine, pied, zone affectée thermiquement ou défaut de soudure ;
- charge M5 remplacée par une traction uniforme sur un patch4×4mm ; aucun trou taraudé, filetage, vis, précharge, contact, flexion de vis, matage ou prying ;
- acier homogène E=210GPa, ν=0,30, Fy=355MPa seulement comme proxy ; nuance, état métallurgique, certificat, tolérance d'épaisseur, rayon de coin et position de couture RHS non confirmés ;
- section proximale X=−40mm totalement encastrée et extrémité X=+60mm libre ; raideur réelle du châssis robot inconnue ;
- effort haut2,1755kN hérité d'une ancienne sensibilité I1, non mesuré, non certifié stall/nominal et non mis à jour avec la masse réelle ;
- pas de plasticité, flambement/crippling, voilement local, contact non linéaire, fatigue, impact, vibrations, contraintes résiduelles ni benchmark indépendant du solveur.

Les comparateurs S355/FOS2=177,5MPa peuvent rester visibles comme repères de dépistage, mais **aucun seuil d'utilisation ne constitue un pass**. En particulier, le pic de170,31MPa à1,40mm ne donne pas une marge de conception exploitable : le pic RHS continue d'évoluer fortement et le joint parfait n'est pas le joint réel.

## 6. Décision et prochaine étape

Le maillage global peut suffire à suivre la rigidité de ce petit segment, mais il ne suffit pas à qualifier le chemin d'effort local. Ne pas libérer la V8 pour fabrication, déplacement télescopique sous charge véhicule ou levage.

La prochaine modélisation doit d'abord recevoir une définition d'assemblage vérifiable : procédé de fabrication de la selle, tracé des cordons ou fixation mécanique, taille et longueur de cordon réellement accessibles, métal d'apport, WPS/PQR, géométrie et nuance du RHS, fournisseur/certificat de vis et effort maximal réel de l'actionneur. Ensuite seulement, remplacer la liaison parfaite et le patch M5 par une liaison et un transfert de charge représentatifs, raffiner localement les pieds de cordon/coins/trous, et confronter le modèle à un second solveur ou à un essai instrumenté.

Aucun déplacement télescopique sous charge véhicule et aucun levage ne sont autorisés par cette étude.
