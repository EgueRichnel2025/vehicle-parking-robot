# Animation cinématique de piétons sur trottoir protégé — v1

**Date :** 28 décembre 2026  
**Statut :** `KINEMATIC_ARTICULATED_PLACEHOLDERS_CAPTURED_FULL_HUMAN_AND_COLLISION_VALIDATION_PENDING`  
**Tâche :** `ENV-06` (partielle)

## 1. But et périmètre

La scène de référence contenait deux piétons statiques sur le trottoir nord. Ce livrable les anime le long de segments protégés du trottoir, avec une translation cinématique, un léger mouvement vertical/angulaire du corps et des pivots visuels alternés des bras et jambes.

Le MJCF `simulation/worlds/parking_robot_approach_scene_v1.xml` est utilisé comme source en lecture seule. Le script `simulation/experiments/perception/animate_protected_sidewalk_pedestrians_v1.py` crée une copie MJCF temporaire dans le même dossier afin de préserver les chemins relatifs des assets : les racines des deux piétons deviennent des corps mocap, et leurs quatre géométries de membres sont déplacées dans huit corps articulés à un degré de liberté. Le MJCF temporaire est supprimé après chargement du modèle.

Aucun fichier source de scène ou d'asset n'est modifié.

## 2. Routes et profil de mouvement

| Personnage | X départ → X extrême | Y centre | Vitesse maximale observée |
|---|---:|---:|---:|
| `pedestrian_north_west` | −7,80 → −6,80 m | 7,15 m | 0,3142 m/s |
| `pedestrian_north_east` | 7,90 → 6,80 m | 7,15 m | 0,3456 m/s |

Les deux routes suivent un profil sinusoïdal aller-retour de 10 secondes. Les trajectoires sont échantillonnées à 0,10 s : 101 échantillons par personnage, soit 202 lignes dans `pedestrian_trajectory_v1.csv`. Les bornes de trottoir évaluées sont `y=6,73..8,37 m`, avec un rayon horizontal de corps proxy de 0,20 m.

Le modèle de membres emploie 8 pivots MuJoCo (bras/jambe gauche/droit par personnage). Le profil de présentation utilise une cadence de 1,6 Hz, une amplitude de jambe plafonnée à 0,35 rad et une amplitude de bras plafonnée à 0,20 rad, réduites lorsque la vitesse diminue. Les angles sont inversés quand la direction de déplacement s'inverse.

Il s'agit d'une animation cinématique stylisée. Les racines mocap et les angles de pivots sont directement définis dans `MjData`, puis `mj_forward` est appelé. Aucun pas de dynamique ou réponse de contact n'est calculé.

## 3. Contrôle de dégagement 2D

L'audit `audit_route_clearance()` échantillonne chaque route toutes les 0,02 s (501 états par personnage). Il vérifie la bande du trottoir et une liste de mobilier statique proxy : jardinières rectangulaires, potelets, mâts lumineux et panneau de signalisation.

Résultats du profil exécuté :

| Mesure | Nord-ouest | Nord-est |
|---|---:|---:|
| Échantillons contrôlés | 501 | 501 |
| Vitesse maximale | 0,3142 m/s | 0,3456 m/s |
| Marge minimale aux bords/mobilier proxy | 0,22 m | 0,22 m |
| Tous les états dans la zone du trottoir | Oui | Oui |
| Aucun recouvrement avec les proxies statiques | Oui | Oui |

La marge minimale est limitée par la bordure sud du trottoir, et non par une jardinière. Le corps humain est réduit à un disque horizontal de 0,20 m et les obstacles sont des rectangles/cercles en plan ; ce contrôle n'est pas une vérification complète de collision capsule/maillage 3D ni une certification réglementaire.

## 4. Captures et annotations

Le dataset `simulation/results/pedestrian_sidewalk_animation_v1/` contient :

- 16 vues RGB de 480 × 360 pixels : 2 caméras (`CAM_TOP`, `CAM_MAIN`) × 8 instants (0,0 ; 1,6 ; 3,2 ; 4,2 ; 5,8 ; 6,8 ; 8,4 ; 10,0 s) ;
- 16 masques pseudo-sémantiques où les géométries piétons sont classées `pedestrian_or_driver` ;
- 16 masques d'instance : ID 1 pour `pedestrian_north_west`, ID 2 pour `pedestrian_north_east`, 0 pour le fond et les autres géométries ;
- `pedestrian_trajectory_v1.csv` : poses, vitesses, dégagement proxy et angles de pivots à 10 Hz ;
- `pedestrian_animation_manifest_v1.json` : hash source, paramètres, statistiques, échantillons et limites.

Deux animations GIF de revue sont également disponibles :

- `pedestrians_cam_top_v1.gif` : animation de la caméra supérieure ;
- `pedestrians_cam_main_v1.gif` : animation de la caméra générale.

Chaque masque des 16 vues identifie les deux personnages. Les pseudo-labels proviennent des IDs/noms de géométrie MuJoCo, et non d'un détecteur visuel.

## 5. Reproduction et tests

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/perception/animate_protected_sidewalk_pedestrians_v1.py
MUJOCO_GL=egl python -m pytest -q \
  tests/test_pedestrian_motion.py \
  tests/test_pedestrian_sidewalk_animation_v1.py
```

Résultat des tests ciblés le 28 décembre 2026 : **28 passed in 3,75 s**. Les tests couvrent l'aller-retour, la vitesse maximale, la direction, l'alternance des membres, les bornes de trottoir, la visibilité des deux instances dans les deux caméras, les exports et le nettoyage des anciennes captures sans suppression de fichiers externes au dataset.

Le SHA-256 de la scène source enregistré au manifeste est `52d8d171c0fb5d71ed5edf86cf458b2897e829ec25292972f9dacda1a1259fda` ; le même hash a été relu après capture. Aucun MJCF temporaire ne reste dans `simulation/worlds/`.

## 6. Limites et suite

- Les personnages sont des placeholders visuels ; la cinématique des membres est un pivot 1-DOF, pas une marche anatomique.
- Aucun contact pied-sol, équilibre du corps, mouvement du bassin, interaction physique entre personnes ou évitement mutuel n'est calculé.
- Les piétons restent sur le trottoir protégé. Ils ne traversent pas le passage piéton, ne pénètrent pas dans l'allée et ne déclenchent donc pas un arrêt de robot dans ce scénario.
- Aucune détection basée sur l'image, prédiction d'intention, tracking temporel, règle de priorité piétonne ou réponse de sécurité des plateformes n'est implémentée ici.
- Le contrôle de dégagement utilise des proxies 2D simplifiés ; il ne remplace pas un audit géométrique 3D de l'ensemble de la scène.

**Décision :** l'animation cinématique de deux placeholders et ses sorties de visualisation sont disponibles. `ENV-06` reste `PARTIAL` jusqu'à l'animation humaine plus complète, au déplacement sur passage piéton et à l'intégration dans un scénario dynamique de mission avec détection et réponse testées.
