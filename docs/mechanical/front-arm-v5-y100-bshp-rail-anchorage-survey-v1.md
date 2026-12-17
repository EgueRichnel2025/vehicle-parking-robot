<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — relevé complémentaire des ancrages fixes des rails BSHP20

**Statut : dossier de capture préparé ; aucun relevé physique commencé.**

## Pourquoi ce complément est nécessaire

L'audit des supports fixes a établi que les rails actuels croisent la traverse proxy de 14 mm et que les deux familles de faces extérieures candidates ne soutiennent pas deux trous de rail par côté. La géométrie proxy suggère des zones d'appui latérales (`Front_Compact_v2_deployed_13` et `Front_Compact_v2_deployed_15`) et une traverse (`Front_Compact_v2_deployed_06`), mais ces objets ne sont pas des sections physiques identifiées. Aucun point d'ancrage fixe au-dessus de Z=90 mm n'a été identifié dans la scène locale.

Le plan de relevé existant de la traverse reste le document de référence pour les mesures de section et de plages de contact de la traverse. Le formulaire de métrologie du longeron V5 reste le document de référence pour le longeron gauche. Ce complément ajoute les caractéristiques manquantes spécifiques à l'ancrage des rails, aux appuis latéraux candidats, aux trous existants, aux accès outils et aux autorisations écrites d'attache ; il ne remplace pas les deux formulaires existants.

## Géométrie de référence pour localiser les mesures (CAO uniquement)

| Élément proxy | Plage Z CAO | Fonction de recherche |
|---|---:|---|
| Traverse `Front_Compact_v2_deployed_06` | 12–48 mm | Support transversal candidat |
| Appui latéral `Front_Compact_v2_deployed_13` | 0–90 mm | Support latéral candidat A |
| Appui latéral `Front_Compact_v2_deployed_15` | 15–53 mm | Support latéral candidat B |
| Trou rail inférieur | Z=62 mm | Premier point de fixation du rail |
| Trou rail supérieur | Z=122 mm | Deuxième point de fixation du rail |
| Zone à explorer pour ancrage supérieur | Z=90–160 mm | Aucun hôte fixe correspondant identifié dans la scène locale |

Ces nombres servent uniquement à préparer les photos et le relevé. Le repère physique devra être confirmé et transformé avant d'utiliser une coordonnée CAO comme localisation de mesure.

![Plages d'appui proxy et niveaux des trous de rail](../../assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.svg)

## Contenu à relever

Pour chacun des sept secteurs de mesure (`CROSSMEMBER_RAIL_A`, `CROSSMEMBER_MID`, `CROSSMEMBER_RAIL_B`, `SIDE_SUPPORT_A`, `SIDE_SUPPORT_B`, `UPPER_ANCHOR_A`, `UPPER_ANCHOR_B`) :

- Identifier la pièce physique réelle et son rôle ; ne pas reprendre le nom d'un proxy comme preuve d'identité.
- Relever le type de section, toutes les dimensions extérieures, les épaisseurs de parois si la section est creuse, les rayons de coins, la matière et sa preuve traçable.
- Mesurer le plan de montage candidat, sa planéité, sa portée utile, les dégagements dans les six directions, les bords libres, les soudures et la place nécessaire aux outils.
- Cartographier les trous déjà présents : diamètres, coordonnées dans le repère physique, entraxes et distance aux bords.
- Vérifier si les zones permettent réellement de reprendre les deux niveaux de trous du rail (Z=62 et Z=122 après transformation physique/CAO confirmée) et décrire le chemin continu jusqu'au châssis principal.
- Enregistrer une décision écrite sur le perçage, le soudage, le serrage par brides et l'usage des seuls trous existants. Une valeur `unknown` n'est jamais une autorisation.

Les mesures numériques disposent de trois colonnes d'observations, ainsi que de la méthode, de l'instrument, de sa résolution et de l'incertitude élargie. La résolution instrumentale ne doit pas être confondue avec l'incertitude de mesure. Les caractéristiques non applicables doivent rester explicitement notées comme telles avec justification.

## Séquence de capture

1. Confirmer qu'un châssis physique existe, son identifiant et sa révision. Photographier le châssis complet, les deux appuis latéraux, la traverse, les deux extrémités et toute zone structurelle au-dessus de Z=90 correspondant aux positions recherchées.
2. Identifier et confirmer les datums physiques A/B/C, puis consigner la transformation 4×4 entre le repère physique et le repère CAO avec preuve et incertitude.
3. Compléter le plan de section et le CSV existant de la traverse, puis le formulaire V5 du longeron/appui latéral. Compléter ensuite le nouveau tableau d'ancrage pour les trous, dégagements, appuis latéraux et points supérieurs.
4. Obtenir les preuves de matière et les autorisations d'attache par écrit ; ne pas inférer l'autorisation d'après l'apparence ou la géométrie.
5. Faire relire les mesures et les photos par une seconde personne compétente. Toute coordonnée sans repère physique confirmé reste rejetée pour la conception.

Ne pas percer, meuler, souder, démonter ni charger le châssis pour faciliter la capture. Toute méthode d'épaisseur doit être adaptée à la structure réelle et à l'instrument disponible.

## Fichiers de capture

- JSON structuré : `cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_survey_template_v1.json`.
- Tableau CSV : `cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_capture_v1.csv`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.svg`.
- Audit des supports fixes : `docs/mechanical/front-arm-v5-y100-bshp-rail-support-feasibility-v1.md`.
- Relevé de la traverse existant : `docs/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.md`.
- Métrologie de l'appui/longeron V5 existante : `docs/mechanical/front-arm-v5-chassis-interface-metrology-v1.md`.

## Porte de sortie

La géométrie du support fixe ne sera reprise qu'après identification du châssis physique, confirmation des deux trous d'ancrage par rail, validation d'un chemin de charge continu, traçabilité matière et permission écrite d'attache. Même après cela, un calcul séparé des charges, de la rigidité, des fixations, des déformations et de la fatigue restera nécessaire.

Aucun support fixe, matériau, boulon, soudure ou capacité n'est approuvé par ce dossier. Aucune FEA, fabrication, opération chargée ou levage de véhicule n'est autorisé.
