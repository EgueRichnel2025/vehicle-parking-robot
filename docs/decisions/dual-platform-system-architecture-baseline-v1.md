<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Décision — architecture système de référence des deux plateformes V1

**Date :** 28 décembre 2026  
**Tâche :** `P0-02`  
**Statut :** `PARTIAL_SYSTEM_CONCEPT_BASELINED_MECHANICAL_MOBILITY_AND_FRAME_MAPPING_UNRESOLVED`  
**Décision :** architecture fonctionnelle à deux plateformes avant/arrière établie comme référence de travail ; architecture mécanique complète et définition exacte des interfaces non libérées.

## 1. Portée de cette décision

Ce document rassemble l'architecture système visible dans les spécifications fonctionnelles, la CAO Compact V2, les contrats hardware et les contrôleurs logiciels existants. Il distingue les éléments établis des candidats géométriques et des portes d'ingénierie non satisfaites.

Il ne choisit pas un moteur, un réducteur, un contrôleur embarqué, un bus, une batterie, un roulement, un matériau, une charge nominale ou une méthode d'attache au véhicule. Il ne transforme pas une scène de présentation ou une simulation logicielle en preuve de fonctionnement mécanique.

## 2. Architecture système de référence

Le concept se compose de deux plateformes autonomes au niveau matériel, positionnées autour des stations d'essieu avant et arrière du véhicule cible. Elles doivent travailler ensemble sur une même mission de positionnement et de levage, tandis que les mécanismes de levage répartis autour des quatre roues du véhicule interagissent avec leurs pneus.

```text
                    SUPERVISION DE MISSION COMMUNE
       objectifs / préconditions / séquencement / arrêt coordonné
                             │
                synchronisation et télémetrie
                      (protocole à choisir)
                   ┌─────────┴─────────┐
                   │                   │
          PLATEFORME AVANT      PLATEFORME ARRIÈRE
          contrôleur local      contrôleur local
          mobilité candidate    mobilité candidate
          capteurs locaux       capteurs locaux
          4 bras de levage      4 bras de levage
          et patins pneus       et patins pneus
                   │                   │
                   └────── véhicule ───┘
                  contact aux quatre pneus

       E-stop physique, watchdogs et freinage indépendants
           à définir et valider hors de la supervision Python
```

La mission commune ne doit pas masquer l'indépendance des deux sous-systèmes : chaque plateforme doit surveiller ses propres mesures et actionneurs, identifier la perte de communication ou le désaccord de mouvement et appliquer la stratégie locale de repli définie pour sa situation. Une commande coordonnée envoyée par logiciel ne garantit ni l'atomicité des actionneurs, ni l'arrêt d'une plateforme isolée.

## 3. Éléments établis et statut de preuve

| Élément | Référence de travail actuelle | Niveau de preuve / décision |
|---|---|---|
| Nombre et placement fonctionnel | Une plateforme avant et une plateforme arrière aux stations d'essieu du véhicule | Présence vérifiée dans une scène CAO de présentation ; les bases y sont statiques. |
| Espacement longitudinal | 2 720 mm nominal, déduit de la géométrie de référence | Valeur de scénario héritée, pas une mesure physique du véhicule hôte. |
| Enveloppe nominale de chaque base | 620 × 384 × 90 mm | Mesurée dans la scène de présentation CAO ; enveloppe de package conceptuelle seulement. |
| Mobilité omnidirectionnelle | Quatre roues Mecanum en motif X, quatre coins par base | Candidat de géométrie et de cinématique. La roue de packaging actuelle a un blocage de surface de contact ; elle n'est pas sélectionnée ni qualifiée. |
| Commande de mobilité | Une interface de commande par plateforme et une supervision paire avant/arrière | Référence logicielle existante ; pas de matériel ni de firmware sélectionné. |
| Navigation | Contrôle de pose, séquencement de waypoints, odométrie et supervision des écarts | Implémentation de référence ; feedback logiciel/synthétique, pas de localisation physique validée. |
| Communication | Heartbeats, séquences, epochs, accusés de réception et surveillance de dérive | Émulateur de transport logiciel ; aucun bus/réseau physique choisi ou validé. |
| Levage Compact V2 | Bras latéraux à pivot relevable, guidage du pivot, télescopage et patin côté pneu | Famille retenue comme base géométrique de travail uniquement ; pas une architecture mécanique approuvée. |
| Bras par plateforme | Quatre chaînes de coins, huit au total | Huit chaînes proxy animées dans la scène de présentation ; un seul coin V5 détaillé, pas huit mécanismes complets. |
| Interfaces capteurs | Deux bases logiques front/rear et repères de capteurs nommés | Couche de présentation et contrats ; positions/orientations de montage physiques non mesurées. |
| Sécurité | E-stop physique indépendant, watchdogs locaux, freins et verrous de charge | Exigences d'architecture seulement ; implémentations et distances d'arrêt non validées. |

## 4. Distinction essentielle entre mobilité et levage

### 4.1 Mobilité — candidat non libéré

La cinématique logicielle Mecanum utilise le repère corps `X avant / Y gauche`, des vitesses de roue en rad/s et l'ordre stable `front_left`, `front_right`, `rear_left`, `rear_right`. Le modèle candidat de roue Compact V2 place neuf galets à 45° dans un motif X.

La géométrie actuellement étudiée présente une enveloppe de galets de 44,2 mm de rayon et des flasques annulaires de 47,0 mm de rayon : le bord des flasques dépasse les galets de 2,8 mm radialement. Le contact au sol peut donc être porté par le flasque avant les galets. Le rapport attribue à cette géométrie le statut `BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE`. Le rayon roulant effectif, le contact, les roulements, les retenues, la charge, le couple et la polarité moteur ne sont pas confirmés.

**Décision :** garder Mecanum comme candidat de mobilité pour poursuivre les études, mais ne pas l'inscrire comme architecture matérielle définitivement sélectionnée. `ROB-02` reste `BLOCKED`.

### 4.2 Levage — famille géométrique de travail

Pour le modèle mobile Compact V2, la famille retenue dans le registre de décision est le bras latéral à pivot relevable et télescopage, terminé par un patin côté flanc du pneu. Le système historique TR24×5 avec cale 8° et rouleaux sous la bande de roulement reste un banc d'essai/une alternative distincte ; il ne doit pas être mélangé au modèle maître Mecanum sans étude de transfert complète.

La sélection de famille maintient la cohérence des études CAO, mais ne prouve pas l'admissibilité du contact latéral sur le pneu. Le support de pivot, le guidage, les ancrages, le télescopage, les verrous positifs indépendants, les charges et le comportement en défaut restent ouverts.

## 5. Architecture logicielle de coordination

Les blocs logiciels existants sont :

1. `MecanumKinematics`, limites d'accélération et odométrie SE(2) pour une plateforme ;
2. `DualPlatformMobilityController` et contrôleurs de pose pour produire des commandes de mobilité par paire ;
3. `WaypointPathController` pour le séquencement d'objectifs de pose ;
4. `DualPlatformSyncSupervisor` et émulateur de communication pour surveiller fraîcheur, séquence, epoch et désaccords ;
5. contrats hardware génériques pour roues, encodeurs, IMU, pose externe, actionneurs de cassettes, charges, hauteurs, freins, verrous, E-stop et support au sol ;
6. supervision de mission et de levage qui reçoit un ensemble complet de mesures valides.

Ces blocs sont des interfaces et des références de simulation. Ils ne définissent toujours pas le matériel réel. Les retours synthétiques ne doivent jamais être présentés comme des encodeurs, capteurs de charge ou mesures d'IMU réellement installés.

## 6. Incohérence de repère à résoudre avant fusion des scènes

Les documents et audits disponibles ne concordent pas sur le signe X des stations avant/arrière :

- l'audit de présentation CAO du 27 décembre 2026 mesure le centre de la base « Front » à `X = −1360 mm` et celui de « Rear » à `X = +1360 mm` ;
- l'audit d'intégration des modules quatre roues du 10 décembre 2026 place l'essieu avant à `X = +1360 mm` et l'arrière à `X = −1360 mm` ;
- la convention commune P0-03 définit le `+X` de `map` comme l'avant.

Ces valeurs peuvent résulter d'un repère natif CAO inversé, d'une transformation de scène ou d'un étiquetage différent ; les documents ne prouvent pas lequel. Ne pas inverser silencieusement des plateformes ni réécrire un assemblage pour faire coïncider les signes.

**Porte ouverte :** une transformation explicite de chaque repère natif vers `map`, accompagnée d'un audit de points remarquables (avant/arrière, gauche/droite, centres de roues) et de tests, doit être enregistrée avant l'intégration des deux scènes maîtresses ou la génération de trajectoires communes.

## 7. Ce qui empêche de confirmer l'architecture exacte

1. **Mobilité ROB-02 bloquée :** la roue Mecanum candidate ne démontre pas encore le contact roulant des galets, la retenue axiale, le chemin d'effort, les matériaux ou les capacités moteur.
2. **Complétude CAO insuffisante :** l'assemblage visuel montre deux bases et les quatre pneus du véhicule, mais les mécanismes détaillés V5 ne sont pas répliqués quatre fois ; les autres bras restent des proxies.
3. **P1 bloqué :** l'entrée de métrologie du longeron hôte contient 17 définitions et 0 observation. La section réelle, l'épaisseur, le matériau, les autorisations d'attache et les références photos sont absents.
4. **Charges non approuvées :** pas de masse exacte validée, de GVWR/masse chargée, de pesées aux essieux/roues, de cas asymétriques/dynamiques approuvés ou de pression admissible de contact latéral. Les chiffres historiques de 1 600 kg et de TR24×5 ne sont pas transférables à la famille de bras latéraux.
5. **Coordonnées incohérentes :** les signes X des stations avant/arrière diffèrent entre les audits cités ; le mapping CAO vers `map` manque.
6. **Commande/sécurité matérielles absentes :** bus, synchronisation d'horloge, watchdog embarqué, frein, verrou, chaîne E-stop indépendante et arrêts réels ne sont pas sélectionnés ou testés.

## 8. Décision et statut P0-02

La définition fonctionnelle de deux plateformes, de leurs rôles avant/arrière, de la mission commune et de l'architecture logicielle de coordination est suffisamment documentée pour servir de référence de travail. La famille de levage de référence Compact V2 est également identifiée.

En revanche, le « dessin exact » des deux plateformes mécaniques n'est pas confirmé : la mobilité Mecanum est bloquée, les repères monde/natifs doivent être réconciliés, l'intégration mécanique détaillée est incomplète et les entrées P1 manquent. `P0-02` passe donc de `TODO` à **`PARTIAL`**, et non à `DONE`.

Aucune commande physique, fabrication, charge véhicule, levage, déplacement chargé ou certification de sécurité n'est autorisé par ce document.

## 9. Prochaines portes de travail

| Porte | Dépendance / preuve attendue | Statut actuel |
|---|---|---|
| Mapping des repères CAO ↔ `map` | Transformations mesurées/testées et audit avant/arrière, gauche/droite | À faire |
| Architecture de mobilité ROB-02 | Contact galets/sol, interfaces de roue, retenues, chemin d'efforts, sélection moteur et limites sourcées | `BLOCKED` |
| Métrologie du châssis hôte | 17 observations ou plan fabricant contrôlé approuvé, section, matière, permissions et photos | `BLOCKED` |
| Base de charges | Masse/configuration, GVWR, charges aux roues/essieux, cas d'effort et contact pneu revus | `BLOCKED` |
| Intégration des mécanismes | Huit coins détaillés, attaches, guidage, verrouillage, contacts et dégagements validés | Partielle |
| Mobilité et synchronisation physique | encodeurs/IMU, bus, watchdogs, freinage, arrêt local, E-stop indépendant, tests | Non démarrée |

## 10. Sources internes

- `docs/project/specifications/functional-specification.md` — deux plateformes coordonnées et cycle opérationnel.
- `docs/decisions/compact-v2-lifting-architecture-baseline-v1.md` et `cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json` — famille de levage de travail et alternative TR24×5 séparée.
- `docs/mechanical/compact-v2-platform-model-completion-audit-v1.md` — état réel de l'assemblage, bras détaillés et proxies.
- `docs/mechanical/compact-v2-dual-platform-presentation-synchronization-audit-v1.md` et `cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json` — deux bases, enveloppes, positions natives et calendrier proxy.
- `docs/mechanical/four-wheel-dynamics-integration-layout-v1.md` — layout historique de quatre modules et axes de stations.
- `docs/mechanical/compact-v2-mecanum-drive-packaging-study-v1.md` — roue candidate et blocage de surface de contact.
- `docs/mechanical/compact-v2-lift-p1-input-readiness-v1.md` et `simulation/results/compact_v2_lift_p1_input_readiness_v1.json` — métrologie et charge manquantes.
- `docs/software/architecture/dual-platform-mobility-control-v2.md`, `dual-platform-pose-tracking-v1.md`, `dual-platform-waypoint-route-v1.md`, `dual-platform-communication-synchronization-v1.md` — couches logicielles de mobilité/synchronisation.
- `docs/software/architecture/hardware-abstraction-and-io-contracts-v1.md` — ports matériels abstraits, pas de choix de matériel.
- `docs/project/specifications/units-frames-and-naming-conventions-v1.md` — conventions adoptées et repères `map`.
