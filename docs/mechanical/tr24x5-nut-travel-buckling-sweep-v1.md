<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Course des écrous et sensibilité au flambage sur toute la course

**Statut : extraction CAO + criblage Euler paramétrique. Ce document ne valide pas la vis, les écrous, les roulements ou le système de levage.**

## 1. Objectif

La précédente comparaison d'architectures de roulements signalait que la longueur libre de vis utilisée auparavant (300 mm) ne représentait pas nécessairement la position réelle de l'écrou pendant toute la course. Cette étude extrait les positions des blocs d'écrou depuis la scène Blender animée, puis les confronte à la géométrie plus récente de vis et de supports de roulement.

L'analyse est volontairement séparée en trois éléments :
1. la course des deux blocs d'écrou, issue de l'animation de la cassette ;
2. la géométrie de la vis et de ses paliers, issue du modèle plus récent de détails d'arbres ;
3. un calcul Euler idéal de sensibilité, qui ne détermine pas les conditions réelles aux extrémités.

## 2. Sources géométriques interrogées

### 2.1 Cassette animée — source du mouvement uniquement

Fichier :
`cad/assemblies/vehicle-robot/tr24x5_capture_lift_cassette_v1/tr24x5_capture_lift_cassette_v1.blend`

Blender 5.2.6 LTS a été lancé en mode arrière-plan. Le script d'extraction a échantillonné les images 1 à 36, de la position rétractée à la position de levage complet.

| Élément | Valeur extraite |
|---|---:|
| Course horizontale de la cale | 284,615 mm |
| Avance nominale de la vis | 5 mm/tr |
| Rotation théorique totale | 56,923 tours |
| Bloc d'écrou 1 : centre rétracté | Y = −180,307 mm |
| Bloc d'écrou 2 : centre rétracté | Y = −104,307 mm |
| Bloc d'écrou 1 : centre en haut | Y = +104,307 mm |
| Bloc d'écrou 2 : centre en haut | Y = +180,307 mm |
| Espacement des centres des deux blocs | 76,000 mm |
| Dimensions d'un bloc d'écrou représenté | 42 × 34 × 24 mm |

Les deux blocs avancent ensemble de 284,615 mm. Leur enveloppe extrême en Y est de −197,307 à +197,307 mm sur l'ensemble de la course.

### 2.2 Géométrie de vis et supports — modèle plus récent

Fichier :
`cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.blend`

La scène et ses métadonnées indiquent, par axe de vis :

| Élément | Valeur de conception |
|---|---:|
| Longueur de noyau représentée | 620 mm |
| Limites géométriques du noyau Y | −349 à +271 mm |
| Diamètre de noyau supposé | 18,5 mm |
| Longueur filetée indiquée | 460 mm |
| Limites filetées indiquées | −235 à +225 mm |
| Centres des deux SKF 7204 BEGAP | −326 et −312 mm |
| Centre du NU 204 ECP distal | +240 mm |
| Centre géométrique de la paire fixe | −319 mm |

Les blocs d'écrou restent entièrement dans la plage filetée indiquée pendant les 36 images échantillonnées. La marge minimale géométrique d'enveloppe est d'environ **37,69 mm** côté entrée et **27,69 mm** côté sortie. Ce contrôle ne donne pas la longueur d'engagement réelle des filets : la longueur filetée effective dans chaque écrou et la géométrie des écrous restent à définir.

Au point haut, le bloc le plus éloigné a son centre à Y = +180,307 mm et sa face extérieure à Y = +197,307 mm. La distance entre cette face et le centre de la paire fixe est de **516,307 mm**. Les deux rangées du couple fixe étant espacées de 14 mm, la distance à partir de chaque centre de roulement est :
- depuis le centre à Y = −326 mm : **523,307 mm** ;
- depuis le centre à Y = −312 mm : **509,307 mm**.

Le calcul de sensibilité retient la portée la plus longue de 523,307 mm comme cas conservateur géométrique. La position réelle du centre de réaction axiale dans la paire doit être confirmée à partir de l'arrangement exact, de la précharge et des données fabricant.

Le centre du NU distal à Y = +240 mm se trouve environ 42,69 mm au-delà de la face extérieure du bloc d'écrou le plus éloigné au point haut. Il ne réduit donc pas la longueur de vis située entre la paire fixe et l'écrou chargé dans ce scénario. Ce constat est géométrique ; le chemin de charge et la flexibilité du NU ne sont pas modélisés ici.

## 3. Incompatibilité entre l'ancienne et la nouvelle enveloppe CAO

La scène animée historique représente une enveloppe lisse de vis de 520 mm, de Y = −260 à +260 mm, et deux blocs de paliers génériques centrés à Y = −240 et +240 mm.

Le modèle de détails de roulements plus récent représente une vis de 620 mm, avec une paire fixe aux positions Y = −326/−312 mm et un support NU distal à Y = +240 mm. Les centres de la paire fixe sont hors de l'ancienne enveloppe de vis de 520 mm. Les deux scènes ne constituent donc pas un assemblage CAO cohérent dans leur état actuel.

**Décision de traçabilité :** l'ancienne scène animée est utilisée ici uniquement pour extraire la trajectoire des écrous et de la cale ; la géométrie 620 mm et les supports sont lus dans la scène de détails d'arbres plus récente. Il faut encore réunir ces éléments dans une seule scène versionnée avant de considérer le packaging comme cohérent. Aucun fichier BLEND historique n'a été écrasé.

## 4. Sensibilité au flambage Euler

### 4.1 Hypothèses reprises

| Paramètre | Valeur |
|---|---:|
| Module d'Young acier | 210 000 MPa |
| Diamètre de noyau supposé | 18,5 mm |
| Moment quadratique circulaire | π d⁴ / 64 |
| Poussée axiale provisoire par vis | 1 403,865 N |
| Portée géométrique conservatrice au point haut | 523,307 mm |

La charge axiale vient du dimensionnement de cale actuel. Elle n'est ni mesurée, ni qualifiée par un essai. Le diamètre de noyau et le module d'Young sont également des hypothèses.

La charge critique idéale est évaluée par :

**Pcr = π² E I / (K L)²**

avec `L = 523,307 mm` et trois coefficients de longueur effective `K` : 0,7 ; 1,0 ; 2,0. Ces valeurs représentent des sensibilités de conditions aux extrémités, et non une détermination des conditions réelles du mécanisme.

### 4.2 Résultats à la course maximale

| Sensibilité idéale | K | Charge critique Euler | Pcr / poussée provisoire |
|---|---:|---:|---:|
| Encastré–articulé idéalisé | 0,7 | 88,81 kN | 63,26 |
| Articulé–articulé idéalisé | 1,0 | 43,52 kN | 31,00 |
| Encastré–libre, borne très défavorable | 2,0 | 10,88 kN | 7,75 |

À titre de repère, l'ancienne étude avait employé 300 mm et `K = 1`, donnant 132,4 kN. Cette longueur sous-estime la portée de la configuration haute extraite de la CAO ; les résultats de cette note sont donc recalculés avec la géométrie mobile.

La valeur `Pcr / charge` n'est pas un coefficient de sécurité de conception : Euler ne prend pas en compte les imperfections initiales, les défauts de rectitude, les excentricités, l'effort de flexion du renvoi conique, les concentrations de contraintes, les jeux, le désalignement, la souplesse des carters, la raideur réelle de l'écrou, ni les contraintes locales des filets.

## 5. Résultats sur toute la course

L'analyse contient 36 lignes, une par image de l'animation. Le plus grand écart entre la paire fixe et la face de l'écrou extérieur se produit à l'image 36, en levage complet. Le déplacement de l'écrou est monotone dans cette séquence prescrite ; ce n'est pas un essai dynamique de vis/écrou.

Le script conserve pour chaque image : positions des blocs, espacement, marges à la longueur filetée, portée géométrique jusqu'à l'écrou et charges critiques Euler pour les trois sensibilités de `K`.

## 6. Limites et vérifications encore nécessaires

- Les blocs d'écrou sont des volumes d'enveloppe ; ils ne définissent ni la longueur réellement engagée, ni le nombre de filets en prise, ni la répartition des efforts entre les deux blocs.
- Le calcul prend le centre des roulements comme stations de support. Il ne calcule pas la position de la résultante de réaction axiale dans la paire 7204 ni ses contacts internes.
- Les coefficients `K` sont des cas idéalisés. Le montage réel, l'encastrement, les jeux, la flexibilité des roulements et carters doivent être modélisés ou mesurés.
- La charge utilisée reste l'hypothèse de 1,404 kN par vis.
- Le modèle n'inclut pas la flexion issue des engrenages coniques dans le calcul de flambage, le couplage flexion-compression, le défaut de rectitude, la fatigue, la vitesse critique ou les vibrations.
- Le modèle de vis/écrous demeure une représentation cinématique de packaging. Les filets ne sont pas maillés en contact et aucun essai de compression/flambage n'a été réalisé.
- Aucun calcul par éléments finis, aucune vérification de résistance de filet, aucun dimensionnement de fabricant, aucune validation de fabrication et aucun essai de levage ne sont produits.

**Conclusion :** la course des écrous est géométriquement cohérente avec la longueur filetée indiquée dans les deux modèles séparés. En revanche, la longueur de vis de 520 mm dans l'animation n'est pas cohérente avec les nouvelles positions de roulements ; la géométrie intégrée doit être révisée. La sensibilité Euler à pleine course donne une borne K = 2 d'environ 10,88 kN, mais ne suffit pas pour déclarer la vis sûre ou choisir un support.

## 7. Fichiers reproductibles

- Extraction Blender : `simulation/experiments/mechanical-design/extract_tr24x5_nut_travel_geometry_v1.py`
- Balayage Euler : `simulation/experiments/mechanical-design/sweep_tr24x5_nut_travel_buckling_v1.py`
- Géométrie extraite de la cassette : `simulation/results/tr24x5_nut_travel_buckling_v1/cassette_scene_geometry.json`
- Géométrie extraite de la vis/paliers : `simulation/results/tr24x5_nut_travel_buckling_v1/bearing_detail_scene_geometry.json`
- Résultats : `simulation/results/tr24x5_nut_travel_buckling_v1/tr24x5_nut_travel_buckling_v1.json`
- Balayage image par image : `simulation/results/tr24x5_nut_travel_buckling_v1/nut_travel_buckling_frame_sweep.csv`
- Schéma axial SVG : `simulation/results/tr24x5_nut_travel_buckling_v1/nut_travel_bearing_layout.svg`
- Tests : `tests/test_tr24x5_nut_travel_buckling_v1.py`

## 8. Références internes

- `docs/mechanical/tr24x5-shaft-bearing-detail-v1.md`
- `docs/mechanical/tr24x5_capture_lift_cassette_integration_v1.md`
- `docs/mechanical/tr24x5-screw-support-architecture-comparison-v1.md`
- `docs/mechanical/motor-gearbox-sizing-v1.md`
