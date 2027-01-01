# LOAD-003 — guide de saisie du dossier de propriétés de masse

## 1. Fichiers et états du dossier

- Modèle vierge : `cad/reports/robot/load_003_mass_properties_capture_template_v1.json`.
- Validateur : `simulation/experiments/mechanical-design/validate_load_003_mass_properties_capture_v1.py`.
- Rapport produit : `cad/reports/robot/load_003_mass_properties_capture_validation_v1.json`.
- Méthode d'évidence : `docs/mechanical/load-003-mass-properties-evidence-method-v1.md`.

Lancer depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/validate_load_003_mass_properties_capture_v1.py
```

`NOT_ESTABLISHED` désigne le modèle vierge. Passer à `CAPTURE_IN_PROGRESS` pendant la saisie, puis à `CAPTURED` lorsque les enregistrements requis sont complets et prêts pour revue. Le validateur ne modifie pas le registre d'évidence principal.

## 2. Entités à documenter

`required_entity_types` doit inclure `vehicle` et `robot_system`. Chaque type exigé doit posséder au moins un enregistrement complet. Ajouter des enregistrements supplémentaires si cela est nécessaire pour ne pas mélanger les états :

| Type | Portée de l'enregistrement |
|---|---|
| `vehicle` | Véhicule exact, sans robot, avec options et état de charge identifiés. |
| `robot_system` | Système robot complet, deux plateformes, actionneurs, câbles, fixations, équipements et accessoires inclus selon la configuration. |
| `robot_platform` | Plateforme avant ou arrière individualisée lorsque ses propriétés propres sont utilisées. |
| `combined_vehicle_robot` | Assemblage véhicule–robot dans une configuration et un état de mission définis. |
| `payload` | Charge utile ou sous-ensemble individualisé lorsqu'il faut tracer son effet sur la distribution. |

Ne pas remplacer un enregistrement véhicule seul par un enregistrement combiné. Préciser le statut des occupants, carburant/batterie, accessoires, outillage, pièces amovibles et charge utile dans les rapports référencés. Les mêmes identifiants et états doivent rester cohérents avec `LOAD-001`, `LOAD-002` et `CFG-002`.

## 3. Champs de chaque enregistrement

### Identité et état

`record_id` est un identifiant stable et unique. `entity_build_or_assembly_id`, `configuration_revision`, `load_state_ref` et `configuration_evidence_ref` désignent l'entité, sa révision et son état exact. Ne pas réutiliser le même identifiant pour deux configurations différentes.

### Repère de référence

`reference_frame.frame_id` nomme le repère dans lequel les coordonnées seront exprimées. Les références associées définissent :

- `origin_definition_ref` : origine et datums utilisés ;
- `axis_convention_ref` : direction et sens des axes ;
- `datum_registration_evidence_ref` : preuve de rattachement de ce repère à l'entité réelle.

`center_of_gravity.frame_id` doit être identique à `reference_frame.frame_id`. Les coordonnées sont en mètres (`x_m`, `y_m`, `z_m`) et suivent les conventions projet : +X avant, +Y gauche, +Z haut. Une origine CAO ou un repère de scène ne devient pas automatiquement un datum physique.

### Masse et centre de gravité

`mass_properties.mass_kg` est la masse totale de l'entité dans l'état indiqué. `expanded_mass_uncertainty_kg` et `mass_uncertainty_basis_ref` décrivent son incertitude et son origine.

`center_of_gravity` contient les trois coordonnées et une incertitude élargie par axe : `expanded_uncertainty_x_m`, `expanded_uncertainty_y_m`, `expanded_uncertainty_z_m`. Chaque incertitude doit avoir sa base documentaire. Ne pas saisir `0` pour une incertitude inconnue et ne pas utiliser une tolérance de fabrication comme incertitude de mesure.

### Source et méthode

Choisir une seule méthode principale et référencer les éléments justificatifs :

- `oem_build_specific_mass_properties` : renseigner l'émetteur et la date du document constructeur, et démontrer la correspondance exacte avec le build et les options.
- `qualified_measurement_report` : référencer la procédure d'essai/métrologie et les instruments avec leurs preuves d'étalonnage.
- `qualified_calculation_report` : référencer la révision du modèle et toutes les données d'entrée sourcées.

Pour toutes les méthodes, renseigner la description, le rapport complet, les références de preuves complémentaires, le traitement d'incertitude et la justification de correspondance de configuration. Les calculs ou essais doivent être réalisés/revus par des personnes qualifiées ; le validateur vérifie les références et champs, pas leur authenticité.

### Distribution de masse

Déclarer `mass_distribution.status` à `complete` uniquement si l'inventaire couvre le périmètre annoncé et si les exclusions sont documentées et dispositionnées.

Deux formes sont acceptées :

1. `component_mass_ledger` : renseigner la liste des composants avec identifiant, description, masse, incertitude, coordonnées de CG dans le même repère, source et base d'incertitude. Les identifiants de composants doivent être uniques.
2. `qualified_distribution_report` : référencer le rapport de distribution et les preuves de périmètre/complétude. Le rapport doit montrer comment les composants, fixations, actionneurs, batteries, câbles, accessoires et éléments non modélisés sont traités.

Une liste partielle ou une maquette CAO sans masses sourcées ne constitue pas un inventaire complet. Les composants absents doivent être explicitement identifiés dans `unresolved_items_disposition` ; cette déclaration ne remplace pas la preuve de complétude.

### Revue indépendante

Pour accepter un enregistrement, régler `review.state` à `accepted` uniquement après vérification indépendante des sources, du build, de la révision, du repère, du calcul/méthode, de la distribution et des incertitudes. Enregistrer nom, qualification, organisme, date ISO et référence de revue.

L'acceptation exige également `review.checklist` avec chaque indicateur explicitement à `true` : identité/configuration, correspondance d'état, repère/datums, méthode/source, masse/incertitude, coordonnées et incertitudes CG par axe, complétude de distribution, exclusions, sensibilité et cohérence des périmètres `LOAD-001`/`LOAD-002`. Une case absente ou fausse bloque l'acceptation. `pending` signifie que l'examen n'est pas terminé ; `rejected` bloque l'acceptation.

## 4. Interprétation des sorties

| Statut du rapport | Signification |
|---|---|
| `TEMPLATE_EMPTY` | Aucun enregistrement n'a été fourni ; aucun résultat de masse/CG n'est établi. |
| `INCOMPLETE` | Une référence, une propriété, une entité exigée, un élément de distribution ou une revue est manquant/invalide. |
| `COMPLETE_PENDING_INDEPENDENT_REVIEW` | Les enregistrements sont structurellement complets, mais au moins une revue reste en attente. |
| `MASS_PROPERTIES_REVIEWED_NOT_DESIGN_APPROVED` | Les entités requises ont été revues et acceptées ; cela valide seulement le dossier d'évidence déclaré. |

Le dernier statut n'accorde aucune autorisation de dimensionnement, stabilité, FEA, fabrication ou mouvement/levage physique. Il ne marque pas à lui seul `LOAD-001` ou `LOAD-002` comme accepté et n'approuve pas `LOAD-004`.

## 5. Limites de calcul et de mesure

Une pesée `LOAD-001` établit une masse totale, pas un CG. Les réactions de `LOAD-002`, combinées avec les coordonnées physiques des appuis et une méthode de moments qualifiée, peuvent contribuer à établir la projection horizontale du CG pour le même état. Une pesée statique sur sol horizontal ne donne pas la hauteur du CG. Cette dernière exige une source de propriétés de masse ou une méthode qualifiée séparée.

Ne pas reprendre la hauteur de CG illustrative de `0,55 m`, le partage avant/arrière de `60/40`, des coordonnées de supports proxy, ni des résultats de simulation comme données de conception. Ne pas organiser un essai d'inclinaison ou un transfert de charge sur le véhicule sans procédure d'essai qualifiée, analyse de risques, retenue indépendante et autorisation séparée.

## 6. État initial

Le modèle livré ne contient aucune coordonnée, aucune masse et aucune distribution préremplie. `LOAD-003` reste `MISSING` jusqu'à production et acceptation des données propres aux configurations réelles du véhicule et du robot.
