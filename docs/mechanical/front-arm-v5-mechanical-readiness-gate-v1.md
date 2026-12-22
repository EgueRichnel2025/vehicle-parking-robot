# Front arm V5 — gate global de préparation mécanique V1

## Objet

Ce contrôle agrège les rapports d'interface châssis, de métrologie physique et de chemin de charge du chariot vertical V5. Il fournit une liste reproductible des données et décisions encore manquantes avant de figer une interface mécanique. Il ne construit aucune pièce et n'accorde aucune autorisation technique.

Le contrôle distingue trois choses :

1. **Données absentes** : la conception détaillée doit rester bloquée.
2. **Données présentes** : une revue d'ingénierie qualifiée reste nécessaire ; cela ne vaut ni acceptation du design ni preuve de sécurité.
3. **Autorisation** : le script ne peut jamais accorder la fabrication, la FEA, le mouvement chargé ou le levage d'un véhicule.

## Exécution

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v5_mechanical_readiness_gate_v1.py
python3 simulation/experiments/mechanical-design/front_arm_v5_mechanical_readiness_gate_v1.py --require-inputs
```

La première commande régénère `cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json`. La seconde retourne le code 2 tant qu'une des six portes est bloquée. Un rapport source absent ou invalide provoque le code 1.

Les chemins d'entrée/sortie peuvent être remplacés avec `--metrology`, `--load-path` et `--output`. Les documents sources restent inchangés.

## Portes auditées

| Identifiant | Prérequis explicite |
|---|---|
| `physical_chassis_interface` | Rapport métrologique complet et valide, échantillon physique identifié, section classée, matière documentée, permissions d'attache connues et photos traçables. |
| `verified_design_loads` | Masse véhicule vérifiée, cas de charge confirmés et statut de base de calcul explicitement vérifié ; les sensibilités historiques ne suffisent pas. |
| `linear_guidance` | Architecture de guidage approuvée, espacement vérifié et ratings fournisseur vérifiés. |
| `pivot_and_axial_retention` | Palier sélectionné pour V5, retenue axiale approuvée et montage fournisseur revu. |
| `chassis_attachment` | Interface physique renseignée, montage structurel approuvé et calcul du joint approuvé. |
| `positive_load_locks` | Verrous matériels indépendants définis et détection de leur état vérifiée. |

Le script vérifie des champs précis dans les rapports. Il n'authentifie pas les certificats, mesures, calculs ou signatures référencés par ces rapports. Les champs qui ne sont pas présents sont considérés comme non démontrés, jamais comme implicitement acceptés.

## Résultat de référence — 15 décembre 2026

État recalculé à partir des rapports V5 présents dans le dépôt :

- statut global : `BLOCKED_PREREQUISITES_MISSING` ;
- portes disposant des prérequis : **0/6** ;
- portes bloquées : **6/6** ;
- métrologie physique : **0/17** définitions de mesure complètes ;
- masse et charges : scénario de 1 600 kg et moments associés toujours hypothétiques/non vérifiés ;
- guidage : paire de tiges Ø8 mm à entraxe 30 mm rejetée pour le moment de service ; aucun remplacement coté avec ratings fournisseur ;
- pivot : bossage Ø34 mm ouvert, sans siège de roulement ni retenue axiale conçue ;
- fixation châssis : section réelle, zones d'attache et calcul de joint manquants ;
- verrouillage : aucun verrou positif indépendant défini.

Le rapport de géométrie de fixation précédent reste une lecture nominale de la CAO : longeron construit comme bloc `vtkCubeSource` 560×40×42 mm, non comme une section physique caractérisée. Le recouvrement projeté de la platine ne démontre ni contact réel ni capacité structurale.

## Conditions pour poursuivre

Tant qu'une porte est bloquée, le travail peut continuer sur la documentation, les variantes conceptuelles sans cote physique supposée, les exigences et les outils de vérification. En revanche, ne pas figer le berceau, le motif de fixation, les soudures, les rails, le palier ou les verrous comme solutions de production.

Lorsque les mesures sont complètes, le résultat passera au mieux à `INPUTS_PRESENT_ENGINEERING_REVIEW_REQUIRED`. Une revue indépendante des mesures, des hypothèses, des calculs, des interfaces, des tolérances et des modes de défaillance restera nécessaire. Une approbation de fabrication doit provenir d'un processus d'ingénierie externe formel, pas de ce script.

## Fichiers associés

- Audit de l'empreinte CAO : `cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json`
- Formulaire de mesures physiques : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json`
- Rapport de validation métrologique : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json`
- Dépistage du chemin de charge : `cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json`
- Rapport agrégé : `cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json`

## Limites

Aucune capacité de charge, valeur admissible de rail ou roulement, taille de boulon/soudure, rigidité, durée de vie, fatigue, FEA, capacité de freinage ou facteur de sécurité n'est calculé par ce contrôle. Aucun mouvement sous charge, prototype, fabrication ou levage réel n'est autorisé.
