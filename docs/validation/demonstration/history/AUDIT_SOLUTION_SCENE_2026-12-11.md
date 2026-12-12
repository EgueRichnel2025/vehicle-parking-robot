<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit de la séquence solution — 11 décembre 2026

> **Archive historique — 11 décembre 2026.** Les vidéos, captures et ressources citées dans cet audit ont été supprimées du dépôt à la suite du nettoyage demandé. Les chemins qui suivent servent à comprendre les constats techniques passés ; ils ne désignent plus des fichiers disponibles. Les modèles CAD et résultats numériques conservés doivent être consultés dans leurs emplacements actuels.


## Objet de l'audit

Vérifier si les scènes actuelles respectent la solution demandée :

1. La voiture arrive dans une place d'attente précise et s'y gare.
2. Le personnage descend et entre dans le supermarché.
3. Les deux plateformes robotisées arrivent et passent sous le véhicule.
4. La voiture devient transparente afin de voir les plateformes en action.
5. Le mécanisme déploie ses bras et soulève réellement le véhicule, sans créer de pneus supplémentaires.
6. Le robot transporte le véhicule jusqu'à la place éloignée et l'y dépose.

L'audit porte sur les scripts Python, les géométries GLTF du dossier CAD et les exports de la partie 2. **Aucune vidéo ni aucun modèle source n'a été modifié pendant cet audit.**

## Verdict exécutif

**La vidéo de transfert V2 n'est pas encore conforme à l'intention mécanique et narrative.** Le problème des pneus supplémentaires a une cause CAD identifiée, et le levage actuel est simulé en déplaçant la voiture seule. La transparence demandée n'est pas implémentée. Le personnage quitte la zone de dépôt, mais n'entre pas dans le supermarché.

La distance entre la zone de dépôt et la place cible, elle, est bien conservée dans les scripts : 35,75 m.

## Constatations détaillées

### 1. Le personnage n'entre pas dans le supermarché — écart confirmé

Dans `video/build_supermarket_stage1_dropoff_v2.py` :

- Zone de dépôt : `DROP = (36.0, -28.0, 180.0)`.
- Le personnage commence près de la voiture, vers `(37.12, -27.88)`.
- Son point d'arrivée est défini en dur à `end = (42.7, -24.7)`.
- La longueur de son déplacement est d'environ **6,42 m**.

Or l'entrée du supermarché est au centre du vestibule, autour de `(0, 3, 40.95)`. Le point d'arrivée du personnage se trouve à environ **78 m** de cette entrée. Il s'arrête donc près du bord de l'aire de dépôt ; il ne rejoint pas la façade, ne traverse pas le vestibule et n'entre pas dans le magasin.

La seconde scène ne contient pas de personnage : elle repart d'une voiture reconstruite à la même coordonnée. Il manque donc la continuité visible entre le client qui entre dans le supermarché et l'arrivée des robots.

**Correction attendue :** construire un véritable parcours piéton sécurisé jusqu'à l'entrée vitrée, montrer le personnage franchir la porte, puis seulement faire intervenir les plateformes.

### 2. L'effet de pneus supplémentaires vient du CAD déployé — cause identifiée

Comparaison de `cad/exports/robot/parking_robot_compact_v2_retracted.gltf` et `cad/exports/robot/parking_robot_compact_v2_deployed.gltf` :

- Configuration rétractée : **48 maillages**, aucun des deux grands maillages de roue supplémentaires.
- Configuration déployée : **54 maillages**, dont deux maillages additionnels, indices **52 et 53**.
- Chacun de ces deux maillages est sombre et cylindrique, avec une enveloppe d'environ **634,5 × 195 × 634,5 mm**.
- Leurs centres locaux se trouvent à environ `(0, -796.5, 317.2) mm` et `(0, +796.5, 317.2) mm`.

Ces dimensions sont presque celles des roues du véhicule CAD : les ensembles véhicule du dossier contiennent eux aussi des roues de diamètre 634,5 mm. Le fichier `wheel_lift_module_deployed_v1.gltf` contient également une géométrie de roue de mêmes dimensions.

Cela indique très fortement que les maillages 52/53 sont des **géométries de référence représentant les roues du véhicule dans l'assemblage de levage**, et non des roues qu'il faut ajouter une deuxième fois à une voiture déjà présente dans la scène.

Le rendu actuel fait précisément cette superposition :
- la voiture VTK créée par `M.create_car(...)` possède déjà quatre vraies roues ;
- chaque plateforme utilise ensuite le CAD déployé, qui apporte deux géométries circulaires supplémentaires ;
- deux plateformes déployées sont instanciées dans la scène, ce qui ajoute quatre formes de roue de référence près des vraies roues de la voiture.

**Cause la plus probable du « pneu supplémentaire » :** les maillages de roue 52/53 du CAD déployé sont affichés en plus des pneus de la voiture. Ce n'est pas une nouvelle roue qui sort du code d'animation de la voiture ; c'est une duplication entre deux assemblages 3D.

**Correction attendue :** lorsqu'on utilise une voiture séparée dans le parking, exclure/masquer les maillages de roue de référence 52/53 des plateformes déployées. Conserver les bras, appuis et pièces mécaniques. Ne pas supprimer ces géométries du fichier CAD source avant d'avoir vérifié les autres scènes qui les utilisent.

### 3. Le levage actuel déplace la voiture, pas le mécanisme — défaut mécanique confirmé

Dans `video/build_supermarket_stage2_robot_transfer_v1.py` et sa variante de gros plans :

- `lift_pose(t)` calcule une hauteur de levage jusqu'à **0,24 m**.
- Cette valeur est appliquée à `car.SetPosition(..., lift, ...)`.
- Les plateformes restent placées avec `R.set_robot_pose(..., y=0.012)`, donc leur hauteur verticale reste fixe.
- Aucun mouvement vertical correspondant des vis, bras, appuis ou surfaces porteuses n'est appliqué dans cette séquence.

Le résultat est que **la voiture monte comme un bloc alors que les plateformes restent au même niveau**. Cela ne montre pas comment le mécanisme pousse effectivement sous les roues.

**Correction attendue :** animer les organes de levage et les points de contact des deux plateformes. Les appuis doivent monter progressivement, toucher les roues/châssis, puis accompagner le véhicule. La voiture ne doit commencer à monter qu'après la prise de contact. Il faut rendre cohérente la hauteur des quatre points d'appui, pas seulement déplacer l'assemblage voiture.

### 4. Le déploiement est un étirement global, pas une articulation des bras — défaut confirmé

La fonction `set_robot_pose(..., width_scale=...)` applique `width_scale` à toute la coordonnée latérale du modèle CAD.

La fonction `robot_visibility_and_deployment(t)` fait passer cette échelle d'environ 0,20 à 1,00. Cette opération étire l'ensemble de la plateforme sur son axe latéral : elle n'anime pas chaque bras ou articulation indépendamment.

Comme les maillages de roues de référence se trouvent eux aussi aux extrémités latérales du CAD déployé, ils s'écartent avec le même facteur. Cela renforce l'impression qu'un autre pneu « pousse » hors de la plateforme.

**Correction attendue :** utiliser les pièces mobiles et liaisons articulées des maquettes de mécanisme déjà présentes dans `cad/robot/` plutôt que de mettre à l'échelle tout l'assemblage. Les bras doivent coulisser/pivoter, les appuis doivent se positionner et le châssis principal doit garder ses dimensions.

### 5. La voiture n'est pas transparente — fonctionnalité absente

La voiture est créée par `M.create_car(...)`, qui construit une coque, une cabine, des vitrages et quatre assemblages de roues. Dans les scripts de la partie 2, aucune transparence n'est appliquée aux acteurs de la voiture ; aucune logique `SetOpacity` ou équivalente n'apparaît dans les scripts examinés.

Le spectateur ne peut donc pas voir les mécanismes sous le châssis pendant le déploiement et le levage. Les vues basses rapprochées améliorent le cadrage, mais ne résolvent pas l'occlusion par la carrosserie.

**Correction attendue :** prévoir un mode « inspection » pendant l'action mécanique :
- coque et cabine semi-transparentes (environ 15 à 25 % d'opacité, à ajuster visuellement) ;
- pneus réels de la voiture conservés opaques pour identifier leur position ;
- plateformes, bras, vis et appuis conservés opaques ;
- géométries de roue de référence 52/53 masquées lorsqu'une voiture indépendante est déjà rendue.

La transparence doit être activée après l'arrivée et la sortie du client, puis retirée pour le transport et le stationnement final si nécessaire.

### 6. Les états rétracté et déployé se chevauchent brièvement — point secondaire

Dans `robot_visibility_and_deployment(t)` :

- le modèle rétracté reste visible jusqu'à `t < 14.5` ;
- le modèle déployé devient visible à partir de `t >= 14.0`.

Les deux versions sont donc visibles simultanément pendant **0,5 seconde**. Cela peut créer un bref double contour ou un doublon de pièces pendant la transition.

**Correction attendue :** prévoir un remplacement propre d'un état par l'autre, ou faire une vraie interpolation entre composants articulés, mais ne pas afficher deux assemblages complets superposés.

## Éléments qui sont corrects et à préserver

- La zone de dépôt est à `(36.0, -28.0)`.
- La place cible est à `(1.4, -19.0)`.
- Leur distance est de **35,75 m** ; la voiture n'est donc pas déposée juste à côté de sa place finale.
- Deux plateformes robotisées sont bien instanciées.
- Elles approchent par les extrémités avant et arrière et sont positionnées autour des deux lignes d'essieu.
- Le monde 3D du parking de supermarché est utilisé pour les scènes de la solution.
- La séquence de transport, l'entrée dans la place distante, la dépose et le retrait sont déjà scénarisés.

Ces éléments peuvent servir de base, mais pas les mécanismes de levage actuels tels quels.

## Plan de correction recommandé — sans modifier les fichiers pendant l'audit

1. **Corriger la fin de l'action client :** la voiture s'arrête ; la personne sort et rejoint réellement l'entrée du supermarché ; elle franchit la porte vitrée.
2. **Nettoyer le CAD rendu :** retirer du rendu de chaque plateforme les deux maillages de roue de référence (52/53) lorsqu'une voiture distincte est présente. Garder une copie de travail spécifique au rendu et préserver les originaux CAD.
3. **Créer le mode transparent :** coque/cabine translucides, vrais pneus visibles, robot opaque.
4. **Remplacer l'étirement global :** animer séparément le déploiement des bras et des appuis, en gardant le châssis de chaque plateforme à dimensions constantes.
5. **Refaire le levage :** les appuis montent et soulèvent réellement la voiture aux quatre roues ; le mouvement vertical des plateformes et du véhicule est synchronisé.
6. **Reprendre le transport et la dépose** seulement après validation visuelle du déploiement et du levage.

## Décision

**Ne pas considérer la V2 actuelle comme une démonstration validée du fonctionnement mécanique.** Elle est utile comme brouillon de continuité spatiale et de transport, mais elle ne prouve pas encore le déploiement ni le levage réels.

Aucune modification de vidéo, de CAD ou de scripts sources n'a été faite pendant cet audit. Les fichiers V17 (problème), stage 1 V2 et stage 2 V2 ont été préservés.


## Repository cleanup note — 11 December 2026

Superseded video exports and intermediate review images mentioned in this historical record have been moved out of the active repository. They remain recoverable in the sibling local folder vehicle-parking-robot-cleanup-quarantine-2026-12-11/; see docs/project/repository/CLEANUP_MANIFEST_2026-12-11.csv for exact original paths. The CAD evidence and selected mechanical proof reference have been retained.
