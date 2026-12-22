<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — registre des actions et scénarios de charge v1

**Statut :** cadrage incomplet — aucune charge de calcul ni combinaison réglementaire définie.

## Objet

Ce registre prépare la collecte des actions qui peuvent solliciter le banc double vis TR24×5. Il sépare les actions physiques à quantifier des scénarios candidats dans lesquels elles pourraient intervenir. Il ne remplace ni la définition de base de calcul, ni l'analyse de risques, ni les règles de combinaison de la norme applicable.

## Inventaire couvert

Le registre identifie quinze familles : poids propre de la structure, masses mobiles, charge utile, efforts axiaux des deux vis, couples de réaction des entraînements, frottements, déséquilibre entre vis, défauts d'alignement, accélérations et décélérations, arrêt d'urgence, blocage ou calage, maintenance, levage/transport, essai de réception éventuel, et impact/collision si l'analyse de risques le rend crédible.

Dix scénarios candidats sont préparés : état statique assemblé, fonctionnement nominal, fonctionnement excentré/asymétrique, accélération/décélération, arrêt d'urgence, blocage, maintenance, manutention/transport, essai éventuel et impact éventuel. Ils restent tous au statut CANDIDATE_ONLY. Leur applicabilité, la configuration et les états temporels doivent être renseignés à partir du système réel et de l'analyse de risques.

## Données requises pour chaque action

Chaque action demande une amplitude et une unité, une direction et un repère, un point ou une distribution d'application, une caractérisation temporelle, une référence de preuve, une méthode de mesure ou de modèle et une incertitude/tolérance. Il faut également indiquer les scénarios auxquels elle s'applique et les relations de simultanéité pertinentes.

Les valeurs inconnues restent explicitement non renseignées : aucune valeur par défaut n'est introduite. Les données peuvent provenir de fiches techniques vérifiables, de mesures instrumentées, de relevés géométriques, de masses pesées, d'une analyse cinématique/dynamique ou d'une analyse de risques. Une estimation ne doit jamais être présentée comme une mesure.

## Simultanéité et précautions

Les efforts des deux vis doivent être étudiés comme des actions concomitantes dans un même état de fonctionnement. Les maxima indépendants observés dans des cas différents ne doivent pas être additionnés artificiellement. Les efforts d'arrêt d'urgence et de blocage sont des transitoires/fautes distincts du fonctionnement nominal. Les pertes de transmission ne doivent pas être comptées deux fois lorsque les mesures de couple ou de force les intègrent déjà.

Un scénario candidat ne signifie pas que toutes ses actions sont simultanées, ni que sa combinaison est imposée. Les règles finales dépendent de la norme, de son édition, de la juridiction, de la catégorie de machine et de l'analyse de risques.

## État de l'audit initial

Le modèle est volontairement vierge : juridiction et norme non confirmées, système réel et enveloppe d'exploitation non documentés, actions non quantifiées et preuves non référencées. L'audit produit la liste des champs manquants. Un formulaire complété n'est pas une validation de la qualité des preuves.

## Barrières de sécurité

Aucun coefficient partiel, facteur dynamique, facteur d'épreuve ou règle normative n'est attribué. Aucune combinaison de charges n'est générée. Même un registre administrativement complet ne donne pas d'autorisation automatique de combinaison, de dimensionnement, de FEA, de fabrication ou de chargement. La revue technique indépendante et la définition formelle de la base de calcul restent obligatoires.

## Fichiers

- Entrée JSON : simulation/inputs/mechanical-design/tr24x5_load_action_register_v1.json
- Lignes CSV : simulation/inputs/mechanical-design/tr24x5_load_action_lines_v1.csv
- Audit : simulation/experiments/mechanical-design/audit_tr24x5_load_action_register_v1.py
- Résultat : simulation/results/tr24x5_load_action_register_v1/tr24x5_load_action_register_audit_v1.json
- Tests : tests/test_tr24x5_load_action_register_v1.py
