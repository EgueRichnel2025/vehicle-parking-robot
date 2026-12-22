# Bras avant V5 — écran de packaging des guidages verticaux à grand entraxe V1

## Objet

Cette étude compare le positionnement de deux guidages verticaux autour du chariot de levage V5. Elle répond à une question de packaging : peut-on sortir les guidages de la paire actuelle Ø8 mm / entraxe30 mm et les répartir dans une direction offrant plus d'écartement ?

Le script ouvre la scène `.blend` V5, ajoute temporairement deux enveloppes de rail rectangulaires de20×20mm, puis les contrôle par rapport aux composants fixes et aux éléments mobiles. Les enveloppes temporaires sont supprimées à la fin ; aucune scène CAO source n'est sauvegardée ou modifiée.

**Ce n'est pas un dimensionnement de rail.** Les boîtes20×20mm sont des gabarits arbitraires. Elles ne représentent ni un profil de rail industriel, ni un patin, ni une bride, ni un assemblage de fixation.

## Géométrie nominale de départ

Les coordonnées sont extraites de la scène V5 :

- axe du chariot : X≈−1099mm, Y≈−120 à −128mm ;
- deux guides actuels : entraxe30mm selon X, diamètre proxy8mm ;
- course verticale actuelle : Z56 à140mm, soit84mm de portée géométrique des guides ;
- longeron proxy03 : X[−1640;−1080], Y[−148;−108], Z[12;54]mm ;
- traverse proxy06 : X[−1110;−1050], Y[−185;185], Z[12;48]mm ;
- enveloppe nominale de la plateforme dans le plan : X[−1670;−1050], Y[−192;192]mm.

Le longeron et la traverse sont des blocs pleins `vtkCubeSource` du modèle source. Leur section réelle, épaisseur, matériau et capacité ne sont pas connus. Le dessus de la traverse est6mm plus bas que le dessus du longeron.

## Méthode de comparaison

Deux orientations sont testées :

- **X longitudinal** : les rails sont espacés dans la longueur du véhicule, à Y=−128mm ;
- **Y transversal** : les rails sont espacés dans la largeur du véhicule, autour de Y=−120mm.

Les entraxes testés sont30,50,75,100,120,130,150,184,200 et245mm. Chaque enveloppe de rail mesure20×20mm et occupe Z56..140mm.

Le balayage rejoue les sept familles de poses du validateur V5 : levage, lacet, coulissement de rangement, extension télescopique, alignement vertical de l'embout, déploiement de l'embout et descente de l'embout. Il contient **412 états discrets**. Les intersections sont recherchées par recouvrement AABB, candidats BVH puis SAT triangle-triangle.

Les intersections mesurent le recouvrement géométrique des maillages aux états échantillonnés ; le balayage ne prouve pas l'absence de collision continue entre deux échantillons.

## Résultats principaux

| Orientation | Entraxe | Intersections fixes | Intersections mobiles / 412 états | Enveloppe XY | Projection sur traverse |
|---|---:|---:|---:|---|---:|
| X | 30mm | 0 | 5 782 | incluse | bloqué par le pivot mobile |
| X | 100mm | 0 | 70 895 | hors enveloppe X | bloqué par le pivot mobile |
| Y | 100mm | 0 | 0 | incluse | 100% / 100% |
| Y | 120mm | 0 | 0 | incluse, marge latérale extérieure2mm | 75% / 100% |
| Y | 130mm | 0 | 0 | dépassement Y de3mm | 50% / 100% |
| Y | 245mm | 0 | 0 | hors enveloppe Y | 0% / 100% |

### Orientation X

Tous les entraxes testés dans la direction X sont rejetés par cet écran de packaging. Les exemples de pénétration concernent le porte-pivot mobile `Front_Compact_v2_deployed_34` et, selon l'entraxe, le profil de base télescopique. À245mm, une collision supplémentaire apparaît avec le capot fixe04. Il faudrait déplacer/reconcevoir le pivot et le bras avant de pouvoir réexaminer une implantation longitudinale.

### Orientation Y

L'orientation transversale est la seule famille testée qui reste sans intersection avec le bras mobile sur toute la séquence échantillonnée jusqu'à120mm d'entraxe.

Le comparateur **Y100** est conservé pour la prochaine itération de packaging : centre de paire Y=−120mm, centres des rails àY=−170 et−70mm. Les deux empreintes20×20mm sont entièrement dans la projection XY de la traverse proxy06 et restent dans l'enveloppe nominale de la plateforme. Aucun de ces recouvrements ne démontre un appui porteur : les pieds des rails commencent àZ56mm, tandis que le dessus de la traverse proxy est àZ48mm, soit **8mm d'écart vertical**. Le longeron proxy monte àZ54mm, mais les empreintes Y100 n'en recouvrent pas la projection.

Le scénario **Y120** reste géométriquement sans collision, mais la voie extérieure n'a que2mm de marge au bord de l'enveloppe nominale et seulement75% de son empreinte projetée sur la traverse. Il ne constitue pas une amélioration gratuite par rapport àY100 : il gagne20mm d'entraxe, mais réduit fortement la marge de packaging et le recouvrement de sa zone d'appui potentielle.

À partir de130mm, la voie extérieure sort de l'enveloppe nominale. Les rails150..245mm restent sans collision dans les maillages examinés, mais sont hors gabarit : ce n'est pas un résultat de compatibilité véhicule.

## Sensibilité de réaction — pas un dimensionnement

Le rapport historique utilise un moment de sensibilité de3,680kN·m dérivé d'une masse véhicule hypothétique de1 600kg. La masse et le moment ne sont pas vérifiés. En appliquant uniquement le couple idéal `R=M/s` :

| Entraxe | Réaction idéale par rail |
|---:|---:|
| 30mm | 122,7kN |
| 100mm | 36,8kN |
| 120mm | 30,7kN |
| 150mm | 24,5kN |
| 245,3mm | 15,0kN |

Cette relation ignore le cisaillement direct, la flexibilité du châssis et des plaques, la précharge, la distribution réelle du contact, les défauts d'alignement, les charges dynamiques et la répartition asymétrique. Le seuil15kN est un point de sensibilité antérieur, **pas** une capacité admissible de fournisseur ni un objectif de dimensionnement approuvé.

Le comparateur Y100 implique36,8kN par ligne de guidage sous cette hypothèse historique. Aucun rail/patin n'a été sélectionné et aucune capacité statique ou moment admissible n'est vérifiée. La conclusion géométrique ne rend donc pas le guidage mécaniquement acceptable.

## Décision de cette étape

- **Orientation à abandonner dans la configuration actuelle : X longitudinal**, car les rails entrent en collision avec le porte-pivot mobile sur les séquences testées.
- **Comparateur de packaging à approfondir : Y transversal, entraxe100mm, centré sur Y=−120mm.** Il est sans collision dans les412 états et entièrement contenu dans l'enveloppe XY nominale, avec une projection de100% sur la traverse proxy.
- **Pas de choix de conception :** le Y100 est uniquement la meilleure base de la prochaine étude de packaging parmi les variantes testées. Aucun sous-châssis, yoke, rail, patin, verrou, vis, boulon ou joint n'est dimensionné.

Le prochain détail à étudier est un berceau/yoke mobile transversal et un sous-châssis fixe qui comblent la transition verticale de8mm jusqu'à la traverse. Cette étape devra être réalisée uniquement comme variante conceptuelle, car la traverse est un bloc CAO et non une section physique mesurée.

## Fichiers et reproduction

- Script Blender : `simulation/experiments/mechanical-design/screen_front_arm_v5_wide_guide_packaging_v1.py`
- Rapport JSON : `cad/reports/robot/front_arm_v5_wide_guide_packaging_screen_v1.json`
- Tests : `tests/test_front_arm_v5_wide_guide_packaging_v1.py`
- Schéma de principe : `assets/diagrams/mechanical/front-arm-v5-wide-guide-layout-screen-v1.svg`

Depuis la racine du dépôt :

```bash
blender -b --python simulation/experiments/mechanical-design/screen_front_arm_v5_wide_guide_packaging_v1.py
python -m pytest -q tests/test_front_arm_v5_wide_guide_packaging_v1.py
```

## Limites et autorisations

Les dimensions20×20mm sont des enveloppes arbitraires, non des rails fournisseurs. La traverse, le longeron et les autres pièces véhicule sont des maillages de concept. Aucun sous-châssis, transition de hauteur, groupe de vis, contact, effort local, résistance, rigidité, fatigue, flambement, tolérance, usure ou sécurité n'est calculé. Aucune autorisation de FEA, fabrication, mouvement sous charge ou levage d'un véhicule n'est donnée.
