# Elantra SE 2025 — candidats documentaires complémentaires de pièces sous caisse V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_CATALOG_CANDIDATES_LOCATED_VIN_FITMENT_UNCONFIRMED  
**Portée :** crémaillère de direction, barre stabilisatrice avant et référence apparentée de cache inférieur avant.

## 1. Résumé

La revue des trois cibles précédemment dépourvues de candidat a produit deux ensembles de références de catalogue utiles, et une référence apparentée qui ne peut pas être assimilée à la cible :

| Cible | Référence(s) | Résultat conservé |
|---|---|---|
| `front_steering_rack` | 56531-AA000 (rack gear) ; 56500-AA000 (steering gear assembly) | Deux candidats de catalogue secondaire pour Elantra 2.0L / DOHC-MPI, sans N et sans N-Line ; VIN/build non vérifié. |
| `front_stabilizer_bar` | 54810-AA000 (front stabilizer bar assembly) | Candidat de catalogue pour Elantra 2.0L sans suspension arrière multibras ; VIN/build et pièce installée non vérifiés. |
| `front_engine_sump_guard` | 29110-AA000 (front radiator-support splash shield / under cover) | Référence apparentée seulement ; elle n'établit pas qu'un carter/sump guard distinct existe ni que cette pièce est la cible du proxy. Restriction « Korea built ». |

Le registre automatise maintenant l'ajout des deux candidats et conserve la référence 29110-AA000 dans un champ distinct `related_catalog_references`. Le compteur de cibles sans candidat reste donc à un : `front_engine_sump_guard`.

## 2. Crémaillère de direction

La page de catalogue de direction empruntant la route filtrée « 2025 Hyundai Elantra SE 2.0L L4 Gas » liste :

- `56531-AA000` — Rack And Pinion Rack Gear, « Elantra. 2.0L », sans N et sans N-Line ; indiqué comme inclus dans le gear assembly ;
- `56500-AA000` — Gear Assembly-Steering / Rack Assembly, Elantra 2.0L, sans N et sans N-Line ; une seconde fiche de catalogue distingue ce numéro pour l'option DOHC-MPI par opposition à `56500-AA100` pour DOHC-TCI/GDI.

Sources :
- [OEM Parts Online — Steering Gear & Linkage, route SE 2025 2.0L](https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/steering--steering-gear-and-linkage)
- [HyundaiPartsDeal — Power Steering Gear Box, 2025 Elantra Gas](https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/chassis/power_steering_gear_box.html)

Limites : les deux pages sont des catalogues de distributeurs, pas un EPC authentifié par VIN. La page OEM Parts Online affiche elle-même « Add Vehicle to Confirm Fit ». La sélection d'une route de catalogue SE 2.0L et le texte « Elantra 2.0L » sont un indice de variante, non une preuve d'identité installée. L'ensemble `56500-AA000` et le sous-composant `56531-AA000` sont conservés séparément pour éviter de confondre pièce interne et assemblage complet.

## 3. Barre stabilisatrice avant

La page « Front Suspension » sous route de catalogue 2025 Elantra SE 2.0L liste :

- `54810-AA000` — Bar Assy-FR Stabilizer, position avant ;
- note d'application : « Elantra. Without multi-link rear susp. 2.0L » ;
- brackets et bushings inclus selon la note de la fiche.

La même page distingue `54810-AA100` pour Elantra 1.6L avec suspension arrière multibras. Le candidat `54810-AA000` est donc mieux discriminé que la simple famille de composants, mais ne prouve toujours pas la pièce installée sur le véhicule candidat.

Source : [OEM Parts Online — Front Suspension, route SE 2025 2.0L](https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/suspension--front-suspension)

Limites : catalogue distributeur secondaire ; aucune confirmation indépendante par VIN, date de production, usine ou EPC officiel. La fiche ne fournit aucune géométrie, cote de barre, diamètre physique vérifié ou coordonnée installée exploitable pour la CAO.

## 4. Protection inférieure avant / prétendu sump guard

La page « Radiator Support » de la route de catalogue SE 2025 2.0L liste `29110-AA000` comme « Radiator Support Splash Shield / Under Cover », position avant, avec la restriction « Without N, Korea built ». Une référence apparentée `29110-AA500` est listée pour « Korea built, with N line ».

Source : [Hyundai OEM Parts Direct — Radiator Support, route SE 2025 2.0L](https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--radiator-support?assembly=1)

Cette pièce est une piste pour un cache inférieur avant. La source ne l'identifie pas comme une protection de carter d'huile/sump guard distincte. Le VIN et l'usine de montage du véhicule candidat ne sont pas connus ; le qualificatif Korea-built est donc une limite réelle, et non un détail pouvant être ignoré. Le registre la place dans `related_catalog_references` avec l'état `RELATED_CATALOG_REFERENCE_NOT_EQUIVALENT_IDENTITY_UNCONFIRMED`. Elle ne fait pas disparaître `front_engine_sump_guard` de `targets_without_oem_part_candidate`.

## 5. Intégration du registre

Le générateur `cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py` porte désormais une petite table contrôlée `PART_REFERENCE_CATALOG` :

- deux références associées à `front_steering_rack` ;
- une référence associée à `front_stabilizer_bar`.

Une table séparée `RELATED_PART_REFERENCE_CATALOG` porte `29110-AA000` sans le promouvoir en identité de sump guard. Les champs candidats enregistrent l'URL, le type de provenance, la déclaration de fitment, le statut conditionnel, `exact_build_fitment_confirmed=false` et `geometry_authority=NONE`.

Les tests vérifient explicitement :

- les trois numéros de pièce candidats et leurs limites de VIN ;
- l'écart entre rack gear et gear assembly ;
- la condition « without multi-link rear susp. 2.0L » ;
- le maintien de `front_engine_sump_guard` dans la liste sans candidat, malgré la référence de cache apparentée.

## 6. Décision d'ingénierie

- `front_steering_rack` : candidat documentaire trouvé ; identité installée et géométrie toujours non confirmées.
- `front_stabilizer_bar` : candidat documentaire trouvé ; identité installée et géométrie toujours non confirmées.
- `front_engine_sump_guard` : aucune équivalence de pièce établie ; la référence de cache inférieur avant demeure apparentée seulement.
- Les 25 cibles restent `NOT_INSPECTED` et `geometry_authority=NONE`.
- Aucun volume, dimension, matériau, charge, coordonnée, interface de support ou dégagement physique n'est ajouté.
- VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.

Seul un EPC/Shop Manual Hyundai authentifié applicable au VIN/build, ou l'identification physique contrôlée avec preuve, peut lever l'incertitude d'applicabilité. Les candidats de catalogue ne permettent aucune décision de contact, levage, fabrication ou exploitation.


## 7. Recoupement supplémentaire du cache inférieur avant et du carter d'huile

La page HyundaiPartsDeal 2025 Elantra Gas / Engine / Under Cover liste `29110-AA000` comme `Panel Assy-Under Cover` pour l'option `2.0L - NU PE / DOHC - MPI` (note de package `VEHICLE PACKAGE - SPORTS`). La page filtrée 2025 Elantra SE 2.0L d'OEM Parts Online donne le même numéro comme `Radiator Support Splash Shield / Under Cover`, position avant, avec restriction `without N, Korea built`. Hyundai Wholesale Direct emploie également les noms `Under Cover` / `Panel Assembly Under Cover` et position `Front`.

Le catalogue moteur distinct donne `21510-2J150` comme `Oil Pan` pour le 2.0L à partir du 4 décembre 2024. Les deux références sont des lignes de catalogue différentes. Cela renforce l'identification documentaire de 29110-AA000 comme cache inférieur avant, mais ne démontre pas qu'il s'agit du sump guard supposé par le proxy, qu'une protection de carter distincte existe, ou que cette pièce est montée sur le véhicule exact. La restriction Korea-built et l'absence de VIN/build confirmé sont conservées. Voir `docs/project/research/elantra-front-under-cover-catalog-crosscheck-v1.md`.
