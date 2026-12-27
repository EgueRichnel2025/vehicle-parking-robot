# Compact V2 — écran dimensionnel de l'ajustement clé/mortaise Mecanum

**Date :** 27 décembre 2026  
**Statut :** `ACTUAL_MALE_FEMALE_DIMENSIONAL_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY`  
**Disposition :** ajustement nominal géométriquement compatible dans les maillages sauvegardés ; sensibilité des dimensions isolées et de plusieurs empilages exploratoires contrôlée. Aucune tolérance de plan ni classe d'ajustement n'est approuvée.

## 1. Géométrie de référence

L'étude repart des maillages réels de la scène candidate V3 R0,175 mm, sans modifier le fichier `.blend` :

| Dimension | Mâle | Femelle | Jeu nominal |
|---|---:|---:|---:|
| Longueur radiale | 5,00 mm | 5,30 mm | 0,15 mm par côté |
| Largeur tangentielle | 3,00 mm | 3,30 mm | 0,15 mm par côté |
| Projection / profondeur principale | 1,00 mm | 1,20 mm | 0,20 mm axial au fond |

La bouche femelle évasée issue du candidat R0,175 est conservée à `5,65 × 3,65 × 0,175 mm`. Seules les dimensions de la mortaise principale plus profonde sont modifiées dans les cas dimensionnels.

## 2. Méthode

- Réouverture de la scène candidate V3 et vérification des empreintes de maillage par rapport aux quatre gabarits locaux du validateur indépendant. Chaque gabarit représente quatre interfaces identiques avec transformation relative identité : 16 interfaces et 144 clés au total.
- Extraction par booléen exact de la projection mâle sauvegardée complète de `1,00 mm`, avec exclusion de `0,002 mm` au seul plan d'interface. Les neuf composantes de clé restent séparées et attribuées à leurs sites.
- Variation des dimensions radiale et tangentielle des clés mâles par mise à l'échelle de la géométrie mâle réellement extraite, dans le repère radial/tangent de chaque site. Le profil du congé suit cette transformation ; son rayon n'est donc pas une variable indépendante dans cette étude.
- Variation des dimensions femelles par union booléenne d'un anneau fermé pour réduire l'ouverture, ou différence booléenne d'un anneau fermé pour l'agrandir. Pour combiner une mortaise rétrécie avec un fond moins profond, les deux volumes de remplissage sont d'abord fusionnés en un outil fermé, puis réunis à la plaque en une seule opération.
- Variation de la profondeur femelle par outil de remplissage (fond moins profond) ou de coupe (fond plus profond). La projection mâle est mise à l'échelle autour du plan de contact pour varier sa longueur axiale.
- Vérification indépendante de chaque plaque femelle modifiée : maillage fermé, manifold, à composante unique et volume positif, puis trois rayons par site (demi-ouverture radiale, demi-ouverture tangentielle et profondeur de fond). La demi-ouverture est contrôlée à `q = 0,60 mm` dans la mortaise principale ; le fond est mesuré au centre de la clé depuis `q = 2,00 mm`. Tolérance numérique de contrôle des rayons : `0,005 mm`.
- Intersection volumique par booléen exact Blender entre le coupon mâle perturbé et le matériau de la plaque femelle modifiée. Un volume positif n'est qualifié d'interférence robuste que si la sortie est fermée/manifold ; les sorties positives à topologie douteuse restent explicitement `VOLUME_PRESENT_TOPOLOGY_UNCERTAIN`.

La matrice contient **43 cas par gabarit**, soit **172 booléens exacts**. Elle comporte des variations isolées de `±0,05` et `±0,10 mm`, des empilages opposés de taille à `0,10`, `0,15`, `0,16` et `0,18 mm`, des variations de projection/profondeur, des empilages axiaux et deux cas complets taille + profondeur.

## 3. Résultats globaux

| Contrôle | Résultat |
|---|---:|
| Interfaces / gabarits / répétitions | 16 / 4 / 4 |
| Clés couvertes | 144 |
| Cas par gabarit / booléens exacts | 43 / 172 |
| Cas nominaux sans intersection volumique | 4/4 |
| Plaques femelles modifiées, géométrie vérifiée | 172/172 |
| Rayons de contrôle dimensionnel | 4 644 |
| Erreur maximale observée sur les rayons | 0,002003 mm |
| Cas avec interférence volumique fermée/manifold | 36 |
| Sorties positives à topologie incertaine | 12 |
| Cas de faible volume proche de la tangence (sous-ensemble des interférences robustes) | 5 |
| Composantes d'interférence non attribuées à une clé | 0 |

Les 172 plaques femelles modifiées ont toutes une composante unique, zéro arête frontière et zéro arête non-manifold. Les 27 rayons par cas (9 sites × 3 mesures) restent sous le seuil de contrôle de `0,005 mm`.

## 4. Lecture des jeux latéraux

Les dimensions mâles seules et les dimensions femelles seules, lorsqu'elles varient individuellement jusqu'à `±0,10 mm` dans cette grille, ne produisent pas de volume d'intersection. Les empilages opposés de `+0,10 mm` sur la clé et `−0,10 mm` sur la mortaise laissent `0,05 mm` de jeu par côté et restent vides en volume pour les trois familles (radiale, tangentielle et deux axes).

La frontière de jeu nul est numériquement délicate :

- à `+0,15 / −0,15 mm`, le jeu analytique par côté est nul ; les sorties diffèrent selon l'orientation et le gabarit, entre petits volumes fermés et topologie booléenne incertaine ;
- les petits volumes fermés de cette frontière sont signalés comme quasi-tangences et ne constituent pas une marge d'assemblage robuste ;
- les sorties positives non-manifold sont classées incertaines, même si leur volume numérique affiché est élevé. Elles ne sont pas comptées comme interférences physiques établies.

Quand l'empilage dépasse cette frontière, les résultats sont plus cohérents :

| Empilage opposé mâle / femelle | Jeu par côté calculé | Résultat géométrique |
|---|---:|---|
| `+0,16 / −0,16 mm` radial | −0,01 mm | Interférence fermée dans 4/4 gabarits |
| `+0,16 / −0,16 mm` tangentielle | −0,01 mm | 3/4 fermés, 1/4 topologie incertaine |
| `+0,16 / −0,16 mm` deux axes | −0,01 mm | Interférence fermée dans 4/4 gabarits |
| `+0,18 / −0,18 mm` radial | −0,03 mm | Interférence fermée dans 4/4 gabarits |
| `+0,18 / −0,18 mm` tangentielle | −0,03 mm | Interférence fermée dans 4/4 gabarits |
| `+0,18 / −0,18 mm` deux axes | −0,03 mm | Interférence fermée dans 4/4 gabarits |

Le premier niveau à `−0,01 mm` est donc déjà en collision dans la plupart des cas, mais la frontière de jeu nul reste à considérer comme indécise. Le niveau à `−0,03 mm` produit des intersections volumétriques fermées répétables pour les trois familles de taille.

## 5. Lecture du jeu axial et des empilages complets

- Des changements isolés de projection mâle jusqu'à `+0,12 mm` ou de profondeur femelle jusqu'à `±0,10 mm` restent sans volume d'intersection dans les cas échantillonnés.
- L'empilage axial `projection mâle +0,10 mm / profondeur femelle −0,10 mm` atteint un jeu axial théorique nul ; les quatre gabarits restent sans intersection volumique.
- L'empilage `+0,12 / −0,10 mm` crée un dépassement axial de `0,02 mm` et une interférence volumique fermée dans les quatre gabarits, d'environ `2,70 mm³` par interface pour les neuf clés.
- Le cas complet `taille +0,10/−0,10 mm` et jeu axial nul donne des sorties positives à topologie incertaine dans les quatre gabarits ; il n'est pas interprété comme un ajustement validé.
- Le cas complet `taille +0,16/−0,16 mm` avec dépassement axial de `0,02 mm` donne une interférence volumique fermée dans les quatre gabarits (environ `4,32 mm³` par interface).

## 6. Limites et disposition

Les valeurs de variation sont des points de sensibilité choisis par l'analyste ; elles ne proviennent ni d'un plan de fabrication, ni d'une capacité fournisseur, ni d'un procédé sélectionné. La grille n'est ni une chaîne statistique de tolérances, ni une analyse Monte-Carlo, ni une preuve continue du comportement entre les cas testés. Les cas de jeu nul, de faible volume ou de sortie non-manifold ne doivent pas être utilisés comme critère d'acceptation ou de refus industriel sans raffinement numérique et validation physique.

Le rayon de congé R0,175 mm suit la déformation radiale/tangentielle du mâle et n'a pas été testé comme cote indépendante. Le relief de bouche femelle reste fixe. Les recouvrements de `0,002 mm` et de jonction de remplissage `0,020 mm` sont uniquement des aides géométriques pour les booléens, pas des jeux ou tolérances physiques.

La matrice dimensionnelle de ce document est désormais complétée par l’écran combiné avec translation, lacet et inclinaisons : `docs/mechanical/compact-v2-mecanum-dimensional-pose-interaction-v1.md` et `simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json`. Les sorties positives à topologie incertaine restent explicitement hors de toute qualification de fit. Le second moteur booléen Manifold a ensuite recroisé les 140 cas : `docs/mechanical/compact-v2-mecanum-independent-boolean-refinement-v1.md` et `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json`. Aucun état de surface, bavure, revêtement, effet thermique, déformation élastique, force d'insertion, pression de contact, charge de cisaillement, contrainte, résistance, fatigue, usure ou durée de vie n'est évalué. Aucun essai physique n'a été réalisé.

La scène candidate `.blend` est inchangée : SHA-256 identique avant et après l'audit. `ROB-02` reste `BLOCKED`. Aucune tolérance de plan, classe d'ajustement, approbation de fit, libération structurelle, autorisation de fabrication ou opération chargée n'est accordée.

## 7. Artefacts et reproduction

- Audit Blender : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1.py`
- Rapport JSON : `simulation/results/compact_v2_mecanum_key_mortise_dimensional_stack_v1.json`
- Tests : `tests/test_mecanum_key_mortise_dimensional_stack_v1.py`
- Écran combiné dimensions/pose : `docs/mechanical/compact-v2-mecanum-dimensional-pose-interaction-v1.md` et `simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json`
- Scène candidate en lecture seule : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1.py
python3 -m pytest -q tests/test_mecanum_key_mortise_dimensional_stack_v1.py
```
