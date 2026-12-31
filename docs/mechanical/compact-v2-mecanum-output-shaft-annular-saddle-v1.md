# Compact V2 Mecanum — bossages-selles annulaires des arbres de sortie (V1)

**Date : 31 décembre 2026**  
**Statut : étude géométrique intégrée ; ajustement, attache et dimensionnement ouverts.**

## 1. But et continuité

L'audit des supports jumelés V1 (PR #53) plaçait seize enveloppes annulaires OD32/ID22,4 × 4 mm autour des huit arbres de sortie Ø22. Leur face annulaire n'était adossée qu'à environ 62,016 % par les longerons proxy, avec un débord supérieur de 7 mm. Cette étude poursuit la même scène non décalée en ajoutant un appui annulaire intégré dans l'épaisseur des rails.

Le fichier d'entrée `compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend` n'est jamais écrasé. La nouvelle scène est un dérivé distinct :

- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_annular_saddle_candidate_v1.blend`
- constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_shaft_annular_saddle_v1.py`
- validation indépendante après réouverture : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_annular_saddle_v1.py`
- rapport : `simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json`
- tableau des seize interfaces : `simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.csv`
- validation : `simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1_validation.json`

## 2. Géométrie de travail

Chaque arbre reçoit deux bossages, un sur chaque face latérale du longeron, soit 16 bossages sur quatre longerons. Les bossages sont booléennement intégrés aux rails candidats ; ils ne sont pas des pièces autonomes dans la scène finale.

| Paramètre | Valeur de travail |
|---|---:|
| Enveloppe annulaire supportée | OD32 / ID22,4 mm |
| Bossage de selle | OD40 / ID22,4 mm |
| Profondeur axiale dans le rail | 6 mm |
| Surépaisseur radiale autour de l'OD32 | 4 mm |
| Jeu radial nominal autour de l'arbre Ø22 | 0,2 mm |
| Débord supérieur du bossage au-dessus du rail proxy | environ 11 mm |

Le bossage est situé à l'intérieur de l'épaisseur axiale du longeron et affleure sa face latérale ; il n'augmente donc pas l'encombrement extérieur côté réducteur ou moyeu dans cette construction nominale. Son alésage ID22,4 reprend celui de l'enveloppe annulaire. Il resserre localement le passage Ø24 précédemment ouvert et laisse 0,2 mm de jeu radial nominal sur l'arbre Ø22.

Ce choix fournit géométriquement une portée de face annulaire complète. Il ne constitue pas une prescription de fabrication : le jeu de 0,2 mm peut être trop serré une fois prises en compte les tolérances, la coaxialité, le faux-rond, la flexion et la dilatation.

## 3. Résultats géométriques

- 8 arbres de sortie contrôlés ; 4 longerons candidats ; 16 bossages intégrés ; 16 interfaces de support.
- Les 16 bossages avant union sont des maillages fermés, manifold, monocomposants et de volume signé positif.
- Après union, les quatre longerons sont des solides fermés, manifold, à une seule composante, sans arête de bord ni arête non-manifold.
- Le recouvrement projeté entre la face annulaire OD32/ID22,4 et la portée OD40/ID22,4 est de **100 %** aux 16 interfaces ; la fraction non adossée calculée est de 0 %.
- Les booléens exacts ne révèlent aucune intersection volumique positive entre les huit arbres et les rails intégrés.
- Les intersections exactes bossage/pièces adjacentes (réducteur, moyeu, carriers concernés) n'indiquent aucune intersection volumique positive.
- Après réouverture indépendante de la scène : quatre rails, seize interfaces et huit jeux d'arbres contrôlés à nouveau ; la validation passe.

### Résidus numériques aux faces coplanaires

Le contact bague/rail est coplanaire par construction. Le résidu maximal du booléen Blender sur les seize interfaces est de **0,0305274 mm³**. Les résidus au plus égaux à 0,05 mm³ sont journalisés comme artefacts numériques de contact, et non comme preuve de pénétration matérielle. Tout résultat supérieur à 0,05 mm³ fait échouer le constructeur ou la validation. Les contrôles d'interférence arbres et pièces voisines conservent le seuil strict de 1×10⁻⁴ mm³.

## 4. Ce que ce résultat signifie — et ne signifie pas

La lacune précédente de soutien de face passe d'environ 38 % non adossés à 0 % dans le calcul de recouvrement projeté. Cela ferme uniquement le problème de couverture géométrique nominale de la face annulaire.

Cela ne démontre pas :

- une pression de contact, une rigidité, une capacité radiale/axiale, une durée de vie ou une résistance à la fatigue ;
- un ajustement réalisable entre l'arbre, l'enveloppe et un roulement réel ;
- un alésage coaxial dans une pièce réelle, ni une tolérance de position ou de forme ;
- la capacité de la section réelle du châssis à reprendre les efforts ;
- la faisabilité d'une pièce monobloc, d'un usinage, d'une fonderie ou d'une soudure ;
- la retenue axiale des bagues extérieures ou des bagues intérieures ;
- la trajectoire d'insertion, l'accès de maintenance, ou le comportement en fonctionnement chargé.

Les longerons restent des proxies de 560 × 40 × 42 mm. L'enveloppe OD32/ID22,4 reste un anneau rigide fictif, pas un roulement choisi. Aucun trou d'ancrage, taraudage, boulon, cordon de soudure ou matériau n'est ajouté ou sélectionné.

## 5. Prochaines portes de validation

1. Obtenir la section réelle et le matériau du longeron, puis vérifier l'intégration du bossage dans le profil réel.
2. Construire une chaîne de tolérances complète pour le jeu arbre/alésage, la coaxialité, les faux-ronds et les déformations ; ne pas reprendre automatiquement le jeu nominal de 0,2 mm.
3. Sélectionner un roulement ou palier réel, son ajustement, sa lubrification, son étanchéité, sa vitesse, sa charge et sa durée de vie.
4. Définir séparément la retenue axiale de la bague extérieure et de la bague intérieure, ainsi que le procédé de fabrication/liaison du bossage au rail.
5. Mesurer les réactions de roue, couples, efforts d'impact et cas de charge avant toute analyse structurelle et corrélation d'essai.

**Décision :** conserver cette géométrie comme candidat d'étude uniquement. `ROB-02` et `MOB-01` restent `BLOCKED`. Aucune libération structurelle, fabrication ou opération chargée n'est autorisée.
