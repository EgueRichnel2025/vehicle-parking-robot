<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit de réconciliation — levage TR24×5 et entraînement V1

Date : 20 décembre 2026
Statut : **audit de cohérence préliminaire ; aucun moteur, réducteur ou verrou n'est validé.**

## 1. Objet

Réconcilier les calculs analytiques historiques, la simulation MuJoCo v3 à 420 kg par roue et une nouvelle sensibilité à 720 kg par roue. L'objectif est d'éviter de sélectionner un entraînement à partir d'un cas de charge qui ne correspond pas au scénario avant dimensionnant.

Les 720 kg ne sont pas une donnée du véhicule réel. Ils proviennent uniquement du scénario historique : 1 600 kg × 60 % de charge avant ÷ 2 roues avant × facteur 1,5.

## 2. Correction de la base de charge simulée

| Cas | Masse équivalente par roue | Charge verticale | Interprétation |
|---|---:|---:|---|
| MuJoCo v3 historique | 420 kg | 4 120,2 N | Cas proche du quart de masse moyen ; pas le cas avant dynamique dimensionnant |
| Avant statique hypothétique | 480 kg | 4 708,8 N | 1 600 kg × 60 % ÷ 2 ; avant facteur dynamique |
| Avant « conception » hypothétique | 720 kg | 7 063,2 N | 480 kg × 1,5 ; charge équivalente utilisée dans la nouvelle sensibilité |

Le cas de 420 kg ne représente que 58,3 % de la charge avant de conception (ou 87,5 % de la charge avant statique hypothétique). Il était donc insuffisant pour prétendre couvrir le cas avant dynamique.

### Nouvelle sensibilité MuJoCo à 720 kg

Le script simulation/experiments/dynamics/run_tr24x5_design_load_sensitivity_v1.py réutilise le modèle v3 sans modifier ce dernier et dirige les sorties vers un dossier séparé.

| Indicateur | V3 — 420 kg | Sensibilité — 720 kg |
|---|---:|---:|
| Levée maximale | 39,879 mm | 39,799 mm |
| Couple moyen corrigé du filetage, par vis | 0,699 N·m | 1,112 N·m |
| Couple de pointe corrigé du filetage, par vis | 0,764 N·m | 1,203 N·m |
| Dérive dans le maintien idéal | 0,0048 mm | 0,0068 mm |
| Contrôles cinématiques/contact | 10/10 PASS | 10/10 PASS |

Dans le cas 720 kg, les six contacts pneu–rouleaux sont présents, le contact pneu–sol est perdu en position haute et aucun contact d'interférence surveillé n'est détecté. Ces résultats sont propres au modèle rigide et à sa séquence de commande.

**Limites non levées :** le cas est une roue isolée et rigide, sans suspension ni châssis complet. Le pas de vis est une liaison hélicoïdale idéale. Les deux vis reçoivent deux commandes indépendantes de position : mechanically_coupled_by_common_shaft = false. La broche de verrouillage de 225 mm est un placeholder qui active deux contraintes idéales ; ses dimensions fonctionnelles, son engagement réel, son cisaillement, sa flexion et le matage des trous ne sont pas calculés.

## 3. Pourquoi les couples historiques diffèrent

Les documents existants ne décrivent pas exactement le même modèle mécanique :

1. Le générateur analytique utilise un coefficient de frottement de cale de 0,12, un facteur d'actionneur de 1,25 et un partage de charge 60/40. Il applique toutefois le bras le plus chargé (60 %) aux deux vis. Son couple calculé vaut 3,423 N·m par vis, soit 6,846 N·m pour la paire. Avec le partage 60/40 appliqué distinctement aux deux côtés, la somme théorique issue de cette même formule serait environ 5,705 N·m : doubler la charge du bras à 60 % est donc une enveloppe conservatrice de 20 % pour la paire.
2. La simulation v3 représente les cales par des glissières prismatiques idéales avec 5 N de frictionloss. Elle ne résout pas un contact de glissement cale/rail avec μ=0,12. Le coefficient 0,12 intervient pour le contact de roulement galet/cale et dans la correction analytique du frottement de filet. Les couples MuJoCo corrigés ne sont donc pas directement interchangeables avec le calcul de la cale glissante du générateur.
3. Le rapport analytique historique suppose un rapport 20:1 et un rendement de 80 % ; le document moteur ultérieur propose plutôt 2:1, un rendement combiné de 85 % et un moteur de référence 500 W à 1 500 tr/min. Ce sont deux architectures différentes, pas deux versions équivalentes d'un même choix.

Avec le rapport historique 20:1, les 426,92 tr/min moyens et 640,38 tr/min de pointe des vis impliquent environ 8 538 tr/min et 12 808 tr/min côté moteur. Le couple nominal annoncé de 0,75 N·m ne suffit pas à valider cette architecture sans courbe couple–vitesse, puissance, thermique et données fournisseur.

## 4. Ré-estimation moteur sur le cas 720 kg

Le calcul séparé simulation/experiments/mechanical-design/motor_gearbox_design_load_sizing_v1.py lit le résultat 720 kg et l'inertie de vis du MJCF. Il additionne le couple de filetage corrigé, le couple inertiel de vis, applique deux vis, le facteur de service 2 et le rendement 85 %.

| Indicateur | Résultat préliminaire |
|---|---:|
| Couple corrigé de pointe par vis, issu de la simulation | 1,203 N·m |
| Couple inertiel par vis | 0,201 N·m |
| Couple de conception à la sortie de la paire, facteur 2 inclus | 5,617 N·m |
| Vitesse moteur de pointe avec rapport 2:1 | 1 280,76 tr/min |
| Couple moteur requis à 2:1 et η=85 % | 3,304 N·m |
| Couple nominal théorique d'un moteur 500 W à 1 500 tr/min | 3,183 N·m |
| Puissance de pointe conservative calculée | 443 W environ |

La comparaison de couple nominal donne un léger déficit (environ 3,8 %) par rapport à la référence 500 W / 1 500 tr/min. Cela ne permet pas de déclarer ce moteur insuffisant ou adapté : il faut sa vraie courbe couple–vitesse, son couple de pointe admissible, la limite courant du variateur, la température et le cycle. Aucun moteur commercial n'est sélectionné.

### Sensibilité au damping du joint de vis

Le damping=0,02 N·m·s/rad du MJCF est une valeur numérique non calibrée. Elle n'est pas assimilable à une mesure de pertes de palier. Le tableau est recalculé de manière cohérente en conservant le couple inertiel dans chaque ligne :

| Damping supposé (N·m·s/rad) | Couple de conception sortie paire (N·m) | Couple moteur requis à 2:1 (N·m) | Puissance de pointe conservative |
|---:|---:|---:|---:|
| 0 | 5,617 | 3,304 | 443 W |
| 0,002 | 6,154 | 3,620 | 485 W |
| 0,005 | 6,959 | 4,093 | 549 W |
| 0,010 | 8,301 | 4,883 | 655 W |
| 0,020 | 10,982 | 6,460 | 866 W |

La note motor-gearbox-sizing-v1.md donne 8,42 N·m pour le cas damping=0,02, alors que mechanical-loss-duty-qualification-v1.md donne 9,22 N·m. L'écart vient du script moteur historique : sa branche de sensibilité damping omet le couple inertiel de vis, tandis que le tableau des pertes l'inclut. Le nouveau calcul l'inclut systématiquement ; les pertes physiques restent néanmoins à mesurer.

## 5. Décisions d'ingénierie

- Ne pas utiliser le rapport wheel_lift_mechanism_report_v1.json comme validation moteur ; son estimation 20:1 / 0,75 N·m n'a pas de courbe vitesse–couple et n'est pas la même architecture que la note moteur 2:1.
- Garder 2:1 / 500 W comme simple cible de comparaison, pas comme sélection. Le cas 720 kg augmente le couple calculé et ne laisse pas de marge nominale démontrée.
- Choisir et modéliser explicitement la transmission commune des deux vis, ou assumer deux moteurs avec une stratégie de synchronisation/mesure indépendante. Le modèle v3 actuel ne représente aucune liaison mécanique entre les vis.
- Dessiner et analyser un vrai verrou positif et une protection indépendante contre la chute sur toute la course ; une contrainte idéale dans MuJoCo n'est pas un verrou mécanique qualifié.
- Mesurer les couples de démarrage et de rotation des vis/écrous montés, puis les pertes des guides, paliers, galets et transmission dans les états sec, lubrifié et contaminé.
- Reprendre ensuite un modèle quatre roues avec transfert de charge, suspension, déformation des pneus, irrégularité du sol et synchronisation des deux robots.

## 6. Portes toujours fermées

La masse et la répartition réelles du véhicule restent inconnues. La simulation 720 kg est une sensibilité sur une hypothèse, pas une pesée. Aucune validation FEA, fabrication, mouvement chargé, levage réel ou exploitation n'est accordée par cet audit.

## 7. Fichiers de cette itération

- simulation/experiments/dynamics/run_tr24x5_design_load_sensitivity_v1.py
- simulation/models/sensitivity/tr24x5_front_design_load_720kg_v1/
- simulation/results/tr24x5_front_design_load_720kg_v1/
- simulation/experiments/mechanical-design/motor_gearbox_design_load_sizing_v1.py
- simulation/results/motor_gearbox_design_load_sizing_v1.json
- simulation/results/motor_gearbox_design_load_sizing_v1.csv
- Tests : tests/test_tr24x5_design_load_sensitivity_v1.py et tests/test_motor_gearbox_design_load_sizing_v1.py


## Mise à jour — plage de rapport de réduction

Une étude paramétrique compare désormais plusieurs rapports entre moteur et vis, sans fusionner les scénarios analytiques et MuJoCo. Pour le profil de 8 s, le rapport global qui place le pic moteur à 1 500 tr/min est d'environ 2,342:1. À ce rapport, le cas MuJoCo 720 kg avec SF=2 demande 2,822 N·m et 443 W, tandis que le cas analytique défavorable demande 3,439 N·m et 540 W et la sensibilité de damping non calibré 5,516 N·m et 866 W. Aucun moteur n'est choisi ; voir `tr24x5-motor-reduction-ratio-sensitivity-v1.md`.
