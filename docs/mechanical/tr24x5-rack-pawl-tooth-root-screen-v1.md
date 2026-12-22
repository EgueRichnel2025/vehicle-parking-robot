<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage de flexion à la racine des dents de crémaillère TR24×5 — V1

Date : 20 décembre 2026  
Statut : **calcul élémentaire de sensibilité ; aucune dimension, matière ou capacité admissible n'est sélectionnée.**

## 1. Objet

Le prototype de contact de denture V1 fournit une pointe d'effort de retenue de 34,235 kN dans le cas où un seul cliquet reste actif. Avant d'établir une CAO de détail, ce dépistage vérifie l'ordre de grandeur des contraintes à la racine d'une dent, en la remplaçant volontairement par une console rectangulaire.

Ce calcul est un filtre d'architecture. Il ne remplace pas la géométrie réelle du raccordement dent–rail, une analyse de contact 3D ou une FEA.

## 2. Charge d'entrée

La force appliquée est le pic de contact simulé de 34 234,805 N dans le scénario de défaut d'un côté du prototype `tr24x5_one_way_rack_pawl_tooth_profile_v1`.

Ce chiffre est un résultat numérique d'un modèle de contact simplifié, pas une charge mesurée ni une valeur homologuée. La masse mobile de 720 kg, dont ce scénario est dérivé, demeure une hypothèse non vérifiée.

## 3. Idéalisation de poutre

La dent est approximée par une console rectangulaire de largeur transverse (b), d'épaisseur verticale à la racine (h), avec une résultante verticale appliquée à un porte-à-faux horizontal (e).

Moment de flexion :

[
M = F e
]

Contrainte nominale de flexion :

[
\sigma_b = \frac{6 F e}{b h^2}
]

Contrainte de cisaillement maximale d'une section rectangulaire :

[
\tau_{max} = \frac{1.5 F}{b h}
]

Avec (F) en N et (b,h,e) en mm, les contraintes sont en N/mm², donc en MPa.

Cette représentation ignore les concentrations de contrainte, le profil réel du pied de dent, la répartition de pression, la déformation du rail, la géométrie de liaison au longeron, les soudures et les fixations. Elle peut être conservative ou non selon le véritable chemin de charge.

## 4. Résultat pour la géométrie du prototype

Le maillage de denture actuel donne une largeur transverse d'environ 8 mm et une hauteur de racine d'environ 3 mm. Le centre de contact nominal se situe à environ 2 mm de la section de racine retenue pour ce calcul.

| Paramètre | Valeur |
|---|---:|
| Force d'entrée | 34,235 kN |
| Largeur transverse (b) | 8 mm |
| Épaisseur à la racine (h) | 3 mm |
| Porte-à-faux (e) | 2 mm |
| Moment de racine | 68 469,6 N·mm |
| Flexion nominale | **5 705,8 MPa** |
| Cisaillement nominal maximal | **2 139,7 MPa** |

Ces valeurs montrent que la denture miniature du prototype ne doit pas être considérée comme une géométrie de fabrication ou de dimensionnement. Le maillage servait uniquement à vérifier l'ordre cinématique du passage et de la retenue.

## 5. Grille de sensibilité géométrique

108 combinaisons ont été calculées :

- largeur transverse : 8, 12, 16, 20, 24 et 32 mm ;
- épaisseur à la racine : 3, 4, 5, 6, 8 et 10 mm ;
- porte-à-faux : 2, 4 et 6 mm.

Dans les combinaisons de cette grille, la contrainte de flexion nominale minimale est de 128,4 MPa pour (b=32) mm, (h=10) mm et (e=2) mm. La contrainte de cisaillement nominale correspondante est de 160,5 MPa.

Cette combinaison est seulement l'extrémité basse de la grille testée. Elle n'est pas une recommandation de dimensionnement : aucune limite d'élasticité, résistance ultime, ténacité, fatigue, traitement thermique, facteur de sécurité ni effet d'entaille n'a été spécifié.

## 6. Conséquences pour la suite mécanique

1. Ne pas réutiliser les dimensions 8 × 3 mm du profil de démonstration comme dimensions de dent réelles.
2. Reconcevoir le raccordement de dent sur une âme/rail structurelle, avec un chemin de charge et un appui au pied clairement définis.
3. Définir la surface effective de contact et le mode de transfert de l'effort entre cliquet, dent, rail et châssis.
4. Modéliser la flexion 3D de la dent, du rail et de l'ancrage ; vérifier matage, cisaillement, arrachement, fatigue, flambement local et concentrations de contrainte.
5. Répéter le calcul avec les matériaux, traitements, procédés d'assemblage et caractéristiques réels, puis faire vérifier indépendamment avant essai physique.

## 7. Limites

- Le pic de 34,235 kN provient d'un modèle MuJoCo simplifié et ne représente pas une force mesurée.
- Le modèle en console ne représente pas la vraie liaison dent–rail.
- Aucune matière, soudure, visserie, limite admissible ou facteur de sécurité n'est défini.
- Aucun calcul de contact de Hertz, plasticité, rupture, fatigue, FEA ou test physique n'est effectué.
- Les ancrages et la structure de support restent hors modèle.

**Conclusion :** la petite denture de démonstration est trop légère pour être retenue comme proposition structurelle. La prochaine CAO devra repartir d'une architecture de rail et d'ancrage dimensionnable, sans recopier la géométrie simplifiée du prototype. Aucun levage réel ou usage n'est autorisé par ce dépistage.

## 8. Livrables

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_rack_pawl_tooth_root_v1.py`
- CSV : `simulation/results/tr24x5_rack_pawl_tooth_root_screen_v1/tr24x5_rack_pawl_tooth_root_screen_v1.csv`
- JSON : `simulation/results/tr24x5_rack_pawl_tooth_root_screen_v1/tr24x5_rack_pawl_tooth_root_screen_v1.json`
- Tests : `tests/test_tr24x5_rack_pawl_tooth_root_screen_v1.py`
