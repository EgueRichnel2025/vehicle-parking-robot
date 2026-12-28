# Compact V2 — écran d'accès axial à la vis M6 ISO 7380-1

**Date :** 28 décembre 2026  
**Statut :** `STRAIGHT_4MM_HEX_TOOL_CORRIDOR_SCREEN_COMPLETE`  
**Décision :** sur la scène V4, une enveloppe cylindrique conservatrice autour d'un embout hexagonal nominal 4 mm dispose d'un corridor axial droit de 25 mm sans intersection volumique exacte avec les obstacles testés, pour les huit vis. Ce contrôle n'évalue ni une poignée réelle ni l'accès de la main ou un débattement d'outil.

## 1. Définition de l'outil

| Paramètre | Valeur écran |
|---|---:|
| Empreinte de vis ISO 7380-1 M6 | hexagone 4 mm nominal |
| Référence d'empreinte utilisée | 4,020–4,095 mm sur plats |
| Clé mâle ISO 2936:2014, AF nominal 4 mm | 3,95–4,00 mm |
| Dimension maximale sur coins de la clé | 4,53 mm |
| Petite branche ISO 2936 | 29 mm nominal, 27 mm minimum |
| Longueur droite disponible après engagement max. 2,26 mm et garde 0,10 mm (branche mini) | 24,64 mm |
| Écart du corridor cible de 25 mm sur la branche mini | −0,36 mm |
| Réserve sur branche nominale 29 mm, avant rayon de pliage | +1,64 mm |
| Jeu minimal théorique par plat pour la clé au maximum | 0,010 mm |
| Surépaisseur radiale du cylindre par rapport au rayon maxi sur coins de la clé | 0,044 mm |
| Début du corridor après la face externe de tête | 0,10 mm |
| Longueur droite libre recherchée | 25,0 mm |
| Enveloppe de contrôle | cylindre de rayon 2,309 mm, soit le rayon circonscrit de l'hexagone AF4 |

La clé hexagonale 4 mm est cadrée par ISO 2936:2014 : AF 3,95–4,00 mm, dimension maximale sur coins 4,53 mm et petite branche 29 mm nominale (27 mm minimum). Après insertion maximale de 2,26 mm et garde de 0,10 mm, la petite branche minimale occupe 24,64 mm dans le corridor : il reste donc 0,36 mm de volume libre avant le bout du corridor de 25 mm. Cet écart positif est un supplément de dégagement, pas une incompatibilité ; le corridor est un espace libre, non une longueur de clé à atteindre. Le coude et la branche longue transversale doivent être contrôlés par un modèle de clé L complet. Le cylindre de rayon 4/√3 = 2,309 mm est plus enveloppant que le rayon maximal sur coins de la clé réelle (2,265 mm), afin de conserver une enveloppe radiale prudente. Le jeu nominal maximal d'embout contre l'empreinte minimale reste de 0,010 mm par plat ; il ne traite aucune tolérance fabricant de la vis, usure, revêtement, défaut d'alignement ou jeu d'insertion.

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

Le résultat couvre uniquement un cylindre d'encombrement autour de l'axe du petit bras AF4 sur 25 mm. La petite branche minimale d'une clé L ISO 2936 occupe 24,64 mm après engagement et garde, laissant 0,36 mm de volume libre au bout du corridor. Cela ne révèle pas d'incompatibilité axiale. La branche longue et le coude transversal n'étaient pas modélisés dans cet écran ; voir l'audit dédié `docs/mechanical/compact-v2-mecanum-iso2936-actual-l-key-access-v1.md`. Il ne prouve pas :

- l'accès à une clé six pans coudée ou à un tournevis complet ;
- le volume d'un porte-embout, d'une douille, d'une poignée ou des doigts ;
- l'espace de rotation nécessaire au serrage ou une approche inclinée ;
- l'aptitude à installer/retirer la vis avec les roues, le véhicule et la suspension réels ;
- le couple de serrage, l'engagement du filetage, la précharge ou la résistance du joint.

Les pièces véhicule et les enveloppes de dégagement restent des proxies. Le modèle ISO 7380-1 est une enveloppe cylindrique maximale, pas le profil bombé exact ni le modèle d'une vis fabricant. La vis, son marquage de classe, sa finition et son outil ne sont pas sélectionnés.

**Décision :** corridor axial idéal non obstrué ; les 0,36 mm sont un volume libre restant au bout de la petite branche minimale, non une insuffisance. Le coude et la branche longue sont traités dans l'audit dédié, sans valider pour autant un outil fabricant ou un accès opérateur. `ROB-02` reste `BLOCKED`.

## 5. Référence normative

- ISO 2936:2014, édition 6, confirmée en 2025 : dimensions des clés mâles coudées, tableau 1 (AF 4 mm : s = 4,00/3,95 mm, e max = 4,53 mm, branche courte l2 = 29 mm avec limite 0/−2 mm), méthode d'essai et dureté.
- ISO 7380-1:2022 : dimensions de l'empreinte hexagonale de tête bouton M6 reprises par l'écran de tête V4.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_tool_access_v1.py
python3 -m pytest -q tests/test_mecanum_iso7380_m6_tool_access_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_tool_access_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.json`
- Cas de collision : `simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.csv`
- Test : `tests/test_mecanum_iso7380_m6_tool_access_v1.py`
