<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Sensibilité vitesse / viscosité du roulement distal 6204

**Statut : criblage paramétrique de charge minimale. Ce document ne valide ni le roulement, ni son ajustement coulissant, ni le système de levage.**

## 1. Objet

La comparaison d'architectures précédente évaluait le roulement distal à 300 tr/min, régime explicitement illustratif. Le pré-dimensionnement cinématique déjà présent dans le dépôt décrit une levée en 8 s, avec 426,92 tr/min moyens et 640,38 tr/min de pointe sur la vis. Le résultat à 300 tr/min ne représente donc pas le régime de pointe de la trajectoire proposée.

Cette étude reprend la réaction radiale calculée sur le support distal de l'architecture C (SKF 3204 A côté entraînement + SKF 6204 distal non-localisant) et balaie le temps de levée ainsi que la viscosité cinématique de l'huile de base à la température réelle du roulement.

## 2. Entrées et méthode

| Entrée | Valeur | Origine / statut |
|---|---:|---|
| Course horizontale de cale | 284,615 mm | Dimensionnement cinématique existant |
| Avance de vis | 5 mm/tr | Vis conceptuelle TR24×5 |
| Tours par levée | 56,923 tr | Course / avance |
| Profil de vitesse | Smoothstep | Profil repris du pré-dimensionnement moteur |
| Rapport pointe / moyenne | 1,5 | Hypothèse de trajectoire existante |
| Vitesse moyenne de référence | 426,92 tr/min | Étude moteur, levée 8 s |
| Vitesse de pointe de référence | 640,38 tr/min | Étude moteur, levée 8 s |
| Réaction radiale distale | 8,00 N environ | Modèle poutre de l'architecture C |
| SKF 6204 : kᵣ | 0,025 | Donnée catalogue reprise dans l'étude d'architecture |
| Diamètre moyen dₘ | 33,5 mm | (20 + 47) / 2 mm |

La formule SKF utilisée pour le criblage du roulement rigide à billes est :

**Fᵣₘ = kᵣ × (ν × n / 1 000)^(2/3) × (dₘ / 100)²**, en kN.

Le minimum est évalué au régime de pointe, plus contraignant que la vitesse moyenne pour cette équation. Le domaine balayé va de 5 à 30 s par levée et de 5 à 150 mm²/s de viscosité cinématique. Le calcul ne suppose aucune viscosité d'huile définitive.

> Pour une graisse, la valeur à employer dans ce type de vérification est la viscosité de l'huile de base à la température de fonctionnement, pas seulement le grade ISO VG indiqué sur le bidon. La formulation et la température réelles ne sont pas encore connues.

## 3. Résultat au profil de 8 secondes

Pour 56,923 tours en 8 s :
- vitesse moyenne : **426,92 tr/min** ;
- vitesse de pointe : **640,38 tr/min** ;
- viscosité maximale théorique pour satisfaire juste le minimum à la pointe : **7,52 mm²/s**.

| Viscosité de l'huile de base à chaud | Charge minimale SKF à 640,38 tr/min | Charge distale calculée | Rapport charge réelle / minimum | Critère mathématique |
|---:|---:|---:|---:|---|
| 5 mm²/s | 6,09 N | 7,94–8,00 N | 1,31 | atteint |
| 7,5 mm²/s | 7,99 N | 7,94–8,00 N | ≈ 1,00 | limite, aucune réserve utile |
| 10 mm²/s | 9,68 N | 7,94–8,00 N | 0,83 | non atteint |
| 12 mm²/s | 10,93 N | 7,94–8,00 N | 0,73 | non atteint |
| 15 mm²/s | 12,68 N | 7,94–8,00 N | 0,63 | non atteint |
| 20 mm²/s | 15,36 N | 7,94–8,00 N | 0,52 | non atteint |
| 32 mm²/s | 21,01 N | 7,94–8,00 N | 0,38 | non atteint |
| 46 mm²/s | 26,76 N | 7,94–8,00 N | 0,30 | non atteint |
| 68 mm²/s | 34,73 N | 7,94–8,00 N | 0,23 | non atteint |
| 100 mm²/s | 44,91 N | 7,94–8,00 N | 0,18 | non atteint |

La valeur limite de 7,52 mm²/s ne doit pas être interprétée comme une cible de conception confortable : à 7,5 mm²/s, le rapport est pratiquement égal à 1 et la réaction issue du modèle poutre est elle-même approximative. Le cas 8 s n'est donc pas acceptable avec une hypothèse de viscosité de 10 ou 15 mm²/s.

## 4. Effet de la durée de levée

La vitesse moyenne est calculée par `n_moy = 56,923 × 60 / t`; la vitesse de pointe vaut 1,5 fois cette moyenne.

| Temps de levée | Vitesse moyenne | Vitesse de pointe | Viscosité maximale théorique à la pointe |
|---:|---:|---:|---:|
| 5 s | 683,1 tr/min | 1 024,6 tr/min | 4,70 mm²/s |
| 6 s | 569,2 tr/min | 853,8 tr/min | 5,64 mm²/s |
| 8 s | 426,9 tr/min | 640,4 tr/min | 7,52 mm²/s |
| 10 s | 341,5 tr/min | 512,3 tr/min | 9,40 mm²/s |
| 12 s | 284,6 tr/min | 426,9 tr/min | 11,28 mm²/s |
| 15 s | 227,7 tr/min | 341,5 tr/min | 14,10 mm²/s |
| 16 s | 213,5 tr/min | 320,2 tr/min | 15,04 mm²/s |
| 18 s | 189,7 tr/min | 284,6 tr/min | 16,92 mm²/s |
| 20 s | 170,8 tr/min | 256,2 tr/min | 18,80 mm²/s |
| 24 s | 142,3 tr/min | 213,5 tr/min | 22,56 mm²/s |
| 30 s | 113,8 tr/min | 170,8 tr/min | 28,20 mm²/s |

Pour 15 mm²/s, le calcul inverse donne une vitesse maximale d'environ 320,8 tr/min. Avec le profil de pointe à 1,5 fois la moyenne, il faut donc environ **16 s** pour une levée de 56,923 tours. Cette durée atteint tout juste le seuil du modèle et ne constitue pas une sélection de motorisation.

## 5. Comparaison avec le NU 204 ECP

La réaction distale reste d'environ 7,94–8,00 N. Avec la formule de charge minimale du NU 204 ECP et ses données catalogue reprises dans le dépôt, le minimum est d'environ :
- 102,7 N à 426,92 tr/min moyens ;
- 103,5 N à 640,38 tr/min de pointe.

Le NU distal ne reçoit ainsi qu'environ 7,7 % du minimum calculé à la pointe. Changer 300 tr/min pour la vitesse cinématique existante ne résout donc pas le problème de sous-charge du NU.

## 6. Conséquences pour l'architecture

1. **Le cas C (3204 A + 6204 flottant) n'est pas validé pour la trajectoire 8 s** sans démontrer une viscosité de base à chaud extrêmement faible et suffisamment de marge. À 10 mm²/s, il échoue déjà au minimum à la pointe.
2. **Ralentir la trajectoire améliore le critère de charge minimale**, mais augmente le temps de cycle et ne traite pas le risque de fluage de la bague extérieure coulissante.
3. **Le NU 204 ECP distal reste sous-chargé** quelle que soit la comparaison entre 300 et 640 tr/min dans ce modèle ; il ne peut pas être retenu simplement parce qu'il permet le déplacement axial interne.
4. Il faut reprendre la conception du support distal en considérant simultanément le minimum de charge, la rigidité radiale, le déplacement axial, les ajustements, l'anti-fluage, l'étanchéité et la lubrification.
5. Il ne faut pas choisir un lubrifiant pour satisfaire artificiellement cette équation sans vérifier la lubrification du filetage, des autres roulements, la température et les recommandations des fabricants.

Aucune nouvelle architecture n'est sélectionnée à l'issue de ce balayage.

## 7. Limites

- La réaction distale provient d'un modèle poutre Euler–Bernoulli linéaire avec appuis idéalisés ; elle n'est pas une mesure.
- La formule de charge minimale ne vérifie ni la durée de vie ISO 281 modifiée, ni le film lubrifiant, ni les contacts internes, ni le désalignement.
- La charge minimale n'est qu'un critère de criblage ; son respect ne garantit pas un montage fiable.
- Le montage non-localisant du 6204 suppose un glissement axial contrôlé d'une bague. Le fluage, le fretting, l'usure, le jeu radial et la rigidité du logement restent à étudier.
- Le facteur 1,5 entre vitesse de pointe et moyenne est repris d'un profil de simulation, non d'une mesure.
- Le pré-dimensionnement moteur est préliminaire ; les pertes mécaniques et les écarts de couple signalés dans les études antérieures restent à résoudre.
- Aucun calcul SKF SimPro, aucune analyse de logement, aucun essai matériel, aucune validation structurelle et aucune autorisation de levage réel ne sont produits ici.

## 8. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/sweep_tr24x5_distal_6204_minimum_load_v1.py`
- Résultats JSON : `simulation/results/tr24x5_distal_6204_minimum_load_v1/tr24x5_distal_6204_minimum_load_v1.json`
- Sensibilité temps : `simulation/results/tr24x5_distal_6204_minimum_load_v1/lift_time_sensitivity.csv`
- Matrice vitesse / viscosité : `simulation/results/tr24x5_distal_6204_minimum_load_v1/viscosity_speed_matrix.csv`
- Tests : `tests/test_tr24x5_distal_6204_minimum_load_v1.py`

## 9. Références internes

- `docs/mechanical/tr24x5-screw-support-architecture-comparison-v1.md`
- `docs/mechanical/motor-gearbox-sizing-v1.md`
- `docs/mechanical/tr24x5-bearing-load-screen-v2.md`
