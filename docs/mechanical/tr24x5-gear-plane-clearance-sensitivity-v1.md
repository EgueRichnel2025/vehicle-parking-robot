<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Sensibilité du plan de transmission : jeux CAO et réactions de paliers

**Statut : balayage 1D de packaging et de réactions poutre. Ce document n'est ni une optimisation géométrique 3D, ni une vérification de tolérances, ni une validation de roulements.**

## 1. Question étudiée

L'assemblage double V2 a déplacé le plan des engrenages de `Y = −290 mm` à `Y = −263 mm` pour éviter les interférences avec les cartouches de roulements. Le jeu minimal AABB obtenu au plan actuel est de 4 mm. Le nouveau criblage de roulements V3 a ensuite montré que cette position accroît fortement les réactions locales calculées aux deux rangées de la paire fixe 7204.

Cette étude balaie la translation du groupe de transmission complet autour de la position actuelle, afin de quantifier le compromis entre le jeu géométrique minimal et les réactions radiales. Le groupe déplacé comprend l'arbre transversal, les ébauches coniques de sortie, les boîtiers de renvoi à angle droit, l'engrenage d'entrée et l'extrémité libre de l'arbre d'entrée. Les paliers fixes des vis, les arbres de vis et les centres de roulements de l'arbre d'entrée restent à leurs stations actuelles.

## 2. Méthode et limites de la géométrie

Les décalages testés sont −6, −3, 0, +3, +6, +9 et +12 mm par rapport à la V2. Les jeux AABB sont recalculés par translation rigide : chaque jeu de la V2 est augmenté du même décalage. Les réactions des vis et de l'arbre d'entrée sont recalculées avec le modèle de poutre Euler–Bernoulli utilisé dans la V3, en déplaçant le point d'engrènement et en allongeant la portée de l'arbre d'entrée. Les charges de denture restent inchangées.

Cette méthode ne déplace pas la géométrie Blender et ne détecte pas les collisions réelles entre surfaces 3D. Elle ne vérifie ni les vis, boulons, tolérances, outils de montage, déformations, dilatations ou accès d'assemblage. Les valeurs négatives de jeu indiquent un chevauchement des AABB, pas une interférence solide détaillée démontrée.

## 3. Résultats du balayage

| Décalage du groupe | Plan d'engrènement Y | Jeu AABB minimal | Réaction 7204 A vis | Réaction 7204 B vis | Réaction 6204 entrée | Réaction NU204 entrée |
|---:|---:|---:|---:|---:|---:|---:|
| −6 mm | −269 mm | −2 mm | 385,59 N | 524,83 N | 225,17 N | 507,93 N |
| −3 mm | −266 mm | 1 mm | 407,71 N | 546,93 N | 240,88 N | 523,64 N |
| 0 mm | −263 mm | 4 mm | 429,46 N | 568,61 N | 256,59 N | 539,35 N |
| +3 mm | −260 mm | 7 mm | 450,82 N | 589,88 N | 272,30 N | 555,06 N |
| +6 mm | −257 mm | 10 mm | 471,79 N | 610,73 N | 288,00 N | 570,77 N |
| +9 mm | −254 mm | 13 mm | 492,38 N | 631,16 N | 303,71 N | 586,48 N |
| +12 mm | −251 mm | 16 mm | 512,56 N | 651,17 N | 319,42 N | 602,19 N |

Le décalage −6 mm crée un chevauchement AABB de 2 mm ; le décalage −3 mm ne laisse plus qu'un millimètre de jeu. Les deux positions sont donc peu intéressantes pour la suite du packaging.

Le décalage +6 mm porterait le jeu minimal AABB à 10 mm, mais la réaction maximale locale sur un 7204 passerait de 568,61 à 610,73 N (+7,4 %). Sur l'entrée moteur, la réaction du 6204 passerait de 256,59 à 288,00 N (+12,2 %), et celle du NU204 de 539,35 à 570,77 N (+5,8 %).

Le décalage +12 mm porte le jeu AABB à 16 mm, mais augmente les réactions locales des deux 7204 à 512,56 et 651,17 N, avec 319,42 N sur le 6204 d'entrée. Cette translation n'est donc pas gratuite mécaniquement.

## 4. Résultante de la paire et réactions locales

La résultante radiale externe de la paire 7204 varie très peu dans le balayage : 139,97 N à la position actuelle, contre 139,53 N à +6 mm. La charge dynamique équivalente de paire passe de 1 418,15 à 1 417,90 N.

Cette stabilité ne signifie pas que les rangées internes voient la même charge. Les réactions locales des deux stations de support augmentent de façon monotone dans ce modèle parce que le point d'application de l'engrènement s'éloigne de la paire fixe. Le modèle poutre ne résout pas la raideur ou la précharge des roulements, il ne donne donc pas la distribution interne réelle de charge entre les rangées du 7204 DB/O.

Le support NU204 distal de chaque vis reste autour de 8 N sur tous les points du balayage. Le changement de plan de transmission ne corrige donc pas son problème de charge minimale.

## 5. Lecture de conception

- Les translations négatives réduisent les réactions locales, mais elles consomment rapidement les jeux déjà faibles ; à −6 mm, les enveloppes AABB se chevauchent.
- Les translations positives augmentent les jeux d'enveloppe, mais augmentent le moment de porte-à-faux et les réactions locales des roulements de vis et d'entrée.
- Le plan actuel à −263 mm est un compromis de packaging initial, pas une position optimale validée.
- Le cas +6 mm (Y = −257 mm) est utile comme point de comparaison de conception : il affiche 10 mm de jeu minimal AABB, avec des réactions locales plus élevées. Il n'est pas retenu automatiquement.
- Avant de figer le plan, il faut construire la vraie denture conique et ses supports, vérifier les contacts, intégrer les tolérances, puis analyser le partage de charge du couple 7204 dans un logement avec raideur définie.

Aucun décalage n'est sélectionné à l'issue de ce balayage.

## 6. Limites

- Jeux issus d'une translation linéaire des AABB de l'assemblage V2 ; aucune collision solide ou tolérance n'est calculée.
- Groupe de transmission traité comme rigide ; aucun défaut d'alignement ni déformation d'arbre transversal n'est inclus.
- Forces de denture maintenues constantes depuis le candidat schématique module 2,5 / 20 dents ; aucune géométrie d'engrenage conforme ISO 10300/AGMA n'est disponible.
- Poutre d'entrée modélisée comme uniforme Ø20 mm ; arbre étagé et extension non modélisés en résistance ou en contact.
- Les réactions locales de la poutre ne représentent pas les charges internes mesurées dans les bagues ou éléments roulants.
- Aucun calcul SKF SimPro, durée de vie modifiée ISO 281, lubrification, fatigue, analyse de carter ou essai physique n'est effectué.
- Aucun résultat ne valide la fabrication ou le levage d'un véhicule.

## 7. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/sweep_tr24x5_gear_plane_clearance_v1.py`
- Résultats JSON : `simulation/results/tr24x5_gear_plane_clearance_v1/tr24x5_gear_plane_clearance_v1.json`
- Tableau CSV : `simulation/results/tr24x5_gear_plane_clearance_v1/gear_plane_sweep.csv`
- Tests : `tests/test_tr24x5_gear_plane_clearance_v1.py`

## 8. Références internes

- `docs/mechanical/tr24x5-dual-support-module-v2-integration.md`
- `docs/mechanical/tr24x5-bearing-load-screen-v3.md`
- `docs/mechanical/tr24x5-bearing-load-screen-v2.md`
