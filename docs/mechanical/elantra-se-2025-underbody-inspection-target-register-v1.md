# Elantra SE 2025 — registre des cibles d'inspection du soubassement V1

**Date :** 1 janvier 2027
**Statut :** INSPECTION_PLAN_ONLY_NOT_PHYSICAL_INVENTORY
**Source :** cad/reports/robot/underbody_component_collision_report_v1_1.json
**Objectif :** préparer la campagne qui alimentera le modèle de capture physique VEH-001/VEH-002, sans promouvoir les volumes paramétriques existants en observations.

## 1. Résultat

Le registre automatisé liste les 25 cibles nommées par le rapport de soubassement. Il conserve les familles de composants, groupes d'assemblage, références d'identité déclarées par le rapport, candidats de numéros de pièce et références photographiques. Il ajoute pour chaque cible un état NOT_INSPECTED, une autorité géométrique NONE et des questions d'inspection propres à sa famille.

Le registre est une liste de tâches de terrain ; il n'est ni une nomenclature physique, ni une liste confirmée de pièces installées, ni une source de géométrie. Le générateur ne copie pas les champs centerline, radius_mm, shape, les coordonnées, ou toute autre dimension du rapport source. Les mesures restent absentes jusqu'à l'observation d'un exemplaire identifié ou à la réception d'une source OEM contrôlée.

## 2. Fichiers et régénération

- Générateur : cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py
- Registre : cad/reports/vehicle/elantra_se_2025_underbody_inspection_target_register_v1.json
- Rapport géométrique source : cad/reports/robot/underbody_component_collision_report_v1_1.json
- Tests : tests/test_elantra_underbody_inspection_target_register_v1.py

Commande depuis la racine du dépôt :

    python3 cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py

Le générateur lit les métadonnées d'identité et de provenance du rapport source, puis vérifie les chemins de photos avec l'index Git. Il signale séparément un fichier suivi par Git mais non matérialisé dans le sparse-checkout. Il ne modifie pas le rapport source et n'ouvre ni ne modifie les scènes Blender.

## 3. Points d'audit à résoudre avant la campagne

Le registre et la recherche complémentaire docs/project/research/elantra-underbody-source-reference-resolution-v1.md ont maintenant localisé les trois références de source manquantes. Le générateur les classe REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED : la référence documentaire existe, mais elle ne confirme ni la compatibilité VIN/build ni une géométrie installée. Aucune des trois n'a une autorité géométrique.

| Point | Constat | Traitement |
|---|---|---|
| Sources d'identité | Trois clés initialement absentes du bloc source du rapport sont maintenant liées à des références documentaires secondaires ; le compteur de clés sans source retrouvée est à zéro, mais les trois références restent à portée limitée. | Garder l'applicabilité build à confirmer. Les deux caches latéraux sont annotés « Korea built, without N » ; la référence de traverse de torsion est un candidat pour Elantra à essieu torsion, pas une preuve pour le VIN exact. |
| Photos non référencées | Trois cibles n'ont toujours aucune photo locale référencée. Des liens externes (annonce Copart SE 2025, éclaté de pièces d'échappement, illustration de traverse CN7 et galerie de traverse déposée) sont catalogués séparément, sans être assimilés à des photos d'inspection acceptées. | Garder les cibles sans photo tant que les images n'ont pas été examinées, que la visibilité de la pièce n'est pas établie et que les droits de réutilisation ne sont pas clarifiés. Voir docs/project/research/elantra-underbody-missing-visual-references-v1.md. |
| Candidats de pièce absents / apparentés | Des candidats secondaires sont maintenant recensés pour front_steering_rack (56531-AA000, 56500-AA000) et front_stabilizer_bar (54810-AA000). La cible front_engine_sump_guard reste sans candidat équivalent ; 29110-AA000 est seulement un cache inférieur avant apparenté avec restriction « Korea built ». | Conserver les candidats avec applicabilité VIN non vérifiée ; identifier les pièces exactes par EPC/build ou relevé contrôlé. Ne pas assimiler le cache inférieur au sump guard hypothétique. Voir docs/project/research/elantra-underbody-remaining-part-candidates-v1.md. | Les variantes d’échappement 2.0L et les références d’écrans thermiques ont également été recoupées sans arbitrage des émissions/usine ; voir docs/project/research/elantra-exhaust-variant-catalog-crosscheck-v1.md.
| Photos dans le sparse-checkout | Trois ressources image distinctes sont suivies dans Git mais ne sont pas matérialisées dans la copie de travail actuelle. | Récupérer les fichiers via le chemin contrôlé avant revue visuelle ; ne pas confondre non-matérialisation locale et absence du dépôt. |

Les références visuelles externes (schémas, éclatés, annonces et photographies de pièces déposées) sont séparées des photos physiques locales et ne réduisent pas le compteur de cibles sans photo. Elles restent des liens non redistribuables et sans autorité géométrique. Les candidats de pièce conservés par le registre gardent leur provenance et leurs états de fitment. Les nouvelles références de catalogue secondaire portent explicitement exact_build_fitment_confirmed=false et geometry_authority=NONE. Un statut qui correspond à une famille/variante ne prouve pas l'identité exacte du composant installé, sa géométrie ni ses coordonnées. Un SOURCE_RECORD_PRESENT ou REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED ne donne pas d'autorité géométrique.

## 4. Utilisation pendant le relevé

Pour chaque cible :

1. Confirmer sa présence sur le véhicule physique, sa position réelle et son identité ; photographier le marquage ou la preuve OEM correspondante.
2. Consigner le marché, le build, les options, la date de production et l'état de mesure auxquels l'observation s'applique.
3. Matérialiser le repère physique selon elantra-se-2025-underbody-metrology-capture-v1.md.
4. Définir les caractéristiques à relever : points XYZ, dimensions réelles/projetées, enveloppe/scanner, zones masquées, relations avec les éléments adjacents et accès de service.
5. Décrire méthode, instrument, calibration, répétitions, incertitude, datums et preuves pour chaque caractéristique.
6. Laisser les zones inaccessibles en unknown_not_accessible ou not_measured, avec raison ; ne pas interpoler les volumes manquants depuis les maillages proxy.
7. Faire examiner indépendamment le dossier avant tout transfert de géométrie vers une scène maître ou une analyse de dégagement.

Les questions par famille sont des aides de relevé, pas des consignes de démontage. Aucune pièce ne doit être desserrée/déposée, et aucune mesure ne justifie de placer une personne sous un véhicule insuffisamment sécurisé.

## 5. Limites et portes

Le rapport source affirme lui-même que les empreintes et sections des composants sont provisoires et que les schémas de service établissent une topologie, pas les dimensions numériques utilisées. Le registre ne réduit donc aucune incertitude de géométrie.

- VEH-02 reste PARTIAL : scène et familles de composants existent, mais la géométrie as-built n'est pas acquise.
- VEH-001 et VEH-002 restent MISSING : aucune géométrie contrôlée ou mesure installée n'est acceptée.
- VEH-04 reste BLOCKED : aucun corridor continu d'insertion avec incertitudes et tolérances n'est prouvé.
- ROB-02 et MOB-01 restent BLOCKED.

Aucun chiffre de géométrie, matière, charge, capacité d'appui ou dégagement physique n'est ajouté. Aucun contact robot-véhicule, levage chargé, fabrication ou exploitation n'est autorisé par ce registre.


## 28. Complément — distinction entre cache inférieur avant et carter d'huile (1 janvier 2027)

Le recoupement de catalogues décrit dans `docs/project/research/elantra-front-under-cover-catalog-crosscheck-v1.md` confirme la nomenclature `29110-AA000` comme `Panel Assy-Under Cover` pour une option 2.0L NU PE / DOHC-MPI dans le catalogue 2025 Elantra Gas ; la route SE 2.0L le décrit aussi comme un `Radiator Support Splash Shield / Under Cover` avant, avec restriction Korea-built. La fiche de référence reste liée à `front_engine_sump_guard` sous `related_catalog_references` uniquement.

Le numéro distinct `21510-2J150` est catalogué comme `Oil Pan` pour une application 2.0L à partir du 4 décembre 2024. Cette distinction ne prouve ni un sump guard autonome, ni le montage de 29110-AA000 sur le véhicule candidat. En conséquence, 29110-AA000 n'est pas promu dans `oem_part_candidates`, `front_engine_sump_guard` demeure la seule cible sans candidat OEM, et les 25 cibles restent `NOT_INSPECTED`, sans mesures ni autorité géométrique. `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.


## 29. Complément — référence conditionnelle « Protector » 21591-2J000 (1 janvier 2027)

Le catalogue `Belt Cover & Oil Pan` du 2025 Elantra Gas liste `21591-2J000` (`Protector`, code 21097) pour `2.0L - NU PE / DOHC - MPI / CVT 2WD`. La fiche dédiée du numéro indique Elantra 2021–2026 / DOHC-MPI, mais exige de sélectionner le véhicule pour confirmer le fitment. Le même catalogue associe `21591-2M800` à la variante 1.6L GAMMA II / DOHC-TCI/GDI / DCT.

Le libellé est uniquement `Protector` ; aucune des pages consultées ne donne l'organe protégé ou l'emplacement exact. `21591-2J000` est donc enregistré sous `related_catalog_references` de `front_engine_sump_guard` avec le statut `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED`, et non comme candidat OEM équivalent confirmé. Les 25 cibles restent `NOT_INSPECTED`, sans mesures ni autorité géométrique. `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`. Détails : `docs/project/research/elantra-oil-pan-protector-part-crosscheck-v1.md`.


## 30. Complément — revue du diagramme éclaté du Protector 21591-2J000 (1 janvier 2027)

La fiche catalogue du `21591-2J000` présente le repère `21097` comme élément distinct dans le même panneau éclaté que le carter d'huile `21510`. Cette illustration renforce le lien documentaire avec le groupe `Belt Cover & Oil Pan`, mais ne décrit ni le point de montage, ni l'organe protégé, ni une équivalence avec `front_engine_sump_guard`. Elle n'est pas cotée et n'a aucune autorité géométrique. Le registre conserve le lien et le repère uniquement, sans copier l'image, sans usage métrique et sans redistribution. `21591-2J000` reste `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED`. Les 25 cibles restent `NOT_INSPECTED`; `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/project/research/elantra-protector-exploded-diagram-review-v1.md`.


## 31. Complément — observation détaillée du dessin 21097 / 21591-2J000 (1 janvier 2027)

La revue du rendu complet du catalogue montre `21097` comme repère d'un composant distinct dessiné près de l'ensemble carter d'huile `21510` dans le même panneau éclaté. Les libellés `1140EM` et `1140FX` apparaissent également dans cette vue, mais aucune relation de fixation directe avec le Protector n'est établie. Les catalogues 2022 et 2023 Elantra US Alabama made listent aussi `21591-2J000` sous `Protector` / `21097`, ce qui renforce la continuité de nomenclature sans prouver le build ou l'installation du véhicule 2025 étudié.

Le repère reste `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED` : organe protégé et fonction exacte non résolus. Aucune image n'est copiée ; aucune cote, géométrie, matière, charge ou fixation n'est extraite. Les 25 cibles restent `NOT_INSPECTED` avec `geometry_authority=NONE`; `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/project/research/elantra-protector-diagram-detail-review-v1.md`.


## 32. Complément — confirmation de l'architecture arrière SE 2025 (1 janvier 2027)

Hyundai USA confirme dans sa table officielle de comparaison que la finition SE 2025 US dispose d'un essieu arrière à poutre de torsion couplée ; la suspension multibras n'est pas disponible sur cette finition et reste réservée à N Line. La même colonne SE indique un moteur 2,0 L MPI et une transmission IVT. Un catalogue secondaire filtré sur 2025 Elantra SE 2.0L L4 Gas liste 55101-AAHY0 comme Axle Beam, description « Elantra. Torsion axle, from 08/07/2023. »

La famille d'architecture arrière est donc confirmée pour la finition publiée SE. Le numéro 55101-AAHY0 reste un candidat de catalogue sans confirmation VIN/build/plant ; le montage exact, les dimensions, sections, coordonnées, matière et capacité structurale demeurent inconnus. rear_torsion_beam reste NOT_INSPECTED avec geometry_authority=NONE, sans photo d'installation acceptée ni mesure physique. Aucun statut de support, contact, levage ou dégagement n'est modifié. Détails : docs/project/research/elantra-se-2025-rear-suspension-configuration-crosscheck-v1.md.


## 33. Complément — confirmation de l'architecture de suspension avant SE 2025 (1 janvier 2027)

Hyundai USA indique pour l'Elantra SE 2025 une suspension avant MacPherson avec ressorts hélicoïdaux et une barre stabilisatrice avant de série. Le catalogue secondaire filtré sur 2025 Elantra SE 2.0L L4 Gas recense `54810-AA000` comme `Bar Assy-FR Stabilizer`, en position avant et pour l'application 2.0L sans suspension arrière multibras. Un second catalogue Hyundai de pièces présente la même référence sur une route filtrée SE 2.0L.

La famille de suspension avant est donc confirmée pour la finition publiée SE ; `54810-AA000` reste un candidat catalogue, non une pièce identifiée sur le véhicule physique. Le VIN, l'usine, la date de production, la supersession et l'installation réelle ne sont pas confirmés. La référence ne fournit ni géométrie installée, ni coordonnées, ni dimensions, ni matière, ni capacité structurale. `front_stabilizer_bar` reste `NOT_INSPECTED`, avec `geometry_authority=NONE` et sans mesure physique nouvelle. Aucune autorité de contact, support, levage ou dégagement n'est ajoutée.

Détails et limites : `docs/project/research/elantra-se-2025-front-suspension-configuration-crosscheck-v1.md`.


## 34. Complément — protecteur thermique du collecteur 2.0 MPI et variante avant (1 janvier 2027)

Le catalogue 2025 Exhaust Components classe `28788-BY000` comme écran thermique avant pour 1.6L hybride, 1.6L turbo et 2.0L avec turbo ; il ne soutient donc pas cette référence pour la SE 2.0L atmosphérique. Un autre composant, `28525-2J300` (`Protector-Heat`, code 28525A), apparaît dans le diagramme du collecteur `2.0L - NU PE` et est associé à `2.0L - NU PE / DOHC - MPI / CVT 2WD`. La même ligne limite toutefois l'application à un groupe moteur ATKINSON, LEV-3 SULEV 30, étiquette Mexico type. Sa fiche produit détaillée mentionne les Elantra 2021–2026 DOHC-MPI mais demande la sélection du véhicule pour confirmer le fit exact.

`28525-2J300` est donc ajouté à `front_heat_shield` sous `supplemental_catalog_evidence` uniquement. Il n'est pas promu comme pièce installée ni comme candidat équivalent à la cible : l'option d'émissions de la SE US et l'équivalence avec l'écran avant du rapport restent inconnues. Le candidat historique `28788-BY000` reste `not_supported_for_target_variant`. `front_heat_shield` demeure `NOT_INSPECTED`, `geometry_authority=NONE`, sans mesure ni cote nouvelle. Détails : `docs/project/research/elantra-front-exhaust-heat-protector-variant-crosscheck-v1.md`.
