<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Vehicle Parking Robot

**Prototype numérique d’un système robotisé de prise en charge et de déplacement de véhicules.**
Dépôt d’ingénierie regroupant conception mécanique, géométrie 3D, commande, expériences de simulation et documentation technique.

> **Statut — 12 décembre 2026 :** plusieurs sous-systèmes disposent de modèles CAO, de scripts et d’expériences isolées. L’intégration complète des deux plateformes, du véhicule, de la mobilité, de la perception et de la navigation reste en développement. Le projet n’est pas un produit prêt à être déployé.

## 1. Objectif du projet

Étudier un système capable de déplacer un véhicule dans un parking sans lui demander d’effectuer lui-même sa manœuvre de stationnement. Le concept de travail repose sur **deux plateformes mobiles coordonnées** : l’une prend en charge les roues de l’essieu avant, l’autre celles de l’essieu arrière. Elles doivent s’approcher du véhicule, s’insérer sous lui, prendre appui sur les pneus, le soulever, le transporter puis le déposer à sa destination.

Le projet s’inspire fonctionnellement des robots de stationnement présentés par Hyundai WIA. Cette référence industrielle sert à guider l’étude ; elle ne signifie ni reproduction exacte du produit ni équivalence de performances.

La première cible est un **prototype numérique** permettant d’étudier la géométrie, les mécanismes, les commandes et les séquences opérationnelles. La fabrication, les essais avec un véhicule réel et toute qualification de sécurité sont hors du périmètre actuel.

## 2. État technique

Le dépôt contient actuellement :

- des générateurs CAO et des exports géométriques du robot, du véhicule et de leurs assemblages ;
- des études de soubassement et de dégagement, avec rapports de collision et hypothèses géométriques documentées ;
- des concepts de mécanismes de levage des pneus, de vis–écrou, de transmission et de rétraction ;
- un superviseur logiciel de levage et des expériences de commande/d’injection de défauts ;
- des modèles MuJoCo et des scripts d’expériences couvrant notamment le levage, le transport, la dépose, le retrait de plateformes et des scénarios de mission ;
- une documentation d’ingénierie, des résultats numériques et un journal des décisions et interventions.

### Ce qui n’est pas encore démontré

La présence d’un script, d’un modèle ou d’un résultat isolé ne signifie pas que la mission complète est intégrée ou validée. Restent notamment à consolider :

- l’architecture définitive et le modèle assemblé des deux plateformes ;
- la cinématique et la commande de mobilité des plateformes ;
- l’intégration bout en bout de la prise en charge, du levage et du transport ;
- la perception, la localisation, la planification et le suivi de trajectoire ;
- les comportements de sécurité et les scénarios de défaut à l’échelle du système complet.

Les géométries du véhicule et de son soubassement comportent encore des hypothèses. Les recouvrements, jeux et résultats numériques issus des modèles ne prouvent pas le passage réel sous un véhicule, la résistance des pièces, la stabilité d’un prototype ou sa sécurité. Les exports glTF/STL/OBJ sont des formats d’échange ou de visualisation ; ils ne doivent pas être confondus avec des plans de fabrication ou des sources CAO natives.

## 3. Organisation du dépôt

Le projet est conservé dans un **monorepo d’ingénierie** : les sources de conception, les modèles de simulation, les résultats et les preuves restent rapprochés pour préserver leur traçabilité.

| Répertoire | Responsabilité |
|---|---|
| `cad/robot/` | Générateurs, paramètres et outils de conception des robots et mécanismes. |
| `cad/vehicle/` | Modèle de référence, soubassement, mesures et études du véhicule. |
| `cad/exports/` | Exports géométriques du robot et du véhicule. |
| `cad/assemblies/` | Assemblages véhicule–robot et sous-systèmes intégrés. |
| `cad/reports/` | Rapports de géométrie, de collision et de dimensionnement. |
| `assets/` | Références, schémas, rendus et médias du projet. |
| `simulation/models/` | Modèles physiques et ressources associées, notamment MJCF. |
| `simulation/worlds/` | Scènes et environnements de simulation. |
| `simulation/scenarios/` | Configurations de scénarios et paramètres de mission. |
| `simulation/experiments/` | Scripts regroupés par domaine : `dynamics/`, `mechanical-design/`, `integration/`, `mission-scenarios/`, `scenes/` et `visualization/`. |
| `simulation/results/` | Résultats numériques et rapports issus des expériences. |
| `src/` | Modules Python du système : contrôle, coordination, navigation et perception. |
| `tests/` | Vérifications automatisées du dépôt. |
| `docs/` | Spécifications, documentation mécanique, architecture logicielle, validation et feuille de route. |
| `logs/` | Journal d’ingénierie et historique des travaux. |

Les dossiers `src/coordination/`, `src/navigation/` et `src/perception/` définissent actuellement des frontières de modules ; ils ne constituent pas encore des piles fonctionnelles complètes. L’implémentation active du cœur de commande se trouve notamment dans `src/control/lift_supervisor.py`.

## 4. Démarrer dans le dépôt

Le projet requiert **Python 3.12 ou supérieur, et inférieur à 3.15**. Les dépendances sont réparties en profils optionnels afin d’éviter d’installer les bibliothèques de simulation ou de visualisation pour travailler uniquement sur le cœur logiciel.

Depuis la racine du dépôt, créer un environnement de développement minimal :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Lancer les tests automatisés :

```bash
python -m pytest -q
```

### Installer une pile spécialisée

Dans un environnement virtuel séparé, installer uniquement les dépendances nécessaires :

```bash
# Physique multibody avec MuJoCo
python3 -m venv .venv-physics
source .venv-physics/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-physics.txt
```

```bash
# CAO et visualisation 3D
python3 -m venv .venv-cad
source .venv-cad/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-cad.txt
```

```bash
# Traitement d’images et perception
python3 -m venv .venv-perception
source .venv-perception/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-perception.txt
```

`requirements-dev.txt` installe l’ensemble des extras du projet ; il est plus lourd que l’environnement minimal. Éviter d’installer ces dépendances dans le Python système.

Pour afficher les options du visualiseur CAO sans lancer de génération :

```bash
python cad/tools/view_model.py --help
```

Les scripts de construction CAO et les expériences peuvent écrire ou remplacer des fichiers dans `cad/`, `simulation/models/`, `simulation/results/`, `assets/renders/` ou `assets/animations/`. Avant d’en lancer un, lire ses chemins d’entrée/sortie et vérifier les fichiers existants. Une simple vérification de syntaxe ou un test automatisé ne nécessite pas de reconstruire les modèles ni les médias.

## 5. Repères documentaires

| Sujet | Document |
|---|---|
| Exigences et cycle fonctionnel | [Spécification fonctionnelle](docs/project/specifications/functional-specification.md) |
| Feuille de route détaillée | [Roadmap de la démonstration complète](docs/project/PROJECT_ROADMAP_COMPLETE_DEMONSTRATION_V1.md) |
| Registre des tâches | [Registre de tâches — statuts, preuves et limites](docs/project/project-task-register-v1.csv) |
| Véhicule de référence | [Étude des véhicules candidats](docs/project/research/reference-vehicle-study.md) |
| Mécanismes de levage | [Conception du mécanisme de levage](docs/mechanical/wheel-lift-mechanism-design.md) |
| Dégagement sous caisse | [Étude du soubassement](docs/mechanical/underbody-clearance-study.md) |
| Catalogue des modèles robot | [Catalogue CAO du robot](docs/mechanical/cad/CAD_ROBOT_CATALOGUE_2026-12-11.md) |
| Architecture des piles logicielles | [Frontières et environnements logiciels](docs/software/architecture/STACKS_AND_BOUNDARIES.md) |
| Architecture et migration du dépôt | [Plan initial d’architecture (historique)](docs/REPOSITORY_ARCHITECTURE_TARGET_2026-12-11.md) · [État de migration fichier par fichier](docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv) |
| Déroulé de la démonstration | [Storyboard](docs/project/presentation/DEMO_STORYBOARD_V1.md) |
| Contribution au dépôt | [Guide de contribution](CONTRIBUTING.md) |
| Conduite et signalement | [Code de conduite](CODE_OF_CONDUCT.md) |

## 6. Travailler sur le projet

Avant de modifier un sous-système, consulter sa documentation, ses scripts de génération, ses dépendances et les résultats déjà présents. Pour garder le dépôt compréhensible et reproductible :

1. effectuer les changements par petits lots cohérents ;
2. préserver les résultats et les fichiers locaux qui ne font pas partie du changement ;
3. mettre à jour les chemins, imports, documentations et tests concernés ;
4. distinguer explicitement mesures documentées, hypothèses, résultats simulés et éléments non validés ;
5. consigner les décisions, problèmes rencontrés et validations dans le journal d’ingénierie.

Les essais logiciels et les simulations vérifient seulement les propriétés couvertes par leurs tests et leurs modèles. Ils ne remplacent pas une analyse de sécurité, des essais instrumentés ni une validation physique. Les rapports de bug et propositions de fonctionnalités utilisent les formulaires GitHub du dossier .github/ISSUE_TEMPLATE/; les pull requests disposent d'un modèle dédié et sont contrôlées par GitHub Actions sur Python 3.12 à 3.14.

## Licences et réutilisation

Le dépôt utilise plusieurs licences selon la nature des fichiers : Apache-2.0
pour le code et les modèles de simulation source, CERN-OHL-W-2.0 pour les
futures sources matérielles éligibles, et CC-BY-4.0 pour la documentation et
les schémas originaux explicitement marqués. Les photographies, références
industrielles, exports, rendus et résultats ne sont pas automatiquement
couverts. Consulter [`LICENSE`](LICENSE) et [`LICENSES/README.md`](LICENSES/README.md)
avant toute réutilisation.

Un audit des médias tiers et un registre de provenance sont disponibles dans [`l’audit des droits des ressources tierces`](docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md) et son [registre CSV](docs/project/repository/THIRD_PARTY_ASSET_REGISTER_2026-12-12.csv).
