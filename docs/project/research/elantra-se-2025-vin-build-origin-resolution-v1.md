# Elantra SE 2025 — résolution contrôlée de l'origine de fabrication par VIN V1

**Date :** 1 janvier 2027  
**Statut :** VIN_AND_BUILD_ORIGIN_NOT_YET_AVAILABLE; CONTROLLED_RESOLUTION_METHOD_DEFINED  
**Portée :** lever, lorsque le VIN du véhicule physique sera disponible, les ambiguïtés de catalogue liées aux mentions « Korea built » et vérifier l'identité exacte du build.

## 1. Pourquoi cette porte est nécessaire

Plusieurs fiches du registre d'inspection du soubassement portent une restriction d'usine :

- `84217-AA000` — Under Cover Assembly, LH, mention « Korea built, without N » ;
- `84227-AA000` — Under Cover Assembly, RH, mention « Korea built, without N » ;
- `29110-AA000` — Radiator Support Splash Shield / Under Cover, listé par un catalogue de pièces 2025 avec une restriction « Korea built, without N » ;
- `29110-AA500` — référence distincte mentionnée pour « Korea built, without N, with N Line ».

Une autre page du catalogue 2025 Elantra Gas répertorie `29110-AA000` dans le groupe `Under Cover` avec une note « VEHICLE PACKAGE - SPORTS » et l'option `2.0L - NU PE / DOHC - MPI`. Ces libellés de catalogues secondaires ne se recoupent pas assez pour établir l'applicabilité à un exemplaire SE précis. Ils ne permettent pas de déduire que les panneaux de plancher gauche/droite `84217/84227` sont identiques au cache avant `29110`, ni que l'un de ces éléments constitue un carter de protection de carter d'huile.

## 2. Source officielle pour décoder l'usine

[NHTSA — VIN Decoder](https://www.nhtsa.gov/vin-decoder) indique que son décodeur public restitue notamment l'usine et le pays de fabrication à partir du VIN. La procédure proposée est : saisir le VIN complet directement dans le décodeur NHTSA, puis relever les champs `Plant Information`/usine et pays indiqués dans le résultat.

Le préfixe WMI (trois premiers caractères) peut servir de contrôle de cohérence préliminaire, mais il ne remplace pas le résultat de décodage ni la vérification du dossier de fabrication. Le résultat NHTSA confirme l'origine déclarée par le décodeur ; il ne constitue pas, à lui seul, un EPC et ne confirme aucune référence de pièce.

## 3. Procédure contrôlée

1. Relever l'identité sur le véhicule physique et vérifier la concordance entre le VIN au véhicule et l'étiquette de certification constructeur. Photographier les preuves dans le dossier d'identité à accès restreint.
2. Décoder le VIN complet directement sur le site officiel NHTSA et relever le constructeur, l'année-modèle, le modèle, l'usine et le pays retournés. Conserver une référence contrôlée vers le résultat et la date de consultation.
3. Comparer ces données à l'étiquette de certification, à la date de fabrication, à la finition, au moteur/transmission et à l'étiquette d'émissions du véhicule. Toute divergence garde l'identité en statut non confirmé.
4. Utiliser le VIN complet dans un EPC Hyundai authentifié ou auprès d'un service pièces Hyundai autorisé pour obtenir les applications et supersessions des références `84217-AA000`, `84227-AA000`, `29110-AA000` et `29110-AA500`. Enregistrer le résultat d'applicabilité et sa provenance, pas seulement une page catalogue filtrée par année/finition.
5. Confronter les pièces à l'inspection visuelle physique : numéro moulé/étiquette lorsqu'il existe, côté, présence réelle et variantes. Une référence de catalogue ne prouve pas qu'une pièce est installée.
6. Enregistrer les informations non sensibles confirmées dans le champ `vehicle_identity` du modèle de capture. Utiliser `build_id_or_restricted_reference` et `identity_evidence_refs` pour référencer le dossier restreint, sans recopier le VIN complet dans le dépôt, les commits, les PR, les rapports de validation publics, les captures d'écran ou les journaux.

Le VIN brut et toute preuve qui le révèle restent dans un dépôt privé contrôlé selon la politique de l'équipe. Ne pas transmettre le VIN complet dans une conversation ou un fichier public. Le fait d'avoir décodé l'usine ne ferme pas automatiquement les questions de fitment ; chaque pièce doit être vérifiée séparément par VIN dans l'EPC.

## 4. Règles de décision

| Résultat de vérification | Décision de registre |
|---|---|
| VIN et usine décodés, EPC authentifié confirme le numéro et la supersession pour le VIN | Référence peut être qualifiée comme candidate applicable au build ; identité installée toujours à vérifier sur le véhicule. |
| VIN et usine décodés, mais seulement un catalogue secondaire est disponible | Garder `exact_build_fitment_confirmed=false` et l'état de variante non résolu. |
| VIN absent, illisible ou divergence entre étiquette et décodeur | Garder l'identité/build non confirmé ; ne promouvoir aucune référence soumise à une restriction d'usine. |
| EPC confirme une référence mais inspection physique indisponible | Référence OEM applicable au build seulement ; pièce installée et géométrie restent non inspectées. |

Aucune référence ne devient une source géométrique par le seul fait de passer un contrôle VIN/EPC. Les dimensions, contours, matériaux, fixations et coordonnées nécessitent toujours une mesure physique contrôlée ou un document OEM coté et applicable.

## 5. État actuel

Le VIN réel du véhicule candidat n'est pas présent dans le dossier projet et aucune usine n'est confirmée. La séquence NHTSA/EPC est donc un protocole futur, pas une vérification déjà effectuée.

- `84217-AA000` / `84227-AA000` restent conditionnelles, restriction « Korea built, without N » non résolue.
- `29110-AA000` reste une référence associée à un `Under Cover` / `Radiator Support Splash Shield`, jamais promue en carter de protection d'huile.
- `29110-AA500` reste une référence distincte avec notes catalogue différentes ; aucune équivalence n'est présumée.
- `front_engine_sump_guard` reste sans candidat OEM équivalent confirmé.
- Les 25 cibles restent `NOT_INSPECTED`, sans nouvelles mesures ni autorité géométrique.
- `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.
