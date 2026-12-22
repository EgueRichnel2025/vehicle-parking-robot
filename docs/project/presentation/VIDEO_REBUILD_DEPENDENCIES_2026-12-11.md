<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# État des scripts de vidéo — 11 décembre 2026

## Film maître V3

video/build_demo_film_v3.py est conservé comme script d’assemblage, mais le film maître n’est plus présent dans le dépôt. Le script attend les douze clips ci-dessous sous assets/animations/ :

| Clip attendu | État après le nettoyage utilisateur |
|---|---|
| driver_handoff_plan5_v1.mp4 | absent |
| robot_approach_plan6_8_v1.mp4 | absent |
| robot_mechanism_studio_plan9_11_v7.mp4 | présent |
| double_nut_deployment_transmission_v3.mp4 | absent |
| robot_underbody_insertion_cutaway_v2.mp4 | absent |
| four_wheel_vehicle_lift_plan12_v1.mp4 | absent |
| vehicle_transport_plan13_hud_v1.mp4 | absent |
| vehicle_transport_pedestrian_safety_plan14_v1.mp4 | absent |
| vehicle_deposit_plan14_lowering_v1.mp4 | absent |
| platform_withdrawal_plan15_v1.mp4 | absent |
| full_arm_retraction_plan16_v1.mp4 | absent |
| final_parking_aerial_plan20_v1.mp4 | absent |

Le script n’est donc pas exécutable jusqu’au bout avec les seuls médias actuellement présents. Les résultats numériques de simulation, les modèles CAD et plusieurs générateurs de séquences restent disponibles pour reconstruire progressivement les clips manquants.

## Générateurs conservés

- video/render_supermarket_mujoco_inset_v1.py : générateur autonome d’un inset MuJoCo ; sa sortie a été déplacée vers assets/videos/mechanical-validation/.
- video/render_navigation_hud_plan13_v1.py : nécessite la vidéo nominale de transport en entrée.
- video/render_pedestrian_safety_plan14_v1.py : nécessite la vidéo nominale de transport et les résultats d’arrêt obstacle conservés.
- video/render_final_parking_aerial_plan20_v1.py : utilise le monde MuJoCo simulation/worlds/parking_surface_scene_v1.xml.

Le générateur combiné build_supermarket_mechanical_proof_v12.py a été retiré : il dépendait du script de scène V17, supprimé avec l’ancien monde de parking.
