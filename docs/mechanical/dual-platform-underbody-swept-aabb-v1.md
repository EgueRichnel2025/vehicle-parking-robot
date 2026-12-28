<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Écran continu de translation des deux plateformes CAO sous caisse — v1

**Date :** 28 décembre 2026  
**Statut :** `CONTINUOUS_RIGID_TRANSLATION_SWEPT_AABB_SCREEN_PASSES_PROXY_ENVELOPES`  
**Tâches liées :** VEH-04, INT-02, P0-02, ROB-01, ROB-02, MOB-01

## 1. Objectif

Étendre l'écran statique des 508 maillages CAO à la translation longitudinale complète du scénario d'insertion archivé. Le calcul confronte les deux plateformes aux 25 composants de soubassement estimés, soit 12 700 paires robot–obstacle.

Le calcul utilise le repère candidat commun Rz(π) récupéré dans `dual_platform_base_frames_v1.json`. Il ne modifie ni ne sauvegarde la scène Blender source, les scènes MuJoCo, les rapports d'origine ou les trajectoires.

## 2. Trajectoire couverte

La fonction quintique `ease(u)=10u³−15u⁴+6u⁵` du scénario `simulate_underbody_insertion_v1.py` déplace les bases de leurs positions initiales vers les cibles d'essieu pendant l'intervalle d'insertion :

| Paramètre | Avant | Arrière |
|---|---:|---:|
| X initial du scénario | 9,90 m | 4,40 m |
| X cible | 8,51 m | 5,79 m |
| Translation relative à la pose CAO finale | +1,39 → 0 m | −1,39 → 0 m |

La monotonie est vérifiée sur 1 201 instants répartis sur les 12 secondes. Le lacet candidat, Y et Z sont maintenus constants. L'union des AABB aux deux extrémités contient donc l'AABB de chaque maillage pour toute translation intermédiaire de ce mouvement rigide.

## 3. Méthode et limites géométriques

Les 508 maillages de l'étude CAO sont affectés à leur plateforme par leur nom : 254 Front et 254 Rear. Pour chaque objet, son AABB monde est transformée par Rz(π), puis étendue sur toute la plage de translation X de sa plateforme. Les 25 obstacles conservent les composants alignés v2 : 15 tubes, 6 boîtes et 4 ellipsoïdes.

- **Tubes :** distance minimale segment d'axe–AABB balayée, moins le rayon proxy supposé.
- **Boîtes et ellipsoïdes :** distance entre l'AABB balayée et l'AABB de l'obstacle ; borne inférieure conservative.
- Une borne positive signifie que ces enveloppes ne se touchent pas dans le mouvement rigide étudié. Une borne nulle ou négative aurait été classée comme candidate non résolue, et non automatiquement comme collision physique.

Cette méthode est continue pour la translation rigide à lacet fixe des AABB de la géométrie CAO déployée. Ce n'est pas un calcul de volume balayé exact des maillages.

## 4. Résultats

| Indicateur | Résultat |
|---|---:|
| Maillages CAO | 508 (254 avant, 254 arrière) |
| Composants sous caisse proxy | 25 |
| Paires contrôlées | 12 700 |
| Bornes inférieures nulles ou négatives | **0** |
| Plus petite borne inférieure | **0,934278 mm** |
| Contrôles d'intégrité | 10/10 réussis |

Paire limitante :

- Maillage : `ARM_REACH_TELESCOPIC_SLIDER | Front | sx-1 sy+1`
- Obstacle : `front_right_lower_arm_outer`
- Forme : tube proxy
- Méthode : distance segment–AABB balayée moins rayon
- Borne inférieure : **0,934278 mm**

Minima par catégorie :

| Catégorie | Borne minimale |
|---|---:|
| Châssis de base | 95,389 mm |
| Transmission | 64,9999 mm |
| Roues Mecanum | 62,99997 mm |
| Rails et guides | 84,440 mm |
| Chemins de bras relevés | 6,500 mm |
| Élévateurs | 16,000 mm |
| Matériel yaw | 7,000 mm |
| Adaptateurs de racine | 4,500 mm |
| Reach et contact déployés | **0,934 mm** |

## 5. Interprétation

Pour le déplacement longitudinal rigide considéré, les AABB balayées des 508 maillages restent séparées des enveloppes des 25 composants proxy selon les bornes utilisées. Cette preuve est plus large que la pose statique : elle couvre la translation complète des plateformes, et pas seulement la position finale.

La faible borne de 0,934 mm ne constitue pas une marge de conception. Elle reste conditionnée aux enveloppes sous caisse estimées, aux AABB des maillages et à la pose candidate issue de la réconciliation CAO.

## 6. Exclusions explicites

- Les maillages CAO sont ceux d'une étude statique en configuration déployée. L'audit ne modélise pas le mouvement d'articulation des bras, leur rotation autour des pivots, la variation de longueur télescopique, le déplacement de l'élévateur ni les déformations des composants pendant le cycle.
- L'AABB est une enveloppe conservatrice ; le volume balayé exact de chaque maillage n'est pas calculé.
- Les composants de soubassement ne sont pas une CAO OEM mesurée ou une métrologie du véhicule réel.
- Suspension, charge, pneu déformé, irrégularité du sol, tolérances de fabrication, incertitudes de mesure, efforts, serrage et levage physique ne sont pas validés.

**Décision :** l'écran continu de translation rigide des AABB CAO passe pour les proxies présents. Il ne clôt pas le corridor d'insertion complet. `VEH-04` reste `BLOCKED`, `INT-02` reste `PARTIAL`, `ROB-02` et `MOB-01` restent `BLOCKED`, et `P0-02` / `ROB-01` restent `PARTIAL`. Aucune libération mécanique, fabrication ou opération chargée n'est autorisée.

## 7. Reproductibilité

- Script : `cad/vehicle/tools/audit_dual_platform_underbody_swept_aabb_v1.py`
- Rapport : `cad/reports/vehicle/dual_platform_underbody_swept_aabb_v1.json`
- Test : `tests/test_dual_platform_underbody_swept_aabb_v1.py`
- Scène CAO : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend`
- Scénario source : `simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py`
- Commande : `blender -b --python cad/vehicle/tools/audit_dual_platform_underbody_swept_aabb_v1.py`

