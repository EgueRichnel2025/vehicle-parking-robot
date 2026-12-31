# Compact V2 — retenue oblique des axes de galets par col et bossage intégré

**Statut :** `INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_STRUCTURAL_VALIDATION`  
**Portée :** géométrie CAO et contrôles d'enveloppe sur les 144 extrémités des 72 axes de galets de huit roues Mecanum.  
**Décision :** conserver la famille col + bossage avec vis axiale comme candidate géométrique à examiner. Aucune vis, aucun taraudage, matériau, roulement, capacité ou architecture de retenue n'est sélectionné.

## 1. Fonction visée et distinction mécanique

Cette étude traite uniquement de la retenue axiale du **pin fixe** qui porte chaque galet. Une vis traverserait un passage oblique dans la flasque et le monobloc araignée, puis se reprendrait dans un trou borgne à l'extrémité du pin. Un petit col intégré au monobloc relie celui-ci à un bossage cylindrique dont le siège de tête est perpendiculaire à l'axe de la vis.

Cette fonction n'est pas la retenue axiale du **galet tournant**. Les surfaces de butée du galet, son jeu axial, les rondelles de butée, la lubrification et le système de palier restent à définir séparément.

## 2. Architecture géométrique étudiée

| Élément | Valeur de scénario |
|---|---:|
| Fût de vis | Ø2,0 mm |
| Passage de dégagement dans la flasque et le monobloc | Ø2,4 mm dans le monobloc ; Ø2,8 mm dans la flasque |
| Col intégré | Ø3,4 mm |
| Bossage de tête | Ø5,4 mm |
| Siège de tête | Ø4,4 × 1,05 mm |
| Tête représentée | Ø3,6 × 1,0 mm, retrait nominal 0,05 mm |
| Perçage borgne représenté dans le pin | Ø1,7 mm × 3,0 mm d'engagement de scénario |
| Enveloppe de racine de filet | Ø1,3 mm, cylindre lisse de vérification uniquement |

Les dimensions M2 sont des enveloppes de présentation/contrôle : elles ne constituent pas une sélection de vis normalisée. Aucun filet réel, pas, classe de tolérance, forme de fond de filet, couple, précharge, frein-filet, rondelle ou procédure de montage n'est modélisé.

Le col et le bossage sont fusionnés au monobloc candidat. Les perçages sont réalisés séparément dans les maillages candidats du monobloc, de la flasque et du pin. Les pièces source restent dans le fichier et sont masquées dans la vue de présentation ; le fichier source V3 n'est jamais écrasé.

## 3. Étendue et vérification indépendante

La scène candidate a été rouverte dans un processus Blender indépendant. L'audit retrouve :

- 72 pins source et 72 pins candidats avec deux trous borgnes chacun ;
- 16 monoblocs araignée candidats et 16 flasques candidates ;
- 144 emplacements de retenue, soit 9 par monobloc et 9 par flasque ;
- 144 enveloppes de fût, 144 enveloppes de racine de filet et 144 enveloppes de tête.

Tous les 16 monoblocs, 16 flasques et 72 pins candidats ont un maillage fermé/manifold, à une composante connexe, avec un volume positif. Les 144 sièges de tête ont été échantillonnés sur 192 points chacun (27 648 points au total) ; chaque point est soutenu par la face plane du siège, dans les tolérances géométriques d'échantillonnage du rapport.

### Interface monobloc–flasque

Un volume d'intersection Boolean 3D n'est pas un critère fiable pour deux solides partageant une face coplanaire : son résultat peut dépendre de la triangulation des surfaces confondues. L'audit indépendant utilise donc la même méthode de clipping de triangles projetés que l'audit mécanique de référence : il identifie la vraie face de base du monobloc (et non la pointe de la clé qui dépasse de 1 mm), puis calcule l'aire de recouvrement dans le plan local XZ.

| Indicateur | Résultat candidat |
|---|---:|
| Interfaces examinées | 16/16 |
| Écart maximal des plans de contact | ≤0,0001 mm |
| Recouvrement projeté minimal | environ 1 562,96 mm² |
| Fraction minimale de la face du monobloc soutenue | environ 96,12 % |
| Aire non soutenue maximale | environ 63,07 mm² |

L'aire non soutenue maximale est inférieure à celle de la géométrie source dans les 16 interfaces examinées. Il s'agit d'une mesure de recouvrement projeté, pas d'une pression de contact, d'un assemblage préchargé ni d'une preuve de transfert d'effort.

### Dégagements nominaux et largeur

| Indicateur | Minimum / résultat |
|---|---:|
| Ligament radial estimé au bord de flasque autour du passage oblique | environ 2,014 mm |
| Paroi radiale du col autour du passage Ø2,4 | 0,50 mm |
| Paroi radiale du bossage autour du siège Ø4,4 | 0,50 mm |
| Matière radiale restante dans le pin autour du perçage Ø1,7 | environ 3,094 mm |
| Jeu radial fût Ø2,0 / passage Ø2,4 | 0,20 mm |
| Jeu radial tête Ø3,6 / siège Ø4,4 | 0,40 mm |
| Jeu radial enveloppe de racine Ø1,3 / perçage Ø1,7 | 0,20 mm |
| Largeur totale du paquet de roue au scénario | environ 43,287 mm |
| Marge restante sur la référence de 44 mm | environ 0,713 mm |

Ces marges sont des résultats nominaux de maillage. Elles ne comprennent pas les tolérances, faux-ronds, revêtements, bavures, déformations, jeux de montage ou déflexions en charge. La marge de paquet de 0,713 mm est particulièrement faible et doit être traitée comme un risque d'intégration, pas comme une marge industrielle acceptée.

Huit emplacements représentatifs (un par module de roue) ont en outre subi des contrôles d'intersection volumique exacts pour le fût, la tête et l'enveloppe de filet avec les pièces parentes correspondantes. Les résultats complets sont dans le JSON. Ils ne remplacent pas une étude de tolérances pour les 144 assemblages physiques.

## 4. Ce que cette candidate ne valide pas

- La matière, la dureté, la profondeur de traitement, la résistance au cisaillement/arrachement du taraudage et la longueur minimale d'engagement du pin.
- La classe de vis, le filet réel, la précharge, le couple d'installation, le desserrage sous vibration, la corrosion ou la maintenance.
- La flexion locale et la résistance du bossage, du col, du monobloc et de la flasque ; la pression de contact, le matage, la fatigue, le déchirement de bord ou le flambement.
- La retenue axiale du galet tournant, ses surfaces de butée, son jeu, ses roulements/bagues, sa lubrification et sa durée de vie.
- Les charges réelles par galet, le spectre de mission, les chocs, la traction, le freinage, la dynamique véhicule ou le partage de charge.
- Une FEA de résistance, une validation indépendante de dimensionnement, un essai de couple, une preuve de charge ou un essai physique.

Le pin, les galets, les flasques, le monobloc et les supports de palier de la scène restent des proxies CAO. Aucune pièce n'est libérée pour fabrication ou fonctionnement chargé.

## 5. Décision et portes restantes

La famille « col + bossage intégré + vis axiale dans le pin » est suffisamment cohérente géométriquement pour être gardée comme candidate d'architecture. Elle n'est pas une sélection mécanique finale. Les prochaines preuves nécessaires sont :

1. confirmer la géométrie réelle du pin et du support, ainsi que le matériau et le traitement de surface ;
2. choisir une norme et une référence de vis appropriées, puis qualifier le taraudage et son engagement dans le pin ;
3. démontrer la retenue contre desserrage et les cas de charge axiaux/vibratoires ;
4. fermer séparément la poussée axiale du galet tournant et la sélection du palier ;
5. établir les cas de charge, tolérances, critères de résistance/fatigue, puis corréler les calculs à un essai instrumenté.

`ROB-02` et `MOB-01` restent `BLOCKED`. Les autorisations de sélection matérielle, d'analyse structurelle, de fabrication, de mouvement chargé et de levage restent `false`.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py
python -m pytest -q tests/test_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py
```

Artefacts :
- Constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py`
- Scène candidate : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend`
- Rapport de build : `simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.json`
- Validateur de réouverture : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py`
- Rapport indépendant : `simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1_validation.json`
- Registre CSV des 144 extrémités : `simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.csv`
- Tests : `tests/test_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py`
