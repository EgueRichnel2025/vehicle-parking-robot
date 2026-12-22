# Y100 — exigences préliminaires de protection contre la chute — V1

**Statut : exigences fonctionnelles et étude d'architecture uniquement. Aucun dispositif anti-chute n'est dimensionné ou construit.**

## 1. Déclencheur de l'étude

Le catalogue Bosch Rexroth BSHP R999000485/2025-11 réserve le système de rails à billes aux fonctions de guidage et de positionnement. Il indique qu'en montage vertical ou suspendu, le bloc peut se libérer du rail si des billes sont perdues ou endommagées. Le bloc doit être sécurisé contre la chute ; le fabricant recommande une protection contre la chute des charges.

Le dispositif de protection ne peut donc pas être réduit à :
- un arrêt logiciel ou un capteur de position ;
- les seules vis M5/M6 de l'adaptateur et du rail ;
- un arrêt de fin de course ;
- un frein moteur ou une fonction de maintien dépendant uniquement de la transmission principale ;
- un second composant partageant exactement le même point faible structurel que le guidage primaire.

## 2. Architecture fonctionnelle à étudier

Deux niveaux mécaniques complémentaires sont retenus comme exigences, sans géométrie ni dimensionnement.

### Niveau A — retenue locale du bloc

Une pièce captive indépendante du circuit de billes doit empêcher le bloc et son adaptateur de se séparer librement du profil de rail en cas de perte des éléments roulants.

Exigences :
- ne pas modifier le rail ou le bloc sans accord écrit du fabricant ;
- ne pas charger ni frotter le rail en fonctionnement normal ;
- rester captive sur toute la course de 36 mm et pendant les mouvements de lacet, rangement, extension et déploiement ;
- retenir les pièces et éviter qu'un bloc désolidarisé puisse tomber ;
- ne pas pouvoir se dévisser ou s'ouvrir sous vibration ;
- être inspectable et remplaçable ;
- ne pas être considérée comme protection suffisante si le rail, ses vis ou son support fixe se détachent du châssis.

Toute solution de type cage, étrier ou sabot doit être examinée avec le modèle exact Bosch et les jeux du fabricant. Elle ne doit pas entrer en contact avec les surfaces de roulement ou les joints.

### Niveau B — dispositif indépendant de retenue de la charge

Une seconde chaîne mécanique doit retenir le chariot vertical même si l'ensemble rail, bloc ou support primaire perd sa fonction.

Architecture fonctionnelle à évaluer :
- dispositif d'arrêt mécanique à engagement automatique par ressort, énergie de commande nécessaire pour le libérer ;
- crémaillère ou guide de sécurité indépendant de la paire R1607/R1622 ;
- ancrage sur des éléments du châssis distincts du pont et des fixations qui portent les rails primaires ;
- verrouillage sans dépendre de l'alimentation, du logiciel, du capteur principal ou du moteur ;
- maintien contrôlé en position et arrêt de la descente en cas de rupture ou de perte de puissance ;
- état de verrouillage vérifiable avant toute intervention ;
- possibilité de libération contrôlée pour maintenance, avec support mécanique préalable.

Un câble ou une chaîne secondaire n'est pas automatiquement une solution adéquate : le mou, la vitesse de chute, l'énergie d'impact, l'ancrage et le chemin de charge doivent être calculés. Une crémaillère et un cliquet ne sont pas non plus présumés sûrs sans dimensionnement, essais et analyse des défaillances.

Le niveau B doit avoir un chemin de charge différent du support des rails primaires. Si un même longeron, une même traverse ou une même vis peut provoquer la défaillance simultanée du guidage et de l'arrêt secondaire, l'indépendance n'est pas démontrée.

## 3. Fonctions complémentaires

- Arrêts mécaniques en haut et en bas : empêcher la sortie du bloc du rail ; ils ne protègent pas contre la perte des billes au milieu de la course.
- Butée et support de maintenance : soutenir mécaniquement le chariot avant toute intervention humaine.
- Détection : surveiller l'état engagé/désengagé du dispositif de sécurité, mais ne jamais substituer la détection à l'engagement mécanique.
- Inspection : vérifier usure, fissures, desserrage, corrosion, déformation, engagement, et intégrité des ancrages selon une procédure définie.
- Essai : procéder à des essais progressifs avec masse d'essai contrôlée et zone d'exclusion, après validation des calculs et d'une procédure d'essai par une personne compétente.

## 4. Pré-analyse des défaillances

| Défaillance redoutée | Effet possible | Mesure fonctionnelle exigée | Dépendance à éviter |
|---|---|---|---|
| Perte ou rupture des billes | Bloc pouvant se libérer du rail | Retenue locale captive + dispositif indépendant | Ne pas compter sur la seule circulation de billes |
| Détachement d'un rail | Perte du guidage et chute du chariot | Arrêt secondaire ancré à une autre structure vérifiée | Même traverse et mêmes vis que le rail |
| Rupture d'un pédestal / pont | Défaillance commune des deux rails | Chemin de charge secondaire sur d'autres ancrages | Ancrage du secondaire sur le pont primaire |
| Rupture de l'adaptateur ou du yoke | Désolidarisation de l'interface mobile | Rétention du chariot complet et joints mécaniques dimensionnés | Un seul motif M5 comme unique barrière |
| Rupture / retour arrière de la transmission | Descente non commandée | Arrêt mécanique passif indépendant | Frein moteur seul |
| Perte d'alimentation ou de commande | Perte de maintien actif | Dispositif à engagement passif | Alimentation ou logiciel pour engager |
| Défaut de capteur / fin de course | Surcourse ou absence de détection | Butées physiques + arrêt mécanique secondaire | Capteur seul |
| Intervention de maintenance | Déplacement involontaire du chariot | Étai ou goupille de maintenance captive, consignation | Couple moteur ou pression hydraulique seuls |

Cette table est un dépistage préliminaire, pas une analyse de risques formelle. Les niveaux de gravité, fréquence d'exposition, possibilité d'évitement, performance requise et validation doivent être établis dans une analyse de risques du système complet.

## 5. Données obligatoires avant tout dimensionnement

Aucune force de retenue ni section n'est proposée tant que les données suivantes ne sont pas établies :

1. masse maximale réelle de toutes les pièces mobiles, accessoires et charge ;
2. charge de véhicule maximale visée, centre de gravité et enveloppe dynamique ;
3. vitesse, accélération, décélération et course verticale maximales ;
4. distance libre avant engagement de l'arrêt secondaire et déformation acceptable ;
5. cas de charge de choc et facteur dynamique déterminés par une analyse ;
6. matériau, section, épaisseur, qualité et état des longerons du châssis réel ;
7. positions des ancrages secondaires et confirmation qu'ils sont indépendants du support primaire ;
8. instructions et approbation Bosch pour le montage exact du R1607/R1622 ;
9. exigences réglementaires applicables, analyse de risques et niveau de performance de sécurité attendu.

Après réception de ces éléments, il faudra calculer la charge statique, l'énergie de chute, les efforts d'arrêt, les contraintes d'ancrage, la déformation, le flambement, la fatigue, les fixations et les marges résiduelles, puis valider par essais adaptés.

## 6. Décision

- La retenue locale du bloc et l'arrêt indépendant de la charge sont deux fonctions distinctes.
- La meilleure architecture fonctionnelle à étudier est une double protection : retenue locale captive et arrêt indépendant ancré sur le châssis.
- Aucun plan de fabrication, dimension, matériau, type de vis, soudure, crémaillère ou frein n'est choisi.
- Aucun essai de levage, même à vide ou avec une charge humaine, n'est autorisé par ce document.
- Le levage d'un véhicule reste interdit jusqu'à validation complète par un ingénieur compétent, confirmation fabricant et essais de sécurité appropriés.

## 7. Références

- Bosch Rexroth AG, R999000485/2025-11, pages 6 et 8 : interchangeabilité et usage prévu.
- Bosch Rexroth AG, R999000485/2025-11, pages 56–57 : bloc R1622 SNS.
- Bosch Rexroth AG, R999000485/2025-11, page 120 : rail R1607 SNS pour fixation par-dessous et obligation de respecter les instructions de montage.
- Bosch Rexroth AG, R999000485/2025-11, chapitre Instructions for mounting : avertissement concernant le risque de libération du bloc en installation verticale/suspendue et nécessité d'une protection contre la chute.
