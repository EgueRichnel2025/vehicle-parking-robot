# Compact V2 Mecanum — protocole de collecte métrologique du châssis V1

**Date :** 31 décembre 2026  
**Statut :** `CAPTURE_SCHEMA_DEFINED_TEMPLATE_EMPTY`  
**Porte concernée :** `MET-002` — relevé d'interface châssis à 17 champs.  
**Décision :** la structure de collecte est maintenant définie, mais aucune mesure réelle n'a été fournie ni acceptée. `MET-002` reste `MISSING`; `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Objet et portée

Le registre mécanique exige un relevé physique ou un plan contrôlé de l'interface du châssis, avec datums, photographies, instrument, calibration, répétabilité et incertitude. La ligne `MET-002` référençait un relevé à 17 champs sans en publier la structure détaillée. Ce document définit ce contrat de capture pour que des observations futures puissent être recueillies de façon cohérente.

Le relevé vise huit stations de capture nominales, quatre sur chacune des deux plateformes de l'étude : `FRONT_W1` à `FRONT_W4` et `REAR_W1` à `REAR_W4`. Ces identifiants sont des clés de collecte provisoires, pas des datums, des coordonnées ou une confirmation de l'implantation physique. `W1` à `W4` ne codent volontairement ni gauche/droite, ni avant/arrière. Il faut les rattacher aux identifiants réellement visibles sur l'assemblage; toute divergence de configuration doit être consignée et revue, pas corrigée silencieusement dans le fichier.

Ce protocole ne remplace pas :

- `MET-001` — identification et révision as-built du longeron/membre porteur;
- `MET-003` — section réelle et épaisseurs de paroi aux stations d'attache;
- `MET-004` — nuance, état et traçabilité matière;
- `LOAD-001/002/003/004` — masse, réactions mesurées, centre de gravité et cas de charge approuvés;
- `DRV-001/002/003` — composants réels, contact sol-roue et réactions d'arbres/paliers.

## 2. Les 17 champs de chaque station

| Nº | Clé JSON | Donnée à relever |
|---:|---|---|
| 1 | `station_id` | Clé de capture de la station candidate. |
| 2 | `platform_id` | Plateforme à laquelle l'assemblage réel rattache la station. |
| 3 | `wheel_station_id` | Identifiant réel de station de roue, à confronter à la nomenclature as-built. |
| 4 | `host_member_id` | Identifiant physique réel du membre porteur. |
| 5 | `host_member_revision` | Révision, numéro de pièce, série ou autre provenance as-built vérifiable. |
| 6 | `datum_scheme` | Description des datums physiques A, B et C et photos de leur matérialisation. |
| 7 | `interface_origin_x_mm` | Coordonnée X de l'origine d'interface, dans le repère déclaré. |
| 8 | `interface_origin_y_mm` | Coordonnée Y de l'origine d'interface, dans le repère déclaré. |
| 9 | `interface_origin_z_mm` | Coordonnée Z de l'origine d'interface, dans le repère déclaré. |
| 10 | `mount_face_width_mm` | Largeur réellement disponible de la face candidate. |
| 11 | `mount_face_length_mm` | Longueur réellement disponible de la face candidate. |
| 12 | `mount_face_flatness_mm` | Planéité mesurée sur la zone candidate, avec méthode et portée déclarées. |
| 13 | `mount_face_roll_deg` | Orientation angulaire selon l'axe X du repère de relevé. |
| 14 | `mount_face_pitch_deg` | Orientation angulaire selon l'axe Y du repère de relevé. |
| 15 | `mount_face_yaw_deg` | Orientation angulaire autour de Z du repère de relevé. |
| 16 | `clearance_envelope` | Dégagements mesurés vers intérieur, extérieur, haut, bas, avant et arrière. |
| 17 | `obstruction_map` | Carte descriptive des éléments voisins, accès outil/service, obstacles et photos d'ensemble. |

Le repère doit être explicitement matérialisé sur le véhicule/robot et documenté. La convention logicielle du projet (+X avant, +Y gauche, +Z haut) ne prouve pas à elle seule l'orientation d'un repère physique local. Ne recopier aucune origine, position, dimension, orientation ou enveloppe depuis une scène Blender ou un maillage comme si elle était mesurée.

## 3. Répétitions et métadonnées obligatoires

Le schéma prévoit 15 caractéristiques numériques par station : trois coordonnées, trois dimensions/planéité, trois angles et six dégagements directionnels. Pour chaque caractéristique, saisir trois lectures indépendantes dans la même unité. Cela représente 120 caractéristiques et 360 emplacements de lecture pour les huit stations si toutes les mesures sont applicables.

Chaque caractéristique numérique doit aussi porter :

- méthode et configuration de mesure;
- identifiant de l'instrument;
- résolution de l'instrument;
- incertitude élargie déclarée;
- référence du certificat ou de la preuve de calibration;
- datum utilisé;
- au moins une référence de photo ou de preuve.

Pour chaque station, décrire les datums A/B/C et joindre des photos qui les identifient. La carte d'obstruction doit décrire les dégagements et éléments observés, et référencer des photos d'ensemble. Les photos doivent permettre de relier sans ambiguïté les mesures à la bonne pièce et à la bonne station.

Les trois lectures documentent la répétabilité; elles ne définissent pas une tolérance de fabrication. Une résolution affichée n'est pas l'incertitude. Une mesure inaccessible reste `not_measured` ou `not_accessible` et ne doit pas être estimée. `not_applicable` n'est accepté par le validateur que si une justification, un réviseur et une date de revue sont fournis.

## 4. Fichier de saisie et validation

Fichier vierge : `cad/reports/robot/compact_v2_mecanum_chassis_interface_metrology_template_v1.json`.

Le validateur est `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py`. Il n'écrit jamais dans le fichier de saisie. Il produit séparément `cad/reports/robot/compact_v2_mecanum_chassis_interface_metrology_validation_v1.json`.

Depuis la racine du dépôt :

```bash
# Recréer le modèle vierge (écrase le modèle de saisie existant).
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py --init-template

# Contrôler le modèle ou un relevé copié vers un autre chemin.
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py \
  --input /chemin/vers/releve.json --output /chemin/vers/validation.json

# Exiger une collecte complète; code de sortie 2 si des données restent manquantes.
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py \
  --input /chemin/vers/releve.json --require-complete
```

Interprétation des statuts :

- `TEMPLATE_EMPTY` : modèle intact, sans mesure; résultat attendu aujourd'hui;
- `INCOMPLETE` : collecte partielle, métadonnées invalides, station/champ absent ou caractéristique non documentée;
- `MEASUREMENTS_COMPLETE_PENDING_REVIEW` : les champs sont mesurés ou explicitement N/A avec justification revue. Ce statut n'est pas une acceptation physique.

Le rapport garde toujours `physical_acceptance: false` et `engineering_review_required: true`. La validation syntaxique ne prouve ni la qualité de la méthode, ni la calibration réelle, ni l'exactitude des valeurs ni l'adéquation du membre pour porter une charge.

## 5. Consignes de terrain et limites

1. Verrouiller l'identité du véhicule, du robot, de la révision et de la configuration avant de mesurer.
2. Photographier l'ensemble, les pièces et datums A/B/C avant de prendre les cotes.
3. Définir et matérialiser un repère mesurable; conserver la même convention pour toutes les lectures d'une station.
4. Employer un instrument adapté à chaque grandeur; consigner sa résolution, son identifiant et sa calibration. Déclarer l'incertitude, sans la confondre avec la résolution.
5. Mesurer uniquement dans une configuration stable, sécurisée et explicitement décrite. Ne pas intervenir sous un véhicule ou un mécanisme insuffisamment sécurisé.
6. Ne pas percer, couper, meuler, souder, desserrer une liaison porteuse ou charger le mécanisme pour rendre une mesure possible.
7. Ne pas déduire les mesures cachées depuis une CAO simplifiée. Une zone inaccessible reste non mesurée jusqu'à l'emploi d'une méthode autorisée.
8. Faire revoir le dossier par l'autorité métrologie/mécanique avant d'enregistrer la preuve comme acceptée dans le registre.

Aucun choix de roue, moteur, réducteur, palier, fixation, matière ou joint n'est réalisé ici. Aucune FEA, fabrication ou opération chargée n'est autorisée par ce formulaire.

## 6. Décision de porte

- `MET-002` : `MISSING` — le formulaire est défini mais reste vierge.
- `MET-001`, `MET-003`, `MET-004` : `MISSING` jusqu'à acceptation de leurs preuves propres.
- `LOAD-002`, `DRV-001`, `DRV-002`, `DRV-003` : `MISSING`.
- `ROB-02` : `BLOCKED`.
- `MOB-01` : `BLOCKED`.

Le seul résultat de cette étape est un contrat de collecte reproductible, pas une amélioration de l'autorité physique du modèle.
