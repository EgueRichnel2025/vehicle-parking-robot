<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — inventaire géométrique des maquettes de pied A/B/C

**Statut :** `PASS_MOCKUP_METADATA_AND_OBJECT_INVENTORY_ONLY`  
**Portée :** inventaire natif Blender, validation des compteurs d'objets et vérification des métadonnées non physiques des trois maquettes comparatives.  
**Date de référence :** 24 décembre 2026.

## Résultat reproductible

Le script `cad/robot/tools/audit_tr24x5_v3_base_foot_mockup_geometry_v1.py` ouvre successivement les trois fichiers `.blend` en lecture seule, inventorie les objets et leurs enveloppes dans le repère de scène, calcule le SHA-256 de chaque fichier et contrôle les métadonnées de statut.

| Variante | Objets natifs | Maillages | Surfaces à épaisseur nulle | Arêtes graphiques | Pièces physiques | Pièces libérées fabrication |
|---|---:|---:|---:|---:|---:|---:|
| A — Semelle continue | 58 | 53 | 1 | 52 | 0 | 0 |
| B — Trois sièges / cassette | 68 | 63 | 3 | 60 | 0 | 0 |
| C — Sabot démontable | 88 | 83 | 7 | 76 | 0 | 0 |

Les trois scènes satisfont les contrôles : compteur natif identique au manifeste, compteur de surfaces à épaisseur nulle attendu, absence d'objet `physical_component`, absence d'objet `dimensioned_for_fabrication`, maillages explicitement étiquetés non physiques, et scène sans autorisation structurelle. Les trois fichiers `.blend` sont référencés par leur empreinte SHA-256 dans le JSON de résultat.

## Interprétation

Le résultat confirme la cohérence des maquettes de présentation, pas la validité d'une liaison mécanique. Les géométries de sections restent des enveloppes proxy ; les raccords sont des surfaces sans épaisseur et des lignes de représentation. Les maquettes ne contiennent pas de pièces physiques de connecteur, trous, boulons, soudures, ancrages ou géométrie de dalle qualifiée.

Cet audit ne démontre donc ni le chemin de charge, ni les dégagements d'outillage/opérateur, ni l'accès d'inspection/CND, ni la faisabilité de fabrication. Il ne sélectionne pas A/B/C et n'autorise pas le dimensionnement, la FEA, la fabrication ou la mise en charge.

Le rapport détaillé recense 214 objets dans `simulation/results/tr24x5_v3_base_foot_mockup_geometry_audit_v1/` : JSON synthétique et CSV objet par objet avec types, rôles, métadonnées et bornes des maillages.

## Reproduction

```bash
blender -b -t 2 --python cad/robot/tools/audit_tr24x5_v3_base_foot_mockup_geometry_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_mockup_geometry_audit.py
```

La commande Blender doit être exécutée avant les tests, car le JSON/CSV sont des sorties générées. Les scènes `.blend` sources ne sont pas modifiées.
