# Compact V2 — raffinement de la limite géométrique du congé de clé Mecanum V1

**Statut :** `R0401_R0402_FACE_SUPPORT_BOUNDARY_REFINED_AT_0P10_MM_GRID_GEOMETRY_ONLY`  
**Date :** 27 décembre 2026  
**Périmètre :** support géométrique des reliefs d'entrée autour des mortaises de clés de cisaillement intégrales.

## 1. Pourquoi ce raffinement

Le balayage précédent testait `R0,15`, `R0,25`, `R0,35` et `R0,50 mm`. Les trois premières géométries passaient l'écran de support de face ; `R0,50 mm` était rejeté car le pourtour du relief traversait une ouverture de la plaque. Le nouvel audit resserre l'intervalle de `R0,400` à `R0,410 mm`, par incréments de `0,001 mm`, et augmente la finesse spatiale maximale du prélèvement du pourtour de `0,25` à `0,10 mm`.

Le test est en lecture seule : il rouvre la scène V1 validée et construit des BVH sur ses 16 plaques latérales. Aucune nouvelle scène ou variante CAO n'est produite et aucun objet source n'est modifié.

## 2. Résultat de frontière

| Rayon de racine | Relief d'entrée (radial × tangentiel) | Sites supportés | Échantillons manquants | Résultat |
|---:|---:|---:|---:|---|
| 0,400 mm | 6,100 × 4,100 mm | 144 / 144 | 0 | Passe |
| 0,401 mm | 6,102 × 4,102 mm | 144 / 144 | 0 | Passe |
| 0,402 mm | 6,104 × 4,104 mm | 128 / 144 | 16 | Échec |
| 0,410 mm | 6,120 × 4,120 mm | 128 / 144 | 16 | Échec |

Le dernier rayon échantillonné qui passe les 144 sites est `R0,401 mm`. Le premier rayon échantillonné qui échoue est `R0,402 mm`. À `R0,402 mm`, 16 échantillons de pourtour manquent la face de plaque, soit un point manquant dans chacune des 16 interfaces. Le premier point manquant est observé sur `Front / front_left / LEFT`, site 3, aux coordonnées locales approximatives `X = −26,6636 mm`, `Z = +27,22531 mm`.

Cela indique une marge géométrique extrêmement étroite. Le passage de 0,401 à 0,402 mm agrandit le relief de seulement 0,002 mm sur chaque dimension, mais le premier échantillon du pourtour rencontre déjà une ouverture existante.

## 3. Vérification secondaire des marges

Pour `R0,401 mm`, les écrans géométriques secondaires donnent :

- jeu minimal au contre-alésage : **2,4508 mm** (seuil de cet écran : 1,0 mm) ;
- ligament radial externe minimal : **5,0237 mm** (seuil : 2,0 mm) ;
- ligament radial interne minimal : **12,2237 mm** (seuil : 2,0 mm) ;
- matière résiduelle locale sous la zone de relief seule : **2,599 mm** dans la plaque proxy de 3 mm.

Ces marges ne neutralisent pas l'échec de support de face à `R0,402 mm`. Le critère bloquant est la proximité de l'ouverture dans le chemin du relief, non le contre-alésage ni les ligaments radiaux calculés.

## 4. Interprétation

`R0,401 mm` est une frontière numérique de l'écran, pas un rayon proposé pour fabrication. La grille de 0,10 mm est discrète et ne prouve pas le support continu entre points. Aucun empilement de tolérances, défaut de planéité, bavure, déformation, dérive d'usinage ou jeu d'assemblage n'est intégré. Une marge inférieure au centième de millimètre vis-à-vis de l'échantillon d'ouverture n'est pas une base robuste de production.

Le résultat doit donc être interprété ainsi :

1. La famille étudiée possède une limite géométrique d'entrée de mortaise très proche de `R0,40 mm`.
2. Les variantes `R0,15`, `R0,25` et `R0,35 mm` déjà générées restent des candidats géométriques distincts ; aucun n'est élu par ce seul audit.
3. Le choix final du rayon doit attendre la matière réelle, le procédé, les tolérances, les charges et une analyse locale du contact/contraintes, idéalement corrélée à un essai.

Aucun matériau, facteur de concentration, contrainte, résistance, durée de vie en fatigue, capacité de joint ou aptitude au mouvement chargé n'est établi.

## 5. Artefacts et reproduction

- Audit initial à 0,25 mm : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.py`
- Rapport initial : `simulation/results/compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.json`
- Raffinement à 0,10 mm : `simulation/experiments/mechanical-design/refine_compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_v1.py`
- Rapport de raffinement : `simulation/results/compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1.json`
- Tests : `tests/test_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1.py`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.py
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/refine_compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_v1.py
python3 -m pytest -q tests/test_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1.py
```

## 6. Autorisation

Cette étude ne sélectionne aucun rayon final. Elle ne valide ni la résistance, ni la fabrication, ni le levage ou le déplacement d'un véhicule. Le verrou `ROB-02` reste `BLOCKED` tant que l'architecture de locomotion et les interfaces mécaniques complètes ne sont pas arrêtées et vérifiées.
