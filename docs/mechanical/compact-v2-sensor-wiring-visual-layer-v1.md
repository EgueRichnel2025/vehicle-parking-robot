# Compact V2 — couche visuelle capteurs, boîtiers et câblage V1

**Statut :** `VISUAL_SENSOR_AND_WIRING_LAYER_BUILT_PRESENTATION_ONLY`  
**Date :** 27 décembre 2026  
**Tâche liée :** `ROB-05` — composants visuels de capteurs, boîtiers, protections et câblage.

## 1. Livrable

Une scène de présentation dérivée a été créée sans remplacer la scène technique ou la présentation d'origine :

- Scène source : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend`
- Nouvelle scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend`
- Collection ajoutée : `Compact_v2_Visual_Sensor_and_Wiring_Proxies`
- Vue d'ensemble : `assets/renders/compact_v2_sensor_wiring_visual_layer_v1/compact_v2_sensor_wiring_visual_layer_v1.png`
- Vue rapprochée d'un module : `assets/renders/compact_v2_sensor_wiring_visual_layer_v1/compact_v2_sensor_wiring_module_detail_v1.png`
- Rapport de génération : `cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1.json`
- Rapport de réouverture indépendante : `cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1_validation.json`
- Générateur : `cad/robot/tools/build_compact_v2_sensor_wiring_visual_layer_v1.py`

La copie conserve les 56 objets de la collection de base CAD, les 32 objets de la collection d'animations des bras et le modèle de carrosserie présent dans la scène source. La scène .blend sauvegardée a été rouverte indépendamment : le contrôle retrouve 82 objets dans la nouvelle collection (80 proxies et deux caméras techniques), sans modification des collections d'origine. Aucun objet robot préexistant n'est déplacé ou supprimé.

## 2. Inventaire de la couche visuelle

| Fonction représentée | Quantité | Interprétation |
|---|---:|---|
| Boîtier de commande / IMU | 2 | Une enveloppe générique par plateforme |
| Télémétrie frontale et arrière | 4 | Enveloppes génériques de télémètre 2D / profondeur |
| Proximité aux coins | 8 | Deux capteurs génériques à chaque extrémité |
| Plaques, protections et supports | 26 | Volumes de présentation uniquement |
| Chemins de faisceaux | 8 | Courbes montrant une intention de cheminement |
| Clips de faisceau | 16 | Enveloppes génériques de maintien |
| Indicateurs d'état | 2 | Un indicateur par plateforme |

La couche représente 72 maillages, 8 courbes de faisceau et deux caméras techniques, soit **82 nouveaux objets** au total.

## 3. Contrôle géométrique réalisé

Un dépistage AABB à intersection volumique positive a été effectué entre les maillages de boîtiers, capteurs, supports et protections ajoutés et les maillages proxy des bras animés. Les frames 1, 46, 91, 136 et 181 ont été contrôlées. Aucun recouvrement AABB positif n'a été détecté dans ces cinq poses échantillonnées.

Ce contrôle n'est pas une validation de collision exacte. Les courbes des faisceaux ne sont pas incluses dans ce test. Leur trajectoire, leurs rayons de courbure, leurs attaches, leur débattement et leur protection restent à étudier. L'absence de collision AABB dans cinq poses ne démontre pas un dégagement continu entre les poses.

## 4. Limites explicites

Tous les nouveaux objets portent le statut `VISUAL_PROXY_ONLY`. Aucun fournisseur ni modèle commercial n'est choisi. Les enveloppes ne définissent pas les champs de vision, portées, fréquence, résolution, précision, interfaces de communication, consommation, environnement ou calibration des capteurs. Le boîtier de commande ne définit ni processeur, ni PCB, ni batterie, ni architecture électrique ou thermique.

Les courbes ne définissent pas la section des conducteurs, les connecteurs, le brochage, la tension, le blindage, l'EMC, l'indice IP, les rayons minimaux de courbure ou le soulagement de traction dynamique. Les fixations ne sont pas dimensionnées et leur résistance n'est pas démontrée.

Aucun codeur de roue n'est ajouté : la continuité mécanique axe–moyeu et le packaging de la traction compacte restent à résoudre dans les études existantes. La sélection de capteurs réels devra tenir compte des contraintes de navigation, de l'architecture de mobilité et de la géométrie finale du châssis.

**Ce livrable ne constitue ni une nomenclature d'achat, ni un schéma électrique, ni un système de perception opérationnel, ni une validation de sécurité.** La sélection matérielle, le dimensionnement, la fabrication, le mouvement chargé et le levage de véhicule ne sont pas autorisés par cette étude.

## 5. Reproduction et tests

Depuis la racine du dépôt :

```bash
/snap/bin/blender -b -t 2 --python cad/robot/tools/build_compact_v2_sensor_wiring_visual_layer_v1.py
blender -b -t 2 --python cad/robot/tools/validate_compact_v2_sensor_wiring_visual_layer_v1.py
python3 -m pytest -q tests/test_compact_v2_sensor_wiring_visual_layer_v1.py
```

Les tests vérifient les hachages du fichier source, de la scène dérivée et des deux rendus, les comptes d'objets, la conservation des collections de la scène source, les marqueurs de proxy après réouverture indépendante, le résultat du dépistage AABB et le maintien de l'état PARTIAL de `ROB-05`.

## 6. État de la tâche ROB-05

`ROB-05` passe de `TODO` à `PARTIAL` : une couche de présentation est en place, mais le choix de références matérielles, le design électrique et le routage de câbles validé restent à réaliser. Cela ne change pas les blocages P1 relatifs à la métrologie du châssis et à la base de charges du système de levage.
