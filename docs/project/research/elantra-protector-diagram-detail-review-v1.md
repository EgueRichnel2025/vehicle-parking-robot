# Elantra SE 2025 — revue visuelle détaillée du repère 21097 / 21591-2J000 V1

**Date :** 1 janvier 2027  
**Statut :** SECONDARY_EXPLODED_VIEW_DETAIL_REVIEWED_PROTECTED_COMPONENT_UNRESOLVED  
**Référence :** `21591-2J000` — `Protector`, PNC `21097`.

## 1. Observations visuelles vérifiables

La page du catalogue HyundaiPartsDeal liée à `21591-2J000` affiche une illustration éclatée du groupe moteur `Belt Cover & Oil Pan`. En examinant le rendu complet :

- le repère `21510` désigne l'ensemble carter d'huile moteur ;
- le repère `21097` pointe vers un petit composant distinct, dessiné à proximité de l'ensemble carter dans le même panneau éclaté ;
- les libellés de visserie `1140EM` et `1140FX` sont aussi visibles dans cette vue ;
- l'illustration sépare les éléments pour le catalogue, sans représenter leur position assemblée à l'échelle.

Cette lecture renforce le lien de catalogue entre le Protector et le sous-ensemble du carter d'huile, au-delà du seul fait qu'ils sont regroupés dans la même catégorie. Elle ne prouve toujours pas la fonction réelle de la pièce, le composant qu'elle protège, sa position installée, ni le lien exact de chaque vis avec le Protector.

## 2. Sources et périmètre

- Catalogue 2025 Elantra Gas, `Belt Cover & Oil Pan` : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/belt_cover_oil_pan.html
- Fiche `21591-2J000` et diagramme lié : https://www.hyundaipartsdeal.com/genuine/hyundai-protector~21591-2j000.html
- Image éclatée consultée : https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/large/2fead23d7ecef0add3f4f544ea193342/7f9f7cf685dd398dd450339bffa1d67d.png
- Catalogue Elantra US Alabama made 2023 : https://www.hyundaipartsdeal.com/parts-list/2023-hyundai-elantra-us_alabama_made/engine/belt_cover_oil_pan.html
- Catalogue Elantra US Alabama made 2022 : https://www.hyundaipartsdeal.com/parts-list/2022-hyundai-elantra-us_alabama_made/engine/belt_cover_oil_pan.html

La fiche 2025 lie `21097` à `21591-2J000` pour `2.0L - NU PE / DOHC-MPI / CVT 2WD`. La fiche dédiée nomme la pièce seulement `Protector`, propose une application Elantra 2021–2026 / DOHC-MPI, mais demande de sélectionner le véhicule afin de confirmer le fitment exact.

Les pages 2022 et 2023 US Alabama made listent aussi `21591-2J000` sous `Protector` / `21097`. Cela montre une continuité de nomenclature de catalogue sur plusieurs années et sur la route de catalogue Alabama-built. Cela ne prouve pas le montage sur chaque finition ni une applicabilité au véhicule candidat 2025 ; les filtres par VIN/build restent absents.

## 3. Ce que l'observation n'autorise pas

- Ne pas appeler la pièce `oil pan guard`, `sump shield` ou `under cover` comme si cette fonction était confirmée par Hyundai ; le libellé source reste `Protector`.
- Ne pas déduire que les vis `1140EM` ou `1140FX` fixent directement ce composant ; leur présence dans la même vue ne suffit pas à établir le couplage.
- Ne pas convertir le placement graphique du repère 21097 en coordonnées ou position d'installation.
- Ne pas tirer de dimensions, forme manufacturable, épaisseur, matière, tolérance, capacité de protection ou jeu depuis l'illustration.
- Ne pas considérer le catalogue Alabama 2022/2023 comme preuve du build exact du véhicule 2025.

L'image reste une ressource tierce de catalogue : aucun fichier n'est copié, la redistribution publique n'est pas autorisée par une licence enregistrée, l'usage métrique est exclu et `geometry_authority=NONE`.

## 4. Classification dans le projet

Le registre ajoute `detailed_visual_observations` sous `exploded_diagram_reference` pour documenter le dessin observé sans altérer le statut de la pièce. Les relations consignées sont :

- `SAME_EXPLODED_PANEL_ONLY_NO_INSTALLED_POSITION_INFERRED` ;
- `protected_component_status=UNRESOLVED` ;
- `part_function_status=UNRESOLVED` ;
- `visual_source_is_installed_photograph=false`.

`21591-2J000` demeure sous `related_catalog_references`, avec `RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED`. Il n'est pas promu dans `oem_part_candidates`, et `front_engine_sump_guard` demeure la seule cible sans candidat OEM équivalent confirmé.

## 5. Décision d'ingénierie

Aucune géométrie, coordonnée, dimension, matière, charge, interface ou observation physique n'est ajoutée. Les 25 cibles restent `NOT_INSPECTED` et `geometry_authority=NONE`. `VEH-02` reste `PARTIAL`; `VEH-001/002` restent `MISSING`; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.

La preuve suivante de meilleure qualité est un document OEM Hyundai authentifié applicable au VIN/build, qui nomme et localise le repère 21097, ou une inspection contrôlée de la pièce et de son montage sur un véhicule identifié.
