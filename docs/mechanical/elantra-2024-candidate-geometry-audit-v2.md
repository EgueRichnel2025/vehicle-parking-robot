# Hyundai Elantra 2024 — audit géométrique du candidat visuel v2

**Date :** 28 décembre 2026  
**Statut :** candidat visuel uniquement ; non approuvé pour l'intégration ou le dimensionnement du robot.

## Objet de l'audit

Le fichier Sketchfab `hyundai_elantra_2024.glb` est réimporté dans une scène Blender vierge, sans plancher de studio ni géométrie de l'ancienne scène d'inspection. Le script relève les boîtes englobantes de la carrosserie et des quatre maillages pneus identifiés. Le fichier GLB est lu seul : il n'est ni réécrit ni corrigé.

- Source : `assets/models/vehicles/free_sources/sketchfab_zapkolenko07/hyundai_elantra_2024.glb`.
- Auteur : zapkolenko07 ; licence CC BY 4.0 ; modèle annoncé comme Elantra 2024.
- SHA-256 avant/après : `d796eecc5797320f84ad4f85e1a710335a6b1eddffa8a3d8ed613d35dd3325e6` (identique).
- Blender 5.2.6 LTS ; 133 objets maillés ; 318 299 triangles calculés par triangulation en éventail des polygones ; 23 matériaux.
- Cinq maillages candidats de rétroviseurs sont exclus de la mesure de largeur de carrosserie : leurs noms et positions sont documentés dans le manifeste JSON. Leur classification reste interprétative.

## Mesures réexécutées

| Grandeur issue des maillages | Candidat GLB 2024 | Paramètre projet 2025 SE | Écart |
|---|---:|---:|---:|
| Longueur totale | 4 728,95 mm | 4 676 mm | +52,95 mm (+1,13 %) |
| Largeur de carrosserie, sans les cinq maillages candidats de rétroviseurs | 1 785,82 mm | 1 826 mm | −40,18 mm (−2,20 %) |
| Largeur totale incluant les maillages candidats de rétroviseurs | 2 037,80 mm | — | Non comparée directement |
| Hauteur totale | 1 412,93 mm | 1 415 mm | −2,07 mm (−0,15 %) |
| Empattement, moyenne des centres de maillages pneus par paire d'essieux | 2 696,10 mm | 2 720 mm | −23,90 mm (−0,88 %) |
| Espacement transversal des centres géométriques de l'essieu à X élevé | 1 530,69 mm | Voie avant paramétrée : 1 593 mm | −62,31 mm |
| Espacement transversal des centres géométriques de l'essieu à X faible | 1 530,69 mm | Voie arrière paramétrée : 1 603 mm | −72,31 mm |
| Diamètre extérieur moyen des maillages pneus | 627,78 mm | 634,50 mm théorique | −6,72 mm (−1,06 %) |
| Plus petite dimension moyenne des boîtes pneus (proxy de section) | 225,90 mm | Section nominale 195 mm | +30,90 mm (+15,84 %) |

Les valeurs de référence sont les paramètres de travail enregistrés dans `cad/vehicle/specifications/vehicle_reference_parameters.json`. La numérotation des groupes d'essieux ci-dessus utilise uniquement la coordonnée X source (X élevé / X faible) ; l'identité avant/arrière n'est pas certifiée par ce contrôle.

## Point de méthode : centre du maillage versus origine d'objet

Le v1 rapportait une voie d'environ **1,530691 m**. La nouvelle importation la reproduit : les centres des boîtes englobantes des quatre maillages pneus donnent 1,53069037 m et 1,53069085 m pour les deux paires d'essieux.

Les origines des quatre objets sont différentes des centres géométriques de leurs boîtes englobantes. Leur espacement transversal moyen n'est que **1,486887 m**, soit environ **43,80 mm de moins**. Cette valeur correspond à l'espacement des origines/pivots d'objets, et non à la distance entre les centres géométriques des maillages pneus. Elle n'est donc pas utilisée comme voie dans le rapport. La valeur historique de 1,530691 m est confirmée, pas retirée.

La section de pneu est estimée ici par la plus petite dimension de la boîte englobante du maillage ; ce n'est ni une mesure de pneu gonflé, ni une largeur sous charge. Le diamètre utilise les deux grandes dimensions de la boîte englobante.

## Reproduction

```bash
/snap/bin/blender -b --factory-startup \
  --python cad/vehicle/audits/audit_elantra_2024_candidate_geometry_v2.py \
  -- --root /chemin/vers/vehicle-parking-robot

MUJOCO_GL=egl python -m pytest -q tests/test_elantra_2024_candidate_geometry_audit_v2.py
```

- Script : `cad/vehicle/audits/audit_elantra_2024_candidate_geometry_v2.py`.
- Manifeste : `cad/reports/vehicle/elantra_2024_visual_candidate_geometry_audit_v2.json`.
- Test d'intégration Blender : `tests/test_elantra_2024_candidate_geometry_audit_v2.py`.

## Décision et limites

Le modèle porte le titre « Hyundai Elantra 2024 » ; il n'est pas établi qu'il reproduit la finition SE américaine 2025. Les écarts de longueur, largeur de carrosserie, empattement, voies et section des pneus empêchent de s'en servir pour calculer le montage du robot. La ressemblance visuelle et la proximité du diamètre de pneu ne suffisent pas à qualifier son ajustement.

Conserver les paramètres de travail 2025 SE séparés du GLB. Le GLB reste utile pour le rendu et la revue visuelle uniquement. L'audit ne vérifie pas la géométrie OEM, les repères de montage homologués, l'alignement réel des roues, les déformations de pneus, les dégagements sous caisse, les contacts, la résistance, la fatigue, la dynamique ou un essai physique. `VEH-01` reste `PARTIAL`.
