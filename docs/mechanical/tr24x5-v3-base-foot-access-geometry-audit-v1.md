<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — audit géométrique des enveloppes d’accès

**Statut initial :** `BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY`  
**Périmètre :** présélection géométrique des 21 contrôles d’accès sur les trois architectures de pied de base A/B/C.

## Observations répétées et estimateur de coordonnée

L'enregistrement accepte toujours un relevé unique par datum, sans déclarer un estimateur. Lorsqu'un point possède plusieurs observations, le lot doit déclarer `survey_metadata.coordinate_estimator = ARITHMETIC_MEAN` et fournir `coordinate_estimator_evidence_reference`, qui doit pointer vers une procédure approuvée définissant la moyenne arithmétique comme coordonnée enregistrée. Le choix de l'estimateur n'est donc jamais déduit du seul nombre de lignes.

Pour chaque clé `(point_id, feature_id)`, les observations répétées doivent appartenir à un seul groupe de répétabilité audité : même date, session, opérateur, instrument, méthode et référence de conditions opératoires. Si plusieurs groupes existent, l'audit bloque le point ; les lectures de sessions ou conditions différentes ne sont pas moyennées. La coordonnée utilisée pour le calcul des résidus est la moyenne XYZ calculée par l'audit de qualité, et toutes les `measurement_id` restent conservées dans les résultats.

L'audit transporte pour chaque datum et chaque repère `repeatability_sample_covariance_mm2` (S), `arithmetic_mean_covariance_mm2` (S/n), la matrice de corrélation, l'éligibilité du candidat et la référence de preuve. L'utilisation de S/n correspond au fait que la coordonnée enregistrée est la moyenne arithmétique et suppose des lectures indépendantes dans le groupe. Un axe à variance observée nulle conserve son statut bloquant pour la construction d'une source 3D complète.

Ces matrices restent des **candidates locales de répétabilité**. Elles ne sont pas ajoutées automatiquement au modèle Monte Carlo : les groupes par point ne fournissent pas à eux seuls les covariances entre points, ni les covariances communes entre les relevés local et portail-global (instrument, stationnement, datum, corrections partagées). Le rapport expose `registration_repeatability_covariance_source_model_status = CANDIDATES_AVAILABLE_NOT_PROMOTED_REQUIRES_CROSS_DATUM_AND_CROSS_FRAME_COVARIANCE_REVIEW` quand de tels candidats sont disponibles. Avant leur promotion, il faut établir la covariance conjointe ou justifier et documenter les indépendances, traiter les effets communs dans un même bloc, choisir la distribution avec preuves et obtenir une revue métrologique.

## Normalisation des preuves numériques d’incertitude

Le module `tr24x5_v3_uncertainty_evidence_normalizer_v1.py` transforme les valeurs réellement publiées dans un certificat, une spécification ou un relevé en candidats d’incertitude-type et les réconcilie avec chaque paramètre du modèle source. Chaque paramètre source doit avoir exactement un enregistrement comportant son unité, le type de preuve, la référence documentaire, le localisateur (page/table/ligne), la date et l’évaluateur. Le lot est lié au modèle exact par `source_model_sha256`.

Trois cas seulement sont normalisés :

- `STANDARD_UNCERTAINTY` : valeur conservée telle quelle ;
- `EXPANDED_UNCERTAINTY` : valeur élargie `U` divisée par le facteur de couverture `k` déclaré par la source, soit `u = U/k` ;
- `MAXIMUM_ERROR_BOUND` : demi-largeur symétrique documentée `±a`, convertie en `u = a/√3` pour une loi rectangulaire ou `u = a/√6` pour une loi triangulaire. La forme de distribution et sa justification doivent être explicitement référencées.

Aucun `k` n’est déduit, aucune distribution n’est choisie à partir d’une simple précision constructeur, aucune tolérance totale n’est confondue avec une demi-largeur et aucune résolution instrumentale n’est automatiquement convertie. Les limites asymétriques, les MPE sans modèle probabiliste justifié et la quantification sans modèle documenté restent à traiter séparément. Pour chaque bloc `INDEPENDENT_SOURCE_PARAMETERS`, la valeur normalisée doit être égale à `source_standard_uncertainties[j]`. Pour `FULL_COVARIANCE_MATRIX`, elle doit correspondre à `√C[j,j]` ; les covariances hors diagonale restent justifiées séparément et ne sont jamais inférées des marges. Le normaliseur ne modifie pas les sensibilités, les moyennes ni les corrélations.

Chaque sortie reste `NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED`, et non une approbation métrologique. Un écart de valeur, d’unité, d’identifiant, de source ou d’empreinte bloque le recalage. Le formulaire vierge est `simulation/inputs/mechanical-design/tr24x5_v3_uncertainty_evidence_batch_input_template_v1.json` ; la preuve numérique doit être attachée à `registration_residual_uncertainty_evaluation.uncertainty_evidence_batch` pour chaque recalage local.

## Registre des effets systématiques communs

Un modèle de covariance local peut être mathématiquement cohérent tout en omettant une cause systématique commune. Chaque recalage non global doit donc maintenant contenir `registration_residual_uncertainty_evaluation.systematic_source_register`, audité par `tr24x5_v3_systematic_source_register_audit_v1.py`. Le registre doit dépister six familles : étalonnage instrument, échelle instrumentale, réalisation du datum, repositionnement/montage, effets thermiques/environnementaux et autres effets systématiques. Chaque famille est soit `MODELLED` avec au moins un effet relié à un bloc de covariance, soit `ASSESSED_NO_MATERIAL_CONTRIBUTION` avec justification, preuve et réviseur. `NOT_ASSESSED` bloque le recalage ; l'absence de ligne n'est jamais assimilée à une contribution nulle.

Chaque entrée `systematic_effects` décrit un effet physique avec `effect_id`, `physical_source_id`, `source_block_id`, sa catégorie, sa portée, les datums et repères affectés, ses références de preuve, le modèle d'influence et le statut des corrections. Les champs spécifiques exigés dépendent de la famille : certificat et instrument pour l'étalonnage ; base et définition du facteur d'échelle ; définition et méthode de matérialisation du datum ; protocole de repositionnement ; observation de température, modèle thermique et matériau ; ou détail et justification pour les autres effets. Les sensibilités numériques et covariances restent dans le bloc source existant ; ce registre ne calcule aucune valeur physique.

La portée indique `DATUM_SPECIFIC`, `MULTI_DATUM`, `CROSS_FRAME` ou `NETWORK_WIDE`. L'audit vérifie que le bloc source référencé possède effectivement des effets non nuls vers les datums et repères annoncés. Un même `physical_source_id` ne peut pas être éclaté dans plusieurs blocs déclarés indépendants : les effets corrélés ou partageant une cause doivent être regroupés dans un bloc conjoint. Enfin, chaque bloc du modèle d'incertitude doit être référencé par le registre ou explicitement listé dans `source_blocks_outside_systematic_scope` avec justification, preuve et réviseur. Cette exclusion concerne le classement des sources, pas leur négligence ni leur mise à zéro.

Le registre contient `source_model_sha256`, empreinte SHA-256 canonique de l'objet `uncertainty_source_model`. Toute modification de moyenne, covariance, identifiant, sensibilité ou référence invalide le lien et impose une nouvelle revue. Le statut `SYSTEMATIC_SOURCE_REGISTER_REVIEW_REQUIRED` signifie uniquement que le contrôle de traçabilité a réussi ; il ne vaut pas approbation métrologique. Le formulaire vierge est `simulation/inputs/mechanical-design/tr24x5_v3_systematic_source_register_input_template_v1.json`. Aucun effet, coefficient ni niveau d'incertitude n'est présumé dans ce formulaire.

## Covariance empirique conjointe entre datums

Le module `tr24x5_v3_joint_datum_repeatability_v1.py` fournit une voie de collecte distincte pour estimer les corrélations empiriques entre datums. Contrairement aux covariances locales par point, il prend des **campagnes complètes répétées** : chaque ronde doit réobserver exactement le même réseau de datums, une fois chacun, dans un ordre XYZ canonique. Une ronde incomplète, un doublon, un identifiant cible répété ou des conditions différentes entre rondes bloquent la matrice entière.

Les rondes doivent partager date, session, opérateur, instrument, méthode, référence des conditions et repère. La référence `round_independence_evidence_reference` doit expliquer pourquoi chaque ronde constitue une réacquisition indépendante du réseau ; une simple relecture d'une cible sans réinitialisation/reprise du montage n'est pas automatiquement indépendante. Le module calcule la moyenne et la covariance empirique non biaisée de dimension `3 × nombre_de_datums`, la matrice de corrélation, les degrés de liberté et le rang observé. Le rang maximal est `min(nombre_de_rondes - 1, dimension)` : deux ou trois rondes ne peuvent donc pas identifier une covariance complète d'un grand réseau.

Le résultat est strictement `CANDIDATE_REQUIRES_METROLOGIST_REVIEW`, jamais une source d'incertitude approuvée. Un axe à variance observée nulle bloque sa promotion. La covariance empirique ne sépare pas les effets systématiques (étalonnage, datum, échelle, thermique, alignement), ne démontre pas la normalité et ne justifie pas à elle seule l'indépendance des rondes. Le formulaire vierge est `simulation/inputs/mechanical-design/tr24x5_v3_joint_datum_repeatability_input_template_v1.json` ; le module et ses tests sont `simulation/experiments/mechanical-design/tr24x5_v3_joint_datum_repeatability_v1.py` et `tests/test_tr24x5_v3_joint_datum_repeatability.py`.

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

Les observations sont appariées par le couple exact `(point_id, feature_id)` : les deux fichiers doivent représenter les mêmes datums physiques. Il faut au moins quatre paires communes, des identifiants de points uniques et des points non colinéaires dans les deux repères. Chaque lot d’entrée doit être homogène en interne : toutes les mesures utilisées doivent partager la même date, le même `measurement_session_id`, le même opérateur, le même instrument, la même méthode et la même `operating_conditions_reference`. Les lots local et global peuvent provenir de sessions et conditions différentes l’un de l’autre ; l’homogénéité est exigée séparément dans chaque repère. Une signature de conditions mixte dans l’un des deux lots bloque le recalage. Le recalage accepte actuellement une seule observation qualifiée par datum et par repère. Plusieurs mesures d’un même datum sont bloquées au lieu d’être moyennées ou sélectionnées silencieusement. Les lots local et global doivent aussi utiliser le même type d’incertitude ; pour une incertitude élargie, le facteur de couverture doit rester homogène. Les références de preuve, les identifiants de mesure et les incertitudes locales et globales restent conservés séparément pour chaque résidu. Les valeurs scalaires des lots servent au contrôle qualité, mais elles ne sont pas combinées artificiellement pour obtenir une incertitude du recalage. Le budget du recalage est construit à partir de sources d’incertitude structurées, de leurs covariances propres et de leurs sensibilités.

### Construction du modèle d’incertitude et propagation Monte-Carlo

Chaque région non globale doit fournir `registration_residual_uncertainty_evaluation` avec `evaluation_method: MONTE_CARLO`, `distribution: MULTIVARIATE_NORMAL`, les paramètres de couverture et un `uncertainty_source_model` de schéma `tr24x5_v3_registration_uncertainty_source_model_v1`. Le modèle source contient une référence globale, une autorité de revue, une déclaration `between_block_relationship: INDEPENDENT_SOURCE_BLOCKS` et une preuve justifiant l’indépendance des blocs. Chaque bloc représente une source aléatoire identifiée (`source_id`, `source_type`) et déclare lui aussi `distribution: MULTIVARIATE_NORMAL`. Il fournit sa référence, la preuve des incertitudes/covariances, une référence justifiant l’indépendance entre blocs (`independence_basis_reference`), des `source_parameter_ids` uniques, leurs `source_parameter_units`, leur `source_mean_vector` et une liste d’`effects`. Pour les paramètres mutuellement indépendants, `within_block_relationship: INDEPENDENT_SOURCE_PARAMETERS` permet de renseigner simplement `source_standard_uncertainties` (incertitudes-types strictement positives, non élargies) et `within_block_independence_evidence_reference` ; le constructeur forme alors la matrice diagonale. Dans les deux représentations, chaque paramètre source doit avoir une variance strictement positive ; les paramètres cibles considérés exacts sont déclarés séparément dans `zero_uncertainty_target_parameters` avec justification et preuve. Pour des paramètres corrélés, choisir `FULL_COVARIANCE_MATRIX` et fournir `source_covariance_matrix`. Les deux représentations sont exclusives dans un même bloc. La référence globale `between_block_independence_evidence_reference` justifie l’indépendance entre blocs ; chaque bloc porte en plus sa propre `independence_basis_reference`.

Une source peut représenter, par exemple, le bruit de coordonnées d’un instrument, une erreur d’échelle commune à plusieurs points, une référence de datum partagée, une erreur environnementale, une correction de température ou l’estimation des paramètres de transformation. Ces exemples sont des catégories possibles, pas des valeurs ou incertitudes présumées pour le banc. Les variables d’une même source peuvent être corrélées : leur covariance complète est portée par `source_covariance_matrix`. Le raccourci diagonal n’est valide que si l’indépendance des paramètres de ce bloc est documentée. Les sources de plusieurs blocs sont, elles, supposées indépendantes uniquement lorsque cette hypothèse est documentée. Si deux sources sont corrélées ou partagent une cause commune, elles doivent être modélisées dans le même bloc joint ; le constructeur ne met jamais en place de covariances croisées entre blocs par défaut.

Chaque effet relie une variable source à un paramètre cible au moyen de `target_parameter`, `sensitivity_coefficients` et `sensitivity_coefficient_units`. Les coefficients sont les sensibilités linéaires du paramètre cible aux variables sources ; leur unité doit correspondre à `unité_cible/unité_source` (par exemple `mm/mm`, `mm/rad`, `rad/rad`). Les paramètres cibles sont générés par l’audit dans un ordre canonique : XYZ local de chaque point, XYZ portal-global de chaque point, rotation globale XYZ (rad), puis translation globale XYZ (mm). Chaque cible doit être couverte par au moins un effet non nul. Un effet composé uniquement de coefficients nuls est rejeté : une cible considérée sans incertitude doit au contraire apparaître explicitement dans `zero_uncertainty_target_parameters` avec sa justification, une preuve et une autorité de revue ; l’absence d’effet ne signifie jamais implicitement une incertitude nulle.

Pour le bloc `b`, le vecteur source `z_b` a une moyenne `mu_b`, une covariance `C_b` et une matrice de sensibilités clairsemée `A_b` construite à partir des effets. Le constructeur calcule automatiquement le vecteur moyen et la covariance des paramètres cibles :

`mu_q = sum_b A_b * mu_b`

`Sigma_q = sum_b A_b * C_b * A_b.T`

Ce calcul de covariance est la propagation linéaire des sources vers les paramètres d’entrée ; la propagation ultérieure de ces paramètres vers le résidu non linéaire est réalisée par Monte-Carlo. Les unités de covariance proviennent des unités des paramètres sources ; les produits d’unités des coefficients de sensibilité sont vérifiés. Chaque covariance de bloc doit être symétrique, positive semi-définie et de variance totale non nulle. Les paramètres source ou cibles manquants, identifiants dupliqués, unités de sensibilité incohérentes, matrices invalides, cibles non couvertes ou déclarations d’indépendance absentes bloquent le calcul.

Pour un point local estimé `x_i`, un point global estimé `y_i`, la rotation nominale `R` et la translation nominale `t`, le modèle échantillonné est :

`r_i = Q(δω) · (R · (x_i + δx_i) + t) + δt − (y_i + δy_i)`

`Q(δω)` est la rotation perturbatrice obtenue par exponentielle de Rodrigues à partir du vecteur `δω` exprimé dans le repère global ; elle agit autour de l’origine du repère portail. `δt` est une perturbation additive de translation dans ce même repère, appliquée après la perturbation de rotation. Le constructeur calcule `mu_q` et `Sigma_q` à partir des moyennes, covariances et sensibilités des sources ; les vecteurs d’entrée du Monte-Carlo sont ensuite tirés ensemble de la distribution normale multivariée `N(mu_q, Sigma_q)`. Les corrections moyennes déclarées dans les blocs suivent la convention de signe du modèle ; elles ne constituent pas une consigne de correction à appliquer aux relevés. L’audit refuse un ordre ou une cible inconnue, une covariance de bloc non PSD, des unités de sensibilité incohérentes, des valeurs non finies ou une configuration incomplète.

Pour chaque tirage, le script calcule le pire résidu `M = max_i ||r_i||₂`. Il propage donc le modèle non linéaire et produit directement la distribution conjointe du maximum sur tous les points, plutôt que des bornes marginales par point. `coverage_probability` est le quantile demandé de cette distribution ; `quantile_confidence_level` est le niveau de confiance associé à l’estimation de ce quantile à partir d’un nombre fini de simulations. Le script utilise l’ordre statistique supérieur fondé sur la loi binomiale exacte, puis compare la borne supérieure de couverture conjointe à `registration_tolerance_mm`. Il faut déclarer `sample_count` (10 000 minimum, 1 000 000 maximum), `random_seed`, ces deux probabilités, les références du modèle et la source de la règle `JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE`. La graine assure la reproductibilité ; le nombre minimal de tirages est une règle logicielle, pas une exigence normative.

L’hypothèse normale multivariée et l’indépendance entre blocs sont explicites et ne conviennent pas automatiquement à tout budget d’incertitude. Les corrections moyennes, distributions marginales, sensibilités, covariances intra-bloc et justifications d’indépendance doivent être établies par un spécialiste de la mesure ; les corrélations inconnues ne doivent pas être remplacées par zéro sans justification. Le constructeur assemble la covariance cible, mais ne déduit pas les paramètres de source à partir des seules incertitudes scalaires des lots. Le résultat `EVALUATED_REVIEW_REQUIRED` signifie que le modèle fourni a passé les contrôles logiciels et que le calcul a été exécuté ; il ne certifie ni la qualité physique des données sources ni l’adéquation du modèle au mesurage réel.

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
- Script d’audit : `simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py`
- Constructeur de covariance : `simulation/experiments/mechanical-design/tr24x5_v3_registration_uncertainty_model_v1.py`
- Audit du registre systématique : `simulation/experiments/mechanical-design/tr24x5_v3_systematic_source_register_audit_v1.py`
- Normaliseur des preuves d’incertitude : `simulation/experiments/mechanical-design/tr24x5_v3_uncertainty_evidence_normalizer_v1.py`
- Formulaire des preuves numériques : `simulation/inputs/mechanical-design/tr24x5_v3_uncertainty_evidence_batch_input_template_v1.json`
- Formulaire du registre systématique : `simulation/inputs/mechanical-design/tr24x5_v3_systematic_source_register_input_template_v1.json`
- Sortie JSON : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.json`
- Export CSV : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.csv`
- Audit qualité partagé : `simulation/experiments/mechanical-design/audit_tr24x5_v3_geometric_measurement_quality_v1.py`
- Formulaire de lots : `simulation/inputs/mechanical-design/tr24x5_v3_geometric_measurement_quality_input_template_v1.json`
- Fixtures synthétiques de tests uniquement (ne pas réutiliser comme mesures réelles) : `tests/fixtures/tr24x5_v3_registration_measurements/`
- Tests : `tests/test_tr24x5_v3_base_foot_access_geometry_template.py`, `tests/test_tr24x5_v3_base_foot_access_geometry_audit.py`, `tests/test_tr24x5_v3_registration_uncertainty_model.py`, `tests/test_tr24x5_v3_joint_datum_repeatability.py`, `tests/test_tr24x5_v3_systematic_source_register.py` et `tests/test_tr24x5_v3_uncertainty_evidence_normalizer.py`

Le JSON conserve aussi le statut, les empreintes SHA-256 et les valeurs normalisées de chaque preuve numérique (valeur d’origine, type, conversion, unité et localisateur documentaire), les nombres de conversions U/k et de bornes constructeur, les six évaluations de catégories, les effets physiques déclarés, les blocs sources enregistrés ou explicitement exclus et le nombre de sources physiques du registre systématique. Le CSV expose le statut, les empreintes, les comptes de conversions et les preuves normalisées du recalage, ainsi que les synthèses du registre systématique pour les régions d’accès et les obstacles. Le JSON conserve les identifiants des points et des deux mesures sources, leurs références de preuve (locale et globale), leurs incertitudes/type/facteur de couverture et les limites d’incertitude sourcées des lots, chaque résidu nominal, le résidu maximal, le résidu RMS, la tolérance, le schéma et la référence du modèle source, son empreinte SHA-256 canonique, le statut et les hypothèses d’indépendance, les identifiants/références/paramètres/cibles des blocs sources, les nombres de blocs/paramètres/effets, la distribution, la probabilité de couverture, le nombre de tirages, la graine, le niveau de confiance du quantile, l’ordre statistique retenu, la dimension de la covariance assemblée et la borne supérieure de couverture du maximum des résidus. Les matrices et vecteurs sources ainsi que leurs sensibilités restent dans l’entrée référencée ; l’empreinte SHA-256 lie le résultat à la configuration exacte analysée. Le CSV expose les métriques calculées et les éléments de traçabilité utiles à la revue. Une référence globale de recalage ne remplace pas les références de preuve individuelles des points.

## Baseline et régénération

Le modèle initial contient 3 architectures et 21 vérifications. Les 21 lignes restent bloquées parce qu’aucune enveloppe d’outil réelle, obstacle validé, mesure de dégagement ou exigence documentée n’a été fournie. Ce statut est attendu et ne doit pas être remplacé par des dimensions supposées.

Installer les dépendances de propagation Monte-Carlo avec `python3 -m pip install -e ".[metrology]"`.

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_access_geometry_template.py tests/test_tr24x5_v3_base_foot_access_geometry_audit.py
```

## Catalogue de départ des obstacles proxy

Un catalogue distinct des 7 membres du bâti proxy et des 2 enveloppes proxy de pieds est disponible dans `docs/mechanical/tr24x5-v3-base-foot-proxy-obstacle-catalogue-v1.md`. Ses 9 enregistrements sont uniquement des enveloppes schématiques provenant du manifeste V3 ; l’audit refuse explicitement de les traiter comme une géométrie physique vérifiée.
