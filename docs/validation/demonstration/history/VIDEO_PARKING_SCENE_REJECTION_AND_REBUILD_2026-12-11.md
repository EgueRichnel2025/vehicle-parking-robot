<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit de rejet — scène de stationnement

> **Archive historique — 11 décembre 2026.** Les vidéos, captures et ressources citées dans cet audit ont été supprimées du dépôt à la suite du nettoyage demandé. Les chemins qui suivent servent à comprendre les constats techniques passés ; ils ne désignent plus des fichiers disponibles. Les modèles CAD et résultats numériques conservés doivent être consultés dans leurs emplacements actuels.


Date : 11 décembre 2026
Projet : Vehicle Parking Robot
Statut : pilotes v3 et validations v4/v5/v6 non approuvés

## Décision

Aucun des pilotes actuellement produits ne doit servir de séquence finale. Le pilote v3 ne montre pas suffisamment de véhicules stationnés et ne montre pas clairement les voitures qui quittent la route pour entrer dans le parking. Les validations suivantes ont amélioré le comptage théorique et la continuité des trajectoires, mais leur rendu reste insuffisant.

## Défauts constatés

- Le parking paraît encore partiellement vide dans plusieurs cadrages, même lorsque le script annonce un nombre élevé de places occupées.
- Le nombre de places calculé par une grille de coordonnées ne suffit pas : chaque voiture doit être visiblement centrée dans une place réellement marquée.
- Les clones de véhicules repris du modèle GLB ne sont pas encore validés visuellement rangée par rangée. Certains cadrages font paraître des voitures décalées dans les allées.
- Les trajectoires de voitures sont définies, mais les cadrages précédents ne permettent pas toujours de suivre sans ambiguïté la route, l'ouverture d'accès, l'allée et la place finale.
- Certaines caméras ont été placées trop loin des limites du terrain, donnant l'impression que le parking flotte dans le ciel.
- Le décor du supermarché est stylisé et ne satisfait pas encore le niveau de réalisme cinématographique recherché.
- Les personnages, leur sortie des véhicules et la dispute ne sont pas réalisés.

## Règles obligatoires pour la reconstruction

1. Démarrer par un plan d'ensemble lisible : une route publique ordinaire, le supermarché et un parking presque saturé.
2. Remplir toutes les places de stationnement réellement visibles et marquées. Il ne doit rester que deux places voisines côte à côte, clairement identifiables.
3. Contrôler l'occupation visuellement sur une vue de dessus et sur les angles réellement utilisés dans le film. Un simple compteur de places dans le script ne constitue pas une validation.
4. Les voitures de l'histoire doivent commencer sur la chaussée publique, entièrement visibles avant leur manœuvre.
5. Montrer sans ellipse chaque trajet : déplacement sur la route, ralentissement, virage vers l'entrée du parking, franchissement de l'accès, progression dans l'allée, manœuvre et stationnement.
6. Ne jamais faire apparaître une voiture directement dans le parking ou hors du champ juste avant qu'elle soit déjà à l'intérieur.
7. Les voitures servant de décor doivent être des objets stationnés distincts des deux voitures animées. Elles doivent être alignées sur les marquages et ne pas empiéter sur les allées ou les trottoirs.
8. Garder les caméras dans les limites du décor, sans vue qui donne l'impression d'un terrain flottant. Les plans de suivi doivent garder le véhicule actif et son trajet visibles.
9. Prévoir une vérification image par image des moments clés avant toute exportation présentée comme réussie.
10. Ne pas réutiliser les rendus v3/v4/v5/v6 comme ouverture finale.

## État des essais

- v3 : 10 s, 1280×720, 24 i/s. Rejeté par revue visuelle : parking trop vide et trajectoires routières non démontrées.
- v4 : reconstruction par groupes de voitures copiés du GLB ; un calcul déclarait 150 places et 148 occupées, mais ce décompte ne prouve pas que chaque voiture est bien alignée dans chaque emplacement visible. Rejeté visuellement.
- v5 : caméra de suivi améliorée, mais caméras hors limites du terrain et rendu de maquette flottante. Rejeté.
- v6 : caméras ramenées dans les limites de la scène ; meilleure continuité apparente, mais occupation et qualité de la mise en scène encore insuffisamment convaincantes. Rejeté.

## Prochaine approche

Reprendre la scène de stationnement comme une séquence unique à construire et à valider avant le film complet. Établir d'abord la cartographie exacte des marquages et des places visibles. Positionner ensuite les véhicules stationnés sur ces centres mesurés. Enfin, animer les deux voitures héroïnes depuis la route avec un trajet et un cadrage continus. Aucune promesse de photoréalisme ou de validation ne doit être faite avant inspection du résultat réel.

Aucun commit ni push n'a été effectué.


## Repository cleanup note — 11 December 2026

Superseded video exports and intermediate review images mentioned in this historical record have been moved out of the active repository. They remain recoverable in the sibling local folder vehicle-parking-robot-cleanup-quarantine-2026-12-11/; see docs/project/repository/CLEANUP_MANIFEST_2026-12-11.csv for exact original paths. The CAD evidence and selected mechanical proof reference have been retained.
