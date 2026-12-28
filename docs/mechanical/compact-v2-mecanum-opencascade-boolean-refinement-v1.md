# Mecanum R0.175 — vérification géométrique pilote par Open CASCADE

**État actuel : 140/140 cas disposent d’un résultat au niveau du cas ; 5 cas présentent une topologie positive incertaine.**  
**Disposition : `ROB-02` reste `BLOCKED`.**  
**Le pilote de 20 cas ci-dessous est conservé comme historique ; consulter la mise à jour du 28 décembre 2026 en fin de document pour la matrice consolidée.**  
**Scène candidate :** `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

## 1. Objectif et portée

Après les deux moteurs booléens Blender `Exact` et `Manifold`, ce travail introduit un troisième noyau géométrique : Open CASCADE Technology (OCCT), via `cadquery-ocp 8.0.1.2.0`. L'opération évaluée est `BRepAlgoAPI_Common`, indépendante des solveurs booléens Blender.

Le pilote couvre cinq combinaisons dimension/pose, sur chacun des quatre gabarits locaux représentatifs :

- D0 nominal / P0 nominal ;
- D1 jeu latéral +0,05 mm par côté, jeu axial nul / P3 lacet + inclinaison X de +0,10° ;
- D2 jeux latéral et axial nuls / P3 ;
- D3 −0,01 mm par côté et dépassement axial −0,02 mm / P3 ;
- D4 jeu latéral +0,05 mm par côté et dépassement axial −0,02 mm / P0.

Soit **5 × 4 = 20 cas**. Les quatre gabarits représentent les 16 interfaces répétées et 144 sites de clés ; ils ne modélisent pas des variations propres à chaque interface. Les 140 combinaisons de la matrice complète ne sont pas toutes couvertes par ce pilote.

## 2. Export et reconstruction B-Rep

La scène Blender est ouverte en lecture seule. Le script d'export extrait les vrais coupons mâles et plaques femelles modifiées, puis exporte 20 maillages mâles et 20 maillages femelles en STL ASCII, en millimètres et avec neuf décimales. Un manifeste conserve les transformations de pose des 140 cas.

OCCT reconstruit les solides à partir des STL par `StlAPI_Reader`, `BRepBuilderAPI_Sewing` et `BRepBuilderAPI_MakeSolid`. `ShapeFix_Solid` n'est appliqué que si le solide brut est invalide ; un solide déjà valide n'est pas retouché. Les entrées du pilote présentent zéro arête libre et zéro arête multiple, et tous les solides reconstruits passent `BRepCheck_Analyzer`.

| Contrôle de reconstruction | Résultat |
|---|---:|
| Maillages mâles reconstruits | 20 |
| Maillages femelles reconstruits | 20 |
| Entrées fermées et valides | 100 % |
| Écart relatif volumique maximal mâle STL → B-Rep | 0,00302 % |
| Écart relatif volumique maximal femelle STL → B-Rep | 0,000226 % |

Ces écarts comparent la géométrie triangulée exportée à sa reconstruction B-Rep ; ils ne constituent pas une validation de la surface analytique d'origine.

## 3. Résultats du pilote

La tolérance numérique de sewing est `1e-6 mm` et la tolérance fuzzy de l'opération booléenne est `1e-6 mm`.

| Résultat OCCT | Cas |
|---|---:|
| Intersections volumétriques positives, solides valides | **16** |
| Aucune intersection volumique | **4** |
| Sorties topologiquement incertaines | **0** |
| Échecs de booléen | **0** |
| Accords de classification avec Blender Manifold | **20/20** |
| Accords de classification avec Blender Exact | 11/20 |

Les quatre cas D0/P0 sont vides. Les quatre cas de chacun des états D1, D2, D3 et D4 sont positifs, conformément aux classifications Manifold sur cet échantillon. Les écarts de classification avec Exact sont conservés : les résultats Exact historiques peuvent contenir des sorties non-manifold et ne sont pas pris comme référence volumique lorsque leur topologie est incertaine.

Sur les 16 cas positifs partagés avec Manifold, l'écart absolu de volume OCCT/Manifold a une médiane de **0,000541 mm³** et un maximum de **0,001836 mm³**. Toutes les composantes solides retournées par OCCT sont individuellement valides. Le nombre de composantes B-Rep n'est pas interprété comme un décompte direct des neuf clés physiques : une clé peut être subdivisée par les intersections de maillage.

## 4. Sensibilité de la tolérance numérique

Un diagnostic ciblé sur une clé du cas D3/P3 a montré une forte sensibilité au paramètre fuzzy :

| Fuzzy OCCT | Volume d'intersection observé |
|---:|---:|
| `1e-7 mm` | environ `1,608729 mm³` |
| `1e-6 mm` | environ `1,608728 mm³` |
| `1e-5 mm` | aucune intersection détectée |
| `1e-4 mm` | environ `18,357107 mm³` |

La valeur `1e-6 mm` est conservée pour le pilote car elle reproduit le résultat observé à `1e-7 mm` sans les effets manifestement destructeurs des valeurs plus grandes dans ce cas. Cette observation ne prouve pas que `1e-6 mm` soit une tolérance optimale ou universelle ; elle signale au contraire une zone numérique sensible. Le paramètre fuzzy du noyau est une tolérance de calcul, pas une tolérance de dessin, de fabrication ou d'assemblage.

## 5. Limites et statut

- Le pilote ne couvre que 20 des 140 cas. La tentative de matrice complète a été interrompue après qu'un calcul booléen isolé est resté fortement consommateur de CPU pendant plusieurs minutes ; aucun résultat partiel de cette tentative n'a remplacé le rapport pilote de 20 cas.
- OCCT travaille sur des solides reconstruits à partir de STL facettisés, pas sur les surfaces analytiques originales du fichier Blender.
- La grille est discrète et ne constitue ni une preuve continue, ni une analyse statistique, ni une chaîne de tolérances worst-case.
- Aucune force d'insertion, pression de contact, charge, contrainte, déformation, fatigue, usure, température, état de surface, bavure, matériau, procédé ou essai physique n'est évalué.
- La concordance avec Blender Manifold sur 20 cas ne certifie ni l'ensemble des 140 cas ni le comportement réel du joint.

La scène `.blend` source conserve son SHA-256 avant/après l'export et l'audit. **`ROB-02` reste `BLOCKED`** : aucune tolérance de plan, approbation de fit, libération structurelle, autorisation de fabrication ou opération chargée n'est accordée.

## 6. Artefacts

- Export Blender : `simulation/experiments/mechanical-design/export_compact_v2_mecanum_opencascade_inputs_v1.py`
- Audit OCCT : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_opencascade_boolean_refinement_v1.py`
- Rapport pilote : `simulation/results/compact_v2_mecanum_opencascade_boolean_refinement_v1.json`
- Tests : `tests/test_mecanum_opencascade_boolean_refinement_v1.py`
- Référence Manifold : `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json`

Le venv OCCT utilisé est isolé dans `/tmp/mecanum-ocp-venv` et n'ajoute aucune dépendance système ou projet. Le manifeste et les STL intermédiaires sont conservés sous `/tmp/mecanum-occt-140` ; ils doivent être régénérés si ces fichiers temporaires sont supprimés.


## 2026-12-28 — Corrected Boolean execution and per-key diagnostic

The first 20-case pilot above is retained as a historical pilot result; it is not silently rewritten. A review of the OCCT API exposed an execution-order defect in the earlier runner: the two-shape `BRepAlgoAPI_Common(shapeA, shapeB)` constructor performs `Build()` immediately, before later fuzzy/parallel settings, and the runner then called `Build()` again. The runner now uses the empty constructor, sets `Arguments` and `Tools`, enables `SetNonDestructive(True)`, applies the numeric/parallel options, and invokes one `Build()`.

The Boolean is now evaluated separately for each of the nine distinct male key solids against the female plate. This avoids the pathological Compound-level operation observed near tangencies and preserves per-key component validity and signed volume in each case record. Input B-Reps are protected from mutation between keys and pose cases.

A corrected, incrementally checkpointed diagnostic completed **33 of 140** matrix cases, all for the first representative template (`Front / front_left / LEFT`). These results are supplemental and partial, not a full-matrix qualification. The completed-run counts, case rows, and per-key outputs are recorded in `simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v1.json` and the line-oriented companion file. Among the 33 cases, classifications are: {classes.get('VOLUMETRIC_INTERFERENCE',0)} volumetric intersections, {classes.get('EMPTY_NO_INTERSECTION',0)} empty, {classes.get('CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY',0)} contact/topology-only, {classes.get('VOLUME_PRESENT_TOPOLOGY_UNCERTAIN',0)} positive-volume topology-uncertain, and {classes.get('BOOLEAN_FAILED',0)} Boolean failures. Agreement with Manifold is {manifold_agree}/33.

The next case, `D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002__P5_FULL_POSE_POS`, did not complete: male key solid 5 remained in the native OCCT Boolean beyond a 180-second bound. Enabling OBB alone (90-second bound) and OBB plus internal parallelism (75-second bound) did not resolve it. It is recorded as an unresolved execution timeout, not as an empty or positive geometric result. The remaining matrix cases are not claimed complete.

`ROB-02` remains **BLOCKED**. No continuous tolerance proof, drawing tolerance selection, manufacturing-fit approval, structural release, manufacturing release, loaded operation, or physical validation is granted by these diagnostics.


## 2026-12-28 — Consolidated corrected-kernel matrix (138/140)

The corrected per-key, non-destructive OCCT runner has now completed **138 of the 140** targeted cases across all four representative male/female mesh-pair templates. Each completed case contains nine independently evaluated male key solids, for **1,242 completed key-level Boolean operations**. The two cases below remain unresolved due to native-kernel execution timeouts; neither has been classified as geometrically empty or positive.

Consolidated case classifications: 106 robust volumetric intersections; 28 empty; 1 contact/topology-only; 3 positive-volume but topologically uncertain; 0 Boolean failures. Classification agreement: Manifold 131/138; Blender Exact 67/138. For the 106 robust-positive cases compared with Manifold, median absolute volume difference is 0.000747178698 mm³ and maximum is 0.00398782843 mm³. 12 robust-positive cases have volumes at or below 0.01 mm³ and remain near-tangency-sensitive.

Unresolved case A — `Front / front_left / LEFT`, `D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002__P5_FULL_POSE_POS`: male key solid 5 did not complete within a 180-second bound; OBB-only (90 seconds) and OBB+parallel (75 seconds) attempts also timed out. Keys 1–4 were computed; 6–9 were not.

Unresolved case B — `Front / front_left / RIGHT`, `D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL`: male key solid 3 did not complete before manual stop after multiple minutes. Key 1 took 61.15 seconds and returned a contact/topology-only signed-volume output; key 2 took 0.68 seconds and returned 0.14745181 mm³. Keys 4–9 were not evaluated.

The machine-readable consolidated result and line-oriented case records are `simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v2.json` and `.jsonl`. The earlier 33-case and 20-case pilot reports are retained as historical, narrower snapshots.

`ROB-02` remains **BLOCKED**. The 138/140 finite faceted-STL diagnostic is not a continuous tolerance proof, statistical/worst-case stack, native analytic-surface verification, drawing tolerance approval, manufacturing-fit approval, structural/manufacturing release, loaded operation, or physical validation.


## 2026-12-28 — Female coplanar-face refinement and orientation normalization (139/140)

The runner now supports optional `--unify-female-coplanar-faces`. `ShapeUpgrade_UnifySameDomain` is applied to the female STL-rebuilt B-Rep only, with 1e-7 mm linear and 1e-7 rad angular unifier tolerances. Its output is accepted only if it passes `BRepCheck_Analyzer`; otherwise the original valid female B-Rep is retained. The male key solids are not simplified. The Boolean fuzzy tolerance remains 1e-6 mm.

This recovered `Front / front_left / LEFT`, `D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002__P5_FULL_POSE_POS`: the female plate face count fell from 7,268 to 2,440 while remaining valid; female B-Rep volume delta was -2.523484e-08 mm³. All nine male-key Booleans completed, with valid result components, in 3.28 s. Total OCCT intersection is 6.94564768 mm³ versus Manifold 6.94517518 mm³ (absolute difference 0.000472505083 mm³).

The optional unifier is not accepted blindly: on `Front / front_left / LEFT`, D2 zero-clearance, the unified female candidate failed `BRepCheck`; `ShapeFix_Solid` did not repair it, so the runner falls back to the original plate.

The runner also normalizes negative signed volumes by reversing the output solid orientation only. Four historical negative-volume, BRepCheck-valid components were tested: volume sign changed to positive, BRepCheck validity stayed true, and absolute mass was unchanged. Invalid components remain topologically uncertain; reversing orientation is not treated as a topology repair. The consolidated v3 report updates historical signed-volume sums using this convention.

Two glue modes (`GlueShift`, `GlueFull`) were tested and rejected: on one key, they returned the entire male key volume (17.8033 mm³) rather than the approximately 1.6021 mm³ reference; on another, they returned invalid microscopic solids or an empty result. They are not used.

The second previously unresolved case (`Front / front_left / RIGHT`, D2/P0) remains unresolved. With a valid simplified female plate (7,262 → 2,455 faces), keys 1 and 2 returned valid positive intersections (0.20335041 mm³ and 0.14160077 mm³), but key 3 did not complete before the 240-second batch limit. Seven keys therefore remain uncomputed and no case-level classification is assigned.

Consolidated status: **139/140** cases have a complete case-level result; one case remains incomplete. See `simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v3.json` and `.jsonl`. `ROB-02` remains **BLOCKED**; no tolerance approval, fit approval, structural/manufacturing release, loaded operation, or physical validation is granted.


## 2026-12-28 — Fenêtres locales par clé et matrice complète (140/140)

Le runner OCCT prend désormais en charge, en option, une fenêtre femelle locale par clé mâle : il calcule d'abord `Common(plaque_femelle_posée, AABB_clé_mâle_avec_marge)`, puis `Common(clé_mâle, fenêtre_femelle)`. La boîte est obtenue avec `BRepBndLib.AddOptimal_s` sur la clé mâle entière et élargie de 1,0 mm par défaut. Comme toute la clé mâle est contenue dans cette boîte, l'intersection exacte clé/plaque ne peut pas être tronquée par ce découpage. La fenêtre est contrôlée par `BRepCheck`; en cas d'échec, le runner revient à la plaque femelle entière et enregistre le motif. L'option est facultative (`--clip-female-to-male-key-bounds`) et n'est pas activée par défaut. Le runner ajoute aussi `--template-index` et `--output-json` pour des diagnostics ciblés qui n'écrasent pas le rapport principal.

Cette méthode a terminé les neuf intersections qui restaient inachevées pour `Front / front_left / RIGHT`, `D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL`. Le cas a été calculé en 5,88 s de temps booléen total (neuf fenêtres locales valides). Il ne devient toutefois **pas** un cas robuste : quatre résultats de clés (1, 3, 6 et 8) restent invalides au contrôle B-Rep. Cinq clés donnent une intersection positive avec sortie valide et quatre sont topologiquement incertaines ; aucune sortie vide n'est observée pour ce cas. `ShapeFix_Shape` et `ShapeFix_Solid` n'ont pas réparé ces quatre sorties.

Le volume agrégé après normalisation des orientations signées est de **0,547238302 mm³**, contre **0,00569399749 mm³** pour Blender Manifold, soit un écart absolu de **0,541544304 mm³**. La classification OCCT reste `VOLUME_PRESENT_TOPOLOGY_UNCERTAIN`, en désaccord avec Manifold. Les quatre sorties invalides ne sont donc pas converties en interférences robustes.

Une sensibilité importante à la fusion des faces femelles coplanaires a également été observée sur ce cas : avec la plaque originale, le volume local agrégé vaut 0,547238302 mm³ et quatre clés sont invalides ; avec la plaque fusionnée (7 262 → 2 455 faces, B-Rep femelle valide), le volume atteint 2,430117636 mm³ et les neuf sorties sont valides, mais l'écart avec Manifold s'accroît à 2,424423639 mm³. Pour la clé 3 seule, la sortie passe d'environ 0,000000947 mm³ (deux solides invalides) à 2,082936144 mm³ (un solide valide). La fusion coplanaire n'est donc pas retenue pour ce cas : la validité de la plaque d'entrée ne suffit pas à établir la fiabilité d'un booléen aussi sensible.

Bilan consolidé : **140/140 cas calculés**, 1 260 opérations booléennes indépendantes (neuf par cas), 107 intersections volumétriques robustes, 28 cas vides, 5 résultats positifs à topologie incertaine, zéro échec d'exécution booléenne. Accord de classification avec Manifold : **132/140** ; avec Blender Exact : **69/140**. Il n'y a plus de cas sans résultat au niveau du cas, mais les cinq incertitudes topologiques demeurent explicitement. Le résultat ciblé est conservé dans `simulation/results/compact_v2_mecanum_opencascade_template2_D2_P0_local_window_diagnostic_v1.json` et `.jsonl`; la matrice consolidée mise à jour est `simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v4.json` et `.jsonl`. Le rapport v3 est conservé comme photographie historique du statut 139/140.

`ROB-02` reste **BLOCKED**. Ces calculs restent basés sur STL facettisés et ne prouvent ni tolérance continue, ni tolérance de plan, ni chaîne worst-case, ni comportement au contact chargé, résistance, fatigue, matière, fabrication ou validation physique. Aucune libération structurelle, fabrication ou opération chargée n'est autorisée.


## 2026-12-28 — Réparation topologique ciblée de trois clés (D2/P0)

Une analyse approfondie des sous-formes B-Rep a permis de réparer trois des quatre clés initialement invalides du cas `Front / front_left / RIGHT`, D2/P0, sans modifier les tolérances numériques ni les maillages d'entrée :

- **Clé 1** : la face 51 échouait sur `BRepCheck_BadOrientationOfSubshape`. `ShapeFix_Face.FixOrientation`, suivi de `ShapeFix_Shell` et de la reconstruction du solide, rétablit `BRepCheck`. Variation relative du volume absolu : `3,17e-13`.
- **Clé 6** : la face 28 a été reconstruite depuis son plan support et son fil existant, puis retournée pour retrouver l'orientation correcte. La sortie complète passe `BRepCheck` et conserve exactement le volume absolu calculé avant réparation.
- **Clé 8** : les faces 20 et 28 ont été reconstruites depuis les mêmes trois arêtes, remises dans l'ordre connecté canonique `[3, 1, 2]`, puis la coque a été réparée et le solide reconstruit. Toutes les vérifications passent ; variation relative du volume absolu : `9,34e-14`.

Ces opérations réutilisent les arêtes existantes ; aucune coordonnée de sommet n'est déplacée, aucun ajustement de tolérance n'est appliqué et le seuil fuzzy reste `1e-6 mm`. Les sorties réparées restent donc des reconstructions de la géométrie booléenne déjà calculée, avec variation volumique négligeable.

La **clé 3 reste incertaine** : ses deux composantes de `5,27e-7` et `4,20e-7 mm³` ont toujours des faces invalides. La reconstruction planaire à partir des arêtes, les permutations/inversions de contour, `ShapeFix_Face`, `ShapeFix_Shell`, `ShapeFix_Solid` et la reconstruction `SameParameter` n'ont pas fourni de réparation vérifiable. Elles ne sont ni supprimées ni reclassées comme vides.

Après réparation des clés 1, 6 et 8, le cas totalise toujours **0,547238302 mm³**, contre **0,00569399749 mm³** pour Blender Manifold (écart absolu **0,541544304 mm³**). La clé 3 reste topologiquement invalide et l'écart volumique reste majeur : la classification du cas demeure donc `VOLUME_PRESENT_TOPOLOGY_UNCERTAIN`. Le rapport consolidé v5 met à jour les résultats par clé sans changer les comptes de cas (107 robustes, 28 vides, 5 incertains). Voir `simulation/results/compact_v2_mecanum_opencascade_template2_D2_P0_topology_repair_diagnostic_v1.json` et `simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v5.json` (`.jsonl`). Le v4 reste conservé comme photographie antérieure aux réparations.

`ROB-02` demeure **BLOCKED** : ces réparations topologiques ne constituent ni une validation géométrique convergente entre noyaux, ni une tolérance de conception, ni une approbation de fabrication ou de fonctionnement chargé.


## 2026-12-28 — Isolement de la singularité coplanaire D2/P0

L'enquête complémentaire compare le cas nominal D2/P0 aux six poses perturbées de chacun des quatre gabarits. Elle met en évidence un comportement nettement différent au contact nominal exact :

| Gabarit représentatif | OCCT P0 (mm³) | Manifold P0 (mm³) | Rapport OCCT / Manifold |
|---|---:|---:|---:|
| Front / front_left / LEFT | 1,620526475 | 0,005058645 | ≈ 320× |
| Front / front_right / LEFT | 2,873808339 | 0,005338846 | ≈ 538× |
| Front / front_right / RIGHT | 0,635441598 | 0,005258764 | ≈ 121× |
| Front / front_left / RIGHT | 0,547238302 | 0,005693997 | ≈ 96× |

Les quatre cas P0 restent `VOLUME_PRESENT_TOPOLOGY_UNCERTAIN` côté OCCT. Leurs trois jeux analytiques (radial, tangentiel et axial) sont numériquement nuls. La reconstruction STL → B-Rep du gabarit cible conserve neuf solides mâles et une plaque femelle, tous valides ; les écarts relatifs de volume sont respectivement `8,30e-6` et `1,70e-6`. Cela ne prouve pas la justesse de l'intersection, mais n'indique pas de perte volumique importante à l'import.

Le contrôle le plus discriminant est fourni par les poses D2 non nominales : Manifold produit 24 intersections positives robustes ; OCCT en classe 23 robustes et une (`Front / front_left / LEFT`, P4) positive à topologie incertaine. Même pour cette dernière, les volumes OCCT/Manifold restent proches. L'écart volumique relatif maximal observé entre les deux noyaux reste inférieur à **0,181 %** sur les 24 cas perturbés. Pour `Front / front_left / RIGHT`, P1 et P2 donnent respectivement 2,185477 / 2,187768 mm³ et 2,185572 / 2,185410 mm³ ; P3 à P6 restent également en accord.

Sur la cible `Front / front_left / RIGHT`, les clés OCCT 1, 2, 6 et 8 totalisent encore **0,545450 mm³** après les réparations topologiques, alors que les composantes Manifold attribuées aux neuf sites totalisent **0,005694 mm³**. L'écart ne vient donc pas de la seule clé 3 restée invalide. La validité B-Rep des trois réparations (1, 6, 8) ne résout pas la divergence géométrique.

**Interprétation retenue :** les preuves isolent une instabilité booléenne spécifique au contact exactement coplanaire/coïncident de D2/P0. Elles n'établissent pas qu'il existe une pénétration physique de 0,547 mm³, ni que le résidu Manifold de 0,0057 mm³ représente une pénétration réelle. Blender Exact fournit lui aussi des sorties topologiquement incertaines et des volumes nettement plus élevés ; il ne constitue donc pas un arbitre indépendant.

**Décision :** conserver les quatre cas D2/P0 comme topologiquement incertains ; ne pas les reclasser en interférence volumétrique robuste ni en contact vide. Les poses perturbées concordantes peuvent rester des résultats d'écran, sans être transformées en tolérances. Une adjudication dédiée au contact/coplanarité (géométrie de distance ou test de contact robuste, en plus du booléen) est nécessaire avant toute conclusion sur le jeu nul. Les réparations locales supplémentaires ne sont pas une réponse à cet écart volumique.

Le diagnostic reproductible est `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_opencascade_coplanar_sensitivity_v1.py`; son résultat est `simulation/results/compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json`. Il reprend la matrice v5, le rapport Manifold indépendant, les volumes de reconstruction et le diagnostic des réparations. La scène source n'est pas modifiée. `ROB-02` reste **BLOCKED** ; aucune tolérance de fabrication, approbation d'ajustement, libération structurelle ou opération chargée n'est accordée.


## 2026-12-28 — Adjudication indépendante des surfaces de contact D2/P0

Une vérification géométrique indépendante des booléens OCCT/Manifold a été exécutée avec VTK 9.5.2 sur les quatre gabarits D2/P0. Les coordonnées des triangles STL (repère monde, mm) ont été ramenées au repère local avec l'inverse de `matrix_world` Blender, puis affectées au site de clé le plus proche dans le plan local X/Z. Cette conversion corrige une erreur d'analyse antérieure : les centres de sites du manifeste sont locaux et ne doivent pas être comparés directement aux coordonnées monde des STL.

Résultats de partition : **756 triangles mâles par gabarit**, répartis exactement en **9 groupes de 84 triangles**. Les 36 clés extraites passent le contrôle de fermeture/manifold VTK : zéro arête frontière et zéro arête non-manifold par clé. Les quatre maillages femelles passent également ces deux contrôles. Les volumes de surface mâles agrégés sont compris entre 161,476363 et 161,478861 mm³ selon le gabarit.

Pour chaque clé, 336 points de surface (trois sommets et un centroïde par triangle) ont été échantillonnés face à la plaque femelle. Les 36 sites présentent des points à moins de 0,01 mm de la surface femelle ; **3 168 échantillons** satisfont ce seuil sur les 12 096 échantillons. Les échantillons classés à l'intérieur par `vtkSelectEnclosedPoints` restent eux aussi à moins de **0,000144 mm** de la surface femelle. Cela constitue un indice indépendant fort de contact/coïncidence locale au jeu nominal nul, et non la preuve d'une pénétration volumique mesurable. Les tests point-dans-solide au voisinage immédiat d'une surface coplanaire restent sensibles aux tolérances numériques ; les distances signées VTK ne sont pas utilisées pour trancher le signe.

**Limites :** l'échantillonnage de sommets et centroïdes ne constitue pas une preuve continue de l'absence d'intersection entre triangles ; il ne fournit ni aire exacte de contact, ni volume d'interpénétration certifié, ni validation de pression/charge. Les résultats n'annulent donc pas les divergences booléennes OCCT/Manifold. Ils renforcent l'hypothèse de contact nominal coplanaire et expliquent pourquoi un booléen peut être instable au jeu zéro, sans reclasser les quatre cas comme interférences robustes ou comme vides.

Artefacts : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_independent_surface_contact_v1.py`; `simulation/results/compact_v2_mecanum_surface_contact_frame_metadata_v1.json`; `simulation/results/compact_v2_mecanum_independent_surface_contact_v1.json`; test `tests/test_mecanum_independent_surface_contact_v1.py`. La scène source reste inchangée. `ROB-02` reste **BLOCKED**.


## 2026-12-28 — Micro-interférence locale mesurée par distance signée

L'échantillonnage VTK précédent, basé sur les sommets et centroïdes, ne suffisait pas à distinguer le contact exact d'une pénétration de quelques micromètres. Une mesure plus discriminante a donc été ajoutée : 465 points barycentriques strictement intérieurs par triangle de clé, soit **39 060 points par clé** et **1 406 160 points** pour les 36 clés des quatre gabarits. Les points dont la distance signée à la plaque femelle est inférieure à `−0,0001 mm` sont conservés uniquement si `vtkSelectEnclosedPoints` confirme également leur appartenance au volume femelle. Une seconde mesure suit la normale intérieure de chaque clé et localise par dichotomie la sortie du volume femelle. L'aire et le volume sont estimés par quadrature surfacique pondérée sur les triangles, pas par un booléen volumique.

Résultat à la résolution 32 : **60 799 échantillons** sur la surface mâle sont confirmés à l'intérieur de la plaque femelle ; les **36 clés sur 36** possèdent de tels échantillons. L'intégration donne une aire affectée estimée de **10,548 mm²** et un volume d'interpénétration estimé de **0,013785 mm³** sur les quatre gabarits. La profondeur signée maximale échantillonnée est **0,002697 mm** ; la profondeur maximale de sortie le long d'une normale intérieure atteint **0,002803 mm**. Les estimations par gabarit sont proches : environ 0,00344 mm³ par cas.

Le résultat est vérifié à deux résolutions : la résolution 24 donne 0,013580 mm³ et 10,184 mm² ; la résolution 32 donne 0,013785 mm³ et 10,548 mm², soit un écart d'environ **1,5 % sur le volume** et **3,5 % sur l'aire**. Les contrôles artificiels sont discriminants : une translation positive de 0,05 mm selon X est détectée comme recouvrement ; une translation négative de 0,05 mm selon Y ne donne aucun échantillon en recouvrement. Le seuil signé de 0,0001 mm écarte les faibles signes de frontière observés dans le contrôle négatif.

Comparaison des volumes par gabarit :

| Gabarit | VTK, quadrature (mm³) | Manifold (mm³) | OCCT (mm³) |
|---|---:|---:|---:|
| Front / front_left / LEFT | 0,003443 | 0,005059 | 1,620526 |
| Front / front_left / RIGHT | 0,003448 | 0,005694 | 0,547238 |
| Front / front_right / LEFT | 0,003443 | 0,005339 | 2,873808 |
| Front / front_right / RIGHT | 0,003451 | 0,005259 | 0,635442 |

Le signe de `vtkImplicitPolyDataDistance` n'est pas utilisé seul : **350 points** ont été négatifs selon cette fonction mais n'ont pas été confirmés à l'intérieur par `vtkSelectEnclosedPoints`; ils sont exclus de l'intégration. Les 60 799 points retenus passent les deux contrôles. L'estimation VTK est entre **60,6 % et 68,1 %** du volume Manifold, mais reste **environ 159 à 835 fois inférieure** aux volumes OCCT selon le gabarit. Cela indique que les maillages D2/P0 comportent bien une micro-interférence locale de l'ordre de 1–3 µm ; en revanche, l'ampleur des résidus OCCT n'est pas corroborée par l'intégration surfacique indépendante. L'accord n'est pas exact : la quadrature VTK est une estimation sur STL triangulés et ne remplace ni un booléen robuste, ni une intégration volumique exacte, ni les surfaces analytiques de la CAO native.

**Interprétation mise à jour :** les quatre cas ne représentent pas un contact mathématiquement parfait dans les STL exportés. Ils contiennent un très faible recouvrement local, compatible en ordre de grandeur avec les petites sorties positives Manifold, mais incompatible avec les volumes OCCT beaucoup plus élevés. La singularité coplanaire et l'instabilité des booléens restent donc réelles ; il ne faut ni ignorer la micro-interférence, ni interpréter les grands volumes OCCT comme des pénétrations physiques démontrées.

La scène Blender source a été contrôlée par SHA-256 et reste strictement inchangée (`d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2`). Artefacts : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_surface_penetration_v3.py`; `simulation/results/compact_v2_mecanum_surface_penetration_v3.json`; contrôle de résolution `simulation/results/compact_v2_mecanum_surface_penetration_v3_resolution_check.json`; test `tests/test_mecanum_surface_penetration_v3.py`.

**Décision :** ne pas déplacer les surfaces ni introduire une tolérance de conception à partir de ces estimations. La vraie géométrie analytique, le réglage de contact et la chaîne de tolérances doivent être examinés avant toute correction. `ROB-02` reste **BLOCKED** ; aucune approbation d'ajustement, fabrication, libération structurelle ou opération chargée n'est accordée.


## 2026-12-28 — Vérification de provenance sur les maillages Blender natifs D2/P0

La source `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend` contient des objets `MESH` polygonaux et non des surfaces paramétriques NURBS ou un B-Rep analytique. L'audit reprend les quatre gabarits D2/P0 directement depuis ces objets : extraction des clés, transformation dimensionnelle mâle et modification booléenne femelle, sans sauvegarder ni modifier la scène. Les quatre coupons mâles contiennent chacun neuf composants fermés ; les plaques femelles sont fermées/manifold. Le contrôle SHA-256 global de la scène est identique avant/après.

La chaîne d'export a ensuite été reproduite depuis les objets D2/P0 encore en mémoire avec le même exporteur `write_ascii_stl` et la triangulation BMesh `FIXED/EAR_CLIP`. Les empreintes du STL mâle et du STL femelle correspondent **octet pour octet** aux fichiers archivés précédemment mesurés par VTK, pour les **4/4 gabarits mâles et 4/4 gabarits femelles**. L'export STL utilise neuf décimales en mm ; l'erreur maximale de quantification des coordonnées est donc négligeable devant la profondeur mesurée. Cela relie l'estimation VTK à la triangulation produite à partir des objets Blender natifs, et non à un autre export ou à une transformation intermédiaire.

Le calcul de surface dense (1 406 160 échantillons, résolution barycentrique 32) demeure celui de l'audit VTK précédent : 60 799 points confirmés à l'intérieur de la plaque, les 36 clés sur 36 concernées, aire intégrée estimée **10,548 mm²**, volume estimé **0,013785 mm³**, profondeur signée maximale **0,002697 mm** et profondeur maximale de sortie le long de la normale mâle **0,002803 mm**. Le contrôle de résolution 24/32 reste stable à environ 1,5 % en volume et 3,5 % en aire. Puisque les STL réexportés sont identiques aux entrées archivées, cette micro-interférence est présente dans la triangulation de production issue des maillages Blender avant sérialisation ; elle n'est pas créée par l'arrondi ASCII STL.

Un booléen Blender Exact a été exécuté séparément sur les mêmes opérandes D2/P0 en mémoire. Les quatre résultats donnent des volumes positifs de **33,734 à 71,131 mm³**, mais tous sont topologiquement invalides : 1 à 4 arêtes frontière et 174 à 196 arêtes non-manifold selon le gabarit. Ils sont classés `VOLUME_PRESENT_TOPOLOGY_UNCERTAIN` et leurs volumes ne sont pas retenus comme des mesures physiques. Ils confirment au contraire que le booléen exact n'est pas un arbitre stable au contact coplanaire.

Une tentative de classification directe des polygones femelles non triangulés a également été écartée comme arbitre : certaines faces générées par les opérations booléennes D2 ne sont pas planes (écart maximal sommet/plan de face de **0,008 à 0,025 mm** sur les quatre gabarits). Le résultat point-dans-solide dépend alors de la tessellation choisie. La surface effectivement exportée par l'outil de production est la triangulation BMesh `FIXED/EAR_CLIP`, dont l'empreinte STL est vérifiée ; c'est cette surface triangulée qui sert à l'estimation VTK. Les surfaces analytiques sous-jacentes n'existent pas dans le fichier Blender courant, qui ne contient que des maillages polygonaux.

**Interprétation retenue :** il existe une micro-interférence locale de l'ordre de 1 à 3 µm dans la triangulation D2/P0 générée à partir des objets Blender natifs. Son volume reste une estimation surfacique, pas un volume booléen exact. Les grands volumes OCCT/Blender Exact, associés à des topologies invalides, ne sont pas corroborés. Aucune géométrie n'est corrigée sur la base de cette mesure. `ROB-02` reste **BLOCKED**.

Artefacts : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_native_surface_contact_v1.py`; `simulation/results/compact_v2_mecanum_native_surface_contact_v1.json`; `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_blender_native_boolean_v1.py`; `simulation/results/compact_v2_mecanum_blender_native_boolean_v1.json`.


## 2026-12-28 — Balayage du raccordement congé de racine / mortaise D2/P0

La localisation VTK par clé a montré que les points retenus pour la micro-interférence sont concentrés dans la bande axiale locale `q = 0,1787–0,1879 mm`, immédiatement après le début du remplissage annulaire femelle (`q = 0,176 mm`, soit le paramètre nominal de 0,175 mm plus le recouvrement de jonction de 0,001 mm). Les facettes mâles concernées ont une composante axiale absolue de normale proche de **0,186**, tandis que les parois femelles voisines sont verticales (composante axiale nulle). Le recouvrement se situe donc sur le flanc incliné du congé de racine, à la transition avec la paroi de mortaise, et non sur toute la longueur de la clé.

La comparaison des deux empilages est discriminante. D1 (`D1_SIDE_CLEARANCE_005_AXIAL_ZERO`) conserve **0,05 mm de jeu par côté** et ne donne aucun échantillon confirmé à l'intérieur de la femelle sur les 36 clés, aux seuils de distance signée de 0,0001 et 0,00025 mm. D2 (`D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO`) annule ce jeu radial/tangentiel ; à la même résolution VTK (16 subdivisions barycentriques, 105 échantillons strictement intérieurs par triangle), les **36 clés sur 36** présentent des points confirmés dans la femelle. Le volume surfacique estimé pour D2 au seuil de 0,0001 mm est **0,015583 mm³** (aire estimée **9,280 mm²** sur quatre gabarits).

Le mécanisme de construction correspondant est vérifiable dans le code : `transform_male_coupon` applique le facteur axial `projection_factor = 1,10` à **tous** les sommets du coupon mâle, y compris le congé de racine. En parallèle, le début du remplissage annulaire femelle reste fixé par `MOUTH_RELIEF_DEPTH_MM = 0,175 mm`, avec le recouvrement de jonction de 0,001 mm, soit `q = 0,176 mm`. La portée axiale théorique `0,175 × 1,10 = 0,1925 mm` donne un ordre de grandeur compatible avec la bande observée sur le flanc du congé. Il s'agit d'une explication géométrique fortement étayée par les essais, mais pas d'une preuve analytique B-Rep : la source reste un maillage Blender polygonal.

Pour tester cette hypothèse sans toucher à la scène source, quatre plaques femelles temporaires ont été reconstruites par le même générateur D2 en déplaçant uniquement le début du remplissage annulaire femelle. Les dimensions mâles et femelles D2 (**5,15 × 3,15 mm**), la projection mâle (**1,10 mm**) et la profondeur principale de mortaise (**1,10 mm**) sont conservées. Ce paramètre ne prolonge pas l'ouverture superficielle 5,65 × 3,65 mm : il retarde la transition de l'ancien profil 5,3 × 3,3 mm vers le logement D2 plus étroit de 5,15 × 3,15 mm. Les **16 variantes** femelles (quatre paramètres × quatre gabarits) passent toutes les contrôles de plaque unique fermée/manifold ; la scène `.blend` source reste identique par SHA-256.

Résultats VTK, 36 clés et deux seuils signés indépendants :

| Paramètre de transition femelle (mm) | Début réel du remplissage `q` (mm) | Échantillons intérieurs à 0,1 µm | Volume estimé (mm³) | Échantillons intérieurs à 0,25 µm |
|---:|---:|---:|---:|---:|
| 0,175 (D2 d'origine) | 0,176 | 12 150 | 0,0155830 | 12 096 |
| 0,180 | 0,181 | 8 118 | 0,0078054 | 8 064 |
| 0,185 | 0,186 | 4 086 | 0,0026235 | 4 032 |
| 0,190 | 0,191 | 54 | 0,00003566 | 0 |
| 0,1935 | 0,1945 | 48 | 0,00003566 | 0 |

Au premier niveau testé de 0,190 mm, les 54 échantillons restants au seuil de 0,1 µm se concentrent sur quatre clés réparties entre les gabarits ; leur profondeur est d'environ **0,10–0,13 µm**. Ils ne sont plus confirmés au seuil de 0,25 µm. À 0,190 mm, aucun des 36 sites n'a donc de point confirmé à ce seuil supérieur. La réduction du volume surfacique estimé dépasse **99,7 %** par rapport au D2 initial. Le niveau 0,185 mm ne suffit pas : les 36 clés présentent encore des points intérieurs. Le niveau 0,190 mm est le premier des quatre niveaux explorés qui supprime les échantillons au seuil de 0,25 µm.

**Conclusion causale :** l'interaction entre le facteur axial D2 de 1,10 appliqué à tout le congé mâle et le début du remplissage annulaire femelle figé à 0,176 mm, combinée à l'annulation du jeu latéral en D2, explique fortement la micro-interférence sur le flanc de racine. Retarder cette transition réduit l'estimation surfacique à un niveau résiduel non confirmé au seuil de 0,25 µm. Cela identifie une cause dominante, mais ne sélectionne pas de correction finale. Le paramètre 0,190 mm est uniquement un niveau de sensibilité exploratoire ; ce n'est ni une cote de conception validée, ni une tolérance de fabrication. Son impact sur le support, la pression de contact, la résistance de la plaque, les tolérances, la fabrication et les charges n'est pas qualifié. Aucune géométrie source n'a été modifiée et `ROB-02` reste **BLOCKED**.

Artefacts : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_depth_sweep_v1.py`; `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_depth_vtk_sweep_v1.py`; `simulation/results/compact_v2_mecanum_relief_depth_sweep_v1.json`; `simulation/results/compact_v2_mecanum_relief_depth_vtk_sweep_v1.json`; test `tests/test_mecanum_relief_depth_sweep_v1.py`.
