<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — étude des architectures de liaison pied–bâti

**Statut :** `QUALITATIVE_ARCHITECTURE_SCREEN_NO_SELECTION_NO_DIMENSIONING`  
**Décision :** `KEEP_ALL_THREE_ARCHITECTURE_FAMILIES_OPEN_PENDING_REAL_SECTION_LOAD_WORKSHOP_AND_FOUNDATION_EVIDENCE`

## 1. Périmètre

Cette étude traite uniquement de la liaison acier–acier entre les deux enveloppes de pied de base et les membres du bâti inférieur. Elle ne traite pas de la fixation de la semelle au béton : l'ancrage, le contact sur dalle, le coulis, les clés de cisaillement et la capacité de la dalle restent un dossier distinct, dépendant du relevé réel du site.

Le registre V3 associe chaque pied à trois membres proxy : un longeron avant, un longeron arrière et une traverse transversale du côté concerné. Les six recouvrements AABB actuellement relevés ne sont pas six liaisons structurelles ; ils décrivent les interpénétrations de solides de visualisation.

Les dimensions des pieds (160 × 680 × 20 mm) et celles des membres proxy restent des enveloppes CAO, pas des sections ni des épaisseurs de fabrication sélectionnées.

## 2. Trois familles à examiner

| Famille | Principe | Intérêt possible | Points critiques |
|---|---|---|---|
| A — Semelle continue | Une semelle inférieure par côté, avec interfaces détaillées vers les trois membres | Pièce commune, chemin de support lisible, assemblage d'atelier | Coplanarité réelle, flexion locale, séquence et inspection des soudures, gauchissement |
| B — Sièges locaux et cassette | Trois sièges adaptés aux membres, reliés par joues/goussets ou cassette | Adaptation à chaque profil, inspection potentiellement plus visible | Tolérances cumulées, excentricité, continuité entre sièges, complexité de fabrication |
| C — Sabot démontable | Corps de sabot et joues latérales qui retiennent les membres par attaches | Démontabilité, remplacement et réduction possible du soudage sur le cadre | Écrasement des profils creux, accès aux boulons, précharge, glissement et desserrage |

Aucune famille n'est préférée à ce stade. La géométrie réelle des profils et leurs intersections peut changer sensiblement la faisabilité de chacune.

## 3. Routes de fabrication

Les trois routes — soudée, boulonnée et mixte — sont évaluées pour chaque famille dans le rapport structuré. La compatibilité est seulement conceptuelle :

- Une route soudée demande des procédures et qualifications adaptées aux matériaux/épaisseurs réels, un ordre de soudage, une maîtrise du retrait et un accès d'inspection.
- Une route boulonnée exige les groupes de fixations, les trous, les distances aux bords, l'accès aux outils et le traitement des parois creuses. Le serrage de parois RHS/SHS non renforcées n'est pas présumé acceptable.
- Une route mixte doit justifier séparément les soudures, les boulons, la raideur des sous-ensembles et leur partage d'efforts ; aucune égalité de partage n'est supposée.

## 4. Éléments de comparaison et critères éliminatoires

La comparaison devra porter sur la continuité du chemin de charge, la sensibilité au montage, les effets locaux sur les parois, l'accès d'inspection, la déformation thermique, la maintenance et les capacités prouvées de l'atelier.

Une architecture ne peut pas être retenue avant d'avoir obtenu :

1. Les sections, nuances, épaisseurs, rayons et certificats des deux longerons et de la traverse.
2. Les détails géométriques réels des intersections longeron–traverse et montant–traverse.
3. Les torseurs simultanés à six composantes pour les mêmes cas de charge et aux plans physiques des interfaces.
4. Les exigences de rigidité, rotation, fatigue, inversion de charge et les critères de calcul applicables.
5. Les capacités atelier documentées de soudage, perçage, bridage, métrologie et inspection.
6. Les exigences de démontabilité, maintenance, accessibilité et protection anticorrosion.
7. La géométrie réelle de la semelle et son chemin d'ancrage vers une dalle relevée et vérifiée.

Aucun score pondéré n'est publié : sans ces entrées, un classement numérique serait artificiel.

## 5. Conséquence pour la CAO et la FEA

Le modèle CAO reste inchangé. Aucun trou, cordon, boulon, gousset, raidisseur, siège ou ancrage n'est ajouté. Les trois familles servent à cadrer la collecte de données et la future revue d'architecture.

La FEA locale de la plaque et du pied reste bloquée tant que les sections, les connexions, les matériaux, les actions simultanées et les conditions d'appui réelles ne sont pas fournis et revus. Cette étude n'autorise ni fabrication ni mise en charge.

## 6. Fichiers

- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_connection_architecture_study_v1.py`
- Résultat JSON : `simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json`
- Tests : `tests/test_tr24x5_v3_base_foot_connection_architecture_study.py`

Reproduction :

```bash
python3 simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_connection_architecture_study_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_connection_architecture_study.py
```
