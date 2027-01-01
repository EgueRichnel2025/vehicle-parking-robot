# Elantra SE 2025 — recoupement du protecteur thermique avant V1

**Date :** 1 janvier 2027  
**Statut :** RELATED_2L_MPI_MANIFOLD_HEAT_PROTECTOR_FOUND_EMISSIONS_AND_VIN_APPLICABILITY_UNRESOLVED  
**Cible de registre :** `front_heat_shield`.

## 1. Résultat

Le candidat historique `28788-BY000` ne correspond pas à la configuration de référence 2.0L atmosphérique : le catalogue 2025 « Exhaust Components » le classe comme écran thermique avant pour 1.6L hybride, 1.6L turbo et 2.0L avec turbo. Il reste donc `not_supported_for_target_variant` et ne doit pas être promu.

Un autre composant, `28525-2J300` (`Protector-Heat`, code de diagramme `28525A`), est répertorié dans le diagramme « Exhaust Manifold / 2.0L - NU PE » du catalogue 2025 Elantra Gas. La ligne précise `2.0L - NU PE / DOHC - MPI / CVT 2WD`, mais ajoute une restriction : groupe moteur ATKINSON, certification LEV-3 SULEV 30 et étiquette d'émissions type Mexico.

La fiche détaillée de `28525-2J300` nomme la pièce `Protector-Heat` / `Heat Shield` et mentionne les Elantra 2021–2026 DOHC-MPI, mais exige la sélection du véhicule pour vérifier le montage exact. Ce recoupement identifie un candidat documentaire lié au collecteur 2.0 MPI ; il ne résout pas l'option d'émissions de l'Elantra SE US ni l'équivalence avec la cible `front_heat_shield` représentée dans le modèle d'inspection.

## 2. Sources

### 2.1 Catalogue HyundaiPartsDeal — collecteur 2025 Elantra Gas

[2025 Elantra Gas — Exhaust Manifold](https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/exhaust_manifold.html)

Le diagramme `2.0L - NU PE` énumère `28525-2J300` comme `Protector-Heat`, code `28525A`. La ligne associe cette référence au moteur 2.0L NU PE DOHC-MPI / CVT 2WD, avec les précisions ATKINSON, LEV-3 SULEV 30 et étiquette Mexico type.

### 2.2 Fiche détaillée de la pièce

[HyundaiPartsDeal — 28525-2J300 Heat Protector](https://www.hyundaipartsdeal.com/genuine/hyundai-protector-heat~28525-2j300.html)

La fiche indique `Protector-Heat`, autre nom `Heat Shield`, code 28525A, et un fitment catalogue 2021–2026 Elantra DOHC-MPI. Elle affiche néanmoins une demande de sélection du véhicule pour confirmer le fit exact.

### 2.3 Catalogue contrastant — écran thermique avant 28788-BY000

[OEM Hyundai Parts — 2025 Elantra Exhaust Components](https://www.oemhyundaiparts.com/v/2025/hyundai/elantra/exhaust--exhaust-components)

Le catalogue classe `28788-BY000` à la position Front pour les 1.6L hybrides, 1.6L turbo et 2.0L avec turbo. Cette entrée ne soutient donc pas cette référence pour le 2.0L atmosphérique sans turbo de la SE.

## 3. Intégration dans le registre

Le générateur ajoute une entrée `supplemental_catalog_evidence` à `front_heat_shield`, sans remplacer ni réécrire le candidat historique :

- `28788-BY000` demeure présent avec son état source `not_supported_for_target_variant` ;
- `28525-2J300` est conservé comme référence documentaire complémentaire du diagramme collecteur 2.0L NU PE ;
- l'état de cette référence reste `CONDITIONAL_2L_MPI_MANIFOLD_CATALOG_REFERENCE_EMISSIONS_AND_VIN_UNRESOLVED` ;
- aucune référence n'est promue comme pièce installée ou OEM candidate de la cible.

## 4. Limites

- L'option d'émissions et l'étiquette réelle du véhicule candidat ne sont pas confirmées.
- Le groupe moteur ATKINSON / SULEV 30 / Mexico type ne doit pas être assimilé automatiquement à la SE US étudiée.
- Le lien de `28525-2J300` avec le diagramme de collecteur ne prouve pas que cette pièce est identique à l'écran thermique avant abstrait dans le rapport de soubassement.
- Aucun VIN, usine, date de production ou numéro de série n'est confirmé.
- Aucun dessin coté, contour, épaisseur, coordonnées, montage installé, matériau ou caractéristique thermique n'est déduit.
- Le catalogue ne valide ni dégagement robot, ni support mécanique, ni corridor d'insertion.

`front_heat_shield` reste `NOT_INSPECTED` avec `geometry_authority=NONE` et sans mesure physique.

## 5. Décision projet

Le candidat `28788-BY000` reste non soutenu pour la variante 2.0L atmosphérique. `28525-2J300` constitue une piste documentaire plus pertinente pour le groupe collecteur 2.0 MPI, mais sa restriction d'émissions et son identité vis-à-vis de la cible ne sont pas résolues. Aucune pièce n'est sélectionnée ou considérée comme installée.

`VEH-02` reste `PARTIAL`, `VEH-001/002` restent `MISSING`, et `VEH-04`, `ROB-02` ainsi que `MOB-01` restent `BLOCKED`.
