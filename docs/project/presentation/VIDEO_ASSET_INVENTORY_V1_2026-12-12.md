<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Inventaire des ressources de production vidéo — Vehicle Parking Robot

**Version :** 1.0  
**Date de l'audit :** 12 décembre 2026  
**Document lié :** VIDEO_SHOT_BREAKDOWN_V1_2026-12-12.md  
**Périmètre :** état du dépôt local au moment de l'audit  
**Statut :** inventaire initial terminé — sélection finale et préparation des plans à faire

## 1. Synthèse de l'audit

Le dépôt contient déjà une base de ressources techniques significative, surtout des rendus CAO, des planches de conception et des visualisations de simulation. Il ne contient pas encore le matériau audiovisuel nécessaire pour assembler le film complet.

| Catégorie | Présence vérifiée | Détail |
|---|---:|---|
| Fichiers dans assets/renders/ | 148 | 128 PNG, 10 JPG, 7 JSON de rapports, 2 Markdown et 1 .gitkeep |
| Images de rendu / planches | 138 | PNG et JPG ; certaines sont des détails de faible résolution, à réserver aux inserts |
| Animations | 8 GIF | 7 animations de supervision / défauts et 1 animation cinématique de levage |
| Exports CAO dans cad/exports/ | 26 | 22 GLTF et 4 STL |
| Assemblages CAO dans cad/assemblies/ | 5 | 5 GLTF |
| Diagrammes | 5 fichiers | Répertoire assets/diagrams/ et sous-répertoire |
| Vidéos montées dans le dépôt | 0 | Aucun MP4, MOV, MKV, WEBM ou AVI trouvé lors du balayage du dépôt |
| Audio dans le dépôt | 0 | Aucun WAV, MP3, M4A, FLAC ou OGG trouvé |

Le dossier assets/videos/ ne contient actuellement qu'un fichier de suivi vide et un README expliquant la destination prévue pour des rendus de validation mécanique. Il n'y a pas de film prêt à être monté.

Le plan de production V2 mentionne un ancien pilote parking de 10 secondes, mais le fichier vidéo correspondant n'est pas présent dans l'arborescence auditée. Il est donc considéré comme **non disponible dans le dépôt actuel**, et non comme une ressource réutilisable garantie.

## 2. Inventaire des animations existantes

Les huit GIF ont été inspectés pour vérifier leur taille, leur nombre d'images et leur durée nominale.

| Fichier | Dimensions | Images | Durée nominale | Usage possible |
|---|---:|---:|---:|---|
| controller_driven_nominal_v1.gif | 1000×740 | 64 | 9,60 s | Illustration du cycle nominal de supervision |
| controller_driven_blocked_FR_v1.gif | 1000×740 | 20 | 3,00 s | Insert de détection d'un module bloqué |
| controller_driven_blocked_FR_watchdog_v1.gif | 1000×740 | 21 | 3,15 s | Insert de surveillance d'absence de progression |
| controller_driven_lock_signal_drop_RR_v1.gif | 1000×740 | 66 | 9,90 s | Illustration de perte d'un signal de verrouillage |
| controller_driven_sensor_invalid_FR_v1.gif | 1000×740 | 19 | 2,85 s | Illustration de capteur invalide |
| controller_driven_sensor_spike_FR_v1.gif | 1000×740 | 19 | 2,85 s | Illustration de mesure aberrante |
| controller_driven_slow_FL_v1.gif | 1000×740 | 20 | 3,00 s | Illustration de désynchronisation |
| vehicle_lift_sequence_v1.gif | 1100×820 | 53 | 7,42 s | Animation cinématique de levage |

**Limite commune :** ces GIF sont des visualisations techniques ou de supervision. Ils ne sont pas des séquences cinématographiques finales, ne sont pas tous en 16:9 et peuvent nécessiter un recadrage, une reconstruction ou une réanimation adaptée au film.

## 3. Ressources classées par séquence

### Séquences 1 et 2 — Recherche d'une place, difficulté et transition (00:00–01:05)

**Ressources existantes :**
- cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf : enveloppe de référence du véhicule, utile pour les proportions et les études d'encombrement.
- assets/renders/robot_underbody_camera_descent_v1.png : image de référence possible pour préparer la transition sous le véhicule.
- assets/renders/robot_mechanism_studio_vehicle_opaque_v7.png : vue de la voiture opaque en studio, pas une scène de parking.

**État :** insuffisant pour réaliser les plans d'ouverture.

**À créer :**
- décor complet de parking couvert / commercial ;
- voiture extérieure de production avec carrosserie détaillée ;
- deux véhicules voisins cohérents ;
- circulation du véhicule principal et recherche d'une place ;
- manœuvre d'approche et cadrages cinématographiques ;
- séquence de pause, question narrative et transition caméra sous caisse.

L'enveloppe Elantra est un modèle de référence géométrique ; elle ne doit pas être considérée comme une carrosserie commerciale finale prête à être utilisée dans un film publicitaire.

### Séquence 3 — Révélation des plateformes (01:05–01:25)

**Ressources existantes :**
- assets/renders/robot_mechanism_studio_transparent_overview_v7.png ;
- assets/renders/robot_mechanism_studio_vehicle_opaque_v7.png ;
- assets/renders/robot_mechanism_studio_board_v7.png ;
- assets/renders/vehicle_two_robot_tread_lift_system_v1.png ;
- cad/assemblies/vehicle-robot/vehicle_two_robot_tread_lift_system_v1.gltf.

**État :** bonne base visuelle pour la révélation de l'architecture.

**À créer / vérifier :**
- scène de studio 3D animable avec le véhicule et les deux plateformes ;
- transition d'opacité cohérente ;
- mouvements caméra de sortie sous caisse vers vue trois-quarts puis vue de dessus ;
- harmonisation du véhicule et des plateformes avec les plans extérieurs.

### Séquence 4 — Approche, insertion et déploiement (01:25–02:00)

**Ressources existantes :**
- assets/renders/robot_approach_plan6_8_storyboard_v1.png ;
- assets/renders/robot_approach_main_view_v1.png ;
- assets/renders/robot_approach_plan6_8_v1_inspect.png ;
- assets/renders/robot_underbody_insertion_storyboard_v1.png ;
- assets/renders/robot_underbody_insertion_main_v1.png ;
- assets/renders/robot_underbody_insertion_closeup_v1.png ;
- assets/renders/robot_underbody_inserted_v1.png ;
- assets/renders/robot_underbody_arms_deployed_v1.png ;
- simulation/results/robot_approach_trajectory_v1.csv ;
- simulation/results/robot_underbody_insertion_trajectory_v1.csv.

**État :** storyboards, vues de contrôle et traces de scénarios existent ; aucun clip vidéo final d'approche / insertion n'a été trouvé.

**À créer :**
- animation continue des deux plateformes ;
- raccords temporels entre approche, pré-alignement, insertion et déploiement ;
- continuité de mouvement des huit bras ;
- mouvement caméra en vue de dessus et transition vers vue basse.

### Séquence 5 — Examen des quatre modules (02:00–02:25)

**Ressources existantes :**
- assets/renders/robot_mechanism_studio_front_axle_detail_v7.png ;
- assets/renders/robot_mechanism_studio_rear_axle_detail_v7.png ;
- assets/renders/robot_front_wheel_contact_exposed_v3.png ;
- assets/renders/robot_rear_wheel_contact_exposed_v3.png ;
- assets/renders/robot_wheel_contact_exposed_board_v3.png ;
- assets/renders/underbody_detail_front_left_mechanism_v4.png ;
- assets/renders/underbody_detail_front_left_side_v4.png ;
- assets/renders/underbody_detail_mechanisms_top_v4.png ;
- assets/renders/underbody_detail_rear_left_mechanism_v4.png.

**État :** bonne base de vues de détail ; l'orbite cinématographique autour des quatre roues reste à produire.

**À créer :**
- caméra orbitale continue ;
- raccords entre les quatre modules ;
- macros sur les deux bras et les trois rouleaux par bras ;
- vérification visuelle du contact sous bande de roulement.

### Séquence 6 — Mécanisme de levage et verrouillage (02:25–02:55)

**Ressources existantes :**
- assets/renders/wheel_lift_mechanism_design_board_v1.jpg ;
- assets/renders/wheel_lift_module_deployed_v1.png ;
- assets/renders/wheel_lift_module_raised_v1.png ;
- assets/renders/wheel_lift_module_exploded_v1.png ;
- assets/renders/tr24x5_wedge_lift_storyboard_v1.jpg ;
- assets/renders/tr24x5_wedge_lift_displacement_mujoco_v3.png ;
- assets/renders/tr24x5_screw_torque_mujoco_v3.png ;
- assets/animations/vehicle_lift_sequence_v1.gif ;
- assets/renders/four_wheel_vehicle_lift_plan12_board_v1.png ;
- assets/renders/four_wheel_vehicle_lift_raised_v1.png.

**État :** très bonne base d'images techniques et plusieurs animations de principe. Le GIF dédié v3 de la cale TR24×5 n'est pas présent dans l'arborescence auditée ; les vues et résultats PNG v3, eux, sont présents.

**À créer :**
- animation claire et fidèle de la rotation vis, translation horizontale de la cale, montée verticale du chariot ;
- gros plan sur le verrou représenté de façon schématique ;
- raccord entre un module détaillé et la vue globale des quatre modules ;
- vérifier que la visualisation finale ne suggère pas une intégration physique déjà validée.

### Séquence 7 — Déplacement et perception embarquée (02:55–03:30)

**Ressources existantes :**
- assets/renders/vehicle_transport_plan13_board_v1.png ;
- assets/renders/vehicle_transport_plan13_hud_board_v1.png ;
- assets/renders/vehicle_transport_plan13_hud_v1_inspect.png ;
- assets/renders/robot_front_sensor_view_v1.png ;
- assets/renders/robot_rear_sensor_view_v1.png ;
- assets/renders/vehicle_transport_pedestrian_safety_plan14_board_v1.png ;
- assets/animations/controller_driven_nominal_v1.gif ;
- assets/renders/controller_driven_3d_fault_gallery_v1.jpg.

**État :** storyboard de transport, vues de capteurs et supervision logicielle existent. Les images des vues de capteurs sont de faible résolution (320×480 pour la vue avant vérifiée) et sont à réévaluer avant utilisation en gros plan. Aucun film de transport ni navigation autonome intégrée n'a été trouvé.

**À créer / compléter :**
- animation de locomotion des deux plateformes transportant le véhicule ;
- séquence caméra latérale et vue de dessus ;
- design graphique sobre de position / orientation / trajectoire ;
- éventuelle représentation des capteurs, après définition de leur implantation réelle ;
- pas de promesse de navigation réelle avant intégration.

### Séquence 8 — Caméras fixes et détection des places (03:30–04:00)

**Ressources existantes :**
- aucun rendu ou clip identifié dans le dépôt qui montre une infrastructure de caméras fixes détectant les places d'un parking.

**État :** séquence à produire presque entièrement.

**À créer :**
- décor de parking équipé de caméras fixes ;
- champs de vision des caméras ;
- images / vues de surveillance stylisées ;
- détection des places libres et occupées ;
- carte commune du parking et représentation d'une place cible ;
- liaison conceptuelle des coordonnées vers le système de supervision.

Cette séquence doit porter une mention d'architecture d'intégration envisagée.

### Séquence 9 — Dépose et restitution (04:00–04:35)

**Ressources existantes :**
- assets/renders/vehicle_deposit_plan14_board_v1.png ;
- assets/renders/vehicle_deposit_plan14_lowering_v1_inspect.png ;
- assets/renders/platform_withdrawal_plan15_board_v1.png ;
- assets/renders/platform_withdrawal_plan15_v1_inspect.png ;
- assets/renders/driver_handoff_safety_layout_v1.png ;
- assets/renders/four_wheel_vehicle_lift_lowering_v1.png ;
- assets/renders/four_wheel_vehicle_lift_returned_v1.png.

**État :** des vues et storyboards existent pour la dépose et le retrait. Aucun asset dédié à la demande de restitution sur téléphone, à la recherche du véhicule stationné et à une seconde mission de récupération n'a été identifié.

**À créer :**
- animation de dépose et repli des bras ;
- retrait complet des plateformes ;
- ellipse temporelle ;
- écran très simple de demande « Récupérer mon véhicule » ;
- localisation du véhicule et trajet des plateformes vers son emplacement ;
- deuxième prise en charge et transport vers une zone de restitution.

La restitution reste un scénario cible, pas une fonction démontrée.

### Séquence 10 — Conclusion (04:35–04:55)

**Ressources existantes :**
- assets/renders/vehicle_two_robot_tread_lift_system_v1.png ;
- assets/renders/parking_robot_compact_v2_deployed_iso.png ;
- assets/renders/wheel_lift_mechanism_design_board_v1.jpg ;
- assets/renders/double_nut_deployment_transmission_v3_board.png ;
- assets/renders/arm_pivot_support_frame_v2_board.png ;
- assets/animations/controller_driven_nominal_v1.gif ;
- assets/renders/controller_driven_3d_fault_gallery_v1.jpg ;
- assets/renders/lift_fault_injection_v1.png.

**État :** suffisamment de ressources techniques existent pour composer le montage final après sélection et validation visuelle.

**À créer :**
- montage et habillage final ;
- carton titre ;
- finition typographique ;
- composition sonore et export.

## 4. Ressources 3D disponibles

L'audit a trouvé :
- 22 exports GLTF et 4 STL dans cad/exports/ ;
- 5 assemblages GLTF dans cad/assemblies/ ;
- notamment l'enveloppe de référence elantra_se_2025_reference_envelope.gltf, les plateformes compactes, les mécanismes de bras et de levage, les transmissions et l'assemblage à deux plateformes.

Les modèles sont utiles comme base de scènes et d'animation. Leur présence ne garantit pas, à elle seule, qu'ils soient des modèles automobiles de production, texturés, riggés, optimisés et prêts pour un rendu cinématographique.

## 5. Bloqueurs transversaux avant production

1. **Véhicule de film :** choisir et figer un modèle extérieur complet, son apparence, sa couleur et ses matériaux. L'enveloppe CAO de référence ne suffit pas pour les plans extérieurs.
2. **Parking :** construire un décor unique réutilisable pour toutes les scènes extérieures, avec repères de places cohérents.
3. **Plateformes :** préparer une scène 3D maître à partir des exports GLTF, vérifier les pivots / origines / échelles, les matériaux et la géométrie pour l'animation.
4. **Animations :** convertir les storyboards, trajectoires CSV et états simulés disponibles en séquences 3D continues et raccordables.
5. **Vision du parking :** concevoir les plans d'illustration de caméras fixes et de détection des places ; aucun asset existant ne couvre cette brique.
6. **Récupération :** créer la seconde mission et la demande de restitution sous forme de scénario visuel.
7. **Audio :** enregistrer ou générer la voix off française, sélectionner une musique avec droits d'utilisation clairs et produire les ambiances / effets.
8. **Montage :** choisir le pipeline de rendu et de montage, puis vérifier le ratio 16:9, la cadence, la résolution, la colorimétrie et la durée.
9. **Transparence technique :** marquer comme conceptuelles les scènes de localisation, navigation, caméras de parking et restitution non intégrées.

## 6. Ordre de préparation recommandé

1. Construire la **bible visuelle** du véhicule principal, des véhicules voisins, du parking et des plateformes.
2. Préparer une **scène 3D maître** du véhicule et des deux plateformes en studio, avec matériaux opaques / transparents cohérents.
3. Auditer et sélectionner les exports CAO pour les plans techniques ; corriger échelle, origines, pivots, normals et matériaux si nécessaire.
4. Produire les animations mécaniques en utilisant les trajectoires et états simulés conservés dans le dépôt.
5. Construire le décor du parking et ses plans de caméra.
6. Créer les visualisations de caméras fixes, de places libres et de restitution à la demande.
7. Faire une prévisualisation sans voix ni musique pour valider les raccords, la lisibilité et le timing.
8. Enregistrer la voix off, poser la musique et les effets sonores.
9. Effectuer le contrôle qualité et exporter le film final.

## 7. Limites de cet audit

- L'audit couvre les fichiers présents dans le dépôt local au moment de l'inspection ; il ne récupère pas automatiquement les fichiers qui pourraient exister ailleurs sur le disque, dans un cloud ou dans d'anciens dossiers non suivis.
- Le nom d'un asset ne garantit pas sa qualité visuelle finale : chaque ressource sélectionnée devra faire l'objet d'une inspection à l'écran.
- Aucun fichier vidéo ou audio de production n'a été trouvé dans le dépôt.
- Aucun rendu vidéo n'a été lancé dans le cadre de cet audit.
- Les deux documents de scénario et de découpage sont locaux et non commités à ce stade.
