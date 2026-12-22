<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Comparaison des solutions de palier radial flottant V3

**Statut : criblage catalogue et charge minimale. Aucune référence n'est sélectionnée pour fabrication.**

## 1. Question

Les deux NU204 ECP situés aux extrémités de l'arbre transversal V3 sont sous leur charge radiale minimale estimée dans les cas MuJoCo 420 et 720 kg. Le 6204 améliore ce critère, mais exige une bague extérieure coulissante dans son logement. Cette étude ajoute le N204 ECP : un roulement à rouleaux cylindriques de même encombrement que le NU204, mais avec les brides disposées sur la bague intérieure.

## 2. Références catalogue examinées

| Référence | d × D × B | C | C₀ | kᵣ | Vitesse de référence | Déplacement axial |
|---|---:|---:|---:|---:|---:|---|
| SKF NU 204 ECP | 20 × 47 × 14 mm | 28,5 kN | 22 kN | 0,15 | 17 000 tr/min | Interne, deux sens |
| SKF N 204 ECP | 20 × 47 × 14 mm | 28,5 kN | 22 kN | 0,12 | 17 000 tr/min | Interne, deux sens |
| SKF 6204 | 20 × 47 × 14 mm | 13,5 kN | 6,55 kN | 0,025 | 32 000 tr/min | Pas de flottement interne ; glissement d'une bague nécessaire dans ce montage |

Le N204 ECP a deux brides intégrales sur la bague intérieure et aucune bride sur la bague extérieure. Le NU204 ECP a deux brides sur la bague extérieure et aucune sur la bague intérieure. Les deux conceptions peuvent accommoder un déplacement axial relatif interne dans les deux sens. Le N204 demande cependant une géométrie d'appui différente :
- chemise/entretoise sur arbre : diamètre 25 à 40 mm ;
- appui de logement : diamètre 43 à 43,5 mm ;
- rayon de raccordement maximal : 1 mm côté appui et 0,6 mm suivant l'interface ;
- déplacement axial publié s ≤ 1 mm.

Le NU204 demande notamment un diamètre d'entretoise de 24 à 25,4 mm, un épaulement d'arbre d'au moins 28 mm et un appui de logement ne dépassant pas 41,7 mm.

## 3. Charge minimale au régime V3

Le régime retenu est 1 504,893 tr/min. Pour les roulements à rouleaux cylindriques, le criblage utilise la formule SKF :

`Frm = kr × (6 + 4 n/nr) × (dm/100)²`

avec `dm = (20 + 47)/2 = 33,5 mm`.

| Référence | Charge minimale estimée à 1 504,9 tr/min |
|---|---:|
| NU204 ECP, kᵣ = 0,15 | 106,96 N |
| N204 ECP, kᵣ = 0,12 | 85,57 N |

La baisse du N204 par rapport au NU204 est d'environ 20 %. C'est une amélioration significative, mais pas suffisante pour tous les cas.

### Réactions V3 des paliers extérieurs

| Cas | Gauche | Droite | NU204 | N204 |
|---|---:|---:|---|---|
| MuJoCo 420 kg, SF=2 | 67,85 N | 66,49 N | Échec aux deux côtés | Échec aux deux côtés |
| MuJoCo 720 kg, SF=2 | 98,66 N | 96,67 N | Échec aux deux côtés | Réussi aux deux côtés |
| Analytique bras défavorable | 120,23 N | 117,81 N | Réussi aux deux côtés | Réussi aux deux côtés |
| MuJoCo 720 kg + damping 0,02 | 192,84 N | 188,95 N | Réussi aux deux côtés | Réussi aux deux côtés |

Pour le cas 420 kg, le déficit du N204 est d'environ 17,7 N à gauche et 19,1 N à droite. Pour le cas 720 kg, le rapport réaction/minimum le plus faible est d'environ 1,13 : la marge reste modeste et doit être confirmée par le modèle complet et les données d'exploitation.

## 4. Comparaison avec le 6204 et viscosité réelle

Le minimum de charge du 6204 dépend de la viscosité cinématique de l'huile de base à la température réelle du roulement. À la vitesse V3, le minimum estimé est notamment :
- 46 cSt : 47,30 N ;
- 68 cSt : 61,38 N ;
- 100 cSt : 79,38 N ;
- 125 cSt : 92,11 N ;
- 150 cSt : 104,02 N.

Dans le cas 420 kg, le critère est satisfait aux deux extrémités tant que la viscosité de base reste sous environ 76,7 cSt. Dans le cas 720 kg, la limite correspondante est environ 134,4 cSt. Ces limites sont inversées à partir de la réaction la plus faible de chaque paire.

La viscosité nominale ISO VG à 40 °C n'est pas la viscosité à introduire automatiquement dans la formule. Il faut la viscosité de base au régime thermique réel. La graisse peut être utilisée, mais sa viscosité d'huile de base en service doit être connue.

## 5. Le problème de montage du 6204

Dans l'architecture proposée, la paire centrale 7204 DB/O localise axialement l'arbre. Le 6204 d'extrémité doit donc reprendre radialement et permettre le déplacement axial. Comme le 6204 ne permet pas ce déplacement à l'intérieur du roulement, une bague doit coulisser dans son siège.

Le criblage des ajustements donne les enveloppes suivantes :

### Bague intérieure / portée d'arbre Ø20

| Classe | Dimensions de portée | Ajustement extrême face à l'alésage 6204 | Observation |
|---|---:|---:|---|
| j6 | 19,996 à 20,009 mm | de 17 µm d'interférence à 4 µm de jeu | Option SKF pour charge tournante légère sur arbre acier |
| k5 | 20,002 à 20,011 mm | 2 à 19 µm d'interférence | Ajustement plus serré ; le jeu radial interne supérieur au normal peut être nécessaire |

Les réactions radiales calculées représentent au maximum environ 1,43 % de la capacité dynamique C du 6204. Le cas étudié se situe donc sous 0,05 C ; j6 est le point de départ correspondant aux conditions standard SKF pour une charge tournante légère sur bague intérieure. Cela ne garantit pas à lui seul l'interférence : le résultat calculé est un ajustement de transition. Le k5 n'est pas retenu sans choix du jeu interne adapté.

### Bague extérieure / logement Ø47

| Classe du logement | Alésage de logement | Jeu diamétral calculé face au diamètre extérieur SKF |
|---|---:|---:|
| H7 | 47,000 à 47,025 mm | 0 à 34 µm |
| H8 | 47,000 à 47,039 mm | 0 à 48 µm |

Ces enveloppes montrent une possibilité géométrique de jeu, mais le minimum calculé reste nul. Elles ne prouvent donc pas qu'un glissement axial fiable sera obtenu dans toutes les conditions, notamment avec la dilatation, le serrage d'un carter fendu et les tolérances de fabrication.

## 6. Effet des inversions de levage et d'abaissement

Le moteur change de sens entre la montée et la descente. Les vecteurs d'efforts des engrenages doivent encore être résolus avec leur signe exact, mais le montage doit anticiper une charge alternée ou de direction indéterminée sur les supports extérieurs.

SKF indique que les charges oscillantes sont traitées comme des charges tournantes pour la sélection des ajustements. Avec une charge de direction indéterminée, un ajustement serré est en principe souhaité sur les deux bagues ; lorsqu'une bague doit malgré tout coulisser pour la fonction non localisatrice, le risque de fluage et d'usure du siège doit être contrôlé.

Il en résulte un conflit de conception pour un 6204 monté avec bague extérieure libre :
- le jeu facilite la translation axiale ;
- le jeu peut favoriser la rotation lente de la bague extérieure et le fretting en cas de charge alternée ;
- un serrage de la bague extérieure supprime le déplacement axial que le montage doit fournir.

Le simple montage 6204/H7 ou H8 n'est donc pas accepté sans stratégie de protection contre le fluage et sans validation des charges dans les deux sens.

## 7. Concept alternatif : cartouche flottante antirotation pour 6204

Une possibilité à étudier serait :
1. monter la bague extérieure du 6204 serrée dans une cartouche en acier ;
2. faire coulisser la cartouche dans un alésage de logement ;
3. empêcher la rotation de la cartouche avec un guide longitudinal ou une clavette coulissante ;
4. laisser une course axiale définie et protéger les surfaces de glissement contre l'usure.

Cette approche sépare la retenue du roulement de la fonction de translation, mais ajoute un deuxième système de guidage. La clavette ou le guide doit permettre la translation sans coincement sous les réactions radiales. Il faut calculer la pression de contact, le frottement, la rigidité, l'usure, les jeux et le risque de grippage. Aucune dimension de cartouche n'est sélectionnée à ce stade.

## 8. Décision provisoire

- **NU204 ECP :** montage flottant simple et robuste en principe, mais minimum de charge non atteint dans les deux cas MuJoCo nominaux.
- **N204 ECP :** même encombrement, flottement interne et minimum plus faible. Il passe le cas 720 kg, mais pas le cas 420 kg. C'est un candidat sérieux pour poursuivre, sans être encore sélectionné.
- **6204 :** meilleur minimum de charge si la viscosité de l'huile de base est faible, mais son flottement externe devient délicat en présence d'inversions de charge. Il reste candidat si un siège anti-fluage validé ou une cartouche flottante peut être conçu.

Avant toute modification CAO, il faut :
1. calculer les forces signées des engrenages dans les deux sens moteur ;
2. examiner le N204 avec ses épaulements et appuis de logement spécifiques ;
3. déterminer la viscosité réelle de la graisse ou de l'huile à la température de fonctionnement ;
4. comparer la solution N204 avec un 6204 en cartouche flottante, y compris usure et rigidité ;
5. vérifier la course axiale réelle et les jeux de montage ;
6. réaliser le calcul ISO 281, la sécurité statique, le contrôle de lubrification et l'analyse des ajustements.

## 9. Références fabricant

- SKF NU204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP
- SKF N204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP
- SKF 6204 : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204
- SKF ajustements standard : https://www.skf.com/uk/products/rolling-bearings/principles-of-rolling-bearing-selection/bearing-selection-process/bearing-interfaces/seat-tolerances-for-standard-conditions
- SKF localisation axiale des bagues : https://www.skf.com/group/products/super-precision-bearings/principles/bearing-selection-process/bearing-interfaces/axial-location-of-bearing-rings

## 10. Fichiers de calcul

- `simulation/experiments/mechanical-design/compare_tr24x5_radial_float_bearing_alternatives_v1.py`
- `simulation/results/tr24x5_radial_float_bearing_alternatives_v1/tr24x5_radial_float_bearing_alternatives_v1.json`
- `simulation/results/tr24x5_radial_float_bearing_alternatives_v1/cylindrical_roller_minimum_load_comparison_v1.csv`
- `simulation/results/tr24x5_radial_float_bearing_alternatives_v1/6204_viscosity_load_comparison_v1.csv`


## Nouvelle étude — compatibilité de montage du N204 ECP

Le rapport `docs/mechanical/tr24x5-n204-floating-mount-compatibility-v1.md` examine le N204 avec la géométrie V3 réellement extraite de Blender.

Les portées extérieures Ø20 × 14 mm et les entretoises OD25 mm correspondent nominalement aux interfaces de la fiche N204. Le point manquant est le logement : SKF donne un épaulement de logement Dₐ entre 43 et 43,5 mm, absent de l'enveloppe fendue actuelle, qui ne définit pas de surface usinée. Les jeux axiaux entre épaulements, portées et entretoises doivent également être clarifiés.

Le N204 utilise un flottement axial interne `s ≤ 1 mm`. La sensibilité thermique maximale étudiée est de 0,268 mm ; cette valeur reste inférieure à l'enveloppe catalogue, sans valider les tolérances cumulées ni l'interprétation de `s` comme course par sens. SKF permet de fixer les deux bagues des roulements cylindriques qui absorbent le déplacement axial en interne, ce qui évite de faire coulisser la bague extérieure dans le carter.

Le N204 devient donc le candidat prioritaire pour une étude CAO de détail, mais il échoue toujours au critère de charge minimale dans le cas MuJoCo 420 kg et passe le cas 720 kg avec une marge limitée. Aucun changement de CAO n'est réalisé.


## NU202 ECP — vérification de la section locale Ø15 mm

Le candidat NU202 a été complété par un écran de poutre à section variable. Deux cols Ø15 × 11 mm sont modélisés aux paliers extérieurs, avec flexion dans le plan des engrenages, poids propre dans le plan orthogonal et couple transmis par chaque branche.

Le cas nominal 420 kg donne une contrainte nominale combinée de Von Mises maximale d'environ 4,19 MPa dans le col ; le cas analytique défavorable 7,43 MPa. Le cas damping non calibré atteint 11,93 MPa. Aucun facteur de concentration au raccordement ni calcul de fatigue n'est inclus : le col n'est donc pas validé. Voir `docs/mechanical/tr24x5-nu202-stepped-shaft-screen-v1.md`.


## Suite — arbre monobloc pour le candidat NU202

Le candidat NU202 a ensuite été étudié avec une géométrie d'arbre plus complète : portées extérieures Ø15 × 11 mm et épaules Ø22, portées centrales 7204 Ø20 × 14 mm et épaules Ø28, toutes intégrées au même arbre tourné théorique. Les réactions et contraintes de raccordement sont documentées dans `docs/mechanical/tr24x5-nu202-monobloc-shaft-screen-v1.md`. Aucun roulement n'est encore sélectionné et aucune CAO V3 n'est modifiée.
