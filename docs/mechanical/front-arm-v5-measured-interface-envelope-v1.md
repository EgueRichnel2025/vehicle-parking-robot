# V5 — extraction de l'enveloppe mesurée de l'interface châssis

## Objet

Cette étape transforme un relevé métrologique physique complet en une enveloppe dimensionnelle traçable pour la future étude de l'interface du bras avant V5. Elle ne génère pas de selle, de berceau, de bride, de perçage ou de soudure. Elle ne choisit pas de jeu de montage et ne définit aucun chemin de charge.

Le résultat est volontairement une **enveloppe de mesures majorée par l'incertitude élargie**. Il sert à préparer l'étude géométrique et à comparer les dégagements disponibles. Il ne remplace ni la revue des mesures ni le dessin de section complet.

## Exécution

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/derive_front_arm_v5_measured_interface_envelope_v1.py
python3 simulation/experiments/mechanical-design/derive_front_arm_v5_measured_interface_envelope_v1.py --require-complete
```

Le rapport est écrit dans `cad/reports/robot/front_arm_v5_chassis_interface_measured_envelope_v1.json`. Le mode strict retourne le code 2 tant que le relevé physique est incomplet ; une entrée invalide retourne le code 1. Le rapport est recalculé à partir du JSON brut avec le validateur métrologique V1, afin de ne pas dépendre d'un rapport de validation périmé.

## Règles de calcul

Pour chaque caractéristique dimensionnelle, le script conserve les trois observations ou plus, leur étendue et l'incertitude élargie enregistrée. Les bornes sont calculées ainsi :

- borne basse = minimum observé − incertitude élargie ;
- borne haute = maximum observé + incertitude élargie.

Aucune moyenne n'est utilisée pour réduire l'enveloppe. Les dimensions utiles de la zone de montage et les dégagements sont présentés en bornes basses. Les dimensions extérieures et les rayons sont présentés avec leurs bornes. Les épaisseurs sont conservées face par face lorsque la section déclarée les exige.

La résolution instrumentale et l'incertitude élargie restent deux informations distinctes. Le script ne vérifie pas le certificat d'étalonnage, la méthode réelle, l'opérateur ou les photographies ; ces éléments nécessitent une revue indépendante.

## Limites topologiques

Le rapport ne reconstitue pas la topologie complète de la section. En particulier, un profilé ouvert ne peut pas être reconstruit de manière fiable avec seulement sa largeur, sa hauteur et quelques épaisseurs : il faut un contour de section ou un plan/scan coté traçable. Le script ajoute donc explicitement un avertissement pour `open_channel` et `other`.

Même pour une barre pleine ou un tube rectangulaire, l'enveloppe de mesures n'est pas une géométrie de support. Les rayons, défauts de surface, tolérances, zones d'appui, déformations locales, autorisations d'attache et efforts doivent être revus avant toute variante de berceau.

## Critères de sortie

| Condition | Résultat |
|---|---|
| Relevé absent ou incomplet | `BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY`, aucune enveloppe dérivée |
| Relevé complet et valide | `MEASURED_ENVELOPE_READY_FOR_ENGINEERING_REVIEW`, bornes de mesure disponibles |
| Tous les cas | `support_geometry_generation_allowed = false` |

Ce rapport ne peut jamais autoriser la conception structurelle finale, la FEA, la fabrication, le mouvement chargé ou le levage du véhicule. Il ne change pas le gate global V5 : les charges vérifiées, le guidage, le pivot, l'attache châssis et les verrous positifs restent à traiter séparément.

## Fichiers

- Script : `simulation/experiments/mechanical-design/derive_front_arm_v5_measured_interface_envelope_v1.py`
- Entrée physique : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json`
- Rapport de sortie : `cad/reports/robot/front_arm_v5_chassis_interface_measured_envelope_v1.json`
- Tests : `tests/test_front_arm_v5_measured_interface_envelope_v1.py`
- Protocole de relevé : `docs/mechanical/front-arm-v5-chassis-interface-metrology-v1.md`
