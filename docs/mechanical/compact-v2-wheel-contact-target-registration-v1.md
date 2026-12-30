<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Enregistrement des cibles de contact pneu — Compact V2, V1

**Date :** 30 décembre 2026  
**Scène :** `compact_v2_mecanum_arm_two_stage_contact_follow_study_v2`  
**Référence de patins :** prototype conforme V6 `wheel_contact_shoes_prototype_v6`  
**Décision :** `NOT_RELEASED` — enregistrement géométrique confirmé, contact chargé non qualifié.

## 1. Objectif

Après les dépistages d'interférences inter-modules et de dégagement au soubassement, cette étude vérifie la vraie correspondance des huit patins avec les quatre maillages de pneus présents dans la scène Blender. Elle reprend le prototype V6 et son rapport de validation, puis mesure la géométrie de la scène télescopique à la pose entièrement déployée (image 121).

La scène de production n'est pas reconstruite ni modifiée. Les huit rotors sont replacés à l'extrémité de leur loi de yaw (90°, levage 47 mm), et les animations Stage 1 / Stage 2 existantes sont évaluées à l'image 121.

## 2. Cible nominale issue du prototype V6

Le prototype V6 construit chaque face de caoutchouc en projetant une grille sur le maillage de pneu correspondant. Ses paramètres géométriques sont :

| Paramètre | Valeur nominale |
|---|---:|
| Empreinte projetée | **70 × 50 mm** |
| Centre longitudinal depuis l'axe de roue | **±100 mm** |
| Hauteur du centre au-dessus du repère route | **≈85 mm** |
| Jeu central pneu–caoutchouc | **2,0 mm** |
| Relief périphérique supplémentaire | **4,0 mm** |
| Épaisseur d'élastomère | 4 mm |
| Épaisseur du backing | 12 mm |

Le jeu de 2 mm est volontaire : le V6 est un prototype de géométrie sans pénétration dans le pneu. Il ne représente pas une compression d'élastomère sous charge.

## 3. Méthode de vérification

L'auditeur `audit_compact_v2_wheel_contact_target_registration_v1.py` :

1. ouvre la scène enregistrée et vérifie son hash avec le rapport du constructeur ;
2. applique la pose de référence entièrement déployée à l'image 121 ;
3. vérifie pour les huit modules les déplacements Stage 1 / Stage 2 de **96 mm / 286 mm** ;
4. vérifie que les 32 maillages de contact restent enfants du Stage 2 correspondant ;
5. construit les BVH des quatre pneus et des huit caoutchoucs ;
6. mesure la distance de chacun des 10 769 sommets de face à la surface de son pneu, calcule min / médiane / P95 / max et vérifie les intersections triangulaires ;
7. compare le pneu affecté aux trois autres pneus pour éliminer une erreur de correspondance ;
8. compare les centres projetés aux cibles V6 nominales.

Les quatre angles de repli précédemment examinés (30°, 45°, 75°, 90°) ont tous un biais additionnel nul à la pose déployée de 90°. Ils partagent donc cette même cible de contact finale ; leurs poses rangées et leurs trajectoires intermédiaires restent différentes.

## 4. Résultats mesurés dans la scène télescopique

Les huit patins sont correctement affectés : **deux patins par pneu**. Le pneu nommé est toujours de très loin le plus proche des quatre pneus possibles.

| Mesure sur les 8 patins | Valeur mesurée | Valeur V6 |
|---|---:|---:|
| Décalage longitudinal absolu du centre | 99,962–99,977 mm | 100 mm |
| Hauteur du centre | 84,918–84,931 mm | 84,92–84,93 mm |
| Jeu minimal de la face caoutchouc | 1,9998–2,0001 mm | 2,0 mm |
| Jeu P95 de la face caoutchouc | 5,7397–5,7401 mm | 5,74 mm |
| Jeu maximal de la face caoutchouc | 5,9999–6,0003 mm | 6,0 mm |
| Jeu minimal du backing | ≈6,0 mm | 6,0 mm |
| Paires de triangles en intersection avec le pneu | **0 pour les 8 patins** | 0 |

Les centres projetés sont sur le flanc intérieur des pneus, à environ **94,3 mm** (avant) et **94,8 mm** (arrière) du plan médian de chaque pneu. La distance radiale du centre d'axe à la cible dans le plan X–Z est d'environ **252,9 mm**.

### Tableau d'affectation

| Patin | Pneu cible | Décalage X | Hauteur du centre | Jeu minimal |
|---|---|---:|---:|---:|
| Front Left sx+1 | Avant gauche | +99,977 mm | 84,931 mm | 2,0001 mm |
| Front Left sx-1 | Avant gauche | −99,976 mm | 84,931 mm | 2,0001 mm |
| Front Right sx+1 | Avant droit | +99,977 mm | 84,931 mm | 2,0001 mm |
| Front Right sx-1 | Avant droit | −99,976 mm | 84,931 mm | 2,0001 mm |
| Rear Left sx+1 | Arrière gauche | +99,962 mm | 84,918 mm | 1,9998 mm |
| Rear Left sx-1 | Arrière gauche | −99,964 mm | 84,918 mm | 1,9998 mm |
| Rear Right sx+1 | Arrière droit | +99,963 mm | 84,918 mm | 1,9998 mm |
| Rear Right sx-1 | Arrière droit | −99,964 mm | 84,918 mm | 1,9998 mm |

Résultat : les correspondances gauche/droite et les positions longitudinales V6 sont cohérentes. Aucun décalage global des cibles de contact n'est indiqué par cette vérification.

## 5. Interprétation

Les déplacements d'angle de repli testés auparavant ne changent pas le point final de contact : le biais additionnel revient à zéro lorsque le pivot atteint 90°. La scène télescopique restaure donc les cibles nominales V6 à l'image 121 après la course complète de 286 mm.

Le jeu central de 2 mm ne doit pas être supprimé arbitrairement : il fait partie de la définition géométrique V6 et empêche l'intersection entre maillages au repos. La déformation du pneu, la compression du caoutchouc et la force de contact ne sont pas simulées. Il faut donc parler d'un **enregistrement de cible avec stand-off nominal**, pas d'un contact chargé démontré.

Le problème restant est maintenant plus ciblé : concevoir et qualifier la cinématique/structure qui amène les patins à ces cibles tout en évitant les collisions entre bras et en conservant les dégagements sous caisse. La position nominale des huit patins sur les pneus n'a pas besoin d'être redessinée sur la seule base des résultats de cette phase.

## 6. Limites et statut

- Les pneus sont les maillages idéalisés `195/65 R15` de la scène Blender ; ils ne sont pas un scan d'un pneu physique ou un modèle certifié de déformation.
- Le jeu de 2 mm et le relief de bord de 4 mm sont des réglages géométriques du prototype, pas des marges de compression calculées.
- Aucun effort, pression de contact, déformation d'élastomère, glissement, stabilité de levage, fatigue, attache ou transfert de charge n'est qualifié.
- Le contrôle est une comparaison statique à l'image 121 ; il ne qualifie pas les forces et jeux pendant le déploiement réel.
- L'audit de soubassement utilise encore 25 proxies estimés, pas le CAO OEM installé ou un relevé métrologique.

Le statut reste `NOT_RELEASED`. Aucun contact chargé, levage du véhicule, approbation structurelle ou lancement en fabrication n'est autorisé.

## 7. Reproductibilité

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_wheel_contact_target_registration_v1.py
python -m pytest -q tests/test_compact_v2_wheel_contact_target_registration_v1.py
```

Rapport : `cad/reports/robot/compact_v2_wheel_contact_target_registration_v1.json`.
