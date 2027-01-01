# Elantra SE 2025 — recoupement des variantes de catalogue d'échappement V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_CATALOG_VARIANTS_CROSSCHECKED_EMISSIONS_AND_PLANT_UNRESOLVED  
**Portée :** ensemble central, silencieux arrière, suspentes et écrans thermiques 2.0L.

## 1. Résumé

Un second catalogue de pièces 2025 Elantra Gas, filtré sur le diagramme `2.0L - NU PE`, fournit une granularité de variante supplémentaire pour les références d'échappement déjà présentes dans le rapport source :

- `28650-AA600` — `Muffler Assy-Center`, note `LEV-3 SULEV 30`, option `2.0L - NU PE / DOHC - MPI`, embout « single twin tip » ;
- `28600-AA600` — `Muffler Complete-Center`, mêmes mentions `LEV-3 SULEV 30`, `2.0L - NU PE / DOHC - MPI`, embout « single twin tip » ;
- `28710-AA600` — `Muffler Assy-Rear`, `2.0L - NU PE / DOHC - MPI`, embout « single twin tip ».

Une seconde route de catalogue décrit `28710-AA600` comme silencieux arrière « Korea built, 2.0L without turbo ». Cette restriction d'usine demeure ouverte tant que le VIN/build du véhicule cible n'est pas connu. Le statut du rapport source `plant_restriction_unresolved` est donc maintenu.

Le catalogue de pièces liste aussi `28793-AA000` comme écran thermique central pour 2.0L sans turbo et `28795-AA000` comme écran thermique arrière pour 2.0L sans turbo. Ces libellés corroborent les familles/positions ; ils ne sont pas des plans ou des preuves de montage au VIN exact.

## 2. Sources consultées

### 2.1 HyundaiPartsDeal — diagramme exhaust 2025 Elantra Gas

Page : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html

La page présente deux diagrammes, `1.6L GAMMA II` et `2.0L - NU PE`. Les lignes détaillées relient `28650-AA600`, `28600-AA600` et `28710-AA600` au groupe moteur `2.0L - NU PE / DOHC - MPI` avec des notes de certification/embout.

Le même catalogue répertorie également :

- `28780-AA500` — `Hanger`, note d'embout « single twin tip », 2.0L NU PE DOHC-MPI ;
- `28780-AA200` — `Hanger-Exhaust Pipe`, notes LEV-3 SULEV 30 / ULEV 70 et embout « single twin tip » ;
- `28780-AA100` — `Front Hanger`, 2.0L sans turbo ;
- `28788-BY000` — `Insulator-Heat`, avec note « single twin tip » (la route de catalogue Hyundai OEM Parts Online le classe avant pour les motorisations hybrides/turbo, donc ne pas le promouvoir pour la SE 2.0L atmosphérique) ;
- `28793-AA000` — écran thermique central ;
- `28795-AA000` — écran thermique arrière.

### 2.2 OEM Parts Online — diagramme 2025 Elantra Exhaust Components

Page : https://hyundai.oempartsonline.com/v/2025/hyundai/elantra/exhaust--exhaust-components

Cette seconde page indique :

- `28600-AA600` — `Muffler & Pipe Assembly / Center Muffler`, 2.0L sans turbo, avec convertisseur catalytique arrière ;
- `28650-AA600` — `Muffler & Pipe Assembly / Muffler`, 2.0L sans turbo, sans convertisseur catalytique arrière ;
- `28710-AA600` — `Rear Muffler`, Elantra construite en Corée, 2.0L sans turbo ;
- `28793-AA000` — écran thermique central, 2.0L sans turbo ;
- `28795-AA000` — écran thermique arrière, 2.0L sans turbo.

Cette page emploie un vocabulaire de sous-assemblage différent de HyundaiPartsDeal et ajoute explicitement les conditions de catalyseur arrière aux deux références centrales. Pour cette raison, les deux numéros centraux restent enregistrés comme candidats d'option d'émissions, sans résoudre la sélection. Il ne faut ni les fusionner ni choisir celui qui semble le plus plausible.

## 3. Ce que le recoupement permet et ne permet pas

Le recoupement est utile pour différencier moteur 2.0L NU PE DOHC-MPI d'autres diagrammes 1.6L TCI/GDI et identifier des notes de certification SULEV 30 / ULEV 70, de catalyseur arrière et de finition d'embout. Il permet aussi de faire la distinction entre silencieux central, silencieux arrière, suspentes et écrans thermiques.

Il ne permet pas de déduire l'option d'émissions de la voiture cible, la présence du catalyseur arrière, la finition réelle du ou des embouts, le pays d'assemblage, ni la pièce effectivement installée. La sélection de catalogue 2025 n'est pas un EPC Hyundai authentifié appliqué au VIN.

Aucune des pages consultées ne fournit une représentation dimensionnée ou des coordonnées de montage fiables. Les éclatés et les fiches ne doivent pas être utilisés pour construire le routage CAO du tuyau ou la géométrie des silencieux.

## 4. Intégration au registre

Le générateur `cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py` ajoute `supplemental_catalog_evidence`, distinct de `oem_part_candidates` et de `external_visual_references`.

Les enregistrements ajoutés concernent :

- `center_exhaust_pipe_rear` : `28600-AA600` et `28650-AA600` avec notes distinctes de catalogue et de catalyseur arrière ;
- `rear_muffler` : `28710-AA600`, avec précision moteur/embout et maintien de la restriction d'usine ;
- `center_heat_shield` : `28793-AA000` ;
- `rear_heat_shield` : `28795-AA000`.

Tous gardent `geometry_authority=NONE`. Les états hérités `emissions_option_unresolved`, `plant_restriction_unresolved` et les fitments physiques restent non acceptés. Les références ne sont pas traitées comme des photographies et les trois cibles arrière restent `NOT_INSPECTED` sans photo locale.

## 5. Décision d'ingénierie

- Les variantes de catalogue sont plus précisément décrites, mais restent à confirmer par VIN/build et équipement d'émissions.
- `28710-AA600` reste conditionnel tant que l'usine de fabrication n'est pas contrôlée.
- `28600-AA600` et `28650-AA600` restent distincts ; la sélection ne doit pas être inférée depuis le nom du catalogue.
- Aucun routage d'échappement, dimensions, hauteurs, matière, zone thermique, coordonnées, jeu ou interface n'est créé.
- Les trois photos physiques manquantes restent manquantes ; aucun schéma catalogue ne devient une photo d'inspection.
- VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.
