<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — registre des travaux restants v1

**État de référence :** 24 décembre 2026  
**Périmètre :** audit géométrique des trois architectures de pied de base, enregistrement des accès et validation de répétabilité/covariance entre `TOOL_CAD_LOCAL` et `V3_PORTAL_GLOBAL`.  
**Règle :** les scénarios synthétiques qualifient le logiciel ; ils ne remplacent jamais des mesures, des modèles CAO libérés, des preuves d'atelier ou une approbation métrologique.

## 1. État constaté

### Travaux logiciels terminés dans ce périmètre

- Estimateur de covariance appariée inter-repères, appariement par `pair_id`/`acquisition_sequence`, contrôles temporels et de protocole préalable.
- Diagnostics de tendance, covariance, influence des paires, sensibilité au nombre de paires, dépendance sérielle, changements de niveau, contexte environnemental, setup/montage et interventions déclarées.
- Modèle additif conjoint, diagnostics de résidus, validation chronologique par holdout et rolling-origin.
- Comparaisons OLS, Huber multivarié et RANSAC sur paires complètes, y compris évaluations hors échantillon chronologiques.
- Banc synthétique déterministe de cinq scénarios : référence, dérive quadratique, changement de montage connu, nouvel état de setup, perturbation isolée dans une trame. Résultats JSON/CSV enregistrés et tests dédiés.
- Audit géométrique de complétude des accès, transformations rigides, enregistrement, propagation d'incertitude et export des diagnostics disponibles.

Dernière vérification logicielle : `python3 -m pytest -q` — **854 tests réussis** ; compilation Python réussie. Cela atteste la cohérence des chemins logiciels testés, pas la validité du dimensionnement physique.

### Blocage réel constaté

L'audit `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/` rapporte :

- `intake_status = NOT_SURVEYED` ;
- 3 architectures attendues et présentes : A, B et C ;
- 21 contrôles, soit 7 critères par architecture ;
- 21/21 `BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE` ;
- 0 erreur de schéma et 0 architecture manquante ;
- `architecture_selection_authorized = false` ;
- `connection_dimensioning_authorized = false` ;
- `structural_fea_authorized = false` ;
- `fabrication_release = false` et `loading_release = false`.

Chaque fiche est encore `NOT_ASSESSED`. Les mêmes 13 champs manquent dans chaque fiche : `reviewer`, `review_date`, `evidence_references`, puis cinq propriétés pour `access_region` et cinq pour `obstruction_region` (`id`, `source_reference`, `geometry_authority`, `bounds_min_xyz_mm`, `bounds_max_xyz_mm`). Cela représente 273 occurrences de champs manquants sur les 21 fiches. Les régions et leurs bornes ne sont pas à inventer : elles doivent provenir des géométries et enveloppes réellement pertinentes.

Le formulaire de répétabilité `tr24x5_v3_cross_frame_repeatability_input_template_v1.json` reste vide : aucun `campaign_id`, aucun datum, aucune ronde appariée et aucune preuve d'approbation du protocole ne sont fournis. L'audit actuel rapporte `NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN`. Le protocole terrain est une procédure à faire approuver, pas une approbation déjà obtenue.

## 2. Travaux bloquants — ordre d'exécution

### P0 — Constituer les géométries et les preuves d'accès des architectures A/B/C

1. Identifier la révision réellement utilisable des modèles CAO des architectures A/B/C, les profils et pièces finales, les assemblages, fixations, soudures, supports et interfaces. Distinguer explicitement les solides physiques des maquettes topologiques/proxy ; ces dernières ne sont pas une base de dégagement.
2. Pour chacun des 7 critères de chaque architecture, définir l'enveloppe d'accès réelle et l'obstruction qui lui fait face. Les sept critères sont : séquence d'assemblage, accès torche/opérateur, accès outil/contre-clé, inspection visuelle, accès CND, maintenance/démontage et préparation/protection anticorrosion.
3. Renseigner pour les deux régions de chaque fiche : ID stable, référence CAO/procédure, autorité géométrique vérifiée et bornes XYZ min/max dans un repère déclaré. Les bornes doivent contenir tout le volume utile, y compris le balayage complet des outils, pièces, opérateurs ou éléments amovibles lorsque le cas l'exige.
4. Documenter l'outil, le gabarit, l'équipement, la trajectoire ou la procédure concernés. Renseigner un dégagement exigé seulement lorsqu'une exigence traçable existe ; joindre sa source. Ne pas transformer une exigence inconnue en zéro.
5. Documenter la méthode de contrôle, la décision `PASS`/`FAIL`/`NOT_APPLICABLE` (avec justification pour le non-applicable), les références de preuve, le réviseur et la date. Un `PASS` ne peut pas être obtenu par simple remplissage des champs ou par une enveloppe estimée sans base.
6. Relancer `audit_tr24x5_v3_base_foot_access_geometry_v1.py`. Traiter chaque échec. Les volumes AABB ne sont qu'un filtre conservateur : confirmer les cas significatifs par collisions exactes de solides CAO, trajectoires/outils réels et revue de procédé/atelier.

Critère de sortie P0 : les 21 contrôles sont renseignés avec des sources vérifiables, aucun champ obligatoire non justifié, les dégagements sont comparés à des exigences sourcées et les résultats géométriques ambigus ont une revue CAO/processus. Le résultat AABB seul ne libère pas l'architecture.

### P1 — Verrouiller le réseau de datums et la campagne de répétabilité inter-repères

1. Faire approuver formellement `docs/mechanical/tr24x5-v3-paired-cross-frame-field-protocol-v1.md` par l'autorité métrologique avant toute acquisition ; renseigner l'identité de l'approbateur, la preuve, la révision et les horodatages offset-aware.
2. Figer les datums/targets communs, leur matérialisation physique, les conventions des deux repères, la méthode instrumentale, les instruments et certificats, les corrections et les conditions de campagne.
3. Définir une vraie méthode d'appariement (`SYNCHRONIZED_REACQUISITION`, `SAME_CONTROLLED_ENVIRONMENTAL_CYCLE` ou `COMMON_REFERENCE_REACQUISITION`) et un registre de correspondance des rondes locales/globales. Attribuer les `pair_id` et `acquisition_sequence` avant la mesure ; mêmes identifiants et séquences dans les deux campagnes.
4. Réaliser des réacquisitions indépendantes au sens physique de la procédure, pas des lectures ou exports répétés du même instantané. Conserver fichiers natifs, heures, états de montage, opérateur, instruments, conditions environnementales, interventions, reprises et anomalies.
5. Respecter les contrôles de qualité de mesure pour chaque lot. Ne pas mélanger instruments, méthodes, sessions ou conditions gelées différentes dans une même campagne sans décision métrologique documentée.
6. Planifier le nombre de paires avant acquisition. Pour `m` datums 3D, la covariance jointe comporte `6m` coordonnées ; `6m + 1` paires rendent seulement un rang complet mathématiquement possible, sans garantir sa stabilité ni son acceptabilité. Pour le plan additif courant à 17 colonnes, RANSAC rolling-origin sur les trois plis requiert un préfixe de 40 paires et au moins trois blocs futurs de trois paires, soit au moins 49 paires. Cette contrainte logicielle ne remplace pas le calcul de taille d'échantillon métrologique et le besoin final peut être supérieur.
7. Transcrire uniquement les acquisitions réelles dans le gabarit d'entrée, vérifier les paires complètes, l'ordre, la couverture et les preuves ; relancer les analyses.

Critère de sortie P1 : campagne complète, traçable et approuvée, identité physique des datums et appariement démontrés, justification d'indépendance documentée, données natives archivées, diagnostics calculables ou limites explicitement expliquées.

### P2 — Revue métrologique et intégration éventuelle du modèle de covariance

1. Examiner le rang, le déficit de rang, les valeurs propres, le conditionnement, la sensibilité aux préfixes/omissions, les tendances, les ruptures, les dépendances et les changements de régime.
2. Examiner les différences OLS/Huber/RANSAC et les paires à faible poids/non-consensus en revenant aux fichiers natifs. Ne jamais supprimer une paire ou sélectionner RANSAC uniquement parce qu'un RMSE synthétique ou calculé est plus faible.
3. Distinguer répétabilité mesurée et effets systématiques : étalonnage, échelle, datum, remise en place, thermique/environnement, corrections communes. Compléter le registre des sources systématiques, les preuves numériques d'incertitude et les liens de composantes primitives.
4. Vérifier qu'aucune composante aléatoire commune n'est dupliquée dans des blocs déclarés indépendants et qu'aucune source commune locale/global n'est ignorée. Les matrices locales S et S/n ne sont pas, à elles seules, la covariance conjointe entre datums et repères.
5. Décider formellement si la candidate empirique reste `VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION` ou peut être promue comme bloc source unique. Toute promotion exige une révision contrôlée du modèle d'incertitude, une justification de distribution/corrélations et un nouvel audit ; aucune addition automatique n'est faite par l'estimateur.

Critère de sortie P2 : décision signée, référencée et limitée au modèle exact examiné ; chaque source, covariance, correction et relation inter-blocs est justifiée ; les risques de double comptage sont résolus.

### P3 — Fermer les autorisations d'ingénierie

1. Une fois P0 terminé, effectuer la revue d'architecture A/B/C et choisir une architecture avec décision, critères et preuves. Les scripts d'audit ne choisissent pas automatiquement la meilleure option.
2. Finaliser les interfaces et le dimensionnement des liaisons : géométrie finale, boulons/soudures, tolérances, matériaux, séquence d'assemblage, accès inspection et maintenance.
3. Réaliser les calculs structurels/FEA sur géométrie, charges, conditions limites, matériaux, contacts et cas de charge réellement approuvés ; contrôler convergence, sensibilité maillage, marges et modes de défaillance.
4. Traiter fabrication, soudabilité, contrôlabilité, tolérances de fabrication, inspection, montage, sécurité, essais et plan de validation.
5. Définir les essais de charge et d'endurance, instruments, protections, critères d'acceptation, procédure d'arrêt et approbation sécurité avant toute mise en charge.

Critère de sortie P3 : autorisations architecture, dimensionnement, FEA, fabrication et chargement émises séparément par les responsables compétents, chacune liée à une révision de conception et un dossier de preuve.

## 3. Interprétation du banc robuste récemment ajouté

Le banc `run_tr24x5_v3_robust_stress_scenarios_v1.py` et ses résultats JSON/CSV restent strictement synthétiques. Sur l'exemple testé, OLS est légèrement meilleur sur la référence et la dérive quadratique ; Huber/RANSAC ne résolvent pas une mauvaise spécification temporelle. Une perturbation isolée de P35 dans la seule trame portail est mieux tolérée par Huber/RANSAC dans cette réalisation. Un nouvel état de setup bloque le premier pli tant qu'il est absent du préfixe. Ces cas valident des comportements logiciels et des garde-fous ; ils ne sélectionnent aucune méthode pour les mesures réelles.

## 4. Commandes de vérification

```bash
python3 -m pytest -q
python3 -m compileall -q src cad simulation
python3 simulation/experiments/mechanical-design/run_tr24x5_v3_robust_stress_scenarios_v1.py
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py
```

Les deux dernières commandes doivent être exécutées sur des entrées physiques validées pour obtenir des conclusions de terrain. Tant que les gabarits restent vierges, un statut bloqué/incomplet est le résultat attendu et ne doit pas être contourné.
