# Compact V2 Mecanum — accès à la retenue des bagues intérieures 62/22 (V1)

**Date : 31 décembre 2026**  
**Statut : corridors axiaux nominaux dépistés par AABB ; retenue, ajustement et assemblage non validés.**

## 1. Objet

Après l'écran de logement des roulements 62/22 et celui des plaques de retenue des bagues extérieures, cette étape examine si une retenue axiale distincte des bagues intérieures pourrait être placée autour des huit arbres de sortie Ø22. Elle ne choisit ni circlip, ni gorge, ni filetage, ni écrou, ni collier, ni ajustement serré.

La scène source est la scène dérivée de logement 62/22 déjà fusionnée dans `main` :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend`

L'audit charge cette scène en lecture seule et n'enregistre aucune modification. Le SHA-256 avant/après est identique.

## 2. Méthode

Le script `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_62_22_inner_race_retention_access_v1.py` relève les boîtes englobantes monde des huit arbres, des seize enveloppes de roulement et des enveloppes voisines gearbox/hub/carrier déjà associées dans le rapport de logement.

Un balayage de 640 enveloppes cylindriques paramétriques a été effectué : OD 24/26/28/32/40 mm et largeur axiale 0,8/1,0/1,2/1,5/1,6/1,7/2,0/4,0 mm, sur chacune des seize faces extérieures de roulement. Ces dimensions sont uniquement des sondes géométriques de diagnostic ; elles ne correspondent à aucune référence de circlip, rondelle, écrou ou collier.

La collision est évaluée par chevauchement de boîtes AABB des sondes et des objets voisins. C'est un filtre conservatif de broad phase, susceptible de faux positifs ; ce n'est ni une intersection de maillages, ni une analyse de tolérances, ni une vérification d'accès d'outil ou de montage.

## 3. Résultats

- 8 arbres de sortie et 16 positions de roulement inspectés.
- 640 enveloppes de retenue paramétriques examinées.
- 520 enveloppes sans chevauchement AABB détecté ; 120 avec chevauchement AABB possible.
- Le corridor axial nominal INBOARD vers l'enveloppe gearbox voisine est d'environ **5,000 mm**.
- Le corridor axial nominal OUTBOARD vers le carrier voisin est d'environ **1,629 mm**.
- Pour les 40 combinaisons OUTBOARD de la grille OD × largeur, les sondes de largeur jusqu'à 1,6 mm ne chevauchent pas les AABB ; les 40 sondes de largeur 1,7 mm ou plus chevauchent une AABB de carrier.
- Toutes les combinaisons INBOARD jusqu'à 4 mm restent sans chevauchement AABB dans cette grille.

La frontière de 1,6/1,7 mm n'est pas une dimension admissible. Une sonde de 1,6 mm ne laisserait qu'environ 0,029 mm avant l'AABB du carrier, sans réserve de tolérance, déformation, jeu fonctionnel, montage ou outil. Ce résultat signale une contrainte d'encombrement, pas une solution praticable.

## 4. Décision

**Aucune retenue de bague intérieure n'est sélectionnée.** Les options de circlip/gorge, filetage/écrou, collier de serrage ou épaulement doivent rester des hypothèses. La retenue par ajustement serré ne peut pas davantage être décidée sans charges, matériau, dureté, état de surface, tolérances, température et stratégie de montage.

Le corridor OUTBOARD très réduit rend particulièrement risquée l'ajout d'un dispositif axial rapporté sans revoir l'architecture du carrier, du moyeu et de l'arbre. La prochaine étape doit définir l'empilage d'assemblage réel et les interfaces fonctionnelles, puis refaire un contrôle de dégagement sur des géométries autoritatives. Il ne faut pas convertir les AABB en tolérances de fabrication.

## 5. Limites et statut

- Les AABB des carriers, hubs et gearboxes peuvent surestimer les collisions ; aucune preuve par booléen exact n'est revendiquée ici.
- Les arbres restent des enveloppes CAO simplifiées Ø22 × 98 mm, pas des plans de fabrication libérés.
- Le montage, l'accès outil, la séquence d'insertion, les ajustements des bagues, les charges, vitesses, températures, durée de vie et la lubrification/étanchéité ne sont pas validés.
- Aucun calcul de résistance, FEA, essai physique ou opération sous charge n'a été réalisé.

`ROB-02` et `MOB-01` restent `BLOCKED`. Aucune sélection d'achat, fabrication ou mise en service n'est autorisée par cet écran.

## 6. Artefacts

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_62_22_inner_race_retention_access_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_62_22_inner_race_retention_access_v1.json`
- Tests : `tests/test_mecanum_62_22_inner_race_retention_access_v1.py`
