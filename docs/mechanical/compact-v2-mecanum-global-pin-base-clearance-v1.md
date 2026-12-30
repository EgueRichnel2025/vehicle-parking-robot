# Compact V2 Mecanum — dégagement global des axes traversants et rejet du siège coaxial V1

**Date : 30 décembre 2026**  
**Statut : BLOQUÉ — les enveloppes de base du châssis ne sont pas des solides fiables.**

## Décision

Le siège tubulaire coaxial V1 est rejeté comme géométrie intégrable. Le dépistage de surface trouve 40 recouvrements sur 144 sièges avec quatre enveloppes de base du véhicule. Un contrôle global indépendant trouve aussi des recouvrements de surface sur 32 des 72 axes traversants. Il ne faut donc ni sélectionner un circlip, ni définir une gorge/filetage, ni déclarer le porte-roue prêt à l'intégration sur la base de cette scène.

Le constat révèle surtout un défaut de qualité des maillages de base utilisés comme enveloppes de châssis : les quatre objets `Front_Compact_v2_Base_00`, `Front_Compact_v2_Base_03`, `Rear_Compact_v2_Base_00` et `Rear_Compact_v2_Base_03` sont chacun constitués de six composantes disjointes ouvertes. Chacun compte 24 sommets, 30 arêtes, 12 faces, 24 arêtes non-manifold et 24 arêtes de bord. Ils ne représentent pas des solides fermés et étanches.

## Périmètre mesuré

La scène source de l'audit est `compact_v2_mecanum_through_pin_carrier_screen_v1.blend`, ouverte en lecture seule. Le script examine les 72 axes proxy par rapport à tous les maillages visibles de la scène, après présélection AABB, puis calcule des intersections de surface BVH en coordonnées monde.

| Contrôle | Résultat | Interprétation |
|---|---:|---|
| Axes traversants analysés | 72 / 72 | Couverture complète |
| Axes avec recouvrement de surface | 32 / 72 | Dégagement global non démontré |
| Paires de triangles BVH sur les axes | 3 928 | Signal de recouvrement de surface, non volume solide |
| Sièges coaxiaux analysés | 144 / 144 | Deux extrémités par axe |
| Sièges avec recouvrement de surface | 40 / 144 | Candidat coaxial V1 rejeté |
| Paires de triangles BVH sur les sièges | 4 164 | Les quatre enveloppes de base sont les seuls obstacles de ce dépistage |
| Recouvrements siège-à-siège | 0 | Les sièges ne se croisent pas entre eux |
| Unions des 16 porte-roues | 16 / 16 fermées, une composante | Contrôle topologique des porte-roues uniquement |

Les recouvrements de surface des axes et sièges concernent les quatre objets de base listés ci-dessus. Ils ne sont pas attribués aux galets ou aux vis.

## Booléens et qualité de preuve

Un booléen Blender `INTERSECT / EXACT` a été exécuté pour chacun des 72 axes contre l'enveloppe de base correspondante. Il retourne 32 maillages d'intersection positifs et 40 résultats vides ou quasi nuls. Ces sorties sont conservées comme diagnostics reproductibles, mais **leurs volumes ne sont pas considérés comme des volumes d'interférence fiables** : le maillage cible de chaque opération est ouvert, déconnecté et non-manifold.

L'absence de volume exact calculé ou un résultat fermé issu du booléen ne répare pas la topologie du maillage d'entrée. Il faut obtenir ou reconstruire des bases de châssis autoritatives, avec repère et position vérifiés, puis répéter le contrôle sur des solides fermés.

## Siège coaxial V1 — géométrie rejetée

Le diagnostic géométrique a créé 144 sièges annulaires coaxiaux intégrés aux 16 porte-roues : diamètre extérieur 11,0 mm, alésage 8,2 mm, face extérieure située 2,5 mm derrière l'extrémité actuelle de l'axe, profondeur de manchon issue du profil radial échantillonné plus 1,5 mm d'enfoncement nominal. La longueur calculée varie de 16,436 à 16,934 mm.

Les unions par porte-roue donnent une composante fermée/manifold dans les 16 cas. Cependant, 40/144 manchons croisent les enveloppes de base du véhicule. Cette géométrie est donc sauvegardée sous le nom `compact_v2_mecanum_coaxial_retainer_seat_carrier_rejected_diagnostic_v1.blend` uniquement pour conserver la preuve de rejet. Ne pas l'utiliser comme pièce candidate acceptée, ne pas la fabriquer et ne pas en déduire un siège de circlip qualifié.

## Prochaine porte obligatoire

1. Reconstruire ou obtenir les solides de base réels du châssis et confirmer leur repère monde, leur orientation et leur position.
2. Vérifier la fermeture/manifold et la cohérence dimensionnelle de ces solides avant de les utiliser comme obstacles.
3. Refaire le dépistage global des 72 axes et des 144 sites de retenue contre les solides corrects.
4. Seulement après réussite de cette porte, comparer les géométries de retenue réelles, les gorges, l'accès outil et la séquence de maintenance.
5. Traiter séparément la poussée axiale des galets et des bagues C93200 ; ce chemin d'efforts reste ouvert.

## Limites et autorisations

Ce travail ne valide ni charge axiale, ni contrainte de gorge, ni matériau, dureté, ajustement, contact/pression, rigidité, fatigue, FEA, essai physique, accessibilité outil, mouvement avec tolérances ou fonctionnement sous charge. Le test BVH vérifie des intersections entre surfaces triangulées ; il ne démontre pas l'absence d'interférence volumique dans des solides fermés et ne remplace pas une analyse de mouvement.

Aucun circlip DIN 471/DIN 6799, gorge, filetage, extension d'axe, retenue de galet, matériau ou dimension finale n'est sélectionné. `ROB-02` et `MOB-01` restent `BLOCKED`.

## Reproduction

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_coaxial_retainer_seat_carrier_rejected_diagnostic_v1.py
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_global_pin_base_clearance_v1.py
/home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/python -m pytest -q tests/test_mecanum_global_pin_base_clearance_v1.py
```

Le rapport détaillé est `simulation/results/compact_v2_mecanum_global_pin_base_clearance_v1.json`. La scène source du porte-roue est ouverte en lecture seule et son SHA-256 avant/après doit rester identique.
