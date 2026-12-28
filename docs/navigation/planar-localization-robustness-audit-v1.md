# Fusion de localisation plane — audit de robustesse logiciel v1

**Date :** 28 décembre 2026  
**Statut :** `PLANAR_FUSION_SOFTWARE_SCREEN_COMPLETE_FIELD_VALIDATION_PENDING`  
**Tâche :** `PER-07` (partielle)

## 1. Chaîne de localisation existante

`src/navigation/localization.py` fournit un filtre EKF plan à quatre états : position monde `x/y`, cap `yaw` et biais du gyroscope `z`. La prédiction reçoit la vitesse de translation du corps estimée par cinématique des roues. La vitesse angulaire provient du gyroscope lorsqu'il est disponible, corrigée par le biais estimé ; sinon le filtre revient à la vitesse de lacet reconstruite par les roues. Une pose plane externe corrige `x/y/yaw` et rend le biais gyroscopique observable au cours du temps. Le résidu normalisé (NIS) est contrôlé avant correction, et les poses aberrantes sont rejetées.

`src/navigation/localization_health.py` supervise la fraîcheur des sources, le nombre de rejets et l'incertitude. Il distingue `HEALTHY`, `DEGRADED` (réduction de vitesse) et `FAULT` (demande d'arrêt coordonné par le contrôleur propriétaire). Ces seuils restent des paramètres de démonstration et ne sont pas des limites de sûreté certifiées.

## 2. Scénarios déjà présents et rejoués

### Route multi-waypoints

Le script `simulation/experiments/mobility/generate_compact_v2_localized_multiwaypoint_route_v2.py` a été rejoué le 28 décembre 2026. La route a terminé ses quatre waypoints en 7,98 s simulées. Au dernier échantillon, l'erreur de pose fusionnée au milieu des deux plateformes était de 1,95 mm et 0,00112 rad ; l'erreur de l'odométrie seule était de 9,94 mm et 0,00960 rad. Le biais gyroscopique estimé était 0,01783 rad/s pour 0,018 rad/s injecté. 394 poses externes ont été disponibles et acceptées, sans rejet dans ce parcours.

### Injection de pertes

Le script `simulation/experiments/mobility/audit_compact_v2_localization_fault_response_v1.py` confirme deux comportements :

- perte IMU seule de 1 s : passage temporaire à `DEGRADED`, retour à `HEALTHY` à la récupération, route terminée en 8,46 s ;
- perte de pose externe : `DEGRADED` après la grâce de fraîcheur, puis `FAULT` et arrêt de la trajectoire à 1,78 s simulée.

Ces essais utilisent des pertes logicielles planifiées ; ils ne couvrent pas les défauts électriques, protocolaires ou temporels d'un produit réel.

## 3. Balayage à graines multiples

Le nouveau script `simulation/experiments/navigation/audit_planar_localization_seed_sweep_v1.py` exécute 12 graines, 10 s par essai, à 50 Hz. Le profil de mouvement combine translation avant, translation latérale, rotation et mouvement combiné. Les modèles injectent des glissements de roues distincts (2 % avant, 3,5 % arrière), bruit d'encodeurs, retard/lag actionneur, biais/bruit/pertes du gyroscope et bruit/pertes de pose externe. Des poses externes aberrantes sont aussi injectées à un taux conditionnel de 1,5 %.

Résultats de cette série fixe :

| Métrique | Moyenne sur 12 graines |
|---|---:|
| Erreur finale de position fusionnée | 0,00834 m |
| Erreur finale position — roues seules | 0,01850 m |
| Erreur finale cap fusionné | 0,00153 rad |
| Erreur finale cap — roues seules | 0,01557 rad |
| Biais gyroscopique estimé | 0,01817 rad/s |
| Écart-type position final annoncé par filtre | 0,01133 m |
| Écart-type cap final annoncé par filtre | 0,00635 rad |
| Graines où la fusion a une erreur finale inférieure aux roues seules | 12 / 12 |

Les 12 essais rejettent les poses aberrantes ajoutées au flux externe. Le JSON contient tous les résultats individuels ; le CSV contient une ligne par graine. Artefacts :

- `simulation/results/planar_localization_multiseed_robustness_v1.json`
- `simulation/results/planar_localization_multiseed_robustness_v1.csv`

## 4. Tests et reproduction

```bash
python3 simulation/experiments/mobility/generate_compact_v2_localized_multiwaypoint_route_v2.py
python3 simulation/experiments/mobility/audit_compact_v2_localization_fault_response_v1.py
python3 simulation/experiments/navigation/audit_planar_localization_seed_sweep_v1.py
python3 -m pytest -q tests/test_planar_localization.py tests/test_localization_health.py \
  tests/test_trajectory_localization_integration.py tests/test_localization_fault_response.py \
  tests/test_planar_localization_seed_sweep_v1.py
```

Les tests ciblés couvrent intégration, biais, wrap d'angle, rejet d'innovation, covariance, pertes de capteurs, escalade de santé, arrêt et récupération après reset vérifié.

## 5. Limites et entrées manquantes

- La pose absolue simulée est construite depuis la vérité terrain du plant avec bruit et pertes. Ce n'est pas une caméra, un système UWB/GNSS ni un algorithme de scan matching LiDAR.
- Le filtre reste plan ; aucun état de vitesse verticale, roulis, tangage, hauteur ou biais accéléromètre n'est estimé.
- Les roues et capteurs sont des modèles logiciels simplifiés ; leurs distributions ne sont pas calibrées sur des composants choisis.
- Pas d'horodatage matériel, compensation de latence, synchronisation réseau, estimation de dérive temporelle ni banc de mesure réel.
- La carte LiDAR ajoutée est statique et synthétique ; aucune association scan-carte, odométrie visuelle, fermeture de boucle ou localisation autonome par perception n'est implémentée.
- Les seuils de covariance/NIS et temporisations demandent une analyse de sûreté, des exigences de disponibilité et une validation avec matériel réel. Le superviseur logiciel ne remplace pas un arrêt d'urgence matériel.

**Décision :** `PER-07` peut passer à `PARTIAL` car le filtre et le superviseur disposent de scénarios et tests logiciels reproductibles. La localisation par fusion de sources réelles et sa validation sur les deux plateformes restent non terminées. `NAV-01` et `NAV-02` ne sont pas débloqués par ce rapport ; `MOB-01` reste bloqué par `ROB-02`.
