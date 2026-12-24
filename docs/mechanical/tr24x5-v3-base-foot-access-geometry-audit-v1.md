<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — audit géométrique des enveloppes d’accès

**Statut initial :** `BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY`  
**Périmètre :** présélection géométrique des 21 contrôles d’accès sur les trois architectures de pied de base A/B/C.

## Objectif

Compléter la grille qualitative de montage et d’inspection par une première vérification spatiale reproductible. Pour chaque critère, le relevé peut fournir :

- une enveloppe d’accès (outil, torche, contre-clé, opérateur, sonde, volume de préparation ou pièce à déposer) ;
- une enveloppe d’obstacle ;
- la base d’autorité géométrique et la référence de chaque enveloppe ;
- le dégagement minimal exigé et sa source ;
- les preuves, la date et le réviseur.

Les enveloppes sont des boîtes AABB (axis-aligned bounding boxes) décrites dans leur repère source propre, en millimètres. L’audit les normalise ensuite dans le repère cible `V3_PORTAL_GLOBAL` avant toute comparaison. Le repère source doit être déclaré séparément pour l’enveloppe d’accès et l’obstacle.

## Calcul effectué

Pour chaque axe, l’audit calcule le jeu positif entre deux boîtes. La séparation minimale est ensuite :

`d_AABB = hypot(gap_x, gap_y, gap_z)`

La norme euclidienne est calculée avec une fonction résistante aux dépassements intermédiaires. Si des bornes finies conduisent malgré tout à une séparation ou une étendue d’intersection non représentable, le contrôle est déclaré invalide au lieu de produire un dégagement infini susceptible de passer. Le volume de recouvrement est laissé indisponible (`null`) si seul son produit dépasse la plage numérique. Le résultat est une présélection conservatrice à condition que chaque boîte englobe réellement son objet ou son volume balayé et que les deux boîtes soient correctement exprimées dans le repère cible. Une boîte déjà globale utilise `coordinate_frame: V3_PORTAL_GLOBAL` et laisse la matrice à `null`. Une boîte issue d’un repère CAO local fournit une matrice homogène 4×4 `transform_to_v3_portal_global`, sa référence et son autorité de transformation. Un déplacement d’outil ou une dépose doit être renseigné par son enveloppe balayée complète, et non par une seule position.

Avant d’appliquer la matrice à l’enveloppe, l’audit vérifie quatre paires de points de recalage au minimum. Chaque paire associe un `point_id`, `local_xyz_mm` et `portal_global_xyz_mm`. Les résidus sont calculés en millimètres ; un écart maximal supérieur à la tolérance bloque la transformation et donc le calcul de dégagement. Trois points non colinéaires suffisent à définir l’orientation théorique, mais un quatrième point est imposé pour ajouter une vérification redondante. Le contrôle numérique de non-colinéarité est rapporté à l’échelle du nuage de points et à la précision flottante ; il ne fixe aucun espacement physique minimal.

L’audit calcule également, dans les deux repères, un indice de dispersion adimensionnel, le diamètre du réseau de datums (plus grande distance entre deux points) et l’espacement minimal entre deux datums distincts. Pour les points `pᵢ`, leur centroïde `c` et le diamètre `D`, l’indice est `max ‖(pᵢ − c) × (pⱼ − c)‖ / D²` pour `i < j`. Il est invariant à une translation, à un changement d’échelle et à l’ordre des points. Une valeur proche de zéro signale une distribution presque colinéaire ; une valeur plus élevée indique une meilleure dispersion relative autour du centroïde. Le diamètre et l’espacement minimal restent exprimés en millimètres afin de rendre visible l’échelle physique du réseau de mesure. Ces trois métriques sont des diagnostics à examiner, pas des seuils de conformité : aucun minimum de dispersion, de diamètre ou d’espacement n’est imposé et elles ne remplacent ni une tolérance de mesure sourcée ni une revue métrologique. Le calcul est quadratique en nombre de points. Si des coordonnées finies produisent malgré tout des distances non représentables en précision flottante, l’audit signale `*_POINT_SPREAD_NOT_COMPUTABLE` et bloque l’évidence au lieu de la qualifier à tort de colinéaire. Les coordonnées transformées `R × p + t` et les résidus individuels sont eux aussi contrôlés contre les dépassements non finis ; dans ce cas, le recalage est déclaré invalide. Les huit sommets de chaque boîte locale sont ensuite transformés, puis les bornes min/max globales englobantes sont recalculées. La convention de matrice est row-major, vecteurs colonnes, avec `p_global = R × p_local + t`, translation en millimètres. Les échelles, cisaillements, réflexions et transformations projectives sont rejetés. Les huit coins transformés sont également contrôlés : tout résultat non fini bloque la transformation au lieu de laisser passer des bornes infinies. Les relations sont distinguées : recouvrement volumique, contact/jeu nul et séparation. Un recouvrement ou un contact ne peut pas être déclaré PASS, même lorsque le seuil entré est nul. Une séparation sans exigence documentée donne seulement `GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD`.

## Conditions d’un résultat géométrique PASS

Le calcul ne peut produire `AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE` que lorsque :

1. les deux enveloppes ont des bornes min/max valides et une autorité `MEASURED_ON_HARDWARE`, `RELEASED_CAD` ou `AS_BUILT_VERIFIED` ;
2. chaque enveloppe possède une référence de source et un repère source explicite ;
3. pour chaque repère non global, la matrice 4×4 est un mouvement rigide droitier (rotation orthonormale de déterminant +1 et translation), avec une référence et une autorité de transformation vérifiées ;
4. au moins quatre points de recalage correspondants, uniques et identifiés sont renseignés en coordonnées locales et globales ; au moins trois points doivent être non colinéaires dans chacun des deux repères ;
5. la tolérance de recalage est positive, documentée et référencée ; l’autorité des points de recalage et la preuve de mesure sont renseignées ;
6. le résidu euclidien de chaque point transformé est calculé. Le résidu maximal doit rester inférieur ou égal à la tolérance, et le résidu RMS est conservé comme indicateur complémentaire ;
7. le réviseur, la date ISO et les références de preuve sont renseignés ;
8. le seuil de dégagement est numérique, non négatif et référencé ;
9. les boîtes transformées sont séparées et leur distance minimale est au moins égale au seuil.

Une déclaration `NOT_APPLICABLE` doit avoir une justification, un réviseur, une date et une preuve. Les champs non applicables ne requièrent pas de géométrie.

## Limites

Le contrôle du schéma vérifie également que les racines JSON sont des objets, que les architectures de référence et les architectures d’entrée sont des listes, que les codes et identifiants de critères sont des chaînes non vides, que `checks` est une liste et que le document d’entrée déclare exactement le schéma et le cas attendus. L’unité d’entrée est obligatoirement `mm` : les bornes et matrices sont interprétées en millimètres et aucune conversion implicite n’est effectuée. Les sept critères possèdent également un type d’enveloppe attendu ; le type déclaré dans chaque contrôle doit correspondre au contrat du critère (par exemple `SWEPT_ASSEMBLY_ENVELOPE` pour `assembly_sequence`). Une incohérence invalide le contrôle même si les boîtes numériques sont séparées. Les structures mal renseignées sont rapportées dans `schema_issues` (y compris les anomalies de la grille de référence) et bloquent la fermeture de l’audit au lieu de provoquer une erreur d’exécution. Les nombres JSON doivent aussi être convertibles en flottants finis : les entiers hors plage, booléens, infinis et NaN sont refusés par les validations numériques. Les identifiants de régions, références de CAO/métrologie, références de seuil, nom du réviseur et références de preuve doivent être des chaînes non vides ; un objet ou un nombre ne peut pas se substituer à une référence textuelle. Les autorités de géométrie, transformation et recalage doivent appartenir à la liste fermée des autorités vérifiées. Les valeurs de métadonnées mal typées ne sont pas recopiées telles quelles dans les champs de traçabilité, et l’export JSON interdit explicitement `NaN` et `Infinity`. Le rapport agrège séparément les statuts qualitatifs déclarés (`PASS`, `FAIL`, `BLOCKED`, `NOT_ASSESSED`, `NOT_APPLICABLE`) et les résultats géométriques ; une fermeture géométrique ne remplace donc pas une revue humaine.

Cette opération est un contrôle AABB large, pas une détection exacte de collision entre solides CAO, un contrôle de visibilité, une validation de couverture CND ou une étude d’ergonomie. La conversion suppose que les points correspondants proviennent bien des mêmes datums physiques et d’une mesure indépendante. L’audit vérifie la cohérence numérique des correspondances, mais ne peut pas certifier indépendamment l’identification des datums, l’étalonnage du moyen de mesure ou l’exactitude du relevé physique. Les boîtes peuvent se recouvrir alors que les solides réels ne se touchent pas ; c’est un faux positif conservateur possible. Une marge AABB suffisante n’est exploitable que si les enveloppes sont de vrais volumes englobants.

Même une vérification AABB positive ne prouve ni soudabilité, ni inspectabilité réelle, ni résistance structurelle, ni aptitude à la fabrication ou au levage. La sélection d’une architecture et la FEA restent interdites par cet audit.

## Fichiers

- Entrée vierge : `simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_geometry_input_template_v1.json`
- Script : `simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py`
- Sortie JSON : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.json`
- Export CSV : `simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1/tr24x5_v3_base_foot_access_geometry_audit_v1.csv`
- Tests : `tests/test_tr24x5_v3_base_foot_access_geometry_template.py` et `tests/test_tr24x5_v3_base_foot_access_geometry_audit.py`

Le JSON conserve les identifiants des points de recalage, chaque résidu individuel, le résidu maximal, le résidu RMS, les indices de dispersion, les diamètres et espacements minimaux locaux et portail, la tolérance et les références d’autorité/preuve. Le CSV expose ces éléments sous forme de colonnes synthétiques pour le tri et la revue.

## Baseline et régénération

Le modèle initial contient 3 architectures et 21 vérifications. Les 21 lignes restent bloquées parce qu’aucune enveloppe d’outil réelle, obstacle validé, mesure de dégagement ou exigence documentée n’a été fournie. Ce statut est attendu et ne doit pas être remplacé par des dimensions supposées.

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_access_geometry_template.py tests/test_tr24x5_v3_base_foot_access_geometry_audit.py
```

## Catalogue de départ des obstacles proxy

Un catalogue distinct des 7 membres du bâti proxy et des 2 enveloppes proxy de pieds est disponible dans `docs/mechanical/tr24x5-v3-base-foot-proxy-obstacle-catalogue-v1.md`. Ses 9 enregistrements sont uniquement des enveloppes schématiques provenant du manifeste V3 ; l’audit refuse explicitement de les traiter comme une géométrie physique vérifiée.
