# Mecanum R0.175 — interaction entre empilages dimensionnels et défauts de pose

**État : écran booléen exact terminé — géométrie uniquement — aucune qualification de fabrication.**  
**Scène étudiée :** `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`  
**Disposition : `ROB-02` reste `BLOCKED`.**

## 1. Objectif

Les audits précédents avaient contrôlé séparément les dimensions/profondeurs des clés et mortaises, puis les translations, le lacet et les inclinaisons des plaques. Le présent audit réunit ces paramètres dans un même calcul : les géométries mâles et femelles sont d'abord modifiées dimensionnellement, puis la plaque femelle est déplacée et tournée comme un solide rigide, avant le calcul de l'intersection exacte.

L'objectif est de voir si les marges observées séparément restent cohérentes lorsque les variations se cumulent. Il ne s'agit pas d'une preuve continue des ajustements ni d'une définition de tolérances industrielles.

## 2. Matrice étudiée

Cinq états dimensionnels sont croisés avec sept poses, soit **35 cas par gabarit**. Les quatre paires de maillages représentatives couvrent les 16 interfaces répétées et les 144 clés physiques : **140 booléens exacts** au total.

### 2.1 États dimensionnels

Les dimensions sont exprimées en millimètres. Le jeu radial/tangentiel est donné par côté ; le jeu axial correspond à profondeur femelle moins projection mâle.

| État | Clé mâle radiale × tangentielle | Mortaise femelle radiale × tangentielle | Projection mâle / profondeur femelle | Jeux rad./tan. par côté | Jeu axial |
|---|---:|---:|---:|---:|---:|
| D0 — nominal | 5,00 × 3,00 | 5,30 × 3,30 | 1,00 / 1,20 | +0,15 / +0,15 | +0,20 |
| D1 — jeu latéral positif | 5,10 × 3,10 | 5,20 × 3,20 | 1,10 / 1,10 | +0,05 / +0,05 | 0,00 |
| D2 — frontière de jeu nul | 5,15 × 3,15 | 5,15 × 3,15 | 1,10 / 1,10 | 0,00 / 0,00 | 0,00 |
| D3 — empilage négatif | 5,16 × 3,16 | 5,14 × 3,14 | 1,12 / 1,10 | −0,01 / −0,01 | −0,02 |
| D4 — dépassement axial seul avec jeu latéral positif | 5,10 × 3,10 | 5,20 × 3,20 | 1,12 / 1,10 | +0,05 / +0,05 | −0,02 |

### 2.2 États de pose

La pose est appliquée à la plaque latérale femelle, autour du pivot local situé au centre du plan de contact (`X=0`, `Z=0`, `Y=plan d'interface`). La rotation est `R = Ry(yaw) @ Rx(tilt_x) @ Rz(tilt_z)` ; les translations X/Z sont ajoutées après la rotation autour du pivot.

| Pose | Translation X / Z | Lacet | Inclinaison X | Inclinaison Z |
|---|---:|---:|---:|---:|
| P0 — nominale | 0 / 0 mm | 0° | 0° | 0° |
| P1 — translation X + | +0,05 / 0 mm | 0° | 0° | 0° |
| P2 — translation X − | −0,05 / 0 mm | 0° | 0° | 0° |
| P3 — lacet/inclinaison + | 0 / 0 mm | +0,10° | +0,10° | 0° |
| P4 — lacet/inclinaison − | 0 / 0 mm | −0,10° | −0,10° | 0° |
| P5 — pose complète + | +0,05 / +0,05 mm | +0,10° | +0,10° | +0,10° |
| P6 — pose complète − | −0,05 / −0,05 mm | −0,10° | −0,10° | −0,10° |

Toutes ces valeurs sont des points de sensibilité choisis pour l'étude, pas des tolérances de plan ou des capacités de procédé.

## 3. Méthode et contrôles

- La scène candidate est ouverte et consultée sans écriture. Les modifications sont effectuées sur des duplicatas temporaires des maillages sauvegardés.
- La géométrie mâle réelle est extraite sur toute la projection de clé de 1,00 mm, puis redimensionnée dans les repères radial et tangentiel locaux de chaque site. Le congé de racine suit ces dimensions et n'est pas tolérancé séparément.
- Les mortaises femelles sont modifiées par opérations booléennes exactes ; les profondeurs sont adaptées par remplissage ou découpe. Le relief d'entrée R0.175 reste inchangé.
- Chaque plaque femelle modifiée est contrôlée avant sa pose : un composant fermé, sans arête de bord ni arête non-manifold, volume positif, puis 27 rayons dimensionnels (radial, tangentiel et fond pour chacun des neuf sites).
- La plaque femelle modifiée est transformée rigidement selon la pose, puis intersectée avec le coupon mâle modifié à l'aide de Blender Exact Boolean `INTERSECT`.
- Une intersection volumique positive n'est classée « interférence robuste » que si son maillage d'intersection est fermé et manifold. Une sortie volumique positive non-manifold reste explicitement « topologie incertaine ».
- Les composantes positives doivent être attribuables à un site de clé ; aucune composante positive non mappée n'a été observée.

## 4. Résultats globaux

| Indicateur | Résultat |
|---|---:|
| Interfaces représentées | 16 |
| Gabarits de maillages uniques | 4 |
| Sites de clés couverts | 144 |
| États dimensionnels × poses | 5 × 7 |
| Booléens exacts | 140 |
| Plaques femelles vérifiées | 140 / 140 |
| Rayons dimensionnels femelles | 3 780 |
| Erreur maximale de vérification des dimensions | 0,00000331 mm |
| Intersections volumétriques fermées et manifold | 40 |
| Sorties positives à topologie incertaine | 76 |
| Cas sans intersection | 24 |
| Sorties positives au total | 116 |
| Faibles volumes robustes ≤ 0,01 mm³ | 4 (inclus dans les 40) |
| Composantes positives non attribuées | 0 |

### 4.1 Matrice de classification

Chaque cellule présente `robuste / incertain / vide` sur les quatre gabarits. « Incertain » signifie que le booléen a produit un volume positif dont le maillage d'intersection n'est pas fermé/manifold ; ce résultat n'est ni accepté comme ajustement, ni converti arbitrairement en collision robuste.

| État dimensionnel | P0 nominal | P1 X + | P2 X − | P3 lacet/inclinaison + | P4 lacet/inclinaison − | P5 pose complète + | P6 pose complète − |
|---|---:|---:|---:|---:|---:|---:|
| D0 nominal | 0/0/4 | 0/0/4 | 0/0/4 | 0/0/4 | 0/0/4 | 2/0/2 | 2/0/2 |
| D1 jeu latéral +0,05 | 0/4/0 | 0/4/0 | 0/4/0 | 3/1/0 | 4/0/0 | 1/3/0 | 2/2/0 |
| D2 jeu nul | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 |
| D3 jeu latéral −0,01 et axial −0,02 | 4/0/0 | 4/0/0 | 4/0/0 | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 |
| D4 jeu latéral +0,05 et axial −0,02 | 4/0/0 | 1/3/0 | 2/2/0 | 3/1/0 | 4/0/0 | 0/4/0 | 0/4/0 |

### 4.2 Interprétation technique

1. **Référence nominale (D0).** Les quatre gabarits restent vides aux cinq poses isolées P0 à P4. Les poses complètes P5 et P6 génèrent quatre faibles intersections fermées au total, toutes inférieures à 0,01 mm³. Les valeurs P5/P6 reproduisent les cas correspondants de l'audit angulaire précédent ; ces contacts très faibles restent à raffiner numériquement.
2. **Jeu positif de 0,05 mm par côté (D1).** Au repos, les quatre gabarits produisent de petites sorties positives à topologie incertaine. Les poses P3/P4 déclenchent des intersections fermées dans 3/4 et 4/4 gabarits respectivement. Le jeu nominal positif ne suffit donc pas à déclarer l'empilage combiné acceptable.
3. **Jeu nul (D2).** Les 28 cas des quatre gabarits donnent des sorties positives à topologie incertaine ; aucune n'est qualifiée d'interférence fermée. Cette frontière reste non interprétable avec cette méthode booléenne et ne peut servir de limite de fabrication.
4. **Empilage négatif D3.** Au repos, puis sous les translations P1/P2, les quatre gabarits donnent des intersections fermées. Les rotations P3 à P6 donnent des sorties à topologie incertaine : leur volume brut ne doit pas être interprété comme une mesure fiable de sévérité tant que le maillage d'intersection n'est pas résolu.
5. **Dépassement axial D4.** Le dépassement axial de 0,02 mm crée une interférence fermée au repos dans les quatre gabarits. Les poses peuvent faire basculer certains cas vers des sorties topologiquement incertaines ; cela ne supprime pas le constat de l'empilage axial au repos.

Les sorties topologiquement incertaines atteignent des volumes numériques élevés (maximum observé 289,34 mm³). Cette grandeur n'est pas exploitable comme volume physique d'interférence tant que la topologie du maillage d'intersection n'est pas fermée et manifold. Le présent rapport conserve ces valeurs pour traçabilité, sans les compter parmi les 40 interférences robustes.

## 5. Vérifications croisées et intégrité

- D0/P5 et D0/P6 reproduisent les cas `COMBINED_05` et `COMBINED_06` de l'audit angulaire, par gabarit, avec la même classification et le même volume booléen.
- D0/P0, D1/P0 et D3/P0 reproduisent les cas nominaux et les empilages complets équivalents de l'audit dimensionnel précédent.
- Les 140 plaques femelles sont fermées/manifold et validées par 3 780 rayons ; erreur maximale mesurée : 3,31 × 10⁻⁶ mm.
- La scène `.blend` garde le même SHA-256 avant et après le calcul.
- Aucune composante d'intersection positive n'est restée sans attribution à un site de clé.

## 6. Limites et disposition

Cette matrice est finie et déterministe ; elle n'est ni une preuve continue, ni une analyse statistique, ni une simulation Monte-Carlo, ni une chaîne de tolérances worst-case. Les points dimensionnels et de pose ne proviennent pas d'un plan de fabrication, d'un choix de matière/procédé ou d'une capacité fournisseur. Les sorties positives non-manifold du premier passage Exact sont reprises au §7 avec le second moteur Manifold ; les faibles volumes restent des quasi-tangences à traiter avec prudence.

La plaque femelle est traitée comme un solide rigide autour du pivot idéal ; les défauts réels de datums, planéité, perpendicularité, serrage, bridage, déformation et compliance ne sont pas modélisés. Aucun matériau, état de surface, revêtement, bavure, température, force d'insertion, pression de contact, transfert de charge, contrainte, résistance, fatigue, usure, durée de vie ou essai physique n'est étudié.

**Disposition :** l'écran combiné est terminé, mais `ROB-02` reste `BLOCKED`. Aucune tolérance de plan, classe d'ajustement, approbation de fabrication, libération structurelle ou opération chargée n'est accordée.


## 7. Raffinement des sorties Exact non-manifold par le moteur Manifold

Les classifications du tableau précédent correspondent au premier passage `Blender Boolean Exact`. Elles sont maintenant recroisées avec `Blender Boolean Manifold` sur les 140 mêmes cas et les mêmes géométries d'entrée. Le second moteur conserve les 40 intersections Exact déjà fermées, confirme 75 des 76 sorties Exact positives non-manifold comme intersections fermées et requalifie une sortie comme absence de volume. Les 24 cas Exact vides restent vides. Le bilan Manifold est donc de 115 intersections fermées, 25 cas vides et zéro sortie positive encore incertaine.

Parmi les 115 intersections fermées, 19 sont de très faible volume (≤ 0,01 mm³) et restent signalées comme quasi-tangences : 4 cas D0, 11 cas D1 et 4 cas D2. Le volume Exact de certains résultats non-manifold était fortement gonflé (par exemple 289,34 mm³ face à 5,44 mm³ par Manifold). Les mesures Manifold et la traçabilité des deux moteurs sont conservées dans `docs/mechanical/compact-v2-mecanum-independent-boolean-refinement-v1.md` et `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json`.

Le moteur Manifold est également rejoué trois fois sur quatre cas représentatifs : les 12 intersections reproduisent exactement leur classification et leur volume. Ce contrôle reste interne à Blender, pas une certification par un noyau CAO tiers ; aucune tolérance, validation physique ou libération n'est créée. `ROB-02` reste `BLOCKED`.


## 8. Artefacts et reproduction

- Script Blender : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_dimensional_pose_interaction_v1.py`
- Rapport JSON détaillé : `simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json`
- Tests : `tests/test_mecanum_dimensional_pose_interaction_v1.py`
- Audit dimensionnel source : `docs/mechanical/compact-v2-mecanum-key-mortise-dimensional-stack-v1.md`
- Audit angulaire source : `docs/mechanical/compact-v2-mecanum-key-fit-angular-combined-screen-v1.md`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_dimensional_pose_interaction_v1.py
python3 -m pytest -q tests/test_mecanum_dimensional_pose_interaction_v1.py
```
