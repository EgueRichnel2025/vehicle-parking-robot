<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — mesure synchronisée du partage de charge des deux vis

**Date :** 22 décembre 2026  
**Statut :** `TEST_PROTOCOL_TEMPLATE_ONLY_AWAITING_PHYSICAL_BENCH_AND_CALIBRATED_SENSORS`  
**Référence de comparaison :** modèle statique V4, deux appuis, excentricité et frottement de filetage gauche/droite.

## 1. Pourquoi un essai simultané est nécessaire

Les essais individuels vis–écrou du protocole `mechanical-loss-test-protocol-v1.md` permettent de caractériser séparément la traînée et le frottement apparent de chaque vis. Ils ne démontrent toutefois pas que les deux vis d'une même transmission partagent effectivement le couple comme le prévoit le modèle réduit.

La V4 a montré que le critère de charge minimale des NU202 dépend fortement de la différence de frottement entre les deux filetages. Il faut donc mesurer, dans une même fenêtre temporelle, les réactions verticales des deux appuis et les couples des deux vis. Des mesures prises à des moments, vitesses ou états thermiques différents ne permettent pas de reconstruire fidèlement ce partage.

Ce protocole complète le banc individuel existant ; il ne le remplace pas.

## 2. Banc d'essai et instrumentation à prévoir

Le montage est un banc autonome, sans véhicule et sans personne sous une charge suspendue. Il comprend au minimum :

- deux cellules de charge indépendantes, placées dans le chemin vertical des deux appuis et mesurant chacune la réaction complète de son côté ;
- deux capteurs de couple rotatifs en ligne, un sur chaque vis, situés de façon à mesurer le couple réellement transmis à la vis et non seulement le couple moteur en amont du réducteur ;
- deux codeurs/tachymètres mesurant la vitesse réelle de chaque vis ;
- une acquisition commune et horodatée pour les quatre voies de mesure, avec détection des saturations et perte d'échantillons ;
- une mesure de la température des écrous et des paliers, plus la référence et l'état du lubrifiant ;
- un bâti rigide, carter de protection, butées mécaniques, limiteurs de charge/couple appropriés et arrêt d'urgence.

Les gammes, exactitudes, incertitudes et résolutions des capteurs doivent être choisies après revue des charges admissibles du banc, de la vis, de l'écrou, des paliers, de l'arbre et des montages. Les références 420 kg et 720 kg utilisées dans les simulations sont des cas de calcul ; elles ne sont pas des charges d'essai autorisées.

## 3. Métrologie et préparation

Avant tout essai :

1. identifier la configuration réelle du banc, les vis/écrous, paliers, guides, rapports de réduction, lubrifiant et état de montage ;
2. mesurer le pas et le diamètre moyen réels du filetage, la portée entre appuis et la position réelle du point d'application de charge ; ne pas reprendre automatiquement les hypothèses du modèle ;
3. identifier les quatre chaînes de mesure et consigner les certificats d'étalonnage ; vérifier zéros et polarités ;
4. contrôler l'alignement des deux chaînes d'entraînement et des capteurs de couple ; éviter les efforts parasites ;
5. mesurer géométriquement l'excentricité avec son signe : positive vers le support droit, négative vers le support gauche ;
6. vérifier l'arrêt d'urgence, les butées, les protections et la procédure de décharge avant de connecter l'entraînement.

La portée du modèle est 280 mm et sa masse de mécanisme centrée est 17,1 kg. Ces valeurs sont des paramètres de modèle, pas des mesures certifiées du banc. Toute différence entre banc et modèle doit être documentée avant la comparaison.

## 4. Séquence proposée

Les paliers de charge doivent être définis et approuvés par le responsable du banc, à partir de la capacité démontrée de tous les éléments. Commencer à vide puis à faible charge, sans franchir les limites qualifiées. Ne jamais extrapoler les points du modèle pour autoriser une charge d'essai.

Pour chaque niveau approuvé :

1. régler et mesurer l'excentricité ;
2. effectuer une montée lente, avec les deux vis entraînées par la transmission prévue ;
3. attendre une fenêtre quasi-stationnaire et enregistrer simultanément les deux réactions, les deux couples et les deux vitesses ;
4. consigner une répétition par ligne CSV ; effectuer plusieurs répétitions après retour à un état thermique comparable ;
5. répéter les essais sur les excentricités positives et négatives uniquement si le montage et les protections sont qualifiés pour les deux directions ;
6. arrêter immédiatement en cas de dérive de vitesse, désynchronisation, perte de mesure, vibration inhabituelle, bruit anormal, desserrage ou échauffement hors limites fabricant.

La comparaison V4 ne couvre que le régime quasi-statique de montée. La descente, les inversions, les accélérations, les chocs, les défauts d'un moteur et la défaillance d'une vis requièrent des protocoles distincts.

## 5. Fiche de saisie CSV

Fichier vide à renseigner : `simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv`.

Une ligne représente une fenêtre moyenne stabilisée et synchronisée pour une répétition. Ne pas saisir deux mesures prises à des instants différents dans une même ligne.

| Groupe | Colonnes | Sens |
|---|---|---|
| Traçabilité | `test_id`, `date`, `rig_configuration_id`, `operator`, `repetition` | Identifie le banc, sa configuration et la répétition |
| Charge / géométrie | `payload_mass_kg`, `eccentricity_mm_positive_to_right` | Masse de charge d'essai et excentricité mesurée/signée |
| Cinématique | `direction`, `speed_rpm`, `stable_window_s`, `left_screw_speed_rpm`, `right_screw_speed_rpm` | Sens et fenêtre d'acquisition, consigne/mesure réelle |
| Réactions | `left_support_reaction_N`, `right_support_reaction_N` | Réactions verticales simultanées des deux supports |
| Couples | `left_screw_torque_Nm`, `right_screw_torque_Nm` | Couples mesurés au niveau de chaque vis |
| Frottement | `left_thread_mu_apparent`, `right_thread_mu_apparent`, `left_mu_source_test_id`, `right_mu_source_test_id` | Coefficients issus des essais de vis individuels ; saisir les deux ou aucun |
| Étalonnage | quatre colonnes `calibration_id_*` | Identifiants des certificats des cellules de charge et capteurs de couple |
| Incertitude / environnement | `uncertainty_*`, `temperature_C`, `lubricant`, `notes` | Incertitudes élargies, état thermique et conditions de test |

Les coefficients μ sont facultatifs pour conserver les mesures brutes. S'ils sont renseignés, ils doivent être renseignés pour les deux côtés et pointer vers les mesures individuelles correspondantes. L'analyseur ne déduit jamais μ à partir du seul couple simultané, car les pertes des paliers, accouplements et autres éléments pourraient être confondues avec le frottement du filet.

Les identifiants d'étalonnage peuvent rester vides dans le brouillon, mais l'analyseur signale alors les lignes non entièrement traçables. Une mesure sans étalonnage documenté ne doit pas être utilisée pour valider le modèle.

## 6. Analyse reproductible

Analyseur : `simulation/experiments/mechanical-design/analyze_tr24x5_dual_screw_loadshare_measurements_v1.py`.

Commande :

```bash
python3 simulation/experiments/mechanical-design/analyze_tr24x5_dual_screw_loadshare_measurements_v1.py
```

L'analyseur calcule les parts de réaction et de couple mesurées, le total vertical, le total des couples et, lorsque les deux coefficients μ traçables sont présents, les mêmes quantités prédites par le modèle statique `evaluate_split()`.

Il produit notamment :
- l'écart d'équilibre vertical entre la somme des deux cellules et la charge totale calculée par le modèle ;
- les écarts relatifs des réactions gauche et droite ;
- l'écart entre les parts de couple mesurées et prédites, en points de pourcentage ;
- l'écart du couple total mesuré et prédit ;
- les moyennes et écarts-types des répétitions regroupées par configuration, masse, excentricité et coefficients de frottement.

Résultat JSON : `simulation/results/tr24x5_dual_screw_loadshare_measurement_analysis_v1.json`. Avec le CSV vide, son statut reste `awaiting_measurements` et aucune donnée expérimentale n'est inventée.

## 7. Limites et décisions non prises

- Le modèle comparé reste un solide rigide à deux appuis avec masse de mécanisme centrée, angle de coin et géométrie de filet supposés. Le banc réel doit être caractérisé indépendamment.
- La comparaison ne valide pas les contacts de denture conique, la distribution de charge dans les quatre pneus, la flexibilité du chariot, les carters, les alignements ni la rigidité de l'arbre.
- Un bon accord sur le partage statique ne démontre pas la durée de vie des roulements, la fatigue de l'arbre, la résistance des engrenages, la capacité du moteur, le verrouillage ou la protection contre la chute.
- Aucun seuil numérique de réussite n'est fixé ici. Les écarts sont rapportés pour revue technique, sans verdict automatique `PASS/FAIL`.
- Aucun essai physique n'est déclaré réalisé. Aucun roulement n'est sélectionné, aucune géométrie CAO n'est modifiée et aucune autorisation de levage n'est donnée.

**Conclusion :** les deux réactions de support et les deux couples de vis doivent être mesurés simultanément. Ce banc fournira les données nécessaires pour remplacer les coefficients de frottement supposés de la V4 par des entrées traçables et vérifier si le partage statique prédit correspond au comportement réel du mécanisme.
