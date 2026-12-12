<!-- SPDX-License-Identifier: CC-BY-4.0 -->
> **Historique remplacé :** les résultats de cette v1 sont invalidés par des interférences géométriques pneu–cale/galet. Ne pas utiliser ses forces ni ses couples pour le dimensionnement. L'audit et les résultats corrigés sont dans [tr24x5-wedge-mujoco-v3-audit.md](tr24x5-wedge-mujoco-v3-audit.md).

# Simulation MuJoCo du mécanisme TR24×5 + cale 8° — v1

Date : 10 décembre 2026. Moteur : MuJoCo 4.1.0, pas physique de 1 ms.

## Objectif et périmètre

Remplacer l'actionneur vertical idéal par deux cales inclinées à 8°, deux vis TR24×5, les galets suiveurs, le chariot à six rouleaux et un verrouillage de fin de course. Le modèle représente un seul module de roue chargé par une masse rigide équivalente de 420 kg. Il ne représente pas la voiture complète ni sa suspension.

## Séquence simulée

1. Repos : vis en position initiale, chariot en bas.
2. Levage : les deux vis tournent et déplacent leurs cales. Les rampes poussent les galets suiveurs et élèvent le chariot.
3. Verrouillage : la goupille de démonstration est commandée en insertion. Une fois sa course atteinte, deux contraintes idéales immobilisent les cales.
4. Maintien : les actionneurs des vis sont désactivés et une perturbation horizontale inverse de 150 N est appliquée à chaque cale.
5. Déverrouillage et descente : les contraintes sont désactivées, la goupille est retirée et les vis ramènent les cales.
6. Repos : ressort de rappel et gravité ramènent le mécanisme près de sa position initiale.

## Géométrie et cinématique

- Course verticale cible : 40 mm.
- Angle de cale : 8°.
- Course horizontale théorique : 40 / tan(8°) = 284,615 mm.
- Rampe prolongée à 294,615 mm pour garder le galet suiveur sur la face inclinée aux extrémités.
- Vis TR24×5 nominale, avance 5 mm/tr.
- Rotation requise : 56,923 tours par vis.
- Levage : 8 s, soit 5 mm/s vertical ; vitesse moyenne corrigée : 426,92 tr/min.
- Charge rigide portée : 420 kg, soit 4 120,2 N.
- Six rouleaux de soutien et deux galets suiveurs.

Les deux vis sont deux axes indépendants pilotés avec la même consigne de position. Le modèle ne contient pas d'arbre de synchronisation mécanique commun.

## Résultats

| Indicateur | Résultat |
|---|---:|
| Course maximale du chariot | 39,824 mm |
| Course des cales au verrouillage | 284,608 mm chacune |
| Contacts pneu–rouleaux au verrouillage | 6 |
| Contacts pneu–sol en position haute | 0 |
| Insertion simulée de la goupille | 225 mm |
| Dérive maximale des cales pendant le maintien | 0,0068 mm |
| Perturbation inverse appliquée | 150 N par cale |
| Course résiduelle du chariot après retour | −0,005 mm |
| Écart final roue / hauteur nominale du sol | 0,402 mm |
| Contrôles automatiques | 9/9 PASS |

La course de goupille de 225 mm est un déplacement placeholder. La goupille réelle n'est pas calculée en cisaillement ou flexion. Son signal d'insertion active deux contraintes idéales.

## Couple de vis : anomalie bloquante pour le dimensionnement

Le couple moyen renvoyé par les actionneurs de position MuJoCo pendant la montée est de 22,395 N·m par vis (maximum 32,916 N·m). Le facteur analytique de frottement de filetage, calculé avec un diamètre moyen supposé de 21 mm, un coefficient de frottement de 0,12 et un demi-angle de flanc de 15°, donne un couple corrigé moyen de 59,666 N·m par vis.

Un contrôle statique indépendant, répartissant la charge également entre les deux cales et appliquant un frottement de cale supposé de 0,12, donne 520 N de force horizontale par cale et 1,102 N·m par vis. Le couple dynamique idéal est donc environ 20,3 fois l'estimation statique.

Cet écart n'est pas expliqué. Il indique que les efforts de contact, les contraintes de position et/ou le modèle d'actionnement doivent être audités. Les couples et la puissance calculés dans cette simulation sont des sorties de diagnostic, pas des spécifications moteur. Le choix du moteur et du réducteur est bloqué jusqu'à réconciliation des deux calculs.

## Ce qui est physique et ce qui reste idéalisé

MuJoCo calcule la gravité sur la masse de 420 kg, les contacts entre galets suiveurs et rampes, les contacts pneu–rouleaux et la dynamique des cales, du chariot, du pneu et des galets.

Restent idéalisés : relation vis–écrou imposée par une contrainte hélicoïdale exacte (filets non maillés) ; frottement de filetage ajouté analytiquement ; guidage horizontal par glissières idéales et frictionloss ; deux vis commandées séparément sans arbre d'accouplement ; goupille placeholder dont l'insertion active des contraintes d'égalité ; absence de calcul de cisaillement, flexion ou pression de contact ; pneu et pièces rigides sans déformation ni fatigue.

## Fichiers produits

- simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v1.py
- simulation/models/tr24x5_wedge_lift_mujoco_v1.xml
- simulation/models/assets/mechanical/wedge_8deg_prism_v1.obj
- simulation/results/tr24x5_wedge_lift_physics_v1.csv
- simulation/results/tr24x5_wedge_lift_physics_summary_v1.json
- assets/animations/tr24x5_wedge_lift_physics_mujoco_v1.gif
- assets/renders/tr24x5_wedge_lift_storyboard_v1.jpg
- assets/renders/tr24x5_wedge_lift_displacement_mujoco_v1.png
- assets/renders/tr24x5_screw_torque_mujoco_v1.png

## Conclusion

La séquence de cale–chariot effectue près de 40 mm de levée, conserve six contacts pneu–rouleaux, décolle le pneu du sol, tient la perturbation dans le verrouillage idéalisé et revient à moins de 1 mm de sa position initiale. Cela valide la séquence cinématique et la logique de verrouillage idéalisée. L'écart de couple d'un facteur 20,3 interdit toutefois d'utiliser ces couples pour dimensionner un moteur avant audit du modèle. Ce modèle n'est ni une validation structurelle ni une preuve de sécurité pour un véhicule réel.