<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — diagnostic de mise en place des pieds de base

**Statut :** `DIAGNOSTIC_ONLY_NO_CAD_CHANGE_NO_GEOMETRY_OR_JOINT_SELECTION`  
**Décision :** `KEEP_CURRENT_CAD_UNCHANGED_PENDING_REAL_BASE_FOOT_AND_FRAME_INTERFACE_DEFINITION`

## Problème constaté dans la CAO actuelle

Les deux enveloppes de pied de base mesurent 160 × 680 × 20 mm et occupent actuellement Z = 5…25 mm. Les quatre enveloppes proxy du bâti inférieur ont leur face inférieure à Z = 10 mm. Le calcul AABB identifie six interférences à volume positif : pour chaque pied, deux recouvrements avec les longerons (110 × 80 × 15 mm chacun) et un recouvrement avec la traverse transversale (80 × 680 × 15 mm).

Ces intersections sont des conflits de solides de visualisation. Elles ne définissent ni une découpe, ni une platine fabriquée, ni un contact mécanique validé. Les quatre intersections propres aux membres du bâti (longerons ↔ traverses) restent également présentes ; le déplacement des pieds ne les résout pas.

## Sensibilité géométrique testée

Un scénario purement géométrique abaisse chaque enveloppe de pied de 15 mm selon Z seulement. Sa face supérieure arrive alors à Z = 10 mm, au même niveau que le dessous des membres proxy associés. Les limites candidates deviennent Z = −10…+10 mm.

Les empreintes XY nominales coplanaires calculées par pied sont :

| Membre associé | Empreinte XY | Aire géométrique |
|---|---:|---:|
| Longeron avant | 110 × 80 mm | 8 800 mm² |
| Longeron arrière | 110 × 80 mm | 8 800 mm² |
| Traverse transversale du côté concerné | 80 × 680 mm | 54 400 mm² |

Ces empreintes se recouvrent aux intersections des membres proxy. Leur somme n'est donc pas une surface de contact efficace, une aire résistante ou une base de partage de charge.

## Deux incompatibilités visuelles révélées

Le déplacement vertical candidat ferait descendre le dessous des pieds à Z = −10 mm. Le plan décoratif `STUDIO FLOOR` monte jusqu'à Z = −6 mm : les enveloppes candidates le traverseraient donc de 4 mm. Ce plan est un élément de rendu, pas une dalle réelle.

Les quatre marqueurs visuels d'ancrage restent à leurs coordonnées d'origine. Dans ce scénario, ils se trouvent 14,5 mm au-dessus de la face supérieure candidate des pieds. Ils ne sont ni déplacés, ni transformés en trous, ni interprétés comme des ancrages.

## Portée et décision

Le script `simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_fitup_sensitivity_v1.py` lit le manifeste CAO et publie le résultat dans `simulation/results/tr24x5_v3_base_foot_fitup_sensitivity_v1/tr24x5_v3_base_foot_fitup_sensitivity_v1.json`.

Ce calcul démontre seulement qu'un déplacement vertical de −15 mm supprimerait les six recouvrements AABB en produisant une coïncidence nominale des faces. Il ne résout pas les intersections entre les longerons et les traverses, ne définit pas les détails de soudure ou de boulonnage, ne confirme pas la faisabilité d'assemblage et ne vérifie aucune résistance.

**Aucune géométrie CAO n'est modifiée.** La position réelle des pieds, la forme de la platine, les surfaces d'appui, les détails de liaison, les marqueurs/ancrages et la cote du plan de scène restent à définir à partir d'une architecture mécanique réelle et de données vérifiées.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_fitup_sensitivity_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_fitup_sensitivity.py
```
