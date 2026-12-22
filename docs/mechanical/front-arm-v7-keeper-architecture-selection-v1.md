# Sélection V7 — architecture du capot d'arrêt flottant

**Date :** 14 décembre 2026
**Décision :** retenir comme architecture V7 de référence le capot en L avec âme transversale profonde, deux goussets latéraux et deux vis épaulées ISO 7379 DS6.5/M5.
**Statut :** candidat de conception ; validation géométrique et dépistage manuel préliminaire réalisés, mais aucune libération fabrication ou utilisation.

## 1. Décision d'architecture

Deux architectures candidates V7 ont été comparées :

- **Variante A — vis épaulées ISO 7379** : une âme transversale profonde porte un petit nez de contact sur l'extrémité du patin ; deux goussets lient l'âme aux pattes latérales épaisses. Les épaulements lisses des vis portent dans les lumières des pattes ; les filetages M5 sont engagés dans les joues externes.
- **Variante B — manchons et contre-alésages** : des manchons Ø8,2 mm sont logés dans des contre-alésages Ø8,3 × 4 mm, puis retenus par des vis M4. Cette variante a été créée pendant l'étude, puis écartée comme architecture de référence : le jeu radial calculé au pire cas dans le logement n'était que de 0,015 mm par côté, très sensible aux bavures, revêtements, contamination et capacité d'usinage. Son cas contrefactuel « une seule M4 reprend tout le cisaillement » dépassait le comparateur choisi.

La variante A est retenue pour la suite parce qu'elle utilise un élément de guidage/épaulement normalisé, évite le logement de manchon de très faible jeu et garde un chemin de cisaillement par épaulement lisse, distinct du filetage. La variante B n'est pas conservée comme variante active.

## 2. Géométrie V7 retenue

| Élément | Dimension candidate |
|---|---:|
| Nez de contact axial | 6,5 × 1,8 mm ; face utile 56 × 1,8 mm |
| Âme transversale profonde | 12 mm (épaisseur X) × 16 mm (hauteur Z) |
| Portée libre de calcul de l'âme | 68 mm |
| Deux goussets latéraux | blocs conceptuels, portée Y 26 mm |
| Deux joues/doublers externes | 22 × 24 × 12 mm |
| Vis épaulées | ISO 7379 DS6.5 / M5 × 0,8, classe 12.9 candidate |
| Épaulement lisse | Ø6,5 mm ; longueur 10 mm ; tolérance f9 utilisée pour le dépistage : 6,451–6,487 mm |
| Filetage M5 | longueur 9,5 mm ; engagement nominal visé 9,5 mm dans la joue de 12 mm |
| Tête | Ø10 × 4,5 mm ; six pans creux AF 3 mm |
| Pattes latérales du capot | 40 × 16 × 9,8 mm |
| Lumières oblongues | 7,2 × 6,8 mm |

La géométrie de référence est modélisée dans une scène indépendante I1. La toiture du RHS hôte est cachée dans la coupe de présentation ; aucune découpe de production n'est proposée.

## 3. Vérification du flottement

Le capot coulisse le long de l'épaulement lisse, dans la lumière oblongue. La tête retient la patte sans la bloquer axialement contre la joue.

| Contrôle | Valeur |
|---|---:|
| Jeu radial nominal épaulement/lumière | 0,15 mm par côté |
| Course géométrique nominale autour de l'épaulement | ±0,35 mm |
| Course de service retenue | 0 à +0,25 mm vers +X |
| Jeu axial nominal sous tête | 0,20 mm (épaulement 10,0 − patte 9,8) |
| Jeu axial mini dans l'empilement proposé | 0,15 mm |
| Jeu axial maxi dans l'empilement proposé | 0,50 mm |
| Course géométrique mini dans l'empilement proposé | 0,3315 mm par sens |
| Réserve au-delà de la course opérationnelle +0,25 mm | 0,0815 mm |
| Recouvrement minimal de la tête en bout de lumière à +0,25 mm | 1,015 mm |

L'empilement prend comme objectifs : largeur et longueur de lumière ±0,05 mm, épaisseur de patte ±0,05 mm, épaulement entre 10,00 et 10,25 mm. Les tolérances réelles de l'épaulement et du traitement de surface sont à confirmer auprès du fournisseur. Il faut éviter peinture, bavure ou dépôt dans la zone de glissement.

L'étude thermique antérieure donne 0,156 mm de croissance différentielle libre du patin candidat sur 50 mm à +40 °C. Avec la course opérationnelle +0,25 mm, la marge nominale restante vaut **0,094 mm**. L'iglide G reste un candidat non approuvé pour un patin plat ; ses données catalogue de bagues ne qualifient pas automatiquement ce contact.

## 4. Vis épaulées : dimension fournisseur à commander explicitement

Le modèle vise **DS6.5 / M5**, et non une référence générique « M5 shoulder screw ». Les sources consultées confirment l'existence de la géométrie ISO 7379 DS6.5/M5, l'épaulement de 10 mm, le filetage 9,5 mm, la tête de 10 × 4,5 mm et la classe 12.9 sur les versions acier. Le fournisseur doit toutefois confirmer par écrit la référence exacte, la classe, le diamètre d'épaulement et la tolérance f9 avant approvisionnement.

Attention : certains catalogues présentent également une variante M5 avec épaulement nominal de 6,0 mm. Elle n'est **pas interchangeable** avec l'épaulement DS6.5 utilisé dans la présente CAO et le calcul. La commande doit indiquer DS6.5/M5, épaulement 10 mm, classe 12.9 et le certificat matière.

La fiche fabricant Elesa+Ganter précise que le couple de serrage maximal ne doit pas être déduit de la seule classe 12.9 : les petites surfaces d'appui et les zones de transition de l'épaulement limitent le couple admissible. Aucun couple de serrage n'est donc prescrit dans cette étude. Il devra être fourni/validé à partir de la vis exacte, de la joue taraudée et du système de freinage.

## 5. Dépistage mécanique — résultats et limites

Deux charges sont conservées séparément :

| Cas | Charge axiale I1 | Source et statut |
|---|---:|---|
| Référence V6 | 1 228,8 N | Ancien dépistage à vide μ=0,30 × facteur 2 ; base d'actionnement non recalibrée pour la masse V4/V7 |
| Sensibilité haute | 2 175,5 N | Ancien scénario μ=0,30, pente 5°, charge latérale hypothétique 500 N, course 2 s, puis facteur 2 ; **pas** une poussée stall mesurée |

Comparateurs : acier S355 proxy, Fy/FOS2 = 177,5 MPa en normal et Fy/√3/FOS2 = 102,48 MPa en cisaillement ; épaulement acier classe 12.9, Rp0,2 minimum de comparaison 1 100 MPa et comparateur de flexion 550 MPa (FOS2).

Au scénario haut de 2,176 kN :

| Élément / vérification | Contrainte | Comparateur | Utilisation |
|---|---:|---:|---:|
| Âme profonde 12 × 16, charge ponctuelle au milieu | 96,3 MPa | 177,5 MPa | 54,3 % |
| Épaulement, combinaison cisaillement + flexion, une vis reprenant toute la charge | 420,6 MPa | 550 MPa | 76,5 % |
| Appui de la lumière sur un épaulement, une vis reprenant toute la charge | 35,5 MPa | 177,5 MPa | 20,0 % |
| Joue externe 22 × 24 × 12, charge entière d'un côté | 70,8 MPa | 177,5 MPa | 39,9 % |
| Groupe de soudure périphérique joue/RHS | 29,0 MPa | 102,5 MPa | 28,3 % |
| Transfert moyen âme/gousset | 11,3 MPa | 102,5 MPa | 11,1 % |
| Transfert moyen gousset/patte | 10,9 MPa | 102,5 MPa | 10,6 % |

Le groupe de soudure est calculé avec une gorge efficace de 2 mm **uniquement pour une sensibilité** ; ce n'est pas une gorge retenue ni un WPS/PQR. Les goussets sont représentés comme des blocs de transfert idéal dans la CAO ; la réalisation réelle des soudures, leurs excentricités, leur fatigue et leur distorsion restent à concevoir.

Le rapport de dépistage contient 37 lignes : 35 contrôles numériques passent leurs comparateurs, aucun ne dépasse, et 2 contrôles de pression au contact patin/nez sont rapportés **sans admissible**. À la charge haute, la pression de contact estimée sur le patin est 21,58 MPa. Elle ne peut pas être déclarée acceptable parce que l'application de patin plat n'est pas qualifiée et qu'aucun admissible fournisseur correspondant n'est disponible. Le booléen global du rapport signifie seulement « aucun dépassement parmi les contrôles disposant d'un comparateur », pas une qualification structurelle.

Le dépistage de taraudage M5 × 0,8 utilise un profil de base simplifié et 9,5 mm d'engagement. Une précharge illustrative de 50 % de la charge d'épreuve M5 classe 12.9 (13,8 kN selon ISO 898-1:2013) donne une demande de 6,9 kN. Ce calcul ne prescrit aucun couple d'installation et ne tient pas lieu de vérification complète des filets, de la dispersion de précharge, du desserrage ou de la fatigue.

## 6. Validation géométrique et maintenance

| Contrôle | Résultat |
|---|---:|
| Paires Stage 1 / composants fixes et capot | 66 |
| Paires capot / composants fixes sur 3 états | 288 |
| Candidats triangles BVH sur capot/fixes | 787 |
| Pénétrations détectées | **0** |
| Enveloppes d'accès aux clés six pans M5 | 2 |
| Obstructions d'accès | **0** |
| Jeu Stage 1 / patin | 0,50 mm |
| Jeu Stage 1 / âme du capot | 0,50 mm |
| Jeu nez / support | 0,20 mm |

La validation échantillonne les positions neutre, croissance +0,156 mm et course +0,25 mm. Elle ne constitue pas une preuve de mouvement continu ni de résistance.

Pour la maintenance, il faut décharger et immobiliser le bras, retirer le Stage 1, déposer les deux vis épaulées et retirer le capot. Le patin se retire ensuite de 56 mm dans un couloir de 60 mm (réserve géométrique 4 mm), avec 5,5 mm de dégagement latéral nominal. La force d'extraction, les bavures, la contamination et l'usure restent à tester.

## 7. Décision et actions obligatoires avant fabrication

**Architecture de référence V7 :** L-section à nez de contact, âme profonde 12 × 16 mm, deux goussets, joues 12 mm et vis épaulées ISO 7379 DS6.5/M5 classe 12.9. La variante personnalisée M4/manchon Ø8,2/contre-alésage Ø8,3 est écartée comme architecture principale à cause de son ajustement très serré et de sa dépendance à un logement usiné propre.

Avant toute fabrication :

1. Commander/obtenir un plan fournisseur certifié de l'exacte vis DS6.5/M5/10/12.9 et vérifier la tolérance de l'épaulement, la longueur, le rayon de raccordement, la tête et le couple autorisé.
2. Définir le taraudage borgne M5, le fond de trou, la profondeur utile, la sortie de taraud, le freinage et la procédure de serrage sans écraser les zones d'appui de la vis épaulée.
3. Dimensionner les soudures joue/RHS, âme/goussets/pattes, choisir le code de soudage, WPS/PQR et les contrôles ; vérifier la paroi RHS de 4,5 mm et la distorsion.
4. Qualifier le contact du nez sur un patin plat (matière, température, humidité, surface, durée, vitesse, pression, fluage) ; ne pas utiliser les données de bagues comme admissible automatique.
5. Mesurer la poussée maximale matérielle et logicielle de l'actionneur, son effort au blocage, les limites de courant et les réactions aux butées ; recalibrer les efforts avec les masses V4/V7 réelles.
6. Réaliser FEA/contact/fatigue, puis une maquette instrumentée et des essais de glissement, retenue, vibrations, contamination, cycles de maintenance et preuve de charge.

Aucune FEA, fatigue, soudure qualifiée, maquette, épreuve physique ni essai véhicule n'a été réalisé. **Ne pas fabriquer, ne pas lever de véhicule et ne pas déplacer le télescope sous charge véhicule sur la base de cette étude.**

## 8. Fichiers de référence

- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend`
- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v7_structural_keeper_concept.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v7_structural_keeper_concept.py`
- Dépistage : `simulation/experiments/mechanical-design/front_arm_v7_keeper_strength_screen_v1.py`
- Rapports : `cad/reports/robot/front_arm_v7_structural_keeper_concept.json`, `cad/reports/robot/front_arm_v7_structural_keeper_concept_validation.json`, `simulation/results/front_arm_v7_keeper_strength_screen_v1.json` et `.csv`
- Rendus : `assets/renders/front_arm_v7_structural_keeper_concept/`

## 9. Références de dimensions et de propriétés

- Elesa+Ganter, fiche ISO 7379, acier classe 12.9, épaulement rectifié, avertissement sur le couple limité par les surfaces d'appui et raccordements : `https://www.elesa-ganter.com/siteassets/PDF/EN/ISO%207379.pdf`.
- Jiangxin Fastener, variantes DS6/DS6.5, M5, longueurs d'épaulement dont 10 mm, classe 12.9 annoncée : `https://www.jiangxinfastener.com/product/shoulder-bolts/m5-hex-socket-shoulder-screws-iso-7379-high-tensile-steel-12-9.html`.
- Fasten.it, dimensions de la norme ISO 7379 et disponibilité de longueurs M5 : `https://www.fasten.it/en/search/suppliers/541`.
- ISO 898-1:2013, charge d'épreuve M5 classe 12.9 : `https://www.iteh.us/catalog/standards/cen/24cb4085-b59b-4927-877a-23b00bd73724/en-iso-898-1-2013`.
