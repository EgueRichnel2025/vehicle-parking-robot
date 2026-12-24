<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — interfaces des huit entraînements de traction

**Audit de départ :** `BLOCKED_AXLE_TO_HUB_CONTINUITY_AND_CONTROLLER_PACKAGING`  
**Variante construite :** `INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY`  
**Date de référence :** 24 décembre 2026.  
**Périmètre :** huit coins moteurs répartis sur les deux plateformes compact V2. Aucun choix de moteur, de rapport ou de palier n'est pris dans ce dossier.

## Défaut relevé dans le modèle compact V2 existant

L'inventaire natif identifie huit ensembles semblables, chacun constitué de cinq objets proxy : roue, moyeu, enveloppe de motoréducteur, enveloppe de contrôleur et essieu cylindrique.

| Élément du proxy | Dimensions nominales relevées |
|---|---:|
| Roue motrice cylindrique | Ø90 × 44 mm |
| Moyeu cylindrique plein | Ø38 × 8 mm |
| Essieu cylindrique | Ø22 × 46 mm |
| Enveloppe motoréducteur | 85 × 42 × 38 mm |
| Enveloppe contrôleur | 70 × 34 × 6 mm |

Sur les huit coins, l'extrémité de l'essieu s'arrête **31 mm avant la face intérieure du moyeu**. L'axe est coaxial dans les proxies, mais il n'existe ni continuité matière, ni alésage de moyeu, ni engagement d'essieu. Le carter motoréducteur est une boîte d'enveloppe qui touche le bout intérieur de l'essieu ; aucune sortie détaillée ni aucun palier de sortie n'est modélisé.

La roue et le moyeu sont deux cylindres pleins superposés dans la présentation. Aucun alésage traversant, clavette, cannelure ou dispositif de retenue n'apparaît. Le contrôleur actuel occupe aussi l'enveloppe qu'emprunterait un arbre continu hypothétique : l'écran AABB conservateur indique un recouvrement sur les huit coins.

Le constructeur compact V2 crée les boîtes de contrôleur et de motoréducteur par des primitives cubiques. Aucune référence catalogue de moteur de traction, aucune courbe couple-vitesse, aucun rapport de réduction ni aucune puissance n'est définie pour ces huit entraînements.

## Variante de continuité géométrique construite

La scène versionnée `compact_v2_platforms_drive_continuity_study_v1.blend` conserve l'assemblage véhicule/plateformes et remplace visuellement les cinq proxies d'origine sur chaque coin par :

- une roue annulaire Ø90, largeur 44 mm, alésage de scénario Ø38,2 mm ;
- un moyeu annulaire Ø38 × 8 mm, alésage de scénario Ø22,2 mm ;
- un arbre continu Ø22 × environ 98 mm, couvrant l'intervalle entre l'enveloppe du motoréducteur et la face externe du moyeu ;
- l'enveloppe motoréducteur générique conservée comme référence ;
- l'enveloppe contrôleur déplacée de 24 mm vers le tunnel central.

Les dégagements diamétraux nominaux roue/moyeu et moyeu/arbre sont de 0,2 mm dans cette scène. L'arbre pénètre de 13 mm dans l'enveloppe du motoréducteur et présente un engagement géométrique de 8 mm dans le moyeu. Après déplacement vers le tunnel, le contrôleur garde au moins 15 mm de dégagement axial AABB avec l'arbre. Les quarante objets sources (cinq par coin) restent présents dans une collection masquée de référence ; la scène d'origine n'est pas modifiée.

## Vérification indépendante après réouverture

Le validateur rouvre le `.blend`, recalcule les statistiques des maillages, les dimensions, les transformations miroir et les intersections Boolean Exact pour les paires roue/moyeu, moyeu/arbre et roue/arbre. Résultat :

- huit racines de sous-assemblage ; huit roues annulaires ; huit moyeux annulaires ; huit arbres continus ; huit enveloppes de motoréducteur et huit enveloppes contrôleur ;
- les 24 maillages roue/moyeu/arbre sont fermés, manifold, à volume positif et à composante connexe unique ;
- volume d'intersection exact maximal entre les trois paires contrôlées : **0 mm³** ;
- dégagement contrôleur/arbre AABB minimal après déplacement : **14,99998 mm** ;
- 40 objets proxy d'origine conservés masqués.

Le statut de validation porte uniquement sur cette construction géométrique. Il ne qualifie pas la liaison arbre/moyeu, le carter ou les appuis de palier.

## Limites qui restent ouvertes

1. Le carter motoréducteur est toujours un proxy plein. L'entrée de 13 mm de l'arbre dans son enveloppe n'est pas un palier de sortie, un joint, un rotor ou un accouplement défini.
2. Aucun palier de roue ou de support d'arbre n'est modélisé. Il faut définir le chemin de réaction latérale et radiale, les portées, l'entraxe des appuis et les interfaces avec les longerons.
3. Le moyeu et l'arbre n'ont ni clavette, ni cannelure, ni serrage, ni vis de pression, ni écrou, ni circlip. Le couple transmissible n'est pas établi.
4. Le déplacement de 24 mm du contrôleur est une solution de dégagement géométrique uniquement. Connecteurs, câbles, refroidissement, fixation et accessibilité de maintenance ne sont pas modélisés.
5. Les dégagements de 0,2 mm sont des valeurs de scénario ; aucun ajustement ISO, tolérance, dilatation, matériau, traitement, état de surface ou procédé n'est sélectionné.
6. Aucune référence de moteur, puissance, vitesse, couple, rapport de réduction, courant, tension, batterie, freinage ou cycle thermique n'est retenue. Aucun calcul de traction sous charges vérifiées n'est réalisé.
7. Aucun calcul d'arbre, roulement, moyeu, contact roue-sol, fatigue, FEA, essai physique ou autorisation de fabrication/levage n'est établi.

**Décision :** conserver cette variante comme base de discussion d'interface. Elle montre comment une continuité d'arbre pourrait occuper l'espace actuellement manquant sans collision géométrique avec le contrôleur déplacé ; elle ne sélectionne pas la conception finale.

## Fichiers et reproduction

- Audit source : `cad/robot/tools/audit_compact_v2_traction_drive_interfaces_v1.py`
- Constructeur de variante : `simulation/experiments/mechanical-design/build_compact_v2_traction_drive_continuity_study_v1.py`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_traction_drive_continuity_study_v1.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend`
- Rapports : `cad/reports/robot/compact_v2_traction_drive_interface_audit_v1.json`, `cad/reports/robot/compact_v2_traction_drive_continuity_study_v1.json`, `cad/reports/robot/compact_v2_traction_drive_continuity_study_v1_validation.json`
- Aperçu : `assets/renders/compact_v2_traction_drive_continuity_study_v1/drive_corner_front_positive_y.png`

```bash
blender -b -t 2 --python cad/robot/tools/audit_compact_v2_traction_drive_interfaces_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_traction_drive_continuity_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_traction_drive_continuity_study_v1.py
python3 -m pytest -q tests/test_compact_v2_traction_drive_interface_audit.py tests/test_compact_v2_traction_drive_continuity_study.py
```
