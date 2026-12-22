# Sélection préliminaire des patins de guidage — twin-rail V2

Date : 14 décembre 2026

## 1. Décision

Conserver **igus iglide G (anciennement G300)** comme candidat principal de patin remplaçable, sans le figer dans la CAO comme matière approuvée. Le produit a le meilleur compromis trouvé dans les fiches consultées pour la pression statique de contact, le frottement sec contre acier et le comportement PV à faible vitesse. Cette décision est conditionnelle : les valeurs de catalogue décrivent des bagues lisses, pas nos blocs plats.

igus annonce pour iglide G : pression statique admissible de 80 MPa à 20 °C, 40 MPa à 130 °C, coefficient de frottement dynamique sec contre acier 0,08–0,15, PV sec 12 000 psi·ft/min, module 7,8 GPa, densité 1,45 g/cm³, absorption d'humidité 0,7 % à 50 % HR et 4 % à saturation. Le fabricant indique aussi que l'admissible statique diminue avec la température et que la pression de surface spécifiée concerne ses géométries de bagues.

## 2. Réactions et pressions statiques sous charge service

La charge de la V2 est encore l'hypothèse de dépistage 420 kg/coin × 1,5. La réaction de chaque station de guidage est reprise du rapport de réactions V2. Le cas défavorable suppose qu'un seul des deux rails reprend toute la réaction de la station.

| Interface | Réaction/station (kN) | Pression, 2 rails partagés (MPa) | Pression, 1 rail seul (MPa) |
|---|---:|---:|---:|
| I1 | 34.84 | 6.70 | 13.40 |
| I2 | 27.05 | 6.60 | 13.20 |
| I3 | 19.27 | 6.42 | 12.85 |

Le maximum de base est 13,40 MPa. Si seulement 50 % de la surface nominale d'un rail porte réellement (non-planéité, bord, désalignement), la moyenne locale simplifiée double à 26,80 MPa pour I1. Cela reste inférieur à 80 MPa à 20 °C et à 40 MPa à 130 °C pour iglide G, mais ce rapprochement ne constitue pas un facteur de sécurité sur une semelle plate.

## 3. Comparaison des matériaux

| Matière | Donnée de compression la plus pertinente | Frottement sec sur acier | Température continue annoncée | Eau / humidité |
|---|---|---:|---:|---:|
| iglide G | 80 MPa pression statique admissible à 20 °C ; 40 MPa à 130 °C | 0,08–0,15 | 130 °C | 0,7 % à 50 % HR ; max 4 % |
| iglide J | 35,0 MPa pression statique admissible à 20 °C | 0,06–0,18 | 90 °C | 0,3 % à 50 % HR ; max 1,3 % |
| TECAFORM AH POM-C | 20 / 35 / 68 MPa à 1 / 2 / 5 % de compression | 0,21 (ASTM D3702) | 100 °C | 0,05–0,1 % à 24/96 h |
| TIVAR 1000 UHMW-PE | 6,5 / 10,5 / 17 MPa à 1 / 2 / 5 % de compression | 0,12 ASTM ; 0,15–0,30 ISO | 80 °C | <0,1 % |

Attention : POM-C et UHMW-PE sont décrits avec des niveaux de contrainte associés à des déformations de 1–5 %, pas des pressions admissibles de palier. Les valeurs ne sont pas directement comparables aux pressions admissibles fabricants d'igus.

## 4. Vérification PV au cours du mouvement à vide

Scénario de sensibilité : μ guide = 0,30 dans le modèle, inclinaison 5°, charge latérale hypothétique 500 N, déplacement en 2 s. La vitesse de pointe de la course quintique est de 83,09 mm/s. Les réactions des deux stations sont converties en pression moyenne sur l'aire projetée de chaque rail.

| Interface | Pression max. station, 2 rails (MPa) | Pression max. station, 1 rail (MPa) | PV 1 rail (MPa·m/s) |
|---|---:|---:|---:|
| I1 | 0.394 | 0.788 | 0.0655 |
| I2 | 0.386 | 0.772 | 0.0642 |
| I3 | 0.374 | 0.748 | 0.0622 |

Pour iglide G, la limite PV de catalogue convertie vaut environ 0.420 MPa·m/s à 20 °C. Le calcul de premier ordre atteint 0.065 MPa·m/s sur I1, soit 15.6 % de cette limite. Ce ratio est seulement indicatif car le tableau PV s'applique aux bagues lisses contre arbre acier et à leur distribution thermique propre.

Le matériau reste beaucoup plus sollicité en compression statique pendant le maintien du véhicule qu'en PV pendant le mouvement à vide. Le verrouillage indépendant et l'interdiction de déplacement sous charge restent donc essentiels.

## 5. Sensibilité surface de contact iglide G

| Interface | 100 % surface | 75 % surface | 50 % surface | 25 % surface |
|---|---:|---:|---:|---:|
| I1 | 13.40 MPa | 17.87 MPa | 26.80 MPa | 53.60 MPa |
| I2 | 13.20 MPa | 17.60 MPa | 26.39 MPa | 52.79 MPa |
| I3 | 12.85 MPa | 17.13 MPa | 25.69 MPa | 51.39 MPa |

Application d'un facteur comparatif interne 2 à la pression admissible : 40 MPa à 20 °C et 20 MPa à 130 °C. Le cas 50 % de surface reste sous le seuil interne à 20 °C, mais dépasse celui calculé à 130 °C. Nous devons donc connaître la température réelle du patin et maintenir une répartition régulière du contact ; aucun seuil de fonctionnement thermique n'est fixé ici.

## 6. Décision matériaux

1. Candidat principal : iglide G comme patin remplaçable, sous validation igus pour la géométrie plane réelle et le couple exact d'acier.
2. Candidat secondaire : iglide J si l'absorption d'humidité et le faible stick-slip priment, mais sa pression admissible statique est plus basse.
3. POM-C : facile à usiner et dimensionnellement stable, mais il n'offre pas la marge de déformation recherchée dans un cas de contact concentré à un seul rail.
4. TIVAR 1000 : faible friction et faible absorption d'eau, mais nettement plus souple ; il faudrait augmenter la surface ou introduire un autre chemin de charge.

Je ne modifie pas encore l'épaisseur des doublures ni les jeux de la V2. L'iglide G reste un candidat, pas une spécification libératoire.

## 7. Conditions avant validation

- Obtenir la validation ou le calcul constructeur igus pour un patin plan, avec la géométrie de contact réelle et le couple de glissement sur acier.
- Prévoir une contre-face acier résistante à l'usure et à la corrosion ; igus signale que la dureté de l'arbre/contre-face doit augmenter lorsque la charge augmente.
- Mesurer la température maximale réelle dans les patins et l'exposition humidité/eau.
- Tester un rail seul, 50 % de surface effective, appui sur arête, tolérances et défaut d'alignement.
- Mesurer frottement de décollement et frottement dynamique sur les pièces finies, en sec, humide et poussiéreux.
- Vérifier les vis de retenue des patins, l'écrasement local des parois RHS, le fluage, l'usure et l'intervalle d'inspection.

## 8. Sources constructeur

- igus iglide G : https://www.igus.com/plastic-bearings/resources/iglide-material-g300
- igus iglide J : https://www.igus.com/plastic-bearings/resources/iglide-material-j
- igus pression de surface des bagues : https://www.igus.com/plastic-bearings/resources/plain-bearings-iglide-plastic-bushings-pressure-ca
- Ensinger TECAFORM AH : https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural
- Mitsubishi Chemical Advanced Materials TIVAR 1000 : https://www.piedmontcmg.com/wp-content/uploads/2022/02/MCAM_03000_PE_TIVAR-1000-UHMW-PE-natural_PDS_en-US.pdf

## 9. Livrables

- Script : simulation/experiments/mechanical-design/guide_liner_material_screen_v1.py
- JSON : simulation/results/guide_liner_material_screen_v1.json
- CSV : simulation/results/guide_liner_material_screen_v1.csv
- Note : docs/mechanical/guide-liner-material-screen-v1.md

**Limite absolue :** aucune fabrication, aucun essai de levage et aucune utilisation sur véhicule ne sont autorisés par cette sélection préliminaire.
