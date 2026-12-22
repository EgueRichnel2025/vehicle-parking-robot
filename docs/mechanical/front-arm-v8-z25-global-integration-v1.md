# V8 — intégration globale conditionnelle du montage à oreilles Z25

## Décision de cette étape

**Le montage à oreilles externes Z25 est bloqué dans l'architecture robot V5 actuelle tant que le support de pivot et la course de levage ne sont pas redessinés.** Aucun montage n'est retenu à ce stade. Le modèle V8 d'oreilles reste un concept local indépendant ; il n'a pas été superposé artificiellement au robot V5, car les deux modèles ne décrivent pas la même section hôte.

## Incompatibilité des géométries de référence

| Élément | Géométrie du modèle | Statut |
|---|---:|---|
| Hôte RHS du concept V8 | 76 × 88 × 4,5 mm, longueur locale 100 mm | Hypothèse non mesurée |
| Oreille externe V8 | 22 × 12 × 24 mm, centre local Z25 | Hypothèse non mesurée |
| Flèche télescopique de base V5 | enveloppe extérieure 54 × 16 mm, longueur 186 mm | Dimensions lues dans la scène Blender V5 |
| Support de pivot V5 `Front_Compact_v2_deployed_35` | enveloppe 34 × 34 × 12 mm | Dimensions lues dans la scène Blender V5 |

Le V5 ne contient pas de RHS 76 × 88 mm correspondant au support supposé dans V8. Il n'existe pas non plus de transformation de coordonnées enregistrée entre la scène locale V8 et l'interface réelle du support V5. **Le résultat de groupe de lignes obtenu pour les oreilles V8 ne peut donc pas être appliqué tel quel au bras télescopique V5.**

## Sensibilité de déplacement de 19,5 mm

Dans le modèle V8 isolé, le centre de fixation passe de Z44,5 à Z25, soit −19,5 mm. Pour tester l'effet système sans inventer une interface, le validateur V5 a été exécuté avec une translation rigide conditionnelle de −19,5 mm sur l'ensemble mobile du bras avant, en laissant le châssis, les roues, les supports fixes et les obstacles véhicule inchangés.

Ce calcul répond à une question limitée : *que se passe-t-il si le nouveau point d'attache abaisse réellement le pivot mobile de 19,5 mm sans autre compensation ?* Ce n'est pas une intégration CAO des oreilles elles-mêmes.

### Résultats de collision

| Phase | États avec au moins une intersection / états échantillonnés | Paires de triangles en intersection |
|---|---:|---:|
| Levage | 18 / 37 | 30 532 |
| Pivotement | 90 / 91 | 72 186 |
| Coulissement de rangement | 15 / 15 | 10 605 |
| Extension télescopique | 127 / 127 | 23 170 |
| Alignement vertical de l'embout | 14 / 14 | 1 596 |
| Déploiement de l'embout | 91 / 91 | 10 374 |
| Descente de l'embout | 6 / 37 | 1 820 |
| **Total** | **361 / 412** | **150 283** |

Le scénario de référence V5 reste à **0 intersection sur les 412 états**. Les nombres de paires sont des détections triangle-triangle cumulées, pas des volumes d'interférence, des événements indépendants ou des niveaux de contrainte. Les états sont discrets ; le contrôle ne démontre pas le dégagement continu entre les échantillons.

### Interfaces télescopiques internes

Le décalage rigide ne modifie pas la géométrie relative des étages : les **381 comparaisons exactes** des interfaces I1/I2/I3 sur 127 états d'extension restent sans intersection. Les 12 contrôles dimensionnels des axes de goupille restent également alignés (erreur maximale 0,000098 mm, jeu radial nominal 0,25 mm). Ces vérifications ne compensent pas les collisions du bras avec les éléments fixes du robot.

## Conséquence sur la course de levage

La scène V5 possède une course verticale nominale de 36 mm. Un décalage de montage vers le bas de 19,5 mm consomme cette même quantité de course si l'on veut retrouver le datum haut historique du pivot. Par simple arithmétique, conserver l'altitude haute antérieure demanderait une course nominale de **55,5 mm** au lieu de 36 mm.

55,5 mm n'est pas une course validée ni la preuve que les collisions disparaîtraient. Les guides, leurs appuis, le chariot, les butées, l'enveloppe de rangement, les capots, les câbles et toutes les phases de mouvement devraient être redimensionnés puis recalculés. Le modèle V5 actuel n'autorise pas à conclure qu'une simple augmentation de course suffit.

## Décision sur les deux architectures V8

- **Oreilles externes Z25 : non compatibles sans refonte du support de pivot et du système de levage.** L'avantage analytique de groupe de lignes précédemment observé reste conditionné à un transfert de charge et à une interface qui ne sont pas établis dans le robot réel.
- **Selle raccourcie avec retours de 6 mm : non sélectionnée.** Elle conserve le point haut Z44,5 dans son propre modèle local, mais aucune transformation ne relie encore cette cote au pivot V5. L'accès des retours avec un vrai outillage, le chemin d'effort, le contact et la résistance restent à démontrer.

La prochaine porte est de relever la section réelle de l'hôte, ses coordonnées et l'interface mobile, puis de définir une transformation V8↔V5 vérifiable. Ensuite seulement, concevoir un adaptateur ou une nouvelle platine de pivot et rejouer le cycle complet de collisions, capots, câbles, maintenance et mouvements continus.

## Reproduction

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/run_front_arm_v8_z25_global_integration_screen_v1.py
```

Le runner lance le validateur Blender V5 avec `FRONT_ARM_ROOT_OFFSET_Z_MM=-19.5` et écrit le résultat séparé `cad/reports/robot/front_arm_v8_z25_global_integration_v1.json`. Le rapport canonique de référence V5 et la scène `.blend` d'origine ne sont pas remplacés. Le validateur accepte aussi `FRONT_ARM_ROOT_OFFSET_Z_MM` et `FRONT_ARM_VALIDATION_OUT` pour d'autres sensibilités.

## Limites et autorisations

Ce dépistage est géométrique et cinématique. Les proxies de soubassement et de véhicule sont partiellement supposés ; les contacts de montage ne sont pas simulés ; le bloc de support de pivot est exclu du test comme interface d'assemblage intentionnelle. Aucun calcul de contrainte, de fatigue, de soudure, de filetage, de précharge, de déformation ou de levage n'est effectué. Aucun ajustement physique n'a été accepté.

Aucune architecture n'est sélectionnée. Aucun fit, dimensionnement, calcul FEM, fabrication, mouvement télescopique sous charge du véhicule ou levage n'est autorisé.

## Fichiers

- Rapport : `cad/reports/robot/front_arm_v8_z25_global_integration_v1.json`
- Runner : `simulation/experiments/mechanical-design/run_front_arm_v8_z25_global_integration_screen_v1.py`
- Validateur V5 paramétrable : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v5.py`
- Scène V5 de référence : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend`
