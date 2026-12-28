# Compact V2 — candidat de congé de racine Mecanum R0,175 mm

**Date :** 27 décembre 2026  
**Statut :** `INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY`  
**Disposition :** candidat géométrique prometteur pour la prochaine revue, non libéré pour fabrication ni opération chargée.

## 1. Pourquoi réduire le rayon

L'audit précédent a établi que le relief de bouche `R0,402 mm` perçait ou amincissait excessivement une partie importante des plaques. L'essai local du site 3 avec un retrait de coin de `0,10 mm` a lui aussi échoué au contrôle indépendant du fond. Le problème n'était donc pas uniquement la géométrie du site 3 : la profondeur du relief devait être étudiée en même temps que le rayon de racine.

Le nouveau balayage couple trois dimensions qui doivent rester cohérentes dans cette famille de candidats :

- rayon de congé de la racine mâle ;
- agrandissement radial et tangentiel de la bouche femelle ;
- profondeur du relief de bouche.

Le rayon `R` ajoute `R` à chaque demi-dimension de la bouche et fixe sa profondeur à `R`. La mortaise principale reste inchangée (`5,30 × 3,30 mm`, profondeur `1,20 mm`, jeu nominal de `0,15 mm` par côté).

## 2. Balayage d'épaisseur et de support

Audit source en lecture seule, sur les 16 plaques latérales et les 9 positions de clé par plaque (144 régions), avec un pas d'échantillonnage de `0,025 mm` sur la région de bouche hors mortaise principale.

| Rayon / profondeur | Bouche radiale × tangentielle | Épaisseur minimale de plaque avant relief | Fond résiduel minimal estimé | Risque de percement échantillonné | Sites sous le seuil exploratoire de 0,15 mm |
|---:|---:|---:|---:|---:|---:|
| 0,150 mm | 5,60 × 3,60 mm | 0,4598 mm | 0,3098 mm | 0/144 | 0/144 |
| **0,175 mm** | **5,65 × 3,65 mm** | **0,4107 mm** | **0,2357 mm** | **0/144** | **0/144** |
| 0,200 mm | 5,70 × 3,70 mm | 0,3682 mm | 0,1682 mm | 0/144 | 0/144 |

Les trois variantes passent également les échantillons de support de face et les écrans de premier ordre. Pour R0,175 mm, les marges minimales calculées sont : dégagement contre-alésage `2,6768 mm` (seuil d'écran 1,0 mm), ligament radial externe `5,3368 mm` (seuil 2,0 mm), ligament radial interne `12,5368 mm` (seuil 2,0 mm).

Le choix de R0,175 mm est un compromis exploratoire : il conserve davantage de matière que R0,200 mm, tout en donnant un congé plus grand que R0,150 mm. Le seuil de fond de `0,15 mm` est une marge d'analyse choisie pour comparer les variantes, pas un minimum mécanique ou une exigence de fabrication qualifiée.

## 3. Géométrie construite

Scène dérivée isolée : `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`.

- 16 interfaces, 9 clés par interface, soit 144 congés de racine.
- Congé BMesh `R0,175 mm`, 4 segments, sans clamp, sur les 72 arêtes de racine de chaque interface.
- 144 reliefs de bouche femelle, dimensions `5,65 × 3,65 mm`, profondeur `0,175 mm`.
- Mortaise principale et projection de languette conservées : `5,30 × 3,30 mm`, mortaise `1,20 mm` de profondeur, projection mâle `1,00 mm`.
- Les 16 monoblocs et 16 plaques restent des maillages fermés, manifold et à composante unique après construction.
- Dégagement minimal au contre-alésage `2,6768 mm`, ligaments radial externe/interne `5,3368 / 12,5368 mm`.

La scène source V1 n'a pas été modifiée. Son SHA-256 est inscrit dans le rapport de construction et vérifié à nouveau lors de la validation indépendante.

## 4. Validation indépendante après réouverture

Le validateur rouvre le fichier `.blend` sauvegardé et mesure les géométries réellement enregistrées :

| Contrôle | Résultat |
|---|---:|
| Interfaces / monoblocs / plaques | 16 / 16 / 16 |
| Enveloppes de fixation et écrous captifs préservées | 144 / 144 |
| Rayons de contrôle de racine | 144/144 |
| Rayons d'extrémité de languette | 144/144 |
| Rayons de fond de mortaise principale | 144/144 |
| Rayons de profondeur de bouche, radial et tangentiel | 144/144 |
| Régions de paroi résiduelle vérifiées | 144/144 |
| Échantillons de paroi résiduelle | 721 728 |
| Échantillons sans surface opposée / traversants | 0 / 0 |
| Échantillons sous le seuil exploratoire de 0,15 mm | 0 |
| Fond résiduel minimal observé après réouverture | **0,2588 mm** |

La validation indépendante utilise les centres de cellules à `0,025 mm` pour éviter les rayons exactement posés sur une arête du booléen. Cela explique que le minimum réellement observé (`0,2588 mm`) diffère légèrement du minimum prédit par le balayage source (`0,2357 mm`) : les points de discrétisation ne sont pas identiques. Les deux écrans restent au-dessus de la marge exploratoire de 0,15 mm.

La valeur de `0,446865 mm` associée au contrôle de racine est la distance parcourue par un rayon d'inspection dans le maillage, selon l'origine et la direction définies par le validateur. Ce n'est **pas** une mesure directe du rayon du congé. Le rayon géométrique construit et inscrit dans les propriétés CAO reste `0,175 mm`.

### Contrôle d'interférence clé–mortaise

Les 16 paires se réduisent à quatre gabarits géométriques locaux monobloc/plaque, chacun répété quatre fois ; les transformations relatives des deux corps sont identiques. Un booléen exact `INTERSECT` a été calculé sur chacun des quatre gabarits. Les quatre résultats sont classés `COPLANAR_INTERFACE_CONTACT_ONLY` : étendue suivant la normale d'interface `0,000000 mm`, écart maximal au plan `0,000000 mm`.

Le résultat booléen contient une feuille de contact coplanaire ouverte ; son volume signé n'est donc pas utilisé comme mesure d'interférence. L'information retenue est l'absence d'épaisseur volumique dans les quatre gabarits répétés, et non l'absence de contact sur le plan d'assemblage.

## 5. Limites et disposition

Le candidat R0,175 mm passe les écrans de géométrie nominale, de paroi et de compatibilité volumique dans les gabarits représentatifs. Cela ne qualifie pas le joint :

- aucun alliage, état métallurgique, traitement, finition ou procédé n'est défini ;
- aucune tolérance de position, de forme, de fabrication ou d'empilage n'est qualifiée ;
- aucun calcul de contrainte, concentration de contrainte, pression de contact, cisaillement, flexion ou fatigue n'est fourni ;
- aucune répartition de charge entre les neuf clés, aucun couple moteur limite et aucune charge d'entraînement vérifiée ne sont établis ;
- aucune mesure physique, aucun essai de banc ni fonctionnement chargé n'a été réalisé.

`ROB-02` reste donc `BLOCKED` : la famille Mecanum, le mécanisme d'entraînement, les charges et les interfaces réelles ne sont pas encore arrêtés ni qualifiés. R0,175 mm est conservé comme candidat de géométrie à poursuivre, pas comme rayon de production approuvé. Aucune autorisation structurelle, de fabrication ou d'opération chargée n'est accordée.

## 6. Ajustement réel clé–mortaise après réouverture

Le contrôle booléen coplanaire présenté ci-dessus ne suffisait pas, à lui seul, pour caractériser le jeu dans les mortaises. Les audits ultérieurs des maillages mâle/femelle réels sont documentés dans `compact-v2-mecanum-key-fit-misalignment-screen-v1.md` (translations XZ) et `compact-v2-mecanum-key-fit-angular-combined-screen-v1.md` (lacet, inclinaisons et combinaisons). Ils confirment l'absence de chevauchement volumique nominal dans les grilles testées, mais restent des écrans géométriques finis et ne qualifient aucune tolérance de fabrication.

## 7. Sensibilité dimensionnelle des clés et mortaises

L'audit dimensionnel complémentaire des maillages mâle/femelle sauvegardés est consigné dans `compact-v2-mecanum-key-mortise-dimensional-stack-v1.md`. Il couvre 172 cas de booléens exacts sur quatre gabarits répétés (16 interfaces, 144 clés), avec vérification indépendante de 172 plaques femelles et 4 644 rayons dimensionnels. L'erreur maximale mesurée sur les rayons est de 0,002003 mm.

Les cas individuels jusqu'à ±0,10 mm et les empilages opposés laissant 0,05 mm par côté restent sans volume d'intersection dans cette grille. La frontière de jeu latéral nul donne des sorties fermées de faible volume ou des sorties topologiquement incertaines, et n'est donc pas qualifiée. Les empilages à jeu négatif de 0,03 mm par côté donnent des interférences fermées dans les quatre gabarits pour les trois familles (radiale, tangentielle et deux axes). Axialement, le cas à jeu nul reste sans volume ; un dépassement de 0,02 mm donne une interférence fermée dans les quatre gabarits.

Ces résultats sont des sensibilités géométriques discrètes, pas des tolérances de plan. Ils n'intègrent pas encore dans une même matrice les variations de taille/profondeur avec les translations, le lacet et les inclinaisons ; aucune classe d'ajustement, validation physique ou libération n'en découle. `ROB-02` reste `BLOCKED`.

## 8. Interaction entre empilages dimensionnels et défauts de pose

Un écran combiné croise cinq états de dimensions/profondeurs avec sept poses de la plaque femelle, soit 140 intersections booléennes exactes sur les quatre gabarits (16 interfaces / 144 clés). Les 140 plaques femelles sont fermées/manifold et vérifiées sur 3 780 rayons (erreur maximale 0,00000331 mm). Le bilan est de 40 intersections volumétriques fermées, 76 sorties positives à topologie incertaine, 24 cas vides et 4 faibles volumes robustes de quasi-tangence. Les jeux nuls restent incertains ; l'empilage latéral −0,01 mm et axial −0,02 mm interfère dans les quatre gabarits au repos et sous ±0,05 mm de translation X. Les poses tournées conduisent pour certains cas à des sorties topologiquement incertaines qui ne sont pas assimilées à des interférences robustes. Les cas nominaux complets reproduisent les intersections de faible volume de l'audit angulaire précédent. Cette matrice finie ne définit aucune tolérance de fabrication et `ROB-02` reste `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-dimensional-pose-interaction-v1.md` et `simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json`.

## 9. Raffinement Exact / Manifold des intersections dimensions-pose

Les 140 cas dimensions × pose ont été recalculés avec le second moteur `Blender Boolean Manifold` après le premier passage `Exact`. Les 140 entrées mâles/femelles sont vérifiées fermées/manifold. Le second moteur produit 115 intersections fermées, 25 cas vides et aucune sortie positive incertaine : il confirme les 40 intersections Exact déjà robustes, requalifie 75/76 sorties Exact incertaines en intersections fermées et une en cas vide. Dix-neuf intersections restent de très faible volume (≤0,01 mm³). Douze répétitions sur quatre cas limites reproduisent exactement les résultats. Cette vérification interne à Blender n'est pas une validation dans un noyau CAO tiers, une tolérance de fabrication ou un essai physique. `ROB-02` reste `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-independent-boolean-refinement-v1.md`, `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json` et `simulation/results/compact_v2_mecanum_manifold_solver_repeatability_v1.json`.

## 10. Artefacts et reproduction

- Balayage épaisseur/rayon : `simulation/experiments/mechanical-design/sweep_compact_v2_mecanum_root_radius_local_wall_thickness_v1.py`
- Rapport de balayage : `simulation/results/compact_v2_mecanum_root_radius_local_wall_thickness_sweep_v1.json`
- Constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_shear_key_root_fillet_candidate_v3.py`
- Scène candidate : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`
- Rapport de construction : `simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json`
- Validateur : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_candidate_v3.py`
- Rapport de validation : `simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json`
- Tests : `tests/test_mecanum_shear_key_root_fillet_candidate_v3.py`
- Audit dimensionnel complémentaire : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1.py`
- Note dimensionnelle : `docs/mechanical/compact-v2-mecanum-key-mortise-dimensional-stack-v1.md`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/sweep_compact_v2_mecanum_root_radius_local_wall_thickness_v1.py
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_shear_key_root_fillet_candidate_v3.py
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_candidate_v3.py
python3 -m pytest -q tests/test_mecanum_shear_key_root_fillet_candidate_v3.py
```
