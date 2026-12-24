<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — qualification des relevés géométriques v1

## Objectif et périmètre

Le registre `simulation/inputs/mechanical-design/tr24x5_v3_geometric_measurement_quality_input_template_v1.json` et son audit vérifient la complétude et la cohérence des relevés de coordonnées avant leur réutilisation dans les contrôles géométriques du banc TR24×5 V3.

Le lot contient un seul repère de coordonnées explicite et utilise exclusivement le millimètre (`mm`). Les coordonnées locales et portail-global doivent être traitées dans des lots distincts. Chaque mesure identifie le point, l'élément géométrique, l'opérateur, la date, une session de mesure, la méthode, l'instrument, la référence des conditions opératoires et les références de preuve.

## Registre des instruments

Chaque instrument doit posséder un identifiant, un type, un fabricant, un modèle, un numéro de série, une résolution positive et finie, la référence documentaire de cette résolution, une date d'étalonnage, une date de fin de validité et une référence de certificat. Les identifiants et numéros de série sont contrôlés contre les doublons.

Pour chaque mesure, l'audit vérifie que la date du relevé appartient à l'intervalle documenté `[calibration_date, calibration_valid_until]`, bornes incluses. Il signale les relevés antérieurs à l'étalonnage ou postérieurs à sa validité. Le statut indique uniquement que l'intervalle déclaré couvre la date du relevé ; il ne certifie pas l'étalonnage. L'audit ne vérifie ni l'authenticité du certificat, ni l'état physique de l'instrument, ni la compétence de l'opérateur.

## Données de mesure

Chaque observation doit comporter :

- un `measurement_id` unique, un `point_id` et un `feature_id` ;
- une date ISO `YYYY-MM-DD`, un opérateur, une méthode et un `instrument_id` enregistré ;
- un `measurement_session_id` qui identifie une session courte et stable, ainsi qu'une `operating_conditions_reference` qui pointe vers l'enregistrement des conditions et de la configuration de mesure ;
- trois coordonnées numériques finies `xyz_mm` ;
- éventuellement, une `estimated_uncertainty_mm` finie et non négative, son type (`uncertainty_type`), sa base (`uncertainty_basis`) et une référence documentaire dédiée ;
- pour une `EXPANDED_UNCERTAINTY` fournie, un facteur de couverture positif `uncertainty_coverage_factor` ; ce champ doit rester nul pour une `STANDARD_UNCERTAINTY` ;
- une référence de preuve propre à l'observation (`evidence_reference`).

Les enregistrements dont les métadonnées géométriques et références obligatoires sont présentes reçoivent le statut `MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED`. L'estimation d'incertitude par observation est facultative tant qu'aucun seuil maximal d'incertitude n'est déclaré ; les coordonnées répétées peuvent alors alimenter l'estimation de covariance de répétabilité décrite ci-dessous. Dès qu'une `estimated_uncertainty_mm` est fournie, son type, sa base et sa référence de preuve deviennent obligatoires. Lorsqu'un seuil maximal est déclaré, une estimation comparable doit être fournie pour chaque observation ; une mesure d'un type différent est bloquée au lieu d'être comparée numériquement. Les types acceptés sont `STANDARD_UNCERTAINTY` et `EXPANDED_UNCERTAINTY`. Les bases d'incertitude acceptées sont `CALIBRATION_CERTIFICATE`, `INSTRUMENT_SPECIFICATION`, `REPEATABILITY_STUDY` et `ENGINEERING_ESTIMATE`. Elles classent la provenance déclarée ; elles ne calculent pas l'incertitude et ne prouvent pas que l'estimation est correcte.

## Limites et répétabilité

Les seuils restent facultatifs. `maximum_estimated_uncertainty_mm` et `maximum_repeatability_range_mm` ne sont appliqués que lorsqu'ils sont renseignés avec leur référence de source. Le seuil d'incertitude exige aussi `maximum_estimated_uncertainty_type`. Aucune tolérance arbitraire n'est ajoutée par le script.

Une enveloppe de coordonnées `coordinate_bounds` peut également être fournie. Elle doit contenir les deux coins XYZ et une référence. Elle sert uniquement de filtre contre les coordonnées hors du domaine explicitement documenté ; aucune plage physique n'est déduite automatiquement.

Les observations sont d'abord regroupées par `(point_id, feature_id)`, puis réparties en groupes de conditions de répétabilité fixes. Un même groupe exige les mêmes date, `measurement_session_id`, opérateur, `instrument_id`, méthode et `operating_conditions_reference` ; le `site_name` est commun au lot. Pour chaque groupe possédant au moins deux observations complètes, la plage de répétabilité est la distance 3D maximale entre toutes les paires de coordonnées de ce groupe. La synthèse par point expose le nombre de groupes, le nombre de groupes évalués, la plage maximale observée dans un groupe et les résultats détaillés par groupe.

Le minimum `minimum_repetitions_per_point` doit être atteint dans un même groupe de conditions fixes, et non en additionnant des mesures issues de plusieurs opérateurs, instruments, méthodes, sessions ou conditions opératoires. Lorsque plusieurs mesures existent mais qu'aucun groupe ne contient assez de répétitions, le statut indique `NOT_COMPUTABLE_NO_REPEATED_CONDITIONS` et le lot reste bloqué si le minimum déclaré n'est pas atteint dans un groupe. Les mesures sous conditions différentes restent distinctes : cet audit ne calcule pas leur précision intermédiaire ni leur reproductibilité.

Pour les lots qui seront réutilisés dans l'enregistrement local/portail-global, un relevé unique par datum reste compatible sans déclaration d'estimateur. Dès qu'un datum contient plusieurs lectures, la métadonnée `survey_metadata.coordinate_estimator` doit être `ARITHMETIC_MEAN` et `coordinate_estimator_evidence_reference` doit citer la procédure approuvée qui définit cette moyenne comme coordonnée enregistrée. L'intégration géométrique vérifie que toutes les lectures du datum appartiennent à un seul groupe de répétabilité. Les groupes de sessions ou conditions différentes sont bloqués, jamais moyennés ensemble. Cette sélection de l'estimateur est vérifiée par l'audit de géométrie après l'audit de qualité.

La session et la référence des conditions sont des déclarations de traçabilité ; le script ne vérifie pas à lui seul que la session était réellement courte ou que les conditions physiques sont restées inchangées. Le contenu des journaux de conditions doit être examiné par un responsable métrologie. Cette règle de regroupement suit le principe de la condition de répétabilité du VIM, entrée 2.20 : https://jcgm.bipm.org/vim/en/2.20.html. La répétabilité observée reste descriptive et ne remplace pas une étude de système de mesure ni un budget d'incertitude.

## Covariance de répétabilité 3D

Pour chaque groupe dont les conditions de répétabilité sont fixes et qui contient au moins deux observations complètes, l'audit calcule désormais la covariance empirique des coordonnées XYZ. Pour les observations \(\mathbf{x}_i\), la moyenne arithmétique descriptive est :

\[
ar{\mathbf{x}} = rac{1}{n}\sum_{i=1}^{n}\mathbf{x}_i.
\]

La matrice de covariance d'échantillon, non biaisée, est estimée par :

\[
S = rac{1}{n-1}\sum_{i=1}^{n}(\mathbf{x}_i-ar{\mathbf{x}})(\mathbf{x}_i-ar{\mathbf{x}})^T.
\]

Les neuf termes de la matrice sont conservés en `mm²`, y compris les termes hors diagonale qui décrivent les covariations entre X, Y et Z. L'export fournit également la matrice de corrélation, les écarts-types d'échantillon par axe, les identifiants des observations utilisées et la moyenne arithmétique observée. Une corrélation n'est pas calculée pour un axe dont la variance observée est nulle. Le nombre de degrés de liberté (`n-1`) et une borne supérieure du rang (`min(3, n-1)`) sont exposés : avec moins de quatre observations, la covariance 3D ne peut pas être de rang 3, et quatre observations ne garantissent pas à elles seules un rang complet.

L'audit expose séparément :

- `repeatability_sample_covariance_mm2` : estimation de la dispersion d'une observation dans le groupe ;
- `arithmetic_mean_covariance_mm2 = S/n` : covariance théorique de la moyenne arithmétique si cette moyenne est effectivement l'estimateur de coordonnées retenu et si les répétitions peuvent être considérées comme indépendantes ;
- `repeatability_sample_standard_deviation_xyz_mm` : écarts-types observés des coordonnées individuelles ;
- `arithmetic_mean_standard_error_xyz_mm` : erreurs-types associées à la moyenne arithmétique dans les mêmes hypothèses.

Ces sorties sont des estimations descriptives tirées de l'échantillon, pas une incertitude-type métrologique certifiée. Le choix entre une observation unique et une moyenne doit correspondre à la procédure réelle de calcul des coordonnées. Une dérive temporelle, une autocorrélation, un repositionnement différent ou une dépendance entre lectures invalide l'application automatique de \(S/n\). Le nombre de répétitions et la stabilité statistique doivent être justifiés par la procédure de mesure ; le logiciel ne fixe pas de minimum universel supplémentaire.

Si une ou plusieurs diagonales de \(S\) sont nulles, les axes concernés sont listés dans `zero_observed_variance_axes` et `covariance_source_model_eligibility` prend la valeur `BLOCKED_ZERO_OBSERVED_VARIANCE_AXES`. Une absence de dispersion observée peut provenir de la résolution, de l'arrondi ou d'un échantillon trop faible : elle ne prouve jamais une incertitude nulle. Il faut obtenir davantage de données ou justifier une autre composante d'incertitude avant toute réutilisation.

Enfin, aucune distribution de probabilité n'est déduite de la covariance. En particulier, le résultat ne justifie pas à lui seul le choix `MULTIVARIATE_NORMAL` attendu par le modèle d'incertitude de l'enregistrement géométrique. Ce choix exige une évaluation distincte et une validation compétente.

## Protocole de collecte terrain et preuves

1. Avant le relevé, identifier chaque instrument par son type, fabricant, modèle, numéro de série, plage de mesure et résolution. Archiver le certificat d'étalonnage complet, sa période de validité, les résultats/uncertitudes qui y figurent, ainsi que la spécification fabricant applicable et sa référence documentaire. Ne recopier aucune précision ou exactitude de mémoire.
2. Définir le repère, l'origine, l'orientation des axes, les unités, les cibles et la méthode de prise de point. Archiver le plan de repérage, les références de datum et la configuration instrumentale. Les lots local et portail-global restent séparés.
3. Pour une étude de répétabilité, réacquérir réellement chaque point à chaque répétition et enregistrer chaque lecture brute séparément. Garder constants opérateur, instrument, méthode, session et conditions ; tout changement crée un nouveau groupe. Les doublons de fichiers ou les coordonnées déjà moyennées ne sont pas des répétitions indépendantes.
4. Consigner les conditions réellement observées : température et évolution temporelle, pression/humidité si la méthode y est sensible, vibrations, état du support, montage des cibles, station/orientation de l'instrument, réglages logiciels, corrections atmosphériques et tout changement de configuration. La référence des conditions doit pointer vers un journal consultable.
5. Conserver les exports natifs non modifiés, les photographies utiles, les carnets de terrain, les certificats, les procédures, les versions logicielles et les fichiers de correction. Chaque observation doit pointer vers sa preuve ; les calculs et transformations doivent rester reproductibles. Toute exclusion de mesure doit avoir une justification, un auteur, une date et une preuve, sans effacer la lecture originale.
6. Pour le budget d'incertitude, identifier ensuite les composantes communes et leurs effets sur plusieurs coordonnées : biais/échelle d'étalonnage, matérialisation du datum, stationnement et alignement partagés, correction thermique ou environnementale, paramètres de transformation et références communes. Une source commune ne devient pas indépendante simplement parce que ses justificatifs sont stockés séparément.

La répétabilité intragroupe ne quantifie donc ni les erreurs communes à toutes les répétitions, ni l'incertitude du datum, ni l'échelle, ni les corrections thermiques, ni l'incertitude de transformation. Ces composantes nécessitent leurs propres données, relations de covariance et preuves dans le modèle de sources structuré. L'audit ne convertit jamais automatiquement les résultats de répétabilité en bloc d'incertitude.

## Statuts produits

- `BLOCKED_INCOMPLETE_MEASUREMENT_DATA` : champs, instruments, références ou répétitions requis absents ; aucun résultat d'acceptation n'est produit.
- `INVALID_MEASUREMENT_DATA` : unité, schéma, date, coordonnées, identifiant, registre d'instruments ou calcul invalide.
- `FAILS_DECLARED_QUALITY_LIMITS` : les données sont analysables, mais au moins une limite explicitement sourcée est dépassée.
- `COMPLETE_RECORDS_REVIEW_REQUIRED_NO_ACCEPTANCE_LIMITS` : les références obligatoires des enregistrements sont présentes, mais aucun seuil numérique de qualité n'est déclaré.
- `MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED` : les seuils fournis sont respectés ; une revue compétente reste nécessaire.

Même le dernier statut n'est ni une certification métrologique, ni une acceptation géométrique, ni une validation structurelle, ni une autorisation de fabrication ou de chargement. `metrology_certification` et `engineering_release_authorized` restent toujours à `false`.

## Extension aux acquisitions appariées entre repères

Le protocole terrain de covariance croisée local/portail-global est décrit séparément dans `docs/mechanical/tr24x5-v3-paired-cross-frame-field-protocol-v1.md`. Il complète ce document pour l'appariement de cycles complets et la preuve d'indépendance entre cycles. Les lots de coordonnées doivent toujours rester séparés par repère et conserver leurs observations natives ; ne pas fusionner les mesures dans un lot commun ni reconstruire les paires à partir de l'ordre des lignes ou des horodatages.

## Exécution et sorties

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_geometric_measurement_quality_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_geometric_measurement_quality.py
```

Le script produit :

- `simulation/results/tr24x5_v3_geometric_measurement_quality_v1/tr24x5_v3_geometric_measurement_quality_audit_v1.json` : synthèse du lot, états instrumentaux, résultats par observation, répétabilité par groupes de conditions, synthèse par point et limites ;
- `simulation/results/tr24x5_v3_geometric_measurement_quality_v1/tr24x5_v3_geometric_measurement_quality_records_v1.csv` : export tabulaire des observations, coordonnées, session, conditions opératoires, calibration, incertitude et éventuels échecs de limites ;
- `simulation/results/tr24x5_v3_geometric_measurement_quality_v1/tr24x5_v3_geometric_measurement_quality_repeatability_groups_v1.csv` : export des groupes de répétabilité, identifiants des lectures, covariance XYZ, covariance de la moyenne sous hypothèses, écarts-types et corrélations.

Le formulaire fourni est volontairement vierge. Il ne contient aucune mesure, aucun instrument et aucun seuil physique supposé.
