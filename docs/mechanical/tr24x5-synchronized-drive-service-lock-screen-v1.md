<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage TR24×5 — arbre de synchronisation et chiens d'appui de service V1

Date : 20 décembre 2026  
Statut : **simulation de concept réussie ; aucune pièce matérielle qualifiée.**

## 1. Objet et portée

Cette étude fait progresser le module de levage d'une roue TR24×5 sur la base de charge historique de 720 kg par roue. Elle teste deux fonctions distinctes :

- entraîner les deux vis par un seul moteur et un arbre commun ;
- transférer la charge de maintien en position haute vers deux appuis positifs, sans laisser le moteur ou les vis porter la charge de service.

Le modèle est une sensibilité MuJoCo d'une seule roue/cassette chargée. Il ne représente pas la voiture complète, ses suspensions, la déformation du pneu, les deux robots ou les transferts de charge entre essieux.

## 2. Base de charge

La charge de 720 kg (7 063,2 N) est calculée uniquement à partir des hypothèses historiques :

1600 kg × 60 % avant ÷ 2 roues × 1,5.

Cette base n'est pas une pesée ni une donnée confirmée du véhicule exact. Le GVWR, les GAWR et les charges réelles aux quatre roues restent à relever sur la voiture identifiée.

## 3. Synchronisation des vis

### Architecture testée

- Un moteur de levage actif entraîne la vis gauche.
- Un arbre transversal commun relie les deux côtés par des contraintes cinématiques idéales de renvoi 1:1.
- La vis droite n'a pas de couple moteur indépendant ; son canal d'actionneur est conservé comme moniteur à gain nul.
- Une résistance supplémentaire de 150 N est appliquée à une cale pendant une partie de la montée pour introduire une asymétrie contrôlée.

### Résultats

| Indicateur | Résultat de simulation |
|---|---:|
| Moteurs actifs par cassette | 1 |
| Erreur maximale de phase arbre/vis | 0,1031° |
| Désaccord maximal de translation des cales | 0,0522 mm |
| Couple moteur pendant le maintien verrouillé | 0 N·m |

Les contrôles confirment que les deux vis suivent le même arbre dans ce modèle et que le désaccord reste inférieur aux seuils de dépistage retenus.

**Limite majeure :** l'arbre est rigide et les renvois sont des contraintes idéales. Il n'y a pas de dents d'engrenages coniques maillées, de rapport de denture réel, de backlash, de flexibilité torsionnelle, de couple admissible, de dimensionnement d'arbres, d'axes ou de roulements. La simulation ne qualifie donc pas la transmission physique.

## 4. Appuis positifs de service

### Concept étudié

Deux chiens d'appui rétractables coulissent depuis le bâti fixe sous deux portées du chariot. En service, le chemin de charge modélisé devient :

chariot → surfaces supérieures des chiens → glissières des chiens → bâti fixe.

Les vis restent en place mais sont déchargées lors du maintien. Les positions des deux chiens sont liées dans le modèle ; des contacts solides explicites représentent l'appui sous les portées du chariot. La capture en position insérée est toutefois une contrainte d'égalité idéale : elle ne représente pas encore une retenue mécanique réelle contre le retrait accidentel.

### Résultats au maintien établi

| Indicateur | Résultat |
|---|---:|
| Course nominale des chiens | 73,5 mm |
| Entraxe des appuis | 383 mm |
| Contact minimal établi, chien gauche | 4 465,7 N |
| Contact minimal établi, chien droit | 4 465,7 N |
| Charge additionnelle appliquée au chariot | 1 000 N vers le bas |
| Descente mesurée pendant le maintien | 0,8503 mm |
| Couple moteur pendant le maintien | 0 N·m |
| Contacts des galets suiveurs après transfert établi | inférieurs à 1 000 N au total |

Les 14 contrôles du modèle passent : insertion des deux chiens, transfert de charge, maintien moteur hors tension, appui des six rouleaux, absence de contacts d'interférence surveillés, retrait des chiens après reprise de charge par l'actionneur et retour en position basse.

Ces forces de contact sont des réactions numériques de ce scénario rigide ; elles ne sont pas des capacités admissibles ni des charges nominales de pièces. La descente de 0,8503 mm est une réponse du modèle, pas une tolérance de service qualifiée.

## 5. Encombrement latéral — premier contrôle

La géométrie nominale place :

| Interface | Position latérale |
|---|---:|
| Demi-largeur du pneu du modèle | 97,5 mm |
| Bord intérieur nominal d'une portée de chien | 179,5 mm |
| Bord extérieur d'une piste de cale | 175,0 mm |
| Jeu latéral nominal chien / piste de cale | 4,5 mm |
| Jeu latéral nominal chien / flanc du pneu | 82,0 mm |

Le jeu nominal de 4,5 mm entre le chien et la piste de cale est faible et n'inclut aucune tolérance de fabrication ou de montage, déformation, jeu de guidage, dilatation, contamination ni flèche sous charge. Ce packaging n'est pas fermé : il faudra établir une chaîne de cotes et vérifier les trajectoires complètes avant de figer la géométrie.

## 6. Séquence testée

1. Monter la roue avec les deux vis couplées par l'arbre idéal.
2. Insérer les deux chiens en position haute.
3. Confirmer leur position d'insertion dans le modèle.
4. Reculer progressivement les cales pour transférer la charge vers les chiens.
5. Couper le couple moteur pendant le maintien et appliquer une perturbation verticale additionnelle.
6. Réactiver l'entraînement pour reprendre la charge.
7. Retirer les chiens, puis contrôler la descente.
8. Vérifier le retour en position basse.

Cette séquence est une séquence de simulation. Les signaux de capteurs, les seuils de transfert, la détection d'engagement mécanique réel et la gestion des défauts matériels restent à définir.

## 7. Limites et portes ouvertes

- L'arbre et les renvois de synchronisation sont idéaux ; les engrenages, dents, arbres, paliers, accouplements et protections restent à dimensionner.
- La retenue en position insérée des chiens est idéale ; il manque une géométrie réelle de capture mécanique et sa vérification.
- Les contraintes de contact ne remplacent pas les calculs de flexion des chiens, pression de contact, écrasement local, arrachement du bâti, fatigue, usure et tolérances.
- Aucun dispositif indépendant de protection anti-chute sur toute la course n'est inclus. Les chiens de service n'agissent qu'en position haute.
- Il faut encore concevoir une protection anti-chute pleine course indépendante de la transmission, puis analyser la perte d'un seul côté et les défauts de capteurs.
- Le modèle est mono-roue rigide ; il n'inclut ni suspension, ni pneus déformables, ni châssis complet, ni défauts de niveau du sol.
- La masse et la répartition de charge restent hypothétiques.

Aucune sélection de moteur, transmission, matériau, roulement, verrou ou frein n'est libérée. Aucun FEA, fabrication, mouvement chargé ou levage réel n'est autorisé par cette étude.

## 8. Fichiers

- Script : simulation/experiments/dynamics/run_tr24x5_synchronized_drive_service_lock_v1.py
- Modèle : simulation/models/sensitivity/tr24x5_synchronized_drive_service_lock_v1/tr24x5_synchronized_drive_service_lock_v1.xml
- Résultats CSV : simulation/results/tr24x5_synchronized_drive_service_lock_v1/tr24x5_synchronized_drive_service_lock_v1.csv
- Résumé JSON : simulation/results/tr24x5_synchronized_drive_service_lock_v1/tr24x5_synchronized_drive_service_lock_v1.json
- Vue de principe : assets/renders/tr24x5_synchronized_drive_service_lock_v1/service_dogs_locked_concept_v1.png
- Tests : tests/test_tr24x5_synchronized_drive_service_lock_v1.py