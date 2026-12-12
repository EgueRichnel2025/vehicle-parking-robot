<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Référence technique — mécanisme du Parking Robot Hyundai WIA

- **Date :** 9 décembre 2026
- **Version :** 0.1
- **Statut :** recherche documentaire et analyse de référence
- **Objet :** comprendre l'architecture mécanique publiée du robot Hyundai WIA avant de définir notre propre solution.

## 1. Architecture globale du système Hyundai WIA

Hyundai WIA présente son Parking Robot comme un système fonctionnant en paire :
- deux robots sont synchronisés en temps réel ;
- chaque robot se positionne sous le véhicule ;
- ils reconnaissent la position des roues ;
- des bras se déploient pour soulever le véhicule par ses roues ;
- les robots se déplacent de manière omnidirectionnelle.

Une description officielle antérieure précise l'implantation : un robot est placé au niveau de l'essieu avant et l'autre au niveau de l'essieu arrière. Ils se déplacent ensemble comme une seule unité coordonnée.

### Repères publiés

La présentation Hyundai Motor Group du 20 octobre 2026 indique pour la version présentée :
- vitesse maximale : 1,2 m/s ;
- masse maximale du véhicule : 3,4 tonnes ;
- précision d'accostage : ±10 mm ;
- reconnaissance du centre des roues ;
- synchronisation temps réel des deux robots.

Hyundai WIA a également communiqué une hauteur de robot de 110 mm. Ces nombres restent des repères industriels ; ils ne sont pas les performances de notre conception.

Sources :
- Hyundai Motor Group, 20 octobre 2026 : https://www.hyundaimotorgroup.com/en/infographics/parking-robot-smarter-space-utilization-safer-parking-experience
- Hyundai WIA, fonctionnement par paire : https://en.hyundai-wia.com/investment/news_view.asp?flag=NEWS&gubun=EN&keyCate=&keyField=&keyIdx=6346&keyWord=&page=2
- Hyundai Robotics, description du robot entre les roues avant et arrière : https://robotics.hyundai.com/en/story/log/view.do?ourActivities=ACR&seq=172

## 2. Brevet Hyundai WIA — WO2026089261A1

Un brevet international publié le 30 avril 2026 sous le numéro WO2026089261A1, au nom de Hyundai WIA, décrit un mécanisme de levage de roue pour robot de parking.

Le brevet doit être lu comme une divulgation technique d'au moins un mode de réalisation. Il ne prouve pas que le produit commercial déployé utilise exactement ce mécanisme dans tous ses détails.

Lien :
- https://patents.google.com/patent/WO2026089261A1/en

### 2.1 Base et bras rétractables

Le brevet décrit :
- une base basse en contact avec le sol ;
- une paire de bras de levage montés sur la base ;
- des bras qui peuvent être logés dans la base lorsqu'ils sont repliés ;
- des bras qui pivotent vers l'extérieur lorsqu'ils sont déployés.

Cette disposition vise à garder un profil compact durant l'insertion sous le véhicule.

### 2.2 Déploiement par tringles coulissantes

Chaque bras est relié à un lien mécanique. Les extrémités de ces liens coulissent sur la base et entraînent le déploiement ou le rangement des bras.

Le texte décrit notamment :
- un système de transmission de puissance ;
- des liens d'actionnement ;
- un guidage linéaire ;
- un entraînement par vis à double écrou comme exemple de solution ;
- un moteur et un réducteur.

L'idée mécanique est de synchroniser le mouvement de deux bras par une transmission commune plutôt que de commander chaque bras indépendamment.

### 2.3 Rouleaux et butées articulées

Le brevet décrit sur les bras :
- plusieurs rouleaux qui participent au déplacement de la roue vers la zone de support ;
- des butées articulées situées entre certains rouleaux ;
- une butée qui se redresse lorsque la roue appuie sur son extrémité ;
- une fonction de retenue de la roue une fois celle-ci soulevée.

Le texte indique que les rouleaux font glisser et monter la roue sur le bras, tandis que la butée articulée se redresse sous l'action du poids de la roue pour la maintenir.

### 2.4 Capteur de position des bras

Le brevet évoque un capteur de proximité permettant de connaître l'état rangé ou déployé des bras.

Pour notre architecture logicielle, cela suggère que l'état du mécanisme ne doit pas être déduit uniquement de la commande envoyée au moteur : une confirmation de position doit être disponible.

### 2.5 Composants référencés dans le document

| Élément | Rôle décrit |
|---|---|
| Base | Structure basse du robot |
| Bras de levage | Prise en charge de la roue |
| Charnière / axe | Rotation des bras |
| Liens d'actionnement | Transmission du mouvement de déploiement |
| Vis à double écrou | Exemple de transmission linéaire |
| Guide linéaire | Guidage des écrous/liens |
| Rouleaux | Accompagnement de la roue vers la position de levage |
| Butées articulées | Retenue de la roue |
| Moteur et réducteur | Actionnement du mécanisme |
| Capteur de proximité | Détection de l'état replié/déployé |

## 3. Ce que nous retenons pour notre projet

Les fonctions qui doivent être étudiées sont :
1. un encombrement réduit lorsque les bras sont repliés ;
2. une insertion de la base sous le véhicule ;
3. un déploiement contrôlé des éléments de prise en charge ;
4. une montée de la roue sur une surface ou un support de levage ;
5. une retenue contre le déplacement latéral ou le glissement ;
6. une confirmation indépendante de l'état du mécanisme ;
7. une rétraction complète avant le retrait du robot.

Nous allons comparer ce concept à d'autres solutions avant de l'adopter ou de l'adapter. Le but n'est pas de reproduire une animation sans compréhension de la cinématique.

## 4. Questions mécaniques qui restent ouvertes

- Quelle surface du pneu ou de la roue est en contact avec les rouleaux ?
- Quelle géométrie de bras permet de s'adapter à plusieurs diamètres de pneus ?
- Comment limiter les efforts localisés sur le pneu ?
- Quelle course est nécessaire pour créer le dégagement voulu ?
- Comment empêcher une roue de ressortir du support pendant une accélération ?
- Quel verrouillage mécanique reste actif en cas de perte d'alimentation ?
- Comment les efforts sont-ils transmis de chaque bras à la base ?
- Comment le mécanisme est-il protégé contre poussière, eau et débris ?
- Comment les deux plateformes se partagent-elles exactement la charge ?

## 5. Notre démarche de conception

Nous allons utiliser le brevet comme référence documentaire, puis établir une comparaison de concepts :
- bras articulés repliables ;
- supports à rouleaux avec butées ;
- fourches ou berceaux de roue ;
- mécanismes alternatifs compatibles avec la faible hauteur.

La solution retenue devra être justifiée par l'encombrement, la cinématique, le maintien de la roue, la simplicité de commande et la possibilité de simulation.

**Aucune dimension ni capacité de charge du brevet n'est reprise comme performance de notre projet.**
