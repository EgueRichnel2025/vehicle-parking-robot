# Compact V2 — audit de la paire de plateformes et du calendrier des bras V1

**Statut :** `DUAL_PLATFORM_VISUAL_PAIR_AND_ARM_PROXY_TIMELINE_MATCHED_NOT_MISSION_SYNCHRONIZED`  
**Date :** 27 décembre 2026  
**Tâches liées :** `ROB-06` (deuxième plateforme), `ROB-07` (degrés de liberté et interférences), jalon Phase 2.

## 1. Scène contrôlée

L'audit réouvre indépendamment la copie de présentation qui contient la couche capteurs :

- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend`
- Rapport : `cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json`
- Générateur de rapport : `cad/robot/tools/audit_compact_v2_dual_platform_presentation_synchronization_v1.py`
- Tests : `tests/test_compact_v2_dual_platform_presentation_synchronization_audit_v1.py`

La scène source n'est pas modifiée.

## 2. Présence des deux bases

| Mesure | Plateforme avant | Plateforme arrière |
|---|---:|---:|
| Objets de base | 28 | 28 |
| Maillages de base | 28 | 28 |
| Centre longitudinal X | −1 360 mm | +1 360 mm |
| Enveloppe nominale relevée | 620 × 384 × 90 mm | 620 × 384 × 90 mm |
| Chaînes de bras proxies | 4 | 4 |
| Objets proxies de bras | 16 | 16 |
| Maillages de bras animés | 12 | 12 |
| Proxies visuels capteurs/câbles | 40 | 40 |

Les centres des deux bases sont espacés de 2 720 mm, comme les centres d'essieux repris du véhicule de référence dans cette scène. Quatre maillages pneus de référence (195/65 R15) sont présents.

## 3. Synchronisation de l'animation existante

Chaque bras proxy est représenté par quatre éléments : une Empty de pivot statique et trois maillages (poutre, coulisseau, patin). Les quatre pivots par plateforme ne portent pas de courbes d'animation dans cette scène.

Les 12 maillages animés de chaque plateforme possèdent sept temps de clé identiques : frames `1, 31, 76, 91, 106, 151, 181`. Les deux plateformes partagent donc le même calendrier d'animation des maillages proxies de bras dans le temps global de la scène. La réouverture indépendante confirme 12 actions par plateforme et une unique séquence temporelle commune par côté.

Ce résultat établit une synchronisation de présentation des bras proxies uniquement. Les bases elles-mêmes n'ont pas de courbes d'animation. Il n'existe pas dans cette scène de trajectoire d'insertion indépendante pour chacun des deux robots, de contrôleur de mission, d'échange entre contrôleurs ou de boucle de retour capteur.

## 4. Portée et limites de l'audit

L'audit vérifie les comptes d'objets, les stations d'essieu, les enveloppes AABB des deux bases, les quatre groupes de bras proxies par base, les temps de clé des maillages et la présence des couches visuelles capteurs. Il ne constitue pas une vérification de collisions exactes entre solides ni un balayage continu entre frames. Les bras V5 détaillés ne sont pas assemblés quatre fois dans ce `.blend` ; il s'agit toujours des proxies animés déjà identifiés dans l'audit de complétude.

Les points suivants restent ouverts :

- mouvement propre de chaque base (insertion, positionnement, retrait) et planification de trajectoire ;
- synchronisation de mission et contrôle distribué avec détection de désynchronisation ;
- mobilité réelle, entraînement des roues et retour codeur ;
- intégration complète de quatre mécanismes détaillés et de leurs attaches ;
- contact et pression pneu/patin, charges vérifiées, métrologie de structure hôte et interfaces mécaniques ;
- collisions continues/tolérances/jeux en mouvement réel et essais physiques.

**ROB-06 et ROB-07 restent `PARTIAL`.** L'existence d'une paire de bases et d'une animation proxy alignée n'autorise ni la fabrication, ni un déplacement chargé, ni le levage d'un véhicule.

## 5. Reproduction

```bash
/snap/bin/blender -b -t 2 --python cad/robot/tools/audit_compact_v2_dual_platform_presentation_synchronization_v1.py
python3 -m pytest -q tests/test_compact_v2_dual_platform_presentation_synchronization_audit_v1.py
```
