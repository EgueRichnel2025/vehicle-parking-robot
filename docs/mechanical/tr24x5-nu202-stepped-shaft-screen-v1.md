<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — NU202 ECP : premier écran de flexion et torsion du col Ø15 mm

**Statut : modèle poutre à section variable et contraintes nominales combinées. Ce calcul ne valide pas le col d'arbre, sa fatigue ou sa fabrication.**

## 1. Objet

L'étude NU202 ECP montre un gain sur la charge minimale, mais exige un journal Ø15 × 11 mm à chaque palier extérieur. Il faut vérifier si cette réduction locale du diamètre du barreau V3 Ø18 mm crée une zone mécaniquement défavorable.

Le modèle compare :
1. l'arbre uniforme Ø18 mm de l'écran V3 actuel ;
2. un arbre avec deux sections Ø15 mm × 11 mm centrées aux paliers extérieurs X = −420 et −20 mm, le reste de la barre restant Ø18 mm.

Les efforts de denture et le poids propre sont conservés à partir du fichier de résultats de l'écran V3. Le couple transmis dans chaque branche est également inclus dans la contrainte nominale de torsion au col.

## 2. Méthode

Le modèle utilise une poutre Euler–Bernoulli avec rigidité de flexion `EI` par élément :
- barre principale Ø18 mm ;
- deux cols de portée Ø15 mm sur 11 mm ;
- quatre appuis radiaux idéaux, translation bloquée, rotation libre ;
- forces transversales d'engrenage appliquées aux stations X = −440, −220 et 0 mm ;
- poids propre dans un plan orthogonal ;
- flexion et poids résolus séparément puis combinés vectoriellement ;
- couple d'une seule branche appliqué à la section de col correspondante.

Les contraintes nominales utilisent :
`σ_b = 32 M / (π d³)`
`τ_t = 16 T / (π d³)`
`σ_VM = √(σ_b² + 3 τ_t²)`

Les contraintes sont calculées au diamètre local de 15 mm dans la zone du journal, avec la même convention de signe que le modèle de poutre.

## 3. Résultats

| Cas | Couple de branche | Flexion nominale max Ø15 | Cisaillement torsion Ø15 | Von Mises nominal Ø15 |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 0,891 N·m | 3,49 MPa | 1,34 MPa | 4,19 MPa |
| MuJoCo 720 kg, SF=2 | 1,296 N·m | 5,07 MPa | 1,96 MPa | 6,10 MPa |
| Analytique bras défavorable | 1,580 N·m | 6,18 MPa | 2,38 MPa | 7,43 MPa |
| MuJoCo 720 kg + damping 0,02 | 2,534 N·m | 9,92 MPa | 3,82 MPa | 11,93 MPa |

Le dernier cas avec damping 0,02 n'est pas le cas nominal de dimensionnement : son paramètre n'a pas été calibré. Il est conservé uniquement comme sensibilité.

Pour comparer avec le modèle uniforme, la contrainte de Von Mises maximale dans le col est estimée à :
- 2,43 MPa pour Ø18 mm dans le cas 420 kg ;
- 3,53 MPa pour Ø18 mm dans le cas 720 kg ;
- 4,30 MPa pour le cas analytique ;
- 6,90 MPa pour le cas damping 0,02.

Dans ce premier modèle, les réactions d'appui ne changent que de 0,06 à 0,16 N entre la barre uniforme et la barre à deux cols. Ce faible écart vient de la courte longueur des cols par rapport à la portée totale et des appuis idéalisés ; il ne signifie pas que les concentrations locales de contrainte sont négligeables.

## 4. Interprétation

Les contraintes nominales calculées restent basses dans tous les scénarios modélisés, y compris le cas damping non calibré. Cela indique que la réduction Ø18→Ø15 sur 11 mm ne produit pas, à elle seule, une forte contrainte nominale de flexion/torsion dans le modèle de poutre.

Mais ce résultat ne suffit pas à valider le col :
- les changements de diamètre créent des épaulements et des concentrations de contrainte ;
- le rayon de raccordement et la géométrie réelle de la portée affectent le facteur `K_t` ;
- les cycles levage/abaissement et les inversions de couple peuvent gouverner la fatigue ;
- le matériau, les traitements, l'état de surface et les tolérances ne sont pas choisis ;
- la flexibilité du roulement, du carter et de ses fixations n'est pas modélisée ;
- les efforts de denture restent des résultantes idéalisées, alignées dans un plan.

Le facteur de concentration de contrainte n'est donc pas appliqué. Il ne faut pas comparer directement 11,93 MPa à une limite d'élasticité pour décider la fabrication.

## 5. Rapport avec le choix du NU202

Le NU202 conserve un avantage :
- charge minimale estimée 58,82 N à 1 504,9 tr/min ;
- réussite du critère de charge minimale dans les quatre cas actuellement modélisés ;
- déplacement axial interne, sans bague extérieure coulissante.

Le coût d'intégration reste élevé :
- deux journaux Ø15 × 11 mm à usiner ;
- épaulement d'arbre dᵦ ≥ 21 mm ;
- entretoise dₐ entre 17,4 et 18,4 mm ;
- diamètre d'appui de logement Dₐ ≤31,3 mm ;
- siège de logement Ø35 mm ;
- redessin des transitions, rayons, retenues et carters.

La marge de charge minimale sur le côté le moins chargé dans le cas 420 kg n'est que d'environ 1,13. La moindre différence entre modèle et machine réelle peut supprimer cette marge.

## 6. Conclusion provisoire

Le premier modèle à section variable ne révèle pas de forte contrainte nominale dans le col Ø15. Il ne justifie cependant pas la création du col dans la CAO : l'étape suivante doit intégrer les rayons réels, calculer les concentrations de contrainte, vérifier la fatigue en flexion/torsion alternées et confirmer les réactions sur une géométrie de carter plus réaliste.

Le NU202 reste un candidat d'étude, pas une référence sélectionnée ni une solution approuvée.

## 7. Fichiers

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_stepped_shaft_v1.py`
- JSON : `simulation/results/tr24x5_nu202_stepped_shaft_screen_v1/tr24x5_nu202_stepped_shaft_screen_v1.json`
- Synthèse CSV : `simulation/results/tr24x5_nu202_stepped_shaft_screen_v1/nu202_stepped_shaft_stress_summary_v1.csv`
- Échantillons CSV : `simulation/results/tr24x5_nu202_stepped_shaft_screen_v1/nu202_stepped_shaft_stress_samples_v1.csv`
- Tests : `tests/test_tr24x5_nu202_stepped_shaft_v1.py`
