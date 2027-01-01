# Elantra SE 2025 — résolution des références documentaires du soubassement V1

**Date :** 1 janvier 2027  
**Statut :** DOCUMENT_REFERENCES_LOCATED_BUILD_APPLICABILITY_UNRESOLVED  
**Portée :** trois clés d'identité documentaire du registre d'inspection des 25 cibles.

## 1. Résumé

Trois clés utilisées par le rapport underbody_component_collision_report_v1_1.json n'étaient pas décrites dans son propre dictionnaire source_evidence. Les références documentaires correspondantes ont été retrouvées et ajoutées au générateur du registre d'inspection :

- engine_room_under_cover_service_reference — chapitre CN7 « Engine Room Under Cover » ;
- exact_se_parts_catalog — fiche de catalogue filtrée sur Elantra SE 2025 US 2.0L L4 qui liste les caches gauche/droit ;
- rear_torsion_beam_service_reference — chapitre CN7 « Rear torsion beam axle », accompagné d'un renvoi distinct vers le candidat de pièce 55101-AAHY0.

La lacune de localisation des documents est donc résolue (unresolved_identity_source_key_count = 0). En revanche, les trois références restent classées REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED. Elles ne prouvent ni le VIN/build exact, ni la présence physique, ni la géométrie installée. La compatibilité de pièce doit rester ouverte tant que l'usine de fabrication, le build et les options de suspension pertinents ne sont pas confirmés.

## 2. Engine Room Under Cover

Le miroir de manuel CN7 décrit un chapitre « Engine And Transaxle Assembly / Engine Room Under Cover » pour la famille 2021–2026 et une procédure de dépose/repose du cache inférieur avant.

Usage autorisé : identifier le nom de famille du composant et sa place dans la documentation de service ; préparer une cible de mesure de la protection inférieure avant.

Limites : la page est un miroir tiers, pas une copie authentifiée obtenue depuis Hyundai TechInfo. La procédure n'apporte pas de contour coté, de hauteur locale, de coordonnées installées ni de correspondance contrôlée au VIN du véhicule de référence. Les valeurs de couple présentes dans une page de service ne sont pas des caractéristiques de contact ou d'attache du robot.

Référence : https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html

## 3. Catalogue des caches gauche/droit

La page consultée est filtrée sur 2025 Hyundai Elantra SE 2.0L L4 Gas et liste :

| Côté catalogué | Référence candidate |
|---|---|
| Gauche | 84217-AA000 |
| Droit | 84227-AA000 |

La description de catalogue rattache explicitement les deux références à une configuration « Korea built, without N ». Le candidat de projet est une spécification de marché US, mais l'usine de fabrication et le VIN/build réel ne sont pas encore connus. Il serait donc incorrect de déduire que ces références sont présentes sur l'exemplaire cible. Le catalogue établit seulement qu'elles apparaissent dans la sélection de pièces SE 2025 filtrée avec cette restriction.

La source est un catalogue secondaire de pièces Hyundai, pas l'EPC authentifié pour le VIN du véhicule et pas un plan dimensionnel. Aucune dimension de contour, hauteur ou fixation ne doit être copiée dans la CAO à partir de cette fiche.

Référence : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5

## 4. Traverse de torsion arrière

Le miroir du manuel CN7 présente le chapitre « Rear Suspension System / Rear torsion beam axle », nomme la traverse de torsion et son support de châssis, et expose un contexte de procédure de service. Cela étaye l'existence de la famille de composants et son rôle dans le système arrière.

Un catalogue de pièces secondaire référence séparément 55101-AAHY0 comme « Torsion Axle Complete / Axle Beam » pour Elantra de type torsion à partir du 7 août 2023 ; les fiches de compatibilité consultées indiquent les millésimes 2024–2026 et une application sans suspension arrière multibras. Ce n'est pas une confirmation indépendante du VIN/build précis, ni un document de géométrie.

Usage autorisé : enregistrer le type d'architecture et ce candidat de référence dans la liste à vérifier sur véhicule/EPC.

Limites : les sources consultées ne fournissent ni coordonnées d'installation, ni section, épaisseur, contour, points d'ancrage cotés, ni capacité structurelle de la traverse. La géométrie du rapport source reste hypothétique.

Références :
- Manuel de service CN7 (miroir tiers) : https://www.helantra7.com/hyundai_elantra_cn7_rear_torsion_beam_axle-3487.html
- Catalogue secondaire de pièce 55101-AAHY0 : https://www.hyundaipartsdeal.com/genuine/hyundai-torsion-axle-complete~55101-aahy0.html

## 5. Effet sur le registre d'inspection

Le générateur cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py contient désormais des fiches explicites pour les trois références retrouvées. Le registre sépare les situations suivantes :

- SOURCE_RECORD_PRESENT : la clé a sa fiche directement dans le rapport source ;
- REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED : document localisé, mais portée/compatibilité non prouvée pour le build exact ;
- UNRESOLVED_SOURCE_KEY_IN_SOURCE_REPORT : aucune référence traçable trouvée.

Le statut REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED conserve exact_build_fitment_confirmed = false et geometry_authority = NONE. Les candidats 84217-AA000, 84227-AA000 et 55101-AAHY0 restent des pistes conditionnelles. Aucun de ces documents ne transforme les trois cibles en composants physiquement confirmés.

Les trois cibles sans photo restent inchangées : center_exhaust_pipe_rear, rear_muffler et rear_torsion_beam. Une illustration de manuel ou un éclaté de pièces n'a pas été requalifié en photographie d'inspection du véhicule cible. Les trois cibles sans candidat OEM restent inchangées : front_steering_rack, front_stabilizer_bar et front_engine_sump_guard.

## 6. Décision d'ingénierie

Cette résolution ferme une lacune de référence, pas une porte mécanique :

- VEH-02 reste PARTIAL ;
- VEH-001 et VEH-002 restent MISSING ;
- VEH-04, ROB-02 et MOB-01 restent BLOCKED.

Aucune géométrie, dimension, matière, charge, coordonnée XYZ, capacité d'appui ou autorisation de contact/levage/fabrication n'est créée par cette recherche. Il faudra l'EPC/Shop Manual exact appliqué au VIN/build ou un relevé physique qualifié pour lever les questions restantes.
