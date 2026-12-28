# Compact V2 — disposition de l'interface V5/V8 et de la selle soudée V1

**Statut :** `P2_GEOMETRIC_RELIEF_VERIFIED_IN_ISOLATED_V8_SCENARIO_HOST_MISMATCH_AND_ACCESS_UNRESOLVED`  
**Date :** 27 décembre 2026  
**Périmètre :** réconciliation des études géométriques existantes. Aucun nouveau composant n'est dimensionné et aucune scène source n'est modifiée.

## 1. Conclusion

Le P2 est **dispositionné au niveau des preuves, mais pas clos mécaniquement**.

- L'intrusion selle/cordons de l'assemblage V8 initial (4,725329 mm³ par côté) a été retirée dans une variante de relief isolée. La réouverture indépendante retrouve des intersections résiduelles inférieures à 10⁻⁶ mm³ pour les quatre paires contrôlées.
- Cette correction ne résout ni l'installation de la selle ni l'accès de soudage : les trois translations rectilignes échantillonnées rencontrent une intersection avant la pose finale ; les 50 rayons normaux à la paroi latérale traversent la paroi de selle.
- Le RHS V8 n'est pas le membre hôte V5 : la CAO V5 décrit un U ouvert de 54 × 16 mm, épaisseur nominale de 2 mm dans le builder ; le concept V8 suppose un RHS fermé de 76 × 88 × 4,5 mm. Les différences d'enveloppe sont −22 mm en largeur et −72 mm en hauteur côté V5. Aucune de ces deux géométries n'est une métrologie physique.

**Décision : conserver V8 comme étude locale séparée. Ne pas concevoir ni intégrer d'adaptateur V8→V5 et ne pas transférer les charges, soudures ou cotes RHS V8 au compact V2.** Après levée de P1, une interface spécifique au membre V5 réellement mesuré pourra être étudiée depuis ses propres datums.

## 2. Correspondance des hôtes : non démontrée

| Donnée | V5 dans la scène | V8 dans l'étude isolée |
|---|---:|---:|
| Topologie | U ouvert | RHS fermé |
| Enveloppe extérieure | 54 × 16 mm | 76 × 88 mm |
| Épaisseur | 2 mm nominale au builder | 4,5 mm de scénario |
| Origine de la donnée | géométrie nominale CAO | hypothèse de scénario |
| Mesure physique | non | non |

La transformation de repères enregistrée sert uniquement à comparer des coordonnées. Elle ne crée pas de matière correspondante, d'interface de fixation ni de chemin de charge. La substitution directe des sections est rejetée dans le rapport source.

## 3. Intrusion statique selle/cordons : corrigée dans une seule variante isolée

L'assemblage V8 de base signale une intersection exacte de **4,725329 mm³ par côté** entre la selle et le cordon proxy. La variante `front_arm_v8_joint_assembly_fusion_relief_v1.blend` soustrait les deux volumes de cordon proxy de la selle. Après sauvegarde, réouverture indépendante et contrôle, les volumes d'intersection sont :

| Paire | Volume résiduel |
|---|---:|
| RHS / selle | 1,51 × 10⁻¹⁰ mm³ |
| Selle / cordon gauche | 1,08 × 10⁻⁸ mm³ |
| Selle / cordon droit | 2,72 × 10⁻⁸ mm³ |
| Cordon gauche / cordon droit | 0 mm³ |

Le seuil numérique de cette revue géométrique est 10⁻⁶ mm³. Cela vérifie uniquement la complémentarité des maillages tessellés dans cette variante. Ce n'est ni une préparation de soudage, ni une définition de fusion métallurgique, ni une tolérance, ni une acceptation d'ajustement. Le cordon de 3 mm, le rayon de coin, le jeu nul et la section RHS restent des hypothèses.

L'assemblage d'origine n'est pas remplacé par cette variante : son rapport conserve le constat d'interférence historique. La variante de relief n'est pas une pièce libérée.

## 4. Séquence d'assemblage et accès : toujours bloqués

L'étude d'accès existante a contrôlé 50 rayons latéraux (25 par côté) : les 50 traversent la paroi de selle, avec une corde mesurée proche de 12 mm. Cela bloque le corridor direct normal à la face dans les stations échantillonnées ; cela ne prouve pas qu'aucune approche oblique soit possible, car aucun volume d'outil complet n'est défini.

Les trois chemins de translation rectiligne testés pour installer la selle après soudage rencontrent une intersection avant la pose finale :

- axial depuis −X : collision échantillonnée à −24 mm avec les deux cordons ;
- vertical depuis le dessous : collision avec le RHS dès le premier échantillon à −40 mm ;
- latéral depuis −Y : collision avec le RHS dès le premier échantillon à −40 mm.

La pose finale reste sous le seuil d'intersection grâce aux évidements correspondants. Les trajectoires sont discrètes, avec des pas allant jusqu'à 8 mm : aucune recherche complète à six degrés de liberté ni enveloppe de torche, buse, main, robot ou montage n'a été effectuée. On ne peut donc pas conclure que toutes les trajectoires possibles sont impossibles ; on peut seulement conclure que les trois séquences simples testées ne fonctionnent pas.

## 5. Dépendance P1 et prochaine étape autorisée

P1 reste bloquée : aucune mesure physique du membre hôte robot (0/17 observation dans le formulaire existant) et aucune base de charges véhicule/bras approuvée. Le registre P1 et les autorisations demeurent inchangés.

La prochaine étude d'interface devra attendre :

1. l'identification du membre hôte réel ou d'un plan contrôlé approuvé comme source de conception ;
2. sa section complète, les épaisseurs pertinentes, datums, tolérances, matière et permissions d'attache ;
3. une revue de l'interface fonctionnelle du pivot, de son maintien axial, des guidages et des fixations ;
4. une base de charges spécifique à l'architecture latérale sélectionnée.

À cette étape, il faudra créer une conception depuis le V5 mesuré, et non adapter le RHS V8 hypothétique. Aucun calcul de résistance, FEA, fabrication, mouvement chargé ou levage de véhicule n'est autorisé par ce document.

## 6. Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_v5_v8_interface_disposition_v1.py
python3 -m pytest -q tests/test_compact_v2_v5_v8_interface_disposition_v1.py
```

Rapport : `simulation/results/compact_v2_v5_v8_interface_disposition_v1.json`.

Sources principales :
- `cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json`
- `cad/reports/robot/front_arm_v8_joint_assembly_v1.json`
- `cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json`
- `cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1_validation.json`
- `cad/reports/robot/front_arm_v8_relief_access_sequence_v1.json`
- `cad/reports/robot/front_arm_v8_z25_global_integration_v1.json`
- `simulation/results/compact_v2_lift_p1_input_readiness_v1.json`

Toutes les autorisations `fit`, charges, conception structurelle, FEA, fabrication, mouvement chargé et levage restent à `false`.
