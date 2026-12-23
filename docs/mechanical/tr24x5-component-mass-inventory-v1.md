<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — inventaire massique des composants du portique d'essai

**Date :** 23 décembre 2026  
**Statut :** `PARTIAL_COMPONENT_MASS_REGISTER_NO_COMPLETE_ASSEMBLY_MASS_NO_RELEASE`  
**Périmètre :** portique d'essai du système de levage à deux vis TR24×5.

## 1. Pourquoi ce registre

La masse des seuls membres rectilignes du portique a été estimée entre 42,55 et 90,46 kg selon 27 combinaisons de sections candidates. D'autres masses apparaissaient déjà dans les études de mécanisme, de transmission, de roulements, de moteurs et de réducteurs. Ce registre les réunit sans fusionner les hypothèses, les calculs de géométrie, les références catalogue et les composants non identifiés.

## 2. Mécanisme testé et chariot de réglage du banc : deux pièces différentes

La valeur de **17,1 kg** du modèle de partage de charge correspond au sous-ensemble mobile du mécanisme de levage simulé dans `simulation/models/tr24x5_wedge_lift_mujoco_v3.xml` :

- corps `lift_carriage` : 15,0 kg ;
- six rouleaux : 6 × 0,20 kg = 1,20 kg ;
- deux suiveurs : 2 × 0,45 kg = 0,90 kg.

Total : **17,10 kg**, masse inertielle supposée dans le modèle, non mesurée. Ce groupe appartient au mécanisme de levage testé. Il ne correspond **pas** au chariot horizontal qui règle l'excentricité de la ligne de charge sur le portique d'essai.

Le chariot de réglage du portique, ses rails, blocs, patins et son verrouillage sont représentés comme des enveloppes de packaging de 170×190×64 mm et des éléments visuels. Leur masse réelle et leur centre de gravité ne sont pas renseignés ; ils sont maintenant identifiés séparément dans la ligne `BENCH_ECCENTRIC_CARRIAGE_GUIDES`.

## 3. Masses calculées et hypothèses disponibles

| Composant | Quantité | Masse enregistrée | Base | Statut |
|---|---:|---:|---|---|
| Membres du portique (traverse, montants, grille de base) | 1 jeu alternatif | 42,55–90,46 kg | Profilés théoriques, acier 7850 kg/m³ | Géométrie théorique; sections non sélectionnées |
| Chariot mobile | 1 | 15,00 kg | Hypothèse du modèle | Non pesé |
| Rouleaux | 6 | 1,20 kg total | 0,20 kg chacun | Non pesés |
| Suiveurs | 2 | 0,90 kg total | 0,45 kg chacun | Non pesés |
| Vis TR24×5 | 2 | 3,94 kg total | 1,971 kg par vis, enveloppe cylindrique haute | Théorique, non pesé |
| Arbre transversal V3 | 1 | 1,032 kg | Barre principale Ø18 × 516,5 mm | Théorique, non pesé |
| Arbre d'entrée du train central | 1 | 0,370 kg | Enveloppe pleine Ø20 × 150 mm de l'écran V3 | Théorique; frontière d'interface à clarifier |

Le calcul de vis utilise une approximation cylindrique : diamètre de noyau sur la partie non filetée et diamètre majeur sur la longueur filetée. Le volume réel du filet et les masses commerciales ne sont pas certifiés.

## 4. Options catalogue alternatives

Les masses disponibles pour les moteurs avec frein sont : M400 = 2,0 kg et M750 = 3,4 kg. Aucun des deux n'est sélectionné. Les masses des réducteurs candidats sont : PLE040 = 0,4 kg, PLE060 = 0,9 kg, PLE080 = 2,2 kg et AB090 = 6,4 kg. Ces options ne doivent pas être additionnées entre elles. La compatibilité moteur/réducteur et leur capacité pour le cycle réel ne sont pas libérées.

L'arbre d'entrée de 0,370 kg (enveloppe V3) est exclu du sous-total ci-dessous, car sa frontière exacte avec l'arbre moteur et le réducteur n'est pas fermée. L'inclure avant clarification pourrait compter deux fois une pièce ou une partie d'interface.

## 5. Composants identifiés, mais sans masse

La nomenclature préliminaire contient 12 roulements : six SKF 7204 BEGAP, cinq SKF NU 204 ECP et un SKF 6204. Les masses unitaires fabricant ne sont pas encore saisies.

Le plan d'instrumentation contient 13 canaux d'appareils : trois cellules d'effort, deux transducteurs de couple, deux codeurs, deux mesures de position et quatre températures. Leurs références, supports, câbles et masses restent à obtenir.

Les masses manquantes concernent également le chariot horizontal de réglage excentré et ses guidages, les engrenages coniques, moyeux et accouplements, écrous et porte-écrous, actionneur et plateau, cartouches et carters de paliers, variateur et alimentation, éprouvette et outillage, platines/raidisseurs/ancrages, protections, fixations et métal de soudure.

## 6. Sous-total partiel disponible

Le seul sous-total publié est **64,62 à 112,53 kg**. Il combine uniquement :

- les membres rectilignes du portique, selon les alternatives de sections ;
- le groupe mobile du mécanisme de levage testé (17,1 kg) ;
- les deux enveloppes de vis TR24×5 ;
- la barre principale d'arbre transversal V3.

Ce sous-total exclut les arbres d'entrée dont la frontière est ambiguë, les moteurs et réducteurs candidats, les roulements, les engrenages, l'instrumentation, l'actionneur, les carters, les joints, les ancrages, les fixtures et les accessoires. Il **ne représente donc pas la masse totale** du portique d'essai.

## 7. Prochaines mesures nécessaires

1. Confirmer les références moteur, réducteur, roulements, capteurs, actionneur et engrenages.
2. Récupérer les masses nettes constructeur et les plans d'intégration des variantes exactement commandables.
3. Mesurer ou extraire les volumes CAO des pièces non cataloguées, avec matière et densité documentées.
4. Clarifier les frontières entre arbre moteur, arbre d'entrée du train, réducteur et accouplements pour éviter tout double comptage.
5. Déterminer les centres de gravité de chaque élément, puis peser les sous-ensembles et le portique assemblé.
6. Contrôler le fit-up de la plaque du module V3 transformée dans le portique V2 : son débord de 15 mm de chaque côté doit être résolu avant de détailler les liaisons.

Aucun centre de gravité global ni masse totale n'est encore disponible. Aucune section ou pièce de fixation n'est approuvée. Aucun achat, perçage, fabrication ou chargement n'est autorisé par ce registre.

## 8. Fichiers et reproduction

- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_component_mass_inventory_v1.py`
- JSON : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.json`
- CSV : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.csv`
- Rapport généré : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.md`
- Tests : `tests/test_tr24x5_component_mass_inventory_v1.py`


## 9. Réconciliation des repères et centres de gravité locaux

L'audit `docs/mechanical/tr24x5-local-cg-coordinate-audit-v1.md` calcule le CG local du groupe mobile MuJoCo de 17,1 kg et celui de l'enveloppe de la paire de vis. L'implantation V2 transforme maintenant les CG des vis et de la barre transversale dans le repère candidat du portique; le CG global du banc reste inconnu.


## 10. Géométrie du portique V2 et masse de la charpente

L'intégration candidate du module V3 maintient les appuis métrologiques à 280 mm suivant X et les deux axes de vis à 440 mm suivant Y. Les longerons longitudinaux sont maintenant centrés à Y=±300 mm et les traverses de base ont une portée physique de 650 mm. Le modèle de poids propre V2 a été recalculé sur 162 cas : masse des seuls tubes 42,55–90,46 kg; CG Z des tubes 314,31–541,98 mm.

Le sous-total de 64,62–112,53 kg comprend les membres tubulaires, le groupe mobile simulé de 17,1 kg, les deux enveloppes de vis et la barre d'arbre transversal V3. Il demeure partiel et n'est pas la masse totale du banc.
