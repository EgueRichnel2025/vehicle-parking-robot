# Verrou de fin de course et absorbeur : enveloppe énergétique V1

Date : 20 décembre 2026. Étude analytique de présélection, sans composant réel.

## Objectif

Relier les vitesses et énergies résiduelles du modèle d'amortisseur hydraulique quasi-stationnaire à un verrou mécanique de capture et à un absorbeur de fin de course. Le cas de défaut retenu est volontairement pénalisant : **un seul verrou reprend toute la charge et toute l'énergie**. Aucun partage égal entre deux côtés n'est crédité.

Le verrou et l'absorbeur remplissent deux fonctions différentes :

- le verrou doit assurer la retenue mécanique positive et rester engagé sans alimentation ;
- l'absorbeur doit dissiper l'énergie du mouvement au moment de la capture.

L'amortisseur hydraulique précédent ne peut pas être considéré comme un verrou statique.

## Entrées reprises de l'étude hydraulique

Le calcul lit directement les neuf résultats de `tr24x5_hydraulic_damper_quasisteady_v1.json`.

- Charge hypothétique : 7 063,2 N, soit une masse équivalente de 720 kg par division par g. **Cette charge n'est pas vérifiée** et ne représente pas une masse d'essieu validée.
- Vitesse résiduelle à la fin des 20 mm de course hydraulique : 0,511 à 0,685 m/s.
- Énergie cinétique résiduelle : 94,0 à 169,0 J.
- Jeu supplémentaire avant la prise effective du verrou : 0,5 / 1,0 / 2,0 mm.
- Course utile d'absorption étudiée : 5 / 10 / 15 / 20 mm.
- Facteurs exploratoires sur le plateau d'effort : 1,00 / 1,25 / 1,50. Ces multiplicateurs sont des sensibilités de calcul, **pas des coefficients de sécurité issus d'une norme**.

Le jeu de capture ajoute le travail du poids avant que l'absorbeur commence à se comprimer :

`E_engagement = E_cinétique,résiduelle + P × jeu`

La vitesse d'entrée correspondante est calculée par conservation de l'énergie.

## Modèle de l'absorbeur dissipatif

Pour une course d'absorption s, l'effort résistant moyen requis est :

`F_moy = P + E_engagement / s`

Le terme P est indispensable : pendant l'arrêt, la charge continue de fournir du travail au déplacement vertical. L'effort de plateau idéal est ensuite balayé sous la forme `F_plateau = facteur × F_moy`.

Pour ce plateau idéal, la distance d'arrêt est :

`x_arrêt = E_engagement / (F_plateau - P)`

Le calcul suppose une montée instantanée à l'effort de plateau, un effort constant et une charge constante. Il ne simule ni le pic d'initiation, ni les oscillations, ni le comportement réel d'un amortisseur ou d'un élément écrasable.

## Résultats

Le balayage comprend **324 cas** (9 géométries hydrauliques × 3 jeux × 4 courses × 3 facteurs).

Dans l'enveloppe complète, l'énergie à l'engagement varie d'environ 97,5 à 183,1 J. L'effort moyen théorique nécessaire varie d'environ 11,9 kN (course 20 mm, cas énergétique inférieur) à 43,7 kN (course 5 mm, cas énergétique supérieur).

### Cas énergétique supérieur : jeu de 2 mm et énergie hydraulique résiduelle maximale

| Course d'absorption | Effort moyen requis (facteur 1,00) | Plateau à 1,50 × | Distance d'arrêt idéale à 1,50 × | Effort final du ressort linéaire |
|---:|---:|---:|---:|---:|
| 5 mm | 43,69 kN | 65,53 kN | 3,13 mm | 87,38 kN |
| 10 mm | 25,38 kN | 38,06 kN | 5,91 mm | 50,75 kN |
| 15 mm | 19,27 kN | 28,91 kN | 8,38 mm | 38,54 kN |
| 20 mm | 16,22 kN | 24,33 kN | 10,61 mm | 32,44 kN |

À facteur 1,00, le modèle s'arrête exactement à la fin de la course nominale : il ne reste aucune réserve de course dans cette abstraction. Les facteurs 1,25 et 1,50 réduisent la distance théorique d'arrêt, mais augmentent l'effort transmis au verrou, au chariot et au châssis.

Le maximum calculé dans tout le balayage est un plateau dissipatif idéal de 65,53 kN pour le cas 5 mm / jeu 2 mm / facteur 1,50. Ce chiffre n'est pas une charge de dimensionnement certifiée ; il matérialise surtout le coût mécanique d'une course très courte.

## Comparaison avec un ressort linéaire

Pour un ressort linéaire sans précharge, l'équilibre énergétique donne un effort de fin de course théorique :

`F_ressort,fin = 2 × (P + E_engagement / s)`

Cet effort est environ deux fois l'effort moyen de l'absorbeur à plateau dans le même cas énergétique. Mais un ressort **stocke** l'énergie au lieu de la dissiper. Il peut donc restituer cette énergie et provoquer un rebond. Il faudrait un amortissement dissipatif séparé et une retenue anti-rebond indépendante. Le ressort seul n'est pas une solution de capture sûre.

## Conséquences pour l'architecture

Cette étude soutient une séparation fonctionnelle, sans encore sélectionner de mécanisme :

1. **Capture positive et passive** : verrou à engagement mécanique, maintenu engagé sans alimentation ; sa géométrie doit empêcher le déverrouillage sous charge.
2. **Absorption dissipative** : élément dédié dans le chemin de charge, avec une courbe force-course réellement caractérisée.
3. **Anti-rebond** : retenue ou amortissement empêchant le retour élastique après la capture.
4. **Chemin de charge continu** : dent ou broche → support du verrou → longeron/châssis ; chaque interface doit être vérifiée, y compris en défaut d'un côté.
5. **Indication d'engagement** : état du verrou visible et détectable ; un capteur ne doit pas remplacer la retenue mécanique.

Le verrou doit également tenir statiquement la charge après dissipation de l'énergie. Dans ce calcul, cette charge reste l'hypothèse de 7 063,2 N, sans facteur normatif ni validation OEM.

## Limites et décisions non prises

- La charge de 7 063,2 N et la masse équivalente de 720 kg sont hypothétiques et non vérifiées.
- Le modèle hydraulique d'entrée reste quasi-stationnaire, incompressible et paramétré par des hypothèses illustratives.
- Aucun partage égal de charge n'est supposé : un seul verrou reprend l'ensemble.
- Le plateau dissipatif est idéal et instantané. Aucun composant industriel ni aucune courbe force-course réelle ne sont identifiés.
- Le ressort linéaire est une comparaison énergétique ; le rebond n'est pas simulé.
- Pas de calcul de contrainte, contact de dent/broche, flexion, cisaillement, flambement, soudure, boulonnerie, fatigue, tolérances de fabrication, rigidité de châssis ou FEA.
- Pas de test physique, revue indépendante, qualification de sécurité ni validation d'un véhicule.

**Aucun composant ni matériau n'est sélectionné. Aucune capacité de levage n'est démontrée et aucun levage de véhicule n'est autorisé sur la base de cette étude.**

## Fichiers produits

- Script : `simulation/experiments/mechanical-design/simulate_tr24x5_single_catch_endstop_energy_v1.py`
- Résultats CSV : `simulation/results/tr24x5_single_catch_endstop_energy_v1/tr24x5_single_catch_endstop_energy_v1.csv`
- Résultats JSON : `simulation/results/tr24x5_single_catch_endstop_energy_v1/tr24x5_single_catch_endstop_energy_v1.json`
- Tests : `tests/test_tr24x5_single_catch_endstop_energy_v1.py`
