# Quatre roues — points et repères de référence v1

**État :** quatre repères géométriques définis dans le proxy aligné ; `VEH-03` reste `PARTIAL`.

## Convention de repère

Le véhicule utilise `+X avant`, `+Y gauche`, `+Z haut`. Pour chaque roue `W`, le repère `T_V_W` est défini ainsi :

- Origine : centre de la boîte englobante du maillage pneu, évaluée dans le repère monde Blender.
- Axe `+X_W` : vers l'avant du véhicule.
- Axe `+Y_W` : vers la gauche du véhicule ; axe d'essieu nominal commun aux quatre roues.
- Axe `+Z_W` : vers le haut.
- Matrice de rotation du repère roue dans le repère véhicule : identité dans ce proxy.
- Direction extérieure : `+Y` pour les roues gauche, `−Y` pour les roues droite.
- Point de contact nominal : même `X` et `Y` que le centre de roue, `Z=0` ; condition de pneu non chargé du modèle uniquement.

La convention garde le même sens de l'axe d'essieu `+Y` pour les quatre repères. Le sens moteur d'une roue montée en miroir n'est pas inféré ici.

## Centres géométriques issus de la scène alignée

| Roue | X (m) | Y (m) | Z (m) |
|---|---:|---:|---:|
| Avant gauche | +1,360170 | +0,796290 | 0,317250 |
| Avant droite | +1,360170 | −0,796290 | 0,317250 |
| Arrière gauche | −1,360170 | +0,801370 | 0,317250 |
| Arrière droite | −1,360170 | −0,801370 | 0,317250 |

Les dimensions des quatre maillages pneus sont `0,6345 × 0,1950 × 0,6345 m`. L'axe le moins étendu est `Y`, ce qui est cohérent avec l'axe d'essieu transversal du proxy. Les centres géométriques des jantes et des moyeux sont vérifiés à moins de 1 mm des centres des pneus.

## Résultats agrégés

| Paramètre | Mesure du proxy | Paramètre de projet |
|---|---:|---:|
| Empattement | 2 720,34 mm | 2 720 mm |
| Voie avant | 1 592,58 mm | 1 593 mm |
| Voie arrière | 1 602,74 mm | 1 603 mm |
| Rayon nominal du pneu | 317,25 mm | 317,25 mm |
| Point bas nominal du pneu | 0 mm | plan de sol `Z=0` du proxy |

Les contrôles de cohérence au seuil de 2 mm retrouvent les paramètres générés du véhicule.

## Distinction importante : origine de l'objet et centre du maillage

Dans la scène Blender, les quatre objets pneus ont une origine objet en `(0,0,0)`. Leurs géométries, via `matrix_world @ bound_box`, sont centrées aux quatre positions indiquées ci-dessus. Les matrices de référence ne doivent donc jamais être déduites de `obj.location` ou de l'origine locale des objets pneus ; elles utilisent les centres géométriques des maillages évalués.

## Reproduction et artefacts

- Script : `cad/vehicle/tools/audit_wheel_reference_frames_v1.py`.
- Rapport : `cad/reports/vehicle/four_wheel_reference_frames_v1.json`.
- Test : `tests/test_four_wheel_reference_frames_v1.py` (2 tests).

```bash
/snap/bin/blender -b \
  cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend \
  --python cad/vehicle/tools/audit_wheel_reference_frames_v1.py

MUJOCO_GL=egl python -m pytest -q tests/test_four_wheel_reference_frames_v1.py
```

Le script vérifie le hash du `.blend` dérivé et du fichier de paramètres avant/après lecture.

## Limites et décision

- Les repères sont définis sur les centres géométriques de maillages de pneus/jantes/moyeux dans un modèle paramétrique ; ils ne sont pas des datums constructeur certifiés.
- L'axe `+Y` est une référence d'essieu ; aucun angle de carrossage, chasse, pincement, inclinaison de pivot, géométrie de direction ou conformité de roulement n'est mesuré.
- `+Z` est indiqué comme axe de référence pour une future direction, mais aucun pivot de direction réel ni mécanisme orientable n'est présentement défini.
- Le contact `Z=0` ne représente ni l'écrasement de pneu, ni la charge du véhicule, ni le débattement de suspension, ni une pente de sol.
- Les contrôles à 2 mm comparent le proxy à ses propres paramètres de projet ; ils ne valident ni la finition US SE OEM, ni des tolérances de fabrication.
- Les roues, moyeux, roulements, porte-fusées, freins, arbres, fixations, synchronisation moteur ou signes de commande ne sont pas qualifiés.

**Décision :** `VEH-03` progresse pour la définition des quatre repères géométriques et des points de mesure du proxy. Il reste `PARTIAL` jusqu'à obtention de données d'assemblage/hub OEM et d'une validation mécanique.
