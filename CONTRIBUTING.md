<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Contribuer au projet

Merci de prendre le temps d'étudier le projet et de contribuer à son évolution. Ce dépôt est un projet d'ingénierie mêlant conception mécanique, CAO, commande, perception prévue, coordination multi-robots et simulation. Une contribution utile doit être compréhensible, vérifiable et traçable par les personnes qui reprendront le travail.

Ce guide décrit le fonctionnement actuel du dépôt. Il ne suppose pas que les briques encore planifiées sont déjà implémentées. Toute participation est également soumise au [Code de conduite](CODE_OF_CONDUCT.md), qui définit les règles de collaboration et de signalement.

## 1. Comprendre le projet avant de modifier le code

Commencer par lire :

1. [`README.md`](README.md) pour l'objectif, l'état courant, l'installation et la carte du dépôt ;
2. [`docs/software/architecture/STACKS_AND_BOUNDARIES.md`](docs/software/architecture/STACKS_AND_BOUNDARIES.md) pour les responsabilités des piles et les règles de dépendance ;
3. [`docs/project/project-task-register-v1.csv`](docs/project/project-task-register-v1.csv) pour les tâches, leur état, les preuves et les limites déjà identifiées ;
4. la documentation du sous-système concerné ainsi que les scripts et données qu'il utilise.

La matrice [`docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv`](docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv) est le relevé historique de la réorganisation du dépôt clôturée en décembre 2026. Elle sert de trace d'audit ; ce n'est pas une liste de tâches ouvertes.

Avant de commencer un changement conséquent, préciser le problème observé, le résultat attendu, les fichiers concernés, les critères d'acceptation et les moyens de vérification. Pour une correction ciblée, expliquer au minimum le comportement actuel, le comportement attendu et un moyen de reproduire le problème.

## 2. Préparer l'environnement

Le projet déclare Python `>=3.12,<3.15`. Vérifier la version utilisée :

```bash
python --version
```

Créer un environnement virtuel depuis la racine du dépôt et installer les dépendances de développement minimales :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Installer seulement les piles nécessaires au travail :

```bash
# CAO et visualisation
python -m pip install -r requirements-cad.txt

# Traitement de données de perception / caméra
python -m pip install -r requirements-perception.txt

# Physique et expériences MuJoCo
python -m pip install -r requirements-physics.txt
```

`requirements-dev.txt` installe l'ensemble des extras et peut être sensiblement plus lourd. Ne pas installer les dépendances du projet dans le Python système. Pour les travaux qui nécessitent une isolation fiable, créer un environnement virtuel propre, sans accès aux paquets système.

## 3. Organiser une contribution

- Travailler sur une branche dédiée plutôt que modifier directement `main`. Noms suggérés : `feature/<sujet>`, `fix/<sujet>` ou `docs/<sujet>`.
- Garder chaque changement aussi ciblé que possible. Séparer, par exemple, une correction de commande, une refonte CAO et une mise à jour documentaire lorsqu'elles peuvent être évaluées indépendamment.
- Respecter les frontières décrites dans le document d'architecture. Le cœur de commande ne doit pas dépendre de scripts CAO, de renderers, de MuJoCo ou d'un affichage graphique pour être importé.
- Ne pas créer de nouvelles abstractions ou de nouveaux modules vides sans besoin concret démontré.
- Préserver les chemins relatifs des ressources des modèles (notamment les ressources MJCF/XML) et vérifier les imports ainsi que les références documentaires lorsqu'un fichier est déplacé.
- Ne pas présenter comme implémentée une fonction qui n'existe encore que dans le registre des tâches ou dans l'architecture cible.

Les messages de commit peuvent suivre une convention simple et explicite, par exemple `feat(control): add lift interlock`, `fix(simulation): correct model path` ou `docs: clarify setup`. Un commit doit correspondre à un ensemble cohérent de changements et ne doit pas inclure des fichiers générés sans raison technique claire.

## 4. Vérifier les changements

Depuis la racine du dépôt, lancer au minimum :

```bash
python -m pytest -q
git diff --check
```

Ajouter ou adapter des tests pour tout nouveau comportement logiciel ou toute correction qui peut être testée automatiquement. Les tests doivent être reproductibles, autonomes autant que possible et ne pas dépendre d'un rendu graphique ou d'un accès matériel lorsqu'ils vérifient une logique pure.

À la date de rédaction, la suite automatisée est encore réduite : elle contient un seul test (`tests/test_package_boundaries.py`). Un test réussi ne constitue donc pas une validation complète du système. Pour les changements concernés, compléter ces vérifications par des contrôles ciblés : chargement des modèles, validation des fichiers de configuration, inspection des dimensions/unités, vérification de chemins ou comparaison avec les résultats de référence.

Décrire dans la proposition de modification les commandes réellement exécutées et leurs résultats. Indiquer explicitement les vérifications non faites, les dépendances indisponibles et les limites connues. Ne pas déclarer un test réussi s'il n'a pas été exécuté.

## 5. Précautions pour la CAO, la simulation et les médias

Avant d'exécuter un constructeur CAO, une expérience ou un renderer :

1. lire le script et identifier ses fichiers d'entrée, ses répertoires de sortie et ses effets de bord ;
2. vérifier si une sortie existante peut être remplacée, y compris les fichiers JSON, MJCF/XML, CSV, NPZ, meshes, images ou animations ;
3. préserver les résultats déjà présents et choisir une sortie distincte lorsque cela est possible ;
4. ne lancer que le calcul nécessaire à la vérification demandée.

Un contrôle de syntaxe, un test logiciel ou le chargement d'un modèle ne nécessite pas automatiquement de reconstruire la CAO, de lancer toute une simulation ou de produire un rendu.

Lorsqu'un résultat est ajouté, documenter au minimum le script et la configuration utilisés, les entrées pertinentes, les unités, les hypothèses, l'environnement logiciel et le chemin de sortie. Distinguer explicitement :

- les valeurs issues d'un calcul ou d'une simulation ;
- les observations faites sur un modèle CAO ou une visualisation ;
- les mesures réalisées sur un prototype physique ;
- les hypothèses et paramètres qui restent à confirmer.

Une simulation réussie ne prouve pas à elle seule la sécurité, la fabricabilité ou le bon fonctionnement physique du robot. Ne pas présenter un résultat simulé comme un essai réel. Ne pas ajouter de vidéo, d'animation ou de série de rendus à une contribution lorsqu'ils ne sont pas nécessaires à son objectif.

## 6. Documentation et traçabilité

Mettre à jour la documentation lorsque l'architecture, les commandes, les chemins, les paramètres, les interfaces ou les limites changent. Les instructions doivent fonctionner depuis la racine du dépôt et indiquer les dépendances requises.

Pour une expérience, consigner le contexte, la commande exécutée, les paramètres importants, les résultats, les erreurs éventuelles et les limites d'interprétation. Pour une modification de conception, préciser les unités, les références géométriques, les hypothèses et les critères de validation.

Ne pas effacer un résultat ou une observation simplement parce qu'une nouvelle version existe. Expliquer s'il s'agit d'un résultat remplacé, d'une variante, d'une expérience rejetée ou d'une donnée qui ne doit plus être utilisée.

## 7. Soumettre une contribution

Avant de proposer une contribution :

- vérifier que seuls les fichiers nécessaires sont concernés ;
- relire le diff complet et contrôler `git status` ;
- retirer les caches et fichiers temporaires non pertinents ;
- confirmer que les données et sorties antérieures n'ont pas été écrasées accidentellement ;
- fournir un résumé du problème et de la solution, les chemins modifiés, les commandes de validation et leurs résultats ;
- signaler les risques, hypothèses, limites et travaux restant à faire.

Une contribution est prête à être examinée lorsque son objectif est clair, que ses effets de bord sont identifiés, que les vérifications annoncées sont reproductibles et que la documentation permet à une autre personne de la reprendre.

Les signalements de bugs et les propositions de fonctionnalités peuvent être créés à partir des formulaires disponibles dans .github/ISSUE_TEMPLATE/. Les pull requests utilisent .github/pull_request_template.md. La CI .github/workflows/ci.yml vérifie les sources et exécute les tests sur Python 3.12, 3.13 et 3.14 lors des pull requests vers main et des mises à jour de main. Elle installe uniquement les dépendances minimales de développement : elle ne lance pas les expériences physiques, les simulations complètes ni les rendus CAO.

## 8. Licence et réutilisation

Aucun fichier `LICENSE` n'est actuellement présent à la racine du dépôt et le choix de licence n'est pas encore formalisé. Ce guide ne confère pas de licence de réutilisation. Ne pas supposer que le code, les modèles, les dessins, les images ou les données peuvent être copiés, redistribués ou exploités sur la base d'une licence open source qui n'a pas été ajoutée au dépôt. La politique de licence devra être décidée par le responsable du projet.

## Licences et provenance des contributions

Avant d'ajouter un fichier, vérifie la cartographie de [`LICENSES/README.md`](LICENSES/README.md).
N'applique pas la licence du code à une photographie, une référence constructeur,
un export CAO ou un résultat de simulation par simple proximité de dossier.
Ajoute ou conserve l'identifiant SPDX attendu uniquement si tu as les droits
nécessaires. Toute ressource tierce doit conserver sa provenance, ses notices
et ses restrictions. Une modification de périmètre de licence doit être
explicitement signalée dans la pull request.
