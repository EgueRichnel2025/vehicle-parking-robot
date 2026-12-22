<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — maquette CAO conceptuelle du banc à deux vis

**Date :** 22 décembre 2026  
**Statut :** `CONCEPT_GEOMETRY_NOT_STRUCTURAL_SIZING`  
**Objet :** matérialiser en 3D le portique, le chariot d'excentricité et les interfaces métrologiques du banc défini dans [l'avant-projet instrumenté](tr24x5-dual-screw-bench-design-v1.md).

> Cette maquette est une représentation d'architecture et d'encombrement. Elle n'est ni un plan de fabrication, ni une note de calcul, ni une preuve de rigidité ou de résistance. Les volumes du portique sont des enveloppes visuelles génériques : aucune section métallique, épaisseur, nuance, soudure, fixation ou ancre n'est sélectionnée. Aucune charge admissible, charge de preuve, capacité nominale ou autorisation d'essai n'est assignée.

## 1. Fichiers générés

| Fichier | Rôle |
|---|---|
| `cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py` | Générateur Blender reproductible |
| `cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.blend` | Scène Blender native modifiable |
| `cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.glb` | Export glTF binaire pour visualisation et intégration |
| `cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/renders/tr24x5_dual_screw_bench_portal_concept_v1_isometric.png` | Vue isométrique de revue |
| `cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.json` | Manifeste des dimensions d'interface et limites de la maquette |

Génération depuis la racine du dépôt :

```bash
blender -b -t 4 --python cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py
```

Les dimensions de la scène sont exprimées en millimètres. Le rendu ne remplace pas l'inspection du modèle Blender ou du GLB.

## 2. Architecture représentée

Le modèle contient :

- un portique fermé avec deux montants, une traverse haute et une embase conceptuelle ;
- un chariot de réglage transversal sur guides, représenté au point neutre (e=0), avec enveloppes fantômes aux limites (e=-120) et (+120) mm ;
- un actionneur vertical générique, une cellule de référence LC-ACT, un siège sphérique et un plateau d'introduction de charge ;
- une pièce d'essai simplifiée et deux appuis à (x=-140) et (+140) mm, soit une portée de référence de 280 mm ;
- deux axes de vis TR24×5 schématiques avec leurs cassettes et réducteurs génériques ;
- deux capteurs de couple coaxiaux TC-L et TC-R, placés sur les sorties de réduction avant les vis ;
- les enveloppes des codeurs, de POS-E, de POS-Z et des sondes de température ;
- des rappels visuels de carters et d'arrêt d'urgence, sans prétendre définir le dispositif de sécurité.

Les cellules LC-L et LC-R sont représentées dans les deux chemins de réaction sous la pièce d'essai. Les trois cellules de charge (LC-L, LC-R et LC-ACT) restent des enveloppes de capteurs ; les interfaces auto-aligneuses sont schématiques.

## 3. Interfaces géométriques conservées

| Interface | Valeur représentée | Statut |
|---|---:|---|
| Centre d'appui gauche | −140 mm | Référence du modèle de partage de charge |
| Centre d'appui droit | +140 mm | Référence du modèle de partage de charge |
| Portée entre appuis | 280 mm | Contrôle géométrique automatisé |
| Course latérale du chariot | −120 à +120 mm | Enveloppe d'architecture, verrouillage non conçu |
| Position représentée du chariot | 0 mm | Vue neutre ; pas une position d'essai |
| Axes des deux vis | x = −140 et +140 mm | Enveloppes coaxiales conceptuelles |
| Déplacement POS-Z | 0–50 mm | Plage candidate, course réelle à confirmer |

La maquette reprend les positions d'appui et la plage d'excentricité définies dans l'étude métrologique. Elle ne prouve pas que les enveloppes des composants choisis seront compatibles en pratique : les références commerciales, les plans fournisseurs et les tolérances restent à intégrer.

## 4. Limites de la géométrie

**À ne pas interpréter comme des dimensions de fabrication :**

- les sections carrées apparentes des montants, de la traverse et de l'embase ;
- l'épaisseur apparente des plaques, les pieds et les marqueurs d'ancrage ;
- les diamètres des cylindres d'actionneur, des vis et des arbres ;
- les boîtiers, supports de capteurs, réducteurs et enveloppes de carters ;
- les positions relatives des éléments internes non cotés dans le manifeste.

La forme filetée TR24×5 n'est pas modélisée. Les composants sont des volumes d'encombrement pour clarifier le chemin fonctionnel. Les fantômes du chariot indiquent seulement les positions extrêmes de son axe de translation ; ils ne constituent pas une vérification de collision complète ni une conception du système de blocage.

## 5. Vérifications automatisées

Le test `tests/test_tr24x5_bench_cad_concept_v1.py` vérifie :

1. le statut de maquette non structurelle et l'absence de charge admissible ;
2. la portée 280 mm et les centres ±140 mm ;
3. l'enveloppe latérale ±120 mm ;
4. l'association des axes de vis et des capteurs TC-L / TC-R ;
5. la présence de tous les repères du plan de mesure ;
6. l'existence et la taille minimale des exports Blender, GLB et PNG.

Ces contrôles portent sur les paramètres déclarés et les fichiers générés. Ils ne remplacent ni une analyse d'interférences détaillée, ni une simulation cinématique, ni une analyse structurelle.

## 6. Travaux requis avant toute réalisation ou mise en charge

1. Définir les références exactes des capteurs, vérin, vis, paliers et réducteurs, puis importer leurs plans certifiés.
2. Détailler le chemin de charge complet, les interfaces auto-aligneuses, les guidages, le verrouillage du chariot et les dispositifs de retenue.
3. Calculer indépendamment les montants, la traverse, la semelle, le chariot excentré, les assemblages, les soudures et les ancrages : flexion, torsion, flambement, rigidité, fatigue, glissement et renversement.
4. Étudier les défauts d'alignement, les charges latérales, les moments parasites, les ruptures de capteur, vis, arbre ou accouplement et le confinement des pièces.
5. Définir et valider les protections mécaniques, butées indépendantes, limiteurs, arrêt d'urgence, commande à distance et zone d'exclusion.
6. Faire revoir les calculs et la procédure par une personne compétente avant de déterminer une éventuelle charge d'essai.

Le moment de référence de 688,7 N·m issu du modèle ne fixe pas à lui seul une capacité de bâti ou une charge de preuve. Aucun chargement de la maquette ou levage de véhicule n'est autorisé par ces fichiers.
