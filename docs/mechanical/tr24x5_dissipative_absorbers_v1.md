# Comparaison amortisseur hydraulique / écrasement contrôlé — V1

Date : 20 décembre 2026. Comparaison de courbes force-course idéalisées uniquement, pas de composants ni de dimensionnement.

## Base et méthode

La charge d'entrée est 7 063,2 N par roue, hypothèse non vérifiée. On suppose un seul canal de retenue capable de porter toute la charge, sans crédit de partage entre côtés. Chutes initiales : 6,25 / 8,25 / 12,25 / 20,5 mm. Courses : 10 / 15 / 20 / 25 / 30 mm.

L'énergie demandée est E = P × (chute initiale + course d'arrêt). Pour le concept hydraulique, la force est représentée par une rampe linéaire idéale entre un pic et un plateau ; le rapport pic/plateau est balayé 1 à 2 et l'aire trapézoïdale de la courbe force-course est ajustée à l'énergie demandée. C'est une forme de courbe abstraite, pas un amortisseur mesuré.

Pour l'écrasement contrôlé, le modèle suppose un plateau idéal (0,7 à 1,1 fois la force moyenne énergétique) et un pic d'initiation illustratif à 1,25 fois le plateau. Il ne simule ni pliage, ni flambement, ni rupture, ni séquence d'écrasement réelle.

## Exemple à 8,25 mm de chute et 20 mm de course

Énergie à gérer sous la charge hypothétique : 199,5 J. Les courbes hydrauliques idéalisées donnent des pics de 9,98 à 19,95 kN selon le rapport pic/plateau, pour une aire force-course égale à l'énergie cible. Le concept d'écrasement à 0,7 et 0,9 fois la force moyenne ne gère respectivement que 139,7 et 179,6 J : insuffisant pour l'énergie de l'exemple. À 1,0, il atteint l'énergie cible avec un pic d'initiation illustratif de 12,47 kN ; à 1,1, il excède l'énergie cible, mais cela ne garantit ni un arrêt maîtrisé ni un pic acceptable.

## Comparaison qualitative

- Hydraulique : potentiellement réglable et réutilisable ; dépend des joints, fluide, température, débit, valves, vitesse et maintenance. Les pics transitoires réels peuvent dépasser la courbe statique.
- Écrasement contrôlé : peut être passif et inspectable après événement ; généralement consommable, sensible à la géométrie, au matériau, aux tolérances, au flambement et à la répétabilité. Il faut éviter les fragments ou la perte de retenue après écrasement.
- Les deux doivent avoir une butée de fin de course et une retenue anti-rebond indépendantes ; la broche ne doit pas transmettre un choc non contrôlé dans un petit axe ou une oreille.

## Livrables

- Script : `simulation/experiments/mechanical-design/compare_tr24x5_dissipative_absorbers_v1.py`
- Résultats CSV/JSON : `simulation/results/tr24x5_dissipative_absorbers_v1/`
- 160 cas : 4 chutes × 5 courses × 4 paramètres pour chacun des deux concepts.

## Limites

Toutes les courbes sont idéalisées et non mesurées. Pas de dynamique temporelle, hydraulique détaillée, température, vieillissement, écrasement géométrique, FEA, fatigue, essais ou revue indépendante. La charge est hypothétique. Aucun concept n'est sélectionné ni autorisé pour lever un véhicule.
