# Compact V2 — écran booléen d'ajustement des clés Mecanum sous désalignement

**Date :** 27 décembre 2026  
**Statut :** `ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY`  
**Disposition :** compatibilité géométrique nominale observée ; sensibilité de translation cartographiée sur une grille finie. Aucun ajustement de fabrication n'est approuvé.

## 1. Question étudiée

Le contrôle précédent des quatre paires monobloc/plaque vérifiait uniquement leur contact nominal coplanaire. Il ne quantifiait pas l'espace libre autour des languettes mâles à l'intérieur des mortaises femelles. Cette note examine donc directement les deux maillages sauvegardés dans le candidat V3 R0,175 mm, au lieu de déduire le fit uniquement des cotes nominales.

## 2. Méthode sur les maillages réels

- Réouverture en lecture seule de `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`.
- Extraction de la partie mâle par booléen exact `INTERSECT` avec une tranche locale couvrant 0,996 mm de l'engagement de languette de 1,00 mm. Chaque gabarit donne neuf composantes isolées, une par clé.
- Utilisation du maillage réel de la plaque latérale comme solide femelle ; ses neuf mortaises principales et les neuf reliefs de bouche R0,175 mm restent ceux du candidat sauvegardé.
- Translation de la plaque complète dans le plan local XZ, sans déformer les corps. Le booléen exact `INTERSECT` entre le coupon mâle découpé et la plaque déplacée mesure le volume de matière réellement partagé.
- Réutilisation des quatre gabarits monobloc/plaque issus du validateur indépendant précédent. Chaque gabarit se répète quatre fois avec transformation relative identité ; l'analyse couvre donc 16 interfaces et 144 clés.

Huit directions de translation sont testées (0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°), à chacune des amplitudes 0,10, 0,14, 0,15, 0,16, 0,175 et 0,20 mm, plus le cas nominal. Cela représente 49 booléens par gabarit et **196 intersections booléennes exactes** au total.

Un volume d'intersection strictement positif est classé comme interférence volumique. Les composantes résultantes sont attribuées au site de clé le plus proche dans le plan XZ ; toute composante non attribuable aurait fait échouer l'audit.

## 3. Résultats

| Contrôle | Résultat |
|---|---:|
| Interfaces / gabarits locaux / répétitions | 16 / 4 / 4 |
| Clés couvertes | 144 |
| Cas booléens exacts | 196 |
| Coupons mâles extraits et attribués | 36/36 composantes, neuf par gabarit |
| Cas nominaux sans intersection volumique | 4/4 |
| Cas décalés sans intersection volumique | 96 |
| Cas décalés avec interférence volumique | 96 |
| Composantes d'interférence non attribuées | 0 |

Pour **chaque gabarit et chacune des huit directions** :

- les translations de 0,10, 0,14 et 0,15 mm ne produisent aucune intersection volumique ;
- le premier échantillon avec interférence est 0,16 mm ;
- les volumes d'interférence à 0,16 mm sont compris entre 0,0840 et 0,0905 mm³, répartis sur quatre sites de clé ;
- à 0,175 mm, ils sont compris entre 0,3325 et 0,3457 mm³, sur six sites ;
- à 0,20 mm, ils sont compris entre 0,8951 et 0,9145 mm³, sur huit sites.

La frontière discrète observée entre le dernier échantillon sans volume commun (0,15 mm) et le premier échantillon avec volume commun (0,16 mm) est cohérente avec le jeu nominal de 0,15 mm par côté de la mortaise principale. Les résultats des quatre gabarits sont cohérents entre les côtés gauche/droit et les positions avant/arrière couvertes.

## 4. Interprétation et limites

Ce contrôle corrige une lacune du contrôle antérieur : il teste le volume mâle inséré contre le matériau femelle réel et détecte l'interférence quand la plaque est effectivement décalée. Il établit donc une compatibilité géométrique nominale dans les maillages enregistrés, ainsi qu'une sensibilité discrète aux translations XZ.

Il **ne** démontre **pas** une tolérance de position de ±0,15 mm. L'absence d'intersection n'a été vérifiée qu'aux huit directions et aux amplitudes échantillonnées ; la grille est finie et ne constitue pas une preuve continue ou une chaîne de tolérances. Les points de translation sont des valeurs d'analyse choisies, pas des tolérances de procédé.

Ne sont pas étudiés : rotation relative (yaw), inclinaison, planéité, perpendicularité, position et taille des pièces réelles, empilage de tolérances, rugosité, bavures, revêtement, température, déformation élastique, force d'assemblage, pression de contact, transfert de charge, usure ou fatigue. Le booléen volumique ne remplace ni un essai physique de montage ni une analyse structurelle.

Aucune matière, classe de tolérance ou méthode de fabrication n'est choisie. Aucune validation de contrainte, de capacité, de fatigue, de fabrication ou de fonctionnement chargé n'en découle. `ROB-02` reste `BLOCKED` ; la famille Mecanum, l'entraînement et les interfaces réelles ne sont pas sélectionnés/libérés.

## 5. Artefacts et reproduction

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json`
- Scène candidate, laissée intacte : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`
- Tests : `tests/test_mecanum_shear_key_fit_misalignment_boolean_screen_v1.py`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.py
python3 -m pytest -q tests/test_mecanum_shear_key_fit_misalignment_boolean_screen_v1.py
```

Le rapport enregistre le SHA-256 de la scène candidate avant et après l'audit ; les deux valeurs sont identiques. Tous les drapeaux d'autorisation de fit de fabrication, de libération structurelle, de fabrication et d'opération chargée restent `false`.
