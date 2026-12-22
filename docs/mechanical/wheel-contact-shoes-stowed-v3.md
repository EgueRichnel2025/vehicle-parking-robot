# Rangement des semelles conformes — prototype V3

**Date :** 13 décembre 2026  
**Statut :** disposition géométrique repliée V3 contrôlée sur les maillages du robot. Cinématique de repliage et de verrouillage non validée.

## 1. Objectif

Intégrer les huit semelles conformes de la V6 dans les deux robots compact v2, sans dépasser l'enveloppe nominale de 620 × 384 × 90 mm par essieu et sans interférer avec les bras et coulisseaux repliés.

## 2. Modifications de rangement V3

Par rapport à la V2 :
- chaque semelle est déplacée de 30 mm vers le centre longitudinal de son robot ;
- la position est symétrique pour les deux côtés de chaque essieu ;
- le support rigide est représenté avec une épaisseur comprimée de 3 mm pendant le rangement, contre 12 mm dans la position déployée V6 ;
- la face élastomère et sa géométrie issue de la V6 sont conservées ;
- les bras et coulisseaux d'origine restent dans leurs positions repliées.

Le déplacement longitudinal libère l'espace occupé par les coulisseaux. La compression du support représente un concept de support escamotable ; son actionneur, ses glissières, ses charnières, son verrouillage et son comportement pendant le changement de configuration ne sont pas encore modélisés.

## 3. Résultats de rangement

Huit semelles ont été intégrées :
- toutes restent dans l'enveloppe nominale du robot ;
- dimensions extérieures observées : environ 71,9 à 73,8 mm en longueur, 59,0 à 61,3 mm en largeur et 17,6 à 19,44 mm en hauteur ;
- 16 maillages de semelles (8 caoutchoucs + 8 supports) ont été comparés aux 88 maillages des composants repliés ;
- **0 intersection triangle-triangle exacte** entre semelles et composants du robot ;
- **0 intersection exacte entre semelles non solidaires entre elles**.

Ce contrôle porte sur la pose rangée finale. Il ne contrôle pas encore le chemin de déplacement des semelles entre les positions rangée et déployée.

## 4. Livrables

- Scène Blender repliée V3 : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend`
- Générateur : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_retracted_contact_shoes_stowage_v3.py`
- Rapport géométrique : `cad/reports/robot/wheel_contact_shoes_stowed_v3.json`
- Validation des collisions : `cad/reports/robot/wheel_contact_shoes_stowed_v3_collision_validation.json`
- Vue de dessus : `assets/renders/elantra_se_2025_contact_shoes_stowed_v3/contact_shoes_stowed_v3_top.png`

## 5. Suite nécessaire

La prochaine étape est de concevoir le mécanisme qui fait passer le support de 3 mm en stockage à 12 mm en configuration déployée, de déplacer les semelles de 30 mm vers leur position de contact et de verrouiller le support avant la prise de charge. Il faudra ensuite simuler toutes les transitions et vérifier les collisions sur chaque état intermédiaire.

## 6. Limites

Cette scène est une disposition CAD statique. Elle ne valide pas la cinématique des charnières, la rétention des pièces, les actionneurs, le verrouillage sous charge, la résistance des semelles, la pression sur les flancs des pneus ou la sécurité de levage. Les pneus restent des maillages idéalisés et le soubassement du véhicule est encore représenté en partie par des proxies.

Les scènes sources déployée V1, repliée V1 et semelles V6 n'ont pas été modifiées. Aucun commit ni push Git n'a été effectué.
