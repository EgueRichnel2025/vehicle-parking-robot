# LOAD-004 — revue d'applicabilité des cas de charge

## Objet et périmètre

Cette étape précède la définition chiffrée des charges de `LOAD-004`. Elle sert à déterminer, pour chacune des sept familles du registre LOAD-004, si elle est applicable au véhicule/robot et à son domaine d'utilisation contrôlé, non applicable avec une justification vérifiable, ou encore indéterminée.

Elle ne calcule aucune force, aucun moment, aucune accélération, aucun coefficient, facteur de charge, facteur de sécurité, combinaison ou spectre de fatigue. Elle ne remplace ni `LOAD-001`, `LOAD-002`, `LOAD-003`, ni le registre de définition des charges de la PR #68.

## Familles évaluées

| ID | Famille | Question d'applicabilité à documenter |
| --- | --- | --- |
| LC-001 | Charge verticale statique | Le système supporte-t-il une charge gravitaire dans au moins un état prévu ? Décrire les états réels et les chemins de charge. |
| LC-002 | Accélération/freinage longitudinal | Un mouvement, une translation ou une retenue longitudinale est-il prévu dans l'enveloppe d'utilisation ? |
| LC-003 | Virage/effort latéral | Un mouvement latéral, un virage ou une action latérale est-il prévu ou raisonnablement imposé par l'utilisation autorisée ? |
| LC-004 | Chargement asymétrique des roues | La géométrie, le sol, le chargement, la cinématique ou un état dégradé peut-il produire des réactions inégales ? Ne pas présumer un partage égal. |
| LC-005 | Arrêt d'urgence | Un arrêt d'urgence ou une décélération de sécurité fait-il partie des fonctions ou scénarios de sécurité requis ? |
| LC-006 | Sol irrégulier/élévation d'une roue | Le système peut-il rencontrer une différence de niveau, un obstacle, une perte de contact ou un appui transitoire à une roue ? |
| LC-007 | Défaut, transport et autres états gouvernants | Des défauts, blocages, manutentions, transports, opérations de maintenance ou autres états autorisés créent-ils des sollicitations distinctes ? |

Les questions sont des aides à l'analyse, pas des réponses prédéterminées. Elles ne constituent pas des exigences nouvelles et ne permettent pas de déclarer une famille applicable sans preuve de la configuration et de l'usage réels.

## Données de contexte obligatoires pour une décision finale

Avant de finaliser une décision, référencer :

- l'identité et la configuration contrôlée du véhicule ;
- la configuration/révision robot effectivement évaluée ;
- le profil de mission et les usages autorisés ;
- les états et définitions de charge utile concernés ;
- l'enveloppe opérationnelle approuvée.

Les données de masse et de réactions restent soumises aux prérequis du registre d'évidence : `LOAD-001` (masses et états), `LOAD-002` (réactions aux quatre coins), `LOAD-003` (centre de gravité et distribution). Tant que ces données sont manquantes, ne pas transformer leur absence en justification de non-applicabilité ni en hypothèse de charge.

## Règles de décision

- `applicable` : écrire le scénario et les états concernés, la raison de l'applicabilité et des références vérifiables.
- `not_applicable` : démontrer pourquoi la famille est hors du domaine réel autorisé. Citer les limites de configuration/mission/enveloppe et les preuves qui les établissent. Une absence de mesure, un champ vide ou une fonction non encore définie ne prouve pas la non-applicabilité.
- `undetermined` : conserver ce statut tant que la configuration, l'usage ou les preuves ne permettent pas de trancher. Documenter les questions ouvertes et les preuves à obtenir.

Chaque décision finale `applicable` ou `not_applicable` doit être acceptée individuellement par une autorité qualifiée en conception mécanique/sécurité. Enregistrer son identité, ses qualifications, son organisation, la date ISO (`YYYY-MM-DD`) et la référence au compte rendu de revue. Une décision rejetée ou en attente ne clôt pas la famille.

## Exécution

Modèle : `cad/reports/robot/load_004_case_applicability_assessment_template_v1.json`.

Validation :

```bash
python3 simulation/experiments/mechanical-design/validate_load_004_case_applicability_assessment_v1.py
```

Le rapport généré est `cad/reports/robot/load_004_case_applicability_assessment_validation_v1.json`. Le validateur vérifie la structure, les sept identifiants, la base de configuration, les preuves et les revues acceptées. Il ne vérifie pas la vérité technique des documents référencés.

Même avec les sept décisions acceptées, le statut obtenu est `APPLICABILITY_REVIEWED_NOT_LOAD_APPROVED`. `LOAD-004` reste `MISSING` jusqu'à la définition séparée des composantes de charge avec unités, sources et incertitudes, des combinaisons et facteurs justifiés, des cas gouvernants, puis leur approbation formelle. Aucune autorisation de dimensionnement, FEA, fabrication ou exploitation physique n'est accordée par cette étape.

## État initial

Le modèle est volontairement vierge : les sept familles sont `undetermined`, les références et les champs de revue sont vides. Aucun scénario n'est déclaré applicable ou non applicable à la place de l'équipe responsable.
