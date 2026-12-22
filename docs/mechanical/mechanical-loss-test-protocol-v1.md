<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Protocole de caractérisation des pertes mécaniques — VP-TEST-01

Date : 10 décembre 2026
Système : cassette de levage d'une roue, deux vis TR24×5 et deux cales à 8°.
Statut : protocole de laboratoire à préparer ; aucun essai physique déclaré réalisé.

## 1. Objectif

Mesurer séparément :
1. le couple de rotation des paliers et joints, sans écrou chargé ;
2. le couple de la vis–écrou sans charge axiale externe ;
3. le couple vis–écrou sous charge axiale connue, en montée et en descente ;
4. la force de démarrage et la force de déplacement des guidages de cale ;
5. l'échauffement au cours d'un cycle représentatif.

Ces résultats remplaceront progressivement les coefficients numériques non calibrés du modèle MuJoCo. La valeur 0,02 N·m·s/rad des joints de vis ne doit pas être considérée comme une perte réelle.

## 2. Banc et instrumentation

### Banc vis–écrou
- Ensemble vis, écrou, paliers, support et lubrification identiques à la configuration prévue.
- Entraînement réglable en vitesse, accouplement correctement aligné et carter de protection.
- Capteur de couple rotatif en ligne, gamme indicative 0–5 N·m ou 0–10 N·m, résolution cible ≤0,01 N·m. Confirmer la gamme après un essai manuel hors charge.
- Capteur de force axial calibré, gamme indicative 0–1 kN si la charge de travail confirmée reste proche de l'estimation préliminaire de 520 N par vis. Ne pas appliquer 1 kN sans vérifier la capacité de la vis, de l'écrou, des paliers et du montage.
- Tachymètre/codeur, thermocouple sur palier et écrou, acquisition synchronisée couple/vitesse/force/température.
- Arrêt d'urgence, limiteur de couple, écrans, fixations rigides et butées mécaniques.

### Banc guidage
- Glissière, chariot, rails, lubrification, protections et réglage de précharge représentatifs du mécanisme final.
- Capteur de force traction/compression (cellule de charge ou dynamomètre calibré), mesure de vitesse et température.
- Appliquer une charge normale représentative du montage ; la valeur devra venir du plan d'assemblage et du calcul de répartition des charges, pas d'une supposition.

## 3. Préparation et métrologie

1. Identifier les références exactes de la vis, de l'écrou, des paliers, joints, guides et lubrifiant ; consigner les matériaux et traitements.
2. Mesurer le pas réel, le diamètre moyen du filetage (ne pas reprendre automatiquement 21 mm), le jeu axial, le faux-rond, l'alignement et la précharge des paliers.
3. Vérifier les certificats d'étalonnage et faire le zéro capteur à température ambiante.
4. Contrôler l'alignement des accouplements ; éviter toute charge radiale parasite sur le capteur de couple.
5. Faire tourner à vitesse très faible derrière le carter et confirmer le sens de mesure.
6. Ne pas connecter le banc au véhicule ou placer une personne sous une charge suspendue.

## 4. Séquence A — Pertes paliers/joints seules

But : obtenir la traînée du support tournant sans contribution de l'écrou chargé.

- Déconnecter l'écrou de la charge axiale tout en conservant la même vis, les mêmes paliers, joints et lubrification.
- Mesurer le couple de démarrage après au moins 60 s d'arrêt.
- Mesurer le couple stabilisé aux vitesses 50, 150, 300, 430, 550 et 640 tr/min, en montée et en descente si le montage le permet.
- Réaliser trois répétitions par point ; attendre la stabilisation de la vitesse et enregistrer la température.
- Faire un cycle court puis un cycle de 10 minutes uniquement après validation du comportement et de la température.
- Ce relevé donne la traînée apparente des paliers/joints/accouplements, pas celle du seul roulement individuel.

## 5. Séquence B — Vis et écrou, sans charge axiale externe

- Remonter le même écrou et la lubrification cible ; ne pas appliquer de charge axiale externe.
- Répéter la séquence de vitesses et de sens.
- La différence avec la séquence A révèle principalement le frottement interne vis–écrou et les effets de montage, sous réserve que l'alignement et les paliers soient identiques.
- Consigner le jeu, les vibrations, le bruit et toute variation brutale du couple.

## 6. Séquence C — Vis–écrou sous charge axiale

Charge préliminaire de référence : environ 520 N par vis, déduite du modèle statique précédent. Ce chiffre est une hypothèse de préparation du banc, pas une charge d'essai autorisée avant vérification structurelle.

Niveaux proposés, à confirmer par l'ingénieur responsable du banc : 0, 25 %, 50 %, 75 % et 100 % de la charge de service validée. Ne pas dépasser la charge de service qualifiée.

À chaque niveau :
- exécuter 50, 150, 300, 430 et 640 tr/min, en montée et en descente ;
- effectuer au moins trois répétitions ;
- enregistrer force axiale réelle, couple de démarrage, couple stabilisé moyen et pic, vitesse réelle et température ;
- enregistrer séparément les transitoires d'inversion de sens ;
- surveiller désalignement, flambage, vibration, échauffement et perte de lubrification.

Pour comparer au modèle, soustraire la traînée de la séquence A mesurée au même régime et dans le même sens. Ne pas soustraire une mesure faite à une vitesse différente. Le couple restant est un couple vis–écrou apparent sous charge ; il peut encore contenir des pertes non isolées.

## 7. Séquence D — Guidages de cale

- Tester le rail et le chariot seuls, puis avec la précharge et la masse représentatives.
- Mesurer la force de décollage après arrêt, puis la force stabilisée dans les deux sens.
- Vitesses indicatives : 10, 35 et 55 mm/s, à ajuster autour de la vitesse réelle de cale du profil retenu.
- Répéter trois fois à chaque charge normale.
- Enregistrer la charge normale, force de démarrage, force stabilisée moyenne et pic, température et lubrification.
- Convertir la force linéaire mesurée en contribution de couple à la vis via le pas réel : T = F_lin × lead / (2π), seulement si cette force agit directement dans l'axe de déplacement de la cale.

## 8. Séquence E — Cycle d'endurance et température

Après validation des séquences A–D :
- reproduire le profil réel montée / verrouillage / descente / attente ;
- commencer par 1 cycle, puis 10 cycles/h, puis la cadence nominale validée ;
- enregistrer couple, courant moteur, vitesse, force, température moteur, paliers, écrou et réducteur ;
- arrêter en cas de dépassement des limites constructeur, de dérive de couple, de bruit anormal ou de vibration.
Le nombre de cycles par heure et la durée de maintien doivent être spécifiés par le besoin d'exploitation. La simulation précédente (8 s montée + 8 s descente) est uniquement un scénario d'étude.

## 9. Exploitation des mesures

Pour chaque configuration, charge, vitesse et sens :
- moyenne, écart-type et maximum des répétitions ;
- couple de démarrage séparé du couple stabilisé ;
- traînée A soustraite au point de fonctionnement correspondant ;
- coefficient de frottement apparent du filetage calculé uniquement avec le diamètre moyen mesuré, le pas mesuré, l'angle de filet connu et le couple net corrigé ;
- pertes guidage exprimées en N puis converties en couple équivalent si la cinématique le permet.
Ne pas assimiler le couple moteur à celui de la vis sans intégrer rapport, rendement et inerties.

## 10. Critères d'acceptation des données

Un point est exploitable seulement si :
- capteurs étalonnés et zéros documentés ;
- vitesse et charge restent dans ±2 % de la consigne pendant la fenêtre stabilisée ;
- au moins trois répétitions valides ;
- aucune collision, glissade d'accouplement, desserrage ni surchauffe ;
- température, lubrifiant et configuration sont consignés.
Si les répétitions varient de plus de 10 % sans explication, rechercher la cause avant d'utiliser la moyenne pour dimensionner.

## 11. Livrables et limites

Fichiers de saisie :
- simulation/results/screw_friction_measurements_template_v1.csv
- simulation/results/guide_friction_measurements_template_v1.csv

Analyse :
- simulation/experiments/mechanical-design/analyze_mechanical_loss_tests_v1.py
- simulation/results/mechanical_loss_test_analysis_v1.json

Le protocole ne remplace ni l'analyse de résistance de la vis et de l'écrou, ni le flambage, les paliers, la fatigue, la sécurité machine, ni la validation du freinage et du verrouillage. Aucun résultat expérimental n'est présumé.


### Convention de saisie pour l'analyseur
Dans la colonne `test_type` du CSV vis, utiliser exactement `bearing_only`, `screw_nut_no_load` ou `screw_nut_loaded`. Pour `direction`, utiliser `raise` et `lower` (ou `up` et `down`). La correction de traînée exige le même `configuration_id`, la même vitesse et le même sens pour la mesure `bearing_only`. Pour calculer le coefficient de frottement apparent, fournir au script le diamètre moyen réellement mesuré avec `--mean-diameter-mm`; sans cette option, le calcul de μ est volontairement omis.
