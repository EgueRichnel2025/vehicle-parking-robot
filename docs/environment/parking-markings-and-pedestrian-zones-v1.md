<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Marquages, circulation et zones piétonnes du parking V1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-02`  
**Statut :** `DONE_FOR_STATIC_SCENE_LAYOUT_AND_MARKING_AUDIT`

## 1. Disposition des places et voies

La scène paramétrique comporte 14 places, dont 13 occupées et une place centrale nord libre. Chaque emplacement est matérialisé par deux lignes latérales, soit 28 géométries `stall_line_*`. Treize butées `wheel_stop_*` sont réparties sur les places occupées ; aucune butée n'est ajoutée dans la destination laissée libre.

L'allée de circulation entre les deux rangées est bornée par les enveloppes de places, pour une largeur de référence de 6,00 m. Elle reçoit trois tirets de voie et quatre flèches directionnelles, chaque flèche étant composée d'une hampe et de deux géométries de pointe. Le sens indiqué est +X dans le repère local de la scène.

## 2. Passage piéton et barres d'arrêt

Le passage piéton transverse est matérialisé par quatre bandes blanches nommées `crosswalk_65` à `crosswalk_68`. Deux barres `crossing_stop_bar_west` et `crossing_stop_bar_east` encadrent le passage. Elles traversent la largeur utile de l'allée, et non les rangées de stationnement.

Le rapport d'audit vérifie que les limites du passage se trouvent dans les limites de l'allée et que les barres se trouvent aux deux approches. Bandes, barres, lignes de places, tirets de voie et flèches sont des géométries de peinture : `contype=0`, `conaffinity=0`. Elles sont visibles au rendu, sans ajouter de collision artificielle.

## 3. Cheminements piétons et séparation des places

Deux surfaces de cheminement sont identifiées :

| Zone | Centre Y | Demi-largeur | Limites Y mesurées | Séparation de l'enveloppe des places |
|---|---:|---:|---:|---:|
| Trottoir nord | +7,55 m | 0,82 m | 6,73 à 8,37 m | 0,53 m au-delà de l'extrémité nord des places |
| Trottoir sud | −10,62 m | 0,72 m | −11,34 à −9,90 m | 0,10 m au-delà de l'extrémité sud des places |

L'audit initial a révélé que le trottoir sud précédent (centre −10,35 m) débordait de 0,17 m sur l'enveloppe des places. Sa position a été corrigée à −10,62 m. Les deux surfaces de cheminement sont désormais séparées des enveloppes de stationnement selon les dimensions de la scène ; les bordures de trottoir restent visibles.

Deux corps de piétons placeholder sont positionnés sur le trottoir nord. Quatre bornes de protection marquent les extrémités et les approches. Les bancs et corbeilles du trottoir sud restent visuels (non collidables). Les surfaces de trottoir sont, elles, collision-enabled dans MuJoCo, afin qu'elles puissent représenter un niveau de sol/obstacle dans les scènes.

## 4. Compte-rendu machine-readable

Le générateur de scène demeure `simulation/experiments/scenes/build_parking_scene_v1.py`. L'audit spécialisé est `simulation/experiments/scenes/audit_parking_markings_and_pedestrian_zones_v1.py` et produit :

`simulation/results/parking_markings_and_pedestrian_zones_v1/parking_markings_pedestrian_zone_audit_v1.json`

Il vérifie les comptes, les noms, la séparation mesurée entre trottoirs et places, l'inclusion du passage piéton dans l'allée et la politique de collision des différents types de marquages. Le rapport garde les empreintes SHA-256 de la scène et du manifeste d'entrée.

Reproduction :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/build_parking_scene_v1.py
MUJOCO_GL=egl python simulation/experiments/scenes/audit_parking_markings_and_pedestrian_zones_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_parking_markings_and_pedestrian_zones_v1.py
```

Les contrôles attendus portent sur 28 lignes de place, 13 butées, quatre bandes de traversée, deux barres d'arrêt, trois tirets, quatre flèches (huit pointes), deux surfaces piétonnes, quatre bornes et deux corps placeholder. Le rapport indique explicitement quelles géométries sont collidables.

## 5. Limites et décision

Ceci est un aménagement statique de scène informatique. Il ne constitue pas un plan de voirie réglementaire ni une validation d'accessibilité, de sécurité incendie, de largeur réglementaire, de signalisation locale, d'éclairage, de drainage ou de pente. Aucun relevé du terrain réel n'a été réalisé ; aucune observation de comportement piéton n'est validée.

Les deux piétons restent des corps placeholder, dont l'animation est couverte par `ENV-06` (PARTIAL). Les marquages ne sont pas perçus ou suivis par un robot physique. Les butées sont des proxies de scène, pas une spécification de matériel.

**Décision :** `ENV-02` passe à `DONE` pour la disposition statique du parking, des voies, des marquages et des zones piétonnes, avec séparation géométrique auditée. Toute conformité de site réel et toute validation d'exploitation restent séparées.
