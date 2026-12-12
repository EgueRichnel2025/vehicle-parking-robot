<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# État de référence du dépôt — audit global, 11 décembre 2026

> **Rôle du document :** référence consolidée de la phase 1 avant toute restructuration. Il remplace comme état courant les anciens inventaires ponctuels, sans supprimer leur valeur historique.
>
> **Portée :** photographie locale du dépôt `vehicle-parking-robot` au 11 décembre 2026. Aucun fichier CAO, script de simulation, résultat numérique, média ou source applicative n’a été déplacé, renommé ou supprimé pendant l’audit.

## 1. Résumé exécutif

Le dépôt est un monorepo d’ingénierie déjà substantiel pour la conception mécanique et la simulation d’un système de deux plateformes robotisées prenant en charge les roues d’un véhicule. Il contient des études CAO, des exports de géométrie, des expériences MuJoCo, des résultats numériques, des animations techniques et une base de documentation.

Il n’est toutefois **pas encore un système robotique intégré ni un dépôt d’ingénierie prêt pour une équipe externe**. Le code applicatif reste concentré sur la supervision du levage; la coordination multi-robots, la navigation et la perception ne sont pas implémentées. Les expériences de simulation sont nombreuses mais restent majoritairement des unités d’étude distinctes. Les sources CAO natives paramétriques, la validation indépendante des formats 3D, une suite de tests substantielle et les fichiers de collaboration sont absents.

**Photographie de l’inventaire : 554 fichiers, 125,676,168 octets (119.85 Mio)**, hors `.git`, caches Python/pytest, environnements virtuels, `node_modules`, et hors les deux livrables du présent audit (exclus pour éviter une auto-référence dans le catalogue).

Le catalogue détaillé [`REPOSITORY_FILE_CATALOGUE_2026-12-11.csv`](REPOSITORY_FILE_CATALOGUE_2026-12-11.csv) énumère chaque fichier de cette photographie avec son chemin, son type, sa taille, son SHA-256, un rôle provisoire, un statut préliminaire, le générateur connu lorsqu’il est identifié et la portée exacte de la vérification.

## 2. Inventaire par domaine

| Domaine | Fichiers | Taille (Mio) |
|---|---:|---:|
| `assets/` | 183 | 87.21 |
| `cad/` | 87 | 17.90 |
| `docs/` | 49 | 1.42 |
| `logs/` | 2 | 0.22 |
| `simulation/` | 203 | 13.01 |
| `src/` | 10 | 0.01 |
| `tests/` | 2 | 0.00 |
| `video/` | 11 | 0.06 |
| **Racine** | 7 | 0.02 |

### Répartition par extension

| Extension | Nombre |
|---|---:|
| `.png` | 128 |
| `.py` | 92 |
| `.json` | 90 |
| `.md` | 49 |
| `.csv` | 49 |
| `.xml` | 30 |
| `.gltf` | 27 |
| `.jpg` | 23 |
| `[sans extension]` | 19 |
| `.obj` | 13 |
| `.npz` | 10 |
| `.gif` | 8 |
| `.svg` | 4 |
| `.stl` | 4 |
| `.txt` | 4 |
| `.mp4` | 1 |
| `.pdf` | 1 |
| `.toml` | 1 |
| `.log` | 1 |

Les dossiers `assets/` et `simulation/` concentrent la majorité des fichiers et ressources. `src/` et `tests/` restent petits : cela reflète l’écart entre la richesse des expérimentations CAO/simulation et la maturité du logiciel système intégré.

## 3. Cartographie fonctionnelle

### 3.1 `cad/` — conception géométrique

- **87 fichiers** : `cad/robot/` (67), `cad/vehicle/` (17), `cad/tools/` (1), `cad/lifting-mechanism/` (1) et `cad/tools/tools/view_model.py`.
- `cad/robot/` rassemble les générateurs du robot compact, les pivots, les transmissions double écrou, les modules de levage, les assemblages véhicule–robots, les rapports JSON et les exports.
- `cad/vehicle/` contient le modèle de référence de l’Elantra SE 2025, les outils de scène du soubassement, les variantes d’échappement, les paramètres du véhicule et les éléments de traçabilité OEM.
- Formats géométriques présents dans l’ensemble du dépôt CAO : 27 glTF, 4 STL et 13 OBJ. Aucun fichier STEP/STP, FCStd, IGES/IGS, F3D ou format natif paramétrique comparable n’a été trouvé.
- Les générateurs Python sont actuellement les sources de construction principales. Les exports glTF/STL/OBJ ne doivent pas être présentés comme des modèles CAO natifs éditables.
- Le catalogue précédent `CAD_ROBOT_CATALOGUE_2026-12-11.md` annonçait 64 fichiers directs et 25 glTF dans `cad/robot/`; l’état courant en compte 67 directement (hors cache) et 26 glTF. Il est donc un snapshot à actualiser, pas la source d’inventaire définitive.

**Niveau de preuve :** présence des fichiers, liens vers les générateurs lorsque identifiés et contrôles structurels; aucune certification de fabrication, de tolérances, de résistance, de fatigue ou de compatibilité véhicule réel n’est déduite.

### 3.2 `assets/` — références et médias

- 183 fichiers, environ 87.21 Mio.
- `assets/references/` : 18 fichiers de référence visuelle/documentaire. Les photographies aident à reconnaître des zones et familles de composants; elles ne sont pas des relevés métriques sans calibration et preuve de cote.
- `assets/technical-drawings/` : schémas SVG et leur générateur; ces schémas sont préliminaires et ne remplacent pas des plans de fabrication cotés.
- `assets/renders/` : 148 fichiers incluant rendus, planches, rapports JSON et sous-dossier `mechanical-validation/`. Certains éléments sont des images de debug/revue; leur statut individuel doit rester explicite.
- `assets/animations/` : 9 médias (8 GIF et 1 MP4). Ils visualisent des séquences ou états simulés, sans constituer une preuve expérimentale physique.
- `assets/videos/` : structure d’accueil de sorties vidéo, avec un sous-dossier de validation.

### 3.3 `simulation/` — expériences numériques

- 203 fichiers : `models/` 91, `results/` 99, `worlds/` 12, `scenarios/` 1.
- `simulation/models/` : 58 scripts Python, 26 modèles XML et 6 maillages OBJ, auxquels s’ajoutent les fichiers de maintien de répertoire.
- `simulation/worlds/` : 4 mondes XML et 7 maillages OBJ, plus `.gitkeep`.
- `simulation/results/` : 98 fichiers numériques conservés (39 CSV, 49 JSON, 10 NPZ) et un README. Les PNG intermédiaires avaient été retirés lors du nettoyage antérieur; les résultats numériques ont été préservés.
- `simulation/scenarios/` ne contient qu’un `.gitkeep` : aucun orchestrateur de scénario bout-en-bout n’est encore installé à cet emplacement.

**Contrôle de chargement :** 30/30 fichiers XML MuJoCo (26 dans `models/`, 4 dans `worlds/`) ont été chargés avec MuJoCo 4.1.0 depuis l’environnement virtuel historique du projet. Les 71 références de maillages ont été résolues en tenant compte du `meshdir` déclaré dans chaque XML. Une vérification naïve ignorant `meshdir` produit des faux positifs; elle ne doit pas être reprise comme preuve de dépendances manquantes.

Ce chargement vérifie que les modèles sont compilables par cette version de MuJoCo et que leurs références de maillages sont accessibles. Il ne prouve pas que les hypothèses physiques sont exactes, que les contacts sont réalistes, que le contrôleur est sûr ou que le système fonctionne sur matériel.

### 3.4 `src/` — logiciel applicatif

- 10 fichiers au total, dont 6 fichiers Python et 4 placeholders `.gitkeep`.
- `src/control/lift_supervisor.py` est la principale implémentation métier : machine d’états de levage, vérifications capteurs/charges, désynchronisation, verrouillage et mise en défaut.
- `src/coordination/`, `src/navigation/` et `src/perception/` contiennent les frontières de packages, pas encore les algorithmes système attendus.
- Les frontières de dépendances et les profils optionnels sont déjà décrits dans `docs/software/architecture/STACKS_AND_BOUNDARIES.md` et `pyproject.toml`. Il faut préserver ce travail : la restructuration doit être incrémentale, sans transformer les couches métier en dépendantes de la CAO ou du moteur physique.

### 3.5 `tests/` et qualité logicielle

- 2 fichiers, dont un seul test Python effectif : `tests/test_package_boundaries.py`.
- Le test vérifie que le superviseur de contrôle s’importe sans charger MuJoCo, VTK, OpenCV, NumPy ou Pillow.
- Résultat observé : `python3 -m pytest -q -p no:cacheprovider` → **1 passed**.
- 92 fichiers Python ont été analysés avec l’AST Python : **0 erreur de syntaxe**.
- Cette couverture n’évalue pas encore les transitions d’états, les interverrouillages, les calculs mécaniques, les modèles MuJoCo, la coordination ou les scénarios vidéo.

### 3.6 `docs/`, `logs/` et `video/`

- `docs/` : 49 fichiers, dont 39 Markdown et 6 CSV, avec spécifications, étude mécanique, recherche, décisions, roadmap, audits, catalogues et manifestes de nettoyage.
- `logs/` : journal d’ingénierie et trace d’activité locale; cette dernière est ignorée par Git.
- `video/` : 11 fichiers, dont 5 scripts Python, 5 JSON, un log. Il existe des scripts de rendu séparés et un constructeur du film maître; la disponibilité de toutes ses sources d’entrée doit être vérifiée avant exécution.

## 4. Statut logiciel et dépendances

- `pyproject.toml` déclare les extras `visualization`, `perception`, `physics`, `dev` et `all`; les fichiers `requirements-*.txt` pointent vers ces profils.
- L’environnement Python système ne contient pas MuJoCo. Le chargement des 30 XML a été réalisé avec `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, qui contient `mujoco-core` 4.1.0.
- La documentation des frontières précise que cet environnement historique utilise `include-system-site-packages = true` et n’est donc pas une isolation propre. La reproductibilité exige un nouvel environnement propre installé strictement depuis le profil documenté, puis une nouvelle campagne de chargement/test.
- Blender, FreeCAD, Assimp et `gltf-validator` n’étaient pas disponibles sur la machine pendant l’audit. La conformité glTF n’a donc pas été certifiée par un validateur indépendant ni contrôlée dans ces logiciels.
- Les 27 fichiers glTF examinés stockent leurs buffers géométriques et leurs images dans le fichier, sans référence externe de buffer/image manquante. Cela ne valide pas les unités, les axes, les matériaux ou la topologie mécanique.
- Un point de compatibilité de présentation est déjà signalé sur `vehicle_underbody_components_v1_1.gltf` : des valeurs alpha sans `alphaMode` explicite peuvent ne pas produire la transparence attendue selon glTF 2.0.

## 5. État de la documentation

Les informations historiques ne doivent pas être effacées lorsqu’elles expliquent une décision ou un rejet. En revanche, leur statut et leurs liens vers des ressources doivent être actualisés.

Constats prioritaires :

1. Le README racine présente encore l’étape de première maquette 3D comme état actuel, alors que des études plus avancées existent. Le contenu scientifique de certaines sections reste utile; il faut réécrire l’état du projet et indexer les livrables actifs.
2. `docs/project/repository/REPOSITORY_AUDIT_2026-12-11.md` est un inventaire ancien (avant plusieurs suppressions/nettoyages); il doit rester un historique, pas servir de métrique actuelle.
3. `docs/mechanical/cad/CAD_ROBOT_CATALOGUE_2026-12-11.md` et son CSV ne reflètent plus les nombres actuels dans `cad/robot/`.
4. Certains rapports historiques de la solution vidéo contiennent encore des chemins vers `ma validation/` ou supposent que l’ancienne quarantaine existe. Ces chemins sont à traiter comme historique, pas comme des dépendances actives. La quarantaine sœur n’existe plus.
5. Le registre `docs/project/project-task-register-v1.csv` contient 67 lignes de tâches : 1 `DONE`, 56 `TODO`, 3 `BLOCKED`, 3 `PARTIAL` et 4 `FUTURE_PHYSICAL`. Ce registre sous-représente le travail déjà accompli dans les études mécaniques et simulations, et doit être réconcilié avec les preuves réelles.
6. 14 liens Markdown locaux ont été détectés pendant le contrôle rapide; aucun n’était cassé. Ce contrôle est limité aux liens repérés par l’analyse, pas une validation éditoriale de tous les chemins en prose ou blocs de code.

## 6. Préparation à la collaboration

Les éléments suivants n’étaient pas présents à la date de la photographie :

| Élément | État |
|---|---|
| `CONTRIBUTING.md` | Absent |
| `CODE_OF_CONDUCT.md` | Absent |
| `LICENSE` | Absente |
| `.github/` et workflows CI | Absents |
| Modèles d’Issues / Pull Requests | Absents |
| Politique de sécurité / signalement | Absente |

Le dépôt GitHub est public, mais l’absence de licence signifie que les conditions de réutilisation ne sont pas encore définies explicitement. La licence doit faire l’objet d’une décision de propriété intellectuelle, pas d’un choix automatique.

## 7. État Git et précautions

- Branche : `main`.
- HEAD local : `d720654`; `origin/main` : `d720654`; aucune avance/retard observée.
- Avant l’ajout des livrables du présent audit : 11 fichiers suivis modifiés, 1 fichier suivi supprimé, 243 éléments non suivis; état local déjà sale.
- `git diff --check` : réussi avant création des livrables d’audit.
- Plusieurs changements locaux concernent des modèles et rapports CAO, le journal d’ingénierie, `.gitignore`, des scripts et des résultats. Ils ne doivent pas être remis à zéro, nettoyés, écrasés ou stashés par commodité.
- Aucun commit ni push n’a été effectué.

Le catalogue est une photographie SHA-256. Après toute modification, génération ou migration, il devra être régénéré pour représenter le nouvel état. Les deux livrables du présent audit ne sont pas inclus dans leur propre photographie afin d’éviter une référence circulaire.

## 8. Registre des risques et actions avant restructuration

| ID | Constat | Conséquence | Action requise avant/après migration |
|---|---|---|---|
| R-01 | README principal obsolète | Un nouveau contributeur comprend mal l’état réel | Refaire le README après validation de la roadmap et des preuves |
| R-02 | Sources CAO natives paramétriques absentes | Modèles difficiles à reprendre dans un bureau CAO externe | Définir un logiciel source et un format natif; ajouter des sources éditables progressivement |
| R-03 | Unités et repères glTF du pipeline historique | Risque d’échelle/orientation incorrecte dans des viewers | Stabiliser un contrat export (mètres, axe vertical Y glTF, conversions), valider sur un modèle pilote |
| R-04 | Validation glTF indépendante absente | Erreurs d’interopérabilité possibles | Installer/faire tourner validateur Khronos et tester dans un viewer indépendant |
| R-05 | Dépendance à l’environnement MuJoCo historique | Reproduction sur une autre machine non garantie | Créer un venv propre, épingler les dépendances et charger les 30 modèles |
| R-06 | Couverture de tests très faible | Régressions de comportement non détectées | Ajouter tests superviseur, modèles, scénarios, contrats et fixtures |
| R-07 | Coordination/navigation/perception non implémentées | Pas de comportement robotique complet | Définir interfaces et feuilles de route; implémenter selon dépendances du système |
| R-08 | Scénarios d’intégration absents dans `simulation/scenarios/` | Répétition manuelle d’expériences isolées | Concevoir un scénario bout-en-bout et un protocole de reset/replay |
| R-09 | Registre des tâches désynchronisé | Priorisation faussée | Réconcilier chaque tâche avec les preuves existantes et leur niveau de validation |
| R-10 | Documents historiques avec chemins supprimés | On peut prendre une référence ancienne pour un asset actif | Étiqueter historique, remplacer les liens actifs, conserver la traçabilité |
| R-11 | Pas de licence ni de cadre de contribution | Contributions et réutilisation juridiquement ambiguës | Décider la licence, puis ajouter les documents et workflows collaboratifs |
| R-12 | Working tree déjà très sale | Risque de perdre ou confondre des travaux | Geler une baseline locale, classer les changements Git avant les déplacements |

## 9. Décision d’architecture recommandée

Conserver le monorepo. Ne pas le scinder en dépôts séparés : les résultats numériques, rapports, géométries et scripts ont une forte dépendance de traçabilité entre domaines.

La phase 2 devra être menée par petits lots et conserver les chemins historiques tant que les consommateurs n’ont pas été identifiés. Priorité de migration : dossiers/documentation et fichiers à faible couplage d’abord; déplacements de modèles et ressources partagées seulement après analyse de dépendances et tests de non-régression.

Architecture cible à faire évoluer progressivement :

- `cad/vehicle/`, `cad/robot/`, puis `cad/assemblies/`, `cad/drawings/`, `cad/exports/` avec distinction explicite entre sources et exports.
- `assets/references/`, `assets/renders/`, `assets/diagrams/`, `assets/animations/`, avec une politique claire de publication des médias.
- `docs/project/`, `docs/mechanical/`, `docs/robotics/`, `docs/software/`, `docs/simulation/`, `docs/validation/`, `docs/decisions/`.
- `simulation/models/`, `simulation/worlds/`, `simulation/scenarios/`, `simulation/experiments/`, `simulation/results/`.
- `src/control/`, `src/coordination/`, `src/navigation/`, `src/perception/` et tests correspondants.
- `.github/`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` et licence après décision formelle.

Cette cible n’est pas un ordre de déplacer immédiatement chaque fichier. Chaque migration devra être précédée d’une carte des références (scripts, imports, XML, README, résultats) et suivie d’une validation.

## 10. Critères de sortie de phase 1

| Critère | Résultat |
|---|---|
| Comptage et répartition du dépôt local | Réalisé; photographie détaillée jointe |
| Cartographie des domaines et responsabilités | Réalisée au niveau domaine et famille; rôle de chaque fichier tracé dans le CSV |
| Scripts Python et syntaxe | 92 fichiers analysés, 0 erreur AST |
| Charge des modèles MuJoCo | 30/30 chargés dans MuJoCo 4.1.0 |
| Références de maillage des XML | 71/71 résolues avec `meshdir` |
| Suite de tests disponible | 1 test passé; couverture insuffisante mais quantifiée |
| État Git de départ consigné | Réalisé; changements locaux préexistants préservés |
| Risques avant restructuration | Réalisé; 12 risques suivis |

**Conclusion : phase 1 — audit global et inventaire — terminée au niveau nécessaire pour concevoir la phase 2.** Les statuts individuels « actif/historique/obsolète » du catalogue restent provisoires lorsqu’ils ne sont pas soutenus par une relation générateur/consommateur ou une validation dédiée. La prochaine phase peut concevoir l’architecture et la migration, mais ne doit pas commencer par des déplacements massifs.
