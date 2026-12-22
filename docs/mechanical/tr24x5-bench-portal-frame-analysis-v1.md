<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — analyse 2D du portique à nœuds rigides

**Date :** 22 décembre 2026  
**Statut :** PRELIMINARY_2D_FRAME_SCREEN_NO_STRUCTURAL_RELEASE  
**Périmètre :** calcul linéaire élastique d'un portique plan, avec effort axial et flexion des éléments, et comparaison de deux conditions d'appui en pied.

> Cette analyse améliore le modèle de poutre isolée, mais ne constitue pas une note de calcul d'exécution, une analyse 3D par éléments finis, une vérification selon un code de construction ou une autorisation de fabriquer/charger le banc. Les sections et propriétés matière sont hypothétiques. Aucune section, capacité admissible ou charge d'essai n'est sélectionnée.

## 1. Géométrie et chemin de charge

Le modèle reprend la géométrie du générateur CAO :

- entraxe des montants : 940 mm (centres x = ±470 mm) ;
- hauteur libre de référence des montants : 1 080 mm ;
- axe du vérin réglable de −120 à +120 mm par rapport au milieu ;
- traverse reliée rigidement aux deux montants dans le plan x-z.

La portée de 280 mm des deux cellules sous la pièce d'essai est une dimension indépendante. Elle n'est pas utilisée comme portée du portique.

Le modèle d'actionneur conserve la force maximale du scénario de charge précédent : 7 063,2 N (720 kg × 9,81 m/s²). La réaction totale de 7 230,951 N du modèle de banc inférieur inclut aussi la masse supposée du mécanisme et n'est pas réinjectée comme une deuxième charge dans la traverse. La tare réelle du plateau, du siège sphérique, de l'actionneur et des composants mobiles doit rester identifiée séparément.

## 2. Formulation numérique

Chaque membre est un élément de portique plan Euler-Bernoulli à deux nœuds et six degrés de liberté : translation horizontale, translation verticale et rotation dans le plan. La matrice élémentaire comprend la rigidité axiale EA/L et la rigidité de flexion EI. La matrice de transformation est appliquée à chaque élément ; les quatre membres (deux montants et deux demi-traverses) sont assemblés dans la matrice globale.

Le vérin est appliqué sous forme de charge ponctuelle verticale au nœud de traverse qui correspond à sa position excentrée. Les intersections traverse/montants sont idéalisées parfaitement rigides. Deux conditions limites sont comparées :

1. **Pieds encastrés :** translations et rotations bloquées aux deux pieds.
2. **Pieds articulés :** translations bloquées, rotations libres aux deux pieds.

Cette comparaison ne décrit pas les véritables platines ou ancrages. Elle quantifie uniquement la sensibilité de ce modèle aux conditions de pied idéalisées.

Le balayage comporte 5 sections de traverse × 4 sections de montants × 2 conditions de pied × 3 excentricités × 3 multiplicateurs de sensibilité, soit **360 cas**.

Les valeurs 1,0, 1,5 et 2,0 ne sont que des multiplicateurs de comparaison linéaire. Elles ne sont pas des facteurs normatifs, facteurs de sécurité ou facteurs dynamiques.

## 3. Équilibre global

Les 360 cas satisfont les contrôles d'équilibre avec les résidus maximaux suivants :

| Contrôle | Erreur maximale absolue |
|---|---:|
| Somme des forces horizontales | 1,59 × 10⁻⁹ N |
| Somme des forces verticales | 2,84 × 10⁻¹⁰ N |
| Moment global autour du pied gauche | 1,72 × 10⁻⁹ N·m |

Le résidu numérique faible montre que le système assemblé et résolu est en équilibre pour les hypothèses et conditions imposées. Il ne démontre pas que ces hypothèses reproduisent la construction réelle.

## 4. Cas de référence

Pour la combinaison illustrative RHS 80×60×4 mm (traverse), SHS 60×60×4 mm (montants), force 7 063,2 N au centre :

| Grandeur | Pieds encastrés | Pieds articulés |
|---|---:|---:|
| Déplacement vertical du vérin | −0,573 mm | −0,625 mm |
| Dérive horizontale au sommet | 0,0014 mm | 0,00083 mm |
| Moment de réaction au pied gauche | −239,65 N·m | 0 |
| Moment de réaction au pied droit | +239,65 N·m | 0 |
| Plus grand moment d'extrémité d'un membre | 1 179,82 N·m | 1 238,77 N·m |
| Enveloppe combinée absolue contrainte axiale + flexion | 59,98 MPa | 62,69 MPa |

À titre de comparaison, le modèle précédent de poutre simplement appuyée donnait un moment de 1 659,85 N·m au centre pour la même force et la même portée. Le portique rigide transfère des moments aux nœuds et aux montants ; son résultat est donc différent. Cela ne signifie pas que le portique réel possède des assemblages assez rigides pour mobiliser ce transfert. Cette rigidité de connexion doit être conçue, mesurée ou calculée.

L'enveloppe de contrainte indiquée additionne les maxima absolus de contrainte axiale et de flexion par élément. Ces maxima ne sont pas nécessairement co-localisés ni de même signe ; c'est un indicateur enveloppe conservateur pour le dépistage, pas une distribution de contrainte détaillée.

## 5. Sensibilité aux sections candidates

Le tableau suivant conserve le même montant SHS 60×60×4 mm et compare les cinq sections de traverse sous tous les cas d'excentricité, à la charge nominale. Les déplacements sont les maxima absolus au point d'application de la force parmi les trois positions balayées.

| Traverse candidate | Contrainte max, pieds articulés | Déplacement max, pieds articulés | Contrainte max, pieds encastrés | Déplacement max, pieds encastrés |
|---|---:|---:|---:|---:|
| RHS 80×60×4 | 62,69 MPa | 0,625 mm | 59,98 MPa | 0,573 mm |
| RHS 80×80×4 | 47,06 MPa | 0,388 mm | 45,33 MPa | 0,363 mm |
| RHS 100×80×5 | 34,10 MPa | 0,295 mm | 33,03 MPa | 0,280 mm |
| RHS 100×100×5 | 26,47 MPa | 0,196 mm | 25,88 MPa | 0,190 mm |
| RHS 120×100×6 | 20,03 MPa | 0,155 mm | 19,67 MPa | 0,151 mm |

Cette tendance montre la sensibilité à la rigidité de flexion dans le modèle. Elle ne tient pas compte du poids propre, des détails de liaison, du voilement local, de la torsion, des soudures ou de la constructibilité ; les sections restent donc des candidats d'étude seulement.

## 6. Excentricité et sensibilité des pieds

Le balayage vérifie les trois positions −120, 0 et +120 mm. Les réactions verticales des pieds deviennent dissymétriques avec l'excentricité ; l'inversion du signe échange les côtés dans le modèle symétrique.

Pour les pieds articulés, les moments de réaction aux appuis sont nuls par condition limite. Pour les pieds encastrés, les moments de pied sont non nuls et varient avec l'excentricité. Aucun de ces deux cas n'est déclaré représentatif tant que les platines, les liaisons, les raidisseurs, les soudures et les ancrages ne sont pas définis.

## 7. Hypothèses matière et section

Les propriétés de comparaison utilisées sont E = 210 GPa et Fy = 355 MPa. Elles ne sont affectées à aucun matériau commercial ou lot certifié. Les profils RHS/SHS sont calculés comme des rectangles creux à angles vifs et épaisseurs uniformes. Les rayons d'angle, tolérances, cordons, trous, pertes de section, imperfections et contraintes résiduelles sont absents.

Aucune contrainte admissible, aucun facteur de résistance, aucune classe de section ou vérification de code n'est calculé. La comparaison de la contrainte avec Fy est un repère de premier ordre seulement.

## 8. Limites majeures

Le modèle est plan, linéaire et basé sur la théorie des poutres Euler-Bernoulli. Il ignore :

- la stabilité et la flexion hors plan, la torsion et la distorsion des sections ;
- la déformation de cisaillement, le voilement local et distorsionnel des âmes/semelles ;
- la flexibilité et la résistance des nœuds traverse/montants, goussets et raidisseurs ;
- les platines de pied, soudures, boulons, ancrages, béton et capacité du sol ;
- les poutres de base, les piédestaux sous cellules, les sièges sphériques et le chemin de retour inférieur ;
- les rails, patins, verrouillage et retenue du chariot excentré ;
- le flambement avec imperfections, les effets du second ordre, la plasticité et la fatigue ;
- le blocage de l'actionneur, l'énergie d'arrêt, les impacts et la rupture d'un composant ;
- les charges réelles mesurées sur véhicule et la tare instrumentée du banc.

## 9. Fichiers et reproduction

- Solveur : simulation/experiments/mechanical-design/analyze_tr24x5_bench_portal_frame_v1.py
- Rapport : simulation/results/tr24x5_bench_portal_frame_v1/tr24x5_bench_portal_frame_v1.json
- Balayage : simulation/results/tr24x5_bench_portal_frame_v1/portal_frame_case_sweep_v1.csv
- Tests : tests/test_tr24x5_bench_portal_frame_v1.py

Depuis la racine du dépôt :

    python3 simulation/experiments/mechanical-design/analyze_tr24x5_bench_portal_frame_v1.py
    pytest -q tests/test_tr24x5_bench_portal_frame_v1.py

**Décision V1 :** le modèle fournit une analyse de portique plan reproductible et équilibrée, mais il ne libère toujours pas le bâti pour fabrication ou mise en charge. Le prochain niveau doit définir les vrais détails de jonction, de base, d'ancrage et de support, puis réaliser une FEA 3D indépendante avec convergence de maillage et vérifications manuelles des fixations et du support de sol.
