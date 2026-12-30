<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — écran de partage de réaction sol entre les galets Mecanum

**Date :** 30 décembre 2026

**Statut :** MUJOCO_STATIC_ROLLER_CONTACT_DISTRIBUTION_SCREEN_NOT_PHYSICAL_VALIDATION

**Tâches concernées :** ROB-02, MOB-02 — demeurent bloquées/non terminées.

## 1. Objectif

Le modèle logiciel de traction distribuait les efforts entre les huit roues des deux plateformes, mais ne calculait pas les réactions normales entre le sol et les neuf galets d'une roue Mecanum. Cette étude ajoute un premier écran statique par galet afin de vérifier une hypothèse structurante : une roue supporte-t-elle sa réaction sur plusieurs galets simultanément, ou un galet concentre-t-il presque toute la charge ?

Ce résultat est nécessaire pour préparer le dimensionnement des axes, des supports inboard et des galets. Il ne constitue ni un calcul de résistance ni une validation d'une roue réelle.

## 2. Géométrie et provenance

Le maillage de collision est exporté depuis l'objet nommé MECANUM_ROLLER | Front | front_left | 00 de la scène V3 :

cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend

| Propriété | Valeur |
|---|---:|
| Sommets / faces source | 1 200 / 1 200 |
| Angle d'axe des galets | 45° |
| Longueur d'axe | 25,993245 mm |
| Rayon de barillet au milieu | 9,0 mm |
| Rayon de barillet à l'extrémité | 8,034060 mm |
| Rayon nominal de ligne centrale | 35,2 mm |
| Enveloppe radiale nominale | 44,2 mm |

Le fichier OBJ est une géométrie dérivée en mètres. Son rapport contient les SHA-256 de la scène source et du maillage exporté ; source_scene_unchanged = true. La scène .blend originale est ouverte en lecture seule et n'est jamais sauvegardée par l'exporteur.

## 3. Modèle MuJoCo

La scène de calcul représente une roue isolée avec neuf galets espacés de 40°. Chaque galet est monté sur une liaison pivot libre selon son axe de rouleau. Le support de roue ne possède qu'une translation verticale ; son poids total est réglé pour produire la réaction normale cible. Les autres degrés de liberté, le véhicule, les bras, le châssis et l'entraînement ne sont pas présents dans ce modèle.

Le cycle de neuf galets étant périodique de 40°, l'écran balaie un secteur de 0 à 40° par incréments de 0,5°. Pour chaque phase, le calcul est fait pour deux chiralités (LEFT/RIGHT) et deux réactions de roue hypothétiques :

| Cas | Réaction normale imposée |
|---|---:|
| Avant, provisoire | 1 865,96 N |
| Arrière, provisoire | 1 243,97 N |

Le calcul produit 81 phases × 2 chiralités × 2 charges = **324 cas**. Chaque cas est intégré pendant 1,2 s à 1 ms, puis la réaction moyenne des 200 derniers pas est enregistrée.

Les paramètres de friction, de compliance du contact, la masse de galet (0,05 kg) et les inerties simplifiées (4,0 × 10⁻⁶ ; 4,0 × 10⁻⁶ ; 2,43 × 10⁻⁶ kg·m²) sont des entrées de simulation. Le support vertical utilise une masse équivalente choisie pour reproduire la charge cible sous gravité ; il ne représente pas une distribution de masse véhicule/robot calibrée. Ces données ne proviennent pas de mesures fournisseur.

## 4. Résultats

Les 324 cas passent le contrôle d'équilibre numérique. L'écart absolu maximal entre la somme des réactions de contact calculées et la réaction cible est inférieur à **0,00024 %**. La vitesse verticale résiduelle maximale observée est d'environ **0,0108 mm/s**.

| Indicateur par groupe de 81 phases | LEFT/RIGHT, avant | LEFT/RIGHT, arrière |
|---|---:|---:|
| Cas où un seul galet actif porte la réaction | 80 / 81 | 80 / 81 |
| Cas où deux galets portent la réaction | 1 / 81 | 1 / 81 |
| Nombre maximal de galets actifs simultanément | 2 | 2 |
| Part maximale d'un seul galet | 100 % | 100 % |
| Cas de partage symétrique | 10° : ~50/50 | 10° : ~50/50 |

Dans le modèle rigide, 80 phases sur 81 sont donc dominées par un galet unique. À la phase de symétrie de 10°, deux galets voisins reprennent la charge à parts pratiquement égales. Les résultats LEFT et RIGHT sont symétriques pour la réaction normale.

Ces valeurs sont des sorties du modèle géométrique et numérique défini ici. Elles indiquent que l'hypothèse d'un partage égal entre neuf galets n'est pas soutenue par cette géométrie statique rigide. Elles ne démontrent pas que la roue physique porte effectivement toute la charge sur un galet : la flexion d'axe, la déformation du barillet, les jeux et l'élasticité des roulements/supports peuvent élargir ou modifier la zone de partage.

## 5. Implications pour la suite

1. Ne pas dimensionner les axes en supposant neuf galets porteurs simultanément.
2. Ajouter la flexibilité de l'axe, du galet et des supports ainsi que les jeux réels avant d'utiliser les réactions par galet comme données de dimensionnement.
3. Vérifier les réactions sur une campagne de sensibilité aux paramètres de contact et à la discrétisation, puis construire un modèle structurel/contact couplé avec les matériaux et les géométries fournisseurs.
4. Instrumenter un essai statique de roue représentative pour mesurer le nombre de galets porteurs et les réactions locales avant de fermer le chemin de charge.

## 6. Limites explicites

- MuJoCo utilise une représentation collision convexe du maillage du galet ; l'alésage et les interfaces de support ne participent pas au contact sol.
- Les corps de galet sont rigides. L'inertie de rotation est simplifiée ; flexion, indentation, pression locale, jeu, tolérances, fatigue, usure et roulements réels ne sont pas modélisés.
- La translation verticale seule est libre. Aucun déplacement longitudinal/latéral du robot, aucune rotation complète de la roue, aucune dynamique véhicule ni accélération de mission n'est simulée.
- Les charges 1 865,96 N et 1 243,97 N sont issues du cas de charge véhicule provisoire déjà utilisé dans le dépôt ; elles ne sont pas des mesures.
- Les paramètres de friction et de compliance sont des paramètres numériques, pas des propriétés mesurées.
- L'écran ne fournit pas de capacité de charge, d'admissible de contrainte, de durée de vie, de freinage, de traction garantie ou d'autorisation de fonctionnement chargé.

- roller_contact_capacity_validated = false
- pin_strength_validated = false
- loaded_motion_authorized = false
- manufacturing_release_authorized = false

ROB-02 demeure BLOCKED.

## 7. Reproduction

Depuis la racine du dépôt, dans l'environnement MuJoCo :

    blender -b cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend --python cad/robot/tools/export_compact_v2_mecanum_roller_contact_mesh_v1.py
    python simulation/experiments/mobility/simulate_compact_v2_mecanum_roller_ground_contact_v1.py
    python -m pytest -q tests/test_compact_v2_mecanum_roller_ground_contact_v1.py

Artefacts :
- Exporteur : cad/robot/tools/export_compact_v2_mecanum_roller_contact_mesh_v1.py
- Maillage dérivé : assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj
- Provenance : simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json
- Simulation : simulation/experiments/mobility/simulate_compact_v2_mecanum_roller_ground_contact_v1.py
- Résultats : simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json et .csv
- Tests : tests/test_compact_v2_mecanum_roller_ground_contact_v1.py
