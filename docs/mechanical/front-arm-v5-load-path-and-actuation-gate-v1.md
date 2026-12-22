<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 — dépistage du chemin de charge et des organes de levage V1

Date : 15 décembre 2026  
Statut : **audit de pré-dimensionnement ; le chariot V5 actuel est rejeté comme chemin de reprise du moment de service. Aucun composant n'est encore approuvé.**

## 1. Objet

Cette étude relie les dimensions du chariot vertical V5 déjà modélisé aux hypothèses historiques de charge du bras. Elle vérifie si l'architecture actuelle peut être simplement complétée avec des roulements, une vis et un dispositif anti-retour. La réponse est non : l'entraxe des guidages est trop faible pour le scénario de moment étudié, l'ancrage au châssis n'existe pas et l'interface de pivot Ø34 est une surface CAO ouverte sans portée ni retenue.

Le but est de fermer les mauvaises pistes avant de détailler les composants. Ce document ne remplace ni un calcul de structure, ni une étude fournisseur, ni une mesure du véhicule.

## 2. Données existantes et statut

Le chariot V5 contient actuellement :

| Élément | Valeur de la scène |
|---|---:|
| Course verticale | 36 mm |
| Guidages | 2 tiges lisses Ø8 mm |
| Entraxe des tiges | 30 mm |
| Portée verticale nominale des tiges | 84 mm (Z56 à Z140) |
| Plaque d'ancrage basse | 44 × 22 × 4 mm |
| Vis centrale | cylindre lisse Ø6 mm, sans filet |
| Bossage de pivot | Ø34 × 12 mm, maillage ouvert |
| Fixation de la plaque au véhicule | aucune vis ni motif défini |

Les patins Ø8,6 mm sont des volumes d'encombrement, pas des roulements linéaires catalogue. Le bloc d'écrou Ø6,6 mm ne possède aucun engagement fileté défini. Le bossage Ø34 n'est pas un solide fermé et ne contient ni alésage fonctionnel, ni épaulement, ni piste de roulement, ni retenue axiale.

## 3. Base de charge — scénario historique seulement

Les notes de dimensionnement précédentes utilisent une masse véhicule de 1 600 kg, une répartition statique 60/40, un facteur dynamique 1,5 et un partage défavorable de 60/40 entre les deux bras d'une roue. Elles donnent un bras dimensionnant à 4 237,92 N et un moment nominal à la racine de 2 830,93 N·m. Avec le facteur additionnel de pivot 1,30, le moment de sensibilité est 3,680 kN·m.

Ces nombres ne sont pas des mesures de l'Elantra, ni une force d'arrêt/actionneur validée. Ils sont repris pour tester la robustesse de l'architecture et doivent être remplacés par un cas de charge approuvé avant dimensionnement.

## 4. Pourquoi les deux tiges Ø8 / entraxe 30 mm sont rejetées

Pour une première représentation idéale du moment repris par un couple de réactions opposées sur deux guidages séparés de `s` :

`R = M / s`

Avec `M = 3 680 N·m` et `s = 0,030 m` :

`R = 3 680 / 0,030 = 122 666,7 N`, soit **122,7 kN par guidage**.

La paire correspond à deux réactions égales et opposées ; leur somme de magnitudes est 245,3 kN. Ce calcul ne compte pas la réaction verticale directe, la flexibilité du cadre, la précharge, les défauts d'alignement, l'impact ni la distribution réelle entre blocs. Il ne s'agit pas d'une charge admissible catalogue. Il suffit néanmoins à démontrer que les tiges Ø8 espacées de 30 mm ne doivent pas être réutilisées comme architecture de reprise du moment de service.

| Entraxe hypothétique | Réaction idéale par guidage |
|---:|---:|
| 30 mm | 122,7 kN |
| 100 mm | 36,8 kN |
| 150 mm | 24,5 kN |
| 200 mm | 18,4 kN |
| 250 mm | 14,7 kN |
| 300 mm | 12,3 kN |

Le tableau inverse de l'annexe JSON calcule aussi les entraxes arithmétiques nécessaires pour des seuils de réaction de 5, 10, 15 et 20 kN. Ces seuils sont des variables de sensibilité, **pas des capacités admissibles** et ne sélectionnent pas l'entraxe final.

## 5. Architecture mécanique à poursuivre

### 5.1 Sous-châssis et ancrage

Créer un sous-châssis rigide dédié, repris sur deux longerons ou traverses dont la section, l'épaisseur, le matériau et les zones d'attache sont connus. L'interface actuelle `Front_Compact_v2_deployed_03` n'est qu'une enveloppe de maillage. La plaque 44 × 22 × 4 mm posée au plan Z54 ne comporte pas de liaison au châssis. Aucun boulon, serrage, cordon de soudure ou renfort ne peut être dimensionné à partir de cette surface.

Ne pas transférer directement le RHS 80 × 40 × 6 mm de l'ancienne étude Plan 17 : cette section appartenait à un berceau plus large et à une architecture différente. Le support de pivot V2 occupait une plateforme de 850 × 750 × 90 mm ; ce résultat n'est pas une preuve de compatibilité avec le châssis compact V5.

### 5.2 Guidages linéaires

Remplacer la paire de tiges par deux rails profilés rigides, espacés autant que le sous-châssis le permet, avec plusieurs patins répartis sur la hauteur. L'entraxe final doit découler du moment et des charges combinées calculés, puis être confronté aux capacités statiques, moments admissibles, rigidités, précharges, longueurs de patins, fixations et tolérances du fabricant. L'architecture illustrée par des tiges Ø8 est abandonnée pour le chemin de charge de service.

### 5.3 Transmission filetée

La vis Ø6 actuelle est seulement un cylindre visuel. La future transmission devra inclure un filet défini, un écrou identifié, un support axial fixe et un support radial/flottant, des butées, un accouplement et une motorisation dimensionnée pour le mouvement **bras déchargé**. Une vis TR24×5 existe dans l'étude séparée du coin de levage de roue, mais elle n'est pas automatiquement transférable au chariot V5 : course, vitesse, effort, encombrement, rendement et conditions de support diffèrent.

La vis ne doit pas devenir le verrou porteur du véhicule. Le chemin de charge en service doit passer par les rails/structure et des verrous mécaniques positifs indépendants.

### 5.4 Pivot de lacet et retenue axiale

Le candidat de projet THK RB20035H est une couronne à rouleaux croisés de 200 mm d'alésage, 295 mm de diamètre extérieur et 35 mm de largeur. Il est destiné à une architecture de pivot beaucoup plus grande que le bossage V5 Ø34. Il impose de remplacer le bossage ouvert par un moyeu intérieur épaulé et un logement annulaire extérieur, avec retenue de la bague séparée par une bride presseuse rigide.

Pour la série RB-H, THK donne comme guides généraux une épaisseur de logement d'au moins 60 % de la hauteur de section, une bride presseuse entre 0,5 et 1,2 fois cette hauteur et, pour un diamètre extérieur entre 200 et 500 mm, au moins 16 boulons équidistants de tailles de référence M5 à M12. Pour B=35 mm, cela correspond à un logement de 21 mm minimum et une bride de 17,5 à 42 mm. Le concept antérieur 25/20 mm et 20 vis M8 est dans cette plage indicative, mais son PCD et son détail de montage restent à confirmer sur le plan RB-H exact et auprès de THK.

La rigidité du logement, de la bride et du groupe de boulons est essentielle sous moment ; une bride mince ou flexible peut déformer la bague et détériorer le contact des rouleaux. Le RB20035H reste un candidat d'étude, non une sélection approuvée pour ce robot.

### 5.5 Anti-retour et maintien en charge

Exigences minimales à concevoir :

1. frein moteur à manque de courant comme retenue secondaire ;
2. verrouillages mécaniques positifs indépendants entre chariot mobile et sous-châssis fixe, dimensionnés pour le cas de charge de service ;
3. détection indépendante de l'état de verrouillage, interverrouillage de commande et interdiction de déplacement tant que les verrous sont chargés.

L'auto-freinage théorique d'une vis trapézoïdale ne remplace pas les verrous : frottement, lubrification, usure et vibration évoluent. Les broches, sièges de verrou et plaques de reprise ne sont pas encore modélisés.

## 6. Décision à cette étape

| Sous-système | Décision |
|---|---|
| Châssis / fixation | Bloqué : section physique et points d'attache absents. |
| Guidages Ø8 / 30 mm | Rejetés pour reprendre le moment de service du scénario historique. |
| Rails profilés | Architecture à étudier ; fournisseur et entraxe non sélectionnés. |
| Vis Ø6 lisse | Rejetée comme transmission réelle. |
| Pivot Ø34 ouvert | Rejeté comme interface de roulement/retention. |
| Couronne RB20035H | Candidat séparé, à confirmer et à intégrer dans un sous-châssis repensé. |
| Anti-retour | Frein secondaire + verrouillage positif indépendant requis ; pièces non conçues. |

Le rapport JSON `front_arm_v5_load_path_and_actuation_gate_v1.json` conserve les calculs et les décisions. Le script `assess_front_arm_v5_load_path_and_actuation_gate_v1.py` le régénère à partir du rapport de construction du chariot V5.

## 7. Porte d'entrée pour le vrai assemblage

Avant de modéliser les supports finaux, il faut relever : section extérieure et intérieure du longeron, épaisseur de paroi, rayon des angles, matière, zones soudables/perçables, encombrement disponible autour du pivot, et plan de montage du roulement sélectionné. Le cas de charge doit également préciser les charges verticales et horizontales, les moments, les chocs, la répartition entre supports et les états de verrouillage.

Une fois ces entrées consolidées, le prochain modèle CAO devra contenir les rails et patins réels, le logement et la bride de roulement, la vis et ses paliers, le chariot, les verrous et les attaches au châssis. Il faudra valider topologie, chaînes de cotes, collisions sur tout le cycle, rigidité, boulons/soudures, fatigue et comportement en cas de défaillance.

**Aucune FEA, validation de résistance, sélection finale fournisseur, fabrication, mouvement chargé ou levage d'un véhicule n'est autorisé par cette note.**

## 8. Reproduction

```bash
python3 simulation/experiments/mechanical-design/assess_front_arm_v5_load_path_and_actuation_gate_v1.py
python -m pytest -q tests/test_front_arm_v5_load_path_and_actuation_gate_v1.py
```
