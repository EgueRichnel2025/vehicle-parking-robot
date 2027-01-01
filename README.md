<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Vehicle Parking Robot

<p align="center">
  <strong>Étude d’un système robotisé capable de prendre en charge et de déplacer un véhicule dans un parking.</strong>
  <br>
  <em>Conception mécanique · CAO paramétrique · commande · simulation physique</em>
</p>

<p align="center">
  <a href="https://github.com/EgueRichnel2025/vehicle-parking-robot/actions/workflows/ci.yml">
    <img src="https://github.com/EgueRichnel2025/vehicle-parking-robot/actions/workflows/ci.yml/badge.svg?branch=main" alt="Python CI">
  </a>
  <img src="https://img.shields.io/badge/Python-3.12%20to%203.14-blue" alt="Python 3.12 to 3.14">
  <img src="https://img.shields.io/badge/Project-prototype%20num%C3%A9rique-orange" alt="Prototype numérique">
</p>

<p align="center">
  <img src="assets/renders/vehicle_two_robot_tread_lift_system_v1.png"
       alt="Assemblage CAO de concept : deux plateformes robotisées sous un véhicule, avec quatre modules de prise en charge des pneus"
       width="100%">
</p>

<p align="center">
  <em>Vue d’ensemble CAO du concept à deux robots et quatre modules de levage sous les pneus.</em>
</p>

> **État au 15 décembre 2026 — prototype numérique en développement.** Le dépôt regroupe plusieurs sous-systèmes conçus et étudiés séparément. L’intégration complète des deux plateformes, de leur mobilité, de la perception et de la navigation reste à réaliser. Aucun prototype physique n’est présenté comme construit ou qualifié.

## Le concept

Le système étudié repose sur **deux plateformes mobiles coordonnées** : l’une prend en charge les roues de l’essieu avant, l’autre celles de l’essieu arrière. Chaque roue est associée à un module de levage. Le but est de déplacer le véhicule sans lui demander d’effectuer lui-même sa manœuvre de stationnement.

Le concept mécanique représenté dans la vue d’ensemble comprend quatre modules de prise en charge des pneus. Chaque module est étudié autour de bras de support, de rouleaux, d’un chariot à coin synchronisé et de dispositifs de retenue et de verrouillage.

La séquence fonctionnelle envisagée est la suivante :

1. **Approche et alignement** des plateformes avec le véhicule.
2. **Insertion** des mécanismes sous les roues.
3. **Prise de contact et levage** contrôlé des pneus.
4. **Déplacement coordonné**, dépose du véhicule et retrait des plateformes.

Cette séquence décrit l’objectif d’ingénierie. Elle ne constitue pas la démonstration d’une mission complète déjà intégrée.

<p align="center">
  <img src="assets/renders/vehicle_lift_sequence_storyboard_v1.jpg"
       alt="Storyboard conceptuel de la séquence de prise en charge et de levage du véhicule"
       width="92%">
</p>
<p align="center">
  <em>Storyboard de scénario simulé — déploiement, contact, levage et verrouillage ; l’état READY autorise la translation dans ce scénario à une levée simulée de 40 mm.</em>
</p>

## Exploration mécanique

Les rendus ci-dessous donnent deux niveaux de lecture : la géométrie d’une plateforme compacte déployée et le détail d’un module de levage.

<table>
  <tr>
    <td width="50%" align="center">
      <img src="assets/renders/parking_robot_compact_v2_deployed_iso.png"
           alt="Vue isométrique d’une plateforme robotisée compacte déployée"
           width="100%">
      <strong>Plateforme compacte — V2</strong>
      <br>
      <sub>Configuration déployée du concept CAO.</sub>
    </td>
    <td width="50%" align="center">
      <img src="assets/renders/wheel_lift_module_exploded_v1.png"
           alt="Vue éclatée du module mécanique de levage d’une roue"
           width="100%">
      <strong>Module de levage</strong>
      <br>
      <sub>Vue éclatée d’inspection de la transmission et des composants.</sub>
    </td>
  </tr>
</table>

Les modèles CAO et leurs rapports associés sont répertoriés dans le [catalogue des modèles robot](docs/mechanical/cad/CAD_ROBOT_CATALOGUE_2026-12-11.md). Les études de mécanismes, de transmission et de dégagement sont documentées séparément dans les dossiers cad, docs/mechanical et simulation.

Le dernier dépistage du chariot vertical V5 est documenté dans [l’audit du chemin de charge et de la transmission](docs/mechanical/front-arm-v5-load-path-and-actuation-gate-v1.md) ; il écarte la paire de tiges Ø8 à entraxe 30 mm comme reprise du moment de service et définit les interfaces encore bloquantes. Le relevé CAO de la fixation au longeron et le [protocole de métrologie physique V5](docs/mechanical/front-arm-v5-chassis-interface-metrology-v1.md) détaillent ensuite l’empreinte réelle disponible et les données à relever avant de concevoir le berceau. Le [gate global de préparation mécanique V5](docs/mechanical/front-arm-v5-mechanical-readiness-gate-v1.md) agrège maintenant six portes de conception ; tant que les preuves physiques et les choix structuraux manquent, le système reste explicitement bloqué. Le [concept de chariot transversal Y100](docs/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.md) matérialise ensuite la traverse mobile, les deux montants et la transition de 8 mm, puis fait l’objet d’une réouverture et d’un balayage indépendant sur 412 poses ; il reste un comparateur de packaging sans chemin de charge approuvé.

## Commande et simulation

Le dépôt contient notamment :

- un superviseur logiciel de levage et des expériences d’injection de défauts ;
- des modèles physiques et des scènes MuJoCo ;
- des études isolées du contact roue–rouleaux, des hauteurs de levage, des efforts et des mécanismes de transmission ;
- des scénarios de mission qui explorent progressivement les étapes de transport, de dépose et de retrait.

Les résultats de simulation sont des résultats de modèles et d’expériences délimités par leurs hypothèses. Ils ne démontrent pas à eux seuls les performances d’un robot réel, la résistance des pièces ou la sécurité du système complet.

La revue de provenance et d’identité de chaque acteur glTF est préparée dans le [registre de revue sémantique et d’autorité des sources](docs/software/architecture/cad-gltf-semantic-review-register-v1.md). Ses 2 270 lignes sont initialisées comme non revues ; aucun nom de mesh ne vaut preuve physique et aucun objet n’est qualifié ou activé en collision.

## État du projet et limites connues

| Domaine | État actuel |
|---|---|
| Géométrie CAO du robot et du véhicule | Plusieurs modèles et exports disponibles ; hypothèses géométriques encore présentes. |
| Mécanismes de levage et de déploiement | Plusieurs concepts et études de sous-systèmes documentés. |
| Commande du levage | Superviseur logiciel et essais isolés disponibles. |
| Simulation physique | Modèles MuJoCo et expériences ciblées disponibles. |
| Intégration des deux plateformes | En développement ; intégration bout en bout non démontrée. |
| Mobilité, perception et navigation | Architecture et frontières de modules en cours de construction. |
| Prototype physique et sécurité | Non réalisés / non validés dans ce dépôt. |

**Ce que les rendus et simulations ne prouvent pas :**

- le passage réel des plateformes sous un véhicule ;
- la capacité de charge, la résistance à la fatigue ou la durée de vie des composants ;
- la stabilité du véhicule et des plateformes dans toutes les conditions ;
- la fiabilité de la coordination, de la perception ou de la navigation ;
- la conformité à des exigences de sécurité pour une utilisation réelle.

Les exports glTF, STL et OBJ sont des formats d’échange ou de visualisation. Ils ne doivent pas être assimilés à des plans de fabrication ou à des sources CAO natives. Les références photographiques et industrielles ont leur propre statut de droits ; voir l’audit indiqué dans la section Licences.

## Organisation du dépôt

Le projet est conservé dans un **monorepo d’ingénierie** afin de rapprocher les sources de conception, les modèles, les expériences, les résultats et leur documentation.

| Répertoire | Responsabilité |
|---|---|
| cad/ | Générateurs, modèles, exports, assemblages et rapports de conception. |
| src/ | Modules logiciels de contrôle, coordination, navigation et perception. |
| simulation/ | Modèles, mondes, scénarios, expériences et résultats MuJoCo. |
| assets/ | Rendus, diagrammes, animations et références du projet. |
| tests/ | Vérifications automatisées. |
| docs/ | Spécifications, conception mécanique, architecture et validation. |
| tools/ | Outils de développement et d’inspection. |
| logs/ | Journal d’ingénierie et historique des travaux. |

Les dossiers src/coordination/, src/navigation/ et src/perception/ définissent pour l’instant des frontières de modules ; ils ne représentent pas encore des piles fonctionnelles complètes. L’implémentation active du cœur de commande comprend notamment src/control/lift_supervisor.py.

## Démarrer dans le dépôt

Le projet requiert **Python 3.12 ou supérieur, et inférieur à 3.15**. Les dépendances sont réparties en profils optionnels pour éviter d’installer les bibliothèques de CAO, de simulation ou de perception lorsqu’elles ne sont pas nécessaires.

Créer un environnement de développement minimal depuis la racine :

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -e ".[dev]"

Lancer les tests :

    python -m pytest -q

### Installer une pile spécialisée

Dans un environnement virtuel séparé, installer uniquement les dépendances nécessaires :

    # Simulation physique avec MuJoCo
    python3 -m venv .venv-physics
    source .venv-physics/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements-physics.txt

    # CAO et visualisation 3D
    python3 -m venv .venv-cad
    source .venv-cad/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements-cad.txt

    # Traitement d’images et perception
    python3 -m venv .venv-perception
    source .venv-perception/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements-perception.txt

requirements-dev.txt installe l’ensemble des extras et est plus lourd que l’environnement minimal. Éviter d’installer ces dépendances dans le Python système.

Pour consulter les options du visualiseur CAO :

    python cad/tools/view_model.py --help

Les scripts de construction et les expériences peuvent écrire ou remplacer des fichiers dans cad/, simulation/, assets/ ou leurs sous-dossiers. Avant d’en lancer un, lire ses chemins d’entrée et de sortie et vérifier les fichiers existants.

## Documentation technique
- [Gate topologique et files de revue sémantique glTF](docs/software/architecture/cad-gltf-topology-review-gate-v1.md) — décision de revue sur les 2 354 acteurs, sans qualification ni activation des collisions.
- [Audit topologique des surfaces glTF](docs/software/architecture/cad-gltf-surface-topology-screen-v1.md) — écran diagnostique des 2 354 objets, sans qualification ni activation des collisions.
- [Dépistage phase-résolu de la charge des galets et de la flexion des axes Mecanum V3](docs/mechanical/compact-v2-mecanum-phase-aware-roller-pin-load-v1.md) — relie les 324 cas de contact MuJoCo à la géométrie V3 actuelle ; sensibilité statique, pas une validation structurelle.
- Écran corrigé de la référence Bosch Rexroth BSHP SNS taille 20 (axes A/B, longueur de course et interface de montage) : `docs/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.md`. Le dossier V1 est marqué obsolète.
- Extraction topologique du STEP de famille BSHP SNS taille 20 (face Y=0, motif M5 32 × 36 mm, transformation native→Y100) : `docs/mechanical/front-arm-v5-y100-bshp-size20-step-topology-v1.md`. Le STEP générique n’est pas une variante commandable et n’a pas été validé par un noyau B-Rep.
- Contrôle géométrique d’engagement des blocs de guidage Y100 sur les 36 mm de course : `docs/mechanical/front-arm-v5-y100-guide-engagement-screen-v1.md`.
- Revue fournisseur R1607/R1622 et exigences préliminaires anti-chute : compatibilité catalogue par taille et précision confirmée, orientation retournée non approuvée ; architecture anti-chute fonctionnelle non dimensionnée : docs/mechanical/front-arm-v5-y100-r1607-r1622-supplier-interface-review-v1.md et docs/mechanical/front-arm-v5-y100-fall-protection-requirements-v1.md.\n- Nouvelle piste Y100 R1607 monté par-dessous, avec face de montage R1622 inversée : écran packaging indépendant sans collision sur 412 poses, mais orientation fabricant et structure non approuvées : docs/mechanical/front-arm-v5-y100-r1607-reverse-face-adapter-v1.md et assets/diagrams/mechanical/front-arm-v5-y100-r1607-reverse-face-adapter-v1.svg.\n- Comparaison des ponts de support fixes Y100 : variantes pleine largeur et locale rejetées par collision avec les adaptateurs mobiles sur 412 poses : docs/mechanical/front-arm-v5-y100-bridge-architectures-v1.md et assets/diagrams/mechanical/front-arm-v5-y100-bridge-architectures-v1.svg.\n- Plan de relevé de la traverse porte-rails Y100 (capture différée, car aucun châssis physique n’est encore disponible) : `docs/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.md`.

| Sujet | Document |
|---|---|
| Exigences et cycle fonctionnel | [Spécification fonctionnelle](docs/project/specifications/functional-specification.md) |
| Feuille de route | [Roadmap de la démonstration complète](docs/project/PROJECT_ROADMAP_COMPLETE_DEMONSTRATION_V1.md) |
| Avancement détaillé | [Registre des tâches et preuves](docs/project/project-task-register-v1.csv) |
| Véhicule de référence | [Étude des véhicules candidats](docs/project/research/reference-vehicle-study.md) |
| Mécanismes de levage | [Conception du mécanisme de levage](docs/mechanical/wheel-lift-mechanism-design.md) |
| Retenue télescopique I1 | [Clôture d’étude V7/V8](docs/mechanical/front-arm-v8-phase-closeout-v1.md) · [Selle usinée et cordons en C — FEA explicite](docs/mechanical/front-arm-v8-machined-saddle-c-weld-study-v1.md) · [Sensibilité de maillage du joint soudé](docs/mechanical/front-arm-v8-explicit-weld-local-mesh-convergence-v1.md) · [Relevé métrologique RHS / selle / cordons](docs/mechanical/front-arm-v8-joint-metrology-input-v1.md) · [Contrôle de cohérence dimensionnelle](docs/mechanical/front-arm-v8-joint-geometry-consistency-v1.md) · [Préparation des profils CAO paramétriques](docs/mechanical/front-arm-v8-joint-parametric-geometry-v1.md) · [Visualisation CAO des profils mesurés](docs/mechanical/front-arm-v8-joint-profile-visualization-v1.md) · [Collecte et import des mesures](docs/mechanical/front-arm-v8-joint-metrology-capture-v1.md) · [Sensibilité au rayon extérieur RHS](docs/mechanical/front-arm-v8-corner-radius-sweep-v1.md) · [Famille CAO RHS / selle / cordons à coins arrondis](docs/mechanical/front-arm-v8-rounded-joint-family-v1.md) · [Écran FEM du joint arrondi et sensibilité des maillages](docs/mechanical/front-arm-v8-rounded-joint-fea-screen-v1.md) · [Trajectoire continue des cordons en C](docs/mechanical/front-arm-v8-c-weld-centerline-v1.md) · [Solides 3D des cordons continus](docs/mechanical/front-arm-v8-c-weld-sweep-v1.md) · [Assemblage complet et contrôle des interfaces](docs/mechanical/front-arm-v8-joint-assembly-interface-v1.md) · [Poches de dégagement des cordons continus](docs/mechanical/front-arm-v8-joint-relief-family-v1.md) · [Accès torche et séquence d’assemblage](docs/mechanical/front-arm-v8-relief-access-sequence-v1.md) · [Comparaison des architectures d’attache](docs/mechanical/front-arm-v8-attachment-architecture-family-v1.md) · [Détail pied de selle et balayage de cordons](docs/mechanical/front-arm-v8-toe-weld-detail-sweep-v1.md) · [Dépistage transfert de charge au pied et M5](docs/mechanical/front-arm-v8-toe-weld-transfer-screen-v1.md) · [Comparaison retours courts / oreilles externes](docs/mechanical/front-arm-v8-attachment-alternative-transfer-v1.md) · [Intégration globale conditionnelle Z25](docs/mechanical/front-arm-v8-z25-global-integration-v1.md) · [Relevé interface V5 / repère V8](docs/mechanical/front-arm-v5-v8-interface-registration-v1.md) · [Variantes d’interface racine V5](docs/mechanical/front-arm-v5-pivot-root-interface-family-v1.md) · [Audit de l’intégration racine / levage vertical V5](docs/mechanical/front-arm-v5-vertical-lift-root-integration-audit-v1.md) · [Chariot de levage vertical V5 — concept V1](docs/mechanical/front-arm-v5-vertical-lift-carriage-v1.md) · [Convergence FEM à quatre maillages](docs/mechanical/front-arm-v8-mesh-convergence-update-v2.md) · [Raffinement ciblé de la paroi RHS](docs/mechanical/front-arm-v8-rhs-wall-refinement-v3.md) |
| Interface châssis V5 | [Protocole métrologique](docs/mechanical/front-arm-v5-chassis-interface-metrology-v1.md) · [Extraction de l’enveloppe mesurée](docs/mechanical/front-arm-v5-measured-interface-envelope-v1.md) |
| Verrouillage vertical V5 | [Dépistage de l’architecture des verrous du chariot](docs/mechanical/front-arm-v5-lift-lock-architecture-screen-v1.md) |
| Guidages verticaux V5 | [Écran de packaging à grand entraxe](docs/mechanical/front-arm-v5-wide-guide-packaging-screen-v1.md) · [Schéma comparatif](assets/diagrams/mechanical/front-arm-v5-wide-guide-layout-screen-v1.svg) |
| Chariot transversal Y100 V5 | [Concept de packaging](docs/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.md) · [Schéma](assets/diagrams/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.svg) · [Validateur indépendant](simulation/experiments/mechanical-design/validate_front_arm_v5_y100_transverse_carriage_concept_v1.py) |
| Dégagement sous caisse | [Étude du soubassement](docs/mechanical/underbody-clearance-study.md) · [Écran synchronisé d’insertion et d’articulation — v1](docs/mechanical/dual-platform-underbody-synchronized-articulated-sweep-v1.md) · [Raffinement des bornes quasi nulles — v2](docs/mechanical/dual-platform-underbody-synchronized-articulated-sweep-v2.md) · [Suivi des patins V6 par le deuxième étage — v2](docs/mechanical/dual-platform-two-stage-contact-shoe-follow-v2.md) · [Audit d’enveloppe avec patins mobiles — v3](cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py) · [Rapport V3](cad/reports/vehicle/dual_platform_underbody_contact_follow_sweep_v3.json) · [Dépistage des intersections inter-modules — v1](docs/mechanical/compact-v2-intermodule-self-collision-screen-v1.md) · [Audit BVH](cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py) · [Rapport](cad/reports/robot/compact_v2_intermodule_self_collision_v1.json) · [Diagnostic correspondances patins/interférences — v1](docs/mechanical/compact-v2-contact-module-interference-diagnostics-v1.md) · [Analyseur](cad/vehicle/tools/analyze_compact_v2_contact_module_interference_v1.py) · [Rapport](cad/reports/robot/compact_v2_contact_module_interference_diagnostics_v1.json) · [Dépistage des angles de repli — V1](docs/mechanical/compact-v2-intra-platform-fold-candidate-screen-v1.md) · [Auditeur](cad/vehicle/tools/audit_compact_v2_intra_platform_fold_candidates_v1.py) · [Rapport](cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json) · [Dépistage contre le soubassement — V1](docs/mechanical/compact-v2-static-obstacle-fold-candidate-screen-v1.md) · [Auditeur V3](cad/vehicle/tools/audit_dual_platform_underbody_fold_candidates_v1.py) · [Rapport agrégé](cad/reports/vehicle/compact_v2_static_obstacle_fold_candidates_v1.json) · [Enregistrement des cibles pneu V6 — V1](docs/mechanical/compact-v2-wheel-contact-target-registration-v1.md) · [Auditeur](cad/vehicle/tools/audit_compact_v2_wheel_contact_target_registration_v1.py) · [Rapport](cad/reports/robot/compact_v2_wheel_contact_target_registration_v1.json) |
| Transition de repli V2 | [Dépistage du repli asymétrique et des intersections intermodules — V1](docs/mechanical/compact-v2-asymmetric-fold-transition-v1.md) · [Auditeur Blender](cad/vehicle/tools/audit_compact_v2_asymmetric_fold_transition_v1.py) · [Rapport](cad/reports/robot/compact_v2_asymmetric_fold_transition_v1.json) |
| Optimisation du repli V2 | [Biais asymétriques par module — dépistage intermodules et soubassement](docs/mechanical/compact-v2-fold-bias-optimization-v1.md) · [Auditeur combiné Blender](cad/vehicle/tools/audit_compact_v2_fold_bias_optimization_v1.py) · [Rapport combiné](cad/reports/robot/compact_v2_fold_bias_optimization_v1.json) · [Rapport soubassement](cad/reports/vehicle/compact_v2_fold_bias_optimization_underbody_v1.json) |
| Catalogue CAO | [Catalogue des modèles robot](docs/mechanical/cad/CAD_ROBOT_CATALOGUE_2026-12-11.md) |
| Architecture logicielle | [Frontières et environnements logiciels](docs/software/architecture/STACKS_AND_BOUNDARIES.md) |
| Migration du dépôt | [Matrice de migration fichier par fichier](docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv) |
| Déroulé de démonstration | [Storyboard](docs/project/presentation/DEMO_STORYBOARD_V1.md) |

## Contribuer

Les contributions doivent préserver la traçabilité entre hypothèses, modèles, résultats et validations. Avant de modifier un sous-système, consulter sa documentation, ses scripts de génération, ses dépendances et les résultats existants.

- [Guide de contribution](CONTRIBUTING.md)
- [Code de conduite](CODE_OF_CONDUCT.md)
- Formulaires d’issues et modèle de pull request dans .github/

Les changements logiciels sont contrôlés par GitHub Actions sur Python 3.12, 3.13 et 3.14.

## Licences et réutilisation

Le dépôt utilise plusieurs licences selon la nature des fichiers : Apache-2.0 pour le code et les modèles de simulation source, CERN-OHL-W-2.0 pour les futures sources matérielles éligibles, et CC-BY-4.0 pour la documentation et les schémas originaux explicitement marqués. Les photographies, références industrielles, exports, rendus et résultats ne sont pas automatiquement couverts.

Consulter [LICENSE](LICENSE) et [LICENSES/README.md](LICENSES/README.md) avant toute réutilisation. L’[audit des droits des ressources tierces](docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md) et son [registre de provenance](docs/project/repository/THIRD_PARTY_ASSET_REGISTER_2026-12-12.csv) précisent le statut des médias de référence.


- [Compact V2 mixed per-module fold-bias screen (72.5° / 75° / 85°)](docs/mechanical/compact-v2-fold-bias-optimization-mixed-72-5-75-85-v1.md) — sampled intermodule BVH and underbody proxy interval results; not a mechanical release.

- [Compact V2 staged stow transition](docs/mechanical/compact-v2-staged-stow-transition-v1.md) — post-retraction module reorientation, intermodule sample audit and underbody proxy interval screen; not an engineering release.\n\n- [Compact V2 Mecanum roller ground-contact screen](docs/mechanical/compact-v2-mecanum-roller-ground-contact-screen-v1.md) — MuJoCo per-roller normal-load distribution across a 40° phase sector; static proxy screen, not mechanical validation.\n