# Compact V2 — audit d'épaisseur locale sous les reliefs de mortaise Mecanum

**Date :** 27 décembre 2026  
**Statut :** `R0_402_DEPTH_RELIEF_LOCAL_WALL_THICKNESS_SCREEN_FAILED_NOT_STRUCTURAL`  
**Disposition :** le candidat de relief local site 3 V1 est rejeté ; aucun rayon ou relief R0,402 mm n'est libéré.

## 1. Objet

Le candidat de congé de racine `R0,402 mm` utilise un relief d'entrée de mortaise de profondeur `0,402 mm`. Le premier contrôle de support de face ne mesurait que la présence du maillage à la surface d'interface. Il ne vérifiait pas l'épaisseur de matière disponible derrière cette face. Le présent audit mesure cette épaisseur sur les 16 plaques latérales et les 9 emplacements de clé de chaque plaque, soit 144 enveloppes de relief.

La profondeur du relief est comparée à l'épaisseur locale. Un second seuil exploratoire ajoute `0,15 mm` de matière résiduelle, soit `0,552 mm` d'épaisseur minimale. Cette marge de 0,15 mm est une hypothèse d'écran choisie pour la comparaison ; ce n'est ni une exigence de conception qualifiée, ni un minimum de résistance, ni une règle de fabrication.

## 2. Méthode

- Scène source relue sans modification : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`.
- Épaisseur mesurée par lancer de rayon depuis le côté opposé vers la face de contact, le long de l'axe global Y, sur la géométrie nominale de chaque plaque.
- Région analysée : polygone de bouche agrandi `6,104 × 4,104 mm`, moins la mortaise principale `5,300 × 3,300 mm` qui conserve sa profondeur nominale de 1,2 mm.
- Pas d'échantillonnage de l'aire et du contour : `0,10 mm` pour les sites 1, 2 et 4 à 9 ; `0,025 mm` pour le site 3.
- Pour le site 3, trois essais de retrait d'un coin ont été comparés : `0`, `0,10` et `0,85 mm`.
- Hachage SHA-256 de la scène source identique avant et après l'audit.

## 3. Résultat des bouches rectangulaires R0,402 mm

Chaque ligne regroupe les 16 interfaces portant le même index de site. « Risque de percement » signifie qu'au moins un échantillon de la région de relief a une épaisseur inférieure ou égale à la profondeur `0,402 mm`. « Fond < 0,15 mm » signifie qu'au moins un échantillon ne conserve pas la marge exploratoire de `0,15 mm` après le relief.

| Site | Épaisseur locale minimale (mm) | Interfaces avec risque de percement | Interfaces sous le seuil de fond de 0,15 mm |
|---:|---:|---:|---:|
| 1 | 0,0245 | 16/16 | 16/16 |
| 2 | 0,0355 | 16/16 | 16/16 |
| 3 | 0,0000* | 16/16 | 16/16 |
| 4 | 0,2954 | 8/16 | 8/16 |
| 5 | 0,2858 | 8/16 | 8/16 |
| 6 | 0,3680 | 16/16 | 16/16 |
| 7 | 0,2858 | 8/16 | 8/16 |
| 8 | 0,2954 | 8/16 | 8/16 |
| 9 | 0,0254 | 8/16 | 16/16 |

Au total, `104/144` reliefs rectangulaires contiennent des points échantillonnés avec une épaisseur `≤ 0,402 mm` ; `112/144` ne satisfont pas le seuil exploratoire de `0,552 mm`. Le rapport compte `335 440` échantillons de région et de contour.

* Pour le site 3 rectangulaire, la valeur zéro reflète notamment les points où aucune surface opposée n'est trouvée au coin déjà ouvert. Elle ne doit pas être interprétée comme une mesure physique de zéro épaisseur sur toute la zone.

## 4. Essais de retrait local sur le site 3

| Retrait du coin (mm) | Épaisseur minimale échantillonnée (mm) | Interfaces avec risque de percement | Interfaces sous le seuil de fond de 0,15 mm |
|---:|---:|---:|---:|
| 0,00 | 0,0000 | 16/16 | 16/16 |
| 0,10 | 0,0520 | 16/16 | 16/16 |
| 0,85 | 0,5756 | 0/16 | 0/16 |

Le retrait de `0,10 mm` utilisé dans la scène expérimentale ne protège donc pas le fond de la poche : la vérification indépendante après réouverture ne trouve aucun fond sur le rayon du coin écrêté dans les 16 interfaces. Les autres rayons de congé (`144/144`), projections de languette (`144/144`), profondeurs de mortaise principale (`144/144`) et profondeurs au milieu du relief (`144/144`) sont conservés ; cela ne compense pas l'échec au coin.

Le retrait de `0,85 mm` est uniquement un diagnostic d'épaisseur. Il conserve environ `0,174 mm` dans l'échantillon le plus mince après un relief de `0,402 mm`, mais sa diagonale passe au-delà de l'angle de la mortaise principale (`0,85 mm > 2 × 0,402 mm = 0,804 mm`). Aucun contrôle de contact/interférence entre la racine arrondie de la languette et la mortaise n'a établi que cette géométrie restait compatible. Ce retrait n'est donc pas retenu.

## 5. Disposition et prochaine étude

Le relief d'entrée uniforme de profondeur `0,402 mm` est bloqué par l'épaisseur locale à plusieurs sites, pas uniquement au site 3. Le candidat CAO site 3 V1 est conservé comme essai échoué, pour traçabilité ; il n'est ni une solution ni une référence de fabrication.

La suite doit traiter ensemble la géométrie de la racine de clé et l'épaisseur réelle de la plaque : par exemple une racine localement adaptée, une bouche à profondeur variable ou une modification de l'interface de plaque. Toute option devra vérifier le volume d'interférence clé/mortaise et le fond résiduel sur toutes les 144 positions avant d'être considérée comme candidate. L'écran de rayons seul ne démontre ni contact, ni résistance, ni fatigue.

`ROB-02` reste `BLOCKED`. Aucun calcul de contrainte, aucune matière certifiée, charge vérifiée, validation de couple, essai, autorisation structurelle, fabrication ou opération chargée n'est revendiqué.

## 6. Artefacts

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_local_plate_thickness_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_relief_local_plate_thickness_v1.json`
- Constructeur expérimental site 3 : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.py`
- Rapport de construction : `simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.json`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.py`
- Rapport de validation échouée : `simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1_validation.json`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_local_plate_thickness_v1.py
python3 -m pytest -q tests/test_mecanum_relief_local_plate_thickness_v1.py
```
