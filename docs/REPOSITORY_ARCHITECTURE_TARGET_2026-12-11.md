<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Architecture cible et plan de migration — Vehicle Parking Robot

**Date de conception initiale : 11 décembre 2026**
**Statut : document historique de conception de l’architecture cible.**
Cette version décrit l’arborescence proposée avant les déplacements. Depuis sa rédaction, les lots de migration ont été exécutés progressivement. Les chemins et compteurs de ce document sont donc un état de conception historique, et non un inventaire courant. Pour connaître l’état effectif fichier par fichier, consulter la [matrice de migration](REPOSITORY_MIGRATION_MAP_2026-12-11.csv).

## 1. Décision d’architecture

Conserver le dépôt sous forme de **monorepo d’ingénierie**. Les fichiers CAO, les modèles MJCF, les résultats, les rendus et leurs rapports sont étroitement liés; scinder maintenant le projet en dépôts séparés rendrait la provenance plus difficile à suivre.

L’architecture cible sépare quatre notions qui sont aujourd’hui souvent mélangées :

1. **Sources et générateurs** : scripts Python et paramètres qui construisent les géométries ou modèles.
2. **Exports** : géométries de visualisation ou d’échange (glTF, STL, OBJ). Ils ne sont pas présentés comme des sources CAO natives.
3. **Assemblages et modèles de simulation** : compositions système et définitions MJCF.
4. **Preuves et résultats** : rapports, CSV/JSON/NPZ, traces, vues de validation et décisions qui décrivent la méthode et les limites.

Les frontières déjà cohérentes (`src/`, `tests/`, `simulation/worlds/`, `simulation/results/`, `assets/references/`, `assets/animations/` et `video/`) seront conservées au début. Les mouvements proposés se concentrent sur les endroits où les responsabilités sont mélangées.

## 2. Arborescence cible proposée

```text
vehicle-parking-robot/
├── README.md
├── CONTRIBUTING.md                    # à créer après décision d’équipe
├── CODE_OF_CONDUCT.md                 # à créer
├── LICENSE                            # à décider explicitement
├── pyproject.toml
├── requirements-*.txt
├── .gitignore
├── .github/                           # modèles Issues/PR, workflows CI à créer
│
├── cad/
│   ├── vehicle/
│   │   ├── builders/                  # scripts de génération véhicule/soubassement
│   │   ├── tools/                     # calibration, annotation, comparaison
│   │   ├── specifications/            # paramètres véhicule et fitment OEM
│   │   └── references/                # correspondances et preuves véhicule
│   ├── robot/
│   │   ├── builders/                  # générateurs de pièces et sous-ensembles
│   │   ├── tools/                     # inspecteurs et outils de famille robot
│   │   ├── specifications/            # paramètres conceptuels
│   │   └── mechanisms/                # organisation par mécanisme
│   ├── assemblies/                    # assemblages véhicule–robots et sous-systèmes
│   ├── drawings/                      # futurs plans cotés et dessins de définition
│   ├── exports/
│   │   ├── robot/                     # glTF/STL et variantes de visualisation
│   │   └── vehicle/                   # exports du véhicule/soubassement/échappement
│   ├── reports/
│   │   ├── robot/                     # rapports de géométrie, validation, dimensionnement
│   │   └── vehicle/
│   └── tools/                         # viewer et convertisseurs de formats
│
├── assets/
│   ├── references/                    # sources visuelles/documentaires
│   ├── diagrams/                      # schémas préliminaires et diagrammes
│   ├── renders/                       # rendus curés pour revue
│   │   ├── reports/                   # QA JSON associés aux rendus
│   │   └── mechanical-validation/
│   ├── animations/                    # GIF/vidéos d’animations techniques
│   └── videos/                        # livrables vidéo exportés
│
├── docs/
│   ├── project/                       # vision, spécifications, roadmap, tâches, recherche
│   │   ├── repository/                # audits, catalogues, manifestes, politique de dépôt
│   │   └── presentation/              # storyboard et plan de film
│   ├── mechanical/                    # conception, calculs, mécanismes, fiches CAO
│   ├── robotics/                      # cinématique et coordination des plateformes (à développer)
│   ├── software/architecture/         # stacks, contrats et interfaces logicielles
│   ├── simulation/                    # protocoles et rapports de simulation
│   ├── validation/                    # protocoles, audits et limites de preuve
│   └── decisions/                     # décisions d’ingénierie
│
├── simulation/
│   ├── models/                        # MJCF, maillages et ressources de modèles
│   │   └── assets/
│   ├── worlds/                        # scènes MJCF et leurs assets relatifs
│   │   └── assets/
│   ├── scenarios/                     # paramètres/recettes de missions rejouables
│   ├── experiments/
│   │   ├── mechanical-design/          # audits, balayages et dimensionnement
│   │   ├── dynamics/                  # expériences multibody / physiques
│   │   ├── integration/               # intégration des sous-systèmes
│   │   ├── mission-scenarios/          # arrivée, approche, insertion, etc.
│   │   ├── scenes/                    # génération de mondes
│   │   └── visualization/              # renderers, animations, vues
│   └── results/                       # CSV/JSON/NPZ et rapports référençables
│
├── src/
│   ├── control/
│   ├── coordination/
│   ├── navigation/
│   └── perception/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── contracts/
├── logs/
├── tools/diagrams/                    # scripts de génération de diagrammes
└── video/                             # outils d’assemblage/rendu de la démonstration
```

Les dossiers `cad/drawings/`, `docs/robotics/`, `simulation/experiments/` et les sous-dossiers tests sont des destinations de structuration, pas des affirmations qu’un contenu validé y existe déjà. `cad/drawings/` devra accueillir les vrais plans cotés lorsqu’ils seront créés; les quatre SVG actuels sont des schémas préliminaires et seront rangés sous `assets/diagrams/`.

## 3. Règles de responsabilité

| Zone | Contient | Ne doit pas contenir |
|---|---|---|
| `cad/vehicle`, `cad/robot` | sources de génération, paramètres, outils propres à la famille | exports d’assemblage système non documentés |
| `cad/assemblies` | assemblages multi-pièces et intégrations véhicule–robot | scripts de simulation physique |
| `cad/exports` | exports glTF/STL/OBJ identifiables et traçables | source CAO native prétendue si elle n’existe pas |
| `cad/reports` | rapports issus d’un générateur ou d’un contrôle | sources de géométrie |
| `cad/drawings` | plans cotés, projections, tolérances et nomenclatures | planches purement décoratives |
| `assets/references` | documents et photos sources, provenance et limites | mesures supposées tirées de photos non calibrées |
| `assets/diagrams` | schémas de fonctionnement et architecture | plans de fabrication |
| `assets/renders` | rendus et vues de revue sélectionnés | données de simulation comme seule source de vérité |
| `simulation/models` | modèles MJCF et leurs dépendances maillées | scripts de production vidéo génériques |
| `simulation/experiments` | exécutions, audits, balayages, analyse et rendu des expériences | paramètres de mission génériques non versionnés |
| `simulation/worlds` | scènes MJCF et leurs assets relatifs | scénarios applicatifs non documentés |
| `simulation/scenarios` | configurations et recettes bout-en-bout | géométrie de base redondante |
| `simulation/results` | résultats bruts et synthèses traçables | images temporaires régénérables sans valeur d’archive |
| `src` | logique applicative indépendante des outils de conception | import du code CAO, des renderers ou de MuJoCo dans le cœur métier |

## 4. Conventions de nommage et de version

- Noms de fichiers en anglais, minuscules, `snake_case`.
- Les noms expriment système, composant et configuration; les unités sont explicites dans les paramètres ou noms lorsqu’elles évitent une ambiguïté (`height_40mm`).
- Utiliser des versions `v1`, `v2`, etc. uniquement lorsqu’une révision de conception est réellement distincte.
- Pour un export, conserver le lien vers son script source, ses paramètres et son rapport; préférer un manifeste/provenance à des copies manuelles.
- Les états (retracted, deployed, raised, exploded) sont des configurations, pas des numéros de révision.
- Les anciennes versions scientifiquement invalidées restent conservées avec un statut `historical_invalidated`; ne pas les effacer ni les présenter comme résultats courants.
- Les termes `final`, `new`, `test_final` et noms vagues ne doivent pas désigner des livrables pérennes.

## 5. Dépendances qui conditionnent la migration

### 5.1 Générateurs CAO

20 scripts CAO sur 21 déclarent une variable `ROOT` à partir de `Path(__file__).resolve().parents[...]` (le convertisseur glTF est l’exception). Les générateurs de `cad/robot/` et `cad/vehicle/` utilisent `parents[2]`; les déplacer dans `builders/` ou `tools/` ajoute un niveau. Le viewer, lui, utilise `parents[1]` et doit également être ajusté lors de son déplacement vers `cad/tools/`.

Les scripts écrivent et lisent des chemins explicites comme `cad/robot`, `cad/vehicle`, `assets/renders`, `docs/mechanical` et d’autres rapports. La séparation des exports/rapports exige donc de modifier les constantes d’entrée et de sortie des générateurs, les chemins dans les outils d’inspection et les liens des documents. Le viewer actuel contient une table de 20 alias vers des exports glTF : tous ces alias sont à reconfigurer après déplacement.

### 5.2 Expériences de simulation

57 scripts de simulation sur 58 déclarent `ROOT` via `Path(__file__).resolve().parents[2]`; `probe_robot_axle_views_v1.py` constitue une exception à examiner séparément. Les scripts déplacés sous `simulation/experiments/<domaine>/` auront un niveau supplémentaire : leur racine devra être recalculée. Plusieurs renderers ajoutent aussi `simulation/models` à `sys.path` pour réutiliser des modules; cette importation doit rester explicite après déplacement.

Les fichiers XML ne seront pas déplacés dans le premier lot. Leur `meshdir` est relatif au XML : les 30 modèles MuJoCo chargés à l’audit disposent de 71 références de maillages résolues. Garder `simulation/models/*.xml`, `simulation/worlds/*.xml` et leurs répertoires `assets/` en place permet d’éviter de casser ce contrat au moment où les scripts changent de répertoire.

### 5.3 Documentation et médias

Déplacer des documents modifie les liens Markdown relatifs et les chemins de scripts ou résultats mentionnés dans le texte. Les manifestes de nettoyage sont des archives : leurs colonnes `original_path` et chemins historiques doivent rester inchangées; seul leur index/point d’accès change.

Les scripts vidéo gardent `video/` et leur profondeur actuelle pour ne pas modifier leur `ROOT` dans la même opération. Le constructeur `build_demo_film_v3.py` a des entrées vidéo obligatoires sous `assets/animations/`; les éléments source absents doivent être reconstruits séparément avant d’attendre une exécution complète.

### 5.4 Génération de la configuration de scène

`simulation/experiments/scenes/build_parking_scene_v1.py` définit `simulation/scenarios/parking_layout_v1.json` comme **sortie** de son générateur : le script crée le dossier parent puis écrit la configuration après construction de la scène. Le fichier absent n’est donc pas une dépendance d’entrée manquante. Lors de sa migration vers `simulation/experiments/scenes/`, il faudra préserver ce chemin de sortie et vérifier que le JSON est bien régénéré.

## 6. Ordre recommandé des lots de migration

| Lot | Contenu | Pourquoi dans cet ordre | Contrôles bloquants |
|---|---|---|---|
| 0 | Baseline Git locale, inventaire SHA-256, copies de sauvegarde ciblées des fichiers déjà modifiés | Éviter de mélanger migration et travaux préexistants | État local consigné; aucun reset/clean/stash |
| 1 | Documentation `docs/` vers domaines project/mechanical/software/validation/decisions | Faible couplage exécutable; corriger les liens d’abord | Scanner liens Markdown, chemins en prose et index |
| 2 | `assets/technical-drawings` vers `assets/diagrams`; rapports de rendu vers `assets/renders/reports` | Séparer schémas, médias et rapports QA | Relancer générateur de schémas; vérifier sorties JSON |
| 3 | Sources/générateurs CAO vers `builders/` et `tools/`; exports vers `cad/exports`; assemblages vers `cad/assemblies`; rapports vers `cad/reports` | Mettre au clair les responsabilités CAO | Rebaser root, mettre à jour consommateur, comparer hash, ouvrir glTF, générer un pilote |
| 4 | Scripts `simulation/models/*.py` vers `simulation/experiments/<domaine>/` | Séparer les expériences de leur modèle physique | Rebaser root et imports; exécuter un cas par famille; charger 30 MJCF |
| 5 | Réconciliation README et registre de tâches avec le nouvel arbre | La documentation principale doit décrire les chemins stabilisés | Tous les liens/commandes vérifiés depuis la racine |
| 6 | Création des dossiers de spécialité/tests et index d’entrée par domaine | Accueil de futurs contributeurs | Tests et instructions par domaine |

Ne pas grouper les lots 3 et 4. Leur risque de régression est plus élevé. La migration doit être réalisée en sous-lots de 3 à 8 fichiers liés, jamais par déplacement massif non testé.

## 7. Conditions de sécurité pour toute opération de déplacement

1. Capturer `git status --short` et les SHA-256 des fichiers concernés juste avant le lot.
2. Ne jamais exécuter `git reset --hard`, `git clean`, `git checkout`, `git stash` ou une opération qui écrase les changements déjà présents.
3. Pour chaque lot, déplacer seulement les fichiers indiqués dans la matrice CSV; vérifier qu’aucun chemin destination n’existe déjà.
4. Mettre à jour toutes les références détectées : imports Python, `ROOT`, `sys.path`, chemins d’entrée/sortie, `meshdir`, viewer, Markdown, rapports et scripts vidéo.
5. Vérifier que les SHA-256 des données déplacées restent identiques (hors fichiers volontairement réécrits tels que README/configuration).
6. Rejouer compilation AST, tests, import boundaries, générateur ou simulation cible et chargement MuJoCo.
7. Comparer les résultats numériques avant/après sur le même scénario et documenter les écarts.
8. Ajouter une entrée au journal d’ingénierie et un rapport de migration par lot.
9. Ne commit/push qu’après revue explicite de la phase et en conservant tous les changements locaux préexistants.

## 8. Matrice fichier par fichier

La matrice [`REPOSITORY_MIGRATION_MAP_2026-12-11.csv`](REPOSITORY_MIGRATION_MAP_2026-12-11.csv) donne, pour chaque fichier présent au moment de la conception, le chemin actuel, la destination proposée, l’action, la priorité, la justification, les dépendances à corriger, les validations et les empreintes SHA-256.

- Fichiers inventoriés dans cette matrice : **556**.
- Actions : **{'KEEP_PATH': 349, 'KEEP_AND_REWRITE_CONTENT': 1, 'MOVE_WITH_REFERENCE_UPDATES': 153, 'MOVE_PLACEHOLDER': 1, 'MOVE_WITH_LINK_UPDATES': 51, 'MOVE_AFTER_REFERENCE_SCAN': 1}**.
- Priorités : **{'P3': 351, 'P1': 141, 'P2': 64}**.
- Collisions de chemins de destination détectées : **0**.

Les statuts et destinations sont une proposition d’architecture. Avant chaque lot, le mapping devra être recalculé depuis le working tree courant pour inclure les créations locales intervenues depuis cet instant. Le catalogue de phase 1 reste le snapshot de référence, pas une commande de déplacement automatisée.

## 9. Dossiers à créer sans déplacer les fichiers source immédiatement

`cad/assemblies/`, `cad/drawings/`, `cad/exports/`, `cad/reports/`, `assets/diagrams/`, `docs/project/`, `docs/mechanical/`, `docs/robotics/`, `docs/software/`, `docs/simulation/`, `docs/validation/`, `docs/decisions/`, `simulation/experiments/` et les sous-dossiers `tests/` seront créés au fur et à mesure des lots validés. Les dossiers vides n’ont pas à être créés en bloc avant que leur politique de contenu soit claire.

## 10. Décision de sortie de conception

La cible proposée est cohérente avec les domaines du projet, conserve le monorepo et réduit les couplages de chemin en maintenant les XML MuJoCo et leurs assets en place dans le premier cycle. Elle sépare les sources CAO, exports, assemblages et rapports; isole les scripts d’expériences des modèles; et donne à la documentation une structure fonctionnelle.

**La conception de la phase 2 est prête pour une migration contrôlée, mais aucun déplacement n’est autorisé par ce document seul.** Le premier lot d’exécution recommandé est la documentation, après contrôle des destinations et mise à jour complète des liens entrants/sortants.
