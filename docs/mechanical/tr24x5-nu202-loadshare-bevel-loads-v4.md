<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — recalcul V4 des efforts coniques et de l'arbre avec partage dérivé des deux vis

**Date :** 22 décembre 2026  
**Statut :** `ECCENTRICITY_AND_THREAD_FRICTION_DERIVED_LOAD_SPLITS_WITH_SIGNED_BEVEL_FORCE_ENVELOPE_RECALCULATED_NOT_DESIGN_RELEASE`  
**Périmètre :** reconstruction du calcul numérique V3 à partir des sources d'entrée disponibles et comparaison avec le résultat V3 préservé. Aucun changement CAO.

## 1. Pourquoi cette V4

Le calculateur d'origine `screen_tr24x5_nu202_loadshare_bevel_loads_v3.py` n'a pas pu être récupéré depuis le volume NTFS externe. Le fichier de remplacement V3 est un adaptateur de récupération : il vérifie l'empreinte SHA-256 du JSON sauvegardé et réexporte ses tableaux, mais ne recalcule pas les efforts.

La V4 est un nouveau calculateur exécutable. Elle reprend les équations et conventions du balayage signé V2, remplace les trois répartitions de couple paramétriques 50/50, 60/40 et 70/30 par les répartitions calculées dans le modèle de charge des deux vis, puis recalcule les réactions d'appui, les efforts axiaux encadrés et les contraintes aux épaulements.

La V4 ne prétend pas être le fichier historique retrouvé. C'est une reconstruction indépendante et documentée, comparée numériquement au résultat V3 conservé.

## 2. Sources et traçabilité

| Élément | Source utilisée |
|---|---|
| Efforts moyens des engrenages coniques | `simulation/results/tr24x5_bevel_ratio_architectures_v2/tr24x5_bevel_ratio_architectures_v2.json` |
| Géométrie V3 et sens axial des pignons latéraux | `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json` |
| Répartitions calculées par excentricité et frottement | `simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json` |
| Géométrie de l'arbre, rigidité et modèle de poutre | `simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py` |
| Référence gelée pour comparaison seulement | `simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json` |

Les quatre sources de recalcul (écran d'engrenages, métadonnées de l'assemblage, modèle de partage de charge et modèle d'arbre) ont leur empreinte SHA-256 enregistrée dans le JSON V4. La référence V3 n'est pas une entrée du calcul : elle ne sert qu'à vérifier la reconstruction.

## 3. Modèle du partage des deux vis

Le corps est ramené à deux appuis transversaux situés à `y = −140 mm` et `y = +140 mm`, soit une portée de 280 mm. La largeur du pneu utilisée est de 195 mm. Le modèle ajoute au partage de la charge utile la masse de mécanisme supposée centrée.

Pour une excentricité `e` positive vers la droite :

`R_gauche = m_payload·g·(0,5 − e/280) + m_mécanisme·g/2`

`R_droite = m_payload·g·(0,5 + e/280) + m_mécanisme·g/2`

Chaque réaction verticale est convertie en effort horizontal de coin avec l'angle de 8°, puis en couple de vis TR24×5 en utilisant le diamètre moyen de filet de 21 mm, le pas de 5 mm, le demi-angle de filet de 15° et le coefficient de frottement propre à chaque vis. Les coefficients de frottement sont des hypothèses de sensibilité, pas des mesures.

Les 12 configurations choisies couvrent : charge centrée, excentricités de ±28 mm et ±56 mm, +84 mm, deux dispersions de frottement centrées et quatre combinaisons d'excentricité/frottement. Elles sont appliquées aux références de masse 420 kg et 720 kg. Pour les quatre cas d'engrenages, la correspondance utilisée est 420 kg pour le cas MuJoCo 420 kg et 720 kg pour le cas MuJoCo 720 kg, le cas analytique de bras et le cas MuJoCo avec damping 0,02.

Les parts de couple gauche/droite sont ensuite propagées à couple total constant : chaque branche latérale est multipliée par `2 × part_de_couple`. Le maillage conique central d'entrée conserve son effort correspondant au couple total.

## 4. Calcul des engrenages, de l'arbre et des roulements

Le calcul reprend les engrenages coniques droits supposés, avec diamètre primitif moyen à mi-largeur de denture. La réduction latérale conserve le pignon 20 dents, la roue 47 dents, le module 1,5 et la largeur de face 8 mm. Le maillage central 1:1 conserve le module 2,5 et la largeur de face 10 mm.

Les composantes tangentielles changent de signe avec le sens du moteur. Les directions de poussée des pignons latéraux sont appliquées suivant les axes sortants présents dans les métadonnées V3 : −X à gauche et +X à droite. Les composantes radiales latérales et centrale sont balayées dans les deux sens. Le signe de la poussée axiale de la roue centrale est également calculé dans les deux sens, car la CAO sans denture ne fixe pas le côté de contact.

L'arbre est modélisé par trois plans de poutre Euler–Bernoulli à section variable : radial, tangentiel et poids propre. Les charges et réactions sont combinées vectoriellement aux quatre stations de support `X = −420, −250, −236 et −20 mm`. Les contraintes aux raccordements sont estimées à partir des moments combinés, des diamètres locaux et d'un facteur théorique `Kt` en flexion. La torsion est balayée avec `Kts = 1 à 3`; la valeur `Kts = 3` sert de borne comparative, pas de coefficient certifié.

La charge minimale du NU202 est évaluée avec la formule catalogue déjà employée dans les études précédentes, à 1 504,893 tr/min. Le ratio présenté est `réaction radiale minimale / charge minimale calculée`. Un ratio inférieur à 1 indique que le critère minimal n'est pas satisfait dans au moins une orientation du balayage. Il ne s'agit ni d'un calcul de durée de vie ni d'une sélection de roulement.

## 5. Taille du recalcul et vérification de reconstruction

| Sortie | Nombre |
|---|---:|
| Configurations de partage de charge | 12 par référence de masse |
| Groupes charge–répartition | 48 |
| Options de signe axial central | 96 |
| Scénarios complets (4 signes radiaux × 2 sens de moteur par groupe) | 384 |

La vérification a rapproché chaque scénario V4 de son identifiant V3 préservé. Les 384 identifiants correspondent. Les couples des deux branches, les réactions de chaque support, les ratios de charge minimale et les contraintes maximales de Von Mises sont identiques à la précision machine : écart absolu maximal **0** sur les champs numériques contrôlés. Les objets `support_reactions_N` et `critical_root` correspondent également exactement. Les 48 groupes de synthèse et les 96 lignes de poussée axiale correspondent champ par champ au JSON V3.

Cette égalité confirme que le calculateur reconstruit les résultats historiques à partir des entrées conservées. Elle ne valide pas les hypothèses physiques communes aux deux versions.

## 6. Résultats représentatifs — ratio minimal NU202

Les ratios ci-dessous sont le pire cas parmi les orientations signées pour chaque groupe. `1,00` est la frontière du seul critère de charge minimale étudié.

| Configuration de partage | Couple gauche/droite à 420 kg | Ratio NU202 420 kg | Couple gauche/droite à 720 kg | Ratio NU202 720 kg |
|---|---:|---:|---:|---:|
| Centré, μ = 0,12 / 0,12 | 50,0 / 50,0 % | 1,238 | 50,0 / 50,0 % | 1,800 |
| Charge droite, e = +28 mm | 40,4 / 59,6 % | 1,039 | 40,2 / 59,8 % | 1,504 |
| Charge gauche, e = −28 mm | 59,6 / 40,4 % | 0,997 | 59,8 / 40,2 % | 1,444 |
| Charge droite, e = +56 mm | 30,8 / 69,2 % | 0,790 | 30,5 / 69,5 % | 1,137 |
| Charge gauche, e = −56 mm | 69,2 / 30,8 % | 0,758 | 69,5 / 30,5 % | 1,089 |
| Charge droite, e = +84 mm | 21,2 / 78,8 % | 0,543 | 20,7 / 79,3 % | 0,770 |
| Centré, μ = 0,09 / 0,15 | 42,1 / 57,9 % | 1,083 | 42,1 / 57,9 % | 1,575 |
| Centré, μ = 0,08 / 0,16 | 39,5 / 60,5 % | 1,016 | 39,5 / 60,5 % | 1,477 |
| Charge droite, frottement élevé côté chargé | 33,0 / 67,0 % | 0,848 | 32,9 / 67,1 % | 1,228 |
| Charge droite, frottement faible côté chargé | 48,2 / 51,8 % | 1,241 | 48,1 / 51,9 % | 1,798 |
| Charge gauche, frottement élevé côté chargé | 67,0 / 33,0 % | 0,814 | 67,1 / 32,9 % | 1,177 |
| Charge gauche, frottement faible côté chargé | 51,8 / 48,2 % | 1,193 | 51,9 / 48,1 % | 1,729 |

Pour 420 kg, le NU202 devient marginal dès le cas de charge gauche à 28 mm (ratio 0,997) et ne satisfait pas le critère dans les scénarios à 56 et 84 mm. Pour 720 kg, les scénarios jusqu'à 56 mm restent au-dessus de 1, mais le cas à 84 mm tombe à 0,770. L'augmentation supposée du frottement sur le côté chargé aggrave le ratio ; la baisse du frottement sur ce côté peut au contraire le relever. Le même décalage géométrique ne suffit donc pas à déterminer le partage de couple sans connaître le frottement réel des deux filetages.

Les contraintes calculées aux racines et les réactions d'appui évoluent aussi avec la répartition. Ces valeurs restent des sorties du modèle de poutre et de ses conventions de force, pas des contraintes admissibles de matériau ni des charges certifiées de roulements.

## 7. Artefacts reproductibles

- Calcul V4 : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v4.py`
- JSON complet : `simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json`
- Synthèse des 48 groupes : `loadshare_bevel_load_case_summary_v4.csv`
- Enveloppe des poussées axiales : `loadshare_bevel_axial_sign_sweep_v4.csv`
- 384 orientations détaillées : `loadshare_bevel_orientation_scenarios_v4.csv`
- Tests : `tests/test_tr24x5_nu202_loadshare_bevel_loads_v4.py`

Recalcul :

```bash
python3 simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v4.py
```

Vérification ciblée :

```bash
python3 -m pytest -q tests/test_tr24x5_nu202_loadshare_bevel_loads_v4.py
```

## 8. Limites et décisions non prises

- Le partage provient d'un corps rigide à deux appuis ; les déformations du chariot, le contact réel pneu/plateforme et la répartition entre les quatre roues ne sont pas mesurés.
- Les coefficients de frottement des vis sont des hypothèses. Les rendements réels des écrous, paliers et engrenages ne sont pas caractérisés.
- Les cônes CAO n'ont pas de dents : ligne de contact, jeu, main de denture, phase et sens radiaux réels restent indéterminés. Les signes sont donc énumérés et non résolus par une géométrie d'engrènement complète.
- Les équations au diamètre moyen ne remplacent pas une vérification ISO 10300/AGMA, une étude de contact ni la vérification de flexion du pied de denture.
- Le modèle d'arbre est une poutre 1D. Il n'inclut pas une FEA 3D locale, la fatigue complète, les contraintes d'ajustement, les défauts de fabrication, les chocs de jeu ou la rigidité réelle du carter.
- Le critère de charge minimale NU202 ne remplace pas ISO 281, ISO 76, l'étude de lubrification, la température, la contamination ou la durée de vie.
- Aucune sélection de roulement, de matériau, de tolérance ou d'architecture de palier n'est faite ici. Aucune géométrie CAO n'a été modifiée. Aucun arbre ni roulement n'a été fabriqué ou essayé ; aucun véhicule n'a été soulevé.

**Conclusion :** le calcul signé V3 a été reconstruit et reproduit par une source V4 exécutable à partir des entrées disponibles. La V4 fournit une base traçable pour les prochaines études, mais reste une présélection analytique et n'autorise ni fabrication ni levage.
