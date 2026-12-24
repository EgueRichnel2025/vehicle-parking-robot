<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — estimation empirique de covariance entre repères

**Statut :** candidat de validation uniquement ; aucune promotion automatique dans le modèle d'incertitude du recalage.  
**Périmètre :** covariance empirique entre les répétabilités de deux campagnes appariées, `TOOL_CAD_LOCAL` et `V3_PORTAL_GLOBAL`.

## Pourquoi une estimation appariée

Les covariances marginales estimées séparément dans les deux repères ne déterminent pas leur covariance croisée. Deux campagnes indépendantes au sens du fichier ne suffisent donc pas à calculer les termes hors diagonale local/portail-global. Il faut des reacquisitions appariées par une procédure documentée : chaque paire représente un même cycle de reacquisition ou une condition contrôlée commune, et les paires successives doivent être indépendantes.

L'estimateur `estimate_paired_cross_frame_repeatability` dans `simulation/experiments/mechanical-design/tr24x5_v3_cross_frame_repeatability_v1.py` construit, pour chaque identifiant `pair_id`, un vecteur unique :

`z_k = [x_local,k ; y_portal_global,k]`

La covariance échantillonnale conjointe utilise tous les vecteurs appariés :

`S = 1/(n-1) × Σ_k (z_k - z̄)(z_k - z̄)ᵀ`

Elle contient les blocs local `S_LL`, portail-global `S_PP`, et la covariance croisée `S_LP` (avec `S_PL = S_LPᵀ`). Le résultat exporte séparément les blocs marginaux et la matrice complète, dans un ordre canonique préfixé par le repère. Les unités sont `mm²`. Chaque entrée `paired_rounds` conserve le lien entre le `pair_id`, le `round_id` local et le `round_id` portail-global effectivement utilisés.

## Contrat d'entrée

Le formulaire `simulation/inputs/mechanical-design/tr24x5_v3_cross_frame_repeatability_input_template_v1.json` décrit deux campagnes distinctes, chacune avec ses datums, ses composantes de répétabilité, sa définition de repère et ses reacquisitions.

Chaque ligne doit déclarer un `round_id`, un `pair_id`, un `acquisition_sequence` entier positif, les conditions de mesure et un ensemble complet de coordonnées XYZ. Les `pair_id` doivent être uniques dans chaque campagne et former exactement le même ensemble entre les deux campagnes. Les deux campagnes doivent aussi déclarer exactement le même ensemble de `target_parameter_ids`, chaque ID désignant le même datum/feature physique dans les deux repères. L'appariement se fait exclusivement sur `pair_id`, et l'ordre des cycles exclusivement sur `acquisition_sequence` ; l'ordre des lignes JSON n'a aucune signification. Une paire donnée doit porter le même `acquisition_sequence` dans les deux repères. Les coordonnées sont validées dans le repère et la base déclarés, sans transformation implicite.

Les campagnes sont contrôlées séparément : date, session, opérateur, instrument, méthode, conditions opératoires et repère restent constants à l'intérieur d'une campagne. Les campagnes locale et globale peuvent avoir des instruments ou sessions propres, mais le lien entre leurs lignes appariées doit être expliqué par `pairing_evidence_reference`. Le champ `pairing_method` doit être l'une des valeurs `SYNCHRONIZED_REACQUISITION`, `SAME_CONTROLLED_ENVIRONMENTAL_CYCLE` ou `COMMON_REFERENCE_REACQUISITION`. La preuve d'indépendance entre paires est distincte et obligatoire. La procédure terrain doit aussi être référencée avec sa révision, sa preuve d'approbation, l'autorité, l'horodatage d'approbation et l'horodatage du premier cycle avec fuseau UTC explicite ; le code vérifie que l'approbation précède strictement l'acquisition. Sans ces éléments, aucun candidat n'est calculé. `acquisition_sequence` est un ordre ordinal documenté, pas une heure ni une durée ; il sert à examiner une dérive par cycle sans supposer des intervalles temporels égaux.

Les définitions des axes, de l'origine et de la chiralité de chaque repère sont référencées dans `coordinate_frame_definition_reference`. C'est essentiel : une covariance croisée entre coordonnées dépend des bases des deux repères. L'estimateur n'effectue ni réalignement, ni rotation, ni changement d'unité.

## Garde-fous et interprétation

- Au moins deux paires complètes sont nécessaires. Le rang de la covariance ne peut pas dépasser `n - 1`. Le résultat indique le déficit de rang, les valeurs propres minimale/maximale, le conditionnement (seulement si la matrice est de rang complet) et le nombre minimal de paires qui pourrait permettre ce rang (`dimension + 1`). Un déficit de rang reste explicite : aucune variance artificielle ni aucun terme diagonal ne sont ajoutés pour le combler. Le rang complet ne vaut pas validation métrologique et nécessite aussi une revue.
- Une paire manquante, un datum absent, des ensembles de datums local/global différents, un `pair_id` dupliqué, un lot de coordonnées non fini, un changement de conditions intra-campagne, un repère inattendu ou une unité autre que `mm` bloque l'estimation.
- Les identifiants de composantes locales et globales sont conservés. Une même composante primitive reçoit le même ID dans les deux campagnes et apparaît dans `shared_component_ids` ; elle ne doit pas être modélisée deux fois comme si elle était indépendante.
- Une variance observée nulle bloque la promotion. Elle ne signifie jamais que l'incertitude réelle est nulle.
- Pour chaque coordonnée locale et globale, le candidat expose l'étendue observée, l'écart premier/dernier cycle, la pente OLS par incrément de séquence, la dérive ajustée sur la plage et le R². Ces diagnostics ne suppriment aucun point et n'appliquent aucun seuil automatique : ils servent à la revue de stationnarité par le métrologue. Une tendance peut indiquer dérive, échauffement, évolution de montage ou séquence non stationnaire ; son interprétation dépend du protocole et des preuves.
- Pour trois paires ou plus, l'analyse de sensibilité au nombre de paires compare les covariances des préfixes ordonnés par `acquisition_sequence` (2 paires, 3 paires, etc.) à la covariance de la campagne complète. Elle expose les variations des blocs joint et croisé, les rangs et le déplacement des moyennes. Cette trajectoire dépend de l'ordre de campagne et n'est ni un intervalle de confiance ni une preuve de convergence.
- Pour trois paires ou plus, une analyse « leave-one-pair-out » recalcule la covariance conjointe en retirant chaque paire complète une fois. Elle expose les variations de Frobenius de la covariance complète et du bloc croisé, les changements de rang et le déplacement de la moyenne, ainsi que la paire la plus influente pour chacun des deux blocs. Avec deux paires, ce diagnostic est indisponible car il ne resterait qu'une observation. L'influence n'est pas une classification d'aberrant : aucune paire n'est rejetée automatiquement et la covariance primaire conserve toutes les paires validées.
- Le candidat est toujours `VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION`. Il n'est pas injecté dans le modèle de source Monte-Carlo et ne choisit aucune loi de probabilité. Son usage ultérieur exige une revue métrologique de la représentativité des paires, de leur indépendance, des diagnostics de tendance/stationnarité, du rang, des composantes couvertes et des effets systématiques absents de cet estimateur.

Cet estimateur mesure une covariance de répétabilité sous le protocole effectivement observé. Il ne permet pas, à lui seul, d'identifier les erreurs d'étalonnage, d'échelle, de datum, les corrections communes ou les autres effets systématiques. Une covariance empirique de quelques reacquisitions ne doit pas être interprétée comme une preuve universelle de corrélation physique.

## Contexte environnemental et événements d'acquisition

Chaque `survey_round` peut porter un objet facultatif `acquisition_context`, distinct des conditions de campagne qui doivent rester constantes. Il peut contenir la température ambiante (`ambient_temperature_c`), l'humidité relative (`relative_humidity_percent`, de 0 à 100 %), la pression ambiante (`ambient_pressure_kpa`, strictement positive), la température de l'instrument (`instrument_temperature_c`), ainsi que `setup_state_id` et `mounting_state_id`. Une valeur environnementale exige une référence du ou des capteurs (`environmental_sensor_reference`), une référence du journal (`environmental_evidence_reference`) et un horodatage de relevé avec décalage UTC (`environmental_recorded_at`). Tout état de montage ou de setup exige `setup_state_evidence_reference`.

Un changement depuis la paire précédente peut être déclaré avec `intervention_since_previous_pair: true` et une `intervention_evidence_reference` obligatoire. L'estimateur rapporte les transitions de setup/montage, les interventions déclarées, la couverture et l'étendue des valeurs environnementales, les différences environnementales appariées entre repères et les associations linéaires descriptives entre variables environnementales et coordonnées. Les associations exigent au moins trois paires et une variation de la variable ; les données incomplètes restent explicitement partielles, sans imputation.

Une sensibilité supplémentaire compare la covariance empirique brute à une covariance résiduelle après régression linéaire de chaque coordonnée du vecteur joint sur une seule variable environnementale enregistrée dans l'une des campagnes. La comparaison utilise strictement les mêmes paires complètes pour les deux matrices ; elle expose les changements de rang, les variations de Frobenius du bloc joint et du bloc croisé, ainsi que les pentes et R² coordonnée par coordonnée. Elle est calculée séparément pour chaque variable et chaque campagne à partir d'au moins six relevés complets et trois valeurs environnementales distinctes. La covariance résiduelle est un scénario de sensibilité conditionnel à un modèle linéaire simple, pas une covariance corrigée à utiliser dans la propagation.

Pour `setup_state_id` et `mounting_state_id`, une autre sensibilité compare la covariance brute à la covariance intra-état groupée, obtenue en retirant la moyenne de chaque état pour chaque coordonnée. Elle exige au moins six paires, deux états et au moins deux paires par état ; les degrés de liberté résiduels sont rapportés. Cette comparaison permet de voir si les décalages de moyenne entre configurations contribuent fortement à la covariance totale, mais elle ne prouve pas que les états expliquent causalement les écarts.

Ces résultats ne sont ni une correction thermique, ni une analyse causale : température, humidité, pression, ordre d'acquisition et changements de montage peuvent être confondus. Le logiciel ne remplace jamais la covariance primaire, ne recentre pas les coordonnées utilisées par l'estimateur, ne rejette aucune paire et n'applique aucun seuil d'acceptation. Une sensibilité importante déclenche une revue du protocole et des journaux natifs, pas une correction automatique. Une transition de configuration doit être examinée au regard du protocole ; si elle modifie l'instrument, la méthode, le repère ou les conditions fixes de campagne, elle exige l'arrêt et la création d'une campagne distincte selon la revue métrologique.

## Dépistage descriptif des ruptures de niveau

À partir de six paires complètes, l'estimateur examine chaque coordonnée sur la séquence d'acquisition et recherche un unique point de séparation, avec au moins trois paires avant et trois après. Il compare la somme des carrés des résidus du modèle constant sur toute la campagne, du modèle linéaire en fonction de `acquisition_sequence` et du modèle à deux moyennes constantes séparées par une rupture. Le point qui minimise le résidu du modèle à deux segments est rapporté avec les identifiants et séquences qui encadrent la rupture, les moyennes avant/après, le saut de niveau, la réduction de SSE et la statistique CUSUM de niveau (en mm).

Le candidat de rupture est rapproché des interventions déclarées et des changements observés de `setup_state_id` ou `mounting_state_id` à la frontière de la première paire après la rupture. Cette concordance est un signal de revue, pas une preuve causale. Le rapport ne calcule volontairement aucune p-value ni seuil de significativité : avec des campagnes courtes et des hypothèses de dépendance ou de distribution non établies, le résultat sert à localiser une rupture potentielle, non à certifier qu'elle existe. Une tendance linéaire peut mieux expliquer les résidus qu'un saut de niveau ; les deux ajustements sont comparés sans imposer de segmentation.

L'analyse est indisponible avant six paires complètes et ne supprime, ne corrige, ne segmente ni ne repondère aucune observation. Les diagnostics de rupture, de tendance, d'environnement et d'événements doivent être examinés ensemble avec les données natives. Une frontière détectée sans événement documenté doit aussi être investiguée ; l'absence d'événement déclaré n'est pas la preuve qu'aucun changement physique n'a eu lieu.

## Diagnostic descriptif de dépendance sérielle

L'estimateur examine aussi la dépendance de rang 1 entre paires successives, coordonnée par coordonnée, dans l'ordre `acquisition_sequence`. Le calcul exige au moins six paires complètes et cinq liens réellement adjacents, c'est-à-dire cinq transitions dont la différence de séquence vaut exactement un. Les séquences manquantes sont rapportées avec les `pair_id` concernés et ne sont jamais franchies artificiellement ; une campagne comportant assez de paires mais trop peu de liens adjacents reste non calculable pour ce diagnostic.

Pour chaque coordonnée, le rapport expose la corrélation de Pearson entre les observations des deux côtés de ces liens, d'abord sur les valeurs brutes, puis après retrait d'une tendance linéaire ajustée sur la séquence complète. Cette seconde valeur aide à distinguer une corrélation adjacente accompagnant une dérive linéaire d'une structure résiduelle, mais elle ne retire pas les dépendances non linéaires, les ruptures ou les effets de configuration. Les coordonnées constantes ou les résidus sans variation exploitable ne reçoivent pas de corrélation artificielle.
En complément, pour chaque datum et axe communs aux deux repères, le rapport calcule les associations croisées retardées dans les deux sens : coordonnée locale de la paire précédente vers coordonnée portail-global de la paire suivante, puis l'inverse. Les valeurs brutes et après retrait de tendance sont conservées séparément. Ce contrôle ciblé complète les autocorrélations par coordonnée sans construire une grande matrice croisée potentiellement instable lorsque le nombre de liens est faible ; il ne couvre pas les dépendances entre axes ou datums différents.

Ces coefficients sont uniquement descriptifs : aucun test de significativité, seuil d'acceptation ou verdict d'indépendance n'est produit. Une corrélation proche de zéro ne prouve pas l'indépendance et une corrélation élevée ne suffit pas à identifier son mécanisme. Le dossier de preuve d'indépendance reste obligatoire et doit être confronté au processus physique de réacquisition, aux journaux natifs, aux tendances, aux ruptures et aux changements de conditions. `acquisition_sequence` reste un ordre ordinal, jamais une durée ou un intervalle temporel.

## Incertitude bootstrap facultative de la covariance croisée

Une configuration `bootstrap` facultative peut demander des intervalles percentile pour chaque entrée de la covariance croisée local/portail-global. Elle est désactivée par défaut (`enabled: false`) et n'est jamais déduite automatiquement de la simple présence d'une preuve d'indépendance.

Lorsque l'analyse est activée, elle rééchantillonne avec remise des lignes complètes `z_k = [x_local,k ; y_portal_global,k]`. Le même indice de paire est donc appliqué simultanément aux deux repères et à toutes les coordonnées ; les campagnes ne sont jamais rééchantillonnées indépendamment. La procédure produit des intervalles percentile bilatéraux entrée par entrée pour le bloc croisé, avec le nombre de réplications, la graine, le niveau de confiance et la référence d'approbation consignés. Elle exporte aussi la largeur de chaque intervalle, le nombre d'intervalles de largeur nulle, le nombre de réplications ne contenant qu'une paire distincte et la distribution du rang numérique des matrices d'observations centrées rééchantillonnées (minimum, médiane, maximum, et nombre de rangs inférieurs au rang de l'échantillon complet). Ces diagnostics montrent quand la diversité des tirages ou le rang se dégrade ; ils ne corrigent ni ne filtrent les réplications.

L'activation exige une revue explicite de l'hypothèse d'échangeabilité des cycles (`exchangeability_review_approved` et `exchangeability_approval_evidence_reference`). Cette justification est distincte de la preuve d'indépendance : des cycles indépendants ne sont pas nécessairement identiquement distribués. Le métrologue doit notamment examiner l'ordre d'acquisition, les tendances, les changements de conditions et la représentativité des cycles avant d'approuver cette hypothèse. Un minimum de cinq paires est utilisé comme garde-fou de calcul pour éviter de présenter des intervalles bootstrap extrêmement dégénérés ; ce minimum n'est ni un seuil d'acceptation ni une garantie de stabilité.

Les intervalles sont `ENTRYWISE_NOT_SIMULTANEOUS` : ils ne contrôlent pas la couverture simultanée de la matrice entière. Ils ne prouvent pas une couverture physique, ne choisissent aucune loi de probabilité pour la propagation et ne valident pas la covariance. Les statuts de diversité et de rang restent des alertes descriptives, sans seuil d'acceptation. Un garde-fou de ressources peut aussi empêcher les SVD répétées pour les grandes matrices ; aucune approximation de rang n'est alors substituée. Le bootstrap reste un diagnostic `VALIDATION_ONLY`, soumis à revue métrologique ; une configuration invalide ou une analyse non calculable ne bloque pas le candidat principal de covariance empirique.

## Protocole de collecte terrain

Le déroulé opérationnel des deux campagnes, les trois méthodes de mise en paire, la définition du dossier de preuves, les règles d'indépendance et la justification du nombre de paires sont détaillés dans `docs/mechanical/tr24x5-v3-paired-cross-frame-field-protocol-v1.md`. Ce document doit être approuvé avant acquisition. Il rappelle notamment que, pour `m` datums 3D dans chaque repère, la covariance jointe est de dimension `6m` et que `6m + 1` paires ne rendent qu'un rang complet possible : ce n'est ni une garantie de rang ni un seuil universel d'acceptation.

## Fichiers et vérification

- Entrée : `simulation/inputs/mechanical-design/tr24x5_v3_cross_frame_repeatability_input_template_v1.json`
- Estimateur : `simulation/experiments/mechanical-design/tr24x5_v3_cross_frame_repeatability_v1.py`
- Tests : `tests/test_tr24x5_v3_cross_frame_repeatability.py`

```bash
python3 -m pytest -q tests/test_tr24x5_v3_cross_frame_repeatability.py
```

Les données de test sont synthétiques. Elles vérifient l'algèbre, l'appariement par ID et les contrôles d'entrée ; elles ne constituent pas des mesures physiques du TR24×5 V3.
