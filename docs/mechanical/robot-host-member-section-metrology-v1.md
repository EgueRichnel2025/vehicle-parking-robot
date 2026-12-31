# Châssis robot — capture du membre porteur, de sa section et de sa matière V1

**Date :** 31 décembre 2026  
**Statut :** `CAPTURE_SCHEMA_DEFINED_TEMPLATE_EMPTY`  
**Entrées visées :** `MET-001`, `MET-003`, `MET-004`.  
**Décision :** le schéma de collecte est défini, mais aucun membre réel, aucune section, aucune épaisseur et aucune nuance matière ne sont déclarés mesurés ou acceptés. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Pourquoi un relevé distinct

Le formulaire `MET-002` récemment ajouté décrit les interfaces candidates aux huit stations Mecanum. Il ne suffit pas à identifier la pièce porteuse as-built ni à établir sa forme de section, ses épaisseurs, son état ou sa matière. Ces sujets sont séparés dans le registre mécanique :

- `MET-001` — identité réelle, révision et provenance du longeron/membre;
- `MET-003` — type de section, géométrie de section et épaisseur de chaque face porteuse;
- `MET-004` — nuance/spécification, état, lot et traçabilité matière.

Le formulaire antérieur V5 concernait un longeron candidat au montage de levage avant gauche. Il ne constitue pas une identification des rails ou membres effectivement utilisés pour la traction Mecanum. Cette nouvelle capture est donc générique par membre réel, sans présumer du nombre ni de la forme de ces membres.

## 2. Identification obligatoire du membre — MET-001

Chaque entrée de `members[]` décrit un membre physique identifié individuellement. Les champs requis sont :

| Champ | Preuve attendue |
|---|---|
| `member_id` | Identifiant stable reporté sur photo et fiche de relevé. |
| `component_location` | Position/localisation réelle sur l'assemblage, sans déduire le côté d'un nom de CAO. |
| `part_number`, `revision` | Marquage de pièce ou plan/BOM contrôlé correspondant. |
| `serial_or_lot` | Numéro de série/lot si présent; utiliser explicitement une référence de traçabilité alternative justifiée si absent. |
| `identification_method` | Lecture marquage, dossier as-built, plan contrôlé ou méthode documentée. |
| `identification_evidence_ref` | Référence du plan, BOM, photographie de marquage ou dossier d'origine. |
| `physical_sample_id` | Identifiant de l'échantillon réellement inspecté. |

Ne pas attribuer un numéro de pièce, une révision ou un matériau à partir de l'apparence ou du seul nom `rail`, `longeron`, `beam` ou d'un objet Blender.

## 3. Type et géométrie de section — MET-003

Le type de section doit être observé et déclaré : `solid_bar`, `closed_hollow_section`, `open_channel` ou `other`. `unknown` n'est pas accepté pour un dossier complet.

Trois stations de section sont prévues : près d'une extrémité, dans la zone d'attache étudiée, et vers l'extrémité éloignée. Les noms du modèle sont des clés de formulaire : la localisation longitudinale réelle et le datum utilisé doivent être décrits pour chaque station. Le modèle ne fournit aucune coordonnée supposée.

À chacune des trois stations, documenter largeur et hauteur extérieures avec trois lectures répétées par caractéristique, méthode, instrument, résolution, incertitude élargie, calibration, datum et références de preuves. Ajouter une esquisse cotée ou un dessin contrôlé de la section réelle. Les géométries non rectangulaires ou complexes doivent être représentées par l'esquisse et par des dimensions supplémentaires nommées; ne pas les réduire à une boîte pleine.

Pour une section creuse fermée ou un profilé ouvert, déclarer explicitement chaque face/paroi réelle dans `wall_faces`. Fournir une série de mesure à chacune des trois stations pour chaque face, avec trois lectures répétées par station. Cela sépare la variation longitudinale de la répétabilité instrumentale. Une face inaccessible reste non mesurée, jamais estimée. Pour une barre réellement pleine, laisser `wall_faces` et `wall_thickness_by_face` vides et décrire clairement la section pleine; ne pas inventer d'épaisseur de paroi.

Les trois lectures sont des répétitions de mesure, et les trois stations sont des positions distinctes. Ni les répétitions ni les stations ne constituent une tolérance de fabrication ou une règle d'acceptation.

## 4. Matière, état et permission d'attache — MET-004

La matière n'est considérée identifiée que si le grade/désignation, la norme/spécification, le moyen d'identification et une preuve traçable (certificat, dossier fabricant ou référence approuvée) sont présents et revus par une personne identifiée. Consigner fabricant et lot/chaleur lorsqu'ils sont disponibles. Une couleur, un aspect, un aimant, une étincelle ou une estimation visuelle ne prouve pas une nuance matière.

La fiche d'état consigne la méthode d'inspection, le revêtement/traitement de surface, les observations de corrosion, les dommages/réparations et les photos. Décrire les zones masquées ou inaccessibles.

Les permissions de perçage et de soudage restent `unknown` tant qu'une autorité compétente n'a pas donné une décision documentée. `allowed` ou `prohibited` exige une référence d'autorité, un réviseur et une date. Ce champ ne déduit pas une autorisation de la seule matière déclarée.

## 5. Fichier et validation

- Modèle vierge : `cad/reports/robot/robot_host_member_metrology_template_v1.json`.
- Validateur : `simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py`.
- Rapport : `cad/reports/robot/robot_host_member_metrology_validation_v1.json`.

```bash
# Générer/réinitialiser le modèle vierge (écrase le fichier cible).
python3 simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py --init-template

# Vérifier le modèle courant ou un relevé préparé séparément.
python3 simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py
python3 simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py \
  --input /chemin/vers/releve.json --output /chemin/vers/validation.json

# Mode strict : code de sortie 2 tant que l'ensemble n'est pas documenté.
python3 simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py \
  --input /chemin/vers/releve.json --require-complete
```

Le validateur rejette les champs d'identification manquants, les stations dupliquées, les lectures non finies ou non positives pour des dimensions positives, l'absence de métadonnées de mesure, l'absence d'une face de paroi déclarée pour une section creuse/ouverte, l'absence de preuve matière ou une permission de perçage/soudage non revue.

Les statuts sont `TEMPLATE_EMPTY`, `INCOMPLETE` et `MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW`. Même le dernier statut signifie seulement que les champs et preuves ont été documentés selon le schéma : le rapport conserve `physical_acceptance: false`, `structural_design_authorized: false`, `fea_authorized: false`, `fabrication_authorized: false` et `loaded_operation_authorized: false`.

## 6. Sécurité et limites de terrain

Utiliser une méthode de mesure adaptée à la section et à l'accessibilité; consigner l'étalonnage et l'incertitude réelle. Ne pas découper, percer, meuler, souder ou décharger un membre porteur pour rendre une paroi accessible. Une mesure ultrasonore doit utiliser un appareil, une sonde, une préparation de surface et une procédure appropriés, avec opérateur compétent et vérification sur référence; si ces conditions manquent, reporter la mesure ou obtenir une méthode autorisée. Ne pas intervenir sous un véhicule ou mécanisme sans sécurisation conforme. Aucun résultat du formulaire ne permet à lui seul un dimensionnement, une FEA, une fixation ou une libération de fabrication.

## 7. Décision de porte

- `MET-001` : `MISSING` jusqu'à identification et acceptation de chaque membre concerné.
- `MET-003` : `MISSING` jusqu'à réception des sections et épaisseurs physiques contrôlées.
- `MET-004` : `MISSING` jusqu'à preuve matière traçable et revue indépendante.
- `MET-002` : le formulaire de collecte est défini, mais son état demeure vierge tant qu'aucune mesure physique n'est entrée.
- `ROB-02` et `MOB-01` : `BLOCKED`.

Aucun nombre physique n'est ajouté par cette étape.
