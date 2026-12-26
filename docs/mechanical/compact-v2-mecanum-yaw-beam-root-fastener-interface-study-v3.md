<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — raccord de racine du bras, variante 3

**Statut : `BEAM_ROOT_INTERFACE_SCREEN_BLOCKED` — étude de géométrie et de conditionnement uniquement.**

## Changements par rapport à V2

- Ajout d'un passage coaxial Ø10,4 mm à travers la platine intégrée et le moyeu tournant, pour l'axe proxy Ø10 mm. Le jeu radial géométrique nominal est de 0,2 mm.
- Remplacement du contrôle des tubes d'échappement par une distance entre leurs segments de ligne centrale schématique et la boîte orientée de chaque pièce du bras/platine.
- Remplacement du contrôle AABB des enveloppes rectangulaires par un test SAT entre la boîte orientée de la pièce et l'enveloppe rectangulaire monde.
- Les contrôles des 112 maillages, des 32+32 trous, des contacts de racine et des 120 interfaces sont conservés.

## Résultat de validation indépendante

- 112/112 maillages fermés, connexes et de volume positif.
- 120 interfaces vérifiées ; aucune intersection interdite, y compris entre le moyeu intégré et l'axe.
- 181 poses ; zéro collision AABB avec les 176 maillages Mecanum (jeu minimal 2,438 mm).
- Les tubes de l'échappement sont contrôlés par segment-vers-boîte orientée. Les enveloppes rectangulaires utilisent SAT.
- **Blocage restant :** 666 paires de contact/pénétration avec `front_engine_sump_guard`, toutes attribuées à cette seule enveloppe. Le pire cas est de 5,50 mm de pénétration SAT, à la pose 11, sur la platine avant `sx+1 sy-1`.

Cette dernière enveloppe est une boîte de conditionnement schématique, pas un relevé dimensionnel de la pièce OEM. Le résultat impose de déplacer/reconcevoir le module avant de considérer le dégagement sous caisse comme acceptable ; il ne permet pas de déclarer un conflit réel mesuré sur le véhicule.

## Limites

La géométrie du carter, les options OEM et les positions de sous-caisse restent à confirmer par mesures. Les roulements, la retenue axiale, le verrouillage de couple, les boulons, les matériaux, les tolérances, le chemin de charge et les efforts ne sont pas qualifiés. Aucun FEA, mouvement en charge, levage réel ou lancement de fabrication n'est autorisé.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.py
```
