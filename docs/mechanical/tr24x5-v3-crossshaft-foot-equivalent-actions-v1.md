# TR24x5 V3 — actions équivalentes partielles aux pieds de l'arbre transversal

## Objet

Réduire les réactions signées du modèle poutre V3 aux références géométriques des trois pieds de paliers de l'arbre transversal. Le pied central est commun aux deux roulements 7204 DB/O, situés à X = -250 et -236 mm, soit 14 mm d'écartement. Son centre géométrique est X = -243 mm.

## Méthode

Pour chaque plan source conservé séparément :

- résultante signée : `R = R(-250) + R(-236)` ;
- moment scalaire autour du centre du pied : `M = (-7 mm) R(-250) + (+7 mm) R(-236)`.

Les réactions du modèle poutre sont conservées avec leur signe. L'action physique sur le logement est égale et opposée à la réaction de support de la poutre. Le rapport ne change pas silencieusement les signes.

Les deux plans (`gear_plane_N`, `weight_plane_N`) ne sont pas identifiés comme des axes XYZ du repère mécanique. Ils restent donc deux contributions scalaires indépendantes. Les NU204 d'extrémité ont une réaction scalaire par plan, avec moment nul uniquement dans cette réduction ponctuelle à leur centre X.

## Résultats illustratifs

| Cas | Résultante centrale, plan engrenages | Moment au centre, plan engrenages | Résultante centrale, poids propre | Moment au centre, poids propre |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg / SF2 | -54,901 N | -1,5365 N·m | -4,400 N | -0,0481 N·m |
| MuJoCo 720 kg / SF2 | -79,865 N | -2,2351 N·m | -4,400 N | -0,0481 N·m |
| Bras analytique défavorable | -97,343 N | -2,7243 N·m | -4,400 N | -0,0481 N·m |
| MuJoCo amortissement 0,02 | -156,150 N | -4,3701 N·m | -4,400 N | -0,0481 N·m |

Ces valeurs sont des actions équivalentes partielles issues des scénarios du calcul source. Le cas amortissement 0,02 reste une sensibilité non calibrée. Aucun de ces cas n'est une charge de dimensionnement approuvée.

## Limites bloquantes

- Axes physiques XYZ des deux plans non résolus ; aucune conversion en vecteur force 3D.
- Les décalages entre ligne d'action au roulement, centre du pied et plan de contact avec la plaque ne sont pas inclus.
- Le partage de charge entre les deux 7204, les efforts axiaux et les contacts réels du logement ne sont pas modélisés.
- Aucune définition de boulon, soudure, précharge, frottement, matériau ou rigidité de liaison.
- Les réactions de poutre ne sont pas des efforts de fixation qualifiés.

## Conclusion / autorisations

Ce registre documente une résultante et un couple scalaires au pied commun, pas un torseur 6 composantes. Il ne permet ni de dimensionner les assemblages, ni de remplir les torseurs du registre d'interface, ni d'autoriser la FEA locale de la plaque. Les entrées restent bloquées tant que les axes, lignes d'action, contacts et cas de charge simultanés ne sont pas établis.
