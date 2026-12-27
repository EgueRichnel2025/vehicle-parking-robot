<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — modèle cinématique Mecanum (V1)

**Statut :** modèle logiciel candidat, simulation uniquement ; architecture matérielle non sélectionnée.  
**Date :** 26 décembre 2026.  
**Code :** `src/mobility/mecanum_kinematics.py`  
**Tests :** `tests/test_mecanum_kinematics.py`

## Objectif

Disposer d'une première interface logicielle de mobilité utilisable par la navigation et l'orchestration des deux plateformes. Le modèle accepte une vitesse de corps `(vx, vy, yaw_rate)` et calcule les quatre vitesses angulaires de roues ; il reconstruit aussi une vitesse de corps à partir des quatre vitesses de roues.

Repère local : `x` vers l'avant de la plateforme, `y` vers sa gauche, `z` vers le haut ; lacet positif dans le sens trigonométrique vu de dessus. Les roues sont ordonnées `front_left`, `front_right`, `rear_left`, `rear_right`.

## Modèle inverse utilisé

Pour une implantation rectangulaire, avec `L` la demi-longueur, `W` la demi-largeur et `r` le rayon de roulement :

\[
k = L + W
\]

\[
\begin{bmatrix}
\omega_{FL}\\ \omega_{FR}\\ \omega_{RL}\\ \omega_{RR}
\end{bmatrix}
= \frac{1}{r}
\begin{bmatrix}
1 & -1 & -k\\
1 & +1 & +k\\
1 & +1 & -k\\
1 & -1 & +k
\end{bmatrix}
\begin{bmatrix}
v_x\\v_y\\\dot\psi
\end{bmatrix}
\]

Le modèle utilise le motif de rouleaux à 45° défini dans `src/mobility/layout.py`, partagé par le générateur Blender de la roue Mecanum. Avec l’axe de roue positif global `+Y`, la contrainte au contact donne `r·ω = vx − h·vy − (y + h·x)·yaw_rate`, où `h` vaut `+1` ou `−1` selon la main du rouleau. Le motif corrigé produit les signes de la matrice ci-dessus et conserve le bras de levier complet `L + W` sur les quatre coins. Cela vérifie la cohérence géométrique du modèle numérique ; la polarité électrique réelle des moteurs reste à mesurer.

La cinématique directe résout le système surdéterminé à quatre mesures par moindres carrés. Elle renvoie l'estimation du mouvement ainsi que les résidus de vitesse par roue : une incohérence entre les roues reste donc visible au lieu d'être masquée.

La fonction de désaturation applique un facteur commun aux quatre vitesses pour respecter une limite de vitesse angulaire. Elle préserve la direction de mouvement demandée, mais ne limite ni l'accélération, ni le couple, ni le freinage, ni la traction.

## Paramètres reliés à la CAO

L'étude de conditionnement Mecanum fournit les centres de roues à `x = ±180 mm`, `y = ±170 mm` et une enveloppe de galet de `44,2 mm` de rayon. Le profil d'exemple reprend ces nombres comme **paramètres de scénario**, pas comme valeurs mécaniques approuvées. Le contrôle de contact ajouté identifie un bord de flasque de `47 mm` de rayon, soit `2,8 mm` au-delà de l'enveloppe des galets : le rayon effectif de roulement n'est donc pas encore confirmé.

L'étude CAO indique aussi que les flasques portent l'encombrement axial à environ `49,23 mm` et le diamètre à environ `94 mm`, au-delà de l'enveloppe de roue lisse précédente (`44 mm × 90 mm`). L'architecture Mecanum n'est donc pas sélectionnée ni intégrée comme composant libéré.

## Vérifications logicielles

- Translation avant : les quatre vitesses ont le même signe et la même amplitude.
- Translation latérale : les signes suivent la convention X retenue.
- Rotation : les roues avant/arrière sont opposées selon la matrice.
- Combinaisons translation + lacet : aller-retour inverse/direct.
- Désaturation uniforme, paramètres invalides, signes incomplets et mesures non finies.

Les tests vérifient l’algèbre, la cohérence entre la main des rouleaux et la matrice, ainsi que le contrat logiciel. Ils ne valident pas le glissement des rouleaux, le contact pneu/sol, la polarité électrique des moteurs, les pertes, les charges ou la stabilité.

## Limites et portes encore ouvertes

1. Vérifier dans la CAO la direction tangentielle de chaque roue et établir la correspondance exacte entre le signe logiciel, la main du rouleau, l'orientation d'axe et la polarité du moteur.
2. Résoudre le dépassement radial des flasques (`47 mm`) au-delà de l'enveloppe des galets (`44,2 mm`), puis revalider le contact au sol et les jeux dans le châssis.
3. Sélectionner moteurs, réducteurs, roulements, retenues, freinage et matériaux ; établir les charges et les limites de vitesse/couple.
4. Ajouter accélération, jerk, saturation de courant/couple, arrêt et comportement en perte de communication.
5. Intégrer l'odométrie et la boucle de commande, puis vérifier sur un modèle dynamique et des essais physiques.

Aucun mouvement chargé, levage réel, freinage réel, fabrication ou mise en service ne découle de ce modèle.
