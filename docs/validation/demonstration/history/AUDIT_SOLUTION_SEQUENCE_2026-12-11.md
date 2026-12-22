<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit technique de la séquence solution — 11 décembre 2026

> **Archive historique — 11 décembre 2026.** Les vidéos, captures et ressources citées dans cet audit ont été supprimées du dépôt à la suite du nettoyage demandé. Les chemins qui suivent servent à comprendre les constats techniques passés ; ils ne désignent plus des fichiers disponibles. Les modèles CAD et résultats numériques conservés doivent être consultés dans leurs emplacements actuels.


## Verdict

La V2 de la scène robotisée **ne correspond pas encore au scénario demandé**. Le contrôle QA PASS confirme seulement que les deux MP4 sont décodables et ont le bon format. Il ne valide ni la continuité narrative, ni la transparence de la carrosserie, ni la cohérence mécanique des plateformes.

Aucune vidéo ni aucun script de production n'a été modifié pendant cet audit. Les constats ci-dessous sont issus du code, des fichiers CAD GLTF et des images des vidéos actuelles.

## Périmètre et fichiers audités

- Étape 1 : `ma validation/parking_supermarket_stage1_dropoff_v2_720p.mp4`
  - 20 s, 1280×720, 24 i/s, 480/480 images décodées.
  - SHA-256 : `8fce327bc033234f7e79b590150e9cd831d390d6b7be1f6a430f8f6c6b3b80b6`
- Étape 2 : `ma validation/parking_supermarket_stage2_robot_transfer_v2_720p.mp4`
  - 90 s, 1280×720, 24 i/s, 2160/2160 images décodées.
  - SHA-256 : `d87e9973a0c7632b08d57259c0dacd2f8e4685c7dd89e332b5081fc8f9dece17`
- Modèles CAD :
  - `cad/exports/robot/parking_robot_compact_v2_retracted.gltf`
  - `cad/exports/robot/parking_robot_compact_v2_deployed.gltf`
- Scripts :
  - `video/build_supermarket_stage1_dropoff_v2.py`
  - `video/build_supermarket_stage2_robot_transfer_v1.py`
  - `video/build_supermarket_stage2_robot_deployment_v4.py`
  - `video/assemble_supermarket_stage2_v2.py`

## Constats détaillés

### 1. Le personnage ne va pas dans le supermarché — non conforme

La scène d'arrivée dépose le véhicule en `(36.0, -28.0)`. Après être descendu, le personnage suit une trajectoire qui se termine en `(42.7, -24.7)`, près du refuge piéton à côté de la voiture (`build_supermarket_stage1_dropoff_v2.py`, lignes 213–224).

Or l'entrée du magasin est construite sur la façade autour de `(0.0, 40.62)` dans `add_store()`. Le personnage s'arrête donc à environ **78 m de l'entrée** et ne franchit jamais les portes. Son déplacement actuel est un court trajet vers le refuge, pas une entrée dans le supermarché.

**Correction requise :** définir un véritable chemin piéton continu depuis la portière jusqu'à l'entrée du magasin, animer le personnage sur ce chemin, puis le faire disparaître à l'intérieur par les portes. Il faut conserver la voiture immobile à sa zone de dépôt pendant cette action.

### 2. Les plateformes sont programmées pour approcher, mais leur arrivée n'est pas assez lisible

Le code place un module à chaque extrémité longitudinale de la voiture : les positions initiales sont à environ ±6 m des essieux, puis elles convergent vers les lignes d'essieu à ±1,45 m entre 3 et 11 secondes (`robot_positions()` dans le script Stage 2).

Le déplacement existe donc dans le code. Toutefois, les plateformes sont invisibles avant 3 s, puis deviennent visibles au début de leur trajet. Le cadrage latéral et la carrosserie opaque masquent une partie de leur approche. Sur les images de revue, le spectateur ne distingue pas clairement deux plateformes arrivant depuis l'allée et venant se glisser sous le véhicule.

**Correction requise :** commencer par un plan suffisamment large pour voir les deux modules entrer dans le champ depuis les deux extrémités, garder le véhicule immobile et rendre leur progression jusqu'aux essieux indiscutable. Ensuite seulement, passer aux plans rapprochés.

### 3. La carrosserie n'est jamais rendue transparente — non conforme

Le véhicule est construit avec `M.create_car()` et rendu directement. Dans les fonctions de construction du véhicule, les acteurs de carrosserie et de cabine utilisent la propriété VTK par défaut, avec une opacité de 1. Aucun réglage `SetOpacity()` ou équivalent n'est appliqué au véhicule dans les scripts Stage 2.

La carrosserie opaque cache donc la mécanique au moment précis où le spectateur doit voir les plateformes agir.

**Correction requise :** créer un mode « ghost » pour les vues mécaniques :
- carrosserie, cabine et vitrages fortement transparents ;
- les quatre pneus de la voiture restent opaques et à leur emplacement réel ;
- les plateformes, leurs petits galets/roues et les bras restent opaques ;
- revenir à une carrosserie normale après les vues techniques si cela améliore la lecture du transport.

Il ne faut pas rendre toute l'assemblée du véhicule transparente sans distinction, car cela ferait également disparaître les pneus qu'il faut conserver comme repères.

### 4. Cause probable du « pneu supplémentaire » identifiée dans le CAD déployé — défaut majeur

L'audit des maillages montre :

- Modèle rétracté : **48 maillages**.
- Modèle déployé : **54 maillages**.
- Le modèle déployé ajoute notamment les maillages **52 et 53**, absents du rétracté.
- Ces deux maillages sont des formes circulaires noires, de dimensions approximatives **634,5 × 195 × 634,5 mm**, avec des centres locaux à `(0, -796.5, 317.2)` mm et `(0, +796.5, 317.2)` mm.
- Leur matériau est gris très foncé (`[0.12, 0.13, 0.14]`). Leur diamètre est proche de celui d'un pneu automobile.
- À l'inverse, quatre petites roues propres à la plateforme sont présentes dans les maillages 8, 13, 18 et 23 ; elles mesurent environ **90 mm** de diamètre.

Le chargeur CAD actuel ajoute tous les maillages du GLTF sans filtre (`load_robot_actor()` dans `build_supermarket_solution_part2_v5.py`, lignes 122–140). Les deux grands disques sont donc rendus dès que le modèle déployé est activé. De plus, la transformation de déploiement multiplie toute la coordonnée latérale locale du modèle par `width_scale` (`set_robot_pose()`), ce qui écarte aussi ces grands disques au fur et à mesure du déploiement.

**Conclusion sur le symptôme :** ces deux disques noirs du modèle déployé sont la cause la plus probable du pneu supplémentaire que tu observes. Leur géométrie est clairement de taille « pneu de voiture », contrairement aux petites roues de déplacement du robot. Les exports GLTF nomment les éléments de façon générique (`mesh52`, `mesh53`) ; leur fonction d'origine n'est donc pas documentée, mais ils ne doivent pas apparaître comme deux pneus additionnels autour de la voiture dans le film.

**Correction requise :** isoler les maillages 52 et 53 et les exclure du rendu de la plateforme déployée, sous réserve de confirmer dans le modèle CAO source qu'ils ne représentent pas une pièce fonctionnelle attendue. Conserver les quatre petites roues du robot et les quatre pneus de la voiture.

### 5. Les états rétracté et déployé se chevauchent — défaut certain

La fonction `robot_visibility_and_deployment()` contient :

- rétracté visible jusqu'à 14,5 s ;
- déployé visible dès 14,0 s.

Les deux assemblages complets sont donc simultanément visibles de **14,0 à 14,5 s**. Comme chacun contient le châssis et ses roues, cette superposition peut créer des doubles contours et des roues en double pendant la transition.

**Correction requise :** ne jamais afficher les deux assemblages complets en même temps. Garder un seul châssis et animer uniquement les bras/pièces mobiles, ou faire un changement d'état sans chevauchement. Cette correction est indépendante du filtrage des maillages 52 et 53.

### 6. Le véhicule monte, mais le mécanisme de levage du robot ne monte pas — défaut mécanique majeur

Pendant le levage, le script exécute simplement `car.SetPosition(..., lift, ...)` : la carrosserie complète se déplace verticalement de 0 à **0,24 m** entre 24 et 29 secondes. Les plateformes CAD restent à une hauteur constante (`y=0.012`) et leurs bras ne reçoivent aucun mouvement vertical.

Le véhicule est donc animé comme s'il flottait au-dessus de plateformes fixes. Le script ne montre pas le mécanisme de levage qui prend appui puis fait monter le véhicule.

**Correction requise :** animer les organes de levage des plateformes en synchronisation avec le véhicule : approche, mise en place sous les roues, engagement des supports, montée verticale progressive des supports, puis montée correspondante de la voiture. Les pneus doivent rester exactement les quatre pneus du véhicule, sans duplication.

### 7. Le « déploiement » actuel étire une grande partie du robot au lieu d'articuler seulement les bras

La fonction `set_robot_pose()` applique `width_scale` à toute la coordonnée latérale locale CAD. Ce n'est pas un mouvement de charnière ou de coulissement indépendant des bras : cela met à l'échelle l'ensemble des géométries réparties latéralement dans le modèle.

**Correction requise :** utiliser des pivots ou des translations indépendantes pour les bras latéraux, en gardant le châssis, ses roues et les autres pièces fixes. Le changement de largeur doit venir des bras qui s'étendent, pas d'un étirement global de la plateforme.

## Pourquoi le QA actuel ne détecte pas ces défauts

Les rapports QA donnent PASS parce qu'ils contrôlent essentiellement :
- le nombre d'images décodées ;
- la résolution 1280×720 ;
- la fréquence 24 images/s ;
- la durée du fichier.

Ils ne vérifient pas la présence d'un personnage à l'entrée du magasin, la transparence de la carrosserie, le nombre de roues visibles, le mouvement vertical des plateformes ou l'articulation des bras. Le PASS actuel est donc un PASS d'encodage, pas un PASS fonctionnel ou visuel.

## Plan de correction recommandé

1. **Corriger la scène client :** la voiture s'arrête à la zone de dépôt ; le personnage descend, emprunte le chemin piéton et entre réellement dans le supermarché.
2. **Corriger le CAD déployé :** identifier puis exclure les deux grands maillages noirs 52 et 53 ; conserver les quatre petites roues fonctionnelles des plateformes.
3. **Supprimer le chevauchement d'états :** un seul châssis visible, bras mobiles animés séparément.
4. **Rendre la voiture transparente pendant les gros plans :** enveloppe de carrosserie/cabine transparente, pneus conservés opaques.
5. **Montrer l'arrivée :** plan large où les deux plateformes sont clairement vues en train d'approcher depuis l'allée.
6. **Montrer le mécanisme :** gros plans avant/arrière sur le déploiement, engagement des supports et levage vertical réel des plateformes.
7. **Reprendre ensuite le transport et la dépose** vers la place cible éloignée, dans le même parking.

## État de préservation

- La partie problème V17 n'a pas été modifiée.
- L'étape 1 V2 et l'étape 2 V2 restent inchangées pendant cet audit.
- Aucun script de production n'a été corrigé dans le cadre de cet audit.
- Les preuves visuelles et CAO sont conservées dans `ma validation/` :
  - `audit_stage1_stage2_frames.jpg`
  - `audit_deployed_cad_front_view.jpg`
  - `audit_deployed_cad_mesh52_53.jpg`


## Repository cleanup note — 11 December 2026

Superseded video exports and intermediate review images mentioned in this historical record have been moved out of the active repository. They remain recoverable in the sibling local folder vehicle-parking-robot-cleanup-quarantine-2026-12-11/; see docs/project/repository/CLEANUP_MANIFEST_2026-12-11.csv for exact original paths. The CAD evidence and selected mechanical proof reference have been retained.
