<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Prototype dynamique de capture par crémaillère et cliquet à ressort — TR24×5 V1

Date : 20 décembre 2026  
Statut : **prototype de contact dynamique MuJoCo ; aucun composant anti-chute n'est dimensionné ou libéré pour fabrication.**

## 1. Objectif

Le dépistage énergétique précédent identifiait une paire de crémaillères indépendantes du système de vis, avec des cliquets rappelés par ressort, comme architecture à approfondir. Cette expérience vérifie si des patins de cliquet peuvent venir en appui sur des dents explicites après la coupure de l'entraînement, sans contrainte d'égalité verrouillant artificiellement le chariot.

L'expérience étudie neuf cas : trois hauteurs intermédiaires, chacune avec les deux cliquets disponibles, puis avec le cliquet gauche désactivé et avec le cliquet droit désactivé.

## 2. Base de charge et limites

La masse mobile est fixée à 720 kg, soit 7 063,2 N sous 9,81 m/s². Elle provient du scénario historique non vérifié :

1 600 kg × 60 % de charge avant ÷ 2 roues avant × facteur dynamique 1,5.

Ce n'est pas une mesure de charge par roue, ni une donnée GVWR/GAWR vérifiée. Les résultats doivent être recalculés après identification du véhicule réel et mesure des charges.

## 3. Modèle simulé

- Course verticale disponible dans le modèle : 40 mm.
- Pas entre les dents : 3 mm.
- Épaisseur des tablettes de denture : 1 mm.
- Deux rails verticaux fixes, un de chaque côté du chariot.
- Deux patins de cliquet coulissants, rappelés vers les rails par un ressort linéarisé de 8 000 N/m.
- Rétraction initiale des cliquets : 12 mm.
- Coupure simultanée du servo de levage et des deux servos qui maintiennent les cliquets rétractés ; les ressorts passifs restent actifs.
- Les essais de défaut désactivent le contact d'un seul patin, alternativement à gauche et à droite.
- Le chariot est chargé par une masse rigide de 720 kg et ne possède qu'un degré de liberté vertical.

Les dentures et patins sont des volumes rectangulaires en contact MuJoCo. Ils ne représentent ni un profil de dent industriel, ni la face inclinée de passage en montée. Les crémaillères sont attachées au monde rigide : la flexion, les ancrages et la structure secondaire ne sont pas modélisés.

Le levage est initialisé en équilibre statique avant la coupure : le contrôleur de position est pré-biaisé pour reprendre le poids sans vitesse initiale significative. Cette condition évite de faire commencer la chute avant le déclenchement du défaut.

## 4. Résultats

Le pas d'intégration nominal est de 25 µs, avec un contrôle de sensibilité à 12,5 µs sur le cas le plus défavorable : cliquet droit désactivé à 23,4 mm.

| Hauteur initiale | Configuration | Descente max. avant arrêt | Force de pointe sur un cliquet actif |
|---:|---|---:|---:|
| 21,75 mm | Deux cliquets disponibles | 0,312 mm | 72,34 kN |
| 21,75 mm | Un seul cliquet actif | 0,314 mm | 81,30 kN |
| 22,75 mm | Deux cliquets disponibles | 1,401 mm | 41,48 kN |
| 22,75 mm | Un seul cliquet actif | 1,433 mm | 76,26 kN |
| 23,40 mm | Deux cliquets disponibles | 2,072 mm | 88,26 kN |
| 23,40 mm | Un seul cliquet actif | 2,098 mm | 163,09 kN |

Les cas de défaut ont été exécutés avec le cliquet gauche puis le cliquet droit désactivé. Les résultats sont symétriques dans ce modèle idéal.

Sur le cas de défaut le plus défavorable, le contrôle au pas de 12,5 µs donne une force de pointe de 165,86 kN, contre 163,09 kN à 25 µs, soit un écart relatif de 1,67 %. Cette convergence numérique est un contrôle de discrétisation, pas une validation de la valeur physique de l'impact.

Le délai du premier contact varie ici d'environ 3,98 à 6,88 ms après la coupure, selon la phase de la denture. La descente dépend donc à la fois de la phase initiale et du temps de déploiement du cliquet.

## 5. Interprétation

Le prototype montre que les deux patins peuvent atteindre une dent et arrêter la descente dans les neuf cas simulés, y compris lorsqu'un côté est désactivé. Il ne démontre pas que la crémaillère réelle, le cliquet ou leurs attaches résisteraient à l'événement.

Les pointes de contact sont très élevées : jusqu'à environ 163–166 kN lorsqu'un seul côté reste actif. Elles dépassent nettement la force moyenne de dépistage énergétique calculée précédemment, ce qui confirme que la force moyenne ne peut pas remplacer une analyse d'impact et de structure.

Aucune contrainte admissible ne peut être déduite de ces valeurs. Il faut encore dimensionner et vérifier la flexion et le cisaillement des dents, le matage, la fatigue, le pivot, le ressort, les butées, les fixations, l'arrachement des ancrages et le chemin de charge secondaire. Une déformation d'arrêt contrôlée et une compliance structurelle peuvent modifier fortement les forces de pointe et devront être mesurées ou modélisées à partir d'une géométrie réaliste.

## 6. Vérifications manquantes

1. Profil réel des dents : face de retenue, profondeur, angle d'approche, rayon de pied et jeu.
2. Modèle physique du pivot, de la butée et de la rétention du cliquet ; ressort avec précharge, course et tolérances.
3. Déformation et amortissement réalistes des dents, du patin, du rail et de l'ancrage.
4. Flexion, matage, cisaillement, arrachement et fatigue des rails, cliquets, fixations et cadre.
5. Défauts de désalignement, de contamination, de rebond, de rupture de dent, de ressort et d'ancrage.
6. Modèle 3D avec roulis/lacet du chariot, puis FEA et essais de capture instrumentés à charge contrôlée.
7. Vérification de la charge réelle par roue et des facteurs de charge applicables au véhicule.

Le modèle ne simule pas la montée complète avec cliquet qui ratchette, la libération contrôlée pour redescendre, ni la rupture du bras de support global. Les chiens de service en position haute restent une fonction séparée.

## 7. Livrables

- Script : `simulation/experiments/dynamics/run_tr24x5_spring_applied_rack_pawl_fall_v1.py`
- MJCF : `simulation/models/sensitivity/tr24x5_spring_applied_rack_pawl_fall_v1/tr24x5_spring_applied_rack_pawl_fall_v1.xml`
- CSV : `simulation/results/tr24x5_spring_applied_rack_pawl_fall_v1/tr24x5_spring_applied_rack_pawl_fall_v1.csv`
- JSON : `simulation/results/tr24x5_spring_applied_rack_pawl_fall_v1/tr24x5_spring_applied_rack_pawl_fall_v1.json`
- Tests : `tests/test_tr24x5_spring_applied_rack_pawl_fall_v1.py`

**Limite absolue :** ce prototype logiciel n'autorise ni dimensionnement final, ni fabrication, ni essai avec un véhicule, ni exploitation du mécanisme. Les forces de pointe sont des résultats du modèle de contact simplifié et ne constituent pas des charges admissibles.
