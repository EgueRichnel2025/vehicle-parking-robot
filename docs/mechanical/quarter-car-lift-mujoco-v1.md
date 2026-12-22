<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Première simulation multibody avec contacts — quart de véhicule v1

Date : 10 décembre 2026
Moteur : MuJoCo 4.1.0 (mujoco-core), bindings Python officiels.

## Pourquoi commencer par un quart de véhicule ?

Avant de simuler les quatre roues et la caisse complète, on isole une roue pour vérifier une question mécanique fondamentale : les six rouleaux peuvent-ils reprendre la charge verticale, soulever le pneu et le maintenir sans contact avec le sol ? Ce modèle permet de contrôler les géométries, les réactions de contact et le bilan des forces sans que les autres roues masquent un défaut.

## Corps et liaisons simulés

- Sol rigide avec gravité terrestre.
- Châssis équivalent à un quart de véhicule : masse suspendue de 400 kg, limitée à un mouvement vertical.
- Suspension représentée par une liaison glissière verticale avec ressort de 60 kN/m, amortissement de 1 500 N·s/m et précharge initiale de 65,4 mm.
- Ensemble roue/pneu rigide : cylindre de rayon 317,25 mm et largeur 195 mm, masse 18 kg.
- Porte-moyeu : masse 2 kg.
- Chariot de levage : liaison glissière verticale, consigne de 40 mm à 5 mm/s.
- Six rouleaux libres en rotation, rayon 15 mm, organisés en deux groupes de trois sous les épaulements inférieurs du pneu. Leurs axes sont parallèles à l'axe de la roue (Y).

La géométrie est tangente au pneu : le point de contact théorique est à X = ±220 mm du centre de roue. Le centre du rouleau est à X = ±230,3 mm et Z = 77,77 mm. La distance centre de roue–centre de rouleau vaut le rayon du pneu plus le rayon du rouleau.

## Intégration numérique

Pas de calcul : 0,001 s. Intégrateur implicitfast, solveur Newton, contacts avec friction et résolution normale/tangentielle. Le chariot est commandé par un actionneur de position avec un gain proportionnel de 5 MN/m et un amortissement de 9 kN·s/m, limité à ±9 kN.

Un premier réglage du gain à 220 kN/m ne levait le chariot que de 20,5 mm : l'erreur statique de position fournissait trop peu de force. Après augmentation du gain, le déplacement atteint 39,144 mm pour une cible de 40 mm. La commande reste un actionneur prismatique équivalent ; ce n'est pas encore la vis TR24×5 et la cale de 8° modélisées en détail.

## Résultats du calcul

| Grandeur | Résultat |
|---|---:|
| Charge suspendue du quart de véhicule | 3 924 N |
| Poids roue + porte-moyeu | 196,2 N |
| Poids total soutenu attendu | 4 120,2 N |
| Levée réelle du chariot | 39,144 mm |
| Montée réelle du centre de roue depuis l'état stabilisé | 39,113 mm |
| Montée réelle de la caisse équivalente | 39,105 mm |
| Contacts pneu–rouleaux à la fin | 6 |
| Contacts pneu–sol à la fin | 0 |
| Force normale cumulée des rouleaux | 5 717,83 N |
| Composante verticale cumulée des contacts | 4 120,56 N |
| Écart au poids soutenu attendu | 0,36 N |
| Effort maximal de l'actionneur | 4 330,97 N |

La force normale cumulée de 5,72 kN est supérieure à la charge verticale parce que les normales de contact sont inclinées sur les épaulements inférieurs. Leur composante verticale vaut 4,121 kN et équilibre le poids suspendu plus les masses non suspendues du modèle à environ 0,36 N près.

## Contrôles automatiques

Le script vérifie :
1. que le chariot atteint au moins 39 mm ;
2. que les six contacts rouleau–pneu subsistent en fin de levage ;
3. que le pneu n'a plus de contact avec le sol ;
4. que la montée de roue suit celle du chariot à moins de 2 mm ;
5. que la composante verticale des contacts équilibre le poids modélisé à moins de 50 N.

Les cinq contrôles passent.

## Fichiers

- simulation/experiments/dynamics/quarter_car_lift_mujoco_v1.py — générateur et simulation MuJoCo.
- simulation/models/quarter_car_lift_mujoco_v1.xml — modèle MJCF écrit par le script.
- simulation/results/quarter_car_lift_physics_v1.csv — chronologie des hauteurs, contacts et efforts.
- simulation/results/quarter_car_lift_physics_summary_v1.json — hypothèses et résultats.
- assets/animations/quarter_car_lift_physics_mujoco_v1.gif — relecture des états physiques rendus par MuJoCo.
- assets/renders/quarter_car_lift_physics_storyboard_v1.jpg — trois états.
- assets/renders/quarter_car_lift_heights_mujoco_v1.png — hauteur roue/caisse/chariot.
- assets/renders/quarter_car_contact_forces_mujoco_v1.png — répartition des efforts normaux.

## Limites importantes

Il s'agit d'une vraie simulation multibody rigide avec contacts numériques, mais seulement d'un quart de véhicule :
- pneu rigide, non déformable ;
- suspension ramenée à un seul degré de liberté vertical, sans triangles, amortisseur détaillé, carrossage ni direction ;
- caisse sans tangage ni roulis ;
- cale, vis et verrouillage mécanique non simulés : le levage est représenté par un chariot commandé en translation ;
- aucune étude de fatigue, de contrainte, de pression de contact du caoutchouc, de stabilité ou de résistance des goupilles ;
- masse de 400 kg au coin, précharge, raideur, friction et course sont des hypothèses de modèle, pas des données vérifiées d'un véhicule particulier.

Ce résultat démontre que le concept de contact rouleaux–pneu peut transférer une charge verticale dans ce modèle simplifié. Il ne certifie pas la conception et ne prouve pas encore le levage du véhicule complet. La prochaine étape est d'ajouter les deux roues d'un essieu, un châssis avec tangage/roulis et les deux robots synchronisés.


## Complément — partage de charge entre les six rouleaux (MuJoCo v1)

Le calcul enregistre désormais chaque contact séparément. En fin de levage, chaque rouleau porte **952,97 N de force normale** et possède un contact actif avec le pneu. Les trois rouleaux du bras gauche et les trois du bras droit sont identiques dans la simulation ; l'écart calculé entre la plus petite et la plus grande force est donc nul dans ce cas idéal.

Cette égalité n'est pas une prédiction réaliste de répartition sur un pneu réel : elle provient de la géométrie, des propriétés rigides et de la symétrie du modèle. La déformation de la bande de roulement, les tolérances de fabrication, les décalages de hauteur, la flexion des bras et les irrégularités du sol créeront des écarts. Une vraie validation devra passer par un modèle de pneu déformable ou des lois de contact calibrées, puis par une étude de pression/empreinte.

La distribution par rouleau est enregistrée dans les colonnes roller_left_0_normal_N à roller_right_2_normal_N du CSV. Le graphe est assets/renders/quarter_car_individual_roller_loads_mujoco_v1.png.
