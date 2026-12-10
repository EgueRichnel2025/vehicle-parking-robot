# Vehicle Parking Robot

Conception numérique d'un système robotique autonome capable de prendre en charge un véhicule par ses roues, de le soulever à l'aide de deux plateformes mobiles coordonnées, puis de le déplacer vers une destination.

Le projet porte sur la conception mécanique 3D, les algorithmes de commande, la simulation robotique et une vidéo de démonstration. La première version est entièrement numérique : aucune fabrication ni expérimentation sur véhicule réel n'est prévue.

## État du projet

**Étape actuelle :** première maquette 3D du véhicule, des robots déployés/rétractés et des enveloppes de risque du soubassement. Le robot rétracté v1 respecte une enveloppe maillée de 900 × 460 × 110 mm. Cinq recouvrements sont observés en projection avec les zones sous caisse, mais le calcul vertical reste une borne de 30 mm basée sur la garde au sol minimale de référence ; le passage réel n’est pas validé.

Documents principaux :
- [Cahier des charges fonctionnel](docs/specifications/functional-specification.md)
- [Feuille de route de développement](docs/roadmap/development-roadmap.md)
- [Étude préliminaire des véhicules candidats](docs/research/reference-vehicle-study.md)
- [Registre des paramètres du véhicule](docs/specifications/vehicle-reference-parameters.md)
- [Étude du soubassement](docs/mechanical-design/underbody-clearance-study.md)
- [Enveloppe géométrique préliminaire et trois vues](docs/mechanical-design/geometric-envelope-preliminary.md)
- [Référence du mécanisme Hyundai WIA](docs/research/hyundai-parking-robot-mechanism.md)

Les premiers schémas SVG se trouvent dans [assets/technical-drawings/](assets/technical-drawings/). Le premier véhicule 3D simplifié est généré dans `cad/vehicle/`. Les concepts de robots par essieu, en configuration déployée et rétractée, sont générés dans `cad/robot/`.

### Ouvrir les modèles 3D

Depuis la racine du dépôt :

```bash
python3 cad/robot/build_robot_retracted.py
python3 cad/vehicle/build_underbody_clearance_envelope.py
python3 cad/vehicle/build_underbody_component_scene_v1.py
python3 cad/view_model.py underbody-components
```

Dans le visualiseur : glisser pour tourner, molette pour zoomer, clic droit + glisser pour déplacer ; `1` vue isométrique, `2` vue de dessus, `3` vue latérale, `R` recadrer, `Q` quitter. Les choix `vehicle`, `robot`, `system`, `retracted`, `retracted-system`, `underbody`, `underbody-components` et `underbody-components-oem` ouvrent les différents exports glTF.

La scène `underbody` superpose les premières enveloppes qualitatives ; `underbody-components` affiche la géométrie détaillée ; `underbody-components-oem` ajoute une transparence liée à la compatibilité OEM de la variante SE 2.0L (confirmée, conditionnelle à l’usine/aux émissions, ou non confirmée comme pièce séparée). La ligne rouge indique la borne globale de garde au sol de 140 mm ; la ligne bleue indique le haut du robot à 110 mm. Le rapport trouve cinq recouvrements en vue de dessus. Aucun recouvrement vertical n'apparaît sous cette borne, mais les hauteurs locales des composants ne sont pas documentées : ce résultat n'est pas une validation réelle du passage.

Le véhicule de travail est une Hyundai Elantra SE 2025 (marché États-Unis). La page Hyundai USA spécifique à la finition indique une longueur d'environ 4 676 mm ; le manuel général donne 4 710 mm pour plusieurs modèles. La valeur spécifique SE est retenue provisoirement et l'écart documentaire reste tracé.

## Organisation du dépôt et séparation des stacks

Le dépôt reste un **monorepo**, mais les responsabilités logicielles et les dépendances
sont séparées. Les scripts et leurs chemins historiques sont conservés pour ne pas
casser les générations CAO et les simulations déjà documentées.

| Stack | Répertoire | Dépendances isolables |
|---|---|---|
| Contrôle / logique métier | `src/control/` | Bibliothèque standard Python |
| Coordination multi-robots | `src/coordination/` | À définir avec l'implémentation |
| Navigation / localisation | `src/navigation/` | À définir avec l'implémentation |
| Perception | `src/perception/` | `requirements-perception.txt` |
| CAO / visualisation 3D | `cad/`, `assets/` | `requirements-cad.txt` |
| Simulation déterministe | `simulation/` | Noyau Python ; rendu optionnel |
| Physique multibody | `simulation/models/` | `requirements-physics.txt` |
| Tests | `tests/` | `requirements-dev.txt` |
| Documentation et architecture | `docs/` | Aucune |

Les profils sont déclarés dans `pyproject.toml`. Les détails des frontières, du sens
des dépendances et des environnements sont décrits dans
[docs/architecture/STACKS_AND_BOUNDARIES.md](docs/architecture/STACKS_AND_BOUNDARIES.md).

### Installer une stack

Depuis la racine du dépôt, dans un environnement virtuel dédié :

```bash
python3 -m venv .venv-physics
source .venv-physics/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-physics.txt
```

Remplacer `physics` par `cad` ou `perception` pour installer uniquement le profil
correspondant. Pour l'environnement complet de développement, utiliser
`requirements-dev.txt`. Éviter d'installer ces dépendances dans le Python système.

`src/` est installable en mode editable (`python -m pip install -e .`) ; les extras
optionnels permettent de ne pas charger MuJoCo, VTK ou OpenCV pour exécuter la logique
de contrôle seule.

## Principes de travail

- Distinguer les données documentées, les hypothèses de conception et les résultats simulés.
- Justifier les choix mécaniques et logiciels.
- Documenter les décisions et conserver les résultats des tests.
- Ne pas présenter une simulation comme une validation de sécurité ou de capacité physique.

## Référence industrielle

Le projet s'inspire fonctionnellement du Parking Robot de Hyundai WIA :
- [Hyundai Motor Group — Parking Robot (20 octobre 2026)](https://www.hyundaimotorgroup.com/en/infographics/parking-robot-smarter-space-utilization-safer-parking-experience)
- [Hyundai WIA — Parking Robots](https://en.hyundai-wia.com/business/smart_factory04.asp)

## Journal local

Un journal détaillé des interventions peut être conservé localement dans `logs/assistant-activity.local.md`. Ce fichier est volontairement ignoré par Git et ne doit pas être ajouté au dépôt distant.


### Calibrer une photo du dessous du véhicule

Un outil de calibration et de numérisation XY est disponible :

```bash
python3 cad/vehicle/underbody_photo_calibrator.py
```

1. Ouvrir une photo de dessous quasi orthogonale où les quatre centres de roues sont visibles.
2. Cliquer les centres dans l'ordre demandé : avant gauche, avant droit, arrière gauche, arrière droit (gauche/droite du véhicule, pas de l'écran).
3. Calibrer le plan avec l'empattement et les voies de référence.
4. Numériser les zones sous caisse en polygones, les conduites en lignes et les points singuliers en points.
5. Saisir une cote Z uniquement si elle a été mesurée séparément ; l'outil ne déduit aucune hauteur depuis une seule photo.
6. Enregistrer le JSON, le CSV et l'image rectifiée dans `cad/vehicle/measurements/`.

Le résultat est une carte XY approximative. La projection par homographie est calibrée sur le plan des centres de roues ; les pièces situées à des hauteurs différentes peuvent présenter de la parallaxe. Une photo prise le plus perpendiculairement possible, avec peu de distorsion grand-angle, est indispensable. L'auto-test est disponible avec `--self-test`.

### Photographies de référence du soubassement

Des références visuelles récupérées sur des fiches d'inspection et de réparation sont classées dans `assets/references/underbody_photos/`. La planche `underbody_reference_contact_sheet.jpg` permet de les comparer ; le fichier `README.md` local décrit chaque source et ses limites. Une fiche Copart exacte Elantra SE 2025 répertorie une photo de soubassement, mais son original n'a pas pu être récupéré automatiquement. Les photos disponibles sont de finitions/années différentes ou des vues partielles : elles ne sont pas utilisées comme données métriques et aucune ne permet encore de calibrer la longueur complète du véhicule.


### Correspondance photo ↔ modèle de soubassement

Les références photo locales sont annotées dans `assets/references/underbody_photos/annotated/`. La planche `underbody_photo_to_cad_comparison_v1_1.jpg` compare trois vues de référence avec la scène CAO détaillée. La traçabilité composant/source est stockée dans `cad/vehicle/underbody_photo_component_evidence_v1.json` et reprise dans le rapport de collision.

Les photos corroborent des zones et familles de composants ; elles ne fournissent pas ici de coordonnées CAO. Les 25 composants conservent donc leurs positions et sections hypothétiques. Aucun recalage métrique ni aucune hauteur Z n'ont été déduits des perspectives.


### Références OEM de la variante SE 2.0L

La matrice `cad/vehicle/oem_fitment_2025_elantra_se_2.0_na.json` et son export CSV associent les 25 volumes du modèle à des références de pièces filtrées sur l'Elantra SE 2025 2.0L. Elle distingue les références compatibles, les restrictions de fabrication, les variantes d'émissions et les éléments non confirmés comme pièces séparées. Les références de pièces ne fournissent pas de coordonnées installées ni de hauteurs : elles ne recalibrent pas la géométrie. La scène `underbody-components-oem` visualise ce niveau de preuve par transparence. La version actuelle est v1.1 (glTF, rapport et trois rendus dédiés).


### Variantes de ligne d'échappement

Deux scènes séparées permettent de comparer les interprétations du catalogue SE 2.0L :

    python3 cad/vehicle/build_exhaust_option_variants.py
    python3 cad/view_model.py exhaust-with-rear-cat
    python3 cad/view_model.py exhaust-without-rear-cat

- exhaust-with-rear-cat : branche conceptuelle associée à la description 28600-AA600 « with rear catalytic converter ». Le canister optionnel est en magenta et sa position/dimension sont hypothétiques.
- exhaust-without-rear-cat : branche conceptuelle associée à la description 28650-AA600 « without rear catalytic converter ». La liaison centrale est représentée sans ce canister optionnel.

Les catalogues consultés ne concordent pas parfaitement sur la relation entre les références ; HyundaiPartsDeal décrit aussi 28650-AA600 comme un center muffler assembly pour Elantra 2024–2026. Les deux scènes sont donc des hypothèses de conception, pas une identification définitive de l'échappement du véhicule de référence. Un VIN ou le code d'émissions est nécessaire pour trancher. Les deux variantes sont dans cad/robot/, leurs rapports dans exhaust_variant_*_report_v1.json, et la planche comparative dans assets/references/exhaust_variants/exhaust_variants_comparison_v1.jpg.


### Comparaison des deux échappements avec les robots

Pour comparer les interactions des deux robots avec les deux options d'échappement et créer une enveloppe de conception prudente :

    python3 cad/vehicle/compare_exhaust_robot_clearance.py
    python3 cad/view_model.py exhaust-conservative-union

Le rapport JSON/CSV se trouve dans cad/robot/exhaust_robot_clearance_comparison_v1.*. La planche en projection XY est assets/references/exhaust_variants/exhaust_robot_clearance_comparison_v1.jpg. L'assemblage glTF union est cad/robot/vehicle_exhaust_conservative_union_v1.gltf.

Résultat dans la géométrie actuellement supposée :
- Robot avant : 9 recouvrements XY dans les deux variantes ; plus petit jeu AABB vertical = 37 mm, au cross-member arrière du sous-châssis avant.
- Robot arrière : 7 recouvrements avec catalyseur arrière, 5 sans ; plus petit jeu AABB vertical = 38 mm.
- Enveloppe union : 28 composants (les deux chemins d'échappement mutuellement exclusifs superposés), 9 recouvrements à l'avant et 8 à l'arrière.

La variante avec catalyseur est plus encombrée en projection autour du robot arrière ; elle ne réduit pas le jeu AABB minimal du scénario. Les 37/38 mm sont issus des hauteurs hypothétiques des pièces dans la CAO. La borne globale publiée de 139,7 mm donne une marge brute de 29,7 mm par rapport au robot haut de 110 mm. Aucun de ces calculs ne valide le passage réel, les jeux dynamiques ou les tolérances.

### Robot compact à châssis divisé — v2

Une deuxième architecture de robot rétracté est disponible :

    python3 cad/robot/build_robot_compact_v2.py
    python3 cad/view_model.py robot-compact-v2
    python3 cad/view_model.py robot-compact-v2-deployed
    python3 cad/view_model.py clearance-compact-v2

Le modèle v2 utilise deux longerons longitudinaux séparés, un tunnel central ouvert de 216 mm, quatre roues motrices de 90 mm et quatre bras qui se replient dans le châssis puis se déploient latéralement vers les flancs intérieurs des pneus.

Enveloppe mesurée sur le STL : 620 × 384 × 90 mm, contre 900 × 460 × 110 mm pour v1. Le robot avant présente 7 zones de recouvrement XY avec les composants de soubassement modélisés (contre 9 pour v1) ; le robot arrière en présente 6 (contre 8). Les jeux AABB minimaux calculés sont 65 mm à l'avant et 75 mm à l'arrière.

Le rapport robot_compact_v2_validation.json inclut les tests d'enveloppe, l'écran de collision par pièces et les limites du modèle. Les recouvrements internes AABB classifiés correspondent à des raccords/assemblages ; aucun recouvrement interne non classifié n'est signalé.

Réserve majeure : la garde au sol Hyundai publiée (139,7 mm) est une valeur minimale globale, pas une carte de passage. La marge brute de 49,7 mm avec un robot haut de 90 mm ne prouve donc pas le dégagement réel. Les hauteurs locales sous caisse restent hypothétiques. Les roues de 90 mm peuvent aussi pénaliser le franchissement des joints, seuils et irrégularités. Couple moteur, résistance, stabilité et contact sur les flancs des pneus ne sont pas encore dimensionnés/validés.


### Mécanisme de levage des pneus — v1

Le premier module de levage conceptuel est disponible :

    python3 cad/robot/build_tire_lift_mechanism_v1.py
    python3 cad/view_model.py wheel-lift-module-deployed
    python3 cad/view_model.py wheel-lift-module-raised
    python3 cad/view_model.py wheel-lift-system

Le pneu est repris sous la bande de roulement par six rouleaux (deux bras × trois rouleaux), pas par pincement du flanc. Un coin de 8° lève le chariot de 40 mm ; deux vis TR24×5 sont synchronisées par cassette. Une butée et une broche mécanique indépendante retiennent la roue/chariot.

Le pré-dimensionnement utilise le scénario 1 600 kg, 60/40 avant/arrière et un facteur dynamique 1,5 : roue avant 7,06 kN, bras le plus chargé 4,24 kN, contrainte équivalente 119,8 MPa et flèche 3,77 mm pour une section pleine supposée 70×45 mm en S355. Ces valeurs ne valident pas le bras télescopique réel ; elles ne couvrent pas les soudures, les assemblages, la fatigue, les roulements, le contact pneu ou la stabilité.

Voir docs/mechanical-design/wheel-lift-mechanism-design.md pour les équations, hypothèses et limites.

### Supervision et séquence de levage — v1

L'automate `src/control/lift_supervisor.py` coordonne les quatre cassettes (chaque paire de bras/vis est un axe appairé) et interdit le déplacement tant que les quatre verrous ne sont pas confirmés. La simulation déterministe `simulation/models/lift_sequence_model.py` produit un CSV temporel et un résumé JSON dans `simulation/results/`. Hypothèses de démonstration : pas 0,1 s, déploiement 3 s, contact ensuite, levée 40 mm à 5 mm/s, tolérance de synchronisation 1 mm. Les résultats valident la logique de séquence et les interverrouillages testés, pas la dynamique, la résistance mécanique ou la sécurité d'un prototype réel.

### Animation cinématique 3D du levage — v1

Le script `simulation/models/animate_tire_lift_v1.py` anime les deux robots et les quatre modules : déploiement, contact sous les pneus, levée de 40 mm, verrouillage et état READY. Résultats : `assets/animations/vehicle_lift_sequence_v1.gif`, storyboard, chronologie CSV et résumé JSON dans `simulation/results/`. Les deux lignes de rouleaux ont été repositionnées à X = ±220 mm après détection d'un chevauchement pneu/bras à ±140 mm. La carrosserie de l'animation est une enveloppe simplifiée; cette animation ne remplace pas un solveur de contact, une simulation multibody ou une validation structurelle.

### Surveillance et tests d'injection de défauts — v1

src/control/lift_supervisor.py vérifie maintenant l'écart de hauteur pendant la levée, la progression de chaque module, la plausibilité des capteurs, les charges, le contact et les verrous. En défaut, le déplacement est interdit, les axes sont arrêtés et les freins de maintien restent commandés. Les essais reproductibles sont dans simulation/models/lift_fault_injection_v1.py; résultats CSV/JSON dans simulation/results/ et graphe de diagnostic généré localement (les exports PNG complets restent sur le poste). Les seuils sont des hypothèses de simulation et non des valeurs qualifiées pour du matériel réel. Voir docs/mechanical-design/supervisory-control-fault-injection-v1.md.

### Simulation 3D pilotée par le superviseur — v1

Le script simulation/models/controller_driven_3d_v1.py relie dans une boucle unique la plante simulée, les capteurs, LiftSupervisor.update() et le rendu VTK par roue. Les hauteurs et verrous dessinés proviennent du même objet capteurs reçu par le contrôleur. Sept GIF (nominal et défauts) sont générés localement ; un extrait de défaut est conservé dans assets/animations/controller_driven_sensor_spike_FR_v1.gif. La galerie complète reste sur le poste ; les traces CSV/JSON sont versionnées dans simulation/results/. Cette boucle valide le couplage logiciel, pas la physique réelle ni la sécurité d'un appareil de levage. Voir docs/mechanical-design/controller-driven-3d-simulation-v1.md.


### Première simulation multibody avec contacts — MuJoCo v1

Le modèle simulation/models/quarter_car_lift_mujoco_v1.py simule une roue et un quart de véhicule avec gravité, suspension verticale, chariot de levage et six rouleaux libres en contact. À 1 ms de pas physique, le chariot atteint 39,144 mm sur 40 mm commandés ; les six contacts rouleaux–pneu restent actifs et le contact pneu–sol devient nul. La composante verticale des forces de contact équilibre le poids suspendu plus roue/porte-moyeu avec un écart de 0,36 N dans le modèle.

La configuration Python est isolée dans /home/richnel/.venvs/vehicle-parking-robot-mujoco sur le PC de développement. Dépendances reproductibles : requirements-physics.txt. Le modèle est volontairement limité à un quart de véhicule rigide et ne vaut pas validation du véhicule complet. Voir docs/mechanical-design/quarter-car-lift-mujoco-v1.md.


La simulation MuJoCo v1 exporte aussi la charge de chacun des six rouleaux : 952,97 N par rouleau dans le cas symétrique rigide. Ce partage uniforme est un résultat idéal du modèle, pas une hypothèse qualifiée pour un pneu réel. Un graphe dédié est généré localement (export PNG non versionné).


### Simulation physique vis TR24×5 + cale 8° — v1 (historique invalidé)

La première simulation est conservée pour la traçabilité, mais ses résultats de forces et de couples sont invalidés : les pistes des cales et les galets suiveurs pénétraient dans le volume du pneu. Ne pas utiliser les sorties v1 pour le dimensionnement. Voir la note d'historique dans docs/mechanical-design/tr24x5-wedge-mujoco-v1.md.

### Audit corrigé vis TR24×5 + cale 8° — v3

Le modèle simulation/models/wedge_screw_tr24_mujoco_v3.py place les deux pistes à Y = ±140 mm, hors de l'enveloppe du pneu, et vérifie qu'aucune interférence pneu–cale/galet/rouleau ne se produit. Il sépare la réaction de charge au joint de vis de l'effort du contrôleur de position et retire le ressort vertical artificiel afin de respecter l'hypothèse de charge rigide sans suspension.

Résultats : levée 39,879 mm, six contacts pneu–rouleaux, aucun contact pneu–sol en position haute, zéro interférence interdite, verrouillage avec dérive 0,0048 mm sous perturbation inverse de 150 N par cale, retour à −0,003 mm du niveau de sol. Dix contrôles automatiques passent. Le couple moyen de charge, corrigé du frottement de filetage supposé, est 0,699 N·m par vis ; le calcul statique indépendant donne 0,639 N·m (écart 9 %). La puissance mécanique moyenne estimée est 62,5 W pour la paire, sans valider encore le moteur ou le réducteur. Voir docs/mechanical-design/tr24x5-wedge-mujoco-v3-audit.md.


### Pré-dimensionnement moteur et transmission — v1

Le pré-dimensionnement par module de roue (deux vis TR24×5) est documenté dans docs/mechanical-design/motor-gearbox-sizing-v1.md. À partir de la charge corrigée v3, le besoin de conception provisoire est 3,86 N·m à la sortie pour la paire de vis, avec un profil qui atteint 640 tr/min. L'option de travail est un rapport 2:1, un moteur servo d'environ 500 W à 1 500 tr/min et une distribution mécanique synchronisée. Cette cible est conditionnelle : l'amortissement de charnière de 0,02 N·m·s/rad du MJCF n'est pas calibré et peut fortement modifier le besoin. Aucun moteur commercial n'est encore sélectionné.


### Protocole de mesure des pertes mécaniques — v1

Le protocole d'essai VP-TEST-01 sépare les pertes des paliers/joints, le frottement vis–écrou sous charge et les efforts des guidages. Il décrit le banc, l'instrumentation, les séquences d'essai, les répétitions et les critères d'exploitation : docs/mechanical-design/mechanical-loss-test-protocol-v1.md. Les fiches vierges se trouvent dans simulation/results/screw_friction_measurements_template_v1.csv et guide_friction_measurements_template_v1.csv. Après saisie des mesures, lancer simulation/models/analyze_mechanical_loss_tests_v1.py pour produire mechanical_loss_test_analysis_v1.json. Les modèles ne contiennent encore aucune mesure physique ; le script démarre donc en statut awaiting_measurements.


## Feuille de route vers la démonstration complète

Le plan de travail de référence est maintenant documenté dans :
- docs/PROJECT_ROADMAP_COMPLETE_DEMONSTRATION_V1.md : périmètre, état actuel, phases de travail, critères de fin, décisions encore ouvertes et validation physique future.
- docs/DEMO_STORYBOARD_V1.md : déroulé de la vidéo, du parking et de la tentative difficile jusqu'à l'insertion sous le véhicule, la prise des pneus, le transport coordonné et la dépose.
- docs/project-task-register-v1.csv : registre des tâches, priorités, dépendances et statuts.

La cible immédiate est une démonstration numérique complète. La fabrication et la validation physique sont explicitement reportées à la disponibilité du matériel. Les hypothèses et les éléments non validés doivent rester identifiés comme tels.
