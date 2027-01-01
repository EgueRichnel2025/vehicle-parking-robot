<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Registre de revue sémantique et d'autorité des sources glTF — v1

**Date :** 1 janvier 2027  
**Tâche :** P0-04  
**Statut :** HUMAN_REVIEW_WORKSHEET_ONLY_NOT_COLLISION_QUALIFICATION

## Objet et périmètre

Le gate topologique précédent permet à 2 270 acteurs issus de 24 exports de poursuivre vers une revue sémantique. Il n'a établi ni leur identité physique, ni leur origine OEM, ni leur rôle dans l'assemblage. Ce livrable crée un registre séparé qui permet à un relecteur de documenter ces informations avec des références de preuve explicites.

Le registre reprend exactement les 2 270 identités de cad_gltf_semantic_review_queue_v1.csv. Chaque ligne conserve son chemin source, son SHA-256, ses références de nœuds/maillages, ses métriques topologiques et ses drapeaux de collision d'origine. Quatorze champs dédiés à la revue sont ajoutés. Toutes les lignes commencent avec semantic_review_status=NOT_REVIEWED, semantic_identity_status=UNVERIFIED et semantic_role=UNCLASSIFIED.

**Aucune classification n'est déduite des noms d'objets, chemins de nœuds, noms de maillages, dimensions de bounding box ou conventions de nommage.** Ces chaînes sont conservées comme identifiants d'audit uniquement.

## États et vocabulaire de revue

| Champ | Valeurs autorisées | Signification |
|---|---|---|
| semantic_review_status | NOT_REVIEWED, IN_PROGRESS, REVIEWED_BLOCKED, REVIEWED_COMPLETE | Avancement de la revue humaine. |
| semantic_identity_status | UNVERIFIED, IDENTIFIED, AMBIGUOUS | Certitude sur l'identité réelle de l'objet. |
| semantic_role | UNCLASSIFIED, OEM_COMPONENT, DERIVED_DESIGN_GEOMETRY, VEHICLE_ENVELOPE, DISPLAY_ONLY, REFERENCE_ONLY, UNKNOWN | Rôle établi par le relecteur, jamais inféré automatiquement. |
| source_authority_status | UNVERIFIED, PRIMARY_SOURCE_VERIFIED, SECONDARY_SOURCE_VERIFIED, CONFLICTED, NOT_APPLICABLE | Niveau d'autorité documentaire de la source. |
| geometry_scope_status | UNASSESSED, PHYSICAL_BOUNDARY_CONFIRMED, DISPLAY_GEOMETRY_ONLY, UNKNOWN | Ce que la géométrie représente effectivement. |
| interaction_relevance | UNASSESSED, RELEVANT, NOT_RELEVANT, UNKNOWN | Pertinence pour l'interaction physique / le contact étudié. |
| dimension_evidence_status | UNVERIFIED, VERIFIED_PRIMARY, VERIFIED_SECONDARY, PARTIAL, NOT_REQUIRED | Qualité des preuves dimensionnelles. |
| proxy_study_disposition | NOT_ASSESSED, ELIGIBLE_FOR_SEPARATE_PROXY_STUDY, NO_PROXY_STUDY, HOLD | Décision sur la possibilité d'ouvrir une étude distincte de proxy. |

reviewer_id identifie la personne ou l'équipe responsable ; reviewed_at_utc doit être une date ISO 8601 avec fuseau UTC (Z ou +00:00). Les références de source et de dimensions doivent pointer vers un document, un fichier ou une URL consultable ; source_revision doit permettre d'identifier l'édition utilisée. review_notes explique notamment les cas bloqués et les valeurs déclarées non applicables.

Les références suivent un format de localisation contrôlé : chemin relatif au dépôt (sans segment de traversée, chemin absolu ni antislash), éventuellement avec fragment de page, ou URL HTTP(S) avec hôte valide. Les schémas actifs tels que javascript:, les URL file:, les identifiants contenant des espaces et les URL avec identifiants utilisateur/mot de passe sont rejetés. Ce contrôle vérifie uniquement la syntaxe et la forme du localisateur : il ne télécharge pas la ressource, ne garantit pas que le fichier existe, que l'URL est accessible, que le document est authentique, ni que son contenu est primaire ou applicable. Ces conclusions restent à la charge du relecteur et doivent être justifiées par source_revision et review_notes. L'audit distingue les références présentes, les localisateurs syntaxiquement valides et les références invalides.

## Règles de validation

- NOT_REVIEWED est l'état initial ; les champs restent conservateurs et les références de preuve restent vides.
- IN_PROGRESS exige un relecteur, mais aucune date de clôture.
- REVIEWED_BLOCKED exige un relecteur, une date UTC et une explication.
- NOT_REVIEWED doit conserver exactement les valeurs initiales des champs de revue : un rôle ou une référence renseignés sans changer l'état est rejeté.
- REVIEWED_COMPLETE exige une identité identifiée, un rôle classé, une autorité de source résolue, un statut de périmètre géométrique, une décision de pertinence, un statut de preuves dimensionnelles et une décision sur l'étude de proxy.
- Une autorité primaire ou secondaire déclarée vérifiée exige une référence documentaire et une révision précises. Le rôle OEM_COMPONENT exige une autorité primaire ; DERIVED_DESIGN_GEOMETRY et VEHICLE_ENVELOPE exigent une autorité primaire ou secondaire vérifiée.
- NOT_APPLICABLE n'est accepté que pour DISPLAY_ONLY ou REFERENCE_ONLY, avec une justification dans les notes.
- PHYSICAL_BOUNDARY_CONFIRMED exige une identité identifiée, un rôle compatible avec une frontière physique, une autorité primaire, une révision, ainsi qu'une preuve dimensionnelle primaire référencée.
- DISPLAY_GEOMETRY_ONLY ne peut pas être déclaré pertinent pour l'interaction physique.
- ELIGIBLE_FOR_SEPARATE_PROXY_STUDY exige un rôle OEM_COMPONENT, DERIVED_DESIGN_GEOMETRY ou VEHICLE_ENVELOPE, une revue complète, une source primaire et sa révision, une frontière physique confirmée, une interaction pertinente, ainsi qu'une preuve dimensionnelle primaire référencée.
- Toute ligne conserve collision_qualified=False et mujoco_collision_enabled=False. Le statut ELIGIBLE_FOR_SEPARATE_PROXY_STUDY **n'est pas** une qualification de collision, une autorisation de contact MuJoCo ou un feu vert mécanique. Il signifie uniquement qu'une étude ultérieure et indépendante de proxy peut être ouverte.

Aucun champ de ce registre ne permet d'établir une masse, un matériau, une tolérance, un effort, une dimension non documentée, un ajustement au véhicule, une pièce installée ou une performance physique.

## Génération et validation

Depuis la racine du dépôt, générer le registre initial :

    python simulation/experiments/scenes/audit_cad_gltf_semantic_review_register_v1.py

La génération refuse d'écraser un registre déjà présent afin de protéger les annotations humaines. L'option --force-recreate remplace explicitement le fichier et détruit ses annotations ; elle ne doit donc pas être utilisée pour une mise à jour courante.

Après édition manuelle du CSV, valider sans le modifier :

    python simulation/experiments/scenes/audit_cad_gltf_semantic_review_register_v1.py --validate-register simulation/results/cad_gltf_semantic_review_register_v1/cad_gltf_semantic_review_register_v1.csv --source-queue simulation/results/cad_gltf_topology_review_gate_v1/cad_gltf_semantic_review_queue_v1.csv --audit-output simulation/results/cad_gltf_semantic_review_register_v1/cad_gltf_semantic_review_register_audit_v1.json

Le validateur contrôle les colonnes, les valeurs autorisées, les identités dupliquées, les horodatages, les références nécessaires, la cohérence entre rôle et autorité de source, les prérequis de frontière physique et les invariants de collision.

Il rapproche aussi chaque ligne du registre de la file topologique de référence cad_gltf_semantic_review_queue_v1.csv : identité (source, actor_id), ensemble des acteurs, et toutes les colonnes d'origine (empreinte SHA-256, politique de repère, chemins/nœuds/maillages, métriques topologiques, décision du gate et indicateurs de collision). L'ordre des lignes et des colonnes est sans importance. Un SHA-256 canonique du contenu source initial est enregistré dans le résumé JSON ; il détecte également une modification coordonnée de la file et du registre. Une ligne ajoutée/supprimée, un doublon, une colonne d'origine manquante, un champ source modifié ou une empreinte de référence manquante/altérée déclenche SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT et un code de sortie non nul. Les annotations de revue ne sont jamais réécrites.

Par défaut, le fichier source est le fichier topologique versionné dans le dépôt. Un autre fichier de référence peut être fourni avec --source-queue. Le JSON d'audit expose les répartitions par état, identité, rôle, autorité, périmètre et qualité dimensionnelle, le nombre de revues complètes valides (celles sans blocker) et leur taux d'achèvement, le nombre de sources, les références documentaires disponibles, les frontières physiques déclarées, les écarts de rapprochement et les motifs de blocage. Le validateur ne corrige pas automatiquement les données et ne modifie pas le registre.

## Livrables versionnés et état initial

Dans simulation/results/cad_gltf_semantic_review_register_v1/ :

- cad_gltf_semantic_review_register_v1.csv — registre de 2 270 acteurs ;
- cad_gltf_semantic_review_register_v1.json — résumé, SHA-256 brut et empreinte canonique du contenu de la file source initiale ;
- cad_gltf_semantic_review_register_audit_v1.json — audit sémantique et rapprochement de provenance contre la file topologique de référence.

Résultat initial : 2 270/2 270 lignes NOT_REVIEWED, 2 270 identités uniques, 24 sources, rapprochement des 2 270 identités et de toutes les colonnes d'origine réussi, aucune annotation sémantique préremplie, taux d'achèvement 0 %, zéro collision qualifiée, zéro collision MuJoCo activée et zéro blocage de validation. Le fichier de revue reste à compléter par une personne disposant des sources justificatives.

P0-04 reste **PARTIAL**. Le registre améliore la traçabilité et prépare une revue humaine ; il ne valide pas les autorités documentaires, les géométries physiques, les proxies, les contacts, les efforts, ni l'intégration dynamique.
