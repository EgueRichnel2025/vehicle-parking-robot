# Compact V2 — sensibilité du partage de charge avec compliance verticale équivalente des supports de galets

**Statut :** `PARAMETRIC_EQUIVALENT_VERTICAL_SUPPORT_SPRING_SCREEN_NOT_PHYSICAL_VALIDATION`  
**Périmètre :** étude statique 1 roue, 9 galets, 2 chiralités, réactions avant/arrière provisoires et 9 rigidités équivalentes.  
**Décision :** le partage de réaction dépend fortement de la rigidité verticale supposée des supports. Les rigidités assez faibles pour répartir davantage la charge imposent plusieurs millimètres de déplacement équivalent ; à forte rigidité, le résultat converge vers le modèle rigide où un seul galet porte la charge dans 80 phases sur 81.

## 1. Pourquoi cette étude a été ajoutée

L'écran MuJoCo rigide existant trouve un galet actif dans 320 cas sur 324, et deux galets dans les quatre cas de bascule symétrique à 10°. Cette sortie ne représente pas la flexion de l'axe, l'élasticité du galet ou la souplesse de ses supports. Il est donc utile d'étudier séparément la sensibilité du partage de charge à une compliance verticale équivalente, sans prétendre connaître la rigidité réelle du matériel.

La présente étude ne modifie ni la scène Blender, ni le maillage OBJ, ni le modèle MuJoCo source. Elle rouvre uniquement le maillage OBJ déjà dérivé et traçable depuis la scène V3.

## 2. Modèle et équations

Pour chaque phase et chaque galet, le maillage transformé fournit la hauteur du centre de roue à laquelle ce galet toucherait juste le sol, notée `h_i`. On place ensuite un ressort vertical unilatéral identique entre le support rigide de roue et chacun des neuf galets :

`F_i = k × max(0, h_i − H)`

`Σ F_i = W`

`H` est la hauteur chargée du centre de roue, `W` la réaction normale totale imposée et `k` la rigidité verticale équivalente d'un support de galet. Le solveur calcule exactement l'ensemble actif des ressorts et la hauteur `H` qui équilibre la charge. La somme des neuf réactions doit retrouver `W`.

Les valeurs de `k` balayées sont 100, 250, 500, 1 000, 2 000, 5 000, 10 000, 50 000 et 100 000 N/mm. Ce sont des scénarios de sensibilité choisis pour couvrir une large plage de compliance ; aucune valeur ne provient d'une mesure, d'une fiche fournisseur ou d'une caractérisation de l'axe.

La grille contient 81 phases entre 0 et 40° par pas de 0,5°, les deux chiralités et les deux réactions de roue provisoires (1 865,96 N avant ; 1 243,97 N arrière), soit **2 916 cas**. Les réactions avant/arrière restent les entrées provisoires des études existantes, et non des charges mesurées.

## 3. Résultats

Le tableau donne, pour chaque rigidité, le nombre de phases parmi 81 ayant le nombre indiqué de galets actifs, le plus grand partage de charge d'un galet sur la grille, puis le déplacement vertical équivalent maximal du support de roue. Les résultats LEFT/RIGHT sont symétriques ; les valeurs ci-dessous sont celles de RIGHT.

| `k` (N/mm) | Avant : phases 1 / 2 / 3 galets | Part max. d'un galet | Déplacement max. | Arrière : phases 1 / 2 / 3 galets | Part max. d'un galet | Déplacement max. |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 0 / 23 / 58 | 52,39 % | 9,775 mm | 0 / 48 / 33 | 57,91 % | 7,203 mm |
| 250 | 0 / 68 / 13 | 71,13 % | 5,309 mm | 0 / 78 / 3 | 89,23 % | 4,440 mm |
| 500 | 5 / 76 / 0 | 100 % | 3,732 mm | 25 / 56 / 0 | 100 % | 2,488 mm |
| 1 000 | 37 / 44 / 0 | 100 % | 1,866 mm | 50 / 31 / 0 | 100 % | 1,244 mm |
| 2 000 | 58 / 23 / 0 | 100 % | 0,933 mm | 66 / 15 / 0 | 100 % | 0,622 mm |
| 5 000 | 72 / 9 / 0 | 100 % | 0,373 mm | 74 / 7 / 0 | 100 % | 0,249 mm |
| 10 000 | 76 / 5 / 0 | 100 % | 0,187 mm | 78 / 3 / 0 | 100 % | 0,124 mm |
| 50 000 | 80 / 1 / 0 | 100 % | 0,037 mm | 80 / 1 / 0 | 100 % | 0,025 mm |
| 100 000 | 80 / 1 / 0 | 100 % | 0,019 mm | 80 / 1 / 0 | 100 % | 0,012 mm |

Tous les 2 916 équilibres numériques ferment la réaction normale imposée. Pour les rigidités de 50 000 et 100 000 N/mm, les comptes de phases coïncident exactement avec le rapport MuJoCo rigide source : 80 phases à un galet et une phase à deux galets par groupe de charge et chiralité.

Deux comportements ressortent du modèle :

- À 100 N/mm, deux ou trois galets sont actifs dans toutes les phases, et le galet le plus chargé reste sous 60 % de la réaction. Mais le déplacement équivalent atteint 9,775 mm à l'avant et 7,203 mm à l'arrière ; cette forte souplesse ne peut pas être déclarée acceptable sans conception et course disponibles.
- À partir de 500 N/mm, certaines phases reviennent déjà à un seul galet actif, qui reprend alors 100 % de la réaction. La réduction du déplacement ne garantit donc pas le partage de la charge.

Ce sont des relations entre géométrie rigide et rigidité paramétrique. Elles ne définissent pas la rigidité optimale, la charge de calcul, la résistance d'un axe ou la capacité d'un roulement.

## 4. Ce que le modèle représente — et ne représente pas

Il représente uniquement neuf ressorts verticaux unilatéraux identiques, un par support de galet, dont les positions de premier contact sont dérivées des sommets du maillage OBJ. La charge totale est équilibrée statiquement entre ces ressorts.

Il ne représente pas la flexion réelle des axes, la déformation du barillet, la raideur d'un roulement ou d'une cartouche, la flexion du monobloc araignée ou des flasques, la compliance locale du sol, un patch de contact distribué, les pressions, le frottement, les efforts tangentiels, la rotation des galets, les jeux, l'usure, les tolérances, les charges axiales ou les transitoires dynamiques. La valeur `k` est une rigidité équivalente globale ; elle ne doit pas être attribuée à une pièce physique.

Le modèle est un système ressorts–géométrie de sensibilité, pas une simulation MuJoCo avec pièces élastiques ni un calcul structurel. La bonne corrélation nécessite des mesures de déplacement et de réaction sur un montage de roue représentatif, puis l'identification séparée des contributions de l'axe, du galet, des paliers et du support.

## 5. Conclusion et travaux nécessaires

Le modèle ne justifie pas de remplacer le cas conservateur à un galet par un partage égal entre neuf galets. Un partage plus diffus apparait dans les scénarios souples, mais au prix d'un déplacement équivalent important. Le cas de calcul des axes et roulements doit donc rester conservateur tant qu'une mesure ne démontre pas un partage différent.

Étapes nécessaires avant de convertir cette sensibilité en données de dimensionnement :

1. mesurer les réactions réelles par roue pour le véhicule et la configuration retenus ;
2. caractériser séparément la raideur de l'axe, des portées/paliers, du galet et du carrier ;
3. définir jeux, tolérances, matériaux, traitement de surface, montage et retenues ;
4. construire un modèle de contact élastique distribué et comparer ses déplacements/réactions à un essai instrumenté ;
5. seulement ensuite, réviser les cas de charge et instruire le calcul de résistance et de durée de vie.

`ROB-02` et `MOB-01` restent `BLOCKED`. `roller_load_sharing_validated`, `pin_strength_validated`, `bearing_selection_authorized`, `structural_analysis_authorized`, `loaded_motion_authorized` et `manufacturing_release_authorized` restent `false`.

## 6. Reproduction et artefacts

```bash
python simulation/experiments/mobility/simulate_compact_v2_mecanum_equivalent_support_compliance_v1.py
python -m pytest -q tests/test_compact_v2_mecanum_equivalent_support_compliance_v1.py
```

- Simulateur : `simulation/experiments/mobility/simulate_compact_v2_mecanum_equivalent_support_compliance_v1.py`
- Résultats JSON : `simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.json`
- Résultats CSV : `simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.csv`
- Tests : `tests/test_compact_v2_mecanum_equivalent_support_compliance_v1.py`
- Références : rapport de contact MuJoCo V1, rapport de provenance OBJ V1 et scène Blender V3 par leurs SHA-256 enregistrés dans le JSON.
