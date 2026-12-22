<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — NU202 ECP : candidat flottant compact et impact sur l'arbre transversal

**Statut : candidat de calcul à étudier, pas de sélection finale. Le seuil de charge minimale passe dans les quatre cas du modèle actuel, mais le montage impose une réduction locale d'arbre et une refonte des interfaces.**

## 1. Pourquoi examiner le NU202 ECP

Le N204 ECP est devenu le meilleur candidat parmi les roulements flottants de même enveloppe que la V3, mais il ne satisfait pas la formule de charge minimale dans le cas MuJoCo 420 kg. Le NU202 ECP réduit encore le diamètre moyen et la charge minimale requise, tout en conservant le principe NU de flottement axial interne.

Le NU202 ECP est un roulement à rouleaux cylindriques, avec deux brides sur la bague extérieure et aucune sur la bague intérieure. Il accepte le déplacement axial relatif dans les deux sens à l'intérieur du roulement. Il évite donc, comme le NU204/N204, un siège de bague extérieure volontairement libre dans le carter.

## 2. Données catalogue SKF

| Paramètre | SKF NU202 ECP |
|---|---:|
| Alésage d | 15 mm |
| Diamètre extérieur D | 35 mm |
| Largeur B | 11 mm |
| D₁, épaulement de bague extérieure | ≈ 27,7 mm |
| F, diamètre de piste de bague intérieure | 19,3 mm |
| Déplacement axial admissible s | ≤ 1 mm |
| Capacité dynamique C | 12,5 kN |
| Capacité statique C₀ | 10,2 kN |
| Limite de fatigue Pᵤ | 1,22 kN |
| Vitesse de référence | 22 000 tr/min |
| Vitesse limite | 26 000 tr/min |
| Facteur de charge minimale kᵣ | 0,15 |

Interfaces d'épaulement :
- diamètre de manchon/entretoise dₐ : 17,4 à 18,4 mm ;
- diamètre minimal d'appui d'arbre dᵦ : 21 mm ;
- diamètre maximal d'appui de logement Dₐ : 31,3 mm ;
- rayon maximal rₐ : 0,6 mm ;
- rayon maximal rᵦ : 0,3 mm.

Sources : ligne officielle de catalogue SKF pour NU202 ECP, caractéristiques produit NU202 ECP/C3 (même géométrie nominale, variante de jeu C3) et fiche technique générée depuis la base SKF. Les tolérances et valeurs d'épaulement doivent être confirmées sur la fiche du produit exact commandable avant achat.

## 3. Charge minimale au régime V3

La vitesse de l'arbre transversal reste estimée à 1 504,893 tr/min. Le calcul SKF des roulements cylindriques utilise :

`Frm = kr × (6 + 4 n/nr) × (dm/100)²`

avec :
- `kr = 0,15` ;
- `nr = 22 000 tr/min` ;
- `dm = (15 + 35)/2 = 25 mm`.

Il en résulte :

`Frm ≈ 58,82 N`

| Cas | Réaction gauche | Réaction droite | NU202 | NU204 | N204 |
|---|---:|---:|---|---|---|
| MuJoCo 420 kg, SF=2 | 67,85 N | 66,49 N | Passe, marge faible | Échec | Échec |
| MuJoCo 720 kg, SF=2 | 98,66 N | 96,67 N | Passe | Échec | Passe de justesse |
| Analytique bras défavorable | 120,23 N | 117,81 N | Passe | Passe | Passe |
| MuJoCo 720 kg + damping 0,02 | 192,84 N | 188,95 N | Passe | Passe | Passe |

Pour le cas 420 kg, la marge du NU202 du côté le moins chargé est seulement :

`66,49 / 58,82 ≈ 1,13`

Cette marge de 13 % est fragile : une augmentation modérée de vitesse, une baisse de charge réelle, un déséquilibre de partage entre paliers, une erreur sur les efforts de denture ou une modification du modèle peut la supprimer. Le « passage » du critère est seulement un résultat de formule dans le modèle nominal.

Pour la charge maximale actuellement calculée (192,84 N) :
- `P/C ≈ 1,54 %` ;
- `P/C₀ ≈ 1,89 %` ;
- `P/Pᵤ ≈ 15,8 %`.

Ces rapports sont informatifs, mais ne remplacent pas le calcul ISO 281, la sécurité statique ni la validation des charges transitoires.

## 4. Impact sur l'arbre transversal V3

L'encombrement actuel des deux paliers extérieurs est nominalement 20 × 47 × 14 mm. Le NU202 demande 15 × 35 × 11 mm. Il faudrait donc :
- réduire le journal d'extrémité de Ø20 à Ø15 mm ;
- réduire la largeur de portée de 14 à 11 mm ;
- réduire le logement radial de Ø47 à Ø35 mm ;
- redessiner les entretoises et les épaulements.

Le modèle actuel montre un noyau transversal uniforme Ø18 mm, ainsi que des maillages séparés représentant les portées Ø20. Une solution monobloc usinée pourrait être envisagée en tournant localement le Ø18 vers Ø15 sur la largeur du roulement, mais cela crée un col local et une concentration de contrainte. L'assemblage actuel ne décrit pas encore cette construction physique.

### Sensibilité de section locale

Pour un même moment fléchissant nominal, une section circulaire Ø15 par rapport à Ø18 présente :
- un multiplicateur de contrainte nominale en flexion `(18/15)³ = 1,728` ;
- une inertie en flexion réduite à `(15/18)⁴ ≈ 0,482` ;
- une rigidité torsionnelle géométrique réduite dans le même rapport `≈ 0,482`.

Autrement dit, au point aminci, la contrainte nominale de flexion serait environ 73 % plus élevée sous le même moment, et la rigidité locale de section serait réduite d'environ 52 %. Ce calcul ne tient pas compte des rayons, de la concentration de contrainte, de la longueur réelle de col, des réactions de palier ni d'un éventuel manchon. Il ne s'agit pas d'une validation de l'arbre.

### Incompatibilités des pièces de retenue actuelles

| Élément V3 actuel | Valeur | Besoin NU202 | État |
|---|---:|---:|---|
| Entretoises OD25 | 25 mm | 17,4 à 18,4 mm | Hors plage |
| Noyau d'arbre | Ø18 mm | épaulement d'arbre dᵦ ≥ 21 mm | Insuffisant sans collerette/collier/épaulement rapporté |
| Épaulements dessinés séparément | Ø28 mm | dᵦ ≥ 21 mm | Dimension nominale suffisante, contact et liaison non définis |
| Logement | enveloppe Ø68 mm | Dₐ ≤ 31,3 mm pour l'épaulement du logement | À redessiner ; l'enveloppe actuelle n'est pas un carter usiné |

Le diamètre Ø28 mm des objets d'épaulement est suffisant en valeur nominale, mais ces objets sont séparés et les jeux axiaux existants sont positifs. Il faut concevoir une vraie surface d'appui et un maintien de bague intérieure avec la retenue appropriée.

## 5. Flottement et dilatation

Le NU202 permet `s ≤ 1 mm` de déplacement axial interne. La sensibilité thermique précédente, référencée au milieu de la paire 7204 centrale, donnait au maximum environ 0,268 mm pour les scénarios acier/aluminium étudiés. Cela reste en dessous de 1 mm, mais ne valide pas le montage.

Il faut confirmer auprès de SKF si la valeur `s max 1 mm` représente le déplacement total ou la course disponible depuis une position de montage donnée, puis intégrer les tolérances, les gradients thermiques, les défauts d'alignement et les déformations du carter.

## 6. Comparaison synthétique des quatre solutions

| Critère | NU204 ECP | N204 ECP | NU202 ECP | 6204 |
|---|---|---|---|---|
| Encombrement | 20×47×14 | 20×47×14 | 15×35×11 | 20×47×14 |
| Minimum radial calculé à 1 505 tr/min | 106,96 N | 85,57 N | 58,82 N | viscosité dépendante |
| Minimum satisfait en 420 kg | Non | Non | Oui, marge 1,13 | Oui à 68 cSt |
| Minimum satisfait en 720 kg | Non | Oui, marge limitée | Oui | Oui jusqu'à ≈134,4 cSt |
| Flottement | interne | interne | interne | bague coulissante externe |
| Modification du journal V3 | aucune dimension nominale | aucune dimension nominale | Ø15 à créer | Ø20 nominal |
| Modification du logement | appui NU à confirmer | épaulement Dₐ spécifique N | logement Ø35 et Dₐ spécifique | siège glissant / cartouche |
| Principal risque | sous-charge | marge faible à 720 kg | col Ø15, ajustements, retenue | fluage/fretting du siège |

## 7. Décision provisoire

Le NU202 ECP est désormais le candidat qui satisfait la formule de charge minimale pour les quatre cas actuellement documentés, sans exiger une bague extérieure libre de coulisser dans le carter. Cependant, son avantage de charge minimale se paie par une modification significative de la géométrie d'arbre et du logement :
- journal Ø15 et col local ;
- entretoise OD17,4–18,4 ;
- appui d'arbre d'au moins 21 mm ;
- logement Ø35 et appui Dₐ ≤31,3 mm ;
- revalidation de la résistance locale et de la fatigue du col.

La marge de 13 % sur le cas 420 kg reste limitée. Il ne faut pas modifier la CAO avant de calculer la zone Ø15 avec ses concentrations de contraintes et d'avoir vérifié la réponse de l'arbre à section variable.

Le N204 demeure le candidat de même dimension nominale que la V3, mais échoue à 420 kg. Le NU202 passe le critère de minimum de charge dans le modèle actuel, mais n'est pas un remplacement direct. Aucun des quatre roulements n'est encore sélectionné.

## 8. Fichiers de calcul

- Script : `simulation/experiments/mechanical-design/compare_tr24x5_radial_float_bearing_candidates_v2.py`
- Résultats JSON : `simulation/results/tr24x5_radial_float_bearing_candidates_v2/tr24x5_radial_float_bearing_candidates_v2.json`
- Comparaison des charges minimales : `simulation/results/tr24x5_radial_float_bearing_candidates_v2/radial_roller_minimum_loads_v2.csv`
- Sensibilité viscosité 6204 : `simulation/results/tr24x5_radial_float_bearing_candidates_v2/6204_viscosity_minimum_loads_v2.csv`
- Tests : `tests/test_tr24x5_radial_float_bearing_candidates_v2.py`

## 9. Références fabricant

- SKF NU202 ECP, fiche catalogue SKF : https://cdn.skfmediahub.skf.com/api/public/09468794f5d8f85a/pdf_preview_medium/09468794f5d8f85a_pdf_preview_medium.pdf
- SKF NU202 ECP/C3, page produit officielle pour dimensions et performances : https://www.skf.com/us/productinfo/productid-NU%20202%20ECP%2FC3
- SKF, formule de charge minimale des roulements cylindriques : https://cdn.skfmediahub.skf.com/api/public/0901d19680054a8a/pdf_preview_medium/0901d19680054a8a_pdf_preview_medium.pdf


## Complément — section locale Ø15 mm de l'option NU202

L'écran à section variable `docs/mechanical/tr24x5-nu202-stepped-shaft-screen-v1.md` applique un modèle Euler–Bernoulli avec deux cols Ø15 × 11 mm et inclut le couple de branche dans une contrainte nominale combinée de Von Mises. Les résultats maximaux du col vont de 4,19 MPa (cas 420 kg) à 7,43 MPa (analytique défavorable) ; le cas damping non calibré atteint 11,93 MPa.

Ces valeurs restent un premier écran : aucun facteur de concentration au raccordement, fatigue, contrainte résiduelle, matériau ou validation physique n'est inclus. Elles montrent seulement qu'il faut poursuivre le calcul de transition Ø18/Ø15 avant toute intégration CAO.


## Complément — intégration monobloc des sièges NU202 et 7204

Le criblage suivant intègre dans un seul arbre tourné à section variable les deux sièges NU202 extérieurs Ø15 × 11 mm, leurs deux épaules Ø22, et les deux sièges centraux 7204 Ø20 × 14 mm avec épaules Ø28. Le modèle de poutre comprend désormais les transitions de diamètre et recalcule les réactions ainsi que les contraintes théoriques aux congés. Voir `docs/mechanical/tr24x5-nu202-monobloc-shaft-screen-v1.md` et le script `simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py`.

Ce travail reste un criblage, pas une validation de fabrication : les ajustements, la fonction du manchon NU202, le serrage/précharge de la paire 7204, la fatigue et la FEA locale restent ouverts. La CAO V3 n'a pas été modifiée.


## Mise à jour — robustesse de charge NU202 avec forces V3 corrigées

Le passage du NU202 au critère de charge minimale présenté dans ce rapport supposait un partage symétrique des efforts. Les forces V3 ont depuis été recalculées au diamètre moyen et avec les largeurs réelles des dentures, puis soumises à un balayage de partage 50/50, 60/40 et 70/30 et de signes d'efforts.

Avec un minimum estimé de 58,82 N à 1 504,893 tr/min, le cas 420 kg donne une réaction extérieure minimale de 72,79 N en partage 50/50, mais 58,09 N en 60/40 et 43,40 N en 70/30. Le critère n'est donc pas robuste au déséquilibre dans le cas 420 kg. Le cas 720 kg conserve une marge plus élevée, mais la sensibilité 70/30 n'offre qu'environ 7,2 % de marge. Voir `docs/mechanical/tr24x5-nu202-signed-bevel-loads-v2.md`.

Les valeurs antérieures de réactions et de contraintes ne doivent plus être reprises seules pour dimensionner le NU202 ou son arbre. Aucun changement CAO ni choix de roulement final n'est autorisé par ce résultat de criblage.


## Complément — comparaison des quatre candidats sous réactions V2

La comparaison du NU202, N204, NU204 et 6204 a été recalculée avec les réactions signées V2 et les largeurs de denture V3 corrigées. Le NU202 passe 420 kg seulement en partage 50/50 ; il échoue à 60/40 et 70/30. Le rapport `docs/mechanical/tr24x5-signed-floating-bearing-candidates-v1.md` rassemble les seuils et les limites de chaque montage. Aucun candidat n'est définitivement sélectionné.
