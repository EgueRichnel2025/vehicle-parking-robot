# Compact V2 — vérification paramétrique du taraudage M6 et de la précharge axiale

**Date :** 28 décembre 2026  
**Statut :** `PARAMETERISED_THREAD_AND_PRELOAD_SCREEN_COMPLETE_MATERIAL_AND_FASTENER_NOT_SELECTED`  
**Décision :** la profondeur du trou borgne a été corrigée dans une variante indépendante, puis le cisaillement des filets et la précharge M6 ont été examinés par balayage paramétrique. Le matériau réel de l'arbre et la classe de la vis restent inconnus : aucune capacité admissible ni aucun couple de serrage n'est validé.

## 1. Ce que les fichiers permettent réellement d'affirmer

L'objet d'arbre d'origine est explicitement un `CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY` avec les propriétés suivantes :

- `physical_component = false` ;
- `dimensioned_for_fabrication = false` ;
- `structural_release = false` ;
- `fit_accepted = false` ;
- `nominal_diameter_mm = 22.000075` ;
- matériau Blender : `STUDY | Continuous axle proxy`, sans nuance ni propriétés mécaniques associées.

Le fichier ne fournit donc ni limite élastique, ni dureté, ni résistance en traction, ni traitement thermique de l'arbre. Aucune classe de vis M6 n'est non plus sélectionnée. Les classes 8.8, 10.9 et 12.9 qui suivent sont des scénarios, et non une spécification.

## 2. Correction de la géométrie du trou borgne

La V2 avait un noyau de perçage Ø5 × 10,2 mm pour un engagement fileté nominal visé de 10 mm : la réserve droite n'était que de **0,2 mm**, insuffisante pour garantir le dégagement de l'entrée et du chanfrein d'un taraud.

La V3 indépendante ajoute :

| Paramètre | Valeur candidate |
|---|---:|
| Diamètre du foret | 5,0 mm |
| Profondeur droite | 13,2 mm |
| Engagement fileté complet visé | 10,0 mm |
| Réserve droite au-delà de l'engagement | 3,2 mm |
| Angle de pointe du foret supposé | 118° |
| Profondeur de la pointe conique | 1,502 mm |
| Profondeur totale géométrique | 14,702 mm |

La réserve de 3,2 mm est une enveloppe géométrique d'étude, pas une garantie de taraudage plein sur 10 mm. Le type de taraud (entrée, intermédiaire, fond), son chanfrein, la longueur réellement filetée et le dessin de la vis restent à définir. Les filets hélicoïdaux ne sont pas modélisés.

Les 8 arbres candidats sont fermés/manifold après extension du perçage ; la scène V2 et la scène Blender originale restent inchangées.

## 3. Dimensions de filetage utilisées pour le dépistage

Référence nominale : M6 × 1, filetage métrique ISO, classe de tolérance envisagée 6H interne / 6g externe.

| Dimension | Valeur de référence |
|---|---:|
| Pas P | 1,000 mm |
| D2 interne 6H min / max | 5,350 / 5,500 mm |
| D1 interne 6H min / max | 4,917 / 5,153 mm |
| d externe 6g min / max | 5,794 / 5,974 mm |
| d2 externe 6g min / max | 5,212 / 5,324 mm |
| Aire de traction nominale M6 | 20,1 mm² |

Attention : la plage normale d'engagement indiquée dans le tableau ISO 965-2:2024 pour M6 × 1 est de 3 à 9 mm. L'engagement visé de 10 mm est au-delà de cette plage normale ; les limites 6H/6g ci-dessus servent au dépistage, mais le groupe d'engagement long applicable et les calibres GO/NO-GO doivent être vérifiés avant de figer les dimensions.

## 4. Aires de cisaillement nominales du filetage

Un écran de géométrie de filets parallèles reprend la formulation de surface de cisaillement des filetages parallèles indiquée dans l'Annexe G de l'ISO 9809-1:2019 (référence à FED-STD-H28). Il s'agit d'un calcul d'aire, pas du calcul complet d'un assemblage selon ISO 16224:2026.

Avec `n = 1/P`, `Le` longueur de prise, `dmin = 5,794 mm`, `D2max = 5,500 mm`, `D1max = 5,153 mm` et `d2min = 5,212 mm` :

- filetage intérieur : `Aint = π n Le dmin [1/(2n) + tan(30°)(dmin − D2max)]` ;
- filetage extérieur : `Aext = π n Le D1max [1/(2n) + tan(30°)(d2min − D1max)]`.

À 10 mm d'engagement géométrique :

| Surface calculée | Aire |
|---|---:|
| Arrachement du taraudage intérieur | 121,91 mm² |
| Arrachement du filet extérieur de vis | 86,46 mm² |

Ces aires ne sont pas encore des capacités. Il faut leur appliquer les résistances au cisaillement des deux matériaux, les limites géométriques réelles, la rigidité locale et la distribution non uniforme de charge entre filets. La première spire porte davantage que les suivantes.

## 5. Sensibilité de capacité du taraudage à la matière hypothétique de l'arbre

Pour rendre le manque de donnée visible, quatre limites élastiques usuelles servent seulement de repères paramétriques. L'estimation de cisaillement d'écoulement est `τy ≈ Re/√3` (von Mises) et la contrainte admissible de dépistage vaut `τy/FS`.

| Benchmark non assigné | Re hypothétique | Capacité à Le=10 mm, FS=2 |
|---|---:|---:|
| S235-like | 235 MPa | 8,27 kN |
| S355-like | 355 MPa | 12,49 kN |
| S460-like | 460 MPa | 16,19 kN |
| S690-like | 690 MPa | 24,28 kN |

Aucun de ces matériaux n'est affecté à l'arbre réel. La comparaison démontre pourquoi le choix du matériau est déterminant : avec le scénario S235-like et FS=2, la capacité de dépistage du taraudage n'est que de 8,27 kN ; avec S355-like, elle atteint 12,49 kN. La vis ne peut pas être sélectionnée indépendamment de l'arbre taraudé.

### Longueur de filet complète : sensibilité S355-like, FS=2

| Engagement complet | Aire intérieure | Capacité indicative |
|---:|---:|---:|
| 5 mm | 60,95 mm² | 6,25 kN |
| 6 mm | 73,15 mm² | 7,50 kN |
| 7 mm | 85,34 mm² | 8,75 kN |
| 8 mm | 97,53 mm² | 9,99 kN |
| 9 mm | 109,72 mm² | 11,24 kN |
| 10 mm | 121,91 mm² | 12,49 kN |

Les lignes à 10 mm sont une extrapolation du dépistage au-delà de l'engagement normal M6 indiqué dans ISO 965-2 ; elles ne remplacent pas le calcul final de filetage long selon la géométrie et la matière effectivement retenues.

## 6. Précharge : scénarios de classe de vis M6

Les charges de preuve M6 reprises du Tableau 5 de l'ISO 898-1:2013 sont : 11,6 kN pour 8.8, 16,7 kN pour 10.9 et 19,5 kN pour 12.9. L'édition ISO 898-1:2013 est indiquée comme revue et confirmée en 2025.

Pour visualiser les ordres de grandeur, une précharge hypothétique de 70 % de la charge de preuve est balayée. Le couple indicatif est calculé par `T = K F d`, avec `K = 0,15 / 0,20 / 0,25`. Ces K sont des hypothèses de frottement, pas des coefficients mesurés ni des consignes de serrage.

| Classe vis | Charge de preuve | Précharge 70 % | Couple indicatif K=0,20 | Couple pour K=0,15–0,25 |
|---|---:|---:|---:|---:|
| 8.8 | 11,60 kN | 8,12 kN | 9,74 N·m | 7,31–12,18 N·m |
| 10.9 | 16,70 kN | 11,69 kN | 14,03 N·m | 10,52–17,54 N·m |
| 12.9 | 19,50 kN | 13,65 kN | 16,38 N·m | 12,29–20,48 N·m |

Le couple réel peut varier fortement avec le revêtement, la lubrification, l'état des filets et la portée sous tête. L'essai couple–tension selon ISO 16047 et la vérification du produit réel sont nécessaires. Aucune de ces valeurs n'est une instruction à appliquer sur le prototype.

## 7. Conséquence combinée de la précharge et d'un effort axial externe

Borne conservatrice : toute la charge axiale externe est ajoutée à la traction de la vis, sans créditer le partage de charge par les surfaces serrées. Dans cette borne, après la précharge de 70 %, il ne reste que 30 % de la charge de preuve :

- classe 8.8 : 3,48 kN de marge ;
- classe 10.9 : 5,01 kN ;
- classe 12.9 : 5,85 kN.

À 5 kN externes hypothétiques, la borne de traction est 13,12 kN (8.8, au-dessus de la preuve), 16,69 kN (10.9, quasiment à la preuve) et 18,65 kN (12.9). Ce n'est pas une charge de mission identifiée ; la fraction d'effort réellement reprise par la vis dépend de la rigidité du joint, non encore déterminée.

## 8. Section nette indicative à l'extrémité de l'arbre

Un simple calcul de section brute Ø22 moins le noyau axial Ø5 et le rectangle de rainure 6,1 × 3,5 donne environ **339,15 mm²** de section nette projetée. Cette valeur ne couvre pas l'interaction tridimensionnelle trou borgne/rainure, les concentrations de contrainte, la flexion, la torsion ni les effets de fond de filet. Elle ne constitue donc pas une validation de l'arbre.

## 9. Points de décision avant toute validation

1. Identifier le vrai motoréducteur et obtenir le dessin de son arbre de sortie, sa nuance, sa dureté, son traitement et toute limitation de perçage/taraudage axial.
2. Fixer la classe et la référence produit de la vis, le type de tête basse et son standard ; ISO 898-1 signale que certaines têtes basses ou fraisées peuvent avoir une capacité réduite en traction/torsion.
3. Vérifier le groupe de tolérance d'engagement long, le type de taraud, la longueur de chanfrein, la profondeur pleine-forme et les calibres GO/NO-GO.
4. Exécuter le calcul d'arrachement intérieur/extérieur complet, y compris rigidité de la zone taraudée et distribution des filets, avec le matériau réel selon le cadre ISO 16224:2026.
5. Définir la charge axiale de service, les chocs, la fatigue et la précharge à conserver ; réaliser l'essai couple–tension et un essai d'arrachement sur échantillon.
6. Vérifier le matage sous tête, la portée capuchon/moyeu, le desserrage, la fatigue et l'accès réel à l'outil. L'écran dimensionnel et de face d'appui ISO 7380-1:2022 est séparé dans `docs/mechanical/compact-v2-mecanum-iso7380-m6-head-screen-v1.md` ; il ne sélectionne pas une vis et confirme la chargeabilité réduite des têtes bouton.

**Décision actuelle : M6 NON VALIDÉ.** L'étude confirme un enjeu calculable, mais ni le matériau de l'arbre, ni la classe de vis, ni le couple, ni la capacité d'arrachement ne sont approuvés. `ROB-02` reste `BLOCKED`.

## 10. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_m6_tap_runout_variant_v3.py
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_m6_thread_strip_preload_v1.py
python3 -m pytest -q tests/test_mecanum_m6_thread_strip_preload_v1.py
```

Artefacts :
- Générateur V3 : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_m6_tap_runout_variant_v3.py`
- Scène V3 : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend`
- Rapport géométrique V3 : `simulation/results/compact_v2_mecanum_m6_tap_runout_variant_v3.json`
- Calcul : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_m6_thread_strip_preload_v1.py`
- Résultats : `simulation/results/compact_v2_mecanum_m6_thread_strip_preload_v1.json`
- Tableau précharge : `simulation/results/compact_v2_mecanum_m6_thread_strip_preload_v1.csv`
- Balayage engagement : `simulation/results/compact_v2_mecanum_m6_thread_engagement_sweep_v1.csv`
- Tests : `tests/test_mecanum_m6_thread_strip_preload_v1.py`

## Références de normes consultées

- ISO 965-2:2024 — limites de dimensions 6H/6g ; le tableau de longueur normale d'engagement pour M6 × 1 couvre 3 à 9 mm.
- ISO 898-1:2013 — propriétés mécaniques et charges de preuve ; l'édition reste confirmée après revue en 2025. La norme avertit que certaines vis à tête basse/fraisée ont une chargeabilité réduite en traction/torsion du fait de la section de tête.
- ISO 16224:2026 — méthode actuelle pour les assemblages vis/écrou, incluant les modes de rupture par arrachement des filets et l'application aux pièces taraudées non standard ; ce calcul complet n'est pas encore réalisé.
- ISO 9809-1:2019, Annexe G — référence de l'équation d'aire de cisaillement de filet parallèle utilisée dans l'écran préliminaire.
- ISO 16047 — méthode d'essai couple–force de serrage à appliquer lorsque la vis, le revêtement et le lubrifiant auront été sélectionnés.
