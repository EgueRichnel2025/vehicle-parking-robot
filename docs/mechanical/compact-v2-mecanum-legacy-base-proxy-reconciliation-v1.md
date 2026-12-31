# Compact V2 Mecanum — réconciliation des anciens proxies Base_08/Base_09 (V1)

**Date : 31 décembre 2026**  
**Statut : anciens proxies classés comme références de comparaison remplacées ; géométrie physique source encore non résolue.**

## 1. Objet

Le contrôle du prolongement OUTBOARD des arbres de sortie avait produit quatre intersections booléennes positives avec Front_Compact_v2_Base_08/09 et Rear_Compact_v2_Base_08/09. Les quatre objets étaient ouverts/non-manifold. Cette étude détermine leur rôle dans la scène, les compare aux objets de remplacement code 8 et précise comment les prochains audits doivent les traiter.

Scène ouverte en lecture seule :

cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend

Aucune géométrie n'a été déplacée, supprimée, réparée ou sauvegardée dans cette scène.

## 2. Provenance et état de visibilité

Les quatre objets se trouvent dans la collection :

90 | Original solid wheel, hub and short axle proxies | hidden reference

Ils portent tous la propriété superseded_by_study_variant=True. Ils sont masqués au rendu et à la vue courante (hide_render=True, hide_get=True, visible_get=False). Ces propriétés et cette collection indiquent explicitement des références historiques remplacées, et non les objets de remplacement de l'étude courante.

## 3. Topologie des anciens maillages

Les quatre anciens objets ont la même signature topologique :

| Mesure | Résultat par objet |
|---|---:|
| Sommets | 160 |
| Arêtes | 314 |
| Faces triangulaires | 156 |
| Composantes disjointes | 3 |
| Arêtes non-manifold | 160 |
| Arêtes de bord | 160 |

La décomposition des composantes est [80, 40, 40] sommets. La composante de 80 sommets forme la peau latérale ouverte. Les deux composantes de 40 sommets sont planes, ont chacune 38 triangles, 40 arêtes de bord et une caractéristique d'Euler égale à 1 : ce sont deux disques triangulés avec une seule boucle de bord chacun. Elles n'ont pas de boucle intérieure correspondant à un alésage. Les trois surfaces ne sont pas soudées entre elles et ne constituent pas un solide fermé/manifold.

L'enveloppe Base_08 correspond à environ 90 × 90 × 44 mm ; Base_09 à environ 38 × 38 × 8 mm. Ces anciennes enveloppes ressemblent donc à des cylindres pleins facettisés, et non aux anneaux percés de l'étude courante.

## 4. Correspondance avec les candidats d'étude code 8

Les anciens objets ont chacun une enveloppe AABB monde égale à celle du candidat annulaire code 8 correspondant, avec un écart maximal inférieur ou égal à 1e-7 m :

| Ancienne référence | Objet de remplacement d'étude | OD déclaré | Alésage déclaré | Largeur axiale |
|---|---|---:|---:|---:|
| Front/Rear Base_08 | DRIVE_WHEEL_RING (Front/Rear, code 8) | 90 mm | 38,2 mm | 44 mm |
| Front/Rear Base_09 | WHEEL_HUB_RING (Front/Rear, code 8) | 38 mm | 22,2 mm | 8 mm |

Les quatre objets de remplacement ont chacun un maillage fermé/manifold (256 sommets, 388 arêtes, 132 faces, une composante, zéro arête de bord et zéro arête non-manifold). Les propriétés géométriques déclarent les alésages centraux qui manquent aux vieux disques pleins.

Il s'agit toujours de proxies de packaging : leurs propriétés indiquent PACKAGING_STUDY_ONLY_NOT_RELEASED. Ils ne deviennent pas pour autant des pièces physiques approuvées, des plans d'usinage ou une source CAO constructeur certifiée.

## 5. Réinterprétation des quatre booléens positifs

Le rapport du prolongement d'arbre avait déjà relevé les quatre intersections suivantes entre les arbres existants code 8 et les anciens proxies :

- Base_08 : environ 15 180,993 mm³ par plateforme ;
- Base_09 : environ 3 036,193 mm³ par plateforme.

Ces sorties booléennes positives sont cohérentes avec une enveloppe cylindrique historique qui ferme le disque central, alors que le candidat annulaire de l'étude comporte un alésage traversant. Les entrées historiques restent néanmoins des surfaces ouvertes et disjointes ; leur résultat booléen ne doit pas être promu en collision solide faisant autorité.

Le rapport d'extension contrôlait séparément les anneaux d'étude fermés/manifold dans son jeu de 72 contrôles exacts : aucune intersection volumique positive ni erreur booléenne n'y avait été relevée. La comparaison actuelle explique donc la divergence de rôle des deux familles de géométrie.

## 6. Décision pour les prochains audits

1. **Conserver** Base_08/Base_09 dans la scène source comme références cachées de provenance ; ne pas les supprimer ni les réparer en place.
2. **Exclure** ces anciens objets des ensembles de collision des candidats courants fermés/manifold. Les booléens positifs historiques restent signalés, mais ne sont pas utilisés comme preuve d'interférence des anneaux code 8.
3. **Contrôler** les objets DRIVE_WHEEL_RING et WHEEL_HUB_RING correspondants lorsque l'étude de packaging courante est le périmètre voulu.
4. **Ne pas confondre** les proxies d'étude avec une géométrie physique approuvée. Si une source physique réelle doit conserver la géométrie cylindrique pleine historique, le passage de l'arbre serait au contraire une incompatibilité à résoudre.

## 7. Validation et limites

- 4 anciens objets réouverts et reclassés ; 4 correspondances AABB avec les candidats code 8.
- 4 anciens maillages ouverts/non-manifold ; 4 paires de surfaces terminales identifiées comme disques triangulés à une seule boucle de bord.
- 4 objets de remplacement fermés/manifold.
- Validation indépendante par réouverture réussie.
- SHA-256 de la scène source identique avant/après ; aucun enregistrement Blender effectué.
- Aucun ajustement, jeu fonctionnel, chaîne de tolérances, matériau, charge, FEA, fatigue, essai physique, accès d'outil, assemblage ou fabrication validé.
- ROB-02 et MOB-01 restent BLOCKED.

La question de la géométrie physique source demeure ouverte. Le classement des références historiques résout la portée des contrôles de packaging dans cette scène, pas la définition finale d'une roue, d'un moyeu ou d'un arbre fabriqué.

## 8. Artefacts

- Audit : simulation/experiments/mechanical-design/audit_compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.py
- Rapport : simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.json
- Validateur indépendant : simulation/experiments/mechanical-design/validate_compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.py
- Validation : simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1_validation.json
- Tests : tests/test_mecanum_legacy_base_proxy_reconciliation_v1.py
