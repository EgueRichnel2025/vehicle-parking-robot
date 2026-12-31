# Compact V2 Mecanum — écran de prolongement des arbres de sortie côté OUTBOARD (V1)

**Date : 31 décembre 2026**  
**Statut : prolongement droit Ø22 géométriquement libre sur les solides fermés contrôlés ; géométries de base importées ouvertes encore ambiguës ; aucune retenue sélectionnée.**

## 1. Objet

Les audits précédents ont établi que les extrémités d'arbres actuelles sont en retrait d'environ 2,371 mm dans l'enveloppe axiale extérieure du carrier et d'environ 3,621 mm dans l'enveloppe de la face externe du cap spider à neuf lobes. Aucun bout d'arbre ne présente de portée externe accessible pour une retenue axiale rapportée.

Cette étude teste une direction de reconception : prolonger chaque arbre de sortie droit Ø22, sans réduire son diamètre ni introduire encore de gorge, filetage, écrou, circlip ou épaulement. Le but est de savoir si une portion d'arbre pourrait dépasser le cap spider, non de figer sa longueur de fabrication ou de sélectionner un dispositif de retenue.

Scène source lue en lecture seule :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend`

## 2. Enveloppe de prolongement

| Paramètre | Enveloppe étudiée |
|---|---:|
| Diamètre nominal continu | 22 mm |
| Face externe du carrier à partir de l'extrémité actuelle | ~2,371 mm |
| Face externe du cap spider à partir de l'extrémité actuelle | ~3,621 mm |
| Dépassement exploratoire au-delà du cap spider | 0,5 / 1 / 2 / 3 / 4 / 6 / 8 mm |
| Prolongement total maximal depuis l'extrémité actuelle | ~11,621 mm |
| Chevauchement de sonde dans l'arbre existant | 0,05 mm, uniquement pour stabiliser le booléen |

La sonde maximale contient les essais plus courts : elle va de 0,05 mm à l'intérieur de l'arbre d'origine jusqu'à 8 mm au-delà de la face externe du cap spider. Chaque sonde est un cylindre diagnostique aligné sur l'axe Y monde. Le chevauchement de 0,05 mm n'est ni une cote de joint, ni une tolérance, ni une marge de fabrication.

## 3. Périmètre et résultats

Les huit arbres (Front/Rear × quatre coins) sont inspectés. Pour chacun, les maillages voisins appartenant à la même racine cinématique sont filtrés par AABB puis contrôlés par booléen Blender EXACT lorsque leur topologie est fermée/manifold.

Résultats de la sonde maximale :

- 8 prolongements recréés ;
- 72 contrôles booléens exacts sur des voisins fermés/manifold ;
- 0 intersection volumique positive et 0 erreur booléenne sur ces 72 contrôles ;
- les objets contrôlés comprennent les deux plaques carrier, les plaques latérales, le renfort spider monobloc, le cap spider, les anneaux de roue/moyeu et les axes traversants qui recoupent la boîte de la sonde ;
- la longueur de prolongement jusqu'à la face du cap est d'environ 3,621 mm sur les huit sites ; la sonde maximale ajoute ensuite 8 mm de dépassement exploratoire.

Sur les solides fermés présents dans cette scène, une continuation droite Ø22 jusqu'à 8 mm au-delà du cap spider ne montre donc pas d'intersection positive. C'est un résultat de packaging intéressant, pas une validation de pièce.

## 4. Proxies de base ouverts : ambiguïté préexistante

Quatre contrôles supplémentaires concernent les anciens maillages importés `Front_Compact_v2_Base_08/09` et `Rear_Compact_v2_Base_08/09` : deux pour les arbres existants et deux pour les sondes de prolongement. Ils sont tous ouverts/non-manifold (trois composantes, 160 arêtes non-manifold et 160 arêtes de bord sur les objets examinés). Les booléens renvoient des volumes positifs, mais ces volumes ne sont pas une preuve fiable d'interférence solide.

Point essentiel : les mêmes intersections booléennes positives existent déjà entre les arbres actuels non prolongés et ces proxies. Elles ne sont donc pas provoquées uniquement par le prolongement. Leur rôle dans l'assemblage final doit être clarifié et leur géométrie fermée/autoritative rétablie avant toute conclusion globale de dégagement.

## 5. Décision

Le prolongement droit Ø22 est conservé comme **direction géométrique candidate** pour donner une extrémité accessible au-delà du cap spider. Aucune longueur finale, réduction de diamètre, gorge DIN 471, filetage, écrou, épaulement, circlip ou matériau n'est choisi. La sonde n'est pas ajoutée à la scène source et n'a pas été libérée comme pièce manufacturable.

La prochaine étape de conception devra résoudre les proxies de base ouverts, définir la fonction de l'arbre et l'empilage axial de la roue, puis examiner une retenue compatible avec l'espace disponible et l'accès d'outil. Les ajustements des deux bagues 62/22, charges, vitesses, fatigue, matériau et séquence d'assemblage restent ouverts.

## 6. Limites et statut projet

- Seuls les objets maillés de la même racine cinématique et les deux proxies de base nommés sont vérifiés ; d'autres géométries ou enveloppes de véhicule peuvent limiter l'espace.
- La clearance des solides fermés est limitée à la pose nominale ; aucun jeu fonctionnel ni chaîne de tolérances n'est validé.
- Les intersections booléennes des proxies ouverts sont explicitement ambiguës ; elles ne sont comptées ni comme collision confirmée, ni comme passage libre.
- Aucun ajustement, matière, traitement, charge, vitesse, durée de vie, FEA, essai physique, accès outil ou assemblage n'est validé.
- `ROB-02` et `MOB-01` restent `BLOCKED`. Aucune sélection d'achat, fabrication ou opération chargée n'est autorisée.

## 7. Artefacts

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_output_shaft_outboard_extension_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_outboard_extension_v1.py`
- Validation : `simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1_validation.json`
- Tests : `tests/test_mecanum_output_shaft_outboard_extension_v1.py`
