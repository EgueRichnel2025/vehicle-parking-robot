<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — fiche de relevé atelier et dalle v1

## Objectif

Cette fiche transforme les inconnues qui bloquent le choix des assemblages en données à relever et en preuves à conserver. Elle couvre les capacités réelles de l'atelier et la dalle qui pourrait recevoir le banc. Le formulaire source est `simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json`.

## Relevé atelier

Documenter les procédés de soudage réellement disponibles, les procédures qualifiées, les qualifications des soudeurs, les positions accessibles, les moyens de contrôle et les capacités de maîtrise des déformations. Relever également les moyens de découpe, perçage/poinçonnage, bridage, levage, métrologie et protection anticorrosion. Les déclarations doivent être accompagnées de certificats, fiches équipements, rapports ou photos datées identifiées.

Une machine présente dans l'atelier ne prouve pas à elle seule qu'elle peut traiter une épaisseur, une géométrie ou une tolérance donnée. Les capacités de levage doivent être étayées par les plaques signalétiques et certificats applicables.

## Relevé de la dalle

Relever les dimensions et l'épaisseur réelle, les niveaux, les rives, ouvertures, joints, fissures et dommages. Rechercher les plans de béton et de ferraillage, puis prévoir un scan adapté des armatures et réseaux incorporés. La résistance du béton en place doit provenir d'une preuve adaptée et traçable ; une estimation visuelle ou l'âge supposé du bâtiment ne suffit pas.

Ne pas percer, carotter ou installer d'ancrage avant localisation des réseaux et armatures, autorisation du propriétaire/exploitant et définition d'une méthode appropriée. Un scan d'armatures ne donne pas, à lui seul, la résistance du béton.

## Règles de traitement des données

- Utiliser `null` ou une liste vide quand l'information est inconnue ; ne jamais remplacer une inconnue par une valeur supposée.
- Chaque preuve doit avoir un identifiant (`evidence_id`), une date (`date`), un auteur/organisme (`author_or_organization`), une méthode (`method`) et un chemin de fichier (`file_path`). Une entrée vide ou partielle est signalée comme preuve incomplète.
- Distinguer une mesure sur site, un document d'origine, une déclaration d'atelier et une hypothèse.
- Signaler les contradictions entre plans, mesures et déclarations ; ne pas choisir silencieusement une valeur.
- Faire examiner les pièces par une personne compétente avant de les utiliser dans un calcul.

## Audit automatisé

Le script `simulation/experiments/mechanical-design/audit_tr24x5_workshop_and_slab_survey_v1.py` vérifie les champs administratifs essentiels et produit `simulation/results/tr24x5_workshop_and_slab_survey_v1/tr24x5_workshop_and_slab_survey_audit_v1.json`. Un formulaire rempli peut seulement obtenir `FIELDS_POPULATED_EVIDENCE_REVIEW_REQUIRED` : ce statut ne signifie ni preuve vérifiée ni validation technique.

## Décisions explicitement interdites à ce stade

Aucune sélection technique n'est faite : aucune topologie, aucun procédé, aucune dimension de liaison, aucun ancrage et aucune nuance ne sont sélectionnés. Aucune autorisation de FEA locale, de fabrication ou de chargement n'est accordée. Le dossier reste soumis aux données fournisseurs, aux charges et critères applicables, à la revue indépendante et aux vérifications de la structure en béton.
