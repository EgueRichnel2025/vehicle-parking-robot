# Compact V2 Mecanum — fermeture topologique des 16 membres de base et intersections solides V1

**Date : 30 décembre 2026**  
**Statut : `BASE_TOPOLOGY_REPAIRED_GLOBAL_PIN_INTERFERENCES_CONFIRMED_RETENTION_BLOCKED`**

## Décision

Les quatre maillages de base signalés dans l'audit précédent ne nécessitaient pas de nouvelles dimensions ni de surfaces à inventer. Les 16 membres de châssis retenus (`Front/Rear_Compact_v2_Base_00` à `_07`) contenaient déjà les six faces triangulées de leurs parallélépipèdes. Les sommets de chaque face étaient simplement dupliqués aux arêtes et aux coins. Une fusion des seuls sommets coïncidents ferme la topologie sans déplacer de sommet, modifier de face, changer une cote ou déplacer un objet.

Le résultat permet enfin de calculer des intersections de solides fermés avec les axes traversants et les sièges de retenue tubulaires V1. Ces calculs confirment que les conflits ne sont pas uniquement des artefacts de maillages ouverts : **32 axes sur 72** et **40 sièges sur 144** pénètrent réellement les volumes des membres de base correspondants.

La réparation topologique des 16 membres est acceptée comme amélioration de qualité de maillage dans une scène dérivée. Le chemin d'intégration des axes et le siège de retenue restent rejetés/bloqués.

## 1. Sources et préservation

Deux scènes déjà versionnées ont été comparées :

- `elantra_se_2025_robot_presentation_platforms_only_v1.blend`, collection `Compact_v2_Actual_Base_CAD` ;
- `compact_v2_mecanum_through_pin_carrier_screen_v1.blend`, qui contient les mêmes 16 membres utilisés dans l'assemblage Mecanum.

Pour chacun des 16 objets, une signature calculée sur les sommets uniques et les 12 triangles en coordonnées monde concorde exactement entre les deux scènes. Les deux scènes sources ont été ouvertes en lecture seule et leur SHA-256 avant/après est inchangé. La nouvelle scène `compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend` est autonome ; elle a été enregistrée puis rouverte avant les contrôles de collision.

## 2. Réparation topologique sans modification géométrique

Chaque membre simple est décrit par huit positions géométriques de coin, utilisées trois fois chacune par les six faces. Les 12 triangles de surface existaient déjà ; le défaut portait sur l'identité topologique des sommets partagés.

L'opération appliquée aux 16 objets est `bmesh.ops.remove_doubles` avec une distance de **1×10⁻⁶ unité locale**. Les coordonnées locales de ces objets sont exprimées numériquement en millimètres et les objets portent leur facteur d'import 0,001. Aucun `apply transform`, remodelage, ajout de face, découpe ou changement de matrice n'est effectué.

| Propriété, pour chacun des 16 membres | Avant fusion | Après fusion |
|---|---:|---:|
| Sommets | 24 | 8 |
| Arêtes | 30 | 18 |
| Faces triangulaires | 12 | 12 |
| Composantes connexes | 6 | 1 |
| Arêtes non-manifold | 24 | 0 |
| Arêtes de bord | 24 | 0 |
| Volume signé local | — | positif et égal au volume analytique de la boîte |

Les signatures de la surface triangulée, les ensembles de coordonnées, les AABB monde, les matrices de transformation et le nombre de faces sont inchangés. Les 16 objets rouverts dans la scène candidate sont tous des maillages fermés et manifold.

Les quatre familles dimensionnelles présentes (identiques pour Front et Rear) sont :

| Membres | Dimensions nominales de la boîte (mm) | Volume analytique (mm³) |
|---|---:|---:|
| `00`, `03` | 560 × 40 × 42 | 940 800 |
| `01`, `04` | 260 × 34 × 6 | 53 040 |
| `02`, `05` | 210 × 30 × 26 | 163 800 |
| `06`, `07` | 60 × 370 × 36 | 799 200 |

Les valeurs sont les dimensions déjà codées dans les faces d'origine ; elles ne constituent pas une nouvelle spécification de fabrication ni un relevé physique. Les autres objets de la scène, y compris les composants Mecanum, ne sont pas modifiés par la réparation.

## 3. Dégagement global des 72 axes traversants

Le contrôle BVH compare chaque axe à tous les maillages visibles de la scène après présélection par AABB : 746 maillages obstacles sont examinés. Le résultat de surface reste cohérent avec l'audit antérieur : **32/72 axes** ont des paires de triangles intersectantes, pour **3 928 paires BVH**. Les seuls obstacles concernés sont les quatre membres de base `Front/Rear_Compact_v2_Base_00/_03`.

Surtout, chaque axe est ensuite intersecté par un booléen Blender `INTERSECT / EXACT` avec le volume fermé du membre de base correspondant. Résultat sur les 72 axes :

- 32 intersections solides positives ;
- 40 axes sans volume d'intersection positif ;
- 0 erreur de booléen ;
- toutes les 32 mailles d'intersection positives sont elles-mêmes fermées/manifold.

| Volume des intersections positives axe/base | Valeur |
|---|---:|
| Minimum | 95,233 mm³ |
| Médiane | 213,836 mm³ |
| Maximum | 217,798 mm³ |
| Total des 32 intersections | 5 835,310 mm³ |

Ces volumes sont maintenant calculés entre deux maillages fermés/manifold. Ils décrivent l'interférence du modèle statique actuel ; ils ne donnent pas à eux seuls un effort, une contrainte, un jeu tolérancé ou l'acceptabilité d'une future interface. Ils indiquent qu'il faut redessiner le passage des axes, le support de roue ou l'interface du membre de base avant de pouvoir accepter l'assemblage.

## 4. Recontrôle des 144 sièges tubulaires coaxiaux V1 rejetés

Les enveloppes annulaires du prototype de siège V1 sont reconstruites depuis les données enregistrées de chaque extrémité (OD 11,0 mm, alésage 8,2 mm, face 2,5 mm derrière la pointe du pin et profondeur issue du profil radial précédent). Elles ne sont pas ajoutées à la scène candidate. Elles servent uniquement d'outils temporaires pour les booléens d'intersection.

| Contrôle siège/base | Résultat |
|---|---:|
| Sièges examinés | 144 |
| Intersections solides positives | 40 |
| Sans volume positif | 104 |
| Erreurs de booléen | 0 |
| Intersections positives fermées/manifold | 40 / 40 |

Les volumes positifs ont un minimum de **0,0389 mm³**, une médiane de **99,730 mm³**, un maximum de **111,643 mm³** et un total de **3 121,534 mm³**. Le siège tubulaire V1 reste donc rejeté comme géométrie intégrable. Le résultat ne valide ni un bossage de retenue différent, ni un circlip, ni une gorge ou un filetage.

## 5. Conséquence sur la conception

La réparation des 16 membres de base améliore le maillage de la CAO ; elle ne résout pas les 32 intersections des axes. La prochaine conception doit traiter explicitement l'interface entre le porte-roue Mecanum, les axes de galets et les membres de base : positionnement, passages ou ouvertures conçus, matière restante, continuité du chemin d'effort et dégagement global. Toute modification de trous ou d'entailles doit être faite comme nouvelle architecture sur une scène séparée et revalidée ; aucune découpe implicite des bases n'est appliquée ici.

Le siège de retenue ne doit être réexaminé qu'après résolution du passage des axes et vérification de la place réelle disponible aux 144 extrémités. La poussée galet/bague et la retenue axiale du pin restent deux interfaces distinctes.

## 6. Limites et autorisations

- La géométrie reste celle des boîtes CAO existantes, pas un relevé physique ou une CAO OEM certifiée.
- Les intersections exactes portent sur la pose statique actuelle. Aucun jeu minimal de montage, mouvement balayé, tolérance, déflexion ou contact chargé n'est calculé.
- Aucune charge axiale, contrainte locale, matière admissible, fatigue, FEA, essai physique ou validation de fonctionnement n'est disponible.
- Aucun trou, dégagement, circlip, gorge, filetage, longueur d'axe, ajustement, matériau ou système de poussée n'est sélectionné.
- La scène Mecanum candidate répare la topologie des 16 membres, mais ne constitue ni une libération structurelle ni une libération de fabrication.

`ROB-02` et `MOB-01` restent `BLOCKED`.

## 7. Reproduction

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py
/home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/python -m pytest -q tests/test_mecanum_closed_base_solids_screen_v1.py
```

Livrables :

- Builder/audit : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_closed_base_solids_screen_v1.json`
- Scène dérivée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend`
- Sources inchangées : scène de présentation et scène through-pin V1.
