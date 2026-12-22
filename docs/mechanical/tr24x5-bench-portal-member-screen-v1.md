<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — premier écran analytique des éléments du portique

**Date :** 22 décembre 2026  
**Statut :** PRELIMINARY_MEMBER_SCREEN_NO_STRUCTURAL_RELEASE  
**Objet :** examiner les ordres de grandeur de la traverse haute et des montants du banc d'essai, à partir de la maquette CAO et de l'enveloppe de charge déjà calculée.

> Ce document n'est ni une note de calcul de construction, ni une vérification réglementaire, ni une analyse complète du portique. Les sections et propriétés matière présentées sont des cas de comparaison hypothétiques. Aucune section, nuance, soudure, boulonnerie, ancre, capacité nominale, charge de preuve, charge admissible ou autorisation de mise en charge n'est sélectionnée.

## 1. Données de départ et séparation des chemins d'effort

Le script reprend deux entrées traçables :

- la géométrie de la maquette CAO conceptuelle du banc ;
- l'enveloppe statique du banc instrumenté, qui fournit une force utile maximale de **7 063,2 N** et une somme maximale des réactions sous la pièce d'essai de **7 230,951 N**. Cette seconde valeur comprend la masse de mécanisme supposée de 17,1 kg.

Ces forces ne sont pas interchangeables. Le modèle de traverse utilise la force utile du vérin, 7 063,2 N, sans ajouter arbitrairement la masse de mécanisme à la traverse. La somme 7 230,951 N appartient au bilan des réactions de la pièce d'essai sur les cellules LC-L et LC-R ; elle sert à rappeler la charge totale dans le chemin inférieur. La tare réelle du plateau, du siège et des pièces mobiles reste à mesurer.

La maquette définit deux échelles indépendantes : les appuis instrumentés de la pièce d'essai sont à ±140 mm, soit 280 mm de portée ; les axes des montants du portique sont à ±470 mm, soit **940 mm** entre lignes d'appui de la traverse. Ne pas confondre la réaction d'une cellule d'appui avec la réaction d'un montant du portique.

## 2. Cas de charge et modèle de traverse

Le vérin est modélisé comme une charge ponctuelle verticale appliquée à une traverse simplement appuyée sur les axes des deux montants. Les positions balayées sont e = −120, 0, +120 mm. La position de ±120 mm est l'extrémité de course conceptuelle POS-E ; elle dépasse l'enveloppe d'excentricité de ±97,5 mm du modèle de pneu et constitue donc un cas géométrique supplémentaire, pas un cas mécanique déjà validé pour les vis.

Pour une portée L = 940 mm, une force F et des distances a et b = L − a entre le point chargé et les appuis :

- réaction gauche : R_L = F × b / L ;
- réaction droite : R_R = F × a / L ;
- moment fléchissant maximal : M_max = F × a × b / L.

Au centre, les deux réactions sont 3 531,6 N et le moment fléchissant maximal est **1 659,85 N·m**. À e = +120 mm, les réactions deviennent 2 629,9 N et 4 433,3 N ; le moment maximal dans la poutre vaut 1 551,65 N·m. Le signe inverse échange les deux montants.

Le moment dû à la ligne de force par rapport au milieu du portique, F × |e|, atteint **847,58 N·m** à 120 mm. C'est un moment externe de positionnement distinct du moment de flexion interne de la traverse. Le moment de 688,662 N·m du modèle de partage de charge est encore une autre référence : il correspond à 720 kg et 97,5 mm dans le plan des appuis de la pièce d'essai.

Les multiplicateurs 1,0, 1,5 et 2,0 sont balayés uniquement pour la sensibilité linéaire. Ils ne sont ni des facteurs de charge normatifs, ni des facteurs de sécurité, ni une validation dynamique.

## 3. Balayage des sections de traverse

Les RHS suivants sont uniquement des profils mathématiques de comparaison, orientés avec leur dimension la plus haute dans le plan de flexion :

- 80×60×4 mm ;
- 80×80×4 mm ;
- 100×80×5 mm ;
- 100×100×5 mm ;
- 120×100×6 mm.

La section est idéalisée à angles vifs, sans rayon, tolérance, cordon, trou, entaille ou imperfection. Le calcul utilise E = 210 000 MPa et Fy = 355 MPa comme repères génériques hypothétiques, sans sélectionner un acier commercial ou une nuance réelle. La contrainte est calculée en flexion élastique et la flèche au point de charge pour une poutre simplement appuyée. Une contrainte de cisaillement moyenne dans deux âmes est également exportée, mais n'est pas un contrôle local complet.

Pour la section de comparaison 80×60×4 mm au cas central :

Au cas nominal centré (multiplicateur 1,0), la comparaison entre les profils donne :

| Section | Contrainte de flexion | Flèche au point de charge | Rapport portée / flèche |
|---|---:|---:|---:|
| RHS 80×60×4 | 83,50 MPa | 0,976 mm | environ L/963 |
| RHS 80×80×4 | 56,56 MPa | 0,496 mm | environ L/1 896 |
| RHS 100×80×5 | 39,19 MPa | 0,344 mm | environ L/2 736 |
| RHS 100×100×5 | 28,96 MPa | 0,203 mm | environ L/4 629 |
| RHS 120×100×6 | 21,46 MPa | 0,151 mm | environ L/6 245 |

Pour la première section 80×60×4 mm, la sensibilité au multiplicateur est :

| Multiplicateur de sensibilité | Contrainte de flexion | Flèche au point de charge | Rapport portée / flèche |
|---:|---:|---:|---:|
| 1,0 | 83,50 MPa | 0,976 mm | environ L/963 |
| 1,5 | 125,25 MPa | 1,464 mm | environ L/642 |
| 2,0 | 167,00 MPa | 1,952 mm | environ L/481 |

Ce résultat montre pourquoi la rigidité doit être considérée en même temps que la contrainte. Le ratio L/500 et L/1000 est affiché comme simple repère de comparaison interne ; il ne constitue pas une limite de conformité ni une exigence métrologique validée. Les autres combinaisons d'excentricité et de multiplicateur sont disponibles dans le CSV. Aucune section n'est retenue comme section définitive.

## 4. Montants : compression et Euler idéal

Les réactions de traverse sont appliquées axialement aux montants dans un modèle isolé. La longueur libre prise comme référence est 1 080 mm, d'après l'enveloppe verticale actuelle du générateur CAO. Les sections candidates balayées sont SHS 60×60×4, 80×80×5, 100×100×6 et 120×120×6 mm.

La contrainte moyenne N/A est comparée à la limite d'élasticité hypothétique, sans facteur de calcul. Une charge critique d'Euler est également calculée avec appuis articulés idéaux, K = 1, charge centrée et longueur libre constante. À la réaction maximale côté montant, au multiplicateur de sensibilité 2,0, l'effort axial calculé est de 8,867 kN :

| Section | Contrainte moyenne de compression | Charge appliquée / Euler idéal |
|---|---:|---:|
| SHS 60×60×4 | 9,90 MPa | 0,010601 |
| SHS 80×80×5 | 5,91 MPa | 0,003533 |
| SHS 100×100×6 | 3,93 MPa | 0,001496 |
| SHS 120×120×6 | 3,24 MPa | 0,000840 |

Ces chiffres de compression faibles ne suffisent pas à valider les montants : le modèle idéal ignore la flexion de portique, la rigidité des nœuds et les imperfections. La charge critique d'Euler reste un repère théorique : les conditions réelles d'extrémité, les liaisons rigides du portique, les imperfections, les contraintes résiduelles, le flambement local et les effets du second ordre ne sont pas définis. Le rapport charge / Euler ne doit donc pas être interprété comme une marge de sécurité.

## 5. Fichiers reproductibles

- Calcul : simulation/experiments/mechanical-design/screen_tr24x5_bench_portal_members_v1.py
- Rapport machine : simulation/results/tr24x5_bench_portal_members_v1/tr24x5_bench_portal_members_v1.json
- Balayage traverse : simulation/results/tr24x5_bench_portal_members_v1/crosshead_section_sweep_v1.csv
- Balayage montants : simulation/results/tr24x5_bench_portal_members_v1/column_section_sweep_v1.csv
- Tests : tests/test_tr24x5_bench_portal_members_v1.py

Depuis la racine du dépôt, exécuter :

    python3 simulation/experiments/mechanical-design/screen_tr24x5_bench_portal_members_v1.py
    pytest -q tests/test_tr24x5_bench_portal_members_v1.py

## 6. Ce qui empêche encore un dimensionnement de construction

Le modèle ne résout pas l'action de portique avec la rigidité réelle des nœuds. Il ne vérifie pas les moments aux assemblages traverse/montants, la flexion locale des semelles et des âmes, le voilement local, les charges concentrées sous le vérin, la torsion, le flambement avec imperfections, les effets du second ordre ou la fatigue.

Le chemin inférieur n'est pas encore défini : poutres de base, traverses sous les deux cellules, piédestaux, sièges auto-aligneurs, platines, soudures, boulons et ancrages au sol restent des interfaces conceptuelles. Le chariot excentré et ses rails, ses patins, son verrouillage mécanique et sa rétention ne sont pas dimensionnés. Les efforts latéraux et les moments parasites associés aux défauts d'alignement ne sont pas connus.

La suite de calcul exige donc un plan coté des vrais raccordements, les références et certificats matière des produits retenus, la géométrie des ancrages et le support de sol, puis une analyse de portique/éléments finis indépendante comprenant les assemblages, la base et les modes de défaillance. Les efforts d'actionneur au blocage, les arrêts d'urgence et l'énergie d'une rupture doivent faire l'objet de cas séparés.

**Décision V1 :** écran analytique utile pour hiérarchiser les interfaces, mais **pas de libération pour fabrication ou mise en charge**. Aucun essai ne doit être effectué sur la base de ce seul document.
