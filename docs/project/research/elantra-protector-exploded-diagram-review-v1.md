# Elantra SE 2025 — revue du diagramme éclaté du Protector 21591-2J000 V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_EXPLODED_DIAGRAM_CALL_OUT_REVIEWED_INSTALLED_ROLE_UNRESOLVED  
**Référence :** `21591-2J000` — `Protector`, code de diagramme `21097`.

## 1. Résultat visuel

La fiche de catalogue dédiée au `21591-2J000` expose une illustration éclatée qui contient le repère `21097`. Dans le même panneau d'assemblage, le schéma représente aussi l'ensemble de carter d'huile `21510`. La nomenclature 2025 Elantra Gas relie le code `21097` au numéro `21591-2J000`, libellé `Protector`, pour l'option 2.0L NU PE / DOHC-MPI / CVT 2WD.

Cette illustration apporte un recoupement visuel : le `Protector` appartient au groupe éclaté `Belt Cover & Oil Pan` et y figure comme pièce distincte. Elle ne permet toutefois pas de conclure à son point de montage exact, à l'organe effectivement protégé, ni à l'équivalence avec une protection de carter/sump guard. Un diagramme éclaté sépare volontairement les éléments ; la position graphique d'un repère n'est pas une coordonnée d'installation.

## 2. Références

- Page catalogue 2025 : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/belt_cover_oil_pan.html
- Fiche pièce : https://www.hyundaipartsdeal.com/genuine/hyundai-protector~21591-2j000.html
- Illustration éclatée de la fiche : https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/large/2fead23d7ecef0add3f4f544ea193342/7f9f7cf685dd398dd450339bffa1d67d.png

Sur la nomenclature 2025, le code `21097` et le numéro `21591-2J000` sont listés sous `Protector`, avec fitment `2.0L - NU PE.. DOHC - MPI.. CVT 2WD`. Le diagramme affiche le repère `21097` et, dans le même panneau d'ensemble éclaté, le carter d'huile `21510`. La fiche dédiée appelle toujours la pièce simplement `Protector`, donne une plage Elantra 2021–2026 / DOHC-MPI et demande de sélectionner le véhicule pour confirmer l'ajustement.

## 3. Ce que le diagramme ne prouve pas

- Il ne s'agit pas d'une photographie du dessous d'un véhicule assemblé.
- Le diagramme n'est pas une vue cotée ; aucune dimension, épaisseur, matière ou tolérance ne peut en être extraite.
- Le regroupement visuel dans un diagramme de pièces ne suffit pas à établir le composant protégé ou le mécanisme de fixation.
- Il ne confirme pas la présence de la pièce sur le véhicule candidat ni l'applicabilité exacte au VIN, à l'usine et à la date de production.
- Il ne permet pas de tracer l'enveloppe de la pièce ou de l'intégrer au proxy du soubassement.

La source est un diagramme de catalogue secondaire. Le dépôt conserve seulement la référence URL et le repère ; aucune image n'est copiée. Les droits de redistribution ne sont pas enregistrés, l'usage métrique est exclu et l'autorité géométrique demeure `NONE`.

## 4. Classification retenue

Le registre conserve `21591-2J000` dans `related_catalog_references` de la cible historique `front_engine_sump_guard`, avec le statut `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED`. Une sous-fiche `exploded_diagram_reference` décrit le callout `21097`, le contexte du panneau éclaté et les limites.

La recherche renforce l'intérêt de vérifier cette pièce dans un EPC/Shop Manual Hyundai authentifié, mais ne permet pas de la promouvoir en `oem_part_candidates`. Le compteur `targets_without_oem_part_candidate` reste à `front_engine_sump_guard`.

## 5. Décision d'ingénierie

Aucune géométrie, coordonnée, dimension, matériau, épaisseur, charge, attache, surface de contact ou jeu n'est ajoutée. Les 25 cibles restent `NOT_INSPECTED`, avec `geometry_authority=NONE`; `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.


## 6. Revue visuelle détaillée du repère 21097

L'ouverture directe de l'illustration confirme que `21510` étiquette l'ensemble carter d'huile et que `21097` pointe vers un composant distinct dessiné à proximité dans le même panneau éclaté. Les callouts `1140EM` et `1140FX` sont également visibles dans cette vue ; aucune relation de fixation directe entre ces vis et le Protector n'est affirmée. La disposition d'un diagramme éclaté ne donne pas l'emplacement assemblé. Les pages secondaires Elantra US Alabama made 2022 et 2023 conservent par ailleurs le numéro `21591-2J000` sous `Protector` / PNC `21097`, sans établir la finition/VIN 2025. Détails : `docs/project/research/elantra-protector-diagram-detail-review-v1.md`.
