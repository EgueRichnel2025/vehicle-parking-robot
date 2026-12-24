<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — chemin de bras avec élévation temporaire du pivot

**Statut :** `REOPENED_181_FRAME_AABB_SCREEN_PASSED_STUDY_ONLY`  
**Rôle :** variante cinématique pour résoudre les collisions bras/roues détectées dans le chemin historique à faible hauteur. Ce n'est pas un mécanisme de pivot relevable dimensionné ou libéré.

## Principe de la variante

Le balayage précédent montrait que les bras à faible hauteur traversaient les roues Mecanum pendant le pivotement. La variante distincte `compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend` ajoute une course verticale abstraite de **47 mm au pivot**. Les bras sont levés lorsqu'ils sont encore repliés, pivotent au-dessus des roues, puis s'étendent vers le flanc du véhicule. Le pad passe ensuite de sa hauteur de transit à sa hauteur de contact. Pour le retour, le pad est récupéré, le télescope est rétracté, les bras se replient en position élevée, puis le pivot redescend.

La séquence échantillonnée comporte neuf poses de référence :

| Image | Pose | Pivot | Pad (centre Z / hauteur) |
|---:|---|---:|---:|
| 1 | Replié bas | 0 mm | 80 / 14 mm |
| 11 | Pivot et pad relevés | 47 mm | 113 / 34 mm |
| 51 | Pivotement terminé | 47 mm | 113 / 34 mm |
| 96 | Télescope sorti | 47 mm | 113 / 34 mm |
| 111 | Pad abaissé vers le flanc | 47 mm | 80 / 40 mm |
| 126 | Pad récupéré | 47 mm | 113 / 34 mm |
| 166 | Télescope rentré | 47 mm | 113 / 34 mm |
| 176 | Bras repliés en hauteur | 47 mm | 113 / 34 mm |
| 181 | Replié bas | 0 mm | 80 / 14 mm |

Les huit bras possèdent chacun quatre proxies animés : poutre extérieure, coulisseau télescopique, pad et liaison verticale de bout. Huit repères de pivot conservent la course de 47 mm comme donnée cinématique.

## Validation après réouverture

Le validateur rouvre la scène, réévalue toutes les transformations animées et contrôle chaque image de la séquence :

- 181 images échantillonnées ;
- 176 maillages d'entraînement comparés aux 32 maillages mobiles des bras ;
- 0 paire AABB en conflit entre bras et entraînements pendant toute la séquence ;
- 0 paire AABB en conflit entre bras et obstacles sous caisse du modèle d'enveloppes ;
- jeu AABB minimal bras/entraînement : **environ 2,00 mm**, en position repliée basse ;
- jeu AABB minimal bras/sous-caisse : **16,00 mm**, au niveau d'un proxy de bras inférieur avant.

Les poses de référence, notamment le pivotement, la sortie du télescope et la descente du pad, passent aussi le dépistage AABB. Cette amélioration corrige le conflit géométrique du chemin de bras historique dans les maquettes considérées. Le jeu de 2 mm reste faible et n'est pas une marge de fabrication ou de fonctionnement acceptée.

## Ce qui n'est pas encore construit ou approuvé

1. Les repères de pivot relevable sont abstraits : aucun guide vertical, patin de guidage, chariot, vis, vérin, frein, verrou positif ou retenue mécanique n'est dimensionné.
2. La liaison verticale de bout est un bloc de section 16×16 mm. Son guidage, sa résistance, sa retenue et son actionneur restent à concevoir.
3. Les hauteurs de transit du pad et la course de pivot sont des valeurs cinématiques. Il faut vérifier la hauteur libre réelle du véhicule, les tolérances de roue et les déformations.
4. Les obstacles sous caisse sont des AABB reconstruits à partir d'un dossier de fitment dont certaines sections sont encore des hypothèses. Le minimum de 16 mm ne remplace pas une mesure OEM ou un essai de gabarit.
5. La surface du pad, la matière, la pression de contact sur le pneu, les efforts verticaux et latéraux, le partage de charge et l'adhérence ne sont pas calculés.
6. Aucun effort, couple, flambement, flexion, fatigue, stabilité, FEA, essai de prototype ou mouvement chargé n'est validé.

**Décision :** retenir ce chemin comme candidat cinématique à détailler. Il évite les intersections AABB visibles du chemin précédent dans les modèles testés, mais le pivot élévateur doit encore être converti en mécanisme mécanique réel, puis dimensionné, verrouillé et testé.

## Fichiers et reproduction

- Constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend`
- Rapports : `cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1.json`, `cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1_validation.json`
- Rendu : `assets/renders/compact_v2_mecanum_pivot_lift_arm_path_study_v1/pivot_lift_and_sidewall_pad.png`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py
```

Le succès de cet audit reste un résultat de géométrie et de cinématique de maquettes. Aucun levage de véhicule ni aucune fabrication n'est autorisé.
