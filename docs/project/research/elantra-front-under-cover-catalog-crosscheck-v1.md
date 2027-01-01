# Elantra SE 2025 — distinction catalogue entre cache inférieur avant et carter d'huile V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_CATALOG_CROSSCHECKED_COMPONENT_IDENTITY_AND_VIN_FITMENT_UNRESOLVED  
**Cible concernée :** `front_engine_sump_guard` (nom historique d'une enveloppe proxy, pas une pièce identifiée).

## 1. Résultat

Le recoupement confirme qu'un catalogue de pièces 2025 distingue une pièce `29110-AA000` nommée `Panel Assy-Under Cover` pour une option 2.0L NU PE / DOHC-MPI. Une page de catalogue filtrée sur l'Elantra SE 2025 2.0L classe le même numéro comme `Radiator Support Splash Shield / Under Cover`, en position avant, avec restriction `without N, Korea built`.

Un catalogue moteur distinct liste `21510-2J150` comme `Oil Pan` pour le 2.0L à partir du 4 décembre 2024. Les références 29110-AA000 et 21510-2J150 désignent donc des lignes de catalogue différentes : le panneau inférieur avant ne doit pas être renommé « carter d'huile », et le carter d'huile ne doit pas être pris pour une protection inférieure.

Ce recoupement ne prouve ni l'existence d'une protection de carter séparée, ni l'équivalence entre `29110-AA000` et l'enveloppe proxy `front_engine_sump_guard`, ni l'installation de 29110-AA000 sur le véhicule candidat.

## 2. Références consultées

### 2.1 Catalogue 2025 Elantra Gas — Under Cover

[HyundaiPartsDeal — 2025 Elantra Gas, Engine / Under Cover](https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/under_cover.html)

La page présente deux diagrammes de la catégorie `UNDER COVER`. Dans la liste, elle donne :

- `29110-AA000` — `Panel Assy-Under Cover` ;
- note `VEHICLE PACKAGE - SPORTS` ;
- options moteur `2.0L - NU PE` et `DOHC - MPI` ;
- `29110-AA500` — même libellé de catégorie, mais option 1.6L GAMMA II / DOHC-TCI/GDI.

Cette distinction permet de ne pas confondre les numéros moteur 2.0 MPI et 1.6 turbo/GDI. La route générale « 2025 Elantra Gas » et la note de package restent toutefois insuffisantes pour confirmer le VIN, la finition SE exacte, la date de production, l'usine et la pièce réellement montée.

### 2.2 Catalogue filtré 2025 Elantra SE 2.0L — Radiator Support

[OEM Parts Online — 2025 Elantra SE 2.0L, Radiator Support](https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--radiator-support)

La page donne `29110-AA000` comme `Radiator Support Splash Shield`, avec le libellé `Under Cover`, position avant et restriction `without N, Korea built`. La route de catalogue est filtrée sur SE 2.0L, mais le filtre de catalogue n'est pas une vérification EPC par VIN ; l'usine réelle du véhicule candidat n'est pas établie.

[Hyundai Wholesale Direct — fiche 29110-AA000](https://www.hyundaiwholesaledirect.com/parts/hyundai-hyundai-under-cover-online-hyundai-wholesale-direct-29110aa000) donne également les autres noms `Under Cover` / `Panel Assembly Under Cover` et la position `Front`. Cette fiche secondaire mentionne explicitement la restriction Korea-built, sans N et sans N Line. Elle est corroborative sur la nomenclature, pas sur l'installation effective.

### 2.3 Catalogue distinct du carter d'huile moteur

[Hyundai OEM Part — 2025 Elantra, Oil Pan](https://www.hyundaioempart.com/v/2025/hyundai/elantra/engine--oil-pan)

La liste moteur identifie `21510-2J150` comme `Oil Pan`, application 2.0L à partir du 4 décembre 2024, avec capteur de niveau d'huile et bouchon/joint de vidange inclus dans la description catalogue. La page est un catalogue secondaire et demande une confirmation de compatibilité véhicule.

La distinction des catégories et numéros est utile pour l'identité documentaire. Elle ne démontre pas par elle-même qu'aucun autre écran, cache ou carter de protection n'existe autour du carter d'huile.

## 3. Conséquence pour le registre d'inspection

Le générateur attache maintenant ces résultats sous `related_catalog_references` de `front_engine_sump_guard`, sans ajouter `29110-AA000` à `oem_part_candidates`. La fiche conserve :

- le numéro et le nom de catalogue de 29110-AA000 ;
- les deux recoupements de nomenclature/variante ;
- la référence de distinction 21510-2J150 (`Oil Pan`) ;
- les réserves VIN/usine et l'absence d'autorité géométrique.

Le compteur `targets_without_oem_part_candidate` reste donc à `front_engine_sump_guard`. Le nom de cette cible est un identifiant hérité du rapport proxy ; ce n'est pas la preuve qu'une pièce de série de ce nom existe sur le véhicule.

## 4. Limites et décision

- Ne pas assimiler `29110-AA000` à un sump guard ou à un carter d'huile.
- Ne pas conclure que `29110-AA000` est monté sur l'exemplaire exact ; son indication Korea-built reste non résolue.
- Ne pas inférer les limites du panneau, les fixations, l'épaisseur, le matériau, les hauteurs, les coordonnées ou une enveloppe depuis les pages ou diagrammes de catalogue.
- Ne pas changer les 25 cibles source, leurs états `NOT_INSPECTED`, leurs mesures vides ou leur autorité géométrique `NONE`.
- `VEH-02` reste `PARTIAL`; `VEH-001`/`VEH-002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.

Une preuve supplémentaire nécessiterait un EPC Hyundai authentifié pour le VIN/build exact ou l'inspection physique avec marquage et preuve de provenance. Aucune décision de contact, de support, de levage, de fabrication ou de dégagement ne découle de ce recoupement.


## 5. Piste complémentaire — Protector 21591-2J000

Le catalogue 2025 Elantra Gas / `Belt Cover & Oil Pan` liste aussi `21591-2J000` (`Protector`, code 21097) pour l'option `2.0L - NU PE / DOHC - MPI / CVT 2WD`. Sa fiche dédiée indique les Elantra 2021–2026 DOHC-MPI, avec vérification du véhicule requise. Le même groupe distingue `21591-2M800` pour la variante 1.6L GAMMA II / DOHC-TCI/GDI / DCT. Cette référence est une piste de composant « Protector » pertinente à examiner près du carter, mais aucune source consultée ne précise explicitement l'élément protégé ni son emplacement. Elle reste donc sous `related_catalog_references`, sans équivalence prouvée avec `front_engine_sump_guard`. Voir `docs/project/research/elantra-oil-pan-protector-part-crosscheck-v1.md`.
