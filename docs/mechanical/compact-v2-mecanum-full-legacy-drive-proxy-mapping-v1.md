# Compact V2 — cartographie complète des 40 anciens proxies de traction (V1)

**Date : 31 décembre 2026**  
**Statut : les 40 références historiques sont reliées aux 40 objets de l'étude de continuité ; aucune autorité physique ou libération industrielle n'est établie.**

## 1. Pourquoi étendre l'audit

La PR #60 avait traité Base_08/Base_09, soit les anciennes géométries de roue et de moyeu du coin code 8. La collection cachée contient en réalité 40 objets : cinq composants historiques pour chacun des huit coins (Front/Rear × 8/13/18/23). Cette étude cartographie les 40 références au lieu d'extrapoler à partir des seuls deux premiers objets.

Scène vérifiée en lecture seule :

cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend

Le fichier n'a pas été sauvegardé ni modifié.

## 2. Structure historique confirmée

Pour chaque coin de base b appartenant à {8, 13, 18, 23}, les objets historiques Base_b à Base_(b+4) correspondent respectivement à :

| Décalage | Rôle historique | Dimensions nominales relevées |
|---|---|---:|
| b+0 | roue cylindrique pleine | Ø90 × 44 mm |
| b+1 | moyeu cylindrique plein | Ø38 × 8 mm |
| b+2 | enveloppe de motoréducteur | 85 × 42 × 38 mm |
| b+3 | enveloppe de contrôleur | 70 × 34 × 6 mm |
| b+4 | essieu cylindrique court | Ø22 × 46 mm |

Les 40 objets résident dans la collection :

90 | Original solid wheel, hub and short axle proxies | hidden reference

Ils sont tous masqués dans la vue et au rendu, et portent superseded_by_study_variant=True. Ils sont tous des maillages ouverts/non-manifold. Les roues, moyeux et essieux sont des surfaces cylindriques séparées en trois composantes [80, 40, 40] sommets ; les boîtes de motoréducteur et de contrôleur sont constituées de six faces planes disjointes (24V/30E/12F, six composantes de quatre sommets).

## 3. Cartographie des objets de l'étude

Les 40 objets historiques sont reliés sans ambiguïté à huit sous-assemblages de l'étude :

| Rôle | Objet candidat par coin | Traitement |
|---|---|---|
| Roue | DRIVE_WHEEL_RING (Front/Rear, 8/13/18/23) | cylindre percé en anneau |
| Moyeu | WHEEL_HUB_RING (Front/Rear, 8/13/18/23) | cylindre percé en anneau |
| Motoréducteur | GEARBOX_ENVELOPE (Front/Rear, 8/13/18/23) | enveloppe copiée, même emplacement |
| Contrôleur | CONTROLLER_ENVELOPE (Front/Rear, 8/13/18/23) | enveloppe copiée, translatée vers le tunnel |
| Arbre | CONTINUOUS_OUTPUT_SHAFT (Front/Rear, 8/13/18/23) | arbre continu plus long |

Bilan de la cartographie : **40/40 paires retrouvées et contrôlées** (8 roues, 8 moyeux, 8 enveloppes de motoréducteur, 8 enveloppes de contrôleur et 8 arbres).

### Roues et moyeux

Les nouveaux anneaux sont fermés/manifold et conservent les enveloppes AABB nominales des anciennes cylindres :

- roue : OD environ 90 mm, largeur 44 mm, alésage de scénario Ø38,2 mm ;
- moyeu : OD environ 38 mm, largeur 8 mm, alésage de scénario Ø22,2 mm.

Les AABB correspondent à moins de 0,001 mm. Les alésages sont des valeurs de scénario ; ce ne sont pas des ajustements validés.

### Motoréducteurs et contrôleurs

Les copies candidates conservent les dimensions et le maillage des boîtes historiques, mais restent des enveloppes génériques à six faces disjointes, sans volume fermé. Le motoréducteur n'est pas remplacé par un modèle interne fournisseur. Le contrôleur est déplacé de 24 mm vers le tunnel central, sans modification de sa géométrie locale.

Subtilité de métadonnées : les copies de motoréducteur et de contrôleur ont hérité de superseded_by_study_variant=True, car elles sont créées par copie après le marquage de l'objet historique. Pour distinguer les références historiques des enveloppes de l'étude, il faut donc examiner aussi leur nom, leur parent DRIVE_CORNER_ROOT et leur topology_role ; ne pas s'appuyer uniquement sur ce booléen.

### Arbres

Les huit courts essieux proxy Ø22 × 46 mm sont remplacés par huit arbres continus fermés/manifold d'environ Ø22 × 98 mm. Chaque arbre enveloppe l'ancien axe court, pénètre nominalement de 13 mm dans l'enveloppe de motoréducteur et s'engage sur 8 mm dans le moyeu. Aucun épaulement, accouplement, palier de sortie ou retenue axiale n'est défini.

## 4. Contrôle du déplacement contrôleur/arbre

L'écran AABB monde sur les huit coins confirme un intervalle nominal entre contrôleur déplacé et arbre continu d'environ **14,99998 à 14,99999 mm**. Ce résultat reproduit le dégagement de packaging de la variante ; il ne mesure pas le cheminement des connecteurs, câbles, la ventilation, la fixation ou l'accès de maintenance.

## 5. Synthèse topologique

| Famille de candidats | Nombre | Topologie |
|---|---:|---|
| Anneaux de roue et moyeu | 16 | fermés/manifold, une composante |
| Arbres continus | 8 | fermés/manifold, une composante |
| Enveloppes motoréducteur et contrôleur | 16 | ouvertes, six faces disjointes |
| Total candidats mappés | 40 | 24 fermés / 16 enveloppes ouvertes |

Les 16 boîtes restent des enveloppes, pas des solides physiques. Leur ouverture est explicitement conservée dans le rapport et ne doit pas être interprétée comme une preuve d'interférence ou de dégagement solide.

## 6. Décision et limites

- Les 40 géométries historiques peuvent être conservées comme références masquées et ne doivent pas être comptées comme pièces actives de l'étude de continuité.
- Les candidats de remplacement constituent une variante de packaging seulement.
- La scène de base est une scène de présentation/CAD proxy ; cette cartographie n'établit pas une correspondance avec une pièce constructeur, une pièce mesurée ou un assemblage réel.
- Aucun ajustement, tolérance, matière, couple moteur, rapport, palier, liaison arbre/moyeu, retenue axiale, charge, fatigue, FEA, essai physique ou libération de fabrication/levage n'est validé.
- ROB-02 et MOB-01 restent BLOCKED.

## 7. Validation indépendante

Le validateur rouvre la scène sans la sauvegarder et recalcule les 40 correspondances, les drapeaux de provenance, les topologies, les déplacements du contrôleur et les huit dégagements AABB contrôleur/arbre. Résultat : INDEPENDENT_REOPEN_VALIDATION_PASSED. Le SHA-256 de la scène source est identique avant et après.

## 8. Artefacts

- Audit : simulation/experiments/mechanical-design/audit_compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.py
- Rapport : simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json
- Validateur indépendant : simulation/experiments/mechanical-design/validate_compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.py
- Validation : simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1_validation.json
- Tests : tests/test_mecanum_full_legacy_drive_proxy_mapping_v1.py
