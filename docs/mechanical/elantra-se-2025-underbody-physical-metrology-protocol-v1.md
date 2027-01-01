<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Elantra SE 2025 — protocole de métrologie physique du soubassement V1

- **Date :** 1 janvier 2027
- **Véhicule :** Hyundai Elantra SE 2025 US, 2.0L MPI, CN7 (build exact à confirmer)
- **Statut :** `PROTOCOL_DEFINED_NO_NEW_PHYSICAL_OBSERVATIONS`
- **Tâche principale :** `VEH-04`
- **Dépendances :** identité véhicule, points de référence, données OEM, sécurité d'accès au véhicule.

## 1. Objectif et limites

Ce protocole définit comment remplacer les volumes de risque paramétriques de `vehicle_underbody_components_v1_1.gltf` par des observations physiques ou des données OEM cotées et correctement traçables.

Il concerne le passage des deux plateformes sous le véhicule : cache avant, sous-châssis, carter/protection, suspension/direction, tunnel d'échappement, écrans thermiques, réservoir, traverse et zones arrière, bas de caisse et points de cric.

Le protocole ne sélectionne aucun point d'appui pour soulever la voiture, ne permet pas de toucher le véhicule avec le robot, ne donne aucune autorisation de levage ou de déplacement chargé, et ne qualifie pas les charges structurelles.

## 2. Identité et état du véhicule obligatoires

Avant toute mesure, consigner :

- année-modèle, finition, marché, motorisation et transmission ;
- code carrosserie (CN7) et date/usine de production lorsque disponibles ;
- référence de preuve de correspondance VIN/build (ne pas publier le VIN complet dans Git ; conserver une référence restreinte ou une empreinte selon la politique projet) ;
- référence de pneu, dimension, pression à froid, usure et charge ;
- état de carburant, occupants, bagages, roue de secours, accessoires et équipement installé ;
- position de direction, état de suspension, hauteur de caisse, roues au sol ou points de support utilisés ;
- lieu, planéité du sol ou du pont, date, opérateur et conditions de mesure.

Une configuration démontée (par exemple réservoir ou silencieux retiré) doit avoir un identifiant d'état propre. Ne pas comparer des géométries mesurées dans des états différents sans consigner précisément les composants retirés et leur masse.

## 3. Repère de mesure physique

Le repère projet est `+X avant`, `+Y gauche`, `+Z haut`. Il ne suffit pas de le déclarer : il doit être matérialisé et enregistré sur le véhicule mesuré.

Méthode de rattachement proposée :

1. Identifier les centres de moyeux/roues aux quatre coins, à partir d'une méthode qui distingue centre de moyeu et centre géométrique du pneu.
2. Enregistrer les quatre points et l'empattement/voies réellement observés, sans recopier automatiquement les valeurs de fiche constructeur.
3. Définir l'axe X à partir de la ligne d'essieux mesurée et du sens avant confirmé par la carrosserie ; définir Y par la symétrie ou des datums de caisse contrôlés ; définir Z par la verticale gravitaire et le plan de référence de mesure.
4. Définir l'origine et conserver les transformations entre repère véhicule, repère de l'instrument et repères des zones locales.
5. Photographier les cibles/datum et conserver le rapport d'ajustement, les résidus et l'incertitude d'enregistrement.

Ne pas traiter les quatre points de calibration eux-mêmes comme preuve indépendante de la précision de la transformation : une homographie ajustée exactement sur quatre points ne fournit pas un résidu indépendant.

## 4. Familles de composants et observations à relever

| Famille | Observations géométriques indispensables | Détails complémentaires |
|---|---|---|
| Cache inférieur avant | contour de chaque panneau, coordonnées des bords, hauteur Z locale, attaches visibles | variante moteur/SE, clips, panneaux gauche/droite, pièces absentes |
| Carter et protection moteur/transmission | enveloppe extérieure, points les plus bas, coordonnées des surfaces et reliefs | distinguer carter métallique et panneau de protection |
| Sous-châssis avant / traverses | enveloppes, axes, faces inférieures, points de fixation, trous et centres | relier chaque pièce à un identifiant OEM ou à `UNKNOWN` |
| Direction et suspension avant | enveloppe des bras, rotules, crémaillère et barre stabilisatrice | relever les positions extrêmes de braquage et les enveloppes de débattement lorsqu'une source ou méthode sûre les permet |
| Tunnel central | largeur libre, enveloppe inférieure du plancher, conduites et zones chaudes | ne pas fusionner conduite carburant, freinage, faisceaux et éléments de protection |
| Échappement et écrans thermiques | centre/axe des tuyaux, diamètre extérieur, contour des silencieux, points bas, supports | identifier la variante de catalyseur/code d'émissions et distinguer les écrans des pièces porteuses |
| Réservoir et remplissage | contour, point bas, attaches, conduites, bouclier thermique | état de remplissage et variante exacts ; zone de maintenance |
| Suspension et traverse arrière | enveloppe de traverse torsion, bras, ressorts/amortisseurs et supports | débattement et articulation à documenter séparément |
| Bas de caisse / rails / points de cric | profil inférieur, trous, encoches, bords, surfaces renforcées | les points cric sont des références de maintenance, pas des appuis robot approuvés |
| Essieux, roues et pneus | centres de moyeux, enveloppes pneus, rayons chargés, voies et dégagements | états de charge, pression, direction et débattement |

Pour chaque composant, enregistrer les points/contours requis pour reconstruire une enveloppe conservative. Si une géométrie complète n'est pas mesurable, marquer la limite de visibilité et ne pas remplir le volume manquant par interpolation non contrôlée.

## 5. Instrumentation, dimensions projetées/réelles et répétabilité

Le manuel de service CN7 consulté (miroir secondaire, à confirmer dans TechInfo) distingue deux familles de cotes de carrosserie :

- **Dimension projetée (`projected dimension`) :** projeter les points de mesure de la surface du véhicule sur les dimensions/plans de référence. Si la jauge permet d'ajuster la longueur des sondes, compenser la différence de hauteur entre les deux surfaces conformément à la procédure.
- **Dimension réelle (`actual dimension`) :** distance linéaire réelle entre les deux points de mesure ; les sondes de la jauge doivent d'abord être réglées à la même longueur (`A = A'`).

Le miroir de manuel indique que les mesures sont normalement réalisées avec une jauge de contrôle de carrosserie (`tracking gauge`), que les sondes et articulations doivent être sans jeu, que les mètres rubans doivent être exempts d'allongement, torsion ou courbure, et que le point de mesure se prend au centre du trou de référence.

Pour notre dossier, **une cote projetée et une distance réelle sont deux caractéristiques distinctes** : ne jamais substituer l'une à l'autre, même si elles ont les mêmes deux points d'identification. Enregistrer le type de cote, les deux points/datum, les hauteurs de sondes, l'orientation et le schéma de la méthode. Les valeurs de cette procédure décrivent la méthode de carrosserie ; elles ne remplacent pas les datums 3D et les coordonnées du système robot.

Choisir l'instrument adapté à la surface et à la précision réellement nécessaire :

- laser tracker, bras de mesure ou scanner 3D étalonné pour les coordonnées et surfaces complexes ;
- jauge de hauteur, trusquin, règle de précision, pied à coulisse ou micromètre pour les dimensions accessibles ;
- jauge/tram gauge pour les distances entre points de référence ;
- jauge d'épaisseur à ultrasons qualifiée uniquement si l'épaisseur est nécessaire et inaccessible, avec procédure et référence d'étalonnage adaptées ;
- photographie quasi orthogonale et homographie seulement pour aider à cartographier le plan XY, jamais pour inventer la hauteur Z.

Pour chaque caractéristique, conserver au minimum : trois observations indépendantes lorsque la méthode le permet, méthode, instrument/ID, résolution, référence d'étalonnage valable à la date, datum, incertitude élargie, opérateur, horodatage et références photo/scan/rapport. Pour une jauge de carrosserie, enregistrer en plus l'identité de la jauge, la longueur/position des sondes, le contrôle du jeu libre, la configuration `A = A'` pour les distances réelles ou la compensation de hauteur pour les dimensions projetées, et le numéro du trou/point mesuré au centre.

Une image calibrée au plan des roues subit encore de la parallaxe pour les composants à des hauteurs différentes. Elle peut aider au repérage XY mais ne remplace pas une acquisition 3D ou une cote OEM pour Z.

## 6. Sécurité et accès

- L'accès sous caisse doit se faire avec un équipement de levage professionnel certifié et les points de support prescrits par le constructeur, sous la responsabilité d'un opérateur qualifié.
- Ne jamais travailler sous un véhicule tenu uniquement par un cric ; le manuel Hyundai interdit de placer le corps sous un véhicule soutenu par le cric d'urgence.
- Ne pas se placer sous un véhicule si la stabilité du pont/support n'a pas été contrôlée.
- Ne pas desserrer, couper, percer, meuler, souder ou déposer un organe pour améliorer l'accès aux mesures.
- Ne pas appliquer de charge robot ou de charge d'essai sur les points de cric, longerons, bas de caisse ou pneus pendant cette campagne de relevé.
- Consigner toute partie masquée ou inaccessible comme `NOT_MEASURED` et documenter la méthode supplémentaire nécessaire.

## 7. Identification des matériaux de carrosserie : classe ≠ propriété mécanique

I-CAR indique qu'Hyundai fournit, dans les BRM spécifiques au véhicule, des illustrations couleur de construction des matériaux (`Body Construction`). I-CAR précise également qu'Hyundai ne publie pas dans ces informations les valeurs de résistance en MPa pour les aciers identifiés. Le BRM doit donc servir à identifier la famille/le type de matériau et sa localisation, pas à fabriquer une limite d'élasticité ou une résistance à la traction numérique.

Pour chaque zone de carrosserie concernée, enregistrer séparément :

1. référence et révision du BRM applicable au VIN/build ;
2. extrait de la carte couleur avec sa légende, le repère de la pièce et le nom du type de matériau tel que donné par Hyundai ;
3. épaisseur mesurée ou cote OEM explicite, avec emplacement et méthode ;
4. revêtement/traitement et assemblage/jointage, uniquement si la source les identifie ;
5. propriétés mécaniques numériques uniquement si une source traçable les fournit pour le matériau exact.

Ne pas assimiler `mild steel`, `HSS` ou `UHSS` à une nuance telle que S235/S355, ni leur affecter un MPa par estimation, couleur, aimant ou apparence. Si le BRM ne donne qu'une famille de matériau, noter la famille et maintenir les résistances numériques à `UNKNOWN`. Pour un calcul, il faudra un dossier matériau traçable applicable à la pièce exacte, ou une méthode d'identification/qualification approuvée par l'autorité d'ingénierie ; la dureté seule ou une conversion générique ne suffit pas à établir des admissibles de conception.

La déclaration Hyundai sur l'utilisation de chaleur pendant la réparation (30 janvier 2025) distingue les aciers doux/HSS des UHSS et renvoie au BRM pour identifier leur localisation. Ces restrictions sont des règles de réparation après dommage, **pas** des propriétés de résistance ou des autorisations de conception, de fixation, de soudage ou de modification pour nos robots.

## 8. Contrôle qualité et classification des preuves

Chaque mesure doit être classée :

- `OEM_CONTROLLED_DIMENSION` : cote explicitement publiée par un document Hyundai adapté au VIN/build et à la variante ;
- `PHYSICAL_MEASUREMENT_REVIEW_PENDING` : valeur mesurée avec instrument et métadonnées, mais pas encore acceptée ;
- `PHOTO_IDENTIFICATION_ONLY` : composant identifié visuellement, sans cote ;
- `MODEL_PROXY_ONLY` : géométrie paramétrique actuelle ;
- `UNKNOWN_NOT_ACCESSIBLE` : mesure indisponible.

La validation de structure de fichier ne prouve pas l'exactitude physique. Une revue indépendante doit examiner identité, état, repère, instrument, calibration, répétabilité, incertitude, visibilité et cohérence des points.

Aucune géométrie mesurée n'est copiée dans le modèle maître avant que le dossier soit complet et accepté. Les zones inconnues restent des zones d'exclusion prudentes, pas des espaces libres.

## 9. Usage de l'outil photo déjà présent dans le dépôt

`cad/vehicle/tools/underbody_photo_calibrator.py` utilise les quatre centres de roues et les dimensions de référence (empattement et voies) pour rectifier une photographie en carte XY approximative. Le script documente lui-même les limites suivantes :

- la transformation ne recouvre pas les hauteurs Z ;
- la parallaxe demeure pour les composants situés à d'autres niveaux ;
- les quatre points utilisés pour ajuster la transformation ne constituent pas un contrôle indépendant du résidu ;
- les valeurs de référence dans le script sont des dimensions de fiche, pas des mesures de l'exemplaire.

Cet outil peut être conservé pour indexer les composants et préparer une carte XY de revue. Son résultat ne peut pas être classé `PHYSICAL_MEASUREMENT_REVIEW_PENDING` pour une hauteur, une épaisseur ou une surface de contact.

## 10. Livrables attendus

1. Dossier d'identité véhicule/configuration et état de mesure.
2. Carte de repère physique et rapport d'enregistrement.
3. Photographies d'ensemble et vues locales avec identifiants de station.
4. Nuage de points ou liste de coordonnées, mesures et incertitudes par composant.
5. Matrice composant → source OEM → variante/VIN → niveau de confiance.
6. Rapport de qualité et liste des zones non observées.
7. Enveloppe CAO dérivée, versionnée séparément, après revue ; scène source conservée inchangée.

## 11. État

Ce protocole est une procédure de collecte, pas une mesure. Aucune nouvelle coordonnée XYZ, hauteur locale, épaisseur, masse ou capacité n'est fournie. `VEH-04` reste `BLOCKED` jusqu'à la réception et à l'acceptation de preuves adaptées au véhicule exact.
