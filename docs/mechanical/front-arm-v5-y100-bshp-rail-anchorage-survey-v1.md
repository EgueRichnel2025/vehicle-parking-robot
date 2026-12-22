<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — relevé complémentaire des ancrages fixes des rails BSHP20

**Statut : dossier de capture préparé ; aucun relevé physique commencé.** Il concerne le châssis du robot compact V2, pas la caisse Hyundai.

## 1. Correspondance des composants confirmée

L'ordre d'ajout des pièces dans `cad/robot/builders/build_robot_compact_v2.py`, puis les dimensions des objets réouverts dans Blender, établissent la correspondance suivante :

| Objet | Pièce source | Rôle |
|---|---|---|
| `00` | `side_rail_R` | Longerons longitudinal droit du robot |
| `03` | `side_rail_L` | Longerons longitudinal gauche du robot |
| `06` | `end_cross_tie_-1` | Traverse avant du robot |
| `07` | `end_cross_tie_+1` | Traverse arrière du robot |
| `13` | `drive_wheel_-1_+1` | Roue motrice — obstacle de dégagement |
| `15` | `motor_gearbox_-1_+1` | Motoréducteur — obstacle de dégagement |

Les objets `00`, `03`, `06` et `07` sont des boîtes de présentation générées comme primitives `vtkCubeSource`, et non des profilés fabriqués caractérisés. Les objets `13` et `15` ne sont pas des supports ; ils sont conservés dans le formulaire uniquement pour documenter les dégagements et conflits d'encombrement.

## 2. Géométrie de référence (CAO uniquement)

| Élément | Plage nominale | Rôle de relevé |
|---|---:|---|
| Longeron L `03` | X −1640 à −1080 ; Y −148 à −108 ; Z 12 à 54 mm | Membre réel du cadre à caractériser |
| Longeron R `00` | X −1640 à −1080 ; Y 108 à 148 ; Z 12 à 54 mm | Membre opposé à caractériser |
| Traverse avant `06` | X −1110 à −1050 ; Y −185 à 185 ; Z 12 à 48 mm | Nœud de liaison et support candidat |
| Roue motrice `13` | X −1225 à −1135 ; Y −192 à −148 ; Z 0 à 90 mm | Enveloppe interdite à l'adaptateur A |
| Motoréducteur `15` | X −1222,5 à −1137,5 ; Y −103 à −61 ; Z 15 à 53 mm | Enveloppe interdite à l'adaptateur B |
| Trou inférieur du rail | Z=62 mm | Coordonnée CAO de recherche uniquement |
| Trou supérieur du rail | Z=122 mm | Coordonnée CAO de recherche uniquement |

Les rails Y100 actuels sont à Y=−170 et −70 mm et flanquent le longeron `03`. Ces coordonnées ne sont pas des datums physiques. Le longeron `03` culmine à Z≈54 mm et la traverse `06` à Z≈48 mm ; les deux trous de fixation du rail sont plus hauts. Un pont ou une plaque de support doit donc encore être conçu et relié au cadre.

![Correspondance des éléments du châssis robot et des obstacles Y100](../../assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.svg)

## 3. Contenu à relever

Pour les longerons `00`/`03`, la traverse `06`, les secteurs d'appui A/B et toute zone d'ancrage supérieure :

- Identifier la pièce physique réelle, sa révision, le procédé de fabrication et son rôle dans le chemin de charge.
- Relever le type de section, toutes les dimensions extérieures, les épaisseurs de parois si la section est creuse, les rayons de coins, la matière et sa preuve traçable.
- Mesurer les plans de montage candidats, leur planéité, portée utile, dégagements dans les six directions, bords libres, soudures et accès outils.
- Cartographier les trous déjà présents : diamètres, coordonnées dans le repère physique, entraxes et distances aux bords.
- Vérifier si la structure permet réellement de reprendre les deux trous de chaque rail (Z=62 et Z=122 après transformation physique/CAO confirmée) et décrire le chemin continu jusqu'au cadre.
- Enregistrer une décision écrite sur le perçage, le soudage, le serrage par brides et l'usage des seuls trous existants. Une valeur `unknown` n'est jamais une autorisation.
- Photographier les roues et motoréducteurs voisins afin de confirmer les enveloppes de dégagement autour des supports mobiles.

Le CSV contient trois observations pour les caractéristiques dimensionnelles, ainsi que la méthode, l'instrument, sa résolution et l'incertitude élargie. Les objets 13 et 15 sont des zones d'obstacle : aucune section porteuse ni permission d'attache ne doit leur être attribuée.

## 4. Séquence de capture

1. Confirmer qu'un châssis robot physique existe, son identifiant et sa révision. Photographier le cadre complet, les deux longerons, les traverses et les zones de jonction.
2. Confirmer les datums physiques A/B/C, puis consigner la transformation 4×4 entre le repère physique et le repère CAO avec preuve et incertitude.
3. Compléter les formulaires existants de section des longerons et de traverse, puis ce tableau complémentaire pour les trous, dégagements, appuis et ancrages supérieurs.
4. Obtenir les preuves de matière et les autorisations d'attache par écrit ; ne pas inférer l'autorisation de la géométrie.
5. Faire relire les mesures et les photos par une seconde personne compétente. Toute coordonnée sans repère physique confirmé reste rejetée pour la conception.

Ne pas percer, meuler, souder, démonter ni charger le châssis pour faciliter la capture. Les mesures d'épaisseur doivent employer une méthode adaptée à la structure et à l'instrument disponibles.

## 5. Fichiers de capture

- JSON structuré : `cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_survey_template_v1.json`.
- Tableau CSV : `cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_capture_v1.csv`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.svg`.
- Audit corrigé : `docs/mechanical/front-arm-v5-y100-bshp-rail-support-feasibility-v1.md`.
- Relevé de la traverse : `docs/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.md`.
- Métrologie des longerons V5 : `docs/mechanical/front-arm-v5-chassis-interface-metrology-v1.md`.

## 6. Porte de sortie

La géométrie du support fixe ne sera reprise qu'après identification du châssis robot physique, confirmation des deux trous d'ancrage par rail, validation d'un chemin de charge continu, traçabilité matière et permission écrite d'attache. Un calcul séparé des charges, rigidités, fixations, déformations et de la fatigue restera nécessaire.

Aucun support fixe, matériau, boulon, soudure ou capacité n'est approuvé par ce dossier. Aucune FEA, fabrication, opération chargée ou levage de véhicule n'est autorisé.
