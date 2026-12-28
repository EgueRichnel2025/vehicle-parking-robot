# Compact V2 — audit géométrique du chemin d’efforts Mecanum V4

**Statut :** surfaces d’appui nominales mesurées dans la scène V4. Aucun calcul de résistance ni aucune qualification du joint.

## Objectif

Après la sensibilité torsionnelle du groupe de neuf fixations, cet audit vérifie quelles surfaces de l’empilement V4 sont effectivement coplanaires et présentent une intersection projetée positive :

1. tête de vis ↔ fond du lamage de la flasque ;
2. flasque ↔ monobloc araignée ;
3. monobloc ↔ capot ;
4. écrou captif ↔ fond du siège hexagonal du capot.

Les calculs sont effectués sur les maillages sauvegardés dans la scène V4 et couvrent les 16 interfaces et les 144 sites.

## Méthode

Sur chaque paire de faces nominalement coplanaires, les polygones de la surface sont tessellés en triangles dans le plan local XZ, puis leurs intersections convexes sont calculées. L’aire commune est ainsi mesurée en excluant les zones où l’une des pièces n’a plus de face plane, notamment les perçages et poches.

Le calcul conserve également :
- l’écart entre plans d’appui ;
- les aires planes individuelles ;
- l’aire projetée commune ;
- le taux de couverture de la plus petite face plane ;
- le nombre de triangles et de paires candidates.

## Résultats V4 mesurés

| Interface | Aire commune moyenne | Étendue |
|---|---:|---:|
| Flasque ↔ monobloc | **1 763,64 mm²** par interface | 1 763,63–1 763,64 mm² |
| Monobloc ↔ capot | **611,51 mm²** par interface | 610,33–612,69 mm² |
| Tête de vis ↔ fond de lamage | **42,16 mm²** par vis | 42,1552–42,1552 mm² |
| Écrou captif ↔ siège du capot | **16,30 mm²** par écrou | 16,2971–16,2971 mm² |

La couverture de la plus petite face plane correspondante est également rapportée :
- flasque–monobloc : **95,62 %** en moyenne ;
- monobloc–capot : **85,15 %** en moyenne ;
- siège de tête : **97,75 %** en moyenne ;
- siège d’écrou : **83,87 %** en moyenne.

Les deux sièges individuels sont interrompus par les passages traversants : l’alésage Ø3,2 mm retire une partie de la face d’appui autour de la tige ou du taraudage proxy. Les aires de 42,16 et 16,30 mm² sont donc les intersections réellement mesurées dans les maillages, pas les aires nominales pleines d’un disque ou d’un hexagone.

Pour l’écrou, le passage Ø3,2 mm laisse une couronne non soutenue entre le diamètre du trou et le diamètre de perçage taraudé proxy Ø2,5 mm. Le modèle mesure environ 3,13 mm² de face inférieure de l’écrou sans support coplanaire du capot. Cette géométrie mérite un contrôle de pression d’appui et de déformation locale lorsque la précharge et les matériaux seront connus.

Écart maximal entre plans d’appui : **0,00000085 mm** dans la scène nominale. Cette précision est une mesure numérique de coïncidence dans le modèle, pas une tolérance de fabrication.

## Interprétation du chemin géométrique

La séquence nominale est :

`Tête M3 → flasque → monobloc → capot → siège de l’écrou captif → filets M3`

Les quatre interfaces d’appui sont mesurées séparément dans le rapport JSON. Il s’agit d’aires géométriques projetées, pas d’aires de contact sous charge. Les déformations, défauts de planéité, rugosité, précharge et rigidités locales ne sont pas modélisés.

## Jeux et séquence de mise en appui

La géométrie nominale conserve plusieurs jeux intentionnels :

| Interface | Jeu nominal | Conséquence géométrique |
|---|---:|---|
| Tige Ø3,0 / passage Ø3,2 | 0,10 mm radial | La tige ne porte pas initialement sur la paroi ; le contact latéral exige un déplacement relatif. |
| Tête Ø8,0 / lamage Ø8,4 | 0,20 mm radial | Le lamage ne centre pas la tête par contact radial initial. |
| Écrou AF5,30 / poche AF5,40 | 0,05 mm par face | L’anti-rotation est capturée, mais les flancs ne sont pas en appui à angle nul. |
| Écrou / profondeur totale de poche | 0,10 mm axial | Il existe un jeu axial nominal avant fermeture par serrage. |

Le jeu hexagonal donne une rotation libre avant première prise d’appui sur les parois de la poche. Le jeu de passage laisse aussi une course avant que la tige ne porte en matage sur les trous. Ces deux mécanismes ne doivent pas être assimilés à un verrouillage sans jeu.

## Ce que l’audit ne prouve pas

- La pression réelle ou la répartition des efforts sur les surfaces.
- La capacité de friction de l’interface flasque–monobloc ou monobloc–capot.
- La précharge, le couple de serrage, la perte de précharge ou le risque de desserrage.
- La capacité de matage des vis dans les trous après prise de jeu.
- La résistance au cisaillement, à la traction, au décollement, au matage ou à l’arrachement des filets.
- La rigidité, la flexion locale, la fatigue ou la tenue vibratoire.
- La répartition effective du couple entre les deux faces de la roue.

Le modèle de filet M3×0,5 reste un proxy de diamètre de perçage et de noyau : les flancs hélicoïdaux ne sont pas modélisés.

## Décision de conception

L’architecture présente bien une chaîne géométrique continue de surfaces d’appui nominales. En revanche, le transfert du couple dépend encore d’un mécanisme non qualifié : friction générée par la précharge et/ou prise de contact après consommation des jeux. Aucun pion, ergot ou autre clé de cisaillement dédiée n’est défini entre la flasque et le monobloc.

Il n’est donc pas justifié de convertir les efforts du précédent calcul de groupe de vis en vérification de résistance. La prochaine étape structurelle doit définir le mécanisme de transfert latéral choisi, puis établir la précharge, le coefficient de frottement et les cas de charge vérifiés avant de dimensionner les appuis et les filets.

## Artefacts

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.json`
- Tests : `tests/test_mecanum_captive_nut_contact_load_path_geometry_v1.py`
- Scène source : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend`

Depuis la racine du dépôt :

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.py
python3 -m pytest -q tests/test_mecanum_captive_nut_contact_load_path_geometry_v1.py
```

Toutes les autorisations structurelles et de fabrication restent explicitement fausses.
