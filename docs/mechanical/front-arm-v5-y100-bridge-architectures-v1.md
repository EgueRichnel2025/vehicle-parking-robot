# Comparaison des architectures de pont Y100 — V1

**Statut : deux variantes rejetées au contrôle de packaging.**  
Cette étude ne constitue ni une définition de fabrication ni une validation structurelle.

## 1. Périmètre

Deux enveloppes de support fixe ont été comparées dans une scène dérivée du concept d'adaptateur BSHP20 :

- **A — pont transversal pleine largeur** : une traverse nominale de 340 mm reliant les deux longerons du robot.
- **B — pont local en porte-à-faux** : une traverse nominale de 144 mm reprise uniquement sur le longeron gauche (objet 03).

Les deux variantes utilisent les mêmes montants porte-rails. Les enveloppes sont posées au-dessus des longerons, avec une face de support nominalement alignée sur la face X du rail. Le rail et le chariot ont été élevés de 20 mm dans cette scène d'étude : l'intervalle nominal des rails devient Z = 54–170 mm et les positions nominales des deux trous sont Z = 82 et 142 mm.

Les dimensions du pont (8 × 12 mm en section enveloppe), des montants (8 × 20 mm en plan, 104 mm de hauteur) et leurs contacts sont des valeurs de packaging choisies pour l'écran. Elles ne sont pas des sections dimensionnées.

## 2. Géométrie comparée

| Paramètre | A — pleine largeur | B — locale |
|---|---:|---:|
| Portée Y de la traverse | 340 mm | 144 mm |
| Appuis de longerons représentés | 2 | 1 |
| Contact supérieur nominal par longeron hôte | 320 mm² | 320 mm² sur le longeron gauche |
| Face nominale de support des rails | X = −1109,275 mm | X = −1109,275 mm |
| Montants porte-rails | 2 | 2 |
| Trous Z = 82 et 142 dans l'enveloppe des montants | Oui | Oui |

Les surfaces et contacts proviennent exclusivement des enveloppes cubiques de la CAO de présentation. Les 320 mm² sont une intersection de projections/empreintes nominales, pas une surface d'appui physique mesurée et encore moins une capacité portante.

## 3. Résultat de l'écran géométrique

Chaque variante a été contrôlée contre les objets statiques non hôtes, le bras mobile et les trois pièces mobiles du sous-ensemble BSHP20, sur le même jeu de **412 poses** que le validateur indépendant du chariot.

| Contrôle | A — pleine largeur | B — locale |
|---|---:|---:|
| Intersections triangulaires avec les autres pièces statiques | 0 | 0 |
| Intersections avec le bras mobile | 0 | 0 |
| Poses avec collision adaptateurs/yoke | **412 / 412** | **412 / 412** |
| Paires de pièces en collision | 4 | 4 |
| Écran de packaging global | **ÉCHEC** | **ÉCHEC** |

Les quatre paires sont les mêmes dans les deux variantes :

1. Adaptateur L A ↔ montant du rail A ;
2. Adaptateur L B ↔ montant du rail B ;
3. Yoke transversal mobile ↔ montant du rail A ;
4. Yoke transversal mobile ↔ montant du rail B.

Les montants occupent le même volume local que les brides des adaptateurs et que le yoke mobile. Le conflit reste présent après la translation verticale nominale de 20 mm. Le fait d'allonger la traverse A ou de raccourcir la traverse B ne change pas cette interface locale ; aucune des deux variantes n'est donc retenue.

Le rapport comptabilise 34 608 intersections de paires de triangles par variante sur la totalité des 412 états. Ce total répète les intersections détectées à chaque pose ; il ne représente pas 34 608 défauts physiques indépendants.

## 4. Décision

- **A rejetée** : la portée sur les deux longerons améliore le principe de reprise géométrique, mais ses montants interfèrent avec les deux adaptateurs et le yoke.
- **B rejetée** : elle garde le même conflit local et ajoute un chemin d'appui en porte-à-faux depuis un seul longeron. Aucune justification structurelle de ce porte-à-faux n'existe.
- Aucune géométrie de support n'est déclarée compatible, sélectionnée ou prête à fabriquer.
- Les deux alternatives restent présentes, masquées et explicitement marquées COLLISION_BLOCKED dans la scène de comparaison.

## 5. Étape nécessaire avant une nouvelle variante

Le prochain concept doit d'abord résoudre l'interface mobile/fixe : modifier l'orientation ou la forme de l'adaptateur mobile, choisir une interface de bloc documentée qui ne traverse pas le plan de support fixe, ou revoir le positionnement relatif rails/chariot. Le choix ne peut pas être fait à partir d'un STEP générique ou d'une face supposée du bloc : il faudra une référence fabricant complète et ses instructions de montage.

Après résolution du packaging, il faudra encore relever le châssis physique, confirmer les sections et matériaux, établir les points d'attache autorisés, puis dimensionner les fixations et vérifier le chemin de charge. Aucun calcul de résistance, flambement, fatigue, soudure, boulonnage ou FEA n'est inclus ici. Le levage d'un véhicule reste non autorisé.

## 6. Fichiers

- Script : simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bridge_architectures_v1.py
- Rapport : cad/reports/robot/front_arm_v5_y100_bridge_architectures_v1.json
- Scène dérivée : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bridge_architectures_v1.blend
- Schéma : assets/diagrams/mechanical/front-arm-v5-y100-bridge-architectures-v1.svg

La scène source et le concept d'adaptateur d'origine restent inchangés.
