<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — commande de mobilité et odométrie des deux plateformes (V2)

**Statut :** intégration logicielle de référence, simulation uniquement.  
**Date :** 27 décembre 2026.  
**Code :** `src/mobility/limits.py`, `src/mobility/odometry.py`, `src/control/dual_platform_mobility.py`  
**Profil :** `simulation/experiments/mobility/generate_compact_v2_dual_platform_rate_limited_odometry_profile_v2.py`

## Périmètre livré

Cette étape ajoute trois fonctions au modèle cinématique Mecanum V1 :

- limitation des variations de vitesse de corps selon une accélération linéaire maximale et une accélération de lacet maximale ;
- estimation de la vitesse de corps depuis les quatre vitesses de roues et intégration de la pose 2D ;
- émission de consignes communes pour les plateformes avant et arrière, puis comparaison de leurs déplacements estimés depuis leur propre origine.

Il s'agit d'une couche de commande logicielle et d'odométrie. Ce n'est pas encore un asservissement de trajectoire fermé : aucune erreur de pose n'est réinjectée dans la consigne et aucun asservissement de vitesse moteur n'est implémenté.

## Limiteur d'accélération

Le limiteur travaille dans le repère du corps `(x avant, y gauche)`.

Pour la variation de vitesse linéaire `Δv = (Δvx, Δvy)`, il impose :

\[
\|\Delta v\|_2 \le a_{max}\,\Delta t
\]

La variation de lacet est bornée indépendamment :

\[
|\Delta\dot\psi| \le \alpha_{max}\,\Delta t
\]

La norme 2D évite qu'une commande diagonale reçoive deux fois l'accélération maximale en faisant varier séparément X et Y. Après conversion inverse, une désaturation uniforme protège aussi la limite commune de vitesse angulaire des roues. Si cette désaturation intervient, le limiteur est recalé sur la vitesse réalisable, ce qui évite une discontinuité artificielle au pas suivant.

Les limites utilisées dans le scénario — `0,12 m/s²`, `0,18 rad/s²` et `5 rad/s` par roue — sont des paramètres de démonstration logicielle. Elles ne sont pas des capacités sélectionnées pour les moteurs, réducteurs, pneumatiques ou structures.

## Odométrie SE(2)

À chaque intervalle, les quatre vitesses de roues alimentent la cinématique directe en moindres carrés. Le twist estimé `(vx, vy, ω)` est supposé constant pendant `Δt` et intégré par l'exponentielle SE(2), puis transformé dans le repère monde par l'orientation courante. Cette intégration exacte pour un twist constant évite l'approximation d'Euler qui applique simplement `v·Δt` dans l'orientation du début d'intervalle.

Chaque lecture expose le twist reconstruit, les résidus par roue, leur RMS et la pose `(x, y, yaw)`. L'angle de lacet est normalisé dans `[-π, π)`.

## Coordination avant/arrière

`DualPlatformMobilityController.command()` applique le même twist cible et la même période aux deux contrôleurs. Les deux plateformes peuvent conserver des dimensions de roues différentes : leurs vitesses angulaires seront différentes mais leur twist atteignable reste comparable.

`observe()` reçoit les vitesses mesurées des deux jeux de roues et met à jour leurs odométries indépendantes. Il compare ensuite :

- l'écart de déplacement depuis le dernier reset ;
- l'écart de cap ;
- l'écart entre les vitesses de corps reconstruites ;
- l'écart de vitesse de lacet.

Les odométries partent de deux origines locales distinctes. L'écart calculé compare les déplacements depuis reset, pas les poses absolues des robots dans le véhicule.

## Profil numérique de référence

Le profil V2 dure 10 s, échantillonné toutes les 100 ms, avec 101 échantillons pour chaque plateforme (202 lignes au total). Il comprend l'approche, l'alignement latéral, l'ajustement de cap, un déplacement combiné et un arrêt progressif final.

Le profil régénéré confirme :

- accélération linéaire de commande maximale : `0,12 m/s²` ;
- accélération de lacet de commande maximale : `0,18 rad/s²` ;
- vitesse angulaire maximale observée : `3,1901 rad/s` ;
- désaccord de déplacement, cap et twist avant/arrière : `0` dans le cas nominal.

Le retour codeur du profil est **synthétique et idéal** : chaque roue suit exactement la consigne qui lui est envoyée. Ce résultat montre que les interfaces de commande, cinématique directe et intégration d'odométrie sont cohérentes dans le cas sans perturbation ; il ne démontre pas que deux robots physiques resteraient synchronisés.

## Validation logicielle

Les tests couvrent la translation droite et latérale, la rotation pure, l'intégration SE(2) d'un twist combiné, le changement de repère monde, le wrap du lacet, les accélérations vectorielles, la décélération, la désaturation, la cohérence des commandes jumelles et la détection d'un écart de mesure sur une plateforme.

## Limites et travaux requis avant une commande physique

1. Vérifier les mains de rouleaux, les axes et la polarité électrique réelle des huit moteurs.
2. Ajouter les modèles d'actionneurs, délais, rampes de couple/courant, freinage et arrêts de sécurité.
3. Remplacer le retour codeur idéal par des mesures d'encodeurs réelles, avec quantification, bruit, pertes et détection de roue bloquée.
4. Ajouter IMU et localisation externe, estimer les biais et corriger la dérive d'odométrie.
5. Implémenter une commande de suivi de trajectoire avec erreur de pose, synchronisation tolérante, watchdog, perte de communication et arrêt coordonné.
6. Valider les accélérations/jerks, le glissement et les trajectoires dans un simulateur dynamique avec contact sol, obstacles et châssis complets.
7. Relever les charges, sélectionner les motoréducteurs et valider mécaniquement l'encombrement Mecanum, toujours hors enveloppe initiale.

Aucune capacité de traction, aucun freinage, aucune précision de localisation, aucun levage réel, aucune sécurité véhicule et aucune autorisation de fabrication ne sont établis par cette étape.
