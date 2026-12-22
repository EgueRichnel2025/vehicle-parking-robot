# Références photo de soubassement

Ces images ont été récupérées sur des pages d'inspection, d'atelier ou un rapport de sécurité. Elles aident à reconnaître les composants, mais ne sont pas des plans CAO ni des vues métriques calibrées.

| Fichier | Véhicule / finition | Zone | Usage et limites |
|---|---|---|---|
| `2025_elantra_sel_sport_undercarriage_iaai.jpg` | Elantra SEL Sport 2025 | Avant et début du tunnel | Photo réelle sous pont ; autre finition que SE ; prise en perspective. |
| `cn7_front_underbody_skidplate_reference.jpg` | Elantra CN7, années 2021–2026 | Avant | Vue atelier d'une protection/accessoire ; position des composants modifiée/masquée par la plaque. |
| `cn7_front_underbody_workshop_reference.jpg` | Elantra CN7 / Avante, finition et année non précisées | Avant | Photo atelier avec roues avant, sous-châssis et groupe motopropulseur visibles ; non cotée. |
| `2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg` | Elantra SEL 2021 | Réservoir arrière/central et écrans | Figure 21 d'un rapport NHTSA ; génération plus ancienne que la SE 2025. |

`underbody_reference_contact_sheet.jpg` regroupe les quatre images. `reference_catalog.json` garde les URLs, les sujets, le statut et les limites.

## Photo exacte Elantra SE 2025

Copart identifie une Elantra SE 2025 (lot 70725496, VIN masqué commençant par KMHLL4DG0SU) et annonce une galerie avec une image « Undercarriage (1) ». La page de la fiche est enregistrée dans `reference_catalog.json`. L'image de cette catégorie n'a pas été récupérée : l'accès automatisé au fichier renvoie un placeholder générique. La fiche confirme l'existence d'une image d'inspection mais ne fournit pas, dans notre dossier local, une photographie exploitable.

Source : https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south

## Règles d'utilisation

- Ne pas extraire des mesures métriques depuis ces photos en perspective.
- Ne pas transposer les hauteurs d'une SEL Sport 2025 ou d'une SEL 2021 à la finition SE 2025.
- Utiliser les photos pour identifier la topologie, distinguer caches / sous-châssis / échappement / écrans thermiques, et préparer des zones de mesure.
- L'outil `cad/vehicle/tools/underbody_photo_calibrator.py` exige une vue suffisamment complète avec les quatre centres de roues. Aucune des photos locales ne couvre aujourd'hui les quatre roues de manière exploitable ; elles ne doivent donc pas être utilisées pour une calibration pleine longueur.
- Les hauteurs Z nécessitent une mesure indépendante ou un plan coté.


## Annotations et correspondance avec la CAO

Les photos annotées se trouvent dans `annotated/` :
- `2025_elantra_sel_sport_undercarriage_iaai_annotated.jpg`
- `cn7_front_underbody_workshop_reference_annotated.jpg`
- `2021_elantra_sel_rear_underbody_fuel_tank_nhtsa_annotated.jpg`

La planche `underbody_annotated_evidence_board.jpg` présente les trois images annotées et leurs limites. La planche `underbody_photo_to_cad_comparison_v1.jpg` met côte à côte les photos et l'assemblage CAO sous caisse v1.

Le fichier `cad/vehicle/references/underbody_photo_component_evidence_v1.json` relie les 25 identifiants de composants du modèle à leurs références photo et service. Le rapport `cad/reports/robot/underbody_component_collision_report_v1.json` contient également ces références.

Important : une photo peut soutenir une zone (par exemple le groupe avant) sans identifier chaque organe individuellement. Le manuel de service est utilisé pour confirmer le nom/la famille des pièces. Les positions, sections et hauteurs dans la CAO restent hypothétiques ; aucune coordonnée pixel n'a été convertie en millimètres et la géométrie n'a pas été recalibrée.


## Droits et redistribution

**Les photographies de ce dossier ne sont pas placées sous CC-BY-4.0 par la licence de la documentation du projet.** Les images originales proviennent de sources tierces (IAAI, Extraljuskungen, Cardoc et un rapport NHTSA préparé par Applus+ IDIADA KARCO). Les annotations, recadrages, planches composites et comparaisons qui intègrent ces photographies restent soumis aux droits des sources d'origine. Aucune autorisation générale de redistribution n'est enregistrée à ce jour.

Avant toute publication publique, consulter [`docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md`](../../../docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md) et le registre CSV associé. Le lien vers une source ne vaut pas licence.
