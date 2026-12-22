<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Pré-dimensionnement moteur et transmission — TR24×5 + deux cales

Date : 10 décembre 2026. Base mécanique : simulation MuJoCo corrigée v3. Périmètre : un module de roue, avec deux vis TR24×5 entraînées ensemble.

## 1. Données cinématiques

- Course horizontale d'une cale : 284,615 mm.
- Avance vis : 5 mm/tr, soit 56,923 tours pour la course.
- Durée de montée : 8 s.
- Vitesse moyenne de vis : 426,92 tr/min.
- Profil de déplacement : smoothstep ; vitesse maximale 1,5 fois la moyenne, soit 640,38 tr/min.
- Accélération angulaire maximale théorique du profil : 33,53 rad/s².

Le choix d'un moteur doit donc satisfaire simultanément une vitesse de sortie d'au moins 640 tr/min et un couple suffisant sur les deux vis.

## 2. Couple de charge estimé

La v3 fournit, par vis :
- couple moyen corrigé du frottement de filetage : 0,699 N·m ;
- couple de charge corrigé au pic : 0,764 N·m.

L'inertie diagonale du corps de vis du MJCF vaut 0,006 kg·m². Avec l'accélération maximale du profil, son couple inertiel atteint environ 0,201 N·m par vis. Pour le pré-dimensionnement, ces deux contributions sont additionnées de manière conservative, même si leur maximum temporel ne coïncide pas nécessairement :

T_pic_conservateur = 0,764 + 0,201 = 0,965 N·m par vis.

Pour les deux vis, puis avec un facteur de service provisoire de 2 :

T_sortie_conception = 2 vis × 0,965 × 2 = 3,86 N·m.

Le facteur 2 est une marge d'ingénierie provisoire, pas une valeur issue d'une norme ou d'un cycle d'essai qualifié. Le rendement total réducteur + distribution est supposé égal à 85 %.

La puissance mécanique moyenne calculée à la paire de vis pendant la montée est 62,5 W. L'enveloppe conservatrice construite à partir du couple de conception et de la vitesse de pointe demande environ 305 W à l'arbre moteur après prise en compte du rendement de 85 %. Cette combinaison couple maximal × vitesse maximale est volontairement prudente.

## 3. Comparaison des rapports de réduction

| Réduction | Vitesse moteur moyenne | Vitesse moteur de pointe | Couple moteur requis avec SF=2 |
|---:|---:|---:|---:|
| 2:1 | 854 tr/min | 1 281 tr/min | 2,27 N·m |
| 3:1 | 1 281 tr/min | 1 921 tr/min | 1,51 N·m |
| 4:1 | 1 708 tr/min | 2 562 tr/min | 1,14 N·m |
| 5:1 | 2 135 tr/min | 3 202 tr/min | 0,91 N·m |

Ces rapports ne changent pas la puissance mécanique théorique à transmettre ; ils échangent vitesse moteur et couple moteur. Les pertes sont représentées par le rendement global supposé de 85 %.

### Option retenue pour la suite : réduction 2:1

Elle garde la vitesse maximale du moteur autour de 1 281 tr/min, ce qui permet de viser un moteur nominal autour de 1 500 tr/min sans dépassement de vitesse dans cette trajectoire.

Spécification de travail pour un module de roue :
- un moteur BLDC/PMSM de type servo avec codeur ;
- puissance nominale cible : environ 500 W à 1 500 tr/min ;
- couple nominal correspondant : 3,18 N·m ; couple requis calculé avec SF=2 : 2,27 N·m ;
- réducteur ou étage équivalent 2:1 ;
- sortie dimensionnée au minimum pour 3,86 N·m et 640 tr/min ; cible catalogue arrondie : 5 N·m et au moins 650 tr/min ;
- rendement combiné réducteur + distribution visé : au moins 85 % ;
- distribution mécanique synchronisée vers les deux vis, par courroie crantée ou arbre, à arrêter après vérification de l'encombrement CAO.

Le moteur 500 W à 1 500 tr/min est une classe cible provisoire, pas une référence commerciale choisie. Sa courbe couple-vitesse, son couple de pointe, son inertie rotorique, sa tension et les limites du variateur devront être vérifiés sur la fiche constructeur.

## 4. Sensibilité : amortissement de charnière non qualifié dans le MJCF

Le modèle MuJoCo v3 donne aux joints de rotation des vis un amortissement damping = 0,02 N·m·s/rad. Cette valeur est un paramètre de simulation, pas une mesure de frottement de palier.

À la vitesse moyenne de 44,71 rad/s, il correspond à 0,894 N·m par vis ; à la vitesse maximale de 67,06 rad/s, il correspond à 1,341 N·m par vis. Il est donc du même ordre, voire supérieur, au couple de charge du filetage.

Cela explique la sortie moyenne de l'actionneur de position (1,162 N·m par vis) : elle est fortement influencée par l'amortissement arbitraire de la charnière, en plus de la réaction de charge idéale et de la régulation. Il ne faut ni l'ignorer ni la considérer comme une perte mécanique réelle sans justification.

Si le coefficient 0,02 était réellement représentatif d'un palier ou d'une perte visqueuse, le couple de conception de la paire passerait à environ 8,42 N·m avec le même facteur 2, et l'enveloppe de puissance moteur à environ 664 W. Dans ce scénario, la classe 500 W serait insuffisante. Cette sensibilité doit être résolue par une estimation ou une mesure des pertes de paliers, guides, joints et accouplements ; on ne doit pas conserver le coefficient par défaut uniquement pour stabiliser numériquement la simulation.

## 5. Architecture d'entraînement proposée

Pour chaque module de roue, un moteur unique entraîne les deux vis via une distribution commune synchronisée. Cette architecture évite de dépendre uniquement de deux servos indépendants pour garder les deux cales parallèles. La solution finale (courroie crantée, arbre de renvoi ou engrenages) devra être dimensionnée en couple, vitesse, tension de courroie, fatigue, rendement, alignement et protection contre le désaccouplement.

Les deux vis ne sont pas encore reliées mécaniquement dans le modèle MuJoCo ; cette liaison reste à ajouter et à tester. Il faudra conserver des capteurs de position sur chaque cale : une transmission commune n'élimine pas un risque de glissement, de rupture ou de desserrage.

## 6. Informations encore requises avant sélection commerciale

1. Tension réelle du bus batterie et plage minimale/maximale en charge.
2. Nombre maximal de cycles de levage par heure et temps de maintien.
3. Masse et inertie réelles des vis, poulies, arbre et réducteur.
4. Type de guidages, paliers, lubrification et pertes de roulement/glissement.
5. Technologie de transmission commune et encombrement disponible.
6. Courbes constructeur moteur/réducteur : couple nominal et de pointe, vitesse maximale, rendement, inertie, service intermittent, température et limites du variateur.
7. Besoin de frein électromécanique ou de freinage régénératif pendant la descente, avec stratégie sûre en perte d'alimentation.

Le nombre total de moteurs pour le véhicule ne doit pas être extrapolé de cette fiche avant de confirmer le nombre exact de modules entraînés et le partage de puissance entre les deux plateformes d'essieux.

## Fichiers

- simulation/experiments/mechanical-design/motor_gearbox_sizing_v1.py
- simulation/results/motor_gearbox_sizing_v1.json
- simulation/results/motor_gearbox_ratio_sweep_v1.csv
- assets/renders/motor_gearbox_sizing_v1.png

Conclusion : la classe de travail retenue pour poursuivre la CAO est un entraînement 2:1 avec moteur servo d'environ 500 W à 1 500 tr/min et distribution synchronisée des deux vis. Ce choix reste conditionnel à la levée du doute sur l'amortissement de charnière de 0,02 N·m·s/rad et à la définition du cycle de service ; aucun moteur commercial n'est encore qualifié.


## Mise à jour — sensibilité du rapport moteur / vis

Le rapport 2:1 a été comparé séparément aux enveloppes MuJoCo 420 kg, MuJoCo 720 kg, damping 0,02 non calibré et analytique défavorable. À 720 kg avec SF=2, 2:1 demande 3,304 N·m au moteur contre 3,183 N·m nominaux pour la référence 500 W / 1 500 tr/min ; environ 2,342:1 ramène le pic vers 1 500 tr/min et le couple demandé à 2,822 N·m. L'enveloppe analytique défavorable demande encore 540 W, et le cas de damping 0,02 866 W. Aucun rapport ni moteur n'est retenu ; détails dans `tr24x5-motor-reduction-ratio-sensitivity-v1.md`.
