# Compact V2 — écran d'accès axial à la vis M6 ISO 7380-1

**Date :** 28 décembre 2026  
**Statut :** `STRAIGHT_4MM_HEX_TOOL_CORRIDOR_SCREEN_COMPLETE`  
**Décision :** sur la scène V4, une enveloppe cylindrique conservatrice autour d'un embout hexagonal nominal 4 mm dispose d'un corridor axial droit de 25 mm sans intersection volumique exacte avec les obstacles testés, pour les huit vis. Ce contrôle n'évalue ni une poignée réelle ni l'accès de la main ou un débattement d'outil.

## 1. Définition de l'outil

| Paramètre | Valeur écran |
|---|---:|
| Empreinte de vis ISO 7380-1 M6 | hexagone 4 mm nominal |
| Référence d'empreinte utilisée | 4,020–4,095 mm sur plats |
| Jeu minimal théorique par plat pour un embout 4,00 | 0,010 mm |
| Jeu radial théorique aux coins | 0,055 mm |
| Début du corridor après la face externe de tête | 0,10 mm |
| Longueur droite libre recherchée | 25,0 mm |
| Enveloppe de contrôle | cylindre de rayon 2,309 mm, soit le rayon circonscrit de l'hexagone AF4 |

La clé hexagonale est approchée par un cylindre entourant son cercle circonscrit. C'est une enveloppe conservatrice en dehors de l'empreinte, pas un modèle exact de l'embout. Le jeu de 0,010 mm par plat est faible et ne traite aucune tolérance fabricant, usure, revêtement, défaut d'alignement ou jeu d'insertion.

## 2. Obstacles et méthode

Huit axes de vis V4 sont évalués. Pour chacun, le cylindre d'outil temporaire est construit dans le repère du coin puis contrôlé contre :

- 16 maillages du châssis proxy ;
- 13 enveloppes de keep-out sous caisse, y compris celles masquées ;
- 16 enveloppes de réducteurs/contrôleurs ;
- toutes les pièces maillées locales du coin, sauf les composants de référence remplacés et la vis elle-même.

Les boîtes englobantes servent uniquement à détecter les paires candidates. Chaque paire dont les AABB se recouvrent est ensuite contrôlée par booléen Blender `INTERSECT / Exact` avec le maillage de corridor temporaire.

## 3. Résultats

| Indicateur | Résultat |
|---|---:|
| Vis contrôlées | 8/8 |
| Obstacles considérés par coin | 147 |
| Paires avec recouvrement AABB | 13 |
| Booléens Exact exécutés | 13 |
| Intersections positives > 10⁻⁶ mm³ | 0 |

Les 13 recouvrements de boîtes sont écartés par le contrôle volumique Exact : aucune intersection positive n'est détectée. Les distances AABB de proximité indiquent des enveloppes très proches du corridor dans certains axes (par exemple sous-châssis et réducteur), mais ne sont pas des distances de surface continue.

## 4. Interprétation et limites

Le résultat couvre uniquement un embout droit de 4 mm, dans l'axe M6 enregistré, sur 25 mm au-delà de la tête. Il ne prouve pas :

- l'accès à une clé six pans coudée ou à un tournevis complet ;
- le volume d'un porte-embout, d'une douille, d'une poignée ou des doigts ;
- l'espace de rotation nécessaire au serrage ou une approche inclinée ;
- l'aptitude à installer/retirer la vis avec les roues, le véhicule et la suspension réels ;
- le couple de serrage, l'engagement du filetage, la précharge ou la résistance du joint.

Les pièces véhicule et les enveloppes de dégagement restent des proxies. Le modèle ISO 7380-1 est une enveloppe cylindrique maximale, pas le profil bombé exact ni le modèle d'une vis fabricant. La vis, son marquage de classe, sa finition et son outil ne sont pas sélectionnés.

**Décision :** corridor axial idéal géométriquement non obstrué dans les proxies ; aucun accès outil réel accepté, aucune libération structurelle, fabrication ou mise en charge. `ROB-02` reste `BLOCKED`.

## 5. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_tool_access_v1.py
python3 -m pytest -q tests/test_mecanum_iso7380_m6_tool_access_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_tool_access_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.json`
- Cas de collision : `simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.csv`
- Test : `tests/test_mecanum_iso7380_m6_tool_access_v1.py`
