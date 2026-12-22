<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Enveloppe géométrique préliminaire — Hyundai Elantra 2025

- **Version :** 0.1
- **Date :** 9 décembre 2026
- **Statut :** schémas d'étude ; aucune géométrie robot ou soubassement validée
- **Véhicule de travail :** Hyundai Elantra 2025, motorisation essence 2.0 L, finition SE candidate (marché États-Unis à confirmer)

## 1. Objet

Ce document regroupe trois vues destinées à préparer l'étude d'insertion des plateformes :
1. cartographie schématique du soubassement ;
2. profil latéral et lecture du dégagement ;
3. implantation conceptuelle des deux robots au niveau des essieux.

Les fichiers SVG sont éditables et peuvent être ouverts dans un navigateur, Inkscape ou un logiciel de dessin vectoriel. Leur code de génération est conservé dans le dépôt.

**Attention :** ces vues sont des schémas de travail, et non des plans constructeur. Les contours de carrosserie, la forme des protections et l'emplacement des organes sous caisse sont indicatifs. Les cotes explicitement mentionnées sont des données publiées, mais elles ne suffisent pas à reconstruire la géométrie tridimensionnelle du véhicule.

## 2. Vue de dessous — éléments à éviter

![Vue de dessous — cartographie schématique](../../assets/diagrams/preliminary/01-underbody-schematic.svg)

La vue distingue :
- le cache inférieur avant ;
- la zone du groupe motopropulseur ;
- le tunnel central ;
- les zones possibles de ligne d'échappement et de protections ;
- les points de support destinés au cric, présentés uniquement comme repères d'entretien.

La documentation de service CN7 identifie un « Engine Room Under Cover » démontable à l'avant. Le catalogue de pièces de la version Elantra SE 2.0 L référence des ensembles de plancher, des protections inférieures et des pièces de ligne d'échappement.

Les positions exactes, hauteurs et emprises latérales de ces éléments ne sont pas cotées dans les sources publiques consultées. Les zones hachurées du schéma indiquent donc des zones à relever, pas un volume matériel déjà reconstruit.

### Conséquence pour le robot

La base mobile et ses bras repliés doivent être étudiés par rapport aux obstacles du soubassement. Aucun composant du véhicule ne doit être utilisé comme surface de poussée ou point de contact sans justification spécifique.

Les points de cric ne doivent pas être confondus avec les pneus : le robot visé soulève le véhicule par les roues, pas en s'appuyant sur les points de cric du châssis.

## 3. Vue latérale — hauteur disponible

![Profil latéral — lecture du dégagement](../../assets/diagrams/preliminary/02-side-clearance-schematic.svg)

La page de spécifications Hyundai USA indique une garde au sol minimale de 5,5 pouces, soit environ 139,7 mm. Le schéma arrondit cette valeur à 140 mm.

Cette donnée signifie qu'un point bas du véhicule se trouve à cette hauteur minimale dans la condition de mesure constructeur. Elle ne décrit pas une galerie libre de 140 mm sur toute la longueur ou toute la largeur de la voiture.

Le point de mesure exact et les conditions de chargement associées ne sont pas précisés dans le tableau de spécifications consulté. La garde au sol devra donc être complétée par une inspection du véhicule et une cartographie des points bas.

### Aucune hauteur de robot n'est définie

Le schéma ne représente volontairement pas de plateforme robot sous le véhicule. La hauteur et le profil de la base ne seront définis qu'après la mesure des dégagements locaux, l'identification des obstacles et l'étude de la cinématique d'insertion.

La valeur de 110 mm parfois publiée pour un robot Hyundai WIA est un repère externe de comparaison, pas une dimension choisie pour notre conception.

### Réconciliation des dimensions pour la finition SE

La page Hyundai USA dédiée à l'Elantra SE 2025 donne 184,1 pouces, soit environ 4 676 mm. C'est la source la plus spécifique à notre véhicule de travail. Le manuel propriétaire général 2025 donne 4 710 mm, mais précise qu'il s'applique à plusieurs modèles et équipements. Nous conservons cette valeur générale comme remarque documentaire et retenons provisoirement **4 676 mm pour l'Elantra SE américaine**.

Pour la largeur, Hyundai USA indique 71,9 pouces (environ 1 826 mm), tandis que le manuel général donne 1 825 mm. Pour les voies avec roues de 15 pouces, Hyundai USA indique 62,7 / 63,1 pouces, soit environ 1 593 / 1 603 mm ; le manuel donne 1 593 / 1 604 mm. Les petites différences sont conservées comme différences d'arrondi entre tableaux.

L'empattement est cohérent à 2 720 mm dans les deux sources.

## 4. Vue supérieure — implantation de principe des robots

![Implantation conceptuelle des deux robots](../../assets/diagrams/preliminary/03-two-robot-layout-schematic.svg)

La description publiée par Hyundai Robotics indique que deux robots de levage par pneus sont utilisés : un positionné au niveau de l'essieu avant, et un au niveau de l'essieu arrière. Ils sont synchronisés pour déplacer le véhicule comme une seule unité.

La vue représente donc :
- Robot A au centre de la zone de l'essieu avant ;
- Robot B au centre de la zone de l'essieu arrière ;
- une paire de bras s'étendant vers les roues gauche et droite ;
- une base centrale dont l'encombrement reste à concevoir.

Le brevet Hyundai WIA WO2026089261A1 décrit un mode de réalisation dans lequel une paire de bras de levage se replie dans la base et se déploie vers l'extérieur. Des rouleaux et des butées articulées participent à l'accompagnement et à la retenue de la roue.

La vue est une interprétation de travail reliant la description du système à l'architecture du brevet. Elle ne prouve pas que le produit commercial utilise exactement cette géométrie ni que nos bras auront cette forme.

## 5. Données constructeur retenues pour le repérage

Pour la version de pneu 195/65 R15, le manuel propriétaire indique notamment :

| Paramètre | Valeur | Statut |
|---|---:|---|
| Empattement | 2 720 mm | Publié |
| Voie avant | 1 593 mm | Publié pour 195/65 R15 |
| Voie arrière | ≈1 603 mm | Conversion de 63,1 in pour la monte 15 pouces ; le manuel général donne 1 604 mm |
| Largeur hors tout | ≈1 826 mm | 71,9 in sur la page Hyundai USA dédiée à la gamme SE ; manuel général : 1 825 mm |
| Hauteur hors tout | 1 415 mm | Manuel propriétaire |
| Longueur hors tout | ≈4 676 mm | 184,1 in sur la page Hyundai USA dédiée à l'Elantra SE ; manuel général : 4 710 mm |
| Garde au sol minimale | 5,5 in ≈ 139,7 mm | Page Hyundai USA ; localisation du point minimal non donnée |
| Pneu | 195/65 R15 | Dimension listée dans le manuel propriétaire |

La page Hyundai USA dédiée à l'Elantra SE 2025 affiche 184,1 pouces de longueur, 71,9 pouces de largeur, 55,7 pouces de hauteur et 107,1 pouces d'empattement. Les valeurs converties sont environ 4 676 × 1 826 × 1 415 mm et 2 720 mm d'empattement. La garde au sol minimale publiée est 5,5 pouces, soit environ 140 mm.

Pour la monte 15 pouces, Hyundai USA indique des voies de 62,7 / 63,1 pouces, soit environ 1 593 / 1 603 mm. Le manuel général donne 1 593 / 1 604 mm. La petite différence de voie arrière est conservée comme différence d'arrondi entre tableaux.

### Géométrie nominale du pneu

Pour 195/65 R15 :
- jante nominale : 15 × 25,4 = 381 mm ;
- hauteur nominale d'un flanc : 195 × 0,65 = 126,75 mm ;
- diamètre extérieur théorique : 381 + 2 × 126,75 = 634,5 mm.

Ce diamètre est une déduction géométrique de la dimension normalisée du pneu, pas une mesure du pneu réel monté. La déformation sous charge, la pression, l'usure et les tolérances ne sont pas intégrées.

## 6. Sources

### Données véhicule
- Hyundai USA — Elantra SE 2025, dimensions de la finition : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se
- Hyundai USA — Elantra 2025, comparaison des finitions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/compare-specs
- Hyundai USA — comparaison des finitions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/compare-specs
- Manuel propriétaire Hyundai Elantra 2025 — dimensions, chapitre 10, page imprimée 10-2 ; pneus et roues, page imprimée 10-6 : https://cdn.dealereprocess.org/cdn/servicemanuals/hyundai/2025-elantra.pdf

### Soubassement et points de support
- Manuel de service CN7 — Lift and Support Points : https://www.helantra7.com/hyundai_elantra_cn7_lift_and_support_points_general_information-3269.html
- Manuel de service CN7 — Engine Room Under Cover : https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html
- Catalogue de pièces Elantra SE 2025 — plancher : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5

### Architecture robotique
- Hyundai Robotics — parking robot, robots au niveau des essieux avant et arrière, coordination par paire : https://robotics.hyundai.com/en/story/log/view.do?ourActivities=ACR&seq=172
- Brevet Hyundai WIA WO2026089261A1 — mécanisme de bras de levage repliables : https://patents.google.com/patent/WO2026089261A1/en

## 7. Limites et prochaines mesures

Avant de commencer la CAO dimensionnée, il faut encore :
1. confirmer la finition et le marché exacts du véhicule de référence ;
2. résoudre la différence de longueur entre les deux sources ;
3. obtenir des vues de dessous d'un véhicule non accidenté correspondant à cette configuration ;
4. relever les hauteurs locales du cache moteur, du tunnel central, de l'échappement, des protections et des éléments latéraux ;
5. mesurer les espaces disponibles autour des quatre roues ;
6. définir les enveloppes interdites et les trajectoires d'insertion ;
7. seulement ensuite, définir les dimensions de la base robot et de ses bras.

**Décision actuelle :** les trois vues sont des supports de discussion et de géométrie préliminaire. Elles ne valident pas encore le passage d'un robot, sa hauteur, ni la possibilité de soulever le véhicule.
