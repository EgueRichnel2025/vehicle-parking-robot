<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Comparaison des architectures de réduction par engrenages coniques

**Statut : choix d'une architecture de CAO de présérie uniquement. Les engrenages ne sont pas cotés pour fabrication et aucun classement ISO 10300 / AGMA n'est réalisé.**

## 1. Objectif

La comparaison moteur précédente a établi une cible cinématique proche de 2,342:1 entre le moteur et les deux vis TR24×5. La V2 CAO possède trois couples d'engrenages coniques droits : un couple central d'entrée moteur vers l'arbre transversal, puis deux couples de sortie vers les vis. Les six enveloppes V2 étaient des cylindres coniques simplifiés à rapport 1:1.

Cette étude compare deux implantations possibles de la réduction 20/47, à rapport 2,35:1 :

1. **Réduction centrale :** un seul couple 20/47 entre le moteur et l'arbre transversal ; les deux sorties latérales restent 20/20.
2. **Deux réductions latérales :** deux couples identiques 20/47, un par vis, et le couple central reste 20/20.

Les deux topologies ont le même rapport global et le même couple moteur théorique pour un rendement de chemin fixé. Elles ne répartissent toutefois pas les efforts de denture de la même manière et n'occupent pas les mêmes volumes.

## 2. Rapport de dents proposé

La cible théorique est `i = 2,342359`. Le couple entier 20/47 donne :

- rapport réel : **47/20 = 2,35** ;
- erreur par rapport à la cible : **+0,326 %** ;
- vitesse moteur correspondant au profil des vis actuel : **1 504,893 tr/min au pic** ;
- avec une limite de 1 500 tr/min exactement, la durée de montée passe d'environ 8,000 à **8,026 s**.

L'écart de vitesse est faible, mais le rapport ne doit pas être inscrit comme « 2,342:1 » dans la nomenclature : la denture entière proposée est bien 47/20 = 2,35:1.

## 3. Géométrie conique de premier passage

Deux modules sont comparés, avec une largeur de face fixée à 8 mm pour cette itération :

| Paramètre | Module 1,5 | Module 2,0 |
|---|---:|---:|
| Pignon | 20 dents | 20 dents |
| Grande roue | 47 dents | 47 dents |
| Diamètre primitif pignon | 30,0 mm | 40,0 mm |
| Diamètre primitif roue | 70,5 mm | 94,0 mm |
| Angle de cône pignon | 23,05° | 23,05° |
| Angle de cône roue | 66,95° | 66,95° |
| Distance conique | 38,28 mm | 51,04 mm |
| Largeur de face choisie | 8 mm | 8 mm |
| Limite indicative `R/3` | 12,76 mm | 17,01 mm |
| Diamètre extérieur approximatif de la grande roue | **71,67 mm** | **95,57 mm** |

Le diamètre extérieur utilise une approximation d'addendum projeté sur l'angle de cône. Il ne remplace pas le calcul exact d'une denture Gleason, Klingelnberg ou équivalente. Aucun profil de dent, pied de dent ou contact réel n'est généré dans cette étude.

## 4. Comparaison des chemins d'efforts

Hypothèse commune : rendement total motorisation → vis de 85 %, réparti en deux rendements de maillage égaux `η = √0,85 = 92,20 %`. Il s'agit d'une hypothèse de calcul, non d'une mesure de rendement de dentures.

### 4.1 Réduction centralisée

Le couple central unique 20/47 doit transmettre le couple cumulé des deux branches. Avec le cas analytique de 3,423 N·m par vis, le couple à la grande roue centrale atteint environ 7,42 N·m. Le criblage Lewis de la denture du pignon de 20 dents donne **215,9 MPa**.

### 4.2 Deux réductions latérales

Chaque couple 20/47 ne transmet que le couple d'une seule vis. Le couple au grand pignon de sortie reste 3,423 N·m dans le cas analytique. La denture du pignon de 20 dents donne **99,5 MPa** au criblage Lewis. Le couple central 20/20 voit le couple total de l'arbre transversal, mais son résultat Lewis correspondant est d'environ **46,6 MPa**.

Pour ce cas, l'architecture à deux réductions latérales divise approximativement par **2,17** la contrainte Lewis maximale de l'engrènement de réduction par rapport à la réduction centrale. Les valeurs ne sont pas des contraintes de calcul finales : les facteurs dynamiques, matériaux, traitements, répartition de charge et facteurs de contact restent absents.

## 5. Efforts de denture — architecture latérale, module 1,5

| Cas de charge | Couple par vis | Effort tangentiel à chaque réduction 20/47 | Lewis pignon 20 dents | Lewis roue 47 dents | Lewis couple central 20/20 |
|---|---:|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 inclus | 1,931 N·m | 54,77 N | 56,14 MPa | 45,21 MPa | 26,3 MPa environ |
| MuJoCo 720 kg, SF=2 inclus | 2,808 N·m | 79,67 N | 81,66 MPa | 65,77 MPa | 38,2 MPa environ |
| Analytique bras défavorable | 3,423 N·m | 97,10 N | 99,53 MPa | 80,16 MPa | 46,64 MPa |
| MuJoCo 720 kg + damping 0,02 | 5,491 N·m | 155,77 N | 159,66 MPa | 128,59 MPa | 74,9 MPa environ |

Les scénarios restent séparés. Les deux cas MuJoCo à 420 et 720 kg ont déjà le facteur de service 2 dans le couple total de sortie. Le cas analytique de 3,423 N·m par vis est le cas défavorable historique et ne reçoit pas un second facteur moteur dans cette comparaison. Le damping 0,02 est une sensibilité MJCF non calibrée ; il ne doit pas être considéré comme une perte physique mesurée.

## 6. Contrôle de packaging

### 6.1 Architecture à deux réductions latérales — module 1,5

La grande roue est placée sur chaque vis au plan `Y = −263 mm`. Le petit pignon est sur l'arbre transversal, à `X = −440 mm` et `X = 0 mm`. Les orientations restent symétriques, avec les pignons dirigés vers l'extérieur de l'arbre transversal.

| Contrôle | Résultat |
|---|---:|
| Diamètre extérieur approximatif de grande roue | 71,67 mm |
| Enveloppe radiale de carter retenue | 79,67 mm |
| Jeu radial nominal dans cette enveloppe | 4 mm par côté |
| Carter vers sommet de fondation actuelle | 4,16 mm |
| Pignon gauche vers logement NU204 transversal | 36,89 mm |
| Pignon droit vers logement NU204 transversal | 36,89 mm |
| Grande roue vis vers cartouche fixe 7204 | 23,00 mm |
| Portée requise de l'arbre transversal | **510,5 mm** |
| Portée actuelle de l'arbre transversal | 496,0 mm |
| Extension géométrique supplémentaire requise | **7,25 mm à chaque extrémité** |

Les jeux sont calculés par projections axiales et enveloppes radiales simples. Le plus faible est le jeu entre l'enveloppe de carter et le sommet de la fondation, autour de 4,16 mm. Ce chiffre est trop faible pour être interprété comme une marge de tolérances ou de déformation ; la prochaine scène CAO doit conserver un accès explicite pour les fixations et une analyse d'enveloppes plus fine.

### 6.2 Module 2,0 sur les sorties latérales

Le module 2,0 réduit le Lewis nominal analytique à environ 42,0 MPa. En contrepartie, le diamètre extérieur de la grande roue monte à 95,57 mm et l'enveloppe de carter à environ 103,57 mm. Cette enveloppe empiète d'environ **7,78 mm** sur le sommet de la fondation V2 ; il faudrait abaisser ou évider la fondation et allonger l'arbre transversal d'environ 19 mm de chaque côté. Cette variante est mécaniquement intéressante en flexion Lewis, mais elle n'est pas compatible avec le socle V2 sans modification structurelle.

### 6.3 Réduction centrale

En module 1,5, la réduction centrale tient dans les enveloppes axiales actuelles, mais le pignon central reprend le couple combiné des deux branches et donne environ 215,9 MPa Lewis dans le cas analytique. En module 2,0, la contrainte diminue, mais le pignon d'entrée empiète d'environ 7,36 mm sur le logement NU204 d'entrée et l'enveloppe de carter rencontre la fondation. Cette topologie n'est donc pas retenue pour la prochaine V3 CAO.

## 7. Candidat retenu pour la prochaine scène CAO

La prochaine scène V3 utilisera provisoirement :

- deux couples latéraux droits `20/47`, module 1,5, largeur de face 8 mm ;
- un couple central d'entrée `20/20`, module 2,5, conservé comme étage 1:1 ;
- une enveloppe de carter latéral d'environ 79,7 mm sur les directions radiales, à confirmer par modélisation détaillée ;
- un arbre transversal prolongé à environ 510,5 mm, avec 7,25 mm supplémentaires à chaque extrémité par rapport à l'enveloppe initiale ;
- une limite de vitesse moteur de 1 500 tr/min correspondant à une levée proche de 8,026 s pour ce rapport exact.

Ce choix est uniquement le meilleur compromis de packaging parmi les variantes de premier passage comparées. Il n'est pas une sélection de denture de production. Le module 2,0 sur les sorties latérales reste une alternative à reconsidérer si la fondation est redessinée avec des ouvertures ou un chemin de charge différent.

## 8. Limites et validations restantes

- Aucune denture involute/conique réelle n'est générée ; les futures pièces CAO doivent rester explicitement étiquetées comme enveloppes de pitch-cone.
- Aucun calcul ISO 10300, AGMA 2003, résistance à la racine, pression de contact, pitting, scuffing ou durée de vie n'est réalisé.
- Le facteur de forme Lewis est une comparaison de premier passage, sans facteurs dynamiques, d'application, de qualité, de fiabilité ou de répartition de charge.
- L'angle de pression de 20° et le rendement par maillage sont hypothétiques.
- Les réactions de paliers doivent être recalculées avec l'arbre transversal prolongé et la nouvelle distribution des efforts de denture.
- Le partage de charge interne des roulements, la précharge et la raideur des carters restent inconnus.
- Le support NU204 distal des vis reste sous-chargé dans l'étude V3 précédente.
- La fondation, les fixations, les carters, l'accès de montage et les protections de denture ne sont pas dimensionnés.
- Le moteur 500 W / 1 500 tr/min n'est pas validé ; le cas analytique défavorable demande environ 540 W dans la sensibilité précédente.
- Aucun prototype, essai physique, levage réel ou libération de fabrication n'est autorisé.

## 9. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_bevel_ratio_architectures_v1.py`
- Résultats JSON : `simulation/results/tr24x5_bevel_ratio_architectures_v1/tr24x5_bevel_ratio_architectures_v1.json`
- Tableau CSV : `simulation/results/tr24x5_bevel_ratio_architectures_v1/bevel_ratio_architecture_loads.csv`
- Tests : `tests/test_tr24x5_bevel_ratio_architectures_v1.py`

## 10. Références internes

- `docs/mechanical/tr24x5-bevel-gear-stage-screen-v1.md`
- `docs/mechanical/tr24x5-motor-reduction-ratio-sensitivity-v1.md`
- `docs/mechanical/tr24x5-dual-support-module-v2-integration.md`
- `docs/mechanical/tr24x5-bearing-load-screen-v3.md`

## Mise à jour — intégration de l'architecture dans la CAO V3

La scène `tr24x5_dual_support_module_v3` intègre les deux réductions latérales 20/47, module 1,5, et conserve l'entrée centrale 20/20. L'arbre transversal est prolongé à 516,5 mm et les deux cages de carter restent des enveloppes filaires. Les engrenages sont des cônes primitifs sans denture ; le GLB conserve uniquement les animations cinématiques de vis/cales de la V1. Voir `tr24x5-dual-support-module-v3-gear-integration.md` pour les dimensions, vérifications et limites de cette intégration.


## Erratum — correction des forces de denture après intégration V3

Un audit ultérieur a identifié que les forces des cas V1 étaient calculées avec le diamètre primitif extérieur pour Ft et avec la largeur de face par défaut de 6 mm pour les maillages 20/47, alors que la géométrie de denture V3 utilise 8 mm sur les sorties latérales et 10 mm sur l'entrée centrale 20/20. Les valeurs de force, de réaction, Lewis et de contraintes dérivées des cas V1 sont conservées pour la traçabilité, mais ne doivent plus servir seules au dimensionnement.

La correction V2 utilise le diamètre moyen au milieu de la face, dm = d − b·sin(δ), et Ft = 2T/dm, avec largeurs vérifiées contre les métadonnées V3. Voir `docs/mechanical/tr24x5-nu202-signed-bevel-loads-v2.md`, `simulation/experiments/mechanical-design/screen_tr24x5_bevel_ratio_architectures_v2.py` et `simulation/results/tr24x5_bevel_ratio_architectures_v2/`. Les cônes CAO restent sans denture et le calcul reste un écran, pas une notation ISO 10300/AGMA.
