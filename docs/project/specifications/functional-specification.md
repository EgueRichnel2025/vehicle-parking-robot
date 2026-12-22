<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Cahier des charges fonctionnel — Vehicle Parking Robot

- **Version :** 0.1 — première définition fonctionnelle
- **Date :** 9 décembre 2026
- **Statut :** brouillon de conception, à enrichir après l'étude mécanique
- **Périmètre :** prototype numérique, modèles 3D, logiciel et simulation

## 1. Objet du projet

Le projet consiste à concevoir un système robotique capable de prendre en charge un véhicule stationné, de le soulever par ses roues, puis de le transporter vers une autre position sans que le véhicule ait à se déplacer par ses propres moyens.

Le système étudié comporte deux plateformes robotiques mobiles, de faible hauteur, qui se positionnent sous le véhicule. Elles prennent appui sur les roues au moyen de mécanismes de levage, puis se déplacent de façon coordonnée pour transporter le véhicule.

La première version du projet sera entièrement numérique : conception mécanique 3D, développement logiciel, simulation des mouvements et réalisation d'une vidéo de démonstration. Aucune fabrication physique n'est incluse dans ce périmètre.

## 2. Référence industrielle et limites de comparaison

Le Parking Robot de Hyundai WIA constitue la référence fonctionnelle principale. Les informations publiques consultées décrivent notamment :
- une paire de robots qui se positionnent sous le véhicule ;
- la reconnaissance de la position et du centre des roues ;
- des bras qui se déploient pour soulever le véhicule par ses roues ;
- la synchronisation en temps réel des deux robots ;
- le déplacement omnidirectionnel ;
- l'usage de capteurs de perception, notamment des caméras et du LiDAR selon les fonctions décrites.

L'infographie Hyundai Motor Group publiée le 20 octobre 2026 annonce, pour la version présentée, une charge véhicule maximale de 3,4 tonnes, une vitesse maximale de déplacement de 1,2 m/s et une précision d'accostage de ±10 mm. La page produit Hyundai WIA mentionne également le levage par pneus, une zone de reconnaissance véhicule de 5 600 × 2 500 mm et un temps de chargement de 20 secondes ou moins.

Ces valeurs sont des **données de référence industrielle**. Elles ne sont ni des spécifications de notre prototype ni des performances validées par notre simulation.

Sources :
- Hyundai Motor Group, « Parking Robot for Smarter Space Utilization and a Safer Parking Experience », 20 octobre 2026 : https://www.hyundaimotorgroup.com/en/infographics/parking-robot-smarter-space-utilization-safer-parking-experience
- Hyundai WIA, « Parking Robots » : https://en.hyundai-wia.com/business/smart_factory04.asp
- Hyundai WIA, présentation du fonctionnement en paire : https://en.hyundai-wia.com/investment/news_view.asp?flag=NEWS&gubun=EN&keyCate=&keyField=&keyIdx=6346&keyWord=&page=2

## 3. Objectifs fonctionnels

Le système devra permettre de :
1. recevoir une mission de déplacement d'un véhicule ;
2. localiser le véhicule et estimer la position de ses roues ;
3. amener les deux plateformes à proximité du véhicule ;
4. aligner chaque plateforme avec la zone de prise en charge qui lui est attribuée ;
5. s'insérer sous le véhicule sans collision ;
6. positionner les mécanismes de levage au niveau des roues ;
7. vérifier les conditions préalables au levage ;
8. soulever le véhicule de manière coordonnée et contrôlée ;
9. déplacer le véhicule vers une destination définie ;
10. déposer le véhicule de manière contrôlée ;
11. libérer les roues et retirer les plateformes ;
12. terminer la mission et rendre compte de son état.

## 4. Architecture fonctionnelle de référence

### 4.1 Deux plateformes mobiles coordonnées

Pour notre première architecture de travail, nous retenons deux unités :
- **Robot A — plateforme avant :** prend en charge la paire de roues de l'essieu avant.
- **Robot B — plateforme arrière :** prend en charge la paire de roues de l'essieu arrière.

Cette répartition avant/arrière est une hypothèse d'architecture cohérente avec les descriptions publiques du système Hyundai. Elle devra être confirmée par l'étude des vues, des dimensions et des mécanismes avant de figer la géométrie CAO.

Chaque plateforme sera étudiée comme un sous-système comprenant :
- un châssis bas ;
- un système de locomotion ;
- un mécanisme de prise en charge des roues ;
- un mécanisme de levage ;
- des capteurs de position et d'état ;
- une électronique et une commande embarquées ;
- une interface de communication avec le système de coordination.

La forme exacte des bras, des surfaces de contact avec les pneus et du mécanisme de levage reste à concevoir. Nous ne supposons pas encore qu'il s'agit de pinces, de rouleaux, de fourches ou d'un système à ciseaux.

### 4.2 Supervision et coordination

Un contrôleur de mission coordonne les deux plateformes. Il leur transmet les consignes communes et vérifie que les étapes critiques sont autorisées.

Les deux robots doivent partager au minimum :
- l'identifiant de la mission ;
- leur état opérationnel ;
- leur pose estimée ;
- leur vitesse et leur commande de mouvement ;
- l'état du mécanisme de levage ;
- les confirmations de prise en charge ;
- les alertes, défauts et demandes d'arrêt.

Le contrôleur doit empêcher qu'un robot commence seul une étape critique si l'autre robot n'est pas prêt.

### 4.3 Environnement

L'environnement de simulation de base comprendra :
- une zone plane représentant le sol du parking ;
- un véhicule immobile au début de la mission ;
- une position initiale et une destination ;
- des limites de circulation ;
- des obstacles fixes et, dans les scénarios avancés, des obstacles mobiles.

La première version se limitera à un véhicule et à une paire de robots. La gestion d'un parking complet avec plusieurs dizaines de robots est hors périmètre initial.

## 5. Cycle opérationnel nominal

Le cycle suivant décrit le comportement attendu, sans présumer encore de la géométrie finale des mécanismes.

| Étape | État | Comportement attendu | Condition de sortie |
|---|---|---|---|
| 1 | Mission reçue | Le système reçoit la destination du véhicule. | Mission valide et destination définie. |
| 2 | Reconnaissance | Le système estime la pose du véhicule et la position de ses roues. | Données de localisation jugées suffisantes. |
| 3 | Planification | Il calcule les trajectoires d'approche des deux robots. | Trajectoires sans collision connue. |
| 4 | Approche | Les plateformes rejoignent leurs zones d'insertion. | Les deux robots sont en position d'approche. |
| 5 | Alignement | Chaque robot ajuste sa pose par rapport aux roues concernées. | Erreur d'alignement sous le seuil défini. |
| 6 | Insertion | Les plateformes entrent sous le véhicule. | Insertion terminée sans collision. |
| 7 | Prise en charge | Les mécanismes se positionnent au contact des pneus. | Contact et position vérifiés sur les deux plateformes. |
| 8 | Levage | Les deux plateformes soulèvent le véhicule de façon coordonnée. | Hauteur de transport atteinte et état stable vérifié. |
| 9 | Transport | Les robots déplacent ensemble le véhicule vers la destination. | Destination atteinte, sans perte de synchronisation. |
| 10 | Dépose | Les robots abaissent progressivement le véhicule. | Les roues reposent sur le sol et la charge est libérée. |
| 11 | Retrait | Les mécanismes se rétractent et les plateformes sortent. | Les deux plateformes sont dégagées du véhicule. |
| 12 | Fin de mission | Le système confirme la fin de l'opération. | État final enregistré. |

## 6. Exigences fonctionnelles

Les exigences ci-dessous seront suivies par identifiant afin de pouvoir les relier aux modèles, aux modules logiciels et aux tests.

| ID | Exigence | Priorité |
|---|---|---|
| FR-001 | Le système doit gérer une mission avec deux plateformes coordonnées. | Obligatoire |
| FR-002 | Le système doit représenter un véhicule et ses quatre roues dans la simulation. | Obligatoire |
| FR-003 | Il doit estimer la position du véhicule et des roues à partir de données de perception simulées. | Obligatoire |
| FR-004 | Chaque plateforme doit pouvoir rejoindre une pose cible et s'aligner sur sa zone de prise en charge. | Obligatoire |
| FR-005 | Les plateformes doivent pouvoir s'insérer sous le véhicule dans l'espace libre disponible. | Obligatoire |
| FR-006 | Le mécanisme de chaque plateforme doit se déployer et atteindre une configuration de prise en charge des pneus. | Obligatoire |
| FR-007 | Le levage doit être coordonné entre les deux plateformes. | Obligatoire |
| FR-008 | Le véhicule doit rester stable et solidaire du système pendant le transport simulé. | Obligatoire |
| FR-009 | Le système doit déplacer le véhicule vers une destination et permettre les mouvements latéraux. | Obligatoire |
| FR-010 | Le système doit déposer le véhicule et libérer les roues avant de retirer les robots. | Obligatoire |
| FR-011 | Le contrôleur doit détecter une perte de communication ou une incohérence d'état entre les robots. | Obligatoire |
| FR-012 | Le système doit interrompre la séquence nominale lorsqu'une condition de sécurité n'est plus satisfaite. | Obligatoire |
| FR-013 | Les états, commandes, erreurs et événements importants doivent être enregistrables pour analyse. | Obligatoire |
| FR-014 | Les paramètres du véhicule, des robots et de la mission doivent être configurables. | Souhaitable |
| FR-015 | Une scène 3D doit permettre de visualiser l'ensemble du cycle de mission. | Obligatoire |

## 7. Exigences non fonctionnelles

- **Sécurité simulée :** le système doit détecter les situations dangereuses représentables dans la simulation et passer à un état sûr.
- **Synchronisation :** les commandes de levage et de déplacement des deux plateformes doivent être coordonnées.
- **Modularité :** perception, navigation, levage, coordination et supervision doivent rester séparables.
- **Traçabilité :** les hypothèses, paramètres, résultats de tests et décisions de conception doivent être documentés.
- **Reproductibilité :** un scénario de simulation doit pouvoir être relancé avec les mêmes paramètres.
- **Lisibilité :** les modèles 3D et la vidéo doivent rendre compréhensibles les étapes du fonctionnement.
- **Honnêteté technique :** toute performance non mesurée ou non démontrée doit être indiquée comme hypothèse ou objectif.

## 8. Conditions de validation du prototype numérique

Le prototype numérique sera considéré comme fonctionnel lorsque les scénarios suivants auront été exécutés et documentés :

1. **Approche :** les deux robots rejoignent les zones prévues sans collision.
2. **Alignement :** les zones de prise en charge coïncident avec les roues ciblées dans les tolérances définies lors de la conception.
3. **Insertion :** les deux plateformes passent sous le véhicule sans intersection géométrique avec le châssis ou le sol.
4. **Prise en charge :** les mécanismes atteignent les pneus et leur position est confirmée.
5. **Levage :** le véhicule s'élève de façon coordonnée ; les écarts de hauteur et l'inclinaison sont mesurés.
6. **Transport :** le véhicule reste porté pendant le déplacement, y compris lors d'un mouvement latéral.
7. **Dépose :** le véhicule revient au sol sans mouvement brusque ni perte de contrôle simulée.
8. **Défaut :** une perte de communication ou une anomalie de levage empêche la poursuite normale de la mission.
9. **Démonstration :** une animation complète présente les étapes de manière compréhensible.

Les seuils numériques de stabilité, de précision, de vitesse, d'accélération et de levage seront définis après le choix du véhicule de référence et l'étude mécanique. Aucun seuil ne doit être inventé pour donner artificiellement l'impression que la conception est validée.

## 9. Hypothèses et décisions encore ouvertes

Les points suivants nécessitent une étude avant la modélisation mécanique détaillée :

- véhicule de référence, dimensions, masse et répartition de masse ;
- hauteur libre sous caisse et géométrie du soubassement ;
- dimensions hors tout de chaque plateforme ;
- position exacte des robots par rapport aux essieux ;
- forme des bras et interface de contact avec les pneus ;
- principe de levage : à sélectionner après comparaison des solutions ;
- technologie de locomotion omnidirectionnelle ;
- motorisation et transmission à représenter ;
- capteurs nécessaires à la localisation et à la sécurité ;
- stratégie de synchronisation et comportement en cas de défaut ;
- logiciel de simulation et format des modèles 3D.

Ces choix feront l'objet de décisions techniques séparées. Ils ne sont pas figés par le présent cahier des charges.

## 10. Hors périmètre de la première version

- Construction d'un robot physique.
- Levage ou transport d'un véhicule réel.
- Certification de sécurité ou validation réglementaire.
- Déploiement dans un parking réel.
- Gestion industrielle multi-véhicules et multi-robots.
- Garantie de compatibilité avec tous les types de véhicules.

## 11. Prochain jalon

Réaliser l'étude d'architecture mécanique :
1. choisir un véhicule générique de référence et relever ses dimensions ;
2. étudier les zones de passage sous caisse ;
3. définir l'implantation des deux plateformes ;
4. comparer plusieurs principes de prise en charge des pneus ;
5. comparer plusieurs mécanismes de levage ;
6. établir les premiers paramètres géométriques qui pourront être modélisés en CAO.

**État du document :** base fonctionnelle initiale. La conception mécanique détaillée et les seuils quantitatifs restent à établir.

## Note d'architecture confirmée par la documentation Hyundai

La répartition provisoire des deux robots avant/arrière est cohérente avec une description technique officielle de Hyundai Robotics : un robot est positionné au niveau de l'essieu avant et l'autre au niveau de l'essieu arrière. Les deux plateformes sont synchronisées et se déplacent comme une seule unité.

Cette disposition est retenue pour la suite de l'étude, sous réserve de vérifier les vues du système et de documenter les éventuelles évolutions de génération.

Source : https://robotics.hyundai.com/en/story/log/view.do?ourActivities=ACR&seq=172

## Distinction des interfaces de support

Les points de levage du châssis indiqués dans le manuel du véhicule (plaques soudées avec deux encoches) sont des zones destinées au cric ou au pont élévateur. Ils ne doivent pas être confondus avec les surfaces de contact du robot, qui prend en charge les roues. Cette distinction est documentée dans `docs/mechanical/underbody-clearance-study.md`.
