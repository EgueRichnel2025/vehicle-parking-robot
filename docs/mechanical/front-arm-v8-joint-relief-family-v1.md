# V8 — famille de poches de dégagement pour raccords de cordons continus

## Pourquoi cette étude ?

L'assemblage V8 précédent a révélé une intersection entre les deux cordons continus en C et la selle à ses raccordements inférieurs. La selle enveloppe le RHS avec une épaisseur nominale de 12 mm ; les raccords du chemin de soudure occupent une petite portion de cette matière. Le modèle de cordon ne peut donc pas être simplement superposé à la selle pleine.

Cette étude explore une solution purement géométrique : retirer de la selle le volume exact occupé par le proxy de cordon, puis conserver le cordon comme solide séparé. La selle et le cordon ont ainsi des interfaces complémentaires, candidates à une future discrétisation conforme.

## Scénarios étudiés

| Paramètre | Valeur |
|---|---:|
| RHS | 76 × 88 × 4,5 mm, scénario hérité |
| Rayon extérieur RHS | 4,5 mm, scénario |
| Selle nominale | 12 mm |
| Jeu RHS / selle | 0 mm, coïncidence nominale |
| Patte triangulaire du cordon | 3 mm, hypothèse non sélectionnée |
| Run-out | 3 mm, scénario |
| Rayons des raccords du chemin C | 1, 2 et 3 mm |
| Pas maximal des stations | 0,35 mm |

Le rayon étudié est celui du chemin central du cordon, et non le rayon du RHS, de pied ou de racine de soudure. Aucune dimension n'a été mesurée sur une pièce réelle.

## Résultats

La soustraction booléenne enlève de la selle environ deux fois le volume d'intersection initial, une poche par flanc :

| Rayon du chemin | Matière retirée de la selle (deux côtés) | Volume restant de selle |
|---:|---:|---:|
| 1 mm | 2,470845 mm³ | 40 318,743682 mm³ |
| 2 mm | 9,450641 mm³ | 40 311,760267 mm³ |
| 3 mm | 20,290431 mm³ | 40 300,934016 mm³ |

Pour les trois scénarios, les selles découpées restent fermées, manifold, connexes, de volume positif et de caractéristique d'Euler 2. Aucun recouvrement BVH entre faces non adjacentes n'est détecté. Les deux solides de cordon restent séparés et fermés. Après découpe, les volumes booléens d'intersection cordon/selle sont inférieurs à `1 × 10⁻⁶ mm³` pour les deux côtés.

## Fichiers générés

- Scène Blender : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_relief_family_v1.blend`
- Rapport JSON : `cad/reports/robot/front_arm_v8_joint_relief_family_v1.json`
- Aperçu : `assets/renders/front_arm_v8_joint_relief_family_v1/joint_relief_family.png`
- Générateur : `simulation/experiments/mechanical-design/build_front_arm_v8_joint_relief_family_v1.py`

## Interprétation et limites essentielles

La poche est découpée exactement à partir du proxy triangulaire de soudure : elle supprime le chevauchement géométrique et crée deux surfaces complémentaires. La réduction de volume calculée est uniquement une mesure géométrique ; elle ne représente pas une perte de résistance calculée.

**La poche reste sur la face intérieure de la selle, côté interface RHS.** Elle ne démontre donc pas que le cordon est accessible à une torche une fois l'ensemble monté, ni qu'une séquence de soudage puis de montage est réalisable. L'accessibilité, l'inspectabilité, la séquence d'assemblage, les jeux réels, la fusion métallurgique, la métallurgie, le procédé, le WPS/PQR et le contrôle qualité restent à étudier.

Le solide de soudure est toujours un proxy triangulaire de 3 mm avec run-out idéalisé. Les solides restent séparés ; aucune topologie de nœuds partagés FEM n'est créée. Le solveur précédent n'est pas relancé.

**Décision :** la famille de poches élimine le chevauchement numérique selle/cordon et conserve la topologie des solides. Elle ne constitue pas une solution de fabrication approuvée. La prochaine porte est l'étude d'accès au joint et de séquence d'assemblage ; il faut vérifier que le cordon peut être déposé et inspecté avec le détail de selle retenu. Si ce n'est pas possible, le concept de selle ou l'emplacement du joint devra changer.

Aucun dimensionnement de soudure, aucune validation structurale, aucun pass/fail, aucune libération de fabrication, aucun mouvement télescopique chargé et aucun levage de véhicule ne sont autorisés.
