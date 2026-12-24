<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — protocole terrain des campagnes appariées inter-repères v1

**Statut :** procédure de collecte à faire approuver par le responsable métrologie avant acquisition. Ce document ne constitue ni une procédure d'étalonnage, ni une méthode instrumentale approuvée, ni une autorisation de mesure ou de fabrication.  
**Objet :** constituer des observations réellement appariées dans `TOOL_CAD_LOCAL` et `V3_PORTAL_GLOBAL` afin d'estimer, à titre de validation uniquement, les blocs de covariance locale, portail-global et croisée.

## Documents liés et limites

Ce protocole complète, sans les remplacer :

- `docs/mechanical/tr24x5-v3-geometric-measurement-quality-v1.md` : qualification des lots de coordonnées, instruments, certificats, conditions et répétabilité intragroupe ;
- `docs/mechanical/tr24x5-v3-cross-frame-repeatability-covariance-v1.md` : contrat mathématique et entrée de l'estimateur apparié ;
- `docs/mechanical/tr24x5-v3-base-foot-access-geometry-audit-v1.md` : contrôles géométriques et modèle de sources d'incertitude.

Aucune observation physique n'est fournie par ce protocole. Les valeurs, identifiants d'instruments, datums, tolérances, fréquences d'acquisition et limites environnementales doivent provenir des documents et moyens réellement approuvés. Ne pas les inventer pour remplir le formulaire.

L'estimation porte sur la répétabilité observée par le protocole défini. Elle n'identifie pas à elle seule les biais d'étalonnage, l'échelle, la matérialisation du datum, les corrections communes ou les autres effets systématiques. Ces effets sont évalués séparément dans le registre des sources systématiques et le modèle d'incertitude.

## 1. Définir la grandeur et le réseau de datums

Avant de préparer les instruments, figer une liste unique de `target_parameter_ids`. Chaque identifiant doit désigner le même datum ou la même feature physique, sans ambiguïté, dans les deux repères. Documenter pour chaque cible :

- son identifiant stable, sa description physique et sa localisation sur le plan de référence ;
- la matérialisation qui permet de retrouver exactement le même point (sphère, cible, alésage, centre, plan ou feature définie) ;
- la règle de prise de point, les conventions d'orientation et toute correction géométrique autorisée ;
- la preuve que la cible est accessible et observable dans les deux configurations.

Le lot local et le lot portail-global doivent contenir exactement le même ensemble d'identifiants de cibles. Une cible substituée, déplacée, rematérialisée ou définie différemment n'est pas un datum apparié : arrêter la collecte et faire approuver une nouvelle définition de réseau.

Figer aussi les définitions complètes des deux repères : origine, axes, sens, chiralité, unités, matérialisation et conventions de coordonnées. Archiver les documents et leurs révisions dans `coordinate_frame_definition_reference`. L'estimateur ne transforme, ne réaligne et ne convertit aucune coordonnée.

## 2. Préparer et geler les deux campagnes

Créer deux `campaign_id` différents, l'un local et l'autre portail-global. Avant la première acquisition, enregistrer et faire vérifier :

- opérateur et responsable de revue ;
- instruments, numéros de série, accessoires, résolution déclarée et certificats d'étalonnage valides pour la date prévue ;
- méthode, logiciel, version, paramètres, compensations et corrections activées ;
- montage, stationnement, orientation, supports, interfaces et état de fixation des cibles ;
- site, date de campagne, session courte et référence du journal de conditions ;
- définitions des repères et plan des cibles ;
- familles de composantes de répétabilité réellement échantillonnées, identifiants primitifs stables et preuves de leur périmètre.

Le schéma d'entrée maintient constants, à l'intérieur de chaque campagne, `survey_date`, `measurement_session_id`, `measured_by`, `instrument_id`, `measurement_method`, `operating_conditions_reference` et `coordinate_frame`. Si l'un de ces éléments change, ne pas mélanger les acquisitions dans la même campagne : arrêter, ouvrir une campagne distincte et demander une décision métrologique sur la comparabilité avant tout regroupement.

La référence de conditions doit pointer vers un journal exploitable, pas seulement vers une phrase « conditions stables ». Y consigner les grandeurs environnementales pertinentes à la méthode, leur évolution, l'état des supports et cibles, les vibrations, la configuration, les corrections et chaque événement susceptible de changer la mesure. Les valeurs et limites applicables viennent de la méthode instrumentale approuvée.

## 3. Définir le mécanisme d'appariement

Choisir une seule valeur de `pairing_method` et l'expliquer dans `pairing_evidence_reference`. Un `pair_id` identifie un cycle apparié complet du réseau, pas un point individuel ni un fichier arbitraire.

| Valeur | Quand elle est défendable | Preuves minimales à conserver |
|---|---|---|
| `SYNCHRONIZED_REACQUISITION` | Les deux systèmes acquièrent le même cycle physique avec une synchronisation définie par la procédure approuvée. | Identifiant du déclenchement/cycle commun, journaux natifs horodatés des deux systèmes, règle de synchronisation appliquée et preuve que les deux acquisitions appartiennent au même événement. |
| `SAME_CONTROLLED_ENVIRONMENTAL_CYCLE` | Les acquisitions locale et globale sont réalisées dans un même cycle environnemental contrôlé et documenté ; elles peuvent être séquentielles uniquement si la procédure démontre que les conditions communes pertinentes restent maîtrisées. | ID du cycle, journaux environnementaux couvrant les deux acquisitions, ordre réel, heures natives, configuration et preuve de stabilité selon les critères préalablement approuvés. |
| `COMMON_REFERENCE_REACQUISITION` | Les deux systèmes réacquièrent une référence physique commune, définie et traçable, qui relie les deux observations du cycle. | ID de l'artefact/datum de référence, définition et état de sa matérialisation, journaux natifs des deux mesures, procédure de repositionnement/réacquisition et preuve de rattachement au même cycle. |

Ne pas choisir une méthode après avoir observé les résultats. Si aucune des trois descriptions ne correspond à l'opération réellement effectuée, ne pas encoder artificiellement un `pair_id` : arrêter et faire réviser le protocole.

Pour chaque cycle, attribuer avant la mesure un `pair_id` unique et un `acquisition_sequence` entier positif. Le même `pair_id` et la même séquence doivent apparaître dans les deux campagnes. La séquence est un ordre ordinal ; elle n'est ni une heure, ni une durée, ni une mesure de l'intervalle entre les acquisitions.

Le registre d'appariement doit établir explicitement la relation entre :

- `pair_id` et `acquisition_sequence` ;
- `local_campaign_id`, `local_round_id` et le fichier natif local ;
- `portal_global_campaign_id`, `portal_global_round_id` et le fichier natif global ;
- les repères, cibles, opérateurs, instruments, sessions et événements communs concernés ;
- les heures natives et la règle de synchronisation ou de cycle commun, lorsqu'elles s'appliquent ;
- les écarts, événements, reprises et décisions de revue.

La proximité de deux horodatages, un numéro de ronde semblable ou la position des lignes dans un fichier ne constituent jamais, à eux seuls, une preuve d'appariement.

## 4. Effectuer un cycle apparié

Pour chaque `pair_id`, appliquer sans improvisation la procédure approuvée et conserver l'ordre réel des opérations.

1. Vérifier l'identité et l'état des cibles ; confirmer que le réseau complet peut être observé dans les deux repères.
2. Vérifier l'état des instruments, les contrôles préalables et les références de configuration. Enregistrer tout contrôle, réglage ou correction.
3. Déclarer le `pair_id` et son `acquisition_sequence` dans le journal de cycle avant les observations.
4. Réacquérir tous les datums dans `TOOL_CAD_LOCAL`, selon la méthode figée. Enregistrer une coordonnée XYZ par datum, son `round_id` local et les références des données natives.
5. Réacquérir le même réseau physique dans `V3_PORTAL_GLOBAL`, selon la méthode figée et le lien d'appariement retenu. Enregistrer une coordonnée XYZ par datum, son `round_id` global et les références des données natives.
6. Vérifier la complétude du réseau, les unités, les repères, les identifiants et la preuve du cycle. Ne pas moyenner, interpoler, remplacer ou recopier une coordonnée manquante.
7. Documenter immédiatement toute interruption, perte de cible, reprise, correction ou modification d'environnement. Ne pas masquer un échec par une nouvelle lecture écrasante : conserver la lecture originale et le lien entre l'événement, la reprise et la décision de revue.

Une nouvelle lecture automatisée d'un même instantané, une duplication de fichier ou une répétition de calcul sur les mêmes données n'est pas une nouvelle réacquisition. La procédure doit décrire précisément ce qui est réinitialisé, retrouvé, repositionné ou réobservé entre deux cycles pour soutenir l'argument d'indépendance.

Les deux repères doivent porter les mêmes cibles dans chaque cycle. Une acquisition locale complète appariée à une acquisition globale partielle ne forme pas une paire utilisable ; ne pas compléter par une observation issue d'un autre cycle.

## 5. Indépendance, dérive et changements de conditions

`paired_round_independence_evidence_reference` doit être distinct de la preuve d'appariement. Il doit décrire les mécanismes de réacquisition entre cycles et expliquer pourquoi les cycles peuvent être traités comme des observations indépendantes pour la grandeur étudiée. Il doit notamment distinguer :

- répétition de lecture sans réinitialisation ;
- nouvelle visée ou recherche de cible ;
- réinitialisation ou requalification instrumentale ;
- retrait/remise en place des cibles ou du montage ;
- nouveau stationnement ou réalignement ;
- cycle environnemental distinct ;
- événements susceptibles de créer une dépendance ou une dérive commune.

Ne pas prétendre à une indépendance que le processus physique ne fournit pas. Si une procédure ne peut pas justifier cette hypothèse, faire revoir le plan d'expérience et le modèle statistique avant l'estimation.

Conserver la séquence des cycles et les journaux environnementaux. Les diagnostics du logiciel (étendue, différence premier/dernier cycle, pente et R² par coordonnée) sont descriptifs et ne prouvent ni stationnarité ni indépendance. Une dérive, une rupture ou une évolution de configuration doit être examinée avec les données natives et le journal d'événements. Ne supprimer aucun point uniquement pour améliorer les diagnostics. Toute exclusion exige une justification technique, un auteur, une date, une preuve et une décision de revue ; la donnée brute reste conservée.

À partir de six paires complètes, l'estimateur fournit un dépistage à un seul point de rupture par coordonnée : il compare les résidus d'une moyenne constante, d'une tendance linéaire et de deux moyennes séparées par une frontière, avec au moins trois paires de chaque côté. Le rapport rapproche la frontière candidate des interventions et transitions de setup/montage documentées sur la première paire après la frontière. Il s'agit d'un outil de localisation, sans test de significativité ni décision automatique. Un changement candidat doit être examiné dans les journaux natifs et les états physiques ; une rupture sans événement déclaré demeure une anomalie à expliquer, non une preuve d'absence d'événement.

Le diagnostic de dépendance sérielle est calculé à partir de six paires complètes au minimum et de cinq liens adjacents au minimum. Un lien n'est adjacent que lorsque deux `acquisition_sequence` consécutifs diffèrent exactement de 1 ; les séquences manquantes doivent rester visibles et ne sont pas raccordées. Le rapport donne, pour chaque coordonnée, la corrélation de Pearson des valeurs brutes et celle des résidus après retrait d'une tendance linéaire, ainsi que les paires et séquences qui forment les liens utilisés. Ce calcul n'est ni un test d'indépendance ni une preuve d'indépendance : aucune p-value ou limite numérique n'est appliquée, et une corrélation nulle ne valide pas l'hypothèse. La justification physique documentée dans `paired_round_independence_evidence_reference` demeure indispensable.

Pour chaque ronde, consigner séparément dans `acquisition_context`, lorsque les moyens approuvés le permettent : température ambiante en °C, humidité relative en %, pression ambiante en kPa, température instrumentale en °C, ID du ou des capteurs, référence du journal environnemental et heure de relevé ISO 8601 avec décalage UTC. Une valeur environnementale sans référence de capteur, preuve de journal ou horodatage traçable n'est pas acceptée par l'estimateur. Enregistrer aussi `setup_state_id` et `mounting_state_id` avec leur preuve d'état. Déclarer chaque intervention depuis la paire précédente avec `intervention_since_previous_pair` et sa référence de preuve. Les champs restent facultatifs pour les campagnes anciennes ou lorsque la donnée n'existe pas ; l'absence doit rester visible comme couverture manquante et ne jamais être interpolée.

L'audit peut calculer des corrélations et pentes descriptives entre ces variables et les coordonnées, comparer les conditions locales/globales d'une même paire et exposer les moyennes par état de montage/setup. Ces associations ne sont pas causales et ne doivent pas être utilisées seules pour corriger les coordonnées. Si un changement touche un paramètre gelé de campagne (instrument, méthode, repère, opérateur, session ou conditions de campagne), interrompre et séparer les campagnes. Un changement de montage/setup est documenté et soumis à revue ; il ne peut rester dans une même campagne que si le protocole approuvé le prévoit et que sa comparabilité est démontrée.

Si les conditions changent, ne pas les rendre artificiellement identiques dans le JSON. Séparer les campagnes et déterminer si l'effet est une nouvelle composante à modéliser, une condition à contrôler ou une cause de rejet de la campagne.

## 6. Planifier le nombre de paires sans seuil arbitraire

Soit `m` le nombre de datums 3D retenus dans chaque repère. Le vecteur joint contient `3m` coordonnées locales et `3m` coordonnées portail-globales ; sa dimension est donc `d = 6m`. Pour `n` paires complètes, le rang de la covariance échantillonnale ne peut pas dépasser `min(n-1, d)`.

Il faut donc au moins `d + 1 = 6m + 1` paires pour qu'un rang complet soit mathématiquement possible. Ce nombre n'est pas un minimum d'acceptation et ne garantit ni le rang complet, ni la stabilité des valeurs propres, ni une précision suffisante des covariances. Par exemple, quatre datums donnent `d = 24` et rendent le rang complet seulement possible à partir de 25 paires ; cela ne constitue pas une recommandation universelle de taille d'échantillon.

Le plan définitif doit être justifié avant la campagne selon les objectifs de mesure, les composantes couvertes, la précision nécessaire pour la décision d'ingénierie, le temps et les moyens instrumentaux, ainsi que la possibilité d'évaluer la stabilité de l'estimation. Si un pilote est réalisé, l'identifier comme pilote et faire approuver explicitement son usage ; ne pas sélectionner après coup un nombre de paires en fonction du résultat souhaité.

Le rapport expose le rang, son déficit, les valeurs propres extrêmes et le conditionnement si le rang est complet. À partir de trois paires, il compare aussi les covariances des préfixes successifs de la campagne complète, dans l'ordre d'acquisition déclaré. Cette sensibilité à la taille d'échantillon décrit l'évolution de l'estimation lorsque les cycles sont ajoutés ; elle ne constitue ni une preuve de convergence ni un intervalle de confiance. Il produit aussi une analyse « leave-one-pair-out » : chaque paire est omise à tour de rôle, la covariance est recalculée, puis l'effet sur les covariances conjointe et croisée ainsi que sur le rang et la moyenne est quantifié. La paire la plus influente est signalée pour revue, jamais éliminée par le logiciel. Avec seulement deux paires, cette analyse n'est pas calculable. Un rang déficient ne doit jamais être « réparé » par ajout de zéros, de diagonales supposées ou de données synthétiques. Un rang complet reste lui aussi à examiner et ne vaut pas acceptation métrologique.

## 7. Dossier de preuves à remettre

Le dossier doit permettre à un tiers de reconstruire chaque paire sans interprétation implicite. Il contient au minimum :

- le présent protocole approuvé, sa révision, la date d'approbation et les responsables ;
- le plan des datums et leurs définitions physiques communes ;
- les définitions des deux repères et leurs révisions ;
- les certificats et registres d'instruments, la configuration et les contrôles préalables ;
- les journaux de conditions et les événements de campagne ;
- les exports natifs non modifiés de chaque ronde, avec identifiants et empreintes si disponibles ;
- le registre d'appariement local/global ;
- la justification d'indépendance entre cycles ;
- les enregistrements d'anomalies, reprises, exclusions et revues ;
- la justification du nombre de paires planifié et la revue finale du rang/stationnarité.

Référencer chaque élément dans `pairing_evidence_reference`, `paired_round_independence_evidence_reference`, `coordinate_frame_definition_reference`, `component_scope_evidence_reference` et les références de conditions ou de rounds appropriées. Ces références doivent pointer vers des preuves effectivement accessibles ; une chaîne non résolue n'est pas une preuve.

## 8. Préparer l'entrée de l'estimateur

Après acquisition et revue de complétude seulement :

1. Transcrire les campagnes dans `simulation/inputs/mechanical-design/tr24x5_v3_cross_frame_repeatability_input_template_v1.json`.
2. Conserver les identifiants de paires attribués avant acquisition ; ne jamais les reconstruire à partir de l'ordre des lignes ou des horodatages.
3. Vérifier que chaque campagne possède un seul repère, un ensemble identique de `target_parameter_ids`, des `pair_id` uniques et exactement les mêmes paires complètes.
4. Vérifier que chaque paire porte le même `acquisition_sequence` dans les deux repères, sans doublon de séquence à l'intérieur d'une campagne.
5. Vérifier que les conditions déclarées correspondent aux journaux et restent fixes à l'intérieur de chaque campagne.
6. Renseigner les composantes primitives réellement échantillonnées ; conserver le même ID lorsque la même composante physique affecte les deux repères.
7. Exécuter l'estimateur et archiver intégralement son entrée, sa sortie, la version du code et le résultat de test/validation.

Un résultat `CANDIDATE_COMPUTED` indique uniquement que le calcul et les contrôles codés ont abouti. Il ne prouve pas que l'appariement, l'indépendance, la stationnarité ou les datums sont physiquement corrects.

## 9. Revue métrologique obligatoire

La revue doit examiner, avec accès aux preuves natives :

- l'identité physique des datums et la comparabilité des deux définitions de repère ;
- la méthode d'appariement et la qualité du lien entre chaque ronde locale et globale ;
- l'indépendance revendiquée entre cycles et les éventuelles autocorrélations ;
- les effets communs, les composantes primitives et les effets systématiques non couverts ;
- les diagnostics de tendance, ruptures, anomalies, conditions et dérives ;
- le rang, les valeurs propres, le conditionnement et la stabilité de l'estimation ;
- la représentativité de la campagne par rapport au processus de mesure réel ;
- l'usage envisagé et les risques de compter deux fois une même composante.

La décision, son périmètre, ses réserves, sa preuve, l'autorité et la date doivent être enregistrés dans l'assessment approprié. Même après revue, cette campagne ne sélectionne pas une distribution et ne modifie pas automatiquement le modèle Monte-Carlo. Toute promotion éventuelle nécessite une modification distincte et contrôlée du modèle d'incertitude, suivie d'un nouvel audit.

## Contrôle d'approbation dans le formulaire

Le bloc `pairing` du formulaire exige `approved_protocol_reference`, `protocol_approval_evidence_reference`, `protocol_approved_by`, `protocol_approved_at` et `first_paired_acquisition_started_at`. Les deux horodatages doivent être ISO 8601 avec décalage UTC explicite ; l'estimateur vérifie que le premier cycle commence strictement après l'approbation. Ces champs doivent refléter une approbation réelle, préalable et traçable. Les fixtures synthétiques des tests ne représentent pas une approbation réelle.

## Fichiers concernés

- Gabarit de données : `simulation/inputs/mechanical-design/tr24x5_v3_cross_frame_repeatability_input_template_v1.json`
- Estimateur : `simulation/experiments/mechanical-design/tr24x5_v3_cross_frame_repeatability_v1.py`
- Documentation de l'estimateur : `docs/mechanical/tr24x5-v3-cross-frame-repeatability-covariance-v1.md`
- Qualification des lots : `docs/mechanical/tr24x5-v3-geometric-measurement-quality-v1.md`
