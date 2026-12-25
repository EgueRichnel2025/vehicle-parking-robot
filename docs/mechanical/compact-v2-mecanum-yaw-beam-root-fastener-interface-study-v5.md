<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — repositionnement des pivots avant, variante 5

**Statut : `REOPENED_CONSTANT_SECTION_FOUR_BOLT_ROOT_INTERFACE_SCREEN_PASSED_STUDY_ONLY`.** Validation géométrique uniquement ; aucun statut de qualification mécanique.

## Modifications

Les deux modules avant `sx+1` (côtés `sy-1` et `sy+1`) sont déplacés ensemble de **+100 mm suivant X véhicule**, avec leurs racines de pivot animées, chapes, tiges de guidage et vis de levage. La translation est appliquée aux courbes d'animation des pivots et chapes, pas uniquement à leur pose courante.

La variante conserve le passage coaxial Ø10,4 mm autour de l'axe Ø10 mm et le raccord de bras à quatre trous. Le déplacement est une hypothèse de conditionnement ; il doit être confronté aux dimensions réelles du véhicule et à l'intégration globale.

## Validation indépendante

- 7 contrôles sur 7 réussis.
- 112 maillages fermés, connexes et de volume positif.
- 120 interfaces vérifiées, sans intersection interdite.
- 32 trous de poutre et 32 trous de platine alignés.
- 181 poses sans collision AABB avec les 176 maillages Mecanum.
- 181 poses sans collision détectée avec les tubes de sous-caisse par distance segment/boîte orientée, ni avec les autres enveloppes de sous-caisse contrôlées.
- Jeux minimaux : **2,438 mm** côté entraînement et **4,500 mm** côté enveloppes sous caisse.

## Limites

Les enveloppes de sous-caisse sont des modèles schématiques ; elles ne remplacent pas un scan ou un relevé OEM. Les options d'échappement et le carter avant restent à confirmer. La translation peut affecter la portée vers les roues, les rails, les chemins de charge et la stabilité ; la validation ne constitue pas une analyse globale. Les roulements, retenues axiales, verrouillages, visseries, matériaux, tolérances, charges, fatigue et déformations ne sont pas qualifiés. Aucun FEA, mouvement en charge, levage réel ou lancement de fabrication n'est autorisé.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.py
```
