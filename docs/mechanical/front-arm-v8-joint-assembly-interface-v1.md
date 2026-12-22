# V8 — assemblage RHS / selle / cordons continus et contrôle d'interface

## Objectif

Cette étape assemble dans une scène Blender indépendante le RHS creux, la selle en U et les deux cordons continus en C. L'objectif est de contrôler la cohérence spatiale des composants avant de préparer une étude FEM avec interfaces conformes.

## Scénario utilisé

| Paramètre | Valeur du scénario |
|---|---:|
| RHS | 76 × 88 × 4,5 mm |
| Rayon extérieur RHS | 4,5 mm |
| Selle | épaisseur nominale 12 mm |
| Longueur selle X | 3 à 25 mm |
| Jeu nominal RHS/selle | 0 mm |
| Rayon des raccordements du chemin de soudure | 2 mm |
| Patte triangulaire | 3 mm, hypothèse non sélectionnée |
| Run-out | 3 mm, hypothèse |

Ces valeurs sont héritées des modèles de concept et/ou choisies pour un balayage numérique. Elles ne sont ni des mesures physiques, ni des spécifications certifiées, ni des paramètres de soudage approuvés.

## Fichiers

- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_v1.blend`
- Aperçu : `assets/renders/front_arm_v8_joint_assembly_v1/joint_assembly.png`
- Rapport d'assemblage : `cad/reports/robot/front_arm_v8_joint_assembly_v1.json`
- Contrôle Boolean : `cad/reports/robot/front_arm_v8_joint_assembly_interface_validation_v1.json`
- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v8_joint_assembly_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v8_joint_assembly_interfaces_v1.py`

## Résultats

### RHS et selle

Les profils internes de la selle reproduisent le profil extérieur nominal du RHS avec un jeu déclaré de zéro. Le contrôle Boolean donne un volume d'intersection d'environ `1,5 × 10⁻¹⁰ mm³`, sous la résolution numérique pratique de ce contrôle. Cela n'approuve ni l'ajustement physique, ni la tolérance, ni un maillage conforme : les deux corps restent des objets indépendants.

### Cordons et RHS

Le Boolean exact renvoie le volume complet du cordon, résultat ambigu sur cette interface coplanaire. Le test indépendant des demi-espaces confirme que les sommets du cordon restent du côté extérieur de la face latérale du RHS (`|Y| ≥ 38 mm`, à la tolérance numérique près). Le résultat Boolean n'est donc pas interprété comme une pénétration réelle dans le RHS.

### Cordons et selle — défaut à corriger

Le Boolean exact donne environ **4,725329 mm³ d'intersection par cordon**. Le contrôle par coordonnées trouve 62 sommets strictement dans la région latérale de la selle pour chaque côté. La pénétration apparaît à la transition arrondie entre le retour avant et le talon inférieur : le chemin central arrondi passe à l'intérieur de l'enveloppe de la selle, dont le coin reste carré.

Ce n'est pas accepté comme ajustement ni automatiquement considéré comme une pénétration de fusion correcte. La géométrie actuelle doit être revue. Les deux cordons n'intersectent pas entre eux.

## Décision d'ingénierie

**FEM bloqué à ce stade.** Il faut corriger la transition inférieure selle/cordon (par exemple, étudier un rayon correspondant sur l'enveloppe de la selle ou un autre profil de raccordement), puis refaire le contrôle des volumes et des interfaces. Toute zone de fusion imposée devra rester une hypothèse clairement paramétrée et revue ; elle ne doit pas être confondue avec un jeu ou une pénétration mesurés.

Avant FEM, il faut encore construire des interfaces conformes avec nœuds partagés ou une formulation de contact justifiée, contrôler la qualité du maillage volumique et vérifier la méthode de transfert des efforts.

Aucun dimensionnement ou code de soudage, aucune validation structurale, aucune libération de fabrication, aucun mouvement télescopique sous charge du véhicule et aucun levage ne sont autorisés.
