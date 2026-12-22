# Chariot de levage vertical du bras avant V5 — concept V1

## Décision de cette étape

Une implantation de chariot vertical propre à la scène V5 est construite et passe les contrôles géométriques locaux ainsi que le balayage discret du cycle complet du bras. **Il s'agit d'un concept de packaging cinématique, pas d'un mécanisme dimensionné ou prêt à fabriquer.** Aucune architecture de roulement, de fixation ou d'actionneur n'est sélectionnée.

Le constructeur historique V1 avait une confusion mm/m qui déplaçait les pièces mobiles de plus de1,15m. Cette étude repart de la scène V5, exprime toutes les entrées en millimètres monde et garde le contrôle de levage séparé du rotor de lacet.

## 1. Architecture géométrique représentée

| Sous-ensemble | Géométrie de scénario | Fonction dans la scène |
|---|---|---|
| Course verticale | 36mm, axe Z | Contrôle `Front_Left_Lift_Control_V5` existant |
| Rotation de bras | 0–90°, axe Z | Rotor `Front_Left_Yaw_Control_V5`, distinct du chariot |
| Guidages fixes | 2 tiges Ø8mm, entraxe30mm, plage Z56–140mm | Guidage vertical du chariot |
| Ancrage inférieur | Platine44×22×4mm, centre (−1099,−128,56)mm | Posée sur le plan supérieur nominal Z54mm du composant véhicule `Front_Compact_v2_deployed_03` |
| Traverse supérieure | 44×22×4mm, centre Z140mm | Maintien géométrique des extrémités de rails |
| Entraînement | Cylindre Ø6mm, longueur84mm | Proxy de vis centrale ; aucun filet n'est modélisé |
| Pont mobile | 60×40×6mm | Liaison des deux patins au support de pivot |
| Raidisseur du support | 10,5×36×12mm | Relie le pont au porte-pivot mobile |
| Patins | 18×18×16mm, alésage Ø8,6mm | Proxies de guidage avec0,3mm de jeu radial nominal sur tiges Ø8 |
| Bloc d'écrou | 10×10×8mm, alésage Ø6,6mm | Proxy coaxial de la vis Ø6, jeu radial nominal0,3mm |

La plaque porteuse de pivot `Front_Compact_v2_deployed_34` et le bossage `Front_Compact_v2_deployed_35` sont rattachés au chariot mobile en translation Z ; ils ne tournent pas avec le rotor de lacet. Le pont, le raidisseur, les patins et le bloc d'écrou suivent le même contrôle de levage. Les tiges de guidage, la vis et les deux traverses restent fixes dans le repère véhicule.

## 2. Dégagements ajoutés

Le profilé de base du bras reçoit une encoche ouverte Ø36mm autour de l'enveloppe nominale Ø34mm du bossage. Le jeu radial géométrique nominal est donc1mm. La plaque porteuse du pivot est dégagée des enveloppes AABB des quatre composants voisins `Front_Compact_v2_deployed_03`, `_15`, `_16` et `_17`, avec un scénario de jeu de0,5mm. Les découpes ont été recalculées sur les maillages réouverts ; aucun contact triangulaire n'est détecté sur ces quatre surfaces.

Le raidisseur a été décalé de0,5mm après le premier balayage : quatre détections triangulaires initiales correspondaient à un contact coplanaire avec la platine d'ancrage inférieure. La position révisée supprime ces contacts tout en conservant son recouvrement d'assemblage avec le pont et la plaque porteuse.

Le bossage d'origine est un **maillage de surface ouvert**, de128 sommets et124 faces, avec128 arêtes de bord,128 arêtes non-manifold et trois composantes. Il ne constitue pas un solide fermé. Le résultat booléen de volume entre ce maillage et l'encoche n'est donc pas utilisé comme preuve de jeu. Le contrôle pertinent est un recouvrement BVH suivi d'un test triangle–triangle SAT, exécuté aux frames1,16 et34 : **zéro intersection triangulaire** dans les trois états. Le jeu radial1mm reste une comparaison nominale de maillages, pas un ajustement physique accepté.

## 3. Résultats de validation

### Contrôles locaux indépendants

- Plaque porteuse dégagée des quatre composants voisins : zéro intersection triangulaire pour chacun.
- Bossage ouvert / encoche du fond du bras : zéro intersection triangulaire aux frames1,16 et34.
- Patin A / tige A et patin B / tige B : volumes booléens d'intersection nuls.
- Bloc d'écrou / vis Ø6 : volume booléen d'intersection nul.
- Douze maillages fermés supplémentaires contrôlés (plaque porteuse, fond du bras, ancrages, tiges, vis, pont, raidisseur, patins et écrou) : connexes, fermés/manifold et de volume positif. Le bossage de surface est évalué séparément et n'entre pas dans ces12 solides.
- Matériel fixe ajouté contre les maillages véhicule : zéro paire candidate AABB avec recouvrement volumique. La platine inférieure est placée sur le plan Z54mm ; son motif de fixation au véhicule n'est pas défini.

### Cycle complet repris avec le chariot inclus

Le validateur global a été adapté pour compter le bossage, la plaque porteuse, les éléments mobiles du chariot et les guides fixes dans le bon ensemble mobile/statique. Le bossage n'est plus exclu en tant qu'interface statique. Résultats :

| Phase | États échantillonnés | Intersections triangulaires exactes |
|---|---:|---:|
| Levage 0–36mm | 37 | 0 |
| Lacet 0–90° | 91 | 0 |
| Coulissement de rangement | 15 | 0 |
| Extension télescopique | 127 | 0 |
| Alignement vertical embout | 14 | 0 |
| Déploiement embout | 91 | 0 |
| Descente embout | 37 | 0 |
| **Total cycle** | **412** | **0** |

Les381 comparaisons inter-étages (127 positions ×3 interfaces) sont également à zéro intersection. Les12 chemins de goupilles passent leurs contrôles dimensionnels, avec une erreur d'alignement maximale de0,000098mm dans le modèle.

L'enveloppe rangée contrôlée est X[−1356,01;−1070]mm, Y[−148;45,56]mm, Z[33,5;85]mm ; elle reste dans le gabarit nominal documenté X[−1670;−1050], Y[−192;192], Z[0;90]mm. Cette conclusion reste bornée aux maillages et échantillons de la scène.

## 4. Limites et points non résolus

- La platine inférieure ne possède aucun plan de vis, trou, boulon ou connexion qualifiée au châssis. Elle est seulement positionnée sur le plan supérieur nominal du composant03.
- Les patins Ø8,6 sont des proxies géométriques : aucun roulement linéaire, longueur de palier, matériau, jeu fournisseur, lubrification ou durée de vie n'est sélectionné.
- Le cylindre Ø6 est une vis proxy lisse : aucun filetage M6, écrou fileté, couple, moteur, réducteur, butée axiale, anti-retour ou verrouillage n'est défini.
- Le bossage ouvert ne définit ni roulement radial, ni retenue axiale, ni surface d'appui qualifiée.
- Les découpes AABB de0,5mm et l'encoche Ø36 sont des dégagements numériques, non des cotes tolérancées.
- Les maillages du véhicule restent des proxies nominaux. Les contrôles sont discrets ; ils ne prouvent pas le mouvement continu, la rigidité, la résistance, la fatigue, le soutien du véhicule ou la sécurité du levage.

Aucun matériau certifié, fournisseur, effort d'actionneur, effort d'arrêt, WPS/PQR ou charge réelle n'est établi. Aucun dimensionnement, FEA, approbation structurelle, fabrication, mouvement sous charge ni levage de véhicule n'est autorisé par cette étude.

## 5. Reproduction et livrables

- Constructeur Blender : `simulation/experiments/mechanical-design/build_front_arm_v5_vertical_lift_carriage_v1.py`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_front_arm_v5_vertical_lift_carriage_v1.py`
- Validateur cycle complet : `simulation/experiments/mechanical-design/validate_front_arm_v5_vertical_lift_carriage_v1_full_cycle.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend`
- Rapports : `cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json`, `_validation.json` et `_full_validation.json`
- Rendu : `assets/renders/front_arm_v5_vertical_lift_carriage_v1/carriage_concept.png`
- Tests : `tests/test_front_arm_v5_vertical_lift_carriage_v1.py`

Commandes :

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v5_vertical_lift_carriage_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v5_vertical_lift_carriage_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v5_vertical_lift_carriage_v1_full_cycle.py
python -m pytest -q tests/test_front_arm_v5_vertical_lift_carriage_v1.py
```
