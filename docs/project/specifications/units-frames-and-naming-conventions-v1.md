<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Conventions d'unités, de repères et de nommage — v1

**Date :** 28 décembre 2026  
**Statut :** `APPROVED_FOR_NEW_MODELS_AND_INTERFACES_LEGACY_MIGRATION_INCREMENTAL`  
**Tâche :** `P0-03`  
**Portée :** conventions communes à la CAO, aux scènes MuJoCo, aux modèles Python, aux interfaces de capteurs/actionneurs et aux artefacts d'expérience.

## 1. Règle générale

Une valeur physique doit toujours avoir une unité identifiable à son point de définition, de calcul, de stockage et d'échange. Une conversion entre deux domaines est explicite et localisée à leur frontière. Il est interdit d'interpréter implicitement un nombre comme des millimètres dans un module et comme des mètres dans un autre.

Les modèles existants ne sont pas renommés en masse par cette décision. Les nouveaux modules et interfaces doivent respecter ces règles ; les migrations d'anciens champs, rapports et assets se font au fil des modifications fonctionnelles, avec tests et traçabilité.

## 2. Systèmes d'unités par domaine

| Domaine | Unité par défaut | Règle |
|---|---|---|
| Cinématique, dynamique, MuJoCo et géométrie de scène | SI : m, kg, s, rad | Valeurs physiques internes exprimées en unités SI cohérentes. |
| Mobilité et localisation planes | m, s, rad, m/s, rad/s | Positions en mètres ; angles en radians ; vitesses exprimées dans le repère explicitement indiqué. |
| Forces et charges | N ; accélérations m/s² | Les masses restent en kg ; ne pas confondre masse et poids. |
| Couple | N·m | Écrire explicitement l'unité dans les noms de champs et tableaux. |
| CAO et cotation mécanique | mm | Les constructeurs CAO qui travaillent en millimètres doivent documenter `units: "mm"` dans leurs paramètres et rapports. |
| Interface de hauteur des cassettes | mm | Exception conservée pour compatibilité avec le superviseur de levage : `lift_mm`, `set_height_mm`, `read_heights_mm`. Conversion en mètres uniquement à l'entrée d'un modèle physique SI. |
| Angles de conception mécanique | degrés uniquement si explicitement suffixés `_deg` | Les calculs de cinématique, de pose et de commande restent en radians (`_rad`). Convertir avec `math.radians()` / `math.degrees()` aux frontières. |
| Horodatage capteur/commande | secondes monotones (`*_at_s`) | Ne pas mélanger heure civile, temps monotone et temps simulé. Les durées/temps de scénario utilisent `*_s` et sont identifiés comme temps simulé dans les rapports. |

Conversions exactes usuelles : `1 m = 1000 mm`, `1 in = 25.4 mm`, `1 kg = 1000 g`, `1 N·m = 1000 N·mm`. Les facteurs ne doivent pas être incorporés silencieusement dans une constante ou une géométrie.

### 2.1 Suffixes recommandés pour les nouveaux champs numériques

| Grandeur | Suffixe | Exemple |
|---|---|---|
| longueur / position / distance | `_m` ou `_mm` | `wheelbase_m`, `height_mm`, `x_m` |
| masse | `_kg` | `mass_kg` |
| durée / instant | `_s` | `duration_s`, `captured_at_s` |
| angle | `_rad` ou `_deg` | `yaw_rad`, `roller_angle_deg` |
| vitesse linéaire | `_m_s` | `vx_m_s`, `speed_m_s` |
| vitesse angulaire | `_rad_s` | `yaw_rate_rad_s`, `front_left_rad_s` |
| accélération linéaire | `_m_s2` | `max_linear_accel_m_s2` |
| accélération angulaire | `_rad_s2` | `max_yaw_accel_rad_s2` |
| force | `_n` | `load_n`, `reaction_n` |
| couple | `_n_m` | `drive_torque_n_m` |
| pression | `_pa` | `contact_pressure_pa` |
| fréquence | `_hz` | `sample_rate_hz` |

Les suffixes sont en minuscules dans les champs Python et CSV. Les constantes Python restent en `UPPER_SNAKE_CASE`, avec le suffixe d'unité conservé (`WHEEL_RADIUS_M`, `LIFT_LIMIT_MM`). Les anciens champs comme `torque_nm` restent valides jusqu'à migration ciblée ; ne pas renommer une API publique sans mise à jour coordonnée des consommateurs et tests.

Dans un CSV, chaque colonne contenant une grandeur physique doit porter son unité dans le nom. Dans un JSON, appliquer les suffixes aux clés numériques ; si un schéma hérité utilise des clés génériques, fournir un objet `units` ou une table de paramètres clairement liée aux clés. Toute figure doit afficher les unités sur les axes et dans la légende.

## 3. Repères 3D et convention de signe

Tous les repères cartésiens sont directs et orthonormés : `X × Y = Z`. Convention de base :

- `+X` : avant du repère considéré ;
- `+Y` : gauche du repère considéré ;
- `+Z` : haut ; direction de la gravité physique/simulée : `−Z`.

Cette convention est cohérente avec les axes du modèle Mecanum (`x` avant, `y` gauche), la convention des repères capteurs et les scènes MuJoCo à gravité suivant `−Z`.

### 3.1 Repères nommés

| Repère | Signification | Statut |
|---|---|---|
| `map` | Monde local fixe de la scène ; `+X` avant de la scène, `+Y` gauche de la scène | Convention logicielle adoptée |
| `front_base_link` | Repère corps de la plateforme avant, origine au point de référence déclaré par le modèle | Nom logiciel ; origine CAO à figer |
| `rear_base_link` | Repère corps de la plateforme arrière, origine au point de référence déclaré par le modèle | Nom logiciel ; origine CAO à figer |
| `<sensor>_link` | Repère local rigide du capteur, par exemple `front_lidar_link` | Convention logicielle ; translation/orientation mécanique à mesurer |
| `vehicle_base_link` | Repère du véhicule transporté ; distinct des deux plateformes | Nom recommandé ; pose de référence dans la scène à documenter |

Dans chaque repère de plateforme, `+X` est l'avant de cette plateforme, `+Y` sa gauche et `+Z` le haut. Ne pas présumer que les origines `front_base_link` et `rear_base_link` sont confondues. L'offset entre elles, leur pose dans `map` et leur relation au véhicule doivent être fournis par la configuration de scène ou par une calibration mesurée.

### 3.2 Poses, transformations et angles

- Pose plane : `(x_m, y_m, yaw_rad)` ; position exprimée dans le repère parent explicite, lacet positif antihoraire autour de `+Z`.
- Twist du corps : `(vx_m_s, vy_m_s, yaw_rate_rad_s)` exprimé dans le repère du corps.
- Une transformation `T_A_B` convertit les coordonnées d'un point exprimé dans le repère `B` vers le repère `A` : `p_A = R_A_B · p_B + t_A_B`.
- Composition : `T_A_C = T_A_B · T_B_C`. Les transformations et leur sens doivent être nommés dans les signatures et descriptions ; ne pas utiliser un couple `(x,y)` sans son repère.
- Le lacet est normalisé dans `[-π, π)` pour les poses planes, conformément à `src/mobility/odometry.py::wrap_angle`.
- Les angles de commande et de calcul sont des radians. Les degrés ne sont admis que pour les paramètres explicitement mécaniques comme l'angle de rouleau Mecanum.

### 3.3 Quaternions et frontière MuJoCo

Les algorithmes plans privilégient `yaw_rad` plutôt qu'un quaternion lorsqu'aucune orientation 3D complète n'est nécessaire. À la frontière d'un `freejoint` MuJoCo, le quaternion du vecteur `qpos` suit l'ordre scalaire en premier `w, x, y, z` (après les trois coordonnées de position). Ne pas réutiliser cet ordre implicitement dans des messages JSON, bibliothèques ou exports qui utilisent un autre ordre ; chaque conversion doit nommer explicitement le format.

## 4. Identifiants et nommage des entités

Les noms doivent exprimer la fonction et la position, pas un indice opaque ou une valeur temporaire.

| Entité | Convention | Exemple observé/recommandé |
|---|---|---|
| Plateformes | `front`, `rear` | `PlatformId.FRONT`, `PlatformId.REAR` |
| Roues, ordre stable | `front_left`, `front_right`, `rear_left`, `rear_right` | `WHEEL_ORDER` de `src/mobility/layout.py` |
| Cassettes | `FL`, `FR`, `RL`, `RR` | `CassetteId` dans `src/hardware/contracts.py` |
| Repères | `map`, `<entity>_base_link`, `<sensor>_link` | `front_base_link`, `rear_lidar_link` |
| Corps/geom/joints simulés | `snake_case` descriptif, unique dans le modèle | Préfixer par l'entité porteuse si nécessaire (`main_vehicle_...`) |
| Modules, fichiers et fonctions Python | `snake_case` | `mecanum_kinematics.py`, `build_parking_path()` |
| Classes et exceptions | `PascalCase` | `MecanumKinematics`, `CommandAcknowledgement` |
| Constantes | `UPPER_SNAKE_CASE` | `SAMPLE_PERIOD_S`, `WHEEL_ORDER` |
| Champs quantitatifs | `snake_case` + suffixe d'unité | `yaw_rate_rad_s`, `tolerance_mm` |
| Scénarios et scripts d'expérience | verbe + sujet + version | `simulate_tight_bay_parking_maneuver_v1.py` |
| Résultats | dossier par scénario, nom stable + version + format | `..._summary_v1.json`, `..._trajectory_v1.csv` |

L'ordre des roues est toujours explicite et ne dépend pas de l'ordre accidentel d'un dictionnaire ou d'un tableau. Pour les interfaces qui n'utilisent que `FL/FR/RL/RR`, la documentation précise le point de vue (plateforme ou véhicule) et l'origine des côtés gauche/droit.

## 5. Nommage Python et évolution des schémas

- Modules, paquets, fonctions, variables et tests : `snake_case` ; types : `PascalCase` ; constantes : `UPPER_SNAKE_CASE`.
- Les champs quantitatifs portent leur unité ; les booléens expriment un état (`is_valid`, `drive_permit`) et les fonctions une action (`reset`, `update`, `build_*`).
- Les identifiants persistants sont stables, explicites et non réutilisés pour une autre entité après suppression.
- Les scripts d'expérience sont reproductibles, exposent leurs paramètres CLI, écrivent dans un dossier de résultats identifié et conservent une sortie JSON de synthèse avec paramètres, unités, version de schéma, checks et limites.
- Toute modification de nom ou d'unité d'un contrat partagé nécessite une migration coordonnée, une mise à jour des adaptateurs/consommateurs et des tests de compatibilité. Ne pas interpréter une conversion nécessaire comme un simple renommage.

## 6. Règles de frontière entre CAO et simulation

1. Les paramètres géométriques d'un constructeur CAO peuvent être en mm, mais le script doit déclarer explicitement cette unité (par exemple `P["units"] = "mm"`).
2. Les scènes de simulation et les modèles cinématiques/dynamiques utilisent les mètres ; les conversions CAO mm → simulation m sont explicites (`value_m = value_mm / 1000.0`).
3. Les meshes exportés doivent être accompagnés de leur unité d'export et d'un contrôle de dimensions englobantes avant insertion dans une scène. Une simple ouverture sans vérification d'échelle ne valide pas l'import.
4. Les repères et axes d'un asset exporté doivent être comparés à l'orientation attendue dans la scène ; toute rotation de correction est explicite et documentée.
5. Les dimensions d'un véhicule, d'un robot ou d'un capteur doivent référencer la variante, la source et le statut (mesuré, publié, dérivé, proxy ou hypothèse).
6. Ne pas confondre un axe d'affichage Blender/VTK avec un repère physique tant que le mapping n'a pas été écrit et testé.

## 7. Décisions encore ouvertes

Cette convention ne confirme pas :

- les origines mécaniques exactes des deux plateformes ou leur offset longitudinal/transversal ;
- les poses réelles des capteurs, leurs hauteurs, orientations et tolérances de montage ;
- la géométrie complète des véhicules et la définition de toutes les surfaces CAO ;
- les polarités moteur, signes encodeurs, mains de rouleaux réelles ou orientation électrique ;
- l'unité native et l'ordre des axes de tout asset tiers non documenté ;
- l'architecture de locomotion mécanique, qui reste bloquée dans `ROB-02`.

Les conventions logicielles ne remplacent donc ni l'architecture mécanique validée, ni la calibration de terrain, ni l'essai physique.

## 8. Références internes vérifiées

- `docs/project/specifications/sensor-coordinate-frames-v1.md` — repères plans des plateformes et capteurs.
- `docs/software/architecture/hardware-abstraction-and-io-contracts-v1.md` — unités des interfaces, horodatages monotones et exception de hauteur en mm.
- `src/mobility/mecanum_kinematics.py` et `src/mobility/odometry.py` — axes du corps, champs SI et lacet.
- `src/mobility/layout.py` et `src/hardware/contracts.py` — ordre des roues, plateformes et cassettes.
- `src/mobility/compact_v2_mecanum_geometry.py` — géométrie CAO en mm et enveloppes de cinématique en m.
- `cad/robot/builders/build_robot_compact_v2.py` — paramètres de construction et placement CAO en mm.
- `simulation/experiments/parking/simulate_tight_bay_parking_maneuver_v1.py` — `freejoint` MuJoCo et orientation quaternion `wxyz`.

**Décision :** adopter cette convention pour tout nouveau modèle, interface et livrable. Le document et le format des conventions sont considérés comme établis (`P0-03 = DONE`). Le mappage de toutes les poses matérielles et la migration de l'historique restent incrémentaux ; `PER-01` demeure `PARTIAL`.
