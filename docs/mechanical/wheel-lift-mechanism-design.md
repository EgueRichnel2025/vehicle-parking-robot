<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Mécanisme de levage des pneus — conception préliminaire v1

## 1. Principe retenu

Le robot ne soulève pas la voiture en pinçant les flancs des pneus. Chaque roue est reprise sous la bande de roulement par deux bras latéraux. Chaque bras porte trois rouleaux, soit six rouleaux par pneu. Les rouleaux facilitent le positionnement latéral du pneu au moment de l'engagement.

Une fois les deux bras sous le pneu, un chariot à rouleaux est levé de 40 mm par un coin de 8° entraîné par une vis trapézoïdale TR24×5. Les deux vis d'une cassette sont synchronisées par un arbre transversal. Une butée articulée retient le pneu ; une broche mécanique indépendante verrouille le chariot en position haute.

L'architecture s'inspire de fonctions décrites dans le brevet Hyundai WIA WO2026089261A1 (bras repliables/déployables, actionnement lié, rouleaux et butée de retenue). Notre coin élévateur vertical est une proposition de conception distincte, non une affirmation sur le mécanisme exact du robot commercial.

## 2. Architecture à l'échelle du véhicule

- Deux robots synchronisés : un au train avant, un au train arrière.
- Deux cassettes de levage par robot : une par roue.
- Deux bras porteurs par cassette : 8 bras pour la voiture.
- Trois rouleaux par bras : 24 rouleaux au total.
- Deux vis TR24×5 synchronisées par cassette : 8 vis de levage.
- Un motoréducteur de levage par cassette : 4.
- Un moteur de déploiement par cassette : 4.
- Total préliminaire : 8 moteurs pour le levage et le déploiement, hors locomotion du robot.

Le point de contact des rouleaux est placé sur la partie basse de la bande de roulement, à environ X = ±140 mm du centre du pneu. Pour un rayon théorique de 317,25 mm, la hauteur géométrique du point de contact vaut :
z = R - sqrt(R² - 140²) ≈ 32,6 mm.
Avec des rouleaux de diamètre 30 mm, leur centre initial est à environ 17,6 mm. Leur déplacement vertical de 40 mm amène le pneu à la hauteur levée correspondante.

## 3. Pré-dimensionnement des efforts

Le scénario de calcul retient une masse véhicule de 1 600 kg, une répartition statique 60 % avant / 40 % arrière, un facteur dynamique de 1,5 et une répartition défavorable 60/40 entre les deux bras d'un pneu. La masse de 1 600 kg n'est pas présentée comme la masse à vide vérifiée de l'Elantra ; c'est une hypothèse de calcul à remplacer par la donnée véhicule validée.

| Grandeur | Résultat |
|---|---:|
| Charge de calcul par roue avant | 7,063 kN |
| Charge nominale par bras avant | 3,532 kN |
| Bras avant le plus chargé (60 %) | 4,238 kN |
| Charge de calcul par roue arrière | 4,709 kN |
| Charge moyenne par rouleau de l'arm le plus chargé (3 rouleaux) | 1,413 kN |

### Bras porteur

Le bras est évalué comme une poutre encastrée équivalente de section pleine rectangulaire 70 × 45 mm et de portée 668 mm. Cette portée correspond au pivot estimé et au point de contact ; le modèle ne représente pas encore le détail réel de l'emboîtement télescopique.

- Acier supposé : S355 ; module d'Young 210 GPa.
- Moment quadratique : 531 562,5 mm⁴.
- Module de section : 23 625 mm³.
- Contrainte de flexion calculée : 119,8 MPa.
- Flèche calculée à l'extrémité : 3,77 mm.
- Rapport limite d'élasticité / contrainte simple : 2,96.

Le rapport 2,96 est un écran de calcul sur une poutre équivalente, pas un facteur de sécurité final. Les trous, soudures, concentrations de contraintes, glissières télescopiques, assemblages boulonnés, flambement local et fatigue ne sont pas inclus.

### Coin et vis

- Course verticale : 40 mm.
- Angle du coin : 8°.
- Course horizontale théorique : 284,6 mm.
- Coefficient de frottement coin/glissière supposé : 0,12.
- Effort horizontal de calcul par coin avec majoration d'actionneur : 1,404 kN.
- Vis : TR24×5 ; diamètre moyen supposé 21 mm, diamètre à fond de filet supposé 18,5 mm.
- Couple estimé par vis : 3,42 N·m.
- Couple total aux deux vis d'une cassette : 6,85 N·m.
- Avec réducteur 20:1 et rendement 0,80, couple d'entrée estimé : 0,428 N·m.
- Motorisation envisagée pour l'étude : 0,75 N·m nominal à l'arbre moteur avant réducteur ; vitesse, cycle thermique, démarrage, courant et référence catalogue restent à choisir.

L'angle d'hélice estimé de la vis (4,33°) est inférieur à l'angle de frottement de filet calculé (7,08°) pour le coefficient de 0,12 : le filet serait auto-freinant dans ces hypothèses. Le verrou mécanique est néanmoins conservé car le frottement dépend de la lubrification, de l'usure et de l'état de surface.

La course de coin de 285 mm est longue. Elle doit être conditionnée dans la portée de bras estimée à 668 mm, avec son écrou, ses paliers, le moteur et les fins de course. Le dessin v1 n'est pas encore une validation de cet encombrement mobile.

### Rouleaux et broches

- Diamètre des rouleaux : 30 mm.
- Broche simplifiée : 15 mm.
- Charge moyenne calculée par rouleau dans le cas défavorable : 1,413 kN.
- Contrainte de cisaillement double calculée sur la broche : environ 8,0 MPa.

Ce calcul ne vérifie pas le matage, la flexion réelle de la broche, la durée de vie des roulements, la pression de contact rouleau/pneu ni la résistance de la bande de roulement.

## 4. Séquence fonctionnelle proposée

1. Robot se positionne près de l'essieu et aligne ses bras avec les pneus.
2. Bras repliés sont déployés latéralement sous la bande de roulement.
3. Capteurs confirment les positions déployées et l'appui du pneu sur les rouleaux.
4. Deux vis synchronisées par cassette déplacent le coin ; les rouleaux montent de 40 mm.
5. Une broche mécanique verrouille chaque chariot ; une butée articulée retient chaque pneu.
6. Les capteurs de charge et de hauteur vérifient l'équilibre entre les quatre roues.
7. Les deux robots coordonnent le levage et la translation ; le verrou reste engagé pendant le déplacement.
8. Pour la dépose, le véhicule est reposé de façon contrôlée avant déverrouillage et repli des bras.

Les capteurs minimums à prévoir sont : présence/position du bras déployé, fin de course haute/basse du chariot, mesure de charge sur cassette ou bras, état du verrou, et détection de roue correctement centrée.

## 5. Livrables

- Générateur : cad/robot/builders/build_tire_lift_mechanism_v1.py
- Rapport : cad/reports/robot/wheel_lift_mechanism_report_v1.json
- Hypothèses et dimensionnement détaillés : cad/reports/robot/wheel_lift_mechanism_sizing_v1.json
- Cas de charge : cad/reports/robot/data/wheel_lift_mechanism_load_cases_v1.csv
- Module déployé : cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_deployed_v1.gltf
- Module levé : cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_raised_v1.gltf
- Système à deux robots / quatre pneus : cad/assemblies/vehicle-robot/vehicle_two_robot_tread_lift_system_v1.gltf
- Planche de conception : assets/renders/wheel_lift_mechanism_design_board_v1.jpg
- Dessin technique schématique : assets/diagrams/preliminary/04-tire-lifting-mechanism-v1.svg

Modes du visualiseur :
- python3 cad/tools/view_model.py wheel-lift-module-deployed
- python3 cad/tools/view_model.py wheel-lift-module-raised
- python3 cad/tools/view_model.py wheel-lift-system

## 6. Limites et suite indispensable

Les dimensions et charges restent un pré-dimensionnement. Il faut encore :
- vérifier la masse réelle et les charges d'essieu de la variante exacte ;
- calculer le bras télescopique réel (sections emboîtées, longueur de recouvrement, jeu, glissement et verrouillage) ;
- dimensionner les soudures, axes, paliers, rouleaux, écrous et supports de vis ;
- vérifier la pression admissible sur les pneus et la tenue de la bande de roulement ;
- calculer la stabilité globale et la répartition de charge entre les deux robots ;
- simuler la suspension, l'écrasement du pneu, le roulis/tangage et les défauts de niveau du sol ;
- vérifier le passage sous les composants par des hauteurs locales mesurées ou une CAO constructeur fiable.

Aucun résultat ici ne constitue une validation de levage réel ou une autorisation de fabriquer/exploiter le système.

## Mise à jour géométrique après animation 3D — 10 décembre 2026

La vérification de l'enveloppe du pneu a conduit à déplacer les deux lignes de rouleaux de contact de X = ±140 mm à X = ±220 mm par rapport au centre de roue. Pour un rayon de 317,25 mm, la hauteur du profil inférieur vaut `z = R - sqrt(R² - x²)` : 32,56 mm à 140 mm, contre 88,67 mm à 220 mm. Le bras télescopique de l'animation (sommet à Z = 36 mm) chevauchait donc le pneu d'environ 3,44 mm à l'ancienne position. La nouvelle position libère environ 52,7 mm sous le profil inférieur du pneu pour ce bras.

Cette correction est intégrée dans le générateur statique et le générateur d'animation. Elle modifie le point de reprise : les rouleaux soutiennent désormais le bas de l'épaulement de la bande de roulement, pas le point situé à ±140 mm. La charge, la pression locale du pneu et la géométrie réelle de contact restent à vérifier avec une vraie enveloppe pneumatique et une analyse de contact.

## Séquence cinématique 3D v1

Le script `simulation/experiments/visualization/animate_tire_lift_v1.py` produit 53 images sur 13 s simulées : déploiement 3 s, confirmation de contact 0,5 s, levage 40 mm à 5 mm/s pendant 8 s, verrouillage 0,8 s et état READY. La même consigne idéale est appliquée aux quatre cassettes.

Sorties : `assets/animations/vehicle_lift_sequence_v1.gif`, `assets/renders/vehicle_lift_sequence_storyboard_v1.jpg`, `simulation/results/tire_lift_kinematics_v1.csv` et `simulation/results/tire_lift_kinematics_summary_v1.json`.

Cette animation est une visualisation cinématique paramétrique. Elle ne résout pas les liaisons de CAO, les contacts, les collisions, les déformations du pneu, la suspension, les jeux, ni les écarts entre moteurs. La carrosserie représentée dans l'animation est une enveloppe transparente simplifiée ; le modèle de référence Elantra est conservé séparément.

**Intégration logicielle :** l'animation utilise actuellement son propre profil temporel, aligné sur les durées de l'automate nominal. Elle n'appelle pas encore directement `LiftSupervisor`; cette liaison logicielle reste une étape à faire avant de considérer la visualisation comme une exécution de l'automate.


## Mise à jour — géométrie de contact des rouleaux et résultat MuJoCo

La revue de la première simulation physique a établi que les rouleaux doivent tourner autour d'axes parallèles à l'axe de roue (Y). Pour un rayon de pneu de 317,25 mm, un rayon de rouleau de 15 mm et une ligne de contact du pneu à X = ±220 mm, les centres des rouleaux sont placés à X = ±230,3 mm et Z = 77,77 mm afin d'obtenir une tangence circulaire exacte. Le constructeur CAD et l'animation utilisent maintenant cette disposition et trois positions sur la largeur (Y = -65, 0 et +65 mm par rapport au centre du pneu).

Dans le modèle MuJoCo rigide du quart de véhicule, les six rouleaux ont chacun un contact actif et portent chacun 952,97 N de normale à la fin du levage. Ce partage égal est propre au modèle symétrique idéal et ne doit pas être pris comme une charge garantie sur un pneu déformable.

## Simulation MuJoCo du mécanisme TR24×5 + cale 8° — 10 décembre 2026

Une séquence multibody a été créée dans le modèle de simulation dédié. Deux cales inclinées à 8° sont déplacées par deux vis TR24×5 indépendantes (même consigne de position), les galets suiveurs soulèvent le chariot à six rouleaux et une goupille de démonstration déclenche deux contraintes idéales de verrouillage.

Résultats au verrouillage : course des cales 284,608 mm, levée chariot maximale 39,824 mm, six contacts pneu–rouleaux, aucun contact pneu–sol, dérive des cales 0,0068 mm sous 150 N inverses par cale. Retour : chariot −0,005 mm, roue à 0,402 mm de la hauteur de sol nominale. Neuf contrôles automatiques passent.

Réserve dimensionnante : couple d'actionneur moyen 22,395 N·m/vis (pic 32,916), contre couple statique indépendant 1,102 N·m/vis (facteur 20,3). Cette incohérence doit être résolue avant tout dimensionnement moteur/réducteur. La goupille de 225 mm est un déplacement placeholder et ses contraintes remplacent idéalement le contact réel d'un verrou. Les vis sont commandées séparément, aucun arbre d'accouplement n'est modélisé.


## Audit du couple TR24×5 et correction des interférences — 10 décembre 2026

L'audit du modèle de cale a identifié les origines du couple v1 artificiellement élevé : les cales centrées à Y = ±75 mm et les galets suiveurs traversaient l'enveloppe du pneu de 195 mm de largeur ; les réactions de collision atteignaient des valeurs irréalistes. Les pistes ont été déplacées à Y = ±140 mm, ce qui laisse 7,5 mm entre leur bord intérieur et le flanc du pneu. Le contrôle de toute la simulation v3 compte zéro contact d'interférence.

Le modèle ne compte plus la sortie du contrôleur de position comme couple de charge. Il mesure la réaction au degré de liberté de chaque vis, puis ajoute analytiquement le frottement de filetage. Le galet suiveur étant roulant, le calcul statique ne lui applique pas le frottement complet d'un patin en glissement. Le ressort vertical artificiel du corps roue a aussi été retiré pour conserver le cas de charge rigide sans suspension.

Bilan v3 : 10/10 contrôles réussis ; levée 39,879 mm ; six contacts pneu–rouleaux et zéro contact pneu–sol en position haute ; dérive de verrouillage 0,0048 mm ; couple moyen corrigé 0,699 N·m/vis contre 0,639 N·m/vis en statique (écart 9 %). La goupille est toujours une contrainte idéale, les filets ne sont pas maillés et le couple reste basé sur des hypothèses de frottement. Aucun moteur/réducteur n'est encore qualifié. Détails, limites et fichiers : docs/mechanical/tr24x5-wedge-mujoco-v3-audit.md.


## Pré-dimensionnement moteur et transmission — 10 décembre 2026

Pour un module de roue, deux vis TR24×5 travaillent à 426,92 tr/min en moyenne et 640,38 tr/min en pointe sous profil smoothstep. Le couple corrigé du filetage vaut 0,699 N·m moyen et 0,764 N·m en pointe par vis. En ajoutant de façon conservative l'inertie de vis (0,201 N·m) et un facteur de service provisoire 2, le besoin à la sortie de la paire atteint 3,86 N·m.

Option de travail : réduction 2:1, moteur servo BLDC/PMSM d'environ 500 W à 1 500 tr/min (couple nominal 3,18 N·m), distribution commune synchronisée des deux vis. Sortie de transmission : cible catalogue 5 N·m et 650 tr/min minimum, rendement combiné supposé 85 %. La fiche détaillée est motor-gearbox-sizing-v1.md.

Réserve majeure : l'amortissement 0,02 N·m·s/rad des charnières de vis dans le MJCF n'est pas calibré. S'il était une perte physique, le dimensionnement grimperait à environ 8,42 N·m de sortie paire et 664 W moteur (facteur de service inclus). Il faut donc qualifier les pertes réelles et le cycle de service avant achat. Aucun moteur/réducteur commercial n'est sélectionné.

## Réconciliation du dimensionnement moteur et sensibilité 720 kg — 20 décembre 2026

L'ancien calcul analytique 20:1 / 0,75 N·m et la note ultérieure 2:1 / 500 W n'utilisent pas le même modèle de frottement ni la même architecture de transmission. La simulation MuJoCo v3 à 420 kg ne couvrait que 58,3 % de la charge avant de conception historique (720 kg). Une sensibilité séparée à 720 kg a été exécutée ; elle atteint 39,799 mm de levée, avec 10/10 contrôles du modèle. Elle reste mono-roue rigide, vis indépendantes, verrou idéal et friction de filet analytique. Voir `docs/mechanical/lift-drive-reconciliation-audit-v1.md` pour les différences, le nouveau pré-dimensionnement et les portes non levées. Aucun moteur ou verrou n'est validé.



## Synchronisation TR24×5 et appuis de service — dépistage V1, 20 décembre 2026

Une simulation mono-roue à 720 kg, issue du scénario historique non vérifié, teste un arbre commun idéal entraînant deux vis et deux chiens d'appui rétractables qui reprennent le maintien en position haute. Les 14 contrôles du modèle passent ; phase arbre/vis 0,1031°, désaccord des cales 0,0522 mm, charge de contact établie d'environ 4,466 kN par chien et descente de 0,8503 mm sous 1 000 N additionnels. Les renvois et la retenue des chiens restent idéalisés ; aucune protection anti-chute pleine course n'est modélisée. Voir docs/mechanical/tr24x5-synchronized-drive-service-lock-screen-v1.md. Aucun matériel n'est dimensionné ou libéré.
## Protection anti-chute pleine course — dépistage énergétique V1, 20 décembre 2026

Les chiens d'appui V1 ne protègent que le maintien en position haute. Un dépistage énergétique séparé explore une paire de crémaillères/cliquets comme protection passive pendant les 40 mm de course. Sur la charge historique non vérifiée de 7 063,2 N, un exemple à 3 mm de pas, 0,5 mm de jeu et 1 mm de déformation d'arrêt donne 24,72 J et 31,78 kN de force moyenne totale d'arrêt ; ce chiffre n'est pas une force de pointe ni une capacité de pièce. La sensibilité montre que le mou et la déformation modifient fortement l'effort. Voir docs/mechanical/tr24x5-full-stroke-fall-arrest-screen-v1.md. Aucun cliquet ni dispositif n'est dimensionné ou libéré.

## Prototype dynamique de crémaillères et cliquets à ressort — 20 décembre 2026

Un prototype de contact MuJoCo teste neuf cas à trois hauteurs intermédiaires (21,75 / 22,75 / 23,40 mm) : deux cliquets actifs, cliquet gauche neutralisé et cliquet droit neutralisé. Après coupure du servo de levage et des servos de rétraction, les ressorts déploient les patins vers les tablettes de crémaillère. Les neuf cas atteignent un contact et restent dans la course ; la descente maximale de cet échantillon est 2,10 mm. Dans le cas un seul cliquet actif à 23,40 mm, la force de pointe atteint 163,09 kN (165,86 kN au pas de temps raffiné de 12,5 µs ; écart 1,67 %). Ces forces très élevées exigent le dimensionnement des dents, patins, ancrages et du bâti avant toute conclusion. Le modèle utilise des dents rectangulaires simplifiées, des crémaillères fixées au monde et un chariot sans roulis/lacet ; il ne représente pas la montée ratchettée ni la structure réelle. Voir `docs/mechanical/tr24x5-spring-applied-rack-pawl-fall-v1.md`. Ce résultat est une capture cinématique dans le modèle, pas une qualification matérielle.


## Denture unidirectionnelle et coupure pendant la montée — prototype V1, 20 décembre 2026

Le prototype de contact remplace les tablettes rectangulaires par une denture trapézoïdale avec rampe d'approche et face horizontale de retenue. Le cliquet est une bille sur coulisseau à ressort ; le test coupe l'entraînement pendant que le patin est repoussé sur la rampe à une vitesse commandée de 5 mm/s. Neuf scénarios couvrent trois phases de rétraction (0,5 / 1,5 / 2,5 mm), deux cliquets disponibles et défaillance de chaque côté séparément. La descente maximale mesurée est de 0,948 mm pour le cas 2,5 mm / un seul cliquet actif ; la pointe de contact sur le cliquet restant atteint 34,23 kN. Les neuf cas retrouvent un appui final qui reprend au moins 90 % de la charge modélisée. Une montée de 21,75 à 27,76 mm suivie d'une coupure moteur donne 0,095 mm de descente et environ 3,53 kN d'appui final par côté. Le raffinement du pas de temps donne un écart de 0,082 % sur la pointe du cas de défaut maximal.

Ce prototype n'est pas un cliquet pivotant de fabrication : la bille, le coulisseau à ressort et le profil de dent sont simplifiés. Les rails sont fixes au monde, sans déformation ni vérification des ancrages ; le chariot n'a ni roulis ni lacet. Les efforts de pointe restent à vérifier par calcul de dent, pivot, appuis, ancrages, bâti, FEA et essais physiques. Voir `docs/mechanical/tr24x5-one-way-rack-pawl-tooth-profile-v1.md`. Aucun composant n'est dimensionné ou autorisé à lever un véhicule.

## Dépistage de flexion à la racine de dent de crémaillère — 20 décembre 2026

À partir du pic de contact MuJoCo d'environ 34,235 kN du cas à un seul cliquet actif, un calcul élémentaire en console rectangulaire a été appliqué à la petite géométrie de démonstration (largeur 8 mm, épaisseur de racine 3 mm, porte-à-faux 2 mm). Il donne environ 5 706 MPa de flexion nominale et 2 140 MPa de cisaillement nominal maximal. Une grille de 108 variantes de largeur, épaisseur et porte-à-faux explore l'effet géométrique ; sa variante basse en flexion est 128,4 MPa pour 32 × 10 mm et 2 mm de porte-à-faux. Ces chiffres ne sont pas des critères d'acceptation : aucune matière ni contrainte admissible n'est choisie et la console rectangulaire n'est pas le vrai raccordement dent–rail. La géométrie miniature actuelle est donc à écarter comme proposition structurelle. Voir `docs/mechanical/tr24x5-rack-pawl-tooth-root-screen-v1.md`. Aucun dimensionnement ou levage réel n'est autorisé.

## Dépistage de pression de contact de la denture anti-chute — 20 décembre 2026

Le pic de contact du cas à un seul cliquet actif (34,235 kN) a été utilisé pour un dépistage de l'interface entre la bille de cliquet et la face de retenue. Pour le rayon de bille de démonstration de 0,75 mm et un module réduit paramétrique de 115 GPa, le calcul sphère–plan de Hertz donne un rayon de contact théorique de 0,551 mm et un rapport a/R de 0,735 : l'hypothèse de petit contact est hors domaine fiable. La pression mathématique de 53,8 GPa sert uniquement de signal d'alerte, pas de contrainte de conception. Une grille de 32 combinaisons rayon/module et cinq aires projetées de patin plan a été produite ; la pression moyenne projetée varie de 107 à 2 140 MPa selon l'aire supposée. Aucun matériau, état de surface ou pad n'est sélectionné. La bille 0,75 mm doit rester un artifice de contact du prototype et ne doit pas être reprise telle quelle en CAO industrielle. Voir `docs/mechanical/tr24x5-rack-pawl-contact-pressure-screen-v1.md`. Aucun dimensionnement ou levage réel n'est autorisé.

## Architecture visuelle d'une retenue indépendante et dépistage du chemin de charge — 20 décembre 2026

Une nouvelle scène Blender V1 explore un dosseret de crémaillère continu avec bride arrière, deux renforts triangulaires et une traverse de sécurité dédiée. Le côté mobile utilise un levier de cliquet pivotant dans une chape à double cisaillement, un ressort de rappel schématique et un patin plan large. La vis TR24×5 est montrée à côté comme actionneur de référence, hors du chemin de retenue. La scène fournit les exports BLEND, OBJ et STL, mais ses dents sont des maillages séparés qui se chevauchent visuellement ; elles ne sont pas booléennement fusionnées. Les cotes affichées sont des paramètres visuels, pas des dimensions libérées. Voir `docs/mechanical/tr24x5-independent-rack-pawl-architecture-concept-v1.md`.

Un dépistage nominal avec le pic non vérifié de 34,235 kN du cas à un seul cliquet donne, pour les paramètres visuels actuels, environ 7 957 MPa de flexion nominale à la racine de dent, 341 MPa de cisaillement moyen de l'axe Ø8 en double cisaillement idéal, 357 MPa de pression projetée dans deux oreilles de 6 mm et 122 MPa de pression moyenne projetée du patin 28 × 10 mm. Ces chiffres ignorent de nombreux effets réels et ne sont pas des critères d'acceptation ; ils montrent que les dimensions visuelles ne sont pas utilisables comme composants réels. La bride, les ancrages et la traverse restent sans vérification. Voir `docs/mechanical/tr24x5-pawl-architecture-load-path-screen-v1.md`. Aucun dimensionnement, fabrication ou levage réel n'est autorisé.


## Comparaison de trois principes de retenue anti-chute — 20 décembre 2026

Une grille comparative de 1 410 cas couvre : crémaillère/cliquet (21), échelle perforée à broche traversante (1 368) et frein de rail serré par ressort (21). La base de charge énergétique reste l'hypothèse non vérifiée de 7 063,2 N par roue ; le pic MuJoCo de 34,235 kN est conservé séparément comme contexte et n'est pas confondu avec cette charge.

Au point de référence, le cliquet à pas 3 mm donne 24,72 J et 31,78 kN d'effort moyen d'arrêt, mais la racine visuelle donne encore environ 7 388 MPa en flexion nominale. La broche traversante à pas 20 mm donne 20,5 mm de chute et 151,86 kN lorsque l'autre rail est défaillant ; le cas idéal de deux rangées décalées réduit géométriquement la chute à 10,5 mm, sans créditer de partage de charge. Le frein à friction exige 176,58 kN de force normale par frein pour μ = 0,12 et un facteur statique 3, sans démontrer un arrêt dynamique.

Aucun principe ne passe une revue de dimensionnement et aucun gagnant n'est déclaré. Voir `docs/mechanical/tr24x5_safety_catch_architecture_comparison_v1.md`, le script de dépistage et ses résultats CSV/JSON. Aucun composant n'est sélectionné ou autorisé pour lever un véhicule.


## Échelle à broches traversantes : optimisation du pas et dépistage de flexion — 20 décembre 2026

Une grille de 12 960 cas balaie des pas de 6 à 20 mm, des pertes d'engagement cumulées de 0,10 à 1,00 mm, des déformations d'arrêt de 0,5 à 5 mm, des broches Ø4 à Ø16 mm et différentes épaisseurs/largeurs de rail. Dans le cas d'un rail défaillant, la chute reprend le pas complet ; la demi-course n'est utilisée que comme meilleure géométrie théorique lorsque les deux rangées décalées fonctionnent.

L'ajout d'un dépistage de flexion de broche fait apparaître une difficulté importante. À pas 8 mm, perte d'engagement 0,25 mm et déformation d'arrêt 1 mm, un exemple géométrique Ø5 / rail 60 × 12 mm donne 8,25 mm de chute, 65,33 kN d'effort moyen, 1 664 MPa de cisaillement moyen de broche et 9 317 MPa de flexion nominale selon le modèle poutre simplifié. Réduire le pas ne suffit donc pas ; la course d'arrêt et le chemin de charge doivent être conçus ensemble.

Voir `docs/mechanical/tr24x5_pin_ladder_capture_optimization_v1.md`, le script de balayage et les résultats CSV/JSON. Le filtre géométrique est exploratoire, pas une règle normative ; aucune matière, dimension, broche ou rail n'est sélectionné. Aucun levage réel n'est autorisé.

## Retenue à broche avec absorbeur d'énergie — bilan V1 (20 décembre 2026)

Un bilan énergétique exploratoire a balayé 4 chutes initiales (6,25 à 20,5 mm) et 7 courses d'absorbeur (2 à 30 mm) sous deux contextes de charge distincts : la charge de roue hypothétique de 7 063,2 N et le pic MuJoCo antérieur de 34,235 kN, gardé à titre de contexte seulement. Au total, 56 configurations sont produites.

Pour la chute de 8,25 mm et une course de dissipation de 10 mm, la base de charge hypothétique demande environ 128,9 J, soit une force moyenne idéale à force constante de 12,89 kN. Un ressort linéaire idéal aurait un pic équivalent de 25,78 kN mais stockerait l'énergie au lieu de la dissiper, avec risque de rebond ; un dispositif dissipatif et une retenue anti-rebond séparée restent nécessaires. Voir `docs/mechanical/tr24x5_pin_absorber_energy_v1.md` et ses CSV/JSON. Ce bilan n'est ni une simulation d'impact ni un dimensionnement, et aucun levage réel n'est autorisé.

## Comparaison de courbes dissipatives idéalisées — 20 décembre 2026

Une grille de 160 cas compare une courbe hydraulique idéalisée en rampe pic-plateau et un élément d'écrasement à plateau, sur quatre chutes et cinq courses. À 8,25 mm de chute et 20 mm de course, la charge hypothétique de 7 063,2 N requiert 199,5 J. La rampe hydraulique idéale donne un pic de 9,98 à 13,30 kN selon le rapport pic/plateau ; sa surface force-course est calibrée exactement sur l'énergie cible, ce qui ne prédit pas la performance d'un amortisseur réel. Le plateau d'écrasement à 0,7 ou 0,9 de la force moyenne n'absorbe pas assez d'énergie dans ce cas ; 1,0 atteint l'énergie cible avec un pic d'initiation illustratif de 12,47 kN. Voir `docs/mechanical/tr24x5_dissipative_absorbers_v1.md` et résultats CSV/JSON. Courbes abstraites, pas de composant sélectionné, aucun levage réel autorisé.
