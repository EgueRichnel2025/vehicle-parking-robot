<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan de masse du parking extérieur — A3 au 1:100

**Date :** 28 décembre 2026  
**Tâche :** `ENV-01`  
**Statut :** `DONE_FOR_SCALED_PARAMETRIC_REFERENCE_PLAN`

## 1. Livrable

Le plan vectoriel `simulation/results/parking_site_plan_scale_v1/parking_site_plan_a3_1_100_v1.svg` représente la scène de parking en A3 paysage avec dimensions physiques explicites de **420 × 297 mm** et échelle **1:100**.

La conversion utilisée est `10 mm sur le dessin = 1 m dans la scène`. Une barre de 10 m mesure exactement 100 mm sur la page. À l'impression, choisir « taille réelle » ou « 100 % » : ne pas utiliser « ajuster à la page », qui invaliderait l'échelle physique.

Le rapport machine-readable est `simulation/results/parking_site_plan_scale_v1/parking_site_plan_scale_audit_v1.json`.

## 2. Données représentées

| Élément | Paramètres de la scène |
|---|---:|
| Emprise du plan de parking | 21,20 × 21,50 m |
| Places | 14 au total, 13 occupées et 1 libre |
| Largeur / profondeur de place | 2,50 × 5,00 m |
| Pas entre places | 2,55 m |
| Allée de circulation | 6,00 m |
| Zone de prise en charge | `PICKUP_EAST_01`, 4,90 × 2,70 m |
| Zone destination | `DESTINATION_NORTH_CENTER_01`, 2,36 × 4,72 m |
| Trottoirs | cheminements nord et sud, limites issues de la scène |

Le document montre les empreintes de référence des véhicules stationnés, la pose initiale du véhicule de démonstration, les passages piétons, les cheminements, la végétation, les sources lumineuses, le mobilier et les deux zones de mission.

Depuis le 28 décembre 2026, les empreintes des treize véhicules voisins sont dessinées à partir des dimensions paramétriques propres à leur variante : cinq berlines, quatre compactes à hayon et quatre crossovers. Ces dimensions de démonstration ne proviennent pas d'une métrologie OEM ou terrain ; le plan ne certifie pas leurs enveloppes de collision.

Le trottoir sud a également été décalé vers Y = −10,62 m après l'audit des zones piétonnes. Son enveloppe dans la scène est maintenant [−11,34 ; −9,90] m, avec 0,10 m de séparation par rapport à la limite Y = −9,80 m de la rangée sud. Le plan SVG et son rapport d'échelle sont régénérés à partir de cette configuration.

## 3. Repère du plan

Le document conserve le repère local décrit dans `simulation/scenarios/parking_layout_v1.json` : origine au centre de la place cible, X dans le sens transversal de la rangée de places et Y depuis l'allée vers le trottoir arrière. Ce repère de site n'est pas une déclaration du repère mondial des robots ni une transformation TF de navigation.

L'emprise dessinée est celle de la dalle de parking paramétrique de la scène, X de −10,60 à +10,60 m et Y de −11,55 à +9,95 m. Les cotes ne sont pas des observations topographiques.

## 4. Génération et contrôles

Le plan est généré par `simulation/experiments/scenes/audit_parking_site_plan_scale_v1.py`, à partir de la configuration JSON et du MJCF existants. Il vérifie :

- le format A3 et l'échelle 1:100 ;
- l'ajustement de l'emprise dans la zone de dessin ;
- le compte des 14 places et l'unique place libre ;
- la présence des deux zones dans le MJCF ;
- l'intérieur de l'emprise pour les zones de prise en charge et destination ;
- la compilation MuJoCo et les quatre caméras de référence.

Huit contrôles passent. Les deux tests automatisés sont dans `tests/test_parking_site_plan_scale_v1.py`.

Reproduction :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/audit_parking_site_plan_scale_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_parking_site_plan_scale_v1.py
```

Le hash du SVG est enregistré dans le rapport d'audit, avec les hashes des deux sources d'entrée (configuration et scène MJCF) et la version de MuJoCo.

## 5. Limites d'utilisation

Ce plan est **un dessin de référence à l'échelle de la scène informatique**, pas un plan de géomètre ni un plan de génie civil approuvé. Les dimensions sont des paramètres de démonstration hérités des études du projet. Aucune visite ou mesure du site, aucune borne cadastrale, pente, drainage, réservation de réseaux, conformité PMR, voie incendie, rayon de giration normatif ni validation réglementaire locale n'a été relevé.

Les dimensions du véhicule sont une enveloppe de référence provisoire et non une CAO OEM complète. Le plan ne prouve pas le dégagement d'un robot réel, et il ne doit pas être utilisé pour construire, implanter, marquer un terrain ou commander un véhicule physique.

**Décision :** `ENV-01` passe à `DONE` pour la production d'un plan paramétrique explicite au 1:100. L'obtention d'un plan conforme à un terrain réel nécessite un relevé et une revue distincts.
