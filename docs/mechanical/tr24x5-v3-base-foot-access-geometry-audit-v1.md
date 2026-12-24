<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — audit géométrique des enveloppes d’accès

**Statut initial :** `BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY`  
**Périmètre :** présélection géométrique des 21 contrôles d’accès sur les trois architectures de pied de base A/B/C.

## Objectif

Compléter la grille qualitative de montage et d’inspection par une première vérification spatiale reproductible. Pour chaque critère, le relevé peut fournir :

- une enveloppe d’accès (outil, torche, contre-clé, opérateur, sonde, volume de préparation ou pièce à déposer) ;
- une enveloppe d’obstacle ;
- la base d’autorité géométrique et la référence de chaque enveloppe ;
- le dégagement minimal exigé et sa source ;
- les preuves, la date et le réviseur.

Les enveloppes sont des boîtes AABB (axis-aligned bounding boxes) décrites dans leur repère source propre, en millimètres. L’audit les normalise ensuite dans le repère cible `V3_PORTAL_GLOBAL` avant toute comparaison. Le repère source doit être déclaré séparément pour l’enveloppe d’accès et l’obstacle.

## Calcul effectué

Pour chaque axe, l’audit calcule le jeu positif entre deux boîtes. La séparation minimale est ensuite :

`d_AABB = sqrt(gap_x² + gap_y² + gap_z²)`

Le résultat est une présélection conservatrice à condition que chaque boîte englobe réellement son objet ou son volume balayé et que les deux boîtes soient correctement exprimées dans le repère cible. Une boîte déjà globale utilise `coordinate_frame: V3_PORTAL_GLOBAL` et laisse la matrice à `null`. Une boîte issue d’un repère CAO local fournit une matrice homogène 4×4 `transform_to_v3_portal_global`, sa référence et son autorité de transformation. Un déplacement d’outil ou une dépose doit être renseigné par son enveloppe balayée complète, et non par une seule position.

Avant d’appliquer la matrice à l’enveloppe, l’audit exige deux lots de mesures distincts référencés dans `registration_measurement_batch_inputs` : un lot dans le repère local de la région et un lot dans `V3_PORTAL_GLOBAL`. Les deux lots sont passés dans le contrôle qualité partagé `audit_tr24x5_v3_geometric_measurement_quality_v1.py`. Ils doivent obtenir `MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED`, utiliser les millimètres et déclarer une limite d’incertitude sourcée et son type. Les relevés complets sans limite qualité explicite, les lots incomplets ou ceux qui dépassent une limite sont bloqués.

Les observations sont appariées par le couple exact `(point_id, feature_id)` : les deux fichiers doivent représenter les mêmes datums physiques. Il faut au moins quatre paires communes, des identifiants de points uniques et des points non colinéaires dans les deux repères. Chaque lot d’entrée doit être homogène en interne : toutes les mesures utilisées doivent partager la même date, le même `measurement_session_id`, le même opérateur, le même instrument, la même méthode et la même `operating_conditions_reference`. Les lots local et global peuvent provenir de sessions et conditions différentes l’un de l’autre ; l’homogénéité est exigée séparément dans chaque repère. Une signature de conditions mixte dans l’un des deux lots bloque le recalage. Le recalage accepte actuellement une seule observation qualifiée par datum et par repère. Plusieurs mesures d’un même datum sont bloquées au lieu d’être moyennées ou sélectionnées silencieusement. Les lots local et global doivent aussi utiliser le même type d’incertitude ; pour une incertitude élargie, le facteur de couverture doit rester homogène. Les références de preuve, les identifiants de mesure et les incertitudes locales et globales restent conservés séparément pour chaque résidu. Les valeurs scalaires des lots servent au contrôle qualité, mais elles ne sont pas combinées artificiellement pour obtenir une incertitude du recalage. Le modèle de propagation exige une matrice de covariance conjointe, fournie et justifiée par l’autorité métrologique.

### Propagation Monte-Carlo de l’incertitude du recalage

Chaque région non globale doit fournir `registration_residual_uncertainty_evaluation` avec une distribution `MULTIVARIATE_NORMAL`, un `model_reference`, une `covariance_evidence_reference` et une `review_authority`. Le vecteur de paramètres aléatoires est ordonné strictement comme suit : coordonnées XYZ locales de chaque point dans l’ordre des `point_id`, coordonnées XYZ globales de chaque point dans le même ordre, trois composantes du vecteur de rotation exprimées dans le repère global (rad), puis trois composantes de translation globale (mm). `covariance_parameter_order` doit reproduire exactement cet ordre. `perturbation_mean_vector` contient les espérances des erreurs/perturbations dans ce même ordre et selon la convention de signe du modèle (ce n’est pas une instruction de correction à appliquer aux relevés) ; il doit être explicitement rempli, y compris par des zéros lorsqu’aucun biais résiduel n’est déclaré. `joint_covariance_matrix` contient toutes les variances et covariances croisées, y compris les dépendances entre les deux lots et entre les points et les six paramètres de transformation. Les unités de ses termes sont les produits des unités indiquées par leurs deux paramètres (par exemple mm², rad² ou mm·rad).

Pour un point local estimé `x_i`, un point global estimé `y_i`, la rotation nominale `R` et la translation nominale `t`, le modèle échantillonné est :

`r_i = Q(δω) · (R · (x_i + δx_i) + t) + δt − (y_i + δy_i)`

`Q(δω)` est la rotation perturbatrice obtenue par exponentielle de Rodrigues à partir du vecteur `δω` exprimé dans le repère global ; elle agit autour de l’origine du repère portail. `δt` est une perturbation additive de translation dans ce même repère, appliquée après la perturbation de rotation. Les composantes `δx_i`, `δy_i`, `δω` et `δt` sont tirées ensemble de la distribution normale multivariée dont la moyenne est `perturbation_mean_vector` et la covariance est `joint_covariance_matrix`. La matrice doit être symétrique, positive semi-définie et de variance totale non nulle. L’audit refuse un ordre de paramètres différent, une matrice non PSD, des valeurs non finies ou une configuration incomplète.

Pour chaque tirage, le script calcule le pire résidu `M = max_i ||r_i||₂`. Il propage donc le modèle non linéaire et produit directement la distribution conjointe du maximum sur tous les points, plutôt que des bornes marginales par point. `coverage_probability` est le quantile demandé de cette distribution ; `quantile_confidence_level` est le niveau de confiance associé à l’estimation de ce quantile à partir d’un nombre fini de simulations. Le script utilise l’ordre statistique supérieur fondé sur la loi binomiale exacte, puis compare la borne supérieure de couverture conjointe à `registration_tolerance_mm`. Il faut déclarer `sample_count` (10 000 minimum, 1 000 000 maximum), `random_seed`, ces deux probabilités, les références du modèle et la source de la règle `JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE`. La graine assure la reproductibilité ; le nombre minimal de tirages est une règle logicielle, pas une exigence normative.

L’hypothèse normale multivariée est explicite et n’est pas adaptée automatiquement à tout budget d’incertitude. Les corrections, distributions marginales et corrélations doivent être choisies et documentées par un spécialiste de la mesure ; les corrélations inconnues ne doivent pas être remplacées par zéro sans justification. Le résultat `EVALUATED_REVIEW_REQUIRED` signifie que le modèle fourni a passé les contrôles logiciels et que le calcul a été exécuté ; il ne certifie ni la qualité physique de la matrice de covariance ni l’adéquation du modèle au mesurage réel.

Les points ne sont pas saisis manuellement dans `registration_point_pairs` : le script construit cette liste à partir des deux lots après leur audit. Les chemins `local_batch_input_reference` et `portal_global_batch_input_reference` sont relatifs à la racine du dépôt et ne peuvent pas sortir du dépôt. Les résidus sont calculés en millimètres ; un écart maximal observé supérieur à la tolérance bloque la transformation et donc le calcul de dégagement. Même lorsque ce résidu nominal est dans la tolérance, la borne supérieure de couverture conjointe de `M = max_i ||r_i||₂` doit aussi rester inférieure ou égale à la tolérance. Une évaluation absente, incomplète ou dépassant la tolérance bloque la transformation. Trois points non colinéaires suffisent à définir l’orientation théorique, mais un quatrième point est imposé pour ajouter une vérification redondante. Les huit sommets de chaque boîte locale sont ensuite transformés, puis les bornes min/max globales englobantes sont recalculées. La convention de matrice est row-major, vecteurs colonnes, avec `p_global = R × p_local + t`, translation en millimètres. Les échelles, cisaillements, réflexions et transformations projectives sont rejetés. Les relations sont distinguées : recouvrement volumique, contact/jeu nul et séparation. Un recouvrement ou un contact ne peut pas être déclaré PASS, même lorsque le seuil entré est nul. Une séparation sans exigence documentée donne seulement `GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD`.

## Conditions d’un résultat géométrique PASS

Le calcul ne peut produire `AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE` que lorsque :

1. les deux enveloppes ont des bornes min/max valides et une autorité `MEASURED_ON_HARDWARE`, `RELEASED_CAD` ou `AS_BUILT_VERIFIED` ;
2. chaque enveloppe possède une référence de source et un repère source explicite ;
3. pour chaque repère non global, la matrice 4×4 est un mouvement rigide droitier (rotation orthonormale de déterminant +1 et translation), avec une référence et une autorité de transformation vérifiées ;
4. les deux lots locaux/global satisfont le contrôle qualité partagé, possèdent le même ensemble d’au moins quatre couples `(point_id, feature_id)` et gardent une référence de preuve propre à chaque observation ; au moins trois points doivent être non colinéaires dans chacun des deux repères ;
5. la tolérance de recalage est positive, documentée et référencée ; l’autorité des points de recalage et la preuve de mesure sont renseignées ;
6. les incertitudes des deux lots utilisent un type homogène et comparable ; le modèle Monte-Carlo à covariance conjointe est complet, sourcé, PSD et revu ; le résidu maximal observé et sa borne supérieure de couverture conjointe doivent tous deux rester inférieurs ou égaux à la tolérance ; le résidu RMS est conservé comme indicateur complémentaire ;
7. le réviseur, la date ISO et les références de preuve sont renseignés ;
8. le seuil de dégagement est numérique, non négatif et référencé ;
9. les boîtes transformées sont séparées et leur distance minimale est au moins égale au seuil.

Une déclaration `NOT_APPLICABLE` doit avoir une justification, un réviseur, une date et une preuve. Les champs non applicables ne requièrent pas de géométrie.

Les états spécifiques du recalage sont interprétés ainsi : `BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION` signifie que le modèle ou ses paramètres sont absents ou incomplets ; `INVALID_REGISTRATION_UNCERTAINTY_EVALUATION` signale une incohérence de configuration, une covariance invalide ou un échec de calcul ; `REGISTRATION_RESIDUAL_UNCERTAINTY_EXCEEDS_TOLERANCE` indique que la borne de couverture du pire résidu dépasse la tolérance ; `REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE` indique seulement que le résidu nominal et la borne conjointe calculée respectent la tolérance, sous réserve de la revue indépendante du modèle et de ses preuves.

## Limites

Cette opération est un contrôle AABB large, pas une détection exacte de collision entre solides CAO, un contrôle de visibilité, une validation de couverture CND ou une étude d’ergonomie. Les normes euclidiennes sont calculées avec des opérations résistantes aux dépassements numériques ; si une transformation produit une coordonnée non finie ou si un résidu devient non fini, le contrôle est rejeté au lieu d’émettre un résultat géométrique trompeur. La conversion suppose que les points correspondants proviennent bien des mêmes datums physiques et d’une mesure indépendante. Le contrôle qualité vérifie la complétude des champs, les dates de validité déclarées des étalonnages, les coordonnées, les incertitudes fournies et les limites explicitement sourcées ; il ne vérifie pas l’authenticité des certificats, l’état réel des instruments, l’identification physique des datums ou l’exactitude du relevé. Le statut `MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED` ne constitue pas une certification métrologique. Les boîtes peuvent se recouvrir alors que les solides réels ne se touchent pas ; c’est un faux positif conservateur possible. La règle de décision avec borne supérieure de couverture est une acceptation avec bande de garde ; le niveau de couverture et la règle associée doivent être définis par une autorité métrologique pour le risque de fausse acceptation visé, et ne sont pas universels. Le modèle actuellement calculé suppose une loi normale multivariée et la paramétrisation perturbatrice décrite ci-dessus ; d’autres distributions nécessiteraient une extension explicite. Le script vérifie l’arithmétique et la cohérence de la covariance, mais ne certifie pas l’origine physique de ses composantes ni leur adéquation au processus réel. Une marge AABB suffisante n’est exploitable que si les enveloppes sont de vrais volumes englobants.

Même une vérification AABB positive ne prouve ni soudabilité, ni inspectabilité réelle, ni résistance structurelle, ni aptitude à la fabrication ou au levage. La sélection d’une architecture et la FEA restent interdites par cet audit.

## Références métrologiques

- JCGM 100:2008 (GUM), notamment §5.2.1–5.2.4 pour les grandeurs d’entrée corrélées et les termes de covariance : [version officielle BIPM](https://doi.org/10.59161/JCGM100-2008E). L’amendement 1:2026 porte sur la non-linéarité des modèles de mesure : [référence officielle](https://doi.org/10.59161/PPDI3267).
- JCGM 101:2008, propagation des distributions par méthode Monte-Carlo : [version officielle BIPM](https://doi.org/10.59161/JCGM101-2008). Le calcul emploie cette méthode car le résidu euclidien et la perturbation de rotation rendent le modèle non linéaire.
- JCGM GUM-1:2023, introduction à la propagation via un modèle de mesure et aux méthodes de propagation : [référence officielle](https://doi.org/10.59161/JCGMGUM-1-2023).
- JCGM 106:2012, notamment §8.3.2 pour l’acceptation avec bande de garde et le choix de la règle en fonction du risque : [référence officielle BIPM](https://doi.org/10.59161/JCGM106-2012).

Ces références cadrent le modèle et la règle ; elles ne valident pas automatiquement l’évaluation externe fournie dans le formulaire.

## Fichiers

- Entrée vierge : `simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_geometry_input_template_v1.json`
- Script : `simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py`
- Sortie JSON : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.json`
- Export CSV : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.csv`
- Audit qualité partagé : `simulation/experiments/mechanical-design/audit_tr24x5_v3_geometric_measurement_quality_v1.py`
- Formulaire de lots : `simulation/inputs/mechanical-design/tr24x5_v3_geometric_measurement_quality_input_template_v1.json`
- Fixtures synthétiques de tests uniquement (ne pas réutiliser comme mesures réelles) : `tests/fixtures/tr24x5_v3_registration_measurements/`
- Tests : `tests/test_tr24x5_v3_base_foot_access_geometry_template.py` et `tests/test_tr24x5_v3_base_foot_access_geometry_audit.py`

Le JSON conserve les identifiants des points et des deux mesures sources, leurs références de preuve (locale et globale), leurs incertitudes/type/facteur de couverture et les limites d’incertitude sourcées des lots, chaque résidu nominal, le résidu maximal, le résidu RMS, la tolérance, la référence du modèle de covariance, la distribution, la probabilité de couverture, le nombre de tirages, la graine, le niveau de confiance du quantile, l’ordre statistique retenu, la dimension de la covariance et la borne supérieure de couverture du maximum des résidus. La matrice et le vecteur moyen complets restent dans l’entrée référencée ; le CSV expose le résultat numérique et les éléments de traçabilité utiles à la revue. Une référence globale de recalage ne remplace pas les références de preuve individuelles des points.

## Baseline et régénération

Le modèle initial contient 3 architectures et 21 vérifications. Les 21 lignes restent bloquées parce qu’aucune enveloppe d’outil réelle, obstacle validé, mesure de dégagement ou exigence documentée n’a été fournie. Ce statut est attendu et ne doit pas être remplacé par des dimensions supposées.

Installer les dépendances de propagation Monte-Carlo avec `python3 -m pip install -e ".[metrology]"`.

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_access_geometry_template.py tests/test_tr24x5_v3_base_foot_access_geometry_audit.py
```

## Catalogue de départ des obstacles proxy

Un catalogue distinct des 7 membres du bâti proxy et des 2 enveloppes proxy de pieds est disponible dans `docs/mechanical/tr24x5-v3-base-foot-proxy-obstacle-catalogue-v1.md`. Ses 9 enregistrements sont uniquement des enveloppes schématiques provenant du manifeste V3 ; l’audit refuse explicitement de les traiter comme une géométrie physique vérifiée.
