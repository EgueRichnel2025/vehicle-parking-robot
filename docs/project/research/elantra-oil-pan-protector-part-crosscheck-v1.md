# Elantra SE 2025 — recoupement du « Protector » 21591-2J000 V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_CATALOG_PROTECTOR_REFERENCE_LOCATED_COMPONENT_ROLE_UNRESOLVED  
**Cible examinée :** `front_engine_sump_guard` (identifiant historique d'une enveloppe proxy, pas une pièce confirmée).

## 1. Résultat

Un catalogue de pièces 2025 Elantra Gas liste une référence distincte `21591-2J000`, code de pièce `21097`, nommée uniquement `Protector` dans le groupe `Belt Cover & Oil Pan`. La ligne est associée à l'option `2.0L - NU PE / DOHC - MPI / CVT 2WD`. La fiche dédiée du numéro confirme un ajustement direct annoncé par le distributeur et une application Elantra 2021–2026 avec moteur DOHC-MPI, mais demande de sélectionner le véhicule pour confirmer le fitment exact.

C'est une piste plus pertinente pour `front_engine_sump_guard` que le cache avant `29110-AA000`, car elle se trouve dans le même groupe catalogue que le carter d'huile. Néanmoins, le libellé générique `Protector` ne dit pas ce qui est protégé. Le catalogue ne dit pas explicitement « oil pan protector », « sump guard » ou « under cover », et ne donne ni emplacement ni géométrie. La relation à la cible du proxy reste donc plausible mais non démontrée.

## 2. Sources et recoupements

### 2.1 Catalogue 2025 Elantra Gas — Belt Cover & Oil Pan

[HyundaiPartsDeal — Belt Cover & Oil Pan, 2025 Elantra Gas](https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/belt_cover_oil_pan.html)

La page liste quatre diagrammes : deux groupes `BELT COVER & OIL PAN` pour 1.6L GAMMA II et deux pour 2.0L NU PE. Dans la liste des pièces elle associe :

- `21510-2J150` — `Pan Assy-Engine Oil`, production à partir de 12/2024, option 2.0L NU PE / DOHC-MPI / CVT 2WD ;
- `21591-2J000` — `Protector`, option 2.0L NU PE / DOHC-MPI / CVT 2WD ;
- `21591-2M800` — `Protector`, option 1.6L GAMMA II / DOHC-TCI/GDI / DCT 7-speed 2WD.

La proximité dans le groupe catalogue et l'association à la même option moteur/transmission rendent `21591-2J000` pertinent à examiner. Elles ne prouvent pas que le protector protège directement le carter d'huile : le groupe couvre plusieurs sous-ensembles et la page textuelle ne fournit pas de lien spatial ou de fonction détaillée.

### 2.2 Fiche dédiée du numéro 21591-2J000

[HyundaiPartsDeal — Genuine Hyundai 21591-2J000 Protector](https://www.hyundaipartsdeal.com/genuine/hyundai-protector~21591-2j000.html)

La fiche donne le libellé exact `Protector`, le fabricant Hyundai, le numéro `21591-2J000` et les applications `2021-2026 Hyundai Elantra / DOHC-MPI` ainsi que `2022-2026 Hyundai Kona / DOHC-MPI`. Elle indique toutefois « Select Vehicle to Check Fit » ; la plage de modèles n'est pas une validation du VIN, de l'usine, de la date de production ou de la finition du véhicule étudié.

### 2.3 Variante moteur opposée

Le même catalogue 2025 associe `21591-2M800` au groupe moteur 1.6L GAMMA II / DOHC-TCI/GDI / DCT 7-speed 2WD. Cela montre que le catalogue sépare la référence Protector de la variante 2.0 MPI et celle de 1.6 TCI/GDI. Ce contraste n'apporte aucune géométrie et ne confirme toujours pas l'application exacte au véhicule candidat.

## 3. Classification retenue dans le registre

La référence `21591-2J000` est ajoutée à `related_catalog_references` de `front_engine_sump_guard` avec le statut `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED`. Les champs indiquent le groupe catalogue, l'option 2.0L, la fiche produit, la variante opposée `21591-2M800`, l'incertitude sur la fonction et l'absence d'autorité géométrique.

Elle n'est pas ajoutée à `oem_part_candidates`, car l'équivalence avec la cible « sump guard » n'est pas établie. Le résumé continue à signaler `front_engine_sump_guard` comme la seule cible dépourvue de candidat OEM équivalent confirmé. Le registre ne change pas le nombre de cibles.

## 4. Limites et décision d'ingénierie

- `21591-2J000` est un candidat documentaire de pièce nommée `Protector`, pas une identification validée de protège-carter.
- Ne pas déduire son emplacement, sa forme, son orientation, son matériau, son épaisseur, ses fixations, ses dimensions ou ses capacités depuis l'intitulé du groupe catalogue.
- Ne pas considérer le fitment Elantra 2021–2026 / DOHC-MPI comme une validation VIN/build ; le catalogue demande lui-même une vérification véhicule.
- Ne pas assimiler `21591-2J000` au cache inférieur avant `29110-AA000` ni au carter d'huile `21510-2J150`.
- Les 25 cibles demeurent `NOT_INSPECTED`, avec mesures vides et `geometry_authority=NONE`.
- `VEH-02` reste `PARTIAL`; `VEH-001`/`VEH-002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.

Prochaine preuve utile : obtenir le diagramme OEM correspondant précisément au sous-groupe 2.0L NU PE et la nomenclature attachée à la position 21097, ou un EPC Hyundai authentifié et filtré par VIN/build. Aucune décision de contact, support, levage, fabrication ou dégagement ne découle de la piste catalogue.


## 5. Revue de l'illustration éclatée du repère 21097

La fiche dédiée au `21591-2J000` expose une illustration éclatée où le repère `21097` apparaît comme composant distinct dans le même panneau de diagramme que l'ensemble carter d'huile `21510`. Ce recoupement visuel confirme la présence du Protector dans le groupe éclaté `Belt Cover & Oil Pan`, sans prouver son point de montage, le composant qu'il protège, ni son équivalence avec un sump guard. Le diagramme n'est pas coté et ne peut pas fournir de géométrie ou de position installée. Détails : `docs/project/research/elantra-protector-exploded-diagram-review-v1.md`.
