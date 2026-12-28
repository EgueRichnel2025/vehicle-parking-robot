# Mecanum R0.175 — raffinement indépendant des intersections Exact / Manifold

**État : double écran booléen terminé — géométrie uniquement — aucune qualification de fabrication.**  
**Scène :** `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`  
**Disposition : `ROB-02` reste `BLOCKED`.**

## 1. Objectif

Le premier écran couplé dimensions/pose a évalué 140 intersections avec le moteur `Blender Boolean Exact`. Parmi ses résultats positifs, 76 sorties avaient des arêtes non-manifold et ne pouvaient pas être considérées comme des volumes d'interférence fiables. Le présent audit recalcule les **140 mêmes cas** avec le second moteur booléen `Blender Boolean Manifold`, en donnant à chaque moteur ses propres duplicatas des mêmes solides transformés.

Le but est de départager les volumes fermés réels des artefacts de topologie du premier moteur. Les deux moteurs appartiennent à Blender : ce contrôle est indépendant au niveau de l'algorithme booléen, mais ne constitue pas une certification par un noyau CAO externe.

## 2. Entrées et méthode

- Quatre gabarits de maillages mâle/femelle représentatifs, chacun répété quatre fois sur les 16 interfaces : 144 sites de clés physiques.
- Cinq états dimensionnels croisés avec sept états de pose, soit 35 cas par gabarit et **140 cas** au total.
- Pour chaque cas, la projection mâle réelle est redimensionnée, la plaque femelle est modifiée par booléens exacts, puis sa pose rigide est appliquée autour du pivot du plan d'interface.
- Les deux moteurs calculent `INTERSECT` sur des copies indépendantes des mêmes géométries dimensionnellement modifiées et transformées.
- Avant l'intersection, les 140 coupons mâles sont vérifiés comme neuf solides de clés fermés/manifold ; les 140 plaques femelles comme un solide fermé/manifold, avec 27 rayons dimensionnels vérifiés par plaque.
- Un volume positif n'est classé comme interférence que si le résultat du moteur est fermé/manifold et de volume positif. Un résultat vide ne présente aucun volume d'intersection.
- Le rapport Exact initial est reproduit case par case : aucune différence de classification et aucune différence de volume supérieure à `1e-7 mm³`.

## 3. Résolution des 76 sorties Exact incertaines

| Classification du premier moteur Exact | Résultat du second moteur Manifold |
|---|---:|
| 40 intersections déjà fermées/manifold | 40 restent des intersections fermées/manifold |
| 76 volumes positifs non-manifold | 75 deviennent des intersections fermées/manifold |
|  | 1 devient un cas sans intersection volumique |
| 24 cas déjà vides | 24 restent vides |

**Bilan final selon le moteur Manifold :**

| Résultat | Cas |
|---|---:|
| Intersections volumétriques fermées/manifold | **115** |
| Sans intersection volumique | **25** |
| Sorties positives encore non-manifold / incertaines | **0** |
| Composantes positives non attribuées à un site de clé | **0** |

Le seul cas positif Exact qui devient vide sous Manifold est `D1_SIDE_CLEARANCE_005_AXIAL_ZERO__P0_NOMINAL` sur le gabarit `Front / front_right / LEFT` : Exact avait produit `0,001755 mm³` non-manifold ; Manifold ne produit aucun volume. Ce résultat a été rejoué trois fois et est resté vide à chaque répétition.

## 4. Résultats par état dimensionnel

| État dimensionnel | Interférences Manifold | Cas vides | Commentaire |
|---|---:|---:|---|
| D0 — nominal | 4/28 | 24/28 | Les quatre intersections apparaissent uniquement sous les poses complètes P5/P6 ; leurs volumes restent très faibles. |
| D1 — +0,05 mm par côté, jeu axial nul | 27/28 | 1/28 | Trois gabarits donnent une très petite intersection au repos ; toutes les translations et poses tournées testées interfèrent dans 4/4. |
| D2 — jeu latéral et axial nuls | 28/28 | 0/28 | Chaque pose produit une intersection fermée ; au repos, les volumes sont très faibles (0,00506 à 0,00569 mm³). |
| D3 — −0,01 mm par côté et −0,02 mm axial | 28/28 | 0/28 | Tous les cas, y compris les rotations, donnent des intersections fermées. |
| D4 — +0,05 mm latéral et −0,02 mm axial | 28/28 | 0/28 | Tous les cas donnent des intersections fermées. |

La matrice `manifold_classification_matrix` du JSON détaille chaque croisement dimension × pose sur les quatre gabarits. En particulier, les cinq poses nominales/simples D0 restent vides dans les quatre gabarits ; les quatre intersections D0 sont réparties sur les deux poses complètes P5/P6. Les autres états de dimension sont nettement plus sensibles.

## 5. Faibles volumes et correction des volumes Exact

Un seuil de signalement de `0,01 mm³` est conservé pour identifier les quasi-tangences : **19 des 115 intersections fermées** se situent sous ou à ce seuil. Elles se répartissent entre D0 (4), D1 (11) et D2 (4). Elles sont topologiquement fermées, mais doivent être traitées comme des situations proches du contact, pas comme des marges confortables ni comme une validation d'ajustement.

Le moteur Exact peut fortement surestimer les volumes lorsqu'il laisse des arêtes non-manifold :

| Cas représentatif | Volume Exact non-manifold | Volume Manifold fermé |
|---|---:|---:|
| D2, P3, `Front / front_left / LEFT` | 289,341 mm³ | 5,441 mm³ |
| D2, P4, `Front / front_right / LEFT` | 252,187 mm³ | 5,442 mm³ |
| D4, P1, `Front / front_left / RIGHT` | 219,856 mm³ | 2,846 mm³ |

Ces volumes Exact historiques restent conservés dans le rapport pour traçabilité, mais ne doivent pas être utilisés pour quantifier l'interférence lorsque le résultat Exact est non-manifold.

Sur les 40 cas où Exact donnait déjà une intersection fermée, Manifold conserve les 40 classifications. L'écart absolu de volume entre les deux moteurs a une médiane de `0,001084 mm³` et un maximum de `0,274420 mm³`.

Sur les 115 intersections Manifold, le volume positif varie de `0,000210 mm³` à `10,320588 mm³`, avec une médiane de `4,810197 mm³`. Toutes les 115 sorties positives sont fermées/manifold ; tous leurs composants sont attribués à des sites de clés.

## 6. Répétabilité

Un contrôle complémentaire rejoue quatre cas représentatifs trois fois chacun (12 intersections Manifold) :

- un contact positif très faible D1 au repos ;
- le cas limite D1 au repos qui devient vide sur le troisième gabarit ;
- le jeu nul D2 au repos ;
- une interférence D3 avec lacet et inclinaison.

Les quatre probes passent. Chaque classification est identique sur les trois relectures et chaque volume reproduit exactement le résultat de la matrice complète (dispersion `0 mm³`). La scène source conserve le même SHA-256 avant et après les deux audits.

## 7. Disposition et limites

Les 76 sorties positives Exact non-manifold sont ainsi résolues par le second moteur : 75 sont confirmées comme volumes positifs fermés et une comme absence de volume. Il ne reste aucune sortie positive non-manifold dans le rapport Manifold. Les 19 faibles volumes restent explicitement marqués comme quasi-tangences.

Les deux moteurs restent des algorithmes de Blender et travaillent sur les mêmes maillages ; ce contrôle n'est pas une certification par un noyau CAO indépendant. Il ne remplace pas une comparaison dans un autre logiciel/solveur géométrique, une analyse de tolérances continue, les essais physiques ou les vérifications structurelles. Les valeurs dimensionnelles et de pose restent des points discrets d'étude, non des tolérances de plan. Aucune matière, charge, pression de contact, déformation élastique, fatigue, usure, fabrication ou durée de vie n'est validée.

**Disposition :** la lecture géométrique des 140 cas est clarifiée par le second moteur, mais `ROB-02` reste `BLOCKED`. Aucune tolérance industrielle, approbation de fit, libération structurelle, autorisation de fabrication ou opération chargée n'est créée.

## 8. Artefacts et reproduction

- Audit dual Exact/Manifold : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_independent_boolean_refinement_v1.py`
- Rapport dual détaillé : `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json`
- Contrôle de répétabilité : `simulation/experiments/mechanical-design/verify_compact_v2_mecanum_manifold_solver_repeatability_v1.py`
- Rapport de répétabilité : `simulation/results/compact_v2_mecanum_manifold_solver_repeatability_v1.json`
- Tests : `tests/test_mecanum_independent_boolean_refinement_v1.py` et `tests/test_mecanum_manifold_solver_repeatability_v1.py`
- Matrice dimension/pose source : `docs/mechanical/compact-v2-mecanum-dimensional-pose-interaction-v1.md`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_independent_boolean_refinement_v1.py
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/verify_compact_v2_mecanum_manifold_solver_repeatability_v1.py
python3 -m pytest -q tests/test_mecanum_independent_boolean_refinement_v1.py tests/test_mecanum_manifold_solver_repeatability_v1.py
```
