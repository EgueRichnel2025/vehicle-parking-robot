# Rattrapeur unique : simulation transitoire 1D V1

Date : 20 décembre 2026. Présélection dynamique simplifiée, sans composant réel ni dimensionnement.

## Hypothèses

La force verticale est fixée à 7 063,2 N, soit une masse inertielle équivalente P/g ≈ 720 kg sous g = 9,81 m/s². Cette charge est hypothétique et non vérifiée ; la masse équivalente ne représente pas la dynamique réelle d'une Hyundai Elantra. Le cas suppose qu'un seul rattrapeur reprend toute la charge, sans partage entre côtés.

Le système tombe librement sur le jeu initial, puis rencontre un absorbeur idéal à force constante. La force est balayée de 1,1 à 2,0 fois la charge. L'intégration après engagement utilise un pas fixe de 10 µs. Les jeux sont 6,25 / 8,25 / 12,25 / 20,5 mm et les courses limites 10 / 15 / 20 / 25 / 30 mm.

## Résultat de référence : jeu 8,25 mm, course disponible 20 mm

Le modèle montre le compromis entre force d'arrêt et course. Une force de 1,1 P ne stoppe pas la masse dans 20 mm. Une force de 1,4125 P arrête le mouvement à environ 20 mm ; une force plus élevée raccourcit la course, mais transmet une force supérieure au chemin mécanique. Ces résultats sont ceux d'un plateau idéal, non d'un amortisseur hydraulique mesuré.

## Livrables

- Script : simulation/experiments/mechanical-design/simulate_tr24x5_single_catch_transient_v1.py
- Résultats : simulation/results/tr24x5_single_catch_transient_v1/ (CSV + JSON)
- Tests : tests/test_tr24x5_single_catch_transient_v1.py
- 120 cas : 4 jeux × 5 courses limites × 6 rapports de force.

## Limites et décisions

Ce modèle 1D ne simule pas la dynamique réelle d'un amortisseur hydraulique (pression-débit, valves, compressibilité, vitesse, température), le contact initial, la compliance des pièces, le rebond, la butée de fin de course ni la retenue anti-rebond. Il ne modélise pas non plus la structure du châssis, la géométrie d'un absorbeur, les contraintes, la fatigue ou les défauts de fabrication.

La charge d'entrée n'est pas une donnée OEM vérifiée. Aucun composant n'est sélectionné, aucune architecture n'est validée et aucun levage de véhicule n'est autorisé sur cette base.
