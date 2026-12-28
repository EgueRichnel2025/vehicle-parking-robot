# Compact V2 — étude de l'accouplement arbre de sortie, moyeu et monobloc Mecanum

**Date :** 28 décembre 2026  
**Statut :** `OUTPUT_SHAFT_AND_HUB_ENVELOPES_FOUND_COUPLINGS_UNDEFINED_GEOMETRY_SCREEN_ONLY`  
**Décision :** un arbre continu Ø22 mm existe déjà comme enveloppe proxy dans la scène Mecanum v3. Le moyeu et le monobloc ne forment toutefois pas une chaîne mécanique continue. Deux familles d'accouplement sont comparées analytiquement ; aucune n'est sélectionnée ni construite dans la CAO.

## 1. Correction importante par rapport au dossier précédent

La reconstruction initiale du chemin d'efforts avait correctement identifié l'anneau `WHEEL_HUB_RING` comme référence cachée, mais n'avait pas inventorié l'objet `CONTINUOUS_OUTPUT_SHAFT`. La scène v3 contient bien **huit arbres continus proxies**, un par coin moteur, d'environ **Ø22 × 98 mm**.

La continuité d'enveloppe n'est pas une transmission de couple : les huit arbres, les huit moyeux et les carters motoréducteurs restent des références de packaging. Les métadonnées de l'arbre indiquent explicitement :

- `shaft_shoulder_or_coupling_defined = false` ;
- `output_bearing_defined = false` ;
- `wheel_bearing_defined = false` ;
- `axial_retention_defined = false`.

Le carter motoréducteur est un parallélépipède d'enveloppe. L'insertion nominale de 13 mm de l'arbre dans ce volume n'identifie ni arbre de sortie fabricant, ni palier, ni joint, ni accouplement interne.

## 2. Géométrie actuelle mesurée sur les huit coins

| Interface | Dimensions/enveloppes actuelles | Constat |
|---|---:|---|
| Arbre de sortie proxy | Ø22,0001 × 98,0000 mm | 8 objets, pas de portée/épaulement défini |
| Moyeux de référence | Ø38,0001 / alésage Ø22,2 × 8 mm | 8 objets cachés, jeu diamétral avec l'arbre ≈0,200 mm |
| Engagement axial arbre–moyeu | 8,000 mm | Emboîtement nominal, sans clavette ni serrage défini |
| Alésage central de flasque | Ø38,2 mm | Jeu radial moyeu–flasque ≈0,100 mm |
| Couronne du monobloc | Ø39,2 intérieur / Ø45 extérieur | Largeur radiale ≈2,90 mm ; voile axial ≈2,00 mm |
| Jeu radial moyeu–couronne | ≈0,600 mm | Le moyeu Ø38 n'atteint pas l'alésage Ø39,2 |
| Jeu axial moyeu–face de base monobloc | ≈0,371 mm | Pas de contact direct dans la scène actuelle |
| Insertion dans carter motoréducteur | 13 mm | Insertion dans un proxy générique seulement |

Les huit coins présentent la même géométrie nominale à l'écart numérique près. Le rapport JSON contient les bornes et valeurs individuelles par coin.

### Conséquence mécanique

Le chemin du couple est actuellement interrompu à deux interfaces indépendantes :

1. **arbre → moyeu :** jeu diamétral d'environ 0,20 mm, donc aucun contact positif latéral dans l'état nominal et aucun dispositif de serrage/clavetage défini ;
2. **moyeu → monobloc :** le moyeu est environ 1,20 mm trop petit en diamètre pour atteindre le Ø39,2 mm intérieur de la couronne, et son extrémité reste à environ 0,371 mm de la face de base du monobloc.

Une simple clavette entre arbre et moyeu ne résoudrait donc pas à elle seule la deuxième rupture de continuité.

## 3. Base de couple

La source de demande disponible est le maximum de couple de sortie roue observé dans une seule mission logicielle nominale :

- mission simulée : **3,854965 N·m** ;
- sensibilité 2× : **7,709931 N·m** ;
- sensibilité 3× : **11,564896 N·m**.

Aucun limiteur de couple roue n'est configuré. Ces multiplicateurs sont des axes exploratoires et non des facteurs de sécurité certifiés. Le couple de 3,854965 N·m n'est ni un couple nominal fabricant, ni un couple de blocage, ni une limite vérifiée du motoréducteur.

Pour un arbre Ø22 mm, la force tangentielle équivalente au rayon de l'arbre (11 mm) vaut environ **350,45 N à 1×** et **700,90 N à 2×**. La contrainte de cisaillement de torsion du cylindre plein Ø22 mm à 2× vaut environ **3,69 MPa** par la formule circulaire de Saint-Venant. Ce chiffre ne qualifie pas l'arbre : les épaulements, rainures, clavettes, cannelures, portées, concentrations de contrainte, matériau et spectre de fatigue ne sont pas modélisés.

## 4. Candidat A — clavette parallèle normalisée entre arbre et moyeu

Pour un arbre réellement spécifié **nominalement Ø22,000 mm**, la plage DIN 6885-1 correspondante est `17 < d ≤ 22 mm`. La table dimensionnelle consultée indique une clavette parallèle **6 × 6 mm**, avec profondeur de rainure d'arbre `t1 = 3,5 mm`, profondeur de rainure de moyeu `t2 = 2,8 mm` et une plus petite longueur tabulée de **14 mm**. La bande immédiatement supérieure (`d > 22 mm`) passe à une section 8 × 7 mm ; le diamètre nominal réel doit donc être figé avant d'emprunter la ligne 6 × 6.

Le moyeu de référence actuel ne mesure que 8 mm de largeur axiale : il est **6 mm plus court** que la plus petite longueur tabulée de la ligne 6 × 6. Cela ne démontre pas qu'une clavette courte sur mesure serait impossible, mais elle ne correspondrait plus à la longueur standard minimale listée dans cette table.

| Géométrie de clavette 6 × 6 | Longueur 8 mm (paquet actuel) | Longueur 14 mm (plus petite longueur tabulée) |
|---|---:|---:|
| Aire nominale de cisaillement `b × L` | 48 mm² | 84 mm² |
| Aire nominale de matage `(h/2) × L` | 24 mm² | 42 mm² |
| Demande moyenne en cisaillement à 2× | 14,60 MPa | 8,34 MPa |
| Demande moyenne en matage à 2× | 29,20 MPa | 16,69 MPa |

Avec une profondeur de rainure moyeu `t2=2,8 mm`, la paroi radiale simplifiée du moyeu après rainure reste d'environ **5,10 mm** (avant prise en compte des congés de fond, tolérances et concentrations). Les contraintes de la table sont seulement des demandes moyennes de cisaillement/matage, pas une validation de clavette, de rainure ou de matériau.

**Conclusion A :** la clavette est une famille d'accouplement standard plausible à étudier, mais le moyeu 8 mm courant est trop court pour la plus petite longueur 14 mm figurant dans la table de référence. Il faudrait une douille plus longue et une vérification du paquet axial, des épaulements et du moyeu.

## 5. Candidat B — manchon étagé et six ergots axiaux vers le monobloc

La seconde interface nécessite d'atteindre la couronne intérieure Ø39,2 mm du monobloc. Une simple bride circulaire boulonnée n'est pas facile à placer dans la couronne actuelle :

- largeur radiale de couronne : **2,90 mm** ;
- un trou de passage M3 de référence Ø3,4 mm est plus large que cette largeur radiale ;
- un trou M2 de référence Ø2,2 mm ne laisserait qu'environ **0,35 mm** de ligament radial de chaque côté s'il était centré dans cette bande.

Un concept à examiner dans une scène séparée serait un **manchon étagé** :

1. conserver un tronçon principal OD38,0 / ID22,2 mm traversant le passage Ø38,2 mm de la flasque ;
2. étendre sa longueur côté intérieur pour offrir environ 14 mm de prise de clavette avec l'arbre Ø22 nominal ;
3. augmenter localement le diamètre du pilote extérieur à **Ø39,2 mm** pour atteindre l'alésage de la couronne du monobloc ;
4. engager le pilote sur l'épaisseur axiale de la couronne, environ **2,0 mm** ;
5. intégrer six ergots axiaux et six mortaises correspondantes, plutôt qu'un cercle de vis M3 dans le mince voile radial.

Paramètres de premier écran des ergots (non choisis) :

| Paramètre | Valeur d'étude |
|---|---:|
| Nombre d'ergots | 6 |
| Rayon de pas | 20,1 mm |
| Profondeur radiale d'ergot | 1,0 mm |
| Largeur tangentielle d'ergot | 2,5 mm |
| Largeur tangentielle de mortaise | 2,7 mm |
| Engagement axial | 2,0 mm |
| Ligament radial restant de la couronne après une encoche de 1 mm | environ 1,90 mm |

Au couple 2× (7,7099 N·m), la résultante tangentielle au rayon de 20,1 mm vaut **383,58 N**. L'aire projetée par flanc d'ergot (1 × 2 mm) est 2 mm². La pression moyenne projetée théorique serait :

| Ergots supposés en prise | Force par ergot | Pression moyenne projetée |
|---:|---:|---:|
| 1 | 383,58 N | 191,79 MPa |
| 2 | 191,79 N | 95,89 MPa |
| 4 | 95,89 N | 47,95 MPa |
| 6 | 63,93 N | 31,96 MPa |

Le partage égal entre six ergots n'est pas acquis : les tolérances et la flexibilité peuvent conduire à une prise initiale par un seul ergot ou une paire. Les racines d'encoche, bords de contact, rigidité du voile de 2 mm et résistance locale du monobloc ne sont pas vérifiés.

**Conclusion B :** l'architecture étagée six-ergots donne un moyen géométrique possible de connecter le moyeu à la couronne tout en évitant un cercle de petits boulons dans la bande de 2,9 mm. Elle doit faire l'objet d'une variante CAD distincte et d'un contrôle indépendant des intersections et ligaments. Elle n'est pas sélectionnée.

## 6. Candidat C — liaison cylindrique par ajustement serré

Un ajustement serré sur le pilote Ø39,2 mm et 2 mm de longueur d'engagement pourrait aussi transférer du couple par frottement. Un écran simplifié de pression uniforme, à 2× couple, donne les valeurs suivantes :

| Coefficient de frottement hypothétique | Pression uniforme calculée |
|---:|---:|
| 0,08 | 19,96 MPa |
| 0,10 | 15,97 MPa |
| 0,12 | 13,31 MPa |
| 0,15 | 10,65 MPa |
| 0,20 | 7,99 MPa |

Cette formule n'est pas une conception d'interférence : aucun diamètre d'interférence, module d'élasticité, matériau, coefficient de dilatation, état de surface, tolérance, pression de contact admissible, plasticité ou méthode d'assemblage n'est fourni. Avec une longueur axiale de seulement 2 mm et un voile radial étroit, la sensibilité au glissement et à la déformation doit être vérifiée. Aucun coefficient de frottement ne peut être présumé pour la conception finale.

## 7. Retenue axiale

Une bague extérieure DIN 471 pour arbre Ø22 mm a une épaisseur catalogue d'environ 1,19 mm, une largeur de gorge de 1,30 mm et une profondeur de gorge d'environ 0,51 mm. En ajoutant la distance minimale de rive de 1,5 mm indiquée dans le tableau de référence, le besoin axial simplifié au-delà de la face retenue est environ **2,80 mm**.

Dans le paquet de référence de 44 mm de largeur totale, la place disponible à l'extérieur de la face du monobloc (face à environ 20,371 mm du plan médian, demi-largeur de référence 22 mm) est environ **1,629 mm**. Il manque environ **1,171 mm** à ce paquet d'enveloppe pour ajouter la bague et sa rive comme un anneau extérieur simple.

Cela ne prouve pas qu'aucune retenue axiale n'est possible : une gorge noyée, une vis/plaquette axiale, un épaulement révisé ou un changement de paquet sont d'autres familles à étudier. Aucune retenue n'est définie ni validée aujourd'hui, et les valeurs catalogue ne donnent pas la capacité de poussée admissible du montage.

## 8. Comparaison et orientation pour la prochaine variante

| Famille | Avantage | Limite majeure actuelle | Décision |
|---|---|---|---|
| Clavette parallèle 6×6 | Interface arbre–moyeu standard et facilement inspectable | Le moyeu 8 mm est plus court que les 14 mm tabulés ; diamètre réel Ø22 à figer | À conserver comme base de conception |
| Manchon étagé + six ergots | Relie positivement le moyeu à la couronne sans trous M3 dans le voile étroit | Encoche dans une couronne de 2,9 mm, partage des efforts inconnu | Candidat géométrique prioritaire à tester en scène séparée |
| Ajustement serré cylindrique | Pas de trous ni d'ergots | Pression, glissement, matériaux et tolérances inconnus ; engagement de 2 mm court | Sensibilité uniquement |
| Boulons dans la couronne actuelle | Assemblage démontable | M3 dépasse la largeur radiale ; M2 laisse seulement 0,35 mm de ligament par côté | Pas de drop-in crédible dans la géométrie actuelle |

**Orientation retenue pour la prochaine étude géométrique, sans sélection de conception :** examiner une variante isolée associant une longueur utile de clavette de 14 mm sur arbre Ø22 nominal, un manchon OD38/ID22,2 à travers la flasque, un pilote étagé OD39,2 sur 2 mm et six ergots axiaux dans la couronne du monobloc. Il faut aussi comparer au moins une retenue axiale compacte. Avant d'éditer ou de remplacer la scène principale, construire une copie de travail séparée et tester exactitude Boolean, ligaments et collisions.

## 9. Entrées à obtenir avant dimensionnement final

1. Fiche réelle du réducteur et son arbre de sortie : diamètre nominal, matière, épaulements, rainure/cannelure, porte-à-faux, paliers et limites de couple continu/pointe.
2. Matières et procédés du shaft, moyeu, monobloc et flasques, avec propriétés certifiées.
3. Tolérances de l'arbre, de la rainure, de la clavette, du manchon, du pilote étagé et des ergots/mortaises.
4. Couple de sortie vérifié (continu, pointe, blocage, freinage/régénération) et spectre de mission mesuré.
5. Résolution du chemin radial/axial des roulements de roue et du réducteur.
6. FEA de contact non linéaire sur les géométries exactes, incluant prise séquentielle des ergots, matage, racines, flexion locale et tolérances ; essai de torsion de qualification corrélé au modèle.

## 10. Décision ROB-02

La scène contient un arbre continu de packaging, mais les accouplements arbre–moyeu et moyeu–monobloc restent absents. La proposition à clavette et six ergots n'est qu'une orientation pour une future variante distincte. Le couple de mission est simulé et non borné par une limite matérielle vérifiée.

**ROB-02 reste `BLOCKED`.** Aucun diamètre nominal réel, clavette, douille, ergot, ajustement serré, retenue axiale, matériau, palier, résistance, durée de vie, fabrication ou mouvement chargé n'est approuvé.

## 11. Artefacts et reproduction

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_output_hub_coupling_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json`
- Tests : `tests/test_mecanum_output_hub_coupling_v1.py`
- Scène auditée en lecture seule : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

```bash
blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_output_hub_coupling_v1.py
python3 -m pytest -q tests/test_mecanum_output_hub_coupling_v1.py
```
