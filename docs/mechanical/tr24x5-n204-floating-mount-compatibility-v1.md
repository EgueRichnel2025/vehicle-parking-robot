<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Compatibilité du SKF N204 ECP avec le montage de palier flottant V3

**Statut : candidat le plus prometteur à approfondir, sans sélection finale. Le montage des portées et des carters demeure à concevoir.**

## 1. Pourquoi le N204 mérite une étude spécifique

Le N204 ECP conserve l'encombrement nominal de l'actuel NU204 ECP, mais son architecture est différente :
- deux brides intégrales sur la bague intérieure ;
- aucune bride sur la bague extérieure ;
- déplacement axial interne dans les deux directions ;
- déplacement admissible catalogue `s ≤ 1 mm`.

Le N204 permet ainsi de retenir les deux bagues dans leurs sièges et d'absorber le déplacement axial à l'intérieur du roulement. On évite le siège extérieur libre envisagé pour le 6204, source potentielle de fluage et de fretting sous charge alternée.

Source fabricant : SKF N204 ECP, fiche produit et dessin d'encombrement : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP

## 2. Données catalogue vérifiées

| Grandeur | SKF N204 ECP |
|---|---:|
| Alésage d | 20 mm |
| Diamètre extérieur D | 47 mm |
| Largeur B | 14 mm |
| Diamètre d₁ de l'épaulement de bague intérieure | ≈ 29,7 mm |
| Diamètre E de piste de bague extérieure | 41,5 mm |
| Déplacement axial admissible s | ≤ 1 mm |
| Capacité dynamique C | 28,5 kN |
| Capacité statique C₀ | 22 kN |
| Facteur de charge minimale kᵣ | 0,12 |
| Vitesse de référence | 17 000 tr/min |
| Vitesse limite | 19 000 tr/min |
| Brides de bague intérieure | 2 |
| Brides de bague extérieure | 0 |

Données d'épaulements SKF :
- diamètre dₐ du manchon/entretoise : 25 à 40 mm ;
- diamètre Dₐ de l'épaulement de logement : 43 à 43,5 mm ;
- rayon rₐ maximal : 1 mm ;
- rayon rᵦ maximal : 0,6 mm.

Le `d₁ ≈ 29,7 mm` est le diamètre d'épaulement de la bague intérieure elle-même ; il ne doit pas être confondu avec le diamètre de portée d'arbre ni avec le diamètre dₐ du manchon.

## 3. Vérification par rapport à la géométrie V3 réelle

L'inspection de la scène Blender V3 a identifié :
- deux portées extérieures Ø20 × 14 mm aux centres X = −420 et −20 mm ;
- deux épaulements d'arbre Ø28 mm, largeur 4 mm, centrés à X = −430 et −10 mm ;
- deux entretoises OD25 mm, largeur 3 mm, centrées à X = −410 et 0 mm ;
- deux enveloppes de logements 68 mm de diamètre extérieur et 22 mm de largeur.

### Correspondances nominales

| Élément V3 | Dimension nominale | Exigence N204 | Résultat |
|---|---:|---:|---|
| Portée gauche | Ø20 × 14 mm | alésage 20 × largeur 14 | Correspondance nominale |
| Portée droite | Ø20 × 14 mm | alésage 20 × largeur 14 | Correspondance nominale |
| Entretoise gauche | OD25 mm | dₐ = 25 à 40 mm | À la limite basse |
| Entretoise droite | OD25 mm | dₐ = 25 à 40 mm | À la limite basse |
| Épaulement de logement gauche/droit | Non modélisé comme surface fonctionnelle | Dₐ = 43 à 43,5 mm | À concevoir |

Les portées Ø20, les épaules et les entretoises sont des maillages séparés dans Blender, pas une preuve d'arbre monobloc ou d'assemblage résistant. Les jeux axiaux déjà mesurés dans la scène restent présents :
- épaulement gauche → portée : 1,0 mm ;
- portée gauche → entretoise : 1,5 mm ;
- portée droite → épaulement : 1,0 mm ;
- épaulement droit → entretoise : 6,5 mm.

Ces jeux ne prouvent pas une retenue axiale de la bague intérieure. Le dessin de détail devra établir des surfaces d'appui continues et un montage serré sans précharge parasite.

### Logement

Le logement V3 actuel est une enveloppe fendue sans alésage usiné ni épaulement fonctionnel. Il faut y concevoir :
- un siège cylindrique Ø47 mm avec sa tolérance ;
- des lèvres/couvercles d'appui compatibles avec Dₐ = 43 à 43,5 mm ;
- un maintien axial du roulement sans bloquer son déplacement interne ;
- une ligne de joint et une fixation qui ne déforment pas excessivement la bague extérieure ;
- un accès de montage/démontage du roulement séparable.

Le carter N204 ne peut pas être validé à partir de la seule enveloppe Ø68 × 22 mm.

## 4. Charge minimale — résultat inchangé

À 1 504,893 tr/min, la formule SKF des roulements à rouleaux cylindriques donne :

`Frm = kr × (6 + 4 n/nr) × (dm/100)²`

Pour le N204 ECP (`kr = 0,12`, `nr = 17 000 tr/min`, `dm = 33,5 mm`) :

`Frm ≈ 85,57 N`

| Cas | Réaction gauche | Réaction droite | Critère N204 |
|---|---:|---:|---|
| MuJoCo 420 kg, SF=2 | 67,85 N | 66,49 N | Échec aux deux côtés |
| MuJoCo 720 kg, SF=2 | 98,66 N | 96,67 N | Réussi aux deux côtés |
| Analytique bras défavorable | 120,23 N | 117,81 N | Réussi aux deux côtés |
| MuJoCo 720 kg + damping 0,02 | 192,84 N | 188,95 N | Réussi, mais cas damping non calibré |

Le N204 réduit de 20 % la charge minimale calculée par rapport au NU204 ECP (106,96 N). Il passe le cas nominal 720 kg avec une marge de seulement 1,13 au côté le moins chargé. Il ne passe pas le cas 420 kg ; aucune marge ou sécurité ne doit être inventée pour le faire passer.

## 5. Course thermique

La paire 7204 centrale est prise comme référence axiale. Les distances des paliers extérieurs sont de 177 mm à gauche et 223 mm à droite. Les scénarios thermiques précédents, avec coefficients génériques acier/aluminium, donnent une valeur absolue maximale d'environ 0,268 mm.

Le N204 annonce `s ≤ 1 mm`. À simple titre de comparaison d'enveloppe, il resterait environ 0,732 mm au-delà du déplacement thermique maximal de ces scénarios.

**Précaution :** la documentation produit indique `s max 1 mm`, mais cette étude ne l'interprète pas comme ±1 mm par côté. Il faut confirmer avec SKF la définition de la course totale, le point de montage initial, la plage admissible dans chaque sens et les jeux internes/externes à conserver. Les tolérances d'assemblage, gradients thermiques et déformations du carter restent à ajouter.

## 6. Ajustements — principe à confirmer, pas de choix de fabrication

Le guide SKF indique :
- pour les charges oscillantes, considérer la bague concernée comme soumise à une charge tournante ;
- pour une charge de direction indéterminée, un ajustement serré des deux bagues est généralement recherché afin d'éviter le fluage ;
- les roulements cylindriques qui accommodent le déplacement axial à l'intérieur du roulement peuvent être montés avec les deux bagues ajustées serrées, sans imposer un siège extérieur coulissant.

Pour le criblage V3, les réactions d'extrémité restent très inférieures à 0,05 C du N204. Les tableaux SKF standard donnent donc un point de départ j6 sur l'arbre acier Ø20 pour la charge tournante légère de la bague intérieure (diamètre >17 à 100 mm). Pour le logement acier/fonte soumis à une direction de charge indéterminée et sans translation axiale de bague extérieure, le tableau SKF de tolérances de siège doit guider l'évaluation d'un ajustement serré correspondant à la charge légère/variable (M7 dans le tableau standard).

Cela reste une recommandation de premier passage. Les classes j6/M7 ne sont pas des choix libérés pour le projet. Il faut calculer le jeu/interférence réel avec les tolérances Normal du roulement, les matériaux, la déformation du logement fendu, les chocs et le jeu radial interne après montage. La classe de jeu CN du produit standard pourrait nécessiter réexamen si l'interférence réduit trop le jeu en fonctionnement.

## 7. Comparaison finale des trois options

| Critère | NU204 ECP | N204 ECP | 6204 |
|---|---|---|---|
| Encombrement | 20 × 47 × 14 | 20 × 47 × 14 | 20 × 47 × 14 |
| Minimum radial calculé à 1 505 tr/min | 106,96 N | 85,57 N | Dépend de la viscosité |
| Déplacement axial | Interne | Interne | Externe par glissement d'une bague |
| Anneau extérieur à coulisser dans carter | Non | Non | Oui dans l'architecture actuelle |
| Risque de fluage du siège extérieur | Faible avec ajustement adapté | Faible avec ajustement adapté | Préoccupant avec charge alternée si le siège est lâche |
| Cas 420 kg | Échec | Échec | Passe à 68 cSt dans le modèle |
| Cas 720 kg | Échec | Réussi de justesse | Passe jusqu'à environ 134,4 cSt |
| État de la CAO | Concept NU204 actuel | Nouveau logement/épaulements à développer | Cartouche/siège flottant à concevoir |

## 8. Décision d'étude

Le **N204 ECP est le candidat prioritaire pour une prochaine étude de détail**, car il réunit :
- la même enveloppe 20 × 47 × 14 mm que les supports V3 ;
- un déplacement axial interne ;
- la possibilité de retenir les deux bagues sans compter sur le glissement de l'une d'elles dans le carter ;
- une charge minimale inférieure à celle du NU204.

Il ne remplace pas automatiquement le NU204 :
- le cas 420 kg reste sous-chargé ;
- la charge de calcul 720 kg ne donne qu'une marge minimale ;
- les surfaces d'appui de logement Dₐ = 43–43,5 mm ne sont pas dessinées ;
- l'arbre et les bagues nécessitent des ajustements, une continuité physique et un contrôle du jeu radial ;
- la course interne de 1 mm doit être confirmée pour l'application.

Aucune modification Blender n'est faite. L'étude de vie ISO 281, sécurité statique, lubrification, contamination, température, fatigue du siège et validation fabricant reste nécessaire.

## 9. Références

- SKF N204 ECP — fiche produit et données de montage : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP
- SKF Rolling Bearings catalogue, section B.6 « Bearing interfaces », conditions de rotation, tableau 6 (arbres) et tableau 8 (logements) : https://www.skf.com/binaries/pub12/Images/0901d196802809de-Rolling-bearings---17000_1-EN_tcm_12-121486.pdf
- ISO 286-2:2010, édition actuelle confirmée en 2026 : https://www.iso.org/standard/54915.html

## 10. Fichiers de calcul

- `simulation/experiments/mechanical-design/audit_tr24x5_n204_mount_compatibility_v1.py`
- `simulation/results/tr24x5_n204_mount_compatibility_v1/tr24x5_n204_mount_compatibility_v1.json`
- `simulation/results/tr24x5_n204_mount_compatibility_v1/n204_interface_audit_v1.csv`
- `simulation/results/tr24x5_n204_mount_compatibility_v1/n204_minimum_load_checks_v1.csv`
- `tests/test_tr24x5_n204_mount_compatibility_v1.py`
