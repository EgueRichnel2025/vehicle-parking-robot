<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — protocole d’acquisition synchronisée v1

**Statut : PRÉPARÉ — AUCUN ESSAI PHYSIQUE AUTORISÉ.**  
Périmètre : une cassette de roue, deux vis TR24×5. Ce document organise la métrologie et l’acquisition des données ; il ne donne aucune capacité de levage et n’autorise ni la construction du banc, ni la mise en mouvement, ni l’application d’une charge.

## 1. Objectifs de mesure

Trois besoins sont déjà identifiés :

1. mesurer simultanément les réactions verticales gauche et droite ;
2. mesurer les couples et vitesses des deux vis, sans supposer un partage égal ;
3. enregistrer le cycle complet du groupe moteur–variateur–réducteur–distribution, avec courant, tension, frein/verrou et températures.

Les gabarits de mesures statiques et de cycle sont actuellement vides. Aucun essai physique n'est déclaré effectué.

## 2. Écrans de charge et gamme des capteurs de couple

Le criblage statique du banc avait donné :

| Grandeur | Enveloppe de modèle |
|---|---:|
| Réaction maximale d’un support | 6 075 N |
| Somme maximale des deux réactions | 7 231 N |
| Force maximale de référence au vérin | 7 063 N |
| Couple maximal d’une vis dans le modèle statique de partage | 2,192 N·m |

Les anciennes cellules 0–10 kN et les anciens capteurs ±5 N·m étaient des gammes candidates issues de cet écran statique uniquement.

Un autre modèle de dimensionnement moteur/transmission donne un couple agrégé de 5,6167 N·m pour la paire de vis dans le cas 720 kg avec facteur 2 déjà inclus. La sensibilité avec amortissement MJCF non calibré atteint 10,9816 N·m pour la paire. Ces cas appartiennent à des modèles différents et ne doivent pas être fusionnés.

La répartition de ces couples entre les branches n’est pas mesurée. Il serait incorrect de diviser le couple de paire par deux. Une branche pourrait transmettre une fraction nettement supérieure à 50 %.

**Décision métrologique :**
- ±5 N·m reste une gamme candidate pour les essais de pertes à faible couple, après vérification.
- ±5 N·m n’est pas accepté comme gamme universelle pour le cycle complet.
- ±20 N·m est conservé comme gamme de discussion pour les deux transducteurs de branche ; elle couvre 10,982 N·m avec environ 54,9 % d’utilisation de pleine échelle.
- ±20 N·m ne couvre pas une surcharge ou un choc encore inconnu ; ce n’est ni une sélection ni une preuve de capacité dynamique.
- Les capteurs 0–10 kN restent des candidats de criblage statique ; leurs capacités de surcharge, charges latérales, montages et transitoires doivent être confirmés.

Avant achat, il faut une enveloppe couple–temps de branche approuvée, la vérification de vitesse, de bande passante, de fatigue, de surcharge, de rigidité et d’interface mécanique du transducteur.

## 3. Architecture des mesures

### 3.1 Partage de charge quasi-statique

Voies analogiques simultanées minimales :

| Capteur | Fonction |
|---|---|
| LC-L | Réaction verticale du support gauche |
| LC-R | Réaction verticale du support droit |
| LC-ACT | Force appliquée au vérin, indépendante |
| TC-L | Couple dans la branche de vis gauche |
| TC-R | Couple dans la branche de vis droite |
| POS-Z | Déplacement réel de la cale/chariot |

Ajouter POS-E pour l’excentricité réelle de la ligne d’action, ENC-L/ENC-R pour les vitesses et les températures de paliers pertinentes.

La comparaison statique actuelle de partage des deux vis ne s’applique qu’aux fenêtres de montée quasi-statique. Elle ne valide pas la descente, les accélérations, les inversions ou les arrêts.

### 3.2 Cycle complet du groupe d’entraînement

Voies analogiques rapides minimales proposées : neuf voies synchronisées :

- LC-L, LC-R, LC-ACT ;
- TC-L, TC-R ;
- VBUS, IBUS ;
- POS-Z, POS-E.

Ajouter, lorsque la géométrie et la validation constructeur le permettent, un capteur direct de couple côté moteur TC-M et/ou côté sortie réducteur TC-G. Les courants de phase U/V/W sont optionnels si une acquisition isolée et validée est réalisable. Ne jamais déduire un couple moteur du seul courant sans relation couple/courant validée pour le moteur, le variateur et le point de fonctionnement exacts.

Mesures de vitesse distinctes : moteur, sortie réducteur si accessible, vis gauche et vis droite. Les deux codeurs de vis restent indispensables pour quantifier la différence de vitesse et la synchronisation.

Mesures thermiques proposées : carter moteur, enroulement moteur si le constructeur fournit une sonde exploitable, variateur, carter réducteur, palier gauche, palier droit, écrou gauche, écrou droit et ambiance. Une température de carter ne doit pas être renommée « température d’enroulement ».

Événements numériques : activation variateur, défaut variateur, commande frein, retour réel de frein si disponible, retour de verrou mécanique, arrêt d’urgence, interverrouillage de carter et marqueur de cycle.

## 4. Acquisition et synchronisation

| Groupe | Fréquence minimale proposée | Exigence |
|---|---:|---|
| Force, couple, tension, courant, position | 1 000 Hz par voie rapide | Échantillonnage simultané ou déphasage caractérisé |
| Codeurs | Capture matérielle ≥100 kHz | Comptage sur horloge matérielle, sens et index |
| Températures | ≥10 Hz | Horodatage sur la même base de temps |
| États logiques | Horodatage matériel des fronts | Commande et retour distincts |

Les valeurs de 1 kHz et 100 kHz reprennent le criblage d’instrumentation déjà présent. Elles doivent être confirmées à partir de la bande passante réelle des capteurs, du variateur et des transitoires à observer. Le mode dynamique vise un écart d’ouverture d’échantillonnage des voies analogiques ≤100 µs ; les événements numériques visent une erreur d’horodatage ≤1 ms. Ce sont des objectifs de conception, pas des performances déjà démontrées.

Utiliser une horloge matérielle commune ou des horloges matériellement synchronisées. Chaque échantillon rapide doit conserver :
- un compteur entier monotone ;
- le temps monotone en secondes depuis le déclenchement matériel ;
- l’horodatage UTC pour traçabilité ;
- l’identifiant d’horloge DAQ.

Un horodatage de système seul ne suffit pas pour reconstruire la synchronisation entre voies.

## 5. Étalonnage et incertitudes

Chaque chaîne complète doit être étalonnée, capteur, conditionneur, câble et voie DAQ inclus.

- **Force :** étalonnage installé dans le sens de charge réel ; points croissants et décroissants ; zéro ; hystérésis ; répétabilité ; fluage ; effets thermiques ; sensibilité aux efforts latéraux et surcharge.
- **Couple :** étalonnage dans les deux sens de rotation ; zéro ; hystérésis ; répétabilité ; vitesse admissible ; surcharge et fatigue ; alignement des accouplements.
- **Vitesse :** vérification du nombre d’impulsions par tour, du sens, de l’index et de la vitesse contre une référence indépendante.
- **Position :** étalonnage sur toute la course, zéro mécanique documenté et sens positif de l’excentricité marqué à droite.
- **Électrique :** vérification de polarité, plage, isolation, bande passante et mise à l’échelle pour tension et courant ; consigner le sens régénératif.
- **Température :** type de sonde, câblage, emplacement, temps de réponse, méthode de fixation, certificat et source de température d’enroulement.

Établir un budget d’incertitude par voie : certificat d’étalonnage, résolution DAQ, gain, répétabilité, alignement, diaphonie, dérive thermique et bande passante. Les objectifs antérieurs (≤1 % de la lecture pour les cellules de charge, ≤0,05 % pleine échelle pour le capteur de couple) sont des cibles préliminaires à démontrer au point de fonctionnement, pas des performances acquises.

Aucune donnée ne doit servir à recalibrer le modèle sans identifiant de certificat, date d’échéance, plage, incertitude et correspondance entre capteur et canal.

## 6. Matrice de préparation des essais

La matrice contient les étapes M0 à M6 :
- M0 : revue de conception et des risques ;
- M1 : étalonnage et vérification de la DAQ ;
- M2 : vérification fonctionnelle à vide des capteurs et interverrouillages ;
- M3 : caractérisation séparée des pertes vis–écrou et guidages ;
- M4 : mesure quasi-statique du partage de charge ;
- M5 : acquisition d’un cycle complet ;
- M6 : caractérisation thermique/endurance.

Toutes les étapes sont NOT_PERFORMED et NOT_AUTHORIZED. Leur ordre dans la matrice n’est pas une autorisation implicite d’exécution. Chaque étape exige une procédure spécifique approuvée et la fermeture des conditions préalables correspondantes.

## 7. Liste bloquante avant tout essai

Le fichier de contrôle contient 25 points obligatoires. Ils couvrent la configuration contrôlée, la structure et les ancrages, le vérin, la rétention mécanique indépendante, les butées, la limitation de force, l’arrêt d’urgence, le frein/verrou, les carters, la zone d’exclusion, les capteurs, leur étalonnage, le budget d’incertitude, la synchronisation, les données brutes, l’analyse de risques et l’autorisation écrite du responsable compétent.

Tous les points sont NOT_VERIFIED. La revue doit inclure un responsable d’essai compétent et un relecteur indépendant.

Conditions impératives de préparation :
- aucune personne sous ou dans la zone du bâti chargé ;
- aucun véhicule sur le premier banc ;
- retenue mécanique indépendante et butées physiques, sans dépendance au logiciel ou à la surcharge des cellules ;
- limitation de force et arrêt d’urgence indépendants ;
- carters sur les éléments tournants et points de pincement ;
- zone d’exclusion et commande à distance ;
- procédure d’isolement d’énergie et de déchargement contrôlé.

La capacité du bâti, des supports, de la base, des ancrages, du vérin et de chaque élément de transmission doit être établie séparément avant d’appliquer une force. Ce protocole n’en donne aucune valeur.

## 8. Données brutes et modèles de fichier

Le modèle V1 existant est conservé sans modification. Un modèle V2 est ajouté avec sample_counter, time_monotonic_s, daq_clock_id et quality_flag. Il reste vide et attend une acquisition réelle.

Conserver les données brutes natives en lecture seule. Les CSV d’analyse sont des exports. Les filtres, rééchantillonnages, corrections de zéro et estimations doivent être fournis dans des fichiers dérivés avec leur historique de traitement. Le fichier brut doit être associé à la configuration, au numéro de série des capteurs, aux identifiants d’étalonnage, à l’horloge DAQ, aux fréquences, aux facteurs d’échelle, aux versions logicielles et à son SHA-256.

Ne jamais :
- assembler deux mesures gauche/droite acquises à des instants différents ;
- supposer un partage de couple de 50/50 ;
- utiliser une voie saturée, non étalonnée ou hors plage ;
- retirer les transitoires des fichiers bruts ;
- utiliser le courant comme couple sans étalonnage et modèle constructeur vérifiés ;
- comparer la descente ou les inversions avec l’analyseur statique de montée actuel.

## 9. État actuel et livrables

- Définition : simulation/inputs/mechanical-design/tr24x5_synchronized_acquisition_protocol_v1.json
- Cartographie des canaux : simulation/inputs/mechanical-design/tr24x5_acquisition_channel_map_v1.csv
- Liste de préparation : simulation/inputs/mechanical-design/tr24x5_pretest_readiness_checklist_v1.csv
- Matrice de préparation : simulation/inputs/mechanical-design/tr24x5_acquisition_test_matrix_v1.csv
- Gabarit cycle V2 : simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv
- Audit : simulation/experiments/mechanical-design/audit_tr24x5_synchronized_acquisition_protocol_v1.py
- Résultat d’audit : simulation/results/tr24x5_synchronized_acquisition_protocol_v1/tr24x5_synchronized_acquisition_protocol_audit_v1.json
- Tests : tests/test_tr24x5_synchronized_acquisition_protocol_v1.py

**Conclusion :** la cartographie métrologique, le plan de synchronisation et les documents de préparation sont structurés. La gamme ±5 N·m est explicitement remise en question pour le cycle complet. Aucun capteur ou DAQ n’est sélectionné ; aucun étalonnage ni essai n’a été réalisé ; aucun essai physique, dimensionnement final, fabrication ou chargement n’est autorisé.
