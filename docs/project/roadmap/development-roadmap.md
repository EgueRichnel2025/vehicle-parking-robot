<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Feuille de route — Vehicle Parking Robot

- Version : 0.1
- Créée le : 9 décembre 2026
- Périmètre : prototype numérique (CAO, code, simulation et vidéo)
- Statut : plan de travail initial

Ce document fixe l'ordre des travaux, les livrables attendus et les conditions de passage. Il doit être mis à jour au fur et à mesure de l'avancement.

## Principes de travail

1. Aller du besoin vers la conception, puis la simulation et la démonstration.
2. Distinguer systématiquement les données sourcées, les hypothèses et les résultats mesurés.
3. Comparer plusieurs solutions mécaniques avant de choisir.
4. Ne pas annoncer de capacité ou de performance sans calcul ni validation.
5. Documenter les décisions, essais, erreurs et corrections.
6. La simulation numérique ne vaut pas certification ni preuve de sécurité pour un véhicule réel.

## Vue d'ensemble

| Phase | Travail | Livrable | Condition de passage |
|---|---|---|---|
| 0 | Cadrage et organisation | Cahier des charges, feuille de route | Besoin et périmètre établis |
| 1 | Choix du véhicule de référence | Fiche véhicule et paramètres | Dimensions principales sourcées |
| 2 | Étude du soubassement | Enveloppe libre et zones interdites | Volume d'insertion défini |
| 3 | Implantation des deux plateformes | Schéma coté d'implantation | Position et accès aux roues cohérents |
| 4 | Prise en charge des pneus | Comparaison des concepts | Principe de contact choisi et justifié |
| 5 | Mécanisme de levage | Schéma cinématique | Course et points d'appui définis |
| 6 | Locomotion | Architecture de déplacement | Cinématique de déplacement définie |
| 7 | Pré-dimensionnement et sécurité | Notes de calcul préliminaires | Cas de charge et risques analysés |
| 8 | Modélisation CAO | Assemblages 3D | Interférences principales contrôlées |
| 9 | Environnement de simulation | Monde et modèles simulables | Robots et véhicule exécutables |
| 10 | Commande et coordination | Contrôleur et machines à états | Cycle nominal orchestré |
| 11 | Perception et navigation | Modules de perception et trajectoire | Approche et alignement testables |
| 12 | Tests numériques | Rapport de validation | Scénarios et défauts évalués |
| 13 | Vidéo 3D | Animation du cycle complet | Fonctionnement compréhensible |
| 14 | Documentation finale | Dossier et présentation | Projet reproductible et présentable |

## Phase 0 — Cadrage et organisation

Actions :
- Maintenir le cahier des charges fonctionnel.
- Conserver le journal d'ingénierie partageable.
- Conserver un journal local des interventions, ignoré par Git.
- Créer une fiche pour chaque décision technique importante.

Livrables :
- `docs/project/specifications/functional-specification.md`
- `docs/project/roadmap/development-roadmap.md`
- `logs/engineering-log.md`
- `logs/assistant-activity.local.md` (local uniquement, non suivi par Git)

État : cadrage initial réalisé ; feuille de route en cours d'ajout.

## Phase 1 — Choisir le véhicule de référence

Objectif : choisir un véhicule représentatif afin de disposer d'une géométrie cohérente. La première version ne cherchera pas à être compatible avec toutes les voitures.

Actions :
1. Comparer plusieurs catégories de véhicules (citadine, berline, SUV compact).
2. Choisir un modèle dont les dimensions sont publiquement documentées.
3. Relever longueur, largeur, hauteur, empattement, voies, masse, dimensions des pneus et diamètre des roues.
4. Rechercher la garde au sol et les informations disponibles sur le soubassement.
5. Identifier la source et la date de chaque donnée.
6. Marquer explicitement toute donnée inconnue ou estimée.

Livrables :
- `docs/project/research/reference-vehicle-study.md`
- `docs/project/specifications/vehicle-reference-parameters.md`

Condition de passage : les dimensions indispensables à l'étude géométrique sont sourcées ou identifiées comme hypothèses.

## Phase 2 — Étudier le soubassement et l'espace d'insertion

Actions :
1. Étudier le dégagement sous caisse.
2. Repérer les roues, suspensions, échappement, éléments bas et zones fragiles.
3. Déterminer les couloirs d'entrée et de sortie.
4. Définir les enveloppes maximales disponibles en hauteur, largeur et longueur.
5. Définir des marges géométriques pour éviter les collisions.

Livrable : `docs/mechanical/underbody-clearance-study.md`, accompagné d'un schéma d'enveloppe.

Condition de passage : un volume de passage exploitable est défini.

## Phase 3 — Définir l'implantation des deux plateformes

Actions :
1. Étudier l'architecture avant/arrière comme hypothèse initiale.
2. Positionner chaque plateforme par rapport aux essieux.
3. Vérifier l'accès aux roues et l'espace nécessaire aux mécanismes.
4. Étudier les trajectoires d'approche et de retrait.
5. Définir les repères du véhicule, des roues, des robots et du sol.

Livrable : `docs/software/architecture/robot-layout.md` et un schéma coté.

Condition de passage : les deux plateformes peuvent atteindre leurs zones de travail sans se gêner.

## Phase 4 — Comparer les mécanismes de prise en charge des pneus

Actions :
1. Étudier plusieurs concepts possibles : bras articulés, fourches, rouleaux ou autre mécanisme adapté.
2. Comparer encombrement, déploiement, géométrie de contact et rétraction.
3. Étudier le risque de glissement ou de contact avec la carrosserie.
4. Comparer les solutions selon des critères explicites.
5. Documenter la solution retenue et les concepts écartés.

Livrable : `docs/mechanical/wheel-engagement-concepts.md`, avec croquis cinématiques.

Condition de passage : un principe de prise en charge est sélectionné et techniquement justifié.

## Phase 5 — Étudier le mécanisme de levage

Actions :
1. Définir les zones de contact avec les pneus.
2. Comparer les principes possibles : vis, levier, came, vérin ou autre mécanisme.
3. Déterminer la course à partir du dégagement souhaité sous les pneus.
4. Étudier la cinématique, les butées et les risques de coincement.
5. Étudier la synchronisation des deux plateformes.
6. Définir le maintien de la charge et la descente contrôlée.

Livrable : `docs/mechanical/lifting-mechanism-study.md` et schéma cinématique.

Condition de passage : principe, degrés de liberté, course et positions critiques sont documentés.

## Phase 6 — Définir la locomotion

Actions :
1. Comparer les architectures de roues permettant les déplacements longitudinaux, latéraux et en rotation.
2. Étudier encombrement, stabilité, contrôle et synchronisation.
3. Définir les capteurs nécessaires à l'estimation du déplacement.
4. Définir des limites provisoires de vitesse et d'accélération après pré-dimensionnement.

Livrable : `docs/mechanical/locomotion-study.md`.

Condition de passage : l'architecture de locomotion est choisie et son modèle cinématique peut être établi.

## Phase 7 — Pré-dimensionnement et sécurité

Actions :
1. Définir les cas de charge et la répartition des efforts.
2. Estimer les efforts sur les contacts pneu/mécanisme.
3. Estimer les couples et efforts d'actionnement à partir d'hypothèses explicites.
4. Étudier centre de gravité, basculement et stabilité.
5. Analyser les défauts : coupure d'alimentation, perte de communication, levage dissymétrique, glissement et capteur incohérent.
6. Définir les réactions sûres à simuler.

Livrables : notes de calcul dans `docs/mechanical/calculations/` et `docs/software/architecture/safety-analysis.md`.

Condition de passage : les cas de charge et les principaux modes de défaillance sont documentés. Ces pré-études ne constituent pas une autorisation de levage réel.

## Phase 8 — Construire les modèles CAO

Actions :
1. Modéliser le véhicule simplifié et ses roues.
2. Modéliser le châssis d'une plateforme.
3. Modéliser la locomotion.
4. Modéliser le mécanisme de prise en charge.
5. Modéliser le levage et ses articulations.
6. Assembler les sous-ensembles.
7. Contrôler les collisions, jeux et courses.
8. Décliner la seconde plateforme si elle partage la même architecture.

Livrables : modèles natifs dans `cad/` et exports neutres si nécessaires.

Condition de passage : assemblages cohérents et absence d'interférence majeure connue.

## Phase 9 — Préparer l'environnement de simulation

Actions :
1. Choisir les outils selon les besoins et les capacités de la machine.
2. Construire le monde : sol, repères, véhicule et obstacles.
3. Importer les deux robots.
4. Définir articulations, limites et propriétés physiques.
5. Ajouter les capteurs simulés.
6. Vérifier le déplacement et le levage commandés.

Livrable : environnement et modèles dans `simulation/`.

Condition de passage : une scène reproductible charge le véhicule et les deux plateformes.

## Phase 10 — Développer la commande et la coordination

Actions :
1. Définir une machine à états pour chaque robot.
2. Définir la machine à états de la mission.
3. Définir les échanges entre plateformes.
4. Programmer approche, alignement, insertion et prise en charge.
5. Programmer levage coordonné et contrôle de hauteur.
6. Programmer transport, dépose et retrait.
7. Ajouter limites, temporisations et arrêts en cas de défaut.
8. Enregistrer les événements et les erreurs.

Livrable : modules dans `src/control/` et `src/coordination/`.

Condition de passage : le cycle nominal s'exécute et les défauts empêchent la poursuite dangereuse du scénario.

## Phase 11 — Développer perception et navigation

Actions :
1. Simuler la détection du véhicule et des roues.
2. Estimer les poses relatives.
3. Planifier l'approche et éviter les obstacles.
4. Corriger l'alignement avant l'insertion.
5. Mesurer l'effet du bruit et des erreurs de perception.

Livrable : modules dans `src/perception/` et `src/navigation/`.

Condition de passage : l'approche et l'alignement fonctionnent avec des données de perception simulées.

## Phase 12 — Vérifier et tester

Scénarios minimaux :
- Mission nominale complète.
- Véhicule décalé.
- Obstacle sur la trajectoire.
- Mauvais alignement d'une plateforme.
- Perte de communication.
- Levage non confirmé ou dissymétrique.
- Arrêt d'urgence.

Mesures :
- erreur d'alignement ;
- durée des étapes ;
- différence de hauteur entre les côtés ;
- inclinaison du véhicule ;
- erreur de synchronisation ;
- collisions détectées ;
- missions réussies et échouées.

Livrables : tests dans `tests/` et rapport `docs/validation/simulation-test-report.md`.

Condition de passage : scénarios reproductibles et résultats documentés, y compris les échecs.

## Phase 13 — Réaliser la vidéo 3D

Séquence à montrer :
1. Véhicule stationné et présentation des deux robots.
2. Approche des plateformes.
3. Insertion et alignement sous le véhicule.
4. Déploiement des mécanismes autour des pneus.
5. Levage coordonné.
6. Transport longitudinal puis latéral.
7. Dépose et retrait des plateformes.
8. Vue finale du système.

Livrables : rendus dans `assets/renders/` et vidéo dans `assets/videos/`.

Condition de passage : la vidéo correspond aux mécanismes et mouvements réellement présents dans le modèle.

## Phase 14 — Documenter et présenter

Actions :
- Finaliser le README et les documents d'architecture.
- Expliquer les choix techniques et les hypothèses.
- Présenter les résultats des simulations et leurs limites.
- Décrire les fonctions non réalisées.
- Préparer une présentation courte et la démonstration vidéo.

Livrables : dossier technique, vidéo et présentation finale.

Condition de passage : le projet est compréhensible, reproductible et présentable à un public technique.

## Règles de mise à jour

À chaque phase :
- indiquer son état (à faire, en cours, bloquée ou terminée) ;
- noter les dates de début et de fin ;
- lier les livrables créés ;
- enregistrer les décisions et solutions rejetées ;
- noter les blocages et les résultats de validation ;
- mettre à jour `logs/engineering-log.md` ;
- détailler les interventions dans le journal local `logs/assistant-activity.local.md`, qui ne doit jamais être commité.

## Prochaine action

Démarrer la **Phase 1 — Choix du véhicule de référence**. Le prochain livrable doit être une fiche véhicule sourcée, avec les dimensions nécessaires à l'étude du soubassement et à l'implantation des plateformes. Ne pas commencer la CAO détaillée des robots avant cette étude.

## Phase 1 — État au 9 décembre 2026

- [x] Comparaison initiale de trois candidats : Hyundai Elantra SE 2025, Toyota Corolla LE 2025, Honda Civic LX 2025.
- [x] Création d'une étude préliminaire avec sources et limites.
- [x] Création d'un registre provisoire de paramètres.
- [ ] Confirmer le candidat final, sa finition et son marché.
- [ ] Compléter la recherche du soubassement et des points de levage.
- [ ] Valider le jeu de paramètres qui servira à la CAO.

**Livrables :**
- `docs/project/research/reference-vehicle-study.md`
- `docs/project/specifications/vehicle-reference-parameters.md`

**Important :** le choix final n'est pas encore verrouillé.

## Phase 2 — État préliminaire au 9 décembre 2026

- [x] Consulter le manuel propriétaire pour identifier les points de cric.
- [x] Consulter la documentation de service pour les points de support du pont et le cache inférieur avant.
- [x] Examiner le catalogue de pièces pour les familles plancher, cache inférieur et ligne d'échappement.
- [x] Identifier les limites des photos d'inspection disponibles.
- [ ] Obtenir une vue de dessous d'une Elantra SE 2025 non accidentée et plusieurs angles.
- [ ] Relever les hauteurs et largeurs libres à partir d'un plan coté ou d'une source mesurée.
- [ ] Construire une enveloppe géométrique conservatrice du soubassement.
- [ ] Tester les trajectoires d'insertion des plateformes sur cette enveloppe.

**Livrable initial :** `docs/mechanical/underbody-clearance-study.md`.

La phase reste en cours : aucune enveloppe cotée de passage n'est encore validée.

## Jalon — trois vues géométriques préliminaires (9 décembre 2026)

- [x] Créer un schéma de dessous indiquant les familles d'obstacles et les points de cric.
- [x] Créer un profil latéral montrant la garde au sol minimale publiée, sans représenter une hauteur robot non validée.
- [x] Créer une vue supérieure d'implantation de principe : un robot au niveau de chaque essieu.
- [x] Documenter les écarts de dimension entre manuel propriétaire et page Hyundai USA.
- [ ] Obtenir une vue de dessous cotée ou des mesures de véhicule correspondant exactement à la finition retenue.
- [ ] Établir le volume interdit et les couloirs d'insertion réels.
- [ ] Valider l'encombrement et les trajectoires possibles avant la CAO robot.

**Livrable :** `docs/mechanical/geometric-envelope-preliminary.md`.

La Phase 2 reste ouverte. Les schémas ne démontrent pas encore la faisabilité de l'insertion.
