<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — interface de racine du bras, variante 2

**Statut : `BEAM_ROOT_INTERFACE_SCREEN_BLOCKED`** — étude de conditionnement uniquement.

## Modifications étudiées

- Déplacement du centre de poutre de X=65 à X=86 mm dans le repère local du rotor, afin de sortir la racine du volume du moyeu.
- Platine de raccord agrandie à 80 × 56 × 5 mm, centrée à X=28 mm, pour garder quatre trous de passage Ø5,5 mm aux coordonnées X=20/44 mm et Y=±15 mm autour de la racine.
- Passage vertical Ø16 mm dans la poutre et la platine pour la tige de guidage Ø12 mm qui traverse leur enveloppe sur les modules sy négatifs. Le jeu radial nominal de la géométrie est 2 mm.
- La section de poutre reste un proxy plein de 54 × 16 mm ; les perçages et la platine ne sont pas dimensionnés aux efforts.

## Résultat indépendant

Le validateur rouvre la scène et contrôle les maillages, les interfaces Boolean Exact, 181 poses contre les 176 maillages Mecanum et les enveloppes schématiques de sous-caisse. La variante demeure bloquée : la platine élargie rencontre encore l'enveloppe de l'échappement arrière, et la liaison moyeu-arbre conserve un recouvrement géométrique qui doit être résolu. Les jeux AABB côté entraînement ne remplacent pas un contrôle de tolérances ou de déformation.

Le rapport de validation contient les paires en défaut et les minimums mesurés. Ne pas considérer cette variante comme prête pour fabrication, mouvement en charge ou levage.

## Limites

Les roulements, la retenue axiale, le verrouillage de couple, les boulons, la précharge, les matériaux, les tolérances, le calcul de fatigue et le chemin de charge ne sont pas qualifiés. Aucun FEA, essai en charge, levage réel ou lancement de fabrication n'est autorisé.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.py
```
