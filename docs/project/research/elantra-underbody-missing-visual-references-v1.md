# Elantra SE 2025 — références visuelles externes pour trois cibles sous caisse V1

**Date :** 1 janvier 2027  
**Statut :** EXTERNAL_VISUAL_REFERENCES_CATALOGUED_NO_NEW_PHYSICAL_PHOTO_ACCEPTED  
**Cibles :** `center_exhaust_pipe_rear`, `rear_muffler`, `rear_torsion_beam`.

## 1. Résumé

Une revue complémentaire a trouvé quatre familles de ressources externes utiles à la traçabilité :

1. une annonce Copart d'une Elantra SE 2025 qui répertorie une photo dans la catégorie « Undercarriage » ;
2. un éclaté de pièces 2025 Elantra Gas, avec diagramme distinct pour le moteur 2.0L NU PE ;
3. une illustration de localisation du système de traverse de torsion CN7 ;
4. une galerie de photographies d'une traverse déposée d'une Elantra de millésimes 2023–2026.

Ces ressources sont enregistrées comme `external_visual_references`, séparées des `photo_references` locales ou d'une future capture physique. Les trois cibles conservent `photo_references=[]`, `inspection_status=NOT_INSPECTED` et `geometry_authority=NONE`. Le bilan `targets_without_photo_reference` demeure donc à trois.

## 2. Annonce Copart — Elantra SE 2025

La page Copart du lot 70725496 est intitulée « 2025 HYUNDAI ELANTRA SE » et sa page de photos indique 36 photos, dont un élément classé « Undercarriage ».

Source : https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south

Limites : la page n'a pas pu être ouverte pour examiner l'image dans cette recherche. Il n'est donc pas établi que cette vue montre l'échappement arrière, le silencieux ou la traverse. Aucun VIN ni build précis n'est adopté à partir du lot. Aucune photo n'a été téléchargée, copiée, annotée ou transformée.

L'audit de droits tiers du dépôt note déjà que les conditions Copart protègent les médias du service et qu'aucune licence pour une réutilisation par le projet n'est enregistrée. La référence est conservée comme lien uniquement ; toute copie ou publication nécessiterait une permission applicable et vérifiée.

## 3. Échappement — diagramme éclaté 2025 Elantra Gas

La page catalogue HyundaiPartsDeal présente deux diagrammes, dont une variante `2.0L - NU PE`. Le diagramme de l'ensemble illustre séparément le tuyau avant, les ensembles centraux, le silencieux arrière, les supports et les écrans thermiques.

- Page catalogue : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html
- Illustration : https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/medium/e8e83136f2fb2112b0a2d0e60646a153/4f37f6dca68f56609a851130de50e17e.png

La page sépare notamment les entrées 2.0L DOHC-MPI et les entrées 1.6L DOHC-TCI/GDI. Pour la sélection 2.0L NU PE, elle répertorie `28710-AA600` comme silencieux arrière avec une note de finition de sortie simple/double embout ; elle identifie aussi plusieurs variantes d'ensembles centraux et des références de boucliers thermiques. Les options d'émissions et de finition d'embout demeurent importantes : ce diagramme ne permet pas de trancher l'option installée sur le véhicule candidat.

Usage autorisé dans le registre : comprendre la décomposition et les noms des sous-ensembles, et préparer les questions d'identification. Limites : dessin éclaté de pièces, pas photographie de l'installation ; aucune route de tube, hauteur locale, coordonnée, section, dimension, jeu, zone thermique ou position d'attache ne peut en être déduite. Les droits de redistribution de l'illustration ne sont pas établis ; seul le lien est conservé.

## 4. Traverse de torsion — illustration de localisation CN7

Le miroir de manuel CN7 présente une illustration de localisation qui étiquette la traverse de torsion arrière (repère 1) et son support de châssis (repère 2).

- Page : https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3484.html
- Illustration : https://www.helantra7.com/images/components_and_components_location-3484/3259/scnss10303d.webp

Le diagramme confirme uniquement les noms et relations topologiques de la famille de pièces CN7. Il s'agit d'un miroir de documentation de service tiers, pas d'un extrait Hyundai TechInfo authentifié et lié au VIN. Le dessin n'est pas coté et n'établit ni section, épaisseur, coordonnées d'installation, matériau, hauteur, tolérance ou capacité structurelle. La redistribution n'est pas autorisée par une licence enregistrée ; le dépôt conserve le lien uniquement.

Une page de catalogue 2025 liste `55101-AAHY0` comme « Axle Beam / Suspension Sub-Frame » pour Elantra à essieu de torsion sans suspension arrière multibras, à partir du 7 août 2023 : https://www.oemhyundaiparts.com/v/2025/hyundai/elantra/suspension--rear-suspension?assembly=3. La spécification officielle Hyundai USA pour l'Elantra SE 2025 indique une suspension arrière à essieu de torsion couplé et n'offre pas le multibras pour la finition SE : https://aws-sweb.hyundaiusa.com/us/en/vehicles/2025-elantra/se. Cela corrobore la famille architecturale, mais n'identifie toujours pas le numéro de pièce installé au VIN exact.

## 5. Galerie d'une traverse déposée — référence secondaire

Une annonce eBay propose une traverse arrière d'Elantra décrite comme compatible avec 2023–2026 ; le texte vendeur déclare qu'elle provient d'une Elantra 2024 et la galerie montre l'ensemble déposé sur un sol d'atelier.

Source : https://www.ebay.com/itm/136945029898

Usage limité : apparence générale d'une pièce déposée et reconnaissance de famille. Ce n'est pas une photographie de la traverse installée sur le véhicule, ni une preuve d'orientation/position. Le véhicule donneur, le VIN, la finition et la correspondance de la référence n'ont pas été vérifiés indépendamment. Les droits de réutilisation des photographies ne sont pas établis ; aucune image n'est copiée dans le dépôt.

## 6. Intégration dans le registre

Le générateur `cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py` ajoute une liste `external_visual_references` pour chacune des trois cibles. Chaque entrée conserve :

- le média et l'URL de la source ;
- la portée véhicule déclarée par la source ;
- ce que la ressource peut soutenir ;
- le niveau de revue visuelle et l'état de visibilité du composant cible ;
- les limites explicites ;
- `repository_copy_created=false`, `public_redistribution=NOT_CLEARED`, `metric_use=false` et `geometry_authority=NONE`.

Les images/dessins externes ne sont pas comptés comme des photographies physiques locales. Le compteur `targets_without_photo_reference` reste à trois et les trois cibles restent NOT_INSPECTED.

## 7. Décision d'ingénierie

- `center_exhaust_pipe_rear` : la décomposition du catalogue est plus claire ; le tracé installé et sa géométrie restent inconnus.
- `rear_muffler` : le candidat `28710-AA600` garde le statut `plant_restriction_unresolved` hérité du rapport source ; ni le catalogue, ni le diagramme ne confirment le VIN exact ou l'enveloppe installée.
- `rear_torsion_beam` : l'architecture à traverse de torsion est corroborée par la page Hyundai SE et le diagramme CN7 ; le candidat `55101-AAHY0` ne devient pas une identité de pièce confirmée au VIN exact.
- Aucune nouvelle photographie d'inspection physique n'est acceptée. Aucune géométrie, cote, matière, charge, coordonnée ou capacité de support n'est créée.
- VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.
