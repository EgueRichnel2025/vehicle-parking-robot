<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Criblage V1 de l'arbre transversal monobloc NU202 / 7204

**Statut : étude conceptuelle à section variable. Ce rapport ne vaut ni sélection définitive, ni validation de fatigue, ni libération de fabrication. La CAO V3 n'a pas été modifiée.**

## 1. Objet

Le NU202 ECP est le candidat flottant qui passe la formule SKF de charge minimale dans les quatre cas de charge actuellement étudiés. Son alésage de 15 mm impose toutefois de reprendre les deux portées extérieures de l'arbre transversal V3. Le premier écran Ø15 × 11 mm ne représentait que ces deux zones et ne modélisait pas les interfaces centrales Ø20 des 7204.

Cette étude construit un modèle plus complet d'un seul arbre tourné : deux sièges NU202 extérieurs, deux sièges 7204 centraux, leurs épaules intégrées et les transitions de diamètre. Le modèle reste un criblage de première intention.

## 2. Données catalogue et interfaces

### NU202 ECP — deux supports flottants extérieurs

La référence SKF examinée est de dimensions nominales 15 × 35 × 11 mm, déplacement axial interne admissible s ≤ 1 mm, appui d'arbre db minimal 21 mm, appui de logement Da maximal 31,3 mm, rayons ra ≤ 0,6 mm et rb ≤ 0,3 mm. La fiche spécifie aussi un diamètre de manchon ou entretoise da entre 17,4 et 18,4 mm.

### 7204 BEGAP — paire fixe centrale DB/O

Chaque roulement a un alésage de 20 mm et une largeur de 14 mm. La donnée SKF d'appui d'arbre minimale est 25,6 mm, avec rb maximal 0,6 mm. L'appariement de la paire, sa précharge, son serrage axial et le maintien des bagues doivent encore être confirmés.

Les dimensions et tolérances exactes de la variante commandable, son jeu interne et les dessins fabricant restent à confirmer avant achat.

## 3. Géométrie monobloc proposée

La longueur et les limites V3 sont conservées : X = −478,25 à +38,25 mm, soit 516,5 mm. Le concept suppose un seul brut tourné de diamètre initial au moins égal à 28 mm, usiné localement.

| Zone | Position X | Diamètre | Largeur |
|---|---:|---:|---:|
| NU202 gauche, centre −420 | −425,5 à −414,5 mm | Ø15 | 11 mm |
| Épaules NU202 gauche | −430,5 à −425,5 et −414,5 à −409,5 mm | Ø22 | 5 mm chacune |
| 7204 central A, centre −250 | −257 à −243 mm | Ø20 | 14 mm |
| 7204 central B, centre −236 | −243 à −229 mm | Ø20 | 14 mm |
| Épaules de la paire 7204 | −260 à −257 et −229 à −226 mm | Ø28 | 3 mm chacune |
| Épaules NU202 droite | −30,5 à −25,5 et −14,5 à −9,5 mm | Ø22 | 5 mm chacune |
| NU202 droit, centre −20 | −25,5 à −14,5 mm | Ø15 | 11 mm |
| Tronçons principaux | entre les zones précédentes | Ø18 | variable |

La paire centrale forme une portée continue de 28 mm, divisée en deux sièges Ø20 × 14 mm. Les épaules Ø28 dépassent nominalement l'appui minimal de 25,6 mm du 7204. Chaque bague intérieure NU202 est flanquée de deux épaules Ø22, supérieures au minimum nominal de 21 mm.

Les rayons utilisés dans le modèle sont provisoires : 0,3 mm au voisinage des NU202, 0,5 mm pour les transitions de leurs colliers vers le Ø18, 0,5 mm près des sièges 7204 et 0,8 mm aux transitions extérieures Ø28/Ø18. Ils doivent être confrontés aux chanfreins et plans cotés exacts.

**Réserve sur le da NU202 :** Ø18 se situe numériquement dans la plage 17,4–18,4 mm, mais la fiche décrit un diamètre de manchon/entretoise. Ce modèle ne démontre pas qu'un tronçon intégral d'arbre remplit cette fonction. Il faut confirmer la face de contact et la fonction de l'entretoise avant de figer le plan.

Le logement NU202 doit être redessiné pour le roulement Ø35 et son appui Da ≤ 31,3 mm. Aucun carter, couvercle, dispositif de retenue ou jeu axial n'est modifié dans la CAO V3.

## 4. Méthode de calcul

Le script utilise une poutre Euler–Bernoulli 1D à section variable, avec les diamètres Ø15, Ø18, Ø20, Ø22 et Ø28 mm. Les limites de chaque portée, collier et raccordement sont incluses comme nœuds du maillage : un élément ne traverse donc pas implicitement une marche de diamètre.

Les efforts transversaux de denture sont repris du criblage V3 aux stations X = −440, −220 et 0 mm, alignés dans un même plan conservateur. Le poids propre est résolu dans le plan orthogonal. Les quatre supports radiaux bloquent la translation et laissent la rotation libre. Le couple d'une seule branche est utilisé dans le calcul torsionnel.

La contrainte de flexion nominale à chaque raccordement est corrigée par un facteur théorique Kt de congé d'épaulement. La torsion est étudiée par une sensibilité Kts = 1 à 3. Les corrélations torsionnelles fermées sont hors plage pour plusieurs transitions raides, notamment Ø22/Ø15 et Ø28/Ø20 : Kts = 3 est une borne de sensibilité, pas un facteur validé. La contrainte combinée est calculée par Von Mises.

## 5. Réactions d'appui recalculées

Les changements de section modifient légèrement la rigidité. Ces réactions proviennent du nouvel arbre monobloc, pas de l'ancien modèle uniforme Ø18.

| Cas | NU202 gauche | 7204 A | 7204 B | NU202 droit |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 68,15 N | 87,00 N | 141,77 N | 66,44 N |
| MuJoCo 720 kg, SF=2 | 99,09 N | 126,56 N | 206,14 N | 96,60 N |
| Analytique bras défavorable | 120,76 N | 154,25 N | 251,21 N | 117,73 N |
| MuJoCo 720 kg + damping 0,02 | 193,69 N | 247,43 N | 402,91 N | 188,81 N |

Le cas damping 0,02 n'est pas calibré ; il est conservé uniquement comme sensibilité.

## 6. Contraintes aux raccordements

Sous la borne Kts = 3, les maxima estimés sont :

| Cas | Couple par branche | Von Mises maximal | Raccordement critique |
|---|---:|---:|---|
| MuJoCo 420 kg, SF=2 | 0,891 N·m | 12,05 MPa | épaulement intérieur droit Ø22/Ø15, X=−25,5 |
| MuJoCo 720 kg, SF=2 | 1,296 N·m | 17,53 MPa | épaulement intérieur droit Ø22/Ø15, X=−25,5 |
| Analytique bras défavorable | 1,580 N·m | 21,37 MPa | épaulement intérieur droit Ø22/Ø15, X=−25,5 |
| MuJoCo 720 kg + damping 0,02 | 2,534 N·m | 34,28 MPa | épaulement intérieur droit Ø22/Ø15, X=−25,5 |

Au raccordement critique, Kt de flexion vaut environ 2,937. Dans le cas analytique, la sensibilité Kts = 1 à 3 donne environ 17,90 à 21,37 MPa. Pour le cas damping non calibré, elle donne environ 28,71 à 34,28 MPa.

Ces chiffres sont des résultats de poutre avec facteurs théoriques. Ils ne sont pas une validation de résistance : les contraintes locales 3D, les charges axiales signées, les tolérances, les pressions de contact, les effets de surface et la fatigue ne sont pas résolus.

## 7. Sensibilités matière et limites

Le script conserve des sensibilités d'endurance supposée de 100 à 250 MPa et de limite d'élasticité supposée de 250 à 400 MPa. Ce ne sont pas des propriétés matière sélectionnées. Aucun coefficient de sécurité de conception ne doit être déduit de ces rapports : aucun certificat matière, correction d'endurance, facteur de taille, fiabilité ou température n'a été établi. La référence C45E +N reste illustrative.

Limites principales :
- poutre 1D Euler–Bernoulli, appuis radiaux idéalisés ;
- pas de FEA 3D des congés, des épaulements ou des contacts ;
- Kts hors corrélation fermée pour plusieurs racines ;
- pas de sens des efforts d'engrenages en montée et descente, ni de poussées axiales signées ;
- pas de précharge ni de serrage calculé de la paire 7204 DB/O ;
- fonction du manchon da NU202 non résolue ;
- pas de calcul ISO 281, sécurité statique complète, lubrification, température, vitesse critique ou validation fournisseur ;
- aucune fabrication ni aucun essai physique.

## 8. Conclusion et décisions encore bloquantes

La géométrie numérique inclut désormais les quatre sièges de roulement : les deux NU202 Ø15 × 11 mm avec deux épaules Ø22 chacun, et les deux 7204 centraux Ø20 × 14 mm entre des épaules Ø28. Le raccordement Ø22/Ø15 est le point critique du criblage. Le NU202 reste un candidat d'étude, avec une marge de charge minimale antérieure d'environ 13 % dans le cas 420 kg ; il n'est pas sélectionné.

Avant modification CAO :
1. confirmer les dessins fabricant et variantes exactes NU202 ECP et 7204 BEGAP ;
2. résoudre l'appui/manchon da du NU202 ;
3. définir ajustements, retenues, faces de contact, précharge et serrage axial des 7204 ;
4. obtenir les vecteurs d'efforts signés en levage et en descente ;
5. conduire une FEA 3D locale des raccordements et des épaulements ;
6. choisir une matière certifiée et réaliser le dimensionnement fatigue ;
7. recalculer vie ISO 281, lubrification, sécurité statique, dilatation, alignement et vitesse critique ;
8. dessiner le logement NU202 Ø35, puis refaire l'analyse de montage et de dégagement.

Aucun arbre n'a été fabriqué, aucun essai physique n'a été effectué et aucun véhicule n'a été soulevé.

## 9. Fichiers reproductibles

- Script : simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py
- Résultats JSON : simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1/tr24x5_nu202_monobloc_shaft_screen_v1.json
- Synthèse : simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1/monobloc_shaft_case_summary_v1.csv
- Contraintes par raccordement : simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1/monobloc_shaft_step_root_stress_v1.csv
- Sensibilité fatigue : simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1/monobloc_fatigue_sensitivity_v1.csv
- Sensibilité limite d'élasticité : simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1/monobloc_yield_sensitivity_v1.csv
- Tests : tests/test_tr24x5_nu202_monobloc_shaft_v1.py

## 10. Sources

- SKF NU 202 ECP/C3 — fiche produit : https://www.skf.com/us/productinfo/productid-NU%20202%20ECP%2FC3
- SKF NU 202 ECP — fiche technique géométrie et épaulements : https://documents.klium.com/0e214905-ddc2-4fd9-ab03-3467b97b941e/en/technical-data-sheet-skf-nu-202-ecp-nu-202-ecp-en.pdf
- SKF 7204 BEGAP — données d'appui et dimensions : https://www.skf.com/group/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/single-row-angular-contact-ball-bearings/productid-7204%20BEGAP?failover=true
- Corrélations de concentration de contrainte : https://amesweb.info/stress-concentration-factor-calculator/shaft-shoulder-fillet.aspx
- C45E +N, fiche fournisseur indicative : https://mipmipprocms.blob.core.windows.net/mipart-cms/assets/cms/mipart_Material_data_sheet_Steel_1_1191_C45_E_September2021_51770782a6.pdf


## Mise à jour — charges V1 remplacées par le balayage signé V2

Les contraintes et réactions de ce rapport utilisent encore les forces V1 antérieures. L'audit a depuis corrigé les forces d'engrenages coniques au diamètre moyen, avec les largeurs réelles V3 (8 mm latéral, 10 mm central), puis balayé les sens de force et les répartitions 50/50, 60/40 et 70/30. Les contraintes et réactions de la présente version sont donc préliminaires et supersédées pour les charges externes par `docs/mechanical/tr24x5-nu202-signed-bevel-loads-v2.md` et les résultats `simulation/results/tr24x5_nu202_signed_bevel_loads_v2/`.

Cette correction montre notamment que le critère minimal NU202 peut échouer en 420 kg à partir d'un partage 60/40 dans certaines orientations. La FEA 3D locale et la fatigue doivent reprendre les forces V2 ; la CAO reste inchangée.
