<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — registre de provenance des paramètres d'exploitation v1

**Statut :** données historiques rassemblées ; paramètres réels du moteur, de la transmission, des pertes et du cycle encore manquants.

## Objectif

Ce registre consolide les nombres déjà présents dans les études moteur, réducteur, cinématique, pertes et partage de charge. Chaque valeur conserve sa nature : hypothèse de scénario, entrée de simulation, résultat dérivé, paramètre numérique non calibré, cible générique ou inconnue. Il s'agit d'éviter qu'une valeur issue d'une simulation soit reprise plus tard comme caractéristique réelle.

## Lecture des principales valeurs

| Paramètre historique | Valeur | Nature et précaution |
|---|---:|---|
| Masse véhicule | 1 600 kg | Hypothèse historique, non vérifiée |
| Fraction statique avant | 60 % | Hypothèse historique |
| Facteur dynamique | 1,5 | Sensibilité, non facteur normatif |
| Charge avant par roue | 720 kg | Cas mono-coin dérivé, pas une charge nominale validée |
| Course cale | 284,615 mm | Géométrie de simulation, à relever sur assemblage |
| Temps montée | 8 s | Profil cible supposé |
| Vitesse moyenne vis | 426,92 tr/min | Résultat dérivé |
| Vitesse de pointe vis | 640,38 tr/min | Résultat dérivé du profil smoothstep |
| Accélération angulaire de pointe | 33,5304 rad/s² | Résultat de trajectoire |
| Inertie de vis | 0,006 kg·m² | Propriété du modèle MJCF |
| Rendement transmission | 85 % | Hypothèse non mesurée |
| Facteur de service | 2,0 | Marge provisoire, pas facteur réglementaire |
| Moteur de référence | 500 W / 1 500 tr/min | Classe générique sans référence commerciale |
| Rapport 2:1 | Candidat | Pas un rapport sélectionné |

Dans le cas historique MuJoCo à 720 kg, le couple moteur calculé à 2:1 atteint 3,304 N·m. Le couple nominal théorique correspondant à 500 W et 1 500 tr/min vaut 3,183 N·m. La comparaison signale une insuffisance de couple nominal dans ce scénario simplifié ; elle ne conclut pas sur le fonctionnement d'un moteur réel, faute de courbe constructeur, durée de surcharge et thermique.

Le paramètre d'amortissement vis de 0,02 N·m·s/rad est explicitement non calibré. Son effet porte l'estimation historique à environ 866 W dans un autre cas de sensibilité ; il ne doit pas être traité comme une perte de palier physique sans essai. Les deux sensibilités et le calcul analytique défavorable restent des cas distincts.

## Profil cinématique de référence ajouté

Un profil analytique reproductible de 23 s est maintenant disponible, à 100 Hz, en deux variantes : smoothstep cubique historique et comparaison quintique. La séquence de trace place provisoirement 7 s de non-mouvement au sommet entre une montée de 8 s et une descente de 8 s. Le jeu comporte uniquement position, vitesse, accélération et jerk cinématiques dérivés. Les couples, courants, tensions, températures et états du frein/verrou ne sont pas fournis. Il ne s’agit pas d’un cycle enregistré, d’une exigence d’exploitation ou d’un fichier de charge NCP.

Les sensibilités de 1 à 40 cycles/h incluent une attente inter-cycle en plus du temps de non-mouvement de référence. Elles restent des cas d’étude.

## Données qui restent inconnues

Aucune courbe couple-vitesse fournisseur n'est attachée. Restent aussi inconnus : inerties du rotor, réducteur, poulies, courroie et arbre ; couple de pointe admissible et sa durée ; limites de courant ; tension réelle du bus batterie ; rendement des étages ; refroidissement et limites thermiques ; frein, arrêt d'urgence, maintien et descente ; cycle réel (cycles/heure et temps de maintien) ; masse réelle de l'ensemble mobile ; pertes des vis, paliers, galets et guidages.

L'analyse des essais de pertes signale zéro ligne expérimentale. Le modèle d'analyse du partage des deux vis ne contient lui non plus aucune mesure synchronisée. Les coefficients de frottement et le partage 50/50 ne sont donc pas qualifiés expérimentalement.

## Sources consolidées

Les valeurs proviennent des études et résultats existants :
- pré-dimensionnement moteur/transmission et sensibilité du rapport ;
- simulation de charge 720 kg ;
- balayage simplifié pertes/cycle ;
- modèle statique de partage des deux vis ;
- gabarits et analyses de mesures de pertes et de partage synchronisé ;
- profil cinématique de référence et registre de cadence v1.

Les chemins exacts et leurs existences sont contrôlés par l'audit. Un contrôle de provenance réussi signifie uniquement que les sources citées existent et que le registre est cohérent ; il ne constitue pas une revue technique.

## Décisions qui restent fermées

Aucun moteur, réducteur, rapport ou architecture d'entraînement commun n'est sélectionné. Les pertes et le cycle thermique ne sont pas qualifiés. L'audit ne permet ni de fixer les actions de calcul ni de créer les combinaisons réglementaires. Le dimensionnement détaillé, la FEA locale, la fabrication et le chargement restent bloqués.

## Fichiers

- Entrée JSON : simulation/inputs/mechanical-design/tr24x5_operating_parameter_evidence_register_v1.json
- Tableau CSV : simulation/inputs/mechanical-design/tr24x5_operating_parameter_evidence_lines_v1.csv
- Audit : simulation/experiments/mechanical-design/audit_tr24x5_operating_parameter_evidence_register_v1.py
- Résultat : simulation/results/tr24x5_operating_parameter_evidence_register_v1/tr24x5_operating_parameter_evidence_audit_v1.json
- Tests : tests/test_tr24x5_operating_parameter_evidence_register_v1.py


**État métrologique :** aucune mesure physique n'est encore disponible pour qualifier les pertes ou le partage de charge des deux vis ; les registres de mesures existants sont des gabarits vides.
Le rapport candidat 2:1 reste non sélectionné jusqu'à vérification de la transmission complète et de la courbe moteur réelle.
