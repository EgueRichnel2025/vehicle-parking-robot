<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Simulation 3D pilotée par le superviseur — v1

Date : 10 décembre 2026

## Architecture de la boucle fermée

Le script simulation/experiments/dynamics/controller_driven_3d_v1.py exécute à chaque pas de 0,1 s :
1. le modèle de plante met à jour l'extension des bras, les quatre hauteurs, les charges et les états de capteurs ;
2. le même objet Sensors est fourni à LiftSupervisor.update() ;
3. le contrôleur modifie son état et ses commandes ;
4. le moteur de rendu VTK dessine les quatre positions simulées, l'état des verrous, le frein de maintien et l'autorisation de déplacement.

Les images sont échantillonnées toutes les 0,2 s ainsi qu'à chaque transition d'état. Les GIF sont des relectures accélérées ; le temps simulé et l'état du contrôleur sont indiqués dans chaque image.

## Scénarios reliés au rendu

| Scénario | État final | Détection / temps | Permis déplacement |
|---|---|---|---|
| Nominal | READY | 12,4 s ; quatre roues à 40 mm et quatre verrous confirmés | true |
| FL lent | FAULT | 3,8 s ; écart de 1,2 mm | false |
| FR bloqué | FAULT | 3,7 s ; écart de 1,5 mm | false |
| FR bloqué, autres axes à 1 mm/s | FAULT | 4,0 s ; watchdog absence de progression | false |
| Capteur FR invalide | FAULT | 3,5 s ; indicateur de validité | false |
| Saut du capteur FR | FAULT | 3,5 s ; saut de 8,5 mm / 0,1 s | false |
| Signal verrou RR perdu après READY | FAULT | 12,6 s ; perte de confirmation du verrou | false |

Pour chaque état FAULT, les quatre commandes d'arrêt sont actives et les freins de maintien restent commandés. Les hauteurs affichées sont celles enregistrées dans l'objet capteurs transmis au contrôleur : elles ne sont plus calculées à partir d'une timeline d'animation indépendante.

## Sorties

- assets/animations/controller_driven_nominal_v1.gif
- assets/animations/controller_driven_slow_FL_v1.gif
- assets/animations/controller_driven_blocked_FR_v1.gif
- assets/animations/controller_driven_blocked_FR_watchdog_v1.gif
- assets/animations/controller_driven_sensor_invalid_FR_v1.gif
- assets/animations/controller_driven_sensor_spike_FR_v1.gif
- assets/animations/controller_driven_lock_signal_drop_RR_v1.gif
- assets/renders/controller_driven_3d_fault_gallery_v1.jpg
- assets/renders/controller_driven_height_spread_v1.png
- simulation/results/controller_driven_3d_v1.csv
- simulation/results/controller_driven_3d_summary_v1.json

## Validation et limites

Le banc exécute réellement LiftSupervisor.update() avant chaque rendu. Les sept scénarios attendus passent les assertions. Ce résultat démontre le couplage logiciel entre capteurs simulés, automate, positions animées et affichage des défauts.

Ce n'est pas une simulation physique complète : la plante reste déterministe, il n'y a pas de contact pneu/rouleau calculé, de collision, de déformation pneumatique, de suspension, de jeu, d'irrégularité de sol, de modèle de freinage ou de charge dynamique. La carrosserie est une enveloppe translucide simplifiée. La mécanique et les seuils sont encore à valider. Il ne s'agit ni d'un hardware-in-the-loop ni d'une certification de sécurité.