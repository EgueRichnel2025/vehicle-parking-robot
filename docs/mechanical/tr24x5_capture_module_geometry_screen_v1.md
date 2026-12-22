# Module de capture : sensibilité géométrique et maquette CAO V1

Date : 20 décembre 2026.

Statut : **étude préliminaire de géométrie et maquette visuelle. Aucun composant sélectionné, aucune pièce dimensionnée pour fabrication.**

## 1. Pourquoi faire évoluer l'architecture ?

Le concept précédent utilisait une denture de petit pas et une petite surface de contact. Les dépistages de racine montraient des contraintes nominales très élevées. Le calcul énergétique plus récent montre aussi qu'un verrou unique pourrait devoir absorber une quantité d'énergie importante. La maquette V1 ne doit donc pas être reprise comme une géométrie de production.

Cette itération crée une enveloppe de module plus grande avec :
- une crémaillère à dosseret continu ;
- une denture visuelle à pas plus large et racine épaissie ;
- un cliquet pivotant à patin large ;
- un pivot à double cisaillement conceptuel ;
- un chariot de cliquet guidé ;
- une cartouche d'amortisseur représentée séparément ;
- des butées mécaniques positives indépendantes de l'amortisseur ;
- une référence de vis TR24×5 qui reste hors du chemin de retenue.

## 2. Force de référence

Le calcul précédent a balayé 324 combinaisons d'énergie résiduelle, de jeu de capture et de course d'absorbeur. Sa combinaison supérieure a produit un plateau dissipatif idéal de **65,532 kN** avec un jeu de 2 mm et une course nominale de 5 mm.

Cette valeur sert ici uniquement de **référence de sensibilité géométrique**. Elle est issue d'une loi d'effort constante idéalisée et d'une charge de 7 063,2 N non vérifiée. Ce n'est pas un pic d'impact réel, une charge mesurée, une charge admissible ou une force de calcul certifiée.

Le cas représenté suppose qu'un seul module reprend toute la référence. Aucun partage de charge entre les deux côtés n'est accordé.

## 3. Sensibilité de géométrie

Le balayage comprend :
- 100 cas de racine de dent (5 largeurs × 5 profondeurs × 4 porte-à-faux) ;
- 5 cas de cisaillement moyen de pivot ;
- 20 cas de matage projeté de chape ;
- 5 cas de pression projetée de patin.

Les formules nominales sont des approximations de présélection :

`σ_b = 6 F e / (b h²)`

`τ_max = 1,5 F / (b h)`

Pour l'axe, le calcul moyen suppose deux plans de cisaillement identiques. Pour la chape, les deux oreilles sont d'abord supposées partager également, puis un cas arithmétique où une seule oreille reprend tout l'effort est affiché. Le calcul n'inclut pas la flexion de l'axe.

## 4. Enveloppe utilisée pour la maquette

Une combinaison géométrique a été utilisée uniquement pour construire la maquette Blender :
 
| Élément | Enveloppe visuelle |
|---|---:|
| Largeur de dent | 60 mm |
| Profondeur de racine | 20 mm |
| Porte-à-faux de la résultante | 3 mm |
| Axe de pivot | Ø24 mm |
| Épaisseur d'une oreille de chape | 12 mm |
| Patin de contact | 60 × 25 mm |
| Course de cartouche illustrée | 20 mm |

Résultats arithmétiques nominaux avec la référence de 65,532 kN :

| Interface | Grandeur nominale indicative |
|---|---:|
| Racine de dent, flexion | 49,15 MPa |
| Racine de dent, cisaillement rectangulaire | 81,92 MPa |
| Axe Ø24, double cisaillement idéal | 72,43 MPa |
| Matage projeté, 2 oreilles partageant également | 113,77 MPa |
| Matage projeté, défaut arithmétique d'une seule oreille | **227,54 MPa** |
| Pression moyenne projetée du patin | 43,69 MPa |

Ces valeurs ne constituent pas des contraintes admissibles et ne prouvent aucun niveau de résistance. Le cas d'une seule oreille montre notamment que l'alignement et la rigidité de la chape restent critiques. Il manque la flexion de l'axe, la concentration au bord du trou, l'arrachement, la section nette, le jeu, le contact réel et les efforts dans les fixations.

## 5. Fonctionnement architectural représenté

1. En perte d'entraînement, le ressort schématique rappelle le cliquet vers la crémaillère.
2. Le patin large du cliquet prend appui sur une dent du rail fixe.
3. L'effort passe par le levier, le pivot et les oreilles de chape vers le chariot flottant.
4. Pendant le mouvement de capture, une cartouche hydraulique illustrative représente la fonction de dissipation.
5. En fin de course, des butées mécaniques positives distinctes de l'amortisseur représentent le chemin de retenue statique.

L'amortisseur ne doit pas être considéré comme une retenue statique. La géométrie du cliquet, la forme de la dent, la cinématique réelle, les jeux, la course effective du chariot, les butées et l'anti-rebond nécessitent encore une conception détaillée. La représentation ne démontre pas que les pièces sont en contact comme un mécanisme fonctionnel.

## 6. Livrables créés

- Script Blender : `cad/robot/builders/build_tr24x5_capture_module_concept_v1.py`
- Scène modifiable : `cad/exports/robot/tr24x5_capture_module_concept_v1/tr24x5_capture_module_concept_v1.blend`
- Assemblage OBJ : `cad/exports/robot/tr24x5_capture_module_concept_v1/tr24x5_capture_module_concept_v1_assembly.obj`
- Assemblage STL : `cad/exports/robot/tr24x5_capture_module_concept_v1/tr24x5_capture_module_concept_v1_assembly.stl`
- Métadonnées : `cad/exports/robot/tr24x5_capture_module_concept_v1/tr24x5_capture_module_concept_v1.json`
- Rendu : `assets/renders/tr24x5_capture_module_concept_v1.png`
- Script de sensibilité : `simulation/experiments/mechanical-design/screen_tr24x5_capture_module_geometry_v1.py`
- Résultats : `simulation/results/tr24x5_capture_module_geometry_screen_v1/`

Les unités Blender sont interprétées en millimètres par convention. OBJ/STL n'encodent pas une unité physique.

## 7. Travaux qui restent obligatoires

- Définir un vrai profil conjugué de dent et de cliquet, y compris la direction des faces de retenue, le rayon de pied et les dégagements.
- Refaire le calcul du pivot en flexion, cisaillement, fatigue, matage, arrachement et tolérances ; ne pas supposer le partage égal entre oreilles.
- Dimensionner les deux butées, le chariot flottant, les guides, les ancrages et la traverse sur un chemin de charge complet.
- Remplacer la cartouche visuelle par une vraie courbe force-course validée sur toute la vitesse et la course.
- Concevoir un anti-rebond indépendant et vérifier les scénarios de défaut d'un seul côté et de défaut commun.
- Effectuer une analyse structurelle 3D avec contact non linéaire, puis une revue indépendante et des essais instrumentés sur banc sans véhicule.

**Aucun matériau, traitement thermique, grade de boulon, procédé d'assemblage, coefficient de sécurité ou composant commercial n'est sélectionné. Pas de FEA, de fatigue, de test physique ou de qualification de sécurité. Aucun véhicule ne doit être soulevé sur cette base.**
