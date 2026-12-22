# Intégration du verrou continu au mécanisme de levage TR24×5 — V1

Date : 20 décembre 2026.

Statut : **assemblage CAO animé et étude cinématique prescrite. Ce livrable n'est ni une simulation dynamique de contact, ni un dimensionnement mécanique, ni une qualification de sécurité.**

## 1. Objet de cette itération

Cette étape assemble dans une même scène Blender les fonctions jusque-là étudiées séparément :

- un bras/support de roue avec ses trois rouleaux de bande de roulement ;
- une cale de levage de 8° ;
- un entraînement représentatif par vis TR24×5 et deux blocs d'écrou ;
- un guide vertical ;
- un dispositif continu de retenue illustratif par crémaillère et cliquet rappelé par ressort ;
- un chariot porte-cliquet flottant ;
- un amortisseur hydraulique représenté séparément ;
- des butées mécaniques positives de fin de course ;
- un verrou manuel de service placé au repos, distinct de la retenue continue.

Le fichier représente **une cassette de levage / un bras de support**, pas l'ensemble des bras sous le véhicule et pas les deux robots complets.

## 2. Cinématique de la cale TR24×5

Les valeurs reprises de l'étude de levage existante sont :

| Paramètre | Valeur |
|---|---:|
| Angle de cale | 8° |
| Levée verticale nominale | 40 mm |
| Course horizontale théorique de cale | 284,615 mm |
| Pas/avance de vis représenté | 5 mm/tr |
| Rotation théorique sur la course | 56,923 tours |
| Rouleaux de bande de roulement dans cette cassette | 3 |
| Diamètre des rouleaux représentés | 30 mm |

La relation cinématique utilisée est :

`x = 40 / tan(8°) = 284,615 mm`

`N = 284,615 / 5 = 56,923 tours`

Le modèle montre un filet hélicoïdal visuel et deux blocs d'écrou qui accompagnent la cale. Il s'agit d'une enveloppe de packaging : longueur filetée, longueur utile, entraxes, roulements, accouplement, synchronisation des deux vis et montage des écrous ne sont pas dimensionnés dans cette scène.

## 3. Séquence de retenue et d'absorption

L'étude précédente sur l'amortisseur hydraulique a fourni neuf cas quasi-stationnaires. Le cas le plus énergétique conserve environ **169,0 J** d'énergie cinétique et une vitesse proche de **0,685 m/s** à l'arrivée en butée hydraulique. Le modèle d'amortisseur ne maintient pas la charge à l'arrêt.

Pour relier l'énergie à l'architecture de capture, la séquence reprend les hypothèses exploratoires suivantes :

- pas de crémaillère illustratif : 8 mm ;
- jeu latéral/flanc supplémentaire : 0,25 mm ;
- chute de capture représentée : 8,25 mm ;
- course d'absorbeur illustrée : 20 mm ;
- charge verticale de calcul de présélection : 7 063,2 N, non vérifiée ;
- un seul cliquet reprend toute la charge ; aucun partage égal entre côtés n'est crédité.

Le jeu de capture ajoute le travail du poids :

`E_capture = 168,998 J + 7 063,2 N × 0,00825 m ≈ 227,27 J`

La force moyenne idéale nécessaire sur 20 mm est d'environ **18,43 kN**. Les balayages de plateau constant donnent :

| Facteur exploratoire appliqué à l'effort moyen | Plateau idéal | Course d'arrêt calculée |
|---:|---:|---:|
| 1,00 | 18,43 kN | 20,00 mm |
| 1,25 | 23,03 kN | 14,23 mm |
| 1,50 | 27,64 kN | 11,04 mm |

Ces efforts sont issus d'un bilan énergétique à effort constant. Ils ne représentent pas le pic d'impact d'un mécanisme réel, ne sont pas des charges certifiées et ne doivent pas être utilisés directement pour choisir une dent, un axe, un amortisseur ou un châssis.

## 4. Phases de l'animation

| Image | Phase | Position de la charge représentée | Fonction illustrée |
|---:|---|---:|---|
| 1 | Rétracté | 0 mm | Cale retirée, chariot en position basse |
| 36 | Levage complet | 40 mm | Cale avancée de 284,615 mm |
| 60 | Prise du cliquet | 31,75 mm | Retenue après un recul vertical de 8,25 mm |
| 96 | Absorbeur en fin de course | 11,75 mm | 20 mm de déplacement relatif supplémentaire |
| 120 | Maintien statique | 11,75 mm | Butées positives illustrées en contact |

La séquence injecte volontairement un **défaut de retenue du coin / de l'entraînement**, qui autorise le recul de la cale avant la prise du cliquet. Ce n'est pas l'affirmation qu'une simple coupure électrique fait nécessairement reculer une vis trapézoïdale. Une hypothèse de non-rétro-entraînement peut s'appliquer dans certaines conditions, mais le frottement réel, la lubrification, l'usure et le rendement de la vis ne sont pas vérifiés ici.

Une fois le cliquet engagé, le chariot se déplace relativement au porte-cliquet pendant la course de l'absorbeur. Les butées positives sont séparées de la cartouche hydraulique : la cartouche représente la dissipation pendant le mouvement, alors que les butées représentent le chemin de maintien en fin de course. Ni l'une ni les autres ne sont dimensionnées dans cette maquette.

Le verrou manuel de service reste représenté en position de rangement. Il correspond à une fonction de maintenance/position haute et ne remplace pas le cliquet continu pendant toute la course.

## 5. Fichiers créés

Dossier de l'assemblage :

`cad/assemblies/vehicle-robot/tr24x5_capture_lift_cassette_v1/`

- Scène Blender éditable : `tr24x5_capture_lift_cassette_v1.blend`
- Vidéo H.264 : `tr24x5_capture_lift_cassette_v1.mp4`
- Export animé glTF/GLB : `tr24x5_capture_lift_cassette_v1.glb`
- Métadonnées : `tr24x5_capture_lift_cassette_v1.json`
- Cinq vues de phase : `states/retracted.png`, `states/full_lift.png`, `states/pawl_capture.png`, `states/absorber_bottomed.png`, `states/static_hold.png`

Le MP4 contient 120 images à 24 images/s, soit 5 secondes. Les 120 PNG de rendu intermédiaires sont supprimés après encodage ; seules les cinq vues de phase sont conservées.

Script de génération :

`cad/robot/builders/build_tr24x5_lift_safety_integration_v1.py`

Étude énergétique/cinématique source :

`simulation/experiments/mechanical-design/simulate_tr24x5_capture_integration_sequence_v1.py`

Résultats :

`simulation/results/tr24x5_capture_integration_sequence_v1/`

## 6. Limites de validité

- La charge de 7 063,2 N et la masse équivalente de 720 kg sont des hypothèses non vérifiées ; elles ne constituent pas une masse d'essieu OEM validée.
- Le pas de crémaillère de 8 mm et le jeu de 0,25 mm sont des paramètres de scénario, pas une géométrie de dent retenue.
- La simulation hydraulique d'entrée est quasi-stationnaire et incompressible avec paramètres illustratifs.
- La loi de plateau d'absorbeur est idéale ; pas de dynamique de pression, de valve, d'échauffement, de fuite, de friction des joints ni de courbe fabricant.
- L'animation Blender utilise des mouvements prescrits. Elle ne calcule pas les contacts, les impacts, les forces dans la dent, le cliquet, l'axe, les guides ou les butées.
- Aucune déformation structurelle n'est calculée. Pas de contraintes, fatigue, flambement, matage, arrachement, soudures, boulons, tolérances ni analyse par éléments finis.
- Le profil de dent et le profil du cliquet ne constituent pas un couple conjugué vérifié ; aucune validation de non-coincement ou de prise sous contamination n'est effectuée.
- Le dimensionnement de la traverse, des ancrages, du châssis de robot, des deux côtés synchronisés et du système complet n'est pas couvert.
- Aucun matériau, grade de visserie, traitement thermique, amortisseur commercial, coefficient de sécurité ou procédé de fabrication n'est sélectionné.

**Conclusion :** cette étape fournit une scène d'assemblage modifiable, un export GLB, une vidéo et cinq vues d'état qui relient le levage par cale à une séquence de retenue et d'absorption. Elle sert à expliquer l'architecture et à guider les prochaines vérifications ; elle ne démontre pas la capacité de soulever ou de retenir un véhicule réel. Aucun levage de véhicule n'est autorisé sur cette base.

## Mise à jour géométrique postérieure — course des écrous et supports de vis

Une extraction ultérieure de cette scène confirme une course des deux blocs d'écrou de 284,615 mm sur 36 images, mais montre aussi que les enveloppes de vis et de paliers dessinées ici sont historiques : la vis lisse mesure 520 mm et ses supports génériques sont à ±240 mm. Le modèle plus récent `tr24x5_shaft_bearing_detail_v1` décrit une vis de noyau 620 mm, une paire fixe 7204 à Y = −326/−312 mm et un NU 204 à Y = +240 mm. Les deux représentations ne sont donc pas intégrables telles quelles. La scène présente reste la source de mouvement des écrous ; la scène récente est la source de la géométrie d'appuis. Voir `tr24x5-nut-travel-buckling-sweep-v1.md` pour l'extraction et les limites du criblage Euler.
