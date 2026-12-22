<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Interface de racine du bras V5 et bossage de pivot — famille géométrique V1

Date : 15 décembre 2026

## 1. Objet et géométrie de référence

Après l'enregistrement des repères V5/V8, quatre variantes géométriques ont été construites autour de la vraie géométrie V5, sans transposer le RHS hypothétique V8.

La scène V5 source fournit :

- bossage de pivot facetté : Ø34 × 12 mm, centré au voisinage de l'origine de la commande racine ;
- base télescopique : profilé U ouvert, enveloppe 54 × 16 mm, longueur 186 mm ;
- fond et deux joues : 2 mm nominaux dans le builder ;
- fond local : X=−186..0, Y=−27..27, Z=0..2 mm ;
- joues locales : Y=−27..−25 et 25..27 mm, Z=2..16 mm.

Le bossage s'étend de Z=−6 à +6 mm dans le repère racine. Le fond du U occupe Z=0..2 mm : une intersection est donc présente à la géométrie de référence. Le volume exact mesuré précédemment entre les maillages source est 890,542257 mm³.

Toutes les cotes ci-dessus sont extraites de la CAO nominale, non mesurées sur une pièce physique.

## 2. Variantes construites

| ID | Modification | Dégagement géométrique | Effet sur la racine |
|---|---|---|---|
| A — encoche ouverte Ø36 | Découpe circulaire ouverte dans le bord du fond, centrée sur le bossage | 1,0 mm radial autour du bossage Ø34 | Aucun décalage Z |
| B — fond raccourci | Fin du fond à X=−18,5 mm ; les joues restent longues | 1,33 mm entre l'arête du fond et la tangente gauche du bossage | Aucun décalage Z |
| C — racine +6,0 mm | U entier relevé de 6 mm | Plans inférieur du fond et supérieur du bossage coplanaires | +6,0 mm |
| D — racine +6,5 mm | U entier relevé de 6,5 mm | Jeu vertical nominal de 0,5 mm | +6,5 mm |

La variante C présente une aire de contact géométrique nominale partielle d'environ 459,740 mm² sur le dessus du bossage. La surface est partielle parce que le bossage est proche de l'extrémité ouverte du profilé. Ce chiffre ne constitue ni une aire de portée qualifiée, ni une pression de contact, ni une capacité portante.

Les variantes A et B empêchent le recouvrement solide avec le bossage mais enlèvent du matériau au fond du profilé. A conserve davantage de fond que B ; ce constat ne suffit pas à conclure sur leur résistance.

## 3. Validation géométrique indépendante

Un validateur distinct a rouvert la scène, reconstruit la topologie de 16 solides (bossage + fond + deux joues dans chacune des quatre variantes) et recalculé les intersections par booléen exact entre chaque bossage et chaque fond.

Résultat :

- 16/16 solides fermés, manifold, connexes et de volume positif ;
- 4/4 variantes sous le seuil d'intersection de 1e−5 mm³ ;
- 0,000000 mm³ d'intersection calculée dans les quatre options.

Cela valide uniquement l'absence de chevauchement volumique dans la scène nominale. Cela ne valide ni le contact, ni le jeu réel, ni l'insertion, ni l'assemblage, ni le chemin d'effort.

## 4. Contrôle cinématique système des décalages Z

Le validateur V5 existant a été exécuté pour les offsets rigides de racine 0, +6 et +6,5 mm. Chacun balaie 412 états répartis entre levage, pivotement, rangement de l'embout, télescopage, alignement, déploiement et descente.

| Décalage racine | États avec intersections | Paires de triangles | Enveloppe rangée Z | Dépassement du gabarit Z=90 |
|---:|---:|---:|---:|---:|
| 0 mm | 0 / 412 | 0 | 39,5..90,0 mm | 0 |
| +6 mm | 0 / 412 | 0 | 39,5..90,5 mm | 0,5 mm |
| +6,5 mm | 1 / 412 | 12 | 40,0..91,0 mm | 1,0 mm |

Les 381 contrôles de paires aux interfaces télescopiques internes restent sans intersection ; les chemins des axes de goupilles sont dimensionnellement dégagés dans ces rapports. Le décalage +6,5 mm crée l'intersection échantillonnée sur l'état `tip_drop_36mm`.

Limite essentielle : le validateur de trajectoires conserve le bossage de pivot comme interface volontairement exclue des collisions. Le sweep global ne vérifie donc pas l'adaptateur local ou sa fixation. Les modifications A et B maintiennent le datum et réutilisent la cinématique de référence ; les solides d'adaptateur ne sont pas encore insérés dans la scène globale.

## 5. Évaluation d'ingénierie

- **A, encoche Ø36 :** meilleure conservation géométrique du fond parmi les deux solutions à datum constant, mais aucune fixation/portée/liaison de remplacement n'est définie. Gardée comme candidate à détailler, pas sélectionnée.
- **B, fond raccourci :** élimine également l'intersection, mais interrompt plus largement le fond sous les 18,5 derniers millimètres du profilé. Le transfert d'efforts et la rigidité de la racine sont inconnus.
- **C, +6 mm :** le contact plan est géométriquement possible dans le modèle, mais l'enveloppe rangée dépasse déjà le gabarit nominal de 0,5 mm. La retenue n'existe pas dans le modèle.
- **D, +6,5 mm :** jeu nominal de 0,5 mm, mais dépassement de 1 mm et une collision échantillonnée dans la descente de l'embout. Pas retenue comme solution directe.

Aucune variante n'est sélectionnée. La prochaine étape de conception doit d'abord caractériser le bossage : présence d'un alésage caché ou d'un axe, diamètre fonctionnel, épaulement, matière, tolérances, retenue axiale et destination du moment de pivot. À défaut, on ne peut pas décider si le bossage sert de centrage radial, d'appui axial ou simplement de référence visuelle.

## 6. Livrables

- `simulation/experiments/mechanical-design/build_front_arm_v5_pivot_root_interface_family_v1.py` — quatre géométries indépendantes et rendu comparatif ;
- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v5_pivot_root_interface_family_v1.blend` — scène comparative ;
- `assets/renders/front_arm_v5_pivot_root_interface_family_v1/attachment_family.png` — aperçu des variantes ;
- `cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1.json` — géométrie et synthèse de cinématique ;
- `simulation/experiments/mechanical-design/validate_front_arm_v5_pivot_root_interface_family_v1.py` — validation topologique et booléenne indépendante ;
- `cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1_validation.json` — rapport de validation ;
- `simulation/experiments/mechanical-design/run_front_arm_v5_root_offset_motion_sensitivity_v1.py` — reproduction des offsets de racine ;
- rapports système `front_arm_v5_root_offset_plus6mm_validation.json` et `front_arm_v5_root_offset_plus6p5mm_validation.json`.

## 7. Limites et autorisations

Le bossage ne possède dans la CAO examinée aucun perçage, filetage, rainure de clavette, palier ou dispositif de retenue explicitement modélisé. Aucun boulon, axe ou roulement n'est ajouté dans cette famille.

Aucune contrainte de contact, friction, précharge, bearing, arrachement, flexion locale, fatigue ou rigidité n'est évaluée. Aucun calcul FEM n'est lancé. Les trajectoires sont échantillonnées et le modèle véhicule comporte encore des proxies. Aucune mesure physique, validation de montage, sélection de roulement, taille de soudure, approbation structurelle, libération fabrication, mouvement télescopique chargé ou autorisation de levage n'est accordée.
