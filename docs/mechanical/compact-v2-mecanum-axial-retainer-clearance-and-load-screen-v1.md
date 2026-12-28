# Compact V2 — dégagement de la retenue axiale Mecanum et sensibilité aux charges axiales

**Date :** 28 décembre 2026  
**Statut :** `NO_SIGNIFICANT_CLEARANCE_INTERFERENCES_FOUND`  
**Décision :** l'enveloppe actuelle du capuchon et de la vis M6 a été vérifiée sur les huit coins contre le châssis proxy, les enveloppes d'équipements, les pièces adjacentes de roue et les volumes de dégagement sous caisse disponibles. Un écran de demande axiale paramétrique a aussi été réalisé. Les résultats ne constituent ni une capacité admissible ni une libération.

## 1. Périmètre de l'audit géométrique

Scène étudiée :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend`

Pièces candidate évaluées sur chacun des huit coins :
- `CANDIDATE_AXIAL_RETAINER_CAP` : bride Ø26 × 2 mm, pilote Ø21,8 × 2 mm ;
- `CANDIDATE_M6_AXIAL_RETAINING_SCREW` : vis centrale M6 × 1, tête Ø10 × 4 mm, engagement représenté 10 mm, dépassement global 6 mm hors face extérieure du monobloc.

Obstacles inclus : 16 maillages du châssis proxy `Compact_v2_Actual_Base_CAD`, 13 enveloppes de dégagement sous caisse (y compris celles masquées dans la vue), 16 enveloppes de réducteurs/contrôleurs et toutes les pièces adjacentes de chaque coin. Les anciens shaft, moyeu et monobloc de référence remplacés par leurs copies candidates ont été exclus de la liste d'obstacles ; les copies candidates et le monobloc candidat restent évalués dans leurs interfaces propres.

## 2. Résultats de dégagement

| Mesure de proximité échantillonnée | Capuchon | Vis M6 |
|---|---:|---:|
| Pièce de roue adjacente la plus proche | 3,506 mm | 8,695 mm |
| Châssis proxy | 40,371 mm | 30,371 mm |
| Enveloppes réducteur/contrôleur | 85,371 mm | 75,371 mm |
| Enveloppes de dégagement sous caisse | 767,856 mm | 775,859 mm |

Les distances ci-dessus sont des minima entre sommets de chaque maillage et triangles du maillage opposé, dans les enveloppes triangulées sauvegardées. Ce sont des distances discrètes de proximité, pas une distance minimale analytique continue. Le voisin immédiat identifié est l'enveloppe proxy `MECANUM_HOLLOW_HUB_SLEEVE` de la roue correspondante.

### Contrôle d'intersection volumique

- 8 coins évalués ;
- 64 paires candidates détectées par recouvrement AABB ;
- 64 booléens `INTERSECT / Exact` exécutés ;
- aucune intersection positive au seuil de 1e-6 mm³ ;
- volume maximum mesuré : 0 mm³.

Le contrôle inclut les volumes de dégagement masqués dans la vue Blender. Il ne couvre que la pose nominale enregistrée. Il ne simule pas la suspension, le braquage, la déformation, le déplacement des roues, les tolérances ni l'accès réel à l'outil de montage. Les volumes de dégagement et les composants du véhicule restent des proxies, pas une CAO OEM complète.

## 3. Base de calcul de la demande axiale

Aucune charge de service axiale n'est présente dans les entrées de mission actuelles. Une vis unique est donc supposée reprendre **la totalité** de chaque force axiale hypothétique ; aucun partage de charge n'est crédité.

Pour une vis M6 × 1, l'aire de traction nominale utilisée est issue de :

`As = π/4 × (d − 0,9382 P)² = 20,123 mm²`

Les surfaces projetées de contact sont extraites des enveloppes :
- sous la tête de vis : `π/4 × (10² − 6,5²) = 45,357 mm²` ;
- entre capuchon et face du moyeu : `π × (13² − 11,1²) = 143,854 mm²`.

Le perçage Ø5 × 10,2 mm est utilisé seulement pour calculer une surface cylindrique de référence `π × 5 × 10 = 157,080 mm²`. Cette surface n'est **pas** l'aire de cisaillement des filets ISO et ne permet pas de calculer l'arrachement du taraudage.

## 4. Balayage paramétrique — une vis reprend tout l'effort

| Force axiale hypothétique | Traction nominale M6 | Pression moyenne tête/capuchon | Pression moyenne capuchon/moyeu |
|---:|---:|---:|---:|
| 50 N | 2,48 MPa | 1,10 MPa | 0,35 MPa |
| 100 N | 4,97 MPa | 2,20 MPa | 0,70 MPa |
| 250 N | 12,42 MPa | 5,51 MPa | 1,74 MPa |
| 500 N | 24,85 MPa | 11,02 MPa | 3,48 MPa |
| 1 000 N | 49,69 MPa | 22,05 MPa | 6,95 MPa |
| 2 000 N | 99,39 MPa | 44,09 MPa | 13,90 MPa |
| 3 000 N | 149,08 MPa | 66,14 MPa | 20,85 MPa |
| 5 000 N | 248,47 MPa | 110,24 MPa | 34,76 MPa |

Ces valeurs sont des demandes nominales moyennes calculées sur des sections/surfaces idéalisées. Elles ne sont comparées à aucun admissible : classe de vis, matériau de l'arbre, matériau du capuchon, état de surface, précharge et limite de contact ne sont pas établis.

## 5. Points qui empêchent encore une conclusion de résistance

1. La charge axiale réelle et son sens (traction, poussée, chocs, freinage) doivent être définis à partir de l'architecture réelle du moteur et des efforts roue.
2. La classe de vis M6, son fabricant, sa géométrie réelle de tête et son mode de blocage ne sont pas sélectionnés.
3. Les filets M6 ne sont pas modélisés ; la résistance du taraudage dans l'arbre (arrachement, engagement effectif, premier filet chargé) n'est pas calculée.
4. La précharge, le glissement, la perte de précharge, le desserrage et la fatigue ne sont pas vérifiés.
5. Les pressions sous tête et au contact capuchon/moyeu sont uniformisées ; les bords, défauts de planéité et concentrations locales sont absents.
6. Les 6 mm de dépassement restent à confirmer dans une CAO complète du véhicule et avec l'accès à l'outil de montage.

**ROB-02 reste `BLOCKED`.** La variante ne peut être utilisée pour fabriquer, essayer en charge ou mettre en mouvement la plateforme.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_axial_retainer_assembly_clearance_and_load_v1.py
python3 -m pytest -q tests/test_mecanum_axial_retainer_assembly_clearance_and_load_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_axial_retainer_assembly_clearance_and_load_v1.py`
- Résultats : `simulation/results/compact_v2_mecanum_axial_retainer_assembly_clearance_and_load_v1.json`
- Balayage CSV : `simulation/results/compact_v2_mecanum_axial_retainer_axial_load_sweep_v1.csv`
- Tests : `tests/test_mecanum_axial_retainer_assembly_clearance_and_load_v1.py`


## Mise à jour — géométrie de tête M6 normalisée

La surface sous tête de la section 3 ci-dessus était calculée sur une enveloppe proxy Ø10 mm et ne doit plus servir de référence pour une vis M6 à tête bouton normalisée. Le recalcul ISO 7380-1:2022 est consigné dans `docs/mechanical/compact-v2-mecanum-iso7380-m6-head-screen-v1.md` : face d'appui minimale Ø9,26 mm, aire annulaire projetée autour du passage Ø6,5 mm de 34,16 mm² et pression moyenne idéale de 146,36 MPa à 5 kN. La vis exacte n'est pas sélectionnée et la pression reste une moyenne géométrique sans admissible matériau.


## Dégagement V4 — enveloppe M6 ISO 7380-1

La variante V4 et son audit dédié contrôlent l'enveloppe cylindrique maximale Ø10,5×3,3 mm sur les huit coins. Les résultats détaillés et limites sont consignés dans `docs/mechanical/compact-v2-mecanum-iso7380-m6-head-envelope-clearance-v4.md`. Le balayage V4 utilise désormais l'aire d'appui minimale ISO 7380-1 (34,16 mm² autour du passage Ø6,5), pas l'ancienne aire proxy Ø10. Aucun des résultats V4 ne constitue une acceptation véhicule ou structurelle.
