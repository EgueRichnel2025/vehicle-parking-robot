# Compact V2 Mecanum — registre d'autorité et d'interfaces du train de traction V1

**Date :** 31 décembre 2026  
**Statut :** `TRACTION_DRIVE_INTERFACES_INCOMPLETE_NO_PHYSICAL_AUTHORITY`  
**Décision :** consolidation des preuves existantes ; aucune géométrie physique, aucun accouplement, roulement, ajustement, dispositif de retenue ou assemblage n'est approuvé. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Objet et périmètre

Après la cartographie des 40 anciennes références de traction, ce registre réconcilie les audits existants des arbres, moyeux, monoblocs, supports, logements 62/22, retenues et extrémités d'arbres. Il vise à éviter de traiter des variantes CAO indépendantes comme un assemblage complet ou des enveloppes nominales comme des interfaces fabricant.

L'audit est volontairement **non destructif et sans Blender** : il lit les rapports JSON existants, vérifie leurs empreintes et rapproche leurs conclusions. Aucun fichier `.blend` n'est chargé, modifié ou enregistré par ce nouvel audit. Il ne remplace aucun contrôle géométrique amont et ne constitue pas une validation physique.

## 2. Découverte et provenance des références

L'audit de référence cartographie **40/40 objets historiques** (cinq références × huit coins) et vérifie 40 correspondances sans échec. Les 40 anciens maillages sont cachés et marqués comme références remplacées. Les candidats de roue, moyeu et arbre sont des maillages fermés/manifold ; les huit enveloppes de réducteur et les huit enveloppes de contrôleur restent des surfaces génériques ouvertes. Le jeu AABB contrôleur/arbre d'environ 15 mm est un simple écran de packaging, pas une distance de sécurité approuvée.

Cette cartographie établit la provenance des références de l'étude. Elle **n'établit pas** que les anciens objets ou leurs remplaçants représentent une géométrie OEM, un relevé métrologique ou une pièce physique connue. Le rapport source déclare explicitement l'autorité géométrique physique `NOT_ESTABLISHED_BY_THIS_REFERENCE_STUDY`.

## 3. Les branches CAO ne forment pas encore un assemblage unique

Deux variantes de support distinctes descendent du même candidat de supports jumelés :

| Branche | Résultat de packaging | Limite décisive |
|---|---|---|
| Supports annulaires OD32/ID22,4, puis selles intégrées OD40/ID22,4 × 6 mm | La couverture projetée de face passe d'environ 62,0 % à 100 % sur les 16 sites ; aucune intersection volumique positive selle/arbre détectée dans le candidat. | Rail de base proxy ; matériau, attache, ajustement, charges et section autoritative absents. |
| Logement de deux enveloppes SKF 62/22 | Huit manchons OD64/ID44 × 40 mm ; deux poches Ø50,1 × 14,2 mm par manchon ; entraxe des centres de roulements d'environ 26 mm. | Les roulements restent des enveloppes, le grand manchon dépasse d'environ 23 mm au-dessus du longeron proxy et les fits/retenues restent ouverts. |

La branche « selles annulaires » et la branche « logement 62/22 » ont des fichiers `.blend` dérivés et des empreintes distinctes. Elles sont des **candidates sœurs** issues du candidat de supports jumelés ; les rapports ne démontrent pas leur fusion dans un même assemblage CAO. La plaque de retenue de bague extérieure et les diagnostics d'extrémité d'arbre se rattachent à la branche 62/22, pas automatiquement à la branche selle.

Il ne faut donc pas additionner leurs résultats, annoncer une architecture intégrée, ni reprendre la selle OD40 comme si elle était déjà présente dans le logement OD64.

## 4. État des dix interfaces critiques

| Interface | État constaté | Conséquence / entrée de clôture |
|---|---|---|
| Motoréducteur → arbre de sortie | `OPEN_PHYSICAL_SOURCE_MISSING` — insertion de l'arbre d'environ 13 mm dans une enveloppe générique de carter ; aucun arbre de sortie fabricant ni palier de réducteur défini. | Obtenir le CAD/plan du motoréducteur, diamètre/tolérances, épaulements, paliers, vitesses et couples continu/pointe/blocage. |
| Arbre → moyeu | `OPEN_NO_TORQUE_COUPLING` — recouvrement axial nominal d'environ 8 mm, mais jeu radial d'environ 0,100 mm ; pas de liaison transmissible modélisée. Le moyeu de 8 mm est environ 6 mm plus court que la plus petite longueur de clavette 6×6 de 14 mm citée pour un arbre nominal de 22 mm. | Figer le diamètre réel et choisir une liaison avec tolérances, matériaux, longueur d'engagement et spectre de couple vérifiés. |
| Moyeu → monobloc | `OPEN_NO_CONTACT_OR_COUPLING` — jeu radial d'environ 0,600 mm et jeu axial d'environ 0,371 mm. La couronne du monobloc n'a qu'environ 2,90 mm de largeur radiale ; le concept à six ergots reste non construit/non choisi. | Définir une transmission positive du couple, valider les ligaments, les contacts et la retenue axiale, puis vérifier l'assemblage. |
| Support radial arbre → châssis | `PARALLEL_CAD_CANDIDATES_NOT_INTEGRATED` — selle annulaire et logement 62/22 sont deux branches séparées. | Obtenir la section réelle du longeron et son matériau ; sélectionner une architecture unique et concevoir son attache ainsi que son chemin de charge. |
| Roulements et fits | `DIMENSIONAL_ENVELOPE_ONLY_NOT_SELECTED` — le SKF 62/22 (22×50×14 mm) sert de référence d'enveloppe ; 16 objets sont des enveloppes CAD, pas des roulements insérés. | Fixer la cinématique, les références réelles, les fits arbre/logement, charges, vitesse, durée de vie, lubrification et étanchéité. |
| Retenue de bague extérieure | `OPEN_RETENTION_AND_TOOL_ACCESS` — plaque-annulaire fictive OD64/ID44 × 1,2 mm ; jeu axial restant côté OUTBOARD d'environ 0,429 mm. | Pas de vis, filetage, tête, accès outil ou capacité de retenue validés. Revoir le paquet et l'architecture de retenue. |
| Retenue de bague intérieure | `OPEN_AXIAL_CORRIDOR_AND_ASSEMBLY` — corridors AABB environ 5,000 mm INBOARD et 1,629 mm OUTBOARD. Une sonde de 1,6 mm laisse environ 0,029 mm sur le corridor OUTBOARD minimal. | Ne pas transformer cette sonde en cote. Reconcevoir arbre, épaulements, retenue et séquence d'insertion ensemble. |
| Accès aux extrémités d'arbre | `OPEN_BOTH_ENDS_RECESSED` — extrémité INBOARD en retrait d'environ 13,000 mm dans l'AABB du carter générique ; extrémité OUTBOARD en retrait d'environ 2,371 mm dans l'AABB du carrier. | Aucun siège externe de circlip/écrou démontré ; redessiner arbre, carter et carrier ensemble. |
| Prolongement OUTBOARD | `GEOMETRY_SCREEN_ONLY_LEGACY_OPEN_PROXY_AMBIGUITY` — 72 vérifications de voisins fermés sans intersection positive ; quatre diagnostics positifs contre les anciennes bases ouvertes/non-manifold, déjà ambigus au cas de base. | Aucune longueur finale ou retenue choisie. Résoudre l'autorité de la base et l'interface d'extrémité avant de prolonger l'arbre. |
| Autorité géométrique et base d'efforts | `NOT_ESTABLISHED` — 40 références historiques cartographiées, mais 16 enveloppes de carter/contrôleur restent génériques et ouvertes. Le pic de couple roue logiciel est 3,854965 N·m sur une mission simulée ; aucune limite vérifiée de couple roue n'est configurée. | Obtenir géométrie révisionnée ou métrologie, matériaux/procédés, limites OEM et spectre d'efforts/impacts mesuré. Le couple simulé n'est pas une capacité fabricant ni une limite de conception. |

## 5. Découpage des preuves amont

Le registre est construit à partir des rapports suivants :

- `simulation/results/compact_v2_mecanum_physical_load_path_v1.json`
- `simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json`
- `simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json`
- `simulation/results/compact_v2_mecanum_62_22_inner_race_retention_access_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json`
- `simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json`

Le rapport machine enregistre le SHA-256 de chaque JSON source ainsi que, lorsque disponible, l'empreinte avant/après de sa scène source. Le validateur indépendant rouvre les dix rapports, recalcule les empreintes et contrôle la filiation des branches.

## 6. Ordre de résolution recommandé

1. **Autorité d'entrée :** recevoir le modèle/plan contrôlé du motoréducteur et de son arbre de sortie, la géométrie réelle du châssis, les matériaux et les limites constructeur.
2. **Architecture support :** choisir une seule branche cohérente (selle annulaire ou logement 62/22) avant toute intégration ; résoudre les fixations et le transfert de charge au longeron réel.
3. **Chemin de couple et retenue :** fermer arbre–moyeu et moyeu–monobloc ; définir la cinématique et les retenues axiales des bagues intérieure et extérieure avec leur séquence de montage.
4. **Dimensionnement :** sélectionner roulements/fits à partir des charges, vitesses, cycles, chocs, température et environnement établis ; vérifier matériaux, contacts, fatigue et accès maintenance.
5. **Validation :** produire une CAO assemblée reconciliée, effectuer les calculs/FEA appropriés et corréler avec des essais physiques instrumentés avant toute libération.

## 7. Décision de libération

Aucune des dix interfaces n'est déclarée complète et physiquement autoritative par ce registre. Il ne sélectionne aucun motoréducteur, arbre, clavette, moyeu, ergot, roulement, fit, circlip, écrou, vis, soudure, matériau ou procédé. Il ne constitue ni dimensionnement structural, ni FEA, ni essai, ni autorisation de fabrication ou de fonctionnement en charge.

- `ROB-02`: `BLOCKED`
- `MOB-01`: `BLOCKED`
- Géométrie physique autoritative : non établie.
- Capacité structurelle, fabrication et opération chargée : non autorisées.

## 8. Reproduction

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_traction_drive_interface_authority_v1.py
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_traction_drive_interface_authority_v1.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_mecanum_traction_drive_interface_authority_v1.py
```

Artefacts :

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_traction_drive_interface_authority_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1.json`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_traction_drive_interface_authority_v1.py`
- Résultat de validation : `simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1_validation.json`
- Tests : `tests/test_mecanum_traction_drive_interface_authority_v1.py`
- Registre projet : `docs/project/project-task-register-v1.csv`
