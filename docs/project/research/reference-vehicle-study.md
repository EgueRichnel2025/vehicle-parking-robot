<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Étude préliminaire — véhicule de référence

- **Date :** 9 décembre 2026
- **Version :** 0.1
- **Statut :** comparaison de candidats — choix final non verrouillé
- **Objectif :** identifier un véhicule dont les caractéristiques géométriques sont suffisamment documentées pour commencer l'étude du robot.

## 1. Pourquoi choisir un véhicule précis ?

Nous ne concevons pas encore un robot universel. Pour établir une première géométrie cohérente, il faut travailler autour d'un véhicule défini, avec une année-modèle et une finition précises.

Les paramètres prioritaires sont :
- longueur, largeur et hauteur hors tout ;
- empattement ;
- voies avant et arrière ;
- masse à vide et, si disponible, répartition de masse ;
- dimensions des pneus et des jantes ;
- garde au sol selon les conditions de mesure ;
- géométrie réelle du dessous de caisse, points bas et obstacles.

Les dimensions extérieures et la garde au sol ne suffisent pas à elles seules à déterminer la hauteur maximale du robot. La garde au sol est une mesure locale et dépend du chargement ; elle ne décrit pas tout le volume libre sous le véhicule.

## 2. Candidats identifiés

Les valeurs ci-dessous proviennent de fiches constructeur ou de pages de spécifications associées au constructeur. Les unités impériales ont été converties en millimètres ou kilogrammes lorsque nécessaire. Les différences de marché et de finition doivent être conservées.

### Candidat A — Hyundai Elantra SE, année-modèle 2025 (spécification États-Unis)

| Paramètre | Valeur publiée ou calculée | Remarque |
|---|---:|---|
| Longueur | 4 676 mm | 184,1 in, conversion |
| Largeur | 1 826 mm | 71,9 in, conversion |
| Hauteur | 1 415 mm | 55,7 in, conversion |
| Empattement | 2 720 mm | 107,1 in, conversion |
| Garde au sol minimale publiée | 140 mm | 5,5 in, conversion ; conditions de mesure à confirmer |
| Voie avant / arrière | 1 593 / 1 603 mm | Valeurs associées à la monte 15 pouces |
| Pneus | 195/65 R15 | Montage indiqué pour la version de base |
| Masse à vide | 1 236–1 301 kg | Plage publiée pour la gamme 2025 ; masse exacte de la finition SE à confirmer |

**Intérêt :** la marque correspond à celle du système industriel qui inspire le projet, et Hyundai publie une fiche technique avec dimensions, voies, pneus et garde au sol.

**Limite :** la page consultée donne une plage de masse pour la gamme plutôt qu'une masse exacte clairement isolée pour la finition SE. La géométrie du soubassement n'est pas entièrement fournie par ces données.

Sources constructeur :
- Hyundai USA, Elantra 2025 — spécifications et dimensions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra
- Hyundai USA, Elantra SE 2025 — équipements et monte pneumatique : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se
- Hyundai USA, comparaison des finitions — dimensions, voies et masses : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/compare-specs

### Candidat B — Toyota Corolla LE, année-modèle 2025

| Paramètre | Valeur publiée ou calculée | Remarque |
|---|---:|---|
| Longueur | 4 630 mm | 182,3 in, conversion |
| Largeur | 1 781 mm | 70,1 in, conversion |
| Hauteur | 1 435 mm | 56,5 in, conversion |
| Empattement | 2 700 mm | 106,3 in, conversion |
| Voie avant / arrière | 1 532 / 1 549 mm | 60,3 / 61,0 in, conversion |
| Garde au sol | 130 mm (fiche Toyota Canada) | Une brochure nord-américaine affiche une autre valeur en pouces ; ne pas mélanger les marchés |
| Pneus LE | 205/55 R16 | Vérification complémentaire de la monte de la finition |
| Masse à vide | Environ 1 340 kg | Conversion de 2 955 lb publiée dans la brochure américaine ; marché exact à préciser |

**Intérêt :** modèle très répandu, dimensions globales et géométrie des essieux documentées. La garde au sol annoncée par Toyota Canada constitue un point de comparaison utile pour l'encombrement vertical.

**Limite :** il faut rester strict sur la spécification de marché retenue : les brochures américaine et canadienne ne doivent pas être fusionnées sans vérification.

Sources :
- Toyota USA, brochure Corolla 2025 : https://www.toyota.com/content/dam/toyota/brochures/pdf/2025/corolla_ebrochure.pdf
- Toyota Canada, fiche de spécifications Corolla 2025 : https://www.toyota.ca/content/toyota/en/build-price.generate.summaries.series-COR.year-2025.province-undefined.pdf
- Toyota Canada, fiche descriptive en français : https://www.toyota.ca/content/toyota/fr/build-price.generate.summaries.series-COR.year-2025.province-ON.pdf
- Goodyear, taille de pneu Corolla LE 2025 : https://www.goodyear.com/en-us/vehicles/Toyota/Corolla/2025/LE

### Candidat C — Honda Civic Sedan LX, année-modèle 2025 (spécification Canada)

| Paramètre | Valeur publiée | Remarque |
|---|---:|---|
| Longueur | 4 694 mm | Fiche Honda |
| Largeur | 1 802 mm | Fiche Honda |
| Hauteur | 1 415 mm | Fiche Honda |
| Empattement | 2 735 mm | Fiche Honda |
| Voie avant / arrière | 1 546 / 1 575 mm | Finition LX |
| Masse à vide | 1 310 kg | Finition LX |
| Garde au sol | 134 mm à vide / 108,64 mm au poids maximal autorisé | Les deux conditions doivent rester distinctes |
| Pneus | 215/55 R16 | Finition LX, à confirmer sur l'étiquette de la version exacte |

**Intérêt :** la fiche canadienne est particulièrement complète et précise les conditions de mesure de la garde au sol ainsi que la masse à vide par finition.

**Limite :** la spécification est canadienne. La monte et les caractéristiques peuvent différer sur d'autres marchés.

Sources :
- Honda Canada, Civic Sedan 2025 — spécifications officielles en français : https://www.honda.ca/-/media/Brands/Honda/Models/CIVIC-SEDAN/2025/PDF/2025-Honda-Civic-Sedan-Specifications---FR_v6.pdf
- Honda Canada, page de spécifications : https://hondanews.ca/fr-CA/hci-automobiles/releases/release-2cfa72bd4b4cd3f113d33f001f06c284-2025-civic-sedan-specifications

## 3. Comparaison pour notre projet

| Critère | Elantra SE 2025 | Corolla LE 2025 | Civic LX 2025 |
|---|---|---|---|
| Données géométriques disponibles | Bonnes | Bonnes | Très bonnes |
| Masse à vide par finition | À préciser | À préciser selon marché | Publiée |
| Garde au sol documentée | Oui, condition à préciser | Oui, marché à fixer | Oui, avec deux conditions |
| Données de pneus | Oui | Oui | Oui |
| Cohérence avec la marque de référence Hyundai | Forte | Neutre | Neutre |
| Limite principale | Masse exacte et soubassement | Éviter le mélange des marchés | Variante canadienne |

## 4. Orientation proposée

**Proposition de travail : Hyundai Elantra SE 2025, spécification États-Unis.**

Cette proposition est motivée par la cohérence avec la référence Hyundai WIA et par la disponibilité d'informations constructeur utiles à la première géométrie. Elle reste provisoire.

Avant de figer ce choix, il faut :
1. confirmer que nous utilisons bien l'Elantra SE 2025 et non une autre finition ;
2. confirmer la masse à vide exacte correspondant à cette configuration ;
3. chercher des vues fiables du soubassement et des points de levage ;
4. vérifier si les informations de garde au sol et de pneus correspondent toutes à cette même version ;
5. conserver une trace des informations introuvables.

Si ces vérifications ne donnent pas suffisamment de données, la Civic LX 2025 constitue une alternative mieux documentée sur la garde au sol et la masse par finition. La Corolla LE reste également un candidat valable.

## 5. Ce qu'il nous faut encore trouver pour passer à l'étude du dessous de caisse

La fiche technique publique n'est qu'un début. Il faut compléter :
- une vue de dessous ou un dessin de soubassement fiable ;
- l'emplacement des roues, suspensions et éléments bas ;
- les points de levage prévus par le constructeur ;
- les dégagements réels autour des roues ;
- si possible, un modèle 3D ou des vues orthogonales du véhicule.

Les photos commerciales de profil servent à reconnaître la carrosserie, mais ne permettent pas de déduire les volumes libres sous le véhicule.

## 6. État de la phase

- [x] Identifier des candidats.
- [x] Relever les premières dimensions publiques.
- [x] Comparer la disponibilité des données.
- [ ] Confirmer une année, une finition et un marché uniques.
- [ ] Compléter les données de masse et de soubassement.
- [ ] Valider le véhicule de référence.
- [ ] Créer le tableau de paramètres final utilisé par la CAO.

**Décision :** le véhicule de référence n'est pas encore officiellement verrouillé.
