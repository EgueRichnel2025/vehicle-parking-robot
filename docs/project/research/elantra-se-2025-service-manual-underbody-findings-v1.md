<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Hyundai Elantra SE 2025 — résultats complémentaires des manuels de service et sources carrosserie

- **Date :** 1 janvier 2027
- **Véhicule cible :** Elantra SE 2025 US, 2.0L MPI, génération CN7 (VIN/build exact non communiqué)
- **Statut :** `SECONDARY_SERVICE_MANUAL_INDEX_FOUND_OEM_BRМ_STILL_REQUIRED`
- **But :** extraire les informations publiques utiles au repérage du soubassement, des points de support, des éléments structurels et des méthodes de métrologie, sans transformer des illustrations ou instructions de réparation en cotes de conception.

## 1. Résumé des nouveaux résultats

Trois familles de sources complètent le premier audit :

1. **I-CAR — index de réparation structurelle du modèle 2025 :** identifie les familles de longerons et panneaux structurels pour lesquelles des procédures OEM de remplacement partiel existent ou non.
2. **Index secondaire du manuel de service Elantra SE 2025 :** expose des pages consacrées aux points de levage/support, à la mesure des dimensions de carrosserie, au cache inférieur moteur, aux bras inférieurs, à l'échappement et à d'autres opérations nécessitant l'accès sous caisse.
3. **Hyundai/NHTSA — bulletin de service officiel :** montre l'interaction opérationnelle entre réservoir et échappement arrière lors de la dépose du réservoir.

Ces éléments améliorent notre carte des zones à examiner et la liste des documents à récupérer. **Ils ne donnent toujours pas un nuage de points XYZ complet, un plan coté du soubassement SE, une épaisseur de tôle utilisable, une nuance matière locale ou une capacité de charge de nos interfaces.**

## 2. I-CAR — matrice structurelle 2025 Hyundai Elantra

Source : https://rts.i-car.com/prm-10010.html

La page I-CAR spécifique à la Hyundai Elantra 2025 présente les disponibilités de procédures de réparation partielle OEM :

| Zone structurelle I-CAR | Sectionnement | Remplacement partiel à la jonction usine |
|---|---|---|
| Front lower rail | Aucune procédure OEM | Un emplacement OEM |
| Front upper rail | Aucune procédure OEM | Procédure(s) OEM disponible(s) |
| Outer uniside | Procédure(s) OEM disponible(s) | Mention d'un ourlet roulé de panneau de quartier extérieur |
| Uniside reinforcement | Procédure(s) OEM disponible(s) | — |
| Inner uniside | Aucune procédure OEM | — |
| Rear rail | Aucune procédure OEM | Un emplacement OEM |
| Trunk floor | Aucune procédure OEM | Plusieurs emplacements OEM |
| Rear body panel | Aucune procédure OEM | — |

### Interprétation autorisée

- Cette matrice confirme que les longerons avant et arrière, le bas de caisse renforcé et le plancher sont des familles structurelles distinctes à retrouver dans le Body Repair Manual (BRM).
- Elle fournit une alerte de procédure : l'absence de procédure de sectionnement ne donne pas une permission de couper, percer, souder ou modifier ces éléments.
- Les emplacements de remplacement partiel à la jonction usine sont des informations de réparation carrosserie, pas des points d'appui pour un robot.

### Limites

I-CAR précise que sa matrice peut ne pas contenir tous les véhicules produits aux États-Unis et qu'il faut consulter l'information technique la plus récente du constructeur. Elle ne fournit pas la géométrie cotée, la nuance d'acier, l'épaisseur de tôle, les propriétés mécaniques ou les coordonnées d'installation des pièces. Ne pas l'utiliser comme donnée de dimensionnement.

## 3. Manuel de service 2025 Elantra SE — index secondaire consulté

Un index web tiers présente des pages identifiées comme provenant du manuel de service 2025 Hyundai Elantra SE. Les extraits sont attribués à Hyundai Motor America, mais l'hébergement n'est pas celui du portail constructeur. Ils sont donc enregistrés comme **miroir secondaire à confirmer dans TechInfo**, pas comme source OEM primaire acceptée.

### 3.1 Points de levage et de support — `Lift and Support Points`

Extrait indexé : https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Hoist%2FJack/General%20Information%20%28Except%20HEV%29/Lift%20%26%20Support%20Points/General%20Information/Lift%20and%20Support%20Points/

L'extrait indique notamment :
- utiliser les points d'appui représentés par la procédure ;
- contrôler la stabilité du véhicule après une première levée de quelques centimètres puis à hauteur complète ;
- lorsqu'on retire des éléments lourds à l'arrière (suspension, réservoir, roue de secours, hayon/coffre), ajouter une masse dans le compartiment à bagages avant de lever le véhicule, car le centre de gravité peut se déplacer et faire basculer le véhicule vers l'avant sur le pont ;
- il donne environ 30 lb / 14 kg comme poids indicatif d'un ensemble roue/pneu dans ce contexte de procédure.

**Utilité pour LOAD-003 :** les propriétés de masse doivent être liées à une configuration précise. Retirer ou ajouter un équipement arrière change l'état de masse et peut déplacer le centre de gravité ; les états « véhicule complet », « véhicule sans roue de secours », « réservoir retiré » ou « accessoires ajoutés » ne sont pas interchangeables.

**Limites :** l'avertissement est une précaution de levage d'atelier, pas une mesure du centre de gravité de l'Elantra, ni une réaction de roue, ni une capacité admissible. Le chiffre d'environ 14 kg est une indication générique de procédure, pas une pesée de notre exemplaire. Les positions de pont/cric ne sont pas des points de prise en charge de nos roues ou de nos plateformes.

### 3.2 Mesure des dimensions de carrosserie — `Measuring Body Dimensions`

Extrait indexé : https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Towing/General%20Information%20%28Except%20HEV%29/General%20Service%20Information/General%20Information/General%20Service%20Information/Measuring%20Body%20Dimensions/

L'extrait décrit :
- l'utilisation habituelle d'une jauge de mesure de carrosserie (`tracking gauge`) ;
- la distinction entre dimensions projetées et distances réellement mesurées ;
- la vérification d'un mètre ruban (absence d'allongement, torsion ou pli) ;
- le principe de prendre une mesure de point au centre du trou de référence.

**Utilité :** cela conforte l'importance des centres de trous et de datums répétables dans les relevés de carrosserie et nous conduit à rechercher le jeu de points de contrôle/dimensions du BRM.

**Limites :** l'extrait consulté ne livre pas la table complète des dimensions sous caisse, les coordonnées ou les tolérances. Il ne remplace pas notre protocole MET-002 ; la source devra être confirmée dans le manuel OEM authentifié.

### 3.3 Cache inférieur, suspension et échappement

Le même index secondaire expose notamment les pages suivantes :

- `Engine Room Under Cover` dans Engine and Transaxle Assembly 2.0L : procédure de dépose/repose du cache inférieur avant ;
- `Front Lower Arm` : la procédure de dépose du bras inférieur avant demande notamment de déposer la roue et le cache inférieur moteur ;
- `Exhaust Manifold and Catalytic Converter` : la procédure repérée traite le protecteur thermique, le cache inférieur et le silencieux avant ;
- les pages du système carburant et du réservoir sont présentes dans l'arborescence.

Ces pages indiquent les zones et l'ordre de démontage nécessaires à la maintenance. Elles ne livrent pas les volumes montés complets ni les coordonnées XYZ ; aucun couple de serrage ou repère de procédure de maintenance ne sera transféré vers un calcul robot sans lien explicite avec le sous-système concerné.

## 4. Bulletin Hyundai officiel 25-FL-003H — réservoir et échappement arrière

Source : https://static.nhtsa.gov/odi/tsbs/2025/MC-11018892-0001.pdf

- Bulletin Hyundai Motor America, groupe Fuel Systems, daté de mai 2025.
- Applicabilité annoncée : Elantra CN7 2021–2025 produites du 12 septembre 2020 au 4 décembre 2024, VIN commençant par `KMH` ; les autres variantes CN7N/CN7A ont leurs propres plages.
- La procédure de remplacement du réservoir demande de déposer deux fixations de la bride du silencieux arrière, de séparer l'échappement du support arrière et de soutenir l'échappement pendant l'abaissement du réservoir.
- Le bulletin donne 36 lb-ft / 49 N·m pour les deux fixations concernées lors de cette procédure.
- Il référence le réservoir 31150-AA500FFF et un joint de ligne arrière spécifique à la variante.

**Conséquence pour le projet :** réservoir, échappement, support arrière et accès de service sont des zones liées. Il faut conserver ces éléments comme obstacles et surfaces à inspecter dans l'analyse de passage et d'entretien.

**Limites :** le bulletin est limité à une plage de production/VIN et ne prouve pas à lui seul que la voiture cible est concernée. Le couple de 49 N·m est une valeur de remontage de cette liaison d'échappement ; ce n'est ni une capacité de charge, ni une spécification de fixation de robot, ni une donnée pour le calcul de structure des plateformes.

## 5. Choisir et récupérer le Body Repair Manual exact

Sources :
- Hyundai TechInfo : https://www.hyundaitechinfo.com/
- Hyundai Motor America — position sur les composants structurels : https://www.hyundaitechinfo.com/external/files/positioning_statements/Structural%20Components.pdf
- I-CAR — sélection du bon BRM Hyundai/Genesis : https://rts.i-car.com/crn-1653.html
- I-CAR — accès aux informations de réparation Hyundai : https://rts.i-car.com/crn-920.html

Le portail Hyundai TechInfo indique que ses informations de service concernent les véhicules Hyundai vendus aux États-Unis et donne accès aux Shop Manuals, Electrical Troubleshooting Manuals et TSBs. La position officielle Hyundai renvoie les procédures BRM à `Service Information > Body`. I-CAR précise que le BRM Hyundai/Genesis peut dépendre de l'année, du modèle et du code de carrosserie, voire du VIN ; son guide décrit la recherche par VIN ou par année/modèle/moteur.

### Documents exacts à rechercher une fois dans TechInfo

| Priorité | Document / rubrique | Données à extraire | Ce qu'il ne faut pas inférer |
|---|---|---|---|
| P0 | Body Repair Manual (CN7, 2025, US), General Information | code carrosserie, précautions, symboles, méthodes de réparation | aucune nuance ou épaisseur si non publiée |
| P0 | BRM — Body Dimensions / Underbody | points de contrôle, dimensions projetées et réelles, datums | pas d'XYZ global si seulement des distances locales sont données |
| P0 | BRM — Materials / Body Construction | carte des matériaux/grades si présente, zones UHSS/HSS, restrictions | pas de propriété mécanique numérique si non fournie |
| P1 | BRM — Body Panel Repair Procedure | zones de coupe, jonctions usine, types de jointage et interdictions | une permission de réparation ne vaut pas permission de fixation robot |
| P1 | Shop Manual — Hoist/Jack / Lift & Support Points | points cric/pont et mise en place correcte | aucune capacité de prise robot ni charge statique aux roues |
| P1 | Shop Manual — Engine and Transaxle / Under Cover | cache, attaches, procédure et accès | pas de géométrie installée complète à partir des seules images |
| P1 | Shop Manual — Suspension / Front Lower Arm / Rear Torsion Beam | architecture, attaches, séquence de service | pas de géométrie ni de charges si non cotées |
| P1 | Shop Manual — Fuel Delivery / Fuel Tank ; Intake & Exhaust | réservoir, tuyauteries, écrans, silencieux, supports et variantes | pas de coordonnées XYZ déduites des photos de procédure |

**Aucun abonnement n'a été acheté.** Les montants trouvés dans un ancien PDF d'abonnement TechInfo daté de 2021 ne sont pas repris comme tarifs actuels. Il faut vérifier le prix en vigueur directement dans le portail avant toute décision d'accès payant.

## 6. Impact sur nos tâches et portes

- `VEH-04` reste `BLOCKED` : aucune géométrie de corridor d'insertion locale n'est cotée ou validée.
- `ROB-02` reste `BLOCKED` : aucun chemin d'effort, choix matière, interface ou détail mécanique n'est libéré.
- `MOB-01` reste `BLOCKED` : aucune base de charges et aucune spécification de composants d'entraînement n'est acceptée.
- `MET-001` à `MET-004` restent `MISSING` : les sources secondaires ne sont pas une métrologie d'as-built et ne constituent pas un dossier matière accepté.
- `LOAD-003` reste `MISSING` : l'avertissement de variation du centre de gravité confirme seulement que les configurations de masses doivent être séparées ; aucune masse/coordonnée CG de notre véhicule n'est obtenue.

Aucune scène Blender, pièce CAO, enveloppe géométrique ou valeur de charge n'est modifiée par cette recherche.

## 7. Sources consultées

### Sources constructeur / organisme officiel

- Hyundai TechInfo : https://www.hyundaitechinfo.com/
- Hyundai Owner's Manual CN7 2025 US, `Changing tires` : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id661305bc6a8.html
- Hyundai TSB 25-FL-003H, via NHTSA : https://static.nhtsa.gov/odi/tsbs/2025/MC-11018892-0001.pdf
- Hyundai Motor America, `Structural and Non-Structural Component Replacement` (22 juin 2023) : https://www.hyundaitechinfo.com/external/files/positioning_statements/Structural%20Components.pdf

### Organisme de réparation / index technique tiers

- I-CAR — 2025 Hyundai Elantra, OEM Partial Part Replacement Search : https://rts.i-car.com/prm-10010.html
- I-CAR — Identifying the Correct Body Repair Manual: Hyundai/Genesis : https://rts.i-car.com/crn-1653.html
- I-CAR — Step-By-Step: Accessing Hyundai Repair Information : https://rts.i-car.com/crn-920.html

### Miroir secondaire de pages de manuel de service 2025 SE

- Lift and Support Points : https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Hoist%2FJack/General%20Information%20%28Except%20HEV%29/Lift%20%26%20Support%20Points/General%20Information/Lift%20and%20Support%20Points/
- Measuring Body Dimensions : https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Towing/General%20Information%20%28Except%20HEV%29/General%20Service%20Information/General%20Information/General%20Service%20Information/Measuring%20Body%20Dimensions/
- Front Lower Arm removal : https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/Suspension/Front%20Suspension/Front%20Suspension%20System%20%28Except%20HEV%29/Front%20Lower%20Arm/Repair%20Procedures/Removal/

Les pages du miroir secondaire doivent être confrontées au contenu téléchargé depuis Hyundai TechInfo avant toute acceptation comme référence OEM du véhicule.

## 8. Recherche du BRM CN7 2021–2027 et exclusions

Un catalogue commercial tiers présente un « Hyundai Elantra (CN7) 2021–2027 Body Repair Manual », annoncé à 277 pages en anglais, avec deux archives d'images/documentation distinguées 2021–2023 et 2024–2027. Le vendeur affirme que le contenu inclut dimensions de carrosserie, points de contrôle, matières, procédés de soudage et emplacements de mastics. La page affiche un prix de 35 USD : https://cargeometry.org/hyundai/1076-hyundai-elantra-cn7-20212027-body-repair-manual.html

Ce résultat constitue uniquement une piste d'acquisition. Le vendeur n'est pas Hyundai, la provenance, l'intégrité, la révision, le marché, le VIN/build et les droits de redistribution du fichier ne sont pas établis par la page. Aucun fichier n'a été acheté ou téléchargé. **Ne pas utiliser ce listing comme preuve technique et ne pas le payer avant d'avoir vérifié la correspondance exacte avec le véhicule et la provenance du manuel.** Le canal de référence reste Hyundai TechInfo.

Un PDF ancien intitulé « Hyundai Elantra Body Repair Manual » a également été trouvé en accès public avec des tableaux de dimensions sous caisse. Il concerne une génération Elantra antérieure (HD, millésime 2007 environ), pas la CN7 2025. Ses cotes ne doivent pas être copiées ni transposées au véhicule actuel : https://www.mrc.com.my/assets/images/download/training/material/qap2/repair_manual/Hyundai_Elantra_Body_Repair_Manual.pdf

Cette exclusion est importante : un document contenant des tableaux de dimensions sous caisse n'est pertinent que si son code de carrosserie, son marché, sa variante et sa période de production correspondent exactement au véhicule cible.

## 9. Dimensions de carrosserie : mesures projetées et mesures réelles

La rubrique `General Service Information > Measuring Body Dimensions` du miroir CN7 décrit explicitement deux types de mesures :

- `Projected Dimensions` : les points sur la surface du véhicule sont projetés sur les dimensions de référence. Si la longueur des sondes de la jauge est réglable, l'une d'elles est prolongée pour compenser la différence de hauteur entre surfaces.
- `Measuring Actual Dimensions` : distance linéaire réelle entre les points. Les deux sondes sont d'abord réglées à la même longueur (`A = A'`).

La procédure précise en outre :
- les mesures sont normalement réalisées avec une jauge de contrôle de carrosserie (`tracking gauge`) ;
- un mètre ruban doit être vérifié contre allongement, torsion et flexion ;
- les sondes et la jauge doivent être sans jeu libre ;
- un point de mesure doit être pris au centre du trou.

Source secondaire consultée : https://www.helantra7.com/hyundai_elantra_cn7_general_service_information_general_information-3275.html ; pages 2025 SE indexées :
- https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Towing/General%20Information%20%28Except%20HEV%29/General%20Service%20Information/General%20Information/General%20Service%20Information/Measuring%20Body%20Dimensions/
- https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/OEM%20General%20Information/General%20Information%20%28Except%20HEV%29/General%20Service%20Information/General%20Information/General%20Service%20Information/Projected%20Dimensions/
- https://lemon-manuals.org.ua/Hyundai/2025/Elantra%20SE/Repair%20and%20Diagnosis%20%28Single%20Page%29/General%20Information/Towing/General%20Information%20%28Except%20HEV%29/General%20Service%20Information/General%20Information/General%20Service%20Information/Measuring%20Actual%20Dimensions/

**Application au projet :** toute mesure de réparation de carrosserie reprise dans notre registre doit porter un champ `dimension_type` valant `PROJECTED` ou `ACTUAL_LINEAR`. Les deux ne sont pas interchangeables. Pour les mesures 3D de passage du robot, conserver également le repère véhicule, les coordonnées XYZ et les incertitudes ; la méthode de contrôle de carrosserie ne suffit pas à elle seule à fournir le volume d'encombrement installé.

## 10. Matériaux de carrosserie Hyundai — portée de la documentation

I-CAR décrit l'information Hyundai disponible dans le BRM : les matériaux de construction sont représentés par des illustrations codées en couleur dans `Body Repair > Body Repair Manual > Body Construction`. I-CAR précise expressément que Hyundai ne publie pas de valeurs de résistance en MPa pour les aciers identifiés dans ces informations.

Source : https://rts.i-car.com/crn-1667.html (publié le 20 octobre 2022, article indiqué comme validé en 2024).

Un document de position Hyundai Motor America du 30 janvier 2025 précise les restrictions de réparation thermique : pour des éléments structurels en acier doux/HSS réparés à chaud, la zone doit ensuite être remplacée et ne peut pas être réutilisée ; aucune chaleur n'est permise pour les éléments structurels UHSS ; les éléments UHSS endommagés doivent être remplacés aux jonctions usine. Il renvoie au BRM applicable pour localiser les types d'acier et les procédures.

Source PDF : https://rts.i-car.com/images/pdf/oem-info/hyundai/position-statements/77401.pdf

### Limite essentielle pour notre ingénierie

La carte couleur peut nous aider à savoir où se trouvent les familles de matériaux dans la carrosserie, mais elle ne fournit pas à elle seule `yield_strength_MPa`, `ultimate_tensile_strength_MPa`, module, allongement, épaisseur garantie ou admissible de conception. Ne pas convertir une désignation de famille (mild steel/HSS/UHSS) en nuance ou résistance numérique. Les propriétés mécaniques utilisables dans les calculs exigent une source traçable pour le matériau exact et une revue d'ingénierie. Les consignes de réparation thermique ne sont pas une approbation de soudage, perçage ou fixation du robot.

