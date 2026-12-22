# Première scène Blender — Vehicle Parking Robot

## Fichiers créés

- create_vehicle_reference_studio.py : script Blender qui importe et organise le proxy de référence.
- vehicle_reference_studio_v1.blend : scène Blender modifiable.
- vehicle_reference_studio_v1_report.json : rapport d'import et de dimensions.
- assets/renders/blender_vehicle_reference_studio_v1_preview.png : rendu EEVEE de prévisualisation à 50 % (800 × 450).

## Ouvrir la scène dans Blender

Depuis la racine du dépôt :

    blender cad/vehicle/blender/vehicle_reference_studio_v1.blend

## Recréer la scène

    blender --background --factory-startup --python cad/vehicle/blender/create_vehicle_reference_studio.py

Le script importe cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf, convertit le repère glTF/VTK vers Blender Z-up, affecte les matériaux par index de maillage et enregistre le fichier .blend et le rapport JSON.

## Résultat vérifié

- Blender : 5.2.5 LTS.
- Maillages importés : 31.
- Longueur : 4,676 m.
- Largeur : 1,825 m (référence : 1,826 m).
- Hauteur : 1,415 m.
- Moteur de rendu : EEVEE.
- Caméra : vue trois-quarts.
- Matériaux : peinture bleue, vitrages, pneus, jantes, graphite et feux arrière.

## Limite essentielle

Cette scène utilise l'enveloppe CAO simplifiée déjà présente dans le dépôt. Elle permet de vérifier l'import, l'échelle, les axes, les matériaux et l'éclairage ; elle ne constitue pas la carrosserie extérieure réaliste du film. Le modèle détaillé devra être sélectionné ou construit et validé séparément avant l'animation cinématographique. Aucun test de résistance, de dégagement sous caisse, de sécurité ni d'intégration physique n'est validé par cette scène.
