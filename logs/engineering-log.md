# Vehicle Parking Robot — Engineering Log

## 2026-12-09 — Initialisation du dépôt

### Objectif du projet
Concevoir et documenter un système robotique de déplacement de véhicules
reposant sur deux plateformes mobiles capables de se positionner sous un
véhicule, de prendre appui sur ses roues, de le soulever de manière
coordonnée, puis de le déplacer et de le déposer.

### Périmètre de la première version
- Conception mécanique et modélisation 3D.
- Développement des algorithmes de commande et de coordination.
- Simulation des mouvements et des mécanismes.
- Réalisation d'une vidéo 3D explicative.
- Documentation technique des choix, hypothèses et limites.

### Contrainte de réalisation
Aucune fabrication physique n'est prévue dans cette première version.
Les mécanismes et les comportements devront donc être étudiés et validés
autant que possible par la modélisation et la simulation numérique.

### Décisions initiales
- Le dépôt GitHub sert de référence centrale pour le code, les modèles,
  la documentation et les résultats.
- La conception détaillée précédera le choix définitif des composants
  logiciels et des outils de simulation.
- Les valeurs mécaniques non encore calculées seront identifiées comme
  des hypothèses, et non présentées comme des performances validées.

### État initial
- Dépôt cloné localement.
- Arborescence de travail créée.
- Journal d'ingénierie initialisé.

### Prochaine étape
Établir le cahier des charges fonctionnel et décrire le cycle complet
d'une mission : approche, insertion sous le véhicule, positionnement,
prise des roues, levage coordonné, transport, dépose et retrait.

## 2026-12-09 — Cahier des charges fonctionnel v0.1

### Travail réalisé
- Consultation de sources officielles Hyundai Motor Group et Hyundai WIA.
- Création de `docs/specifications/functional-specification.md`.
- Définition du périmètre numérique : CAO, logiciel, simulation et vidéo.
- Définition du cycle nominal : reconnaissance, approche, alignement, insertion, prise en charge, levage, transport, dépose et retrait.
- Établissement d'exigences fonctionnelles FR-001 à FR-015.
- Identification des risques, critères de validation et décisions mécaniques encore ouvertes.
- Mise à jour du README pour présenter le périmètre et pointer vers la spécification.

### Décisions et précautions
- Les deux plateformes sont modélisées provisoirement comme une unité avant et une unité arrière. Cette implantation reste une hypothèse à confirmer par l'étude mécanique.
- Les chiffres Hyundai sont conservés comme repères industriels sourcés, jamais comme performances promises pour notre prototype.
- Aucun mécanisme de levage ni type de locomotion n'est encore choisi.
- Aucun outil de simulation n'est imposé avant l'étude d'architecture.

### Prochain jalon
Étudier la géométrie du véhicule de référence, les zones de passage sous caisse, l'implantation des robots et les principes de prise en charge et de levage.

## 2026-12-09 — Feuille de route initiale

### Travail réalisé
- Création de `docs/roadmap/development-roadmap.md`.
- Définition de 15 phases, du cadrage à la documentation finale.
- Définition des actions, livrables et conditions de passage de chaque phase.
- Ajout de scénarios de test, de mesures à observer et de règles de mise à jour.
- Mise à jour du README avec les liens vers le cahier des charges et la feuille de route.

### Ordre de travail retenu
Le prochain jalon est le choix d'un véhicule de référence documenté. L'étude du soubassement et l'implantation des robots suivront avant la CAO détaillée.

### Note
La première tentative d'écriture a échoué parce que le dossier `docs/roadmap/` n'existait pas. Le dossier a été créé, puis le fichier a été écrit avec succès après reconnexion du PC.

## 2026-12-09 — Étude préliminaire du véhicule de référence

- Comparaison initiale de trois berlines compactes de l'année-modèle 2025 : Hyundai Elantra SE, Toyota Corolla LE et Honda Civic LX.
- Création de `docs/research/reference-vehicle-study.md` avec sources, tableaux et limites de comparaison.
- Création de `docs/specifications/vehicle-reference-parameters.md` comme registre provisoire de données pour la CAO.
- La proposition de travail est Hyundai Elantra SE 2025 (spécification États-Unis), mais le choix final reste ouvert à validation.
- La garde au sol ne sera pas utilisée comme si elle représentait un volume libre continu sous toute la caisse.
- Prochaine action : compléter les données de soubassement, confirmer masse/finition/marché puis valider le véhicule avant toute CAO dimensionnée.

## 2026-12-09 — Étude documentaire du soubassement et du mécanisme Hyundai WIA

### Travail réalisé
- Consultation du manuel propriétaire 2025 Elantra : positions de cric, plaques soudées avec deux encoches, et consignes d'utilisation.
- Consultation de la documentation de service CN7 : points de support du pont et cache inférieur avant.
- Consultation du catalogue de pièces de l'Elantra SE 2025 : plancher, protections inférieures et ligne d'échappement.
- Consultation des pages officielles Hyundai Robotics et Hyundai WIA : architecture à deux robots avant/arrière et fonctionnement synchronisé.
- Consultation du brevet WO2026089261A1 publié au nom de Hyundai WIA : bras rétractables, liens coulissants, rouleaux, butées et détection de position.
- Création de `docs/mechanical-design/underbody-clearance-study.md`.
- Création de `docs/research/hyundai-parking-robot-mechanism.md`.

### Constats importants
- Les points de levage du châssis sont distincts des surfaces de contact du robot sur les roues.
- Le cache inférieur avant, les éléments de plancher et la ligne d'échappement sont des obstacles à intégrer au modèle.
- Les sources publiques consultées ne fournissent pas encore un plan coté complet du soubassement SE 2025.
- La hauteur Hyundai WIA de 110 mm est une référence industrielle, pas une dimension retenue pour notre plateforme.
- L'architecture avant/arrière à deux robots est corroborée par la documentation officielle Hyundai Robotics.

### Décisions
- Ne pas figer la hauteur ou l'épaisseur du châssis robot sur la seule base de la garde au sol.
- Ne pas utiliser les points de cric comme zones de prise en charge des pneus.
- Étudier le brevet comme un concept technique de référence, sans présumer qu'il décrit exactement tous les détails du système commercial.
- Garder le véhicule de référence provisoire jusqu'à confirmation de la finition et des données de soubassement.

### Prochaine étape
Obtenir des vues de dessous d'un véhicule non accidenté et bâtir une enveloppe géométrique conservatrice avant le dimensionnement CAO.

## 2026-12-09 — Trois vues géométriques préliminaires

### Travail réalisé
- Génération de trois schémas SVG éditables : vue de dessous, profil latéral et implantation supérieure des deux robots.
- Création du script reproductible `assets/technical-drawings/generate_preliminary_views.py`.
- Création du guide des dessins `assets/technical-drawings/README.md`.
- Création du dossier `docs/mechanical-design/geometric-envelope-preliminary.md`.
- Recoupement des dimensions du manuel propriétaire avec la page de spécifications Hyundai USA.

### Données vérifiées et incohérences
- Empattement : 2 720 mm dans les deux sources.
- Manuel propriétaire : 4 710 mm de longueur, 1 825 mm de largeur, 1 415 mm de hauteur ; voies 1 593 / 1 604 mm avec 195/65R15.
- Page Hyundai USA : 184,1 in de longueur (≈4 676 mm), 71,9 in de largeur (≈1 826 mm), 55,7 in de hauteur, empattement 107,1 in et garde au sol minimale 5,5 in.
- La différence de longueur et les arrondis de largeur/voie sont signalés ; aucun chiffre n'est forcé pour la CAO finale.

### Décisions
- Les dessins sont explicitement préliminaires et non cotés pour fabrication.
- Aucun robot n'est représenté comme ayant déjà le dégagement nécessaire.
- La vue top-down reprend le principe Hyundai Robotics : un robot au niveau de l'essieu avant, un au niveau de l'essieu arrière.
- Les bras illustrés sont un concept de travail, non une reproduction certifiée du produit commercial.

### Vérifications
- Trois fichiers SVG générés et validés comme XML.
- Tentative de capture PNG par Firefox headless échouée (problème de rendu framebuffer) ; aucun PNG n'est revendiqué.
- Prochaine étape : obtenir les vues de dessous et des mesures cotées de la version exacte, puis construire une enveloppe collisionnelle conservatrice.

### Complément — clarification de la dimension hors tout SE
- La page Hyundai USA spécifique à l'Elantra SE 2025 indique 184,1 in (environ 4 676 mm).
- Le manuel propriétaire général donne 4 710 mm pour une gamme de modèles/équipements.
- Le paramètre de travail retenu pour la SE américaine est donc 4 676 mm, avec l'écart documentaire conservé.
- Les trois schémas restent préliminaires et ne valident pas la faisabilité de l'insertion.


## 2026-12-09 — Premiers modèles 3D : véhicule et plateformes robotisées

### Modèle véhicule de référence
- Générateur VTK : `cad/vehicle/build_vehicle_reference.py`.
- Exports : `cad/vehicle/elantra_se_2025_reference_envelope.gltf` et `.stl`, paramètres JSON et aperçus dans `assets/renders/`.
- Le modèle contient un volume de carrosserie conceptuel, une cabine simplifiée, des vitrages et les quatre roues positionnées avec les cotes provisoires de l'Elantra SE 2025.
- Limite : il ne représente pas la CAO OEM de la carrosserie ni le dessous de caisse ; aucune validation de dégagement n'en découle.

### Plateforme robotisée conceptuelle v0
- Générateur : `cad/robot/build_parking_robot_concept.py`.
- Une unité par essieu, soit deux robots dans l'assemblage : châssis bas, quatre roues motrices représentées, transmission/liaison de déploiement, quatre bras et quatre patins orientables sur rotule.
- Enveloppe de base choisie comme hypothèse exploratoire : 900 × 460 × 110 mm. Les 110 mm sont une hauteur cible du châssis de base, pas une dimension constructeur ni une preuve de passage sous la voiture.
- Correction du modèle de pneu cylindrique : l’axe de roue est transversal (Y), donc le rayon du pneu se calcule dans le plan X-Z uniquement. La coordonnée Y localise le flanc intérieur et ne doit pas être ajoutée au calcul radial. Les huit points de contact retenus sont à 317,25 mm du centre roue dans X-Z ; les patins de 120 mm sont centrés sur le plan du flanc intérieur et recouvrent nominalement 60 mm de largeur de pneu.
- La conception des patins orientables et le contact pneumatique sont des hypothèses cinématiques à approfondir. Aucun calcul de charge, flambement, stabilité, puissance, freinage ou sécurité n'a encore été effectué.

### Visualisation
- `cad/view_model.py` ouvre les exports glTF dans une fenêtre VTK interactive : rotation, zoom, panoramique et vues isométrique/dessus/côté.
- Exports de la plateforme seule et du système complet disponibles sous `cad/robot/` et `assets/renders/`.
- Prochaine priorité : analyser les collisions et le vrai volume libre sous la voiture avant tout dimensionnement mécanique.


## 2026-12-09 — Configuration rétractée du robot par essieu (v1)

### Géométrie créée
- Générateur : `cad/robot/build_robot_retracted.py`.
- Chaque bras pivote d'environ 90° depuis sa position de travail transversale, puis son élément télescopique se rétracte de 485 à 180 mm (réduction de portée d'environ 62,89 %).
- Les quatre patins sont rangés sur les deux longerons latéraux. Une séparation longitudinale de 80 mm est conservée entre les patins d'une même rangée pour éviter qu'ils se touchent.
- Les éléments supérieurs centraux sont divisés en deux panneaux, afin de laisser ouverts les couloirs de rangement des bras et patins.

### Résultat mesuré sur le maillage STL
- Encombrement mesuré : 900 × 460 × 110 mm (longueur X × largeur Y × hauteur Z).
- Bornes du maillage : X [-450 ; 450] mm, Y [-230 ; 230] mm, Z [0 ; 110] mm.
- Les trois contrôles d'enveloppe par rapport à la cible sont satisfaits.
- Exports : glTF et STL du robot seul ; glTF de l'assemblage avec deux robots rétractés et le véhicule translucide ; rendus isométrique, supérieur et système.

### Lecture préliminaire du dégagement
- Garde au sol minimale de référence retenue : 140 mm ; hauteur maximale rétractée calculée : 110 mm ; différence géométrique théorique : 30 mm.
- Cette différence est seulement une comparaison verticale statique. Elle ne prouve pas le passage sous l'Elantra : la garde au sol est une valeur minimale publiée et le couloir libre réel, la distribution des composants sous caisse, la route, les tolérances et les conditions de charge ne sont pas encore modélisés.
- Aucun contrôle de collision fiable avec l'échappement, les écrans thermiques, le plancher, les suspensions ou les roues n'est revendiqué à cette étape.

### Visualisation et suite
- Le visualiseur `cad/view_model.py` accepte maintenant `retracted` et `retracted-system`.
- Le README décrit la génération et l'ouverture de la configuration rétractée.
- Prochaine étape mécanique : construire une représentation d'encombrement sous caisse documentée à partir de mesures ou vues techniques cotées, puis effectuer un contrôle de collision spatial avant de verrouiller la hauteur et la largeur du robot.


### Correction de géométrie — contact avec les pneumatiques
- Une première formulation avait inclus le décalage latéral Y dans une distance radiale 3D. Cette formulation est incorrecte pour un pneu modélisé comme un cylindre dont l'axe est Y.
- Le générateur `cad/robot/build_parking_robot_concept.py` a été corrigé : le rayon est calculé dans X-Z ; Y sert uniquement à positionner le contact au flanc intérieur du pneu.
- Le générateur a été réexécuté. Les huit distances radiales X-Z valent 317,25 mm ; la largeur nominale du patin à travers le pneu est 120 mm, soit 60 mm de recouvrement intérieur dans cette géométrie simplifiée.
- Les dimensions exactes du profil de flanc, les déformations du pneu, l'aire de contact et la pression admissible ne sont pas modélisées. Il s'agit toujours d'un concept géométrique, pas d'une validation mécanique.


### Vérification complémentaire de l'encombrement rétracté en vue de dessus
- Largeur de la base : 460 mm, demi-largeur : 230 mm.
- Avec une voie avant de 1 593 mm, une largeur de pneu de 195 mm et un centrage du robot sur l'axe longitudinal, la face intérieure théorique du pneu avant est à Y = ±699 mm ; marge entre la base et chaque pneu : 469 mm.
- À l'arrière (voie 1 603 mm), la face intérieure théorique est à Y = ±704 mm ; marge par côté : 474 mm.
- Le gabarit de base passe donc entre les faces intérieures des pneus dans le seul plan XY. Cette vérification n'inclut ni les suspensions, ni l'échappement, ni les écrans thermiques, ni les autres éléments du soubassement.


## 2026-12-09 — Cartographie 3D du soubassement et proxy de collision v0

### Références utilisées
- Catalogue de pièces exact 2025 Elantra SE : catégories Front Pipe / Under Cover / Floor Pan Assembly ; protections latérales 84217-AA000 et 84227-AA000 dans la fiche affichée. La fiche ne fournit pas de géométrie cotée.
- Manuel service CN7 2021–2026 : illustration du grand cache moteur avant ; composants du sous-châssis avant (sous-châssis, essieu, barre stabilisatrice, direction, bras inférieurs) ; traverse de torsion arrière ; présence d'une protection thermique de ligne d'échappement.
- Une photo de dessous d'une Elantra SEL Sport 2025 a servi seulement à confirmer la lecture visuelle générale des zones moteur/échappement/protections ; elle ne correspond pas à la finition SE et n'a pas été utilisée comme source métrique.

### Modélisation
- Générateur : `cad/vehicle/build_underbody_clearance_envelope.py`.
- Fichier paramètres : `cad/vehicle/underbody_hazard_envelopes_v0.json`.
- Onze enveloppes qualitatives : deux caches avant, sous-châssis avant, zones de suspension avant, tuyau avant, corridor d'échappement/écrans thermiques centraux, silencieux arrière, traverse de torsion arrière et zones ressort/amortisseur arrière.
- Assemblage glTF : `cad/robot/vehicle_underbody_clearance_scene_v0.gltf`.
- Vues de contrôle : `assets/renders/vehicle_underbody_envelope_iso_v0.png`, `vehicle_underbody_envelope_top_v0.png`, `vehicle_underbody_envelope_side_v0.png`.
- Les zones ont des emprises qualitatives X/Y ; la géométrie locale et la hauteur installée ne sont pas mesurées. Le Z-min 140 mm est uniquement la borne globale de garde au sol retenue comme proxy.

### Résultats géométriques
- Robot rétracté : 900 × 460 × 110 mm.
- Borne verticale utilisée : 140 mm ; écart vertical théorique : 30 mm.
- Recouvrements en projection XY entre robots en position cible et zones de composants : 5.
  - Robot avant : sous-châssis avant, enveloppe de tuyau avant.
  - Robot arrière : échappement central, silencieux arrière, traverse de torsion.
- Aucune intersection AABB 3D dans le proxy vertical utilisant Z-min = 140 mm (robot Z-max = 110 mm).
- Deux trajectoires simplifiées ont été testées : entrée avant et entrée arrière. Elles recouvrent en plan plusieurs zones ; elles restent 30 mm sous la borne verticale du proxy.

### Interprétation / limites
- Le recouvrement en vue de dessus n'est pas en lui-même une collision : le modèle vertical proxy donne 30 mm de différence.
- Ce résultat ne prouve pas le passage réel. Les dimensions et hauteurs locales des composants, le jeu sous caisse, les tolérances, l'état de charge, les mouvements de suspension, les pentes/irrégularités du sol et les déformations de pneus ne sont pas simulés.
- Les volumes sous caisse doivent être remplacés par des contours mesurés ou une CAO constructeur avant tout verdict de collision.
- Le visualiseur `cad/view_model.py underbody` est lancé sur le PC. La ligne rouge marque Z=140 mm et les segments bleus Z=110 mm.


### Source officielle de la garde au sol
- La page Hyundai USA spécifique à l'Elantra SE 2025 affiche 5,5 in de garde au sol minimale. Conversion : 5,5 × 25,4 = 139,7 mm, arrondis à 140 mm dans le proxy.
- Cette valeur officielle confirme la cote globale utilisée, mais ne fournit pas les hauteurs locales des caches, du tunnel ou de la suspension.
- Source : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se


## 2026-12-09 — Modèle détaillé sous caisse v1

### Références de topologie
- Manuel de service CN7 : implantation du sous-châssis avant, essieu, barre stabilisatrice, crémaillère, bras inférieurs et biellettes ; le schéma est en perspective et n'est pas coté.
- Manuel de service CN7 : éclaté échappement distingue silencieux avant, catalyseur + silencieux central, silencieux arrière, joints et supports.
- Ces sources servent à séparer les organes et à établir leur connectivité. Elles ne servent pas à attribuer des dimensions installées précises.

### Géométrie v1
- `cad/vehicle/build_underbody_component_scene_v1.py` génère 25 composants distincts : traverses et rails du sous-châssis avant, crémaillère, barre stabilisatrice, bras inférieurs gauche/droit, caches avant, protection de carter, tuyaux d'échappement segmentés, catalyseur, silencieux avant/central/arrière, écrans thermiques, traverse de torsion arrière.
- Les tuyaux sont représentés en tubes le long de lignes centrales ; les canisters par ellipsoïdes ; les traverses/bras par tubes ; les panneaux par volumes fins. Positions et sections restent des hypothèses.
- Première exécution : 2 intersections AABB dues à des composants provisoires placés trop bas (minima 70 et 93 mm), en contradiction avec la garde au sol minimale globale publiée. Les hauteurs de ces volumes ont été corrigées pour que la géométrie d'étude reste au-dessus de la borne globale de 139,7 mm.
- Après correction : minimum Z de tous les composants = 146 mm ; 14 recouvrements en projection XY ; 0 intersection AABB 3D dans les positions supposées ; robot Zmax 110 mm, écart nominal à la garde au sol de 139,7 mm = 29,7 mm.
- Important : Zmin=146 mm est une hypothèse de modélisation retenue pour respecter la cote globale ; ce n'est pas une mesure d'une pièce sous caisse.

### Exports et visualisation
- GlTF : `cad/robot/vehicle_underbody_components_v1.gltf` (2.0, 152 maillages/matériaux).
- Rendus : `assets/renders/vehicle_underbody_components_v1_iso.png`, `_top.png`, `_side.png`.
- Rapport : `cad/robot/underbody_component_collision_report_v1.json`.
- Visualiseur `cad/view_model.py` étendu à `underbody-components` ; fenêtre ouverte sur le PC.
- README et étude de soubassement complétés.

### Limites et suite
- Aucun résultat ne prouve l'absence de collision réelle ; les dimensions d'installation et les sections ne sont pas fournies par le manuel.
- Priorité suivante : obtenir une vue de dessous quasi orthogonale et quelques mesures physiques/étalonnées de l'avant et du tunnel central, puis recaler la géométrie. Maintenir le statut hypothèse jusque-là.


## 2026-12-09 — Outil de calibration d'une photo du soubassement

### Recherche documentaire
- Un catalogue 17VIN indexe un manuel de réparation carrosserie CN7 pour 2021 ; CarGeometry décrit un manuel CN7 2021–2027 contenant des plans de contrôle dimensionnel de la caisse. Les échantillons publics montrent des vues de contrôle structural, mais ne suffisent pas à reconstruire les hauteurs des pièces mécaniques sous caisse.
- Un manuel Elantra Body Repair plus ancien trouvé pendant la recherche est explicitement identifié comme Elantra HD 2007 ; il a été exclu de toute utilisation de valeurs car il ne s'applique pas à la génération CN7.
- Les pages de service CN7 continuent à servir de références topologiques pour les organes du sous-châssis avant et de l'échappement, mais pas de source de cotes d'installation.

### Outil créé
- Script : `cad/vehicle/underbody_photo_calibrator.py`.
- Utilisation : `python3 cad/vehicle/underbody_photo_calibrator.py` ; auto-test : `python3 cad/vehicle/underbody_photo_calibrator.py --self-test`.
- Quatre points de contrôle : centres des roues avant gauche, avant droit, arrière gauche, arrière droit ; dimensions de référence : empattement 2 720 mm, voie avant 1 593 mm, voie arrière 1 603 mm.
- L'homographie rectifie une vue en plan pour produire une carte XY en mm. L'outil permet de tracer des surfaces (polygones), des conduites (polylignes) et des points, puis exporte JSON/CSV et image rectifiée.
- Une cote Z peut être saisie uniquement comme mesure indépendante ; aucune hauteur n'est inférée à partir de la seule photo.
- Auto-test synthétique réussi : erreur numérique maximale sur les quatre contrôles de calibration = 0,000000 pixel ; auto-test du retour coordonnées XY réussi.

### Limites de la calibration
- Le calcul est exact sur les quatre ancrages par construction ; ces quatre mêmes points ne permettent pas d'estimer l'erreur réelle.
- La transformation est calibrée sur le plan des centres de roues. Les pièces situées à d'autres hauteurs ont de la parallaxe dans une photo perspective ; une prise quasi orthogonale et une vérification dimensionnelle indépendante sont nécessaires.
- Le relevé XY n'est pas un scan 3D. Les hauteurs locales au sous-châssis et à l'échappement restent à mesurer.


## 2026-12-09 — Collection de photographies de soubassement

### Images récupérées dans le dépôt
Répertoire : `assets/references/underbody_photos/`.
- `2025_elantra_sel_sport_undercarriage_iaai.jpg` : photographie IAA d'une Elantra SEL Sport 2025 sur pont, avant et début du tunnel. Même année/génération, mais finition différente de SE.
- `cn7_front_underbody_skidplate_reference.jpg` : vue frontale atelier d'une Elantra CN7 2021–2026 avec plaque de protection/accessoire ; éclaire le sous-châssis, le carter et les roues avant mais masque une partie du dessous.
- `cn7_front_underbody_workshop_reference.jpg` : vue atelier du train avant CN7 avec deux roues avant et sous-châssis visibles ; année/finition précises non confirmées.
- `2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg` : extrait de la figure 21 du rapport NHTSA 2021 Elantra SEL, montrant le réservoir, la sangle et les écrans thermiques arrière/centraux.
- `nhtsa_2021_elantra_sel_fuel_system_test_report.pdf` : rapport source téléchargé (33 pages).
- `underbody_reference_contact_sheet.jpg` : planche comparative des quatre images.
- `reference_catalog.json` et `README.md` : provenance, véhicule, zone, usage permis et limites.

### Recherche spécifique finition SE 2025
- Copart lot 70725496 : fiche identifiée comme 2025 Hyundai Elantra SE ; la page annonce une galerie « Undercarriage (1) ». Référence : https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south
- L'original de la photo de cette catégorie n'a pas pu être récupéré via l'accès automatisé ; une miniature renvoie une image générique `no_photo`. La fiche reste conservée dans le catalogue comme preuve de disponibilité d'une photo d'inspection exacte SE, mais aucun pixel de cette photo n'est intégré au modèle.

### Conséquence pour la calibration
- Aucune des images disponibles ne montre les quatre centres de roues dans une vue sous caisse assez orthogonale pour calibrer toute la longueur. Elles ne sont donc pas passées dans `underbody_photo_calibrator.py`.
- Les photos partielles peuvent étayer la reconnaissance qualitative des composants, pas des mesures métriques. L'image SEL Sport 2025 ne doit pas être confondue avec une SE ; l'image NHTSA est une SEL 2021 et ne confirme pas les positions de la finition SE 2025.
- Pas de cotes nouvelles extraites des photos. La géométrie détaillée v1 demeure hypothétique jusqu'à obtention d'un plan coté ou d'une source de photogrammétrie complète.


## 2026-12-09 — Correspondance photo ↔ CAO du soubassement v1

### Sources visuelles annotées
- La photo IAAI d'une Elantra SEL Sport 2025 a été annotée pour montrer les protections sous moteur, le groupe moteur/transmission, la structure transversale avant et la portion visible de l'échappement/écran thermique.
- La photo atelier CN7 a été annotée pour les roues avant, les bras inférieurs et la zone du sous-châssis.
- La figure 21 du rapport NHTSA 2021 Elantra SEL a été annotée pour le réservoir, l'écran thermique adjacent et la conduite visible.
- Annotations dans `assets/references/underbody_photos/annotated/`; planche annotée `underbody_annotated_evidence_board.jpg`; comparaison photos + CAO `underbody_photo_to_cad_comparison_v1.jpg`.

### Matrice d'évidence
- Créateur : `cad/vehicle/annotate_underbody_reference_photos.py`.
- Traçabilité machine-readable : `cad/vehicle/underbody_photo_component_evidence_v1.json`.
- 25 identifiants de composants mappés ; 22 ont une référence de zone photo, 3 restent documentés par manuel/service uniquement.
- Le rapport `cad/robot/underbody_component_collision_report_v1.json` inclut désormais les références photo, les sources d'identification, la classe d'évidence et `geometry_recalibrated_from_photos=false` pour chaque élément.
- La photo apporte une preuve de zone/famille ; le manuel service confirme le nom et la séparation des organes. Cela évite d'identifier un silencieux ou une crémaillère uniquement à partir d'une perspective globale.

### Impact sur la CAO
- Aucun point, rayon, diamètre ou hauteur n'a été recalé depuis les photos : elles ne sont ni orthogonales, ni calibrées sur les quatre centres de roues.
- Les coordonnées du modèle v1 restent inchangées. Cette étape améliore la traçabilité et la cohérence qualitative, pas la précision métrique.
- Les priorités de relevé restent les protections et le sous-châssis avant, puis la ligne et les écrans thermiques du tunnel central.


## 2026-12-09 — Matrice OEM variante 2025 Elantra SE 2.0L et scène v1.1

### Compatibilité des pièces
- Fichier de référence : `cad/vehicle/oem_fitment_2025_elantra_se_2.0_na.json` + export CSV ; 25 composants mappés.
- Cross-member avant 62405-AA100 : catalogué pour 2.0L, sans suspension arrière multibras, sans N.
- Bras inférieurs complets 54500-AA100 (LH) et 54501-AA100 (RH) : catalogue confirme la configuration avec essieu arrière torsion à partir de 08/2023. Les tubes CAO sont une décomposition illustrative de chaque bras complet.
- Essieu arrière torsion complet 55101-AAHY0 : Elantra torsion axle, production à partir du 07/08/2023, années modèle 2024–2026.
- Exhaust 2.0L NA : front pipe 28610-AA400 (restriction Korea-built), center assembly 28600-AA600 avec option catalyseur arrière ou 28650-AA600 sans cette option, rear muffler 28710-AA600 (restriction Korea-built).
- Heat shields 28793-AA000 central et 28795-AA000 arrière sont répertoriés pour 2.0L sans turbo. Shield avant 28788-BY000 est listé pour hybride 1.6L ou 2.0L turbo, non confirmé pour la cible 2.0L atmosphérique.
- Under-covers 84217-AA000 (LH) et 84227-AA000 (RH) comportent une restriction Korea-built ; l'usine de production de la voiture de référence US n'est pas connue.
- La fiche consultée ne confirme pas un front muffler / catalytic converter séparé pour l'extraction 2.0L NA ; les volumes CAO restent illustratifs/filigranés.
- Nomenclature des 25 composants : 12 variant_fitment_confirmed, 4 plant_restriction_unresolved, 4 emissions_option_unresolved, 1 service_topology_only, 1 component_family_confirmed_no_exact_sku, 1 visual_assumption_only, 1 not_separately_confirmed, 1 not_supported_for_target_variant.

### Scène v1.1 à confiance visuelle
- `cad/vehicle/build_underbody_component_scene_v1.py` charge la matrice OEM et la traçabilité photo.
- Opaque : variante 2.0L confirmée ; translucide : usine/émissions ou famille à préciser ; filaire/très transparent : pièce non confirmée comme pièce séparée ou non supportée pour la cible.
- Export : `cad/robot/vehicle_underbody_components_v1_1.gltf`, `cad/robot/underbody_component_collision_report_v1_1.json`, rendus iso/top/side sous `assets/renders/vehicle_underbody_components_v1_1_*.png`.
- La géométrie n'a pas changé : seules les propriétés visuelles et les métadonnées ont été enrichies. Les valeurs XYZ, sections et hauteurs restent des hypothèses.
- Le viewer `cad/view_model.py` inclut `underbody-components-oem`.

### Décisions ouvertes
- L'usine d'assemblage / VIN exact de l'exemplaire de référence doit déterminer si les références Korea-built s'appliquent.
- Le code d'émissions / option catalyseur arrière doit départager 28600-AA600 vs 28650-AA600.
- Les catalogues OEM ne fournissent pas les cotes d'installation ; aucune position ou hauteur n'a été recalibrée à partir des numéros de pièce.


### Vérification de la scène OEM v1.1
- Générateur exécuté après préparation préalable des métadonnées : la première exécution avait calculé les compteurs avant l'enrichissement des objets ; l'ordre a été corrigé et la seconde génération a réussi.
- Le glTF exporté est valide en version 2.0, avec 152 maillages / 152 matériaux et alpha de 0,12 à 1,00 sur huit niveaux distincts.
- Trois rendus 1440 × 1000 px validés ; rapport JSON contient 25 composants, références OEM et photo, sans recalage géométrique.
- La planche photo/CAO a été reconstruite en `underbody_photo_to_cad_comparison_v1_1.jpg` à partir de la nouvelle scène OEM.
- Résultats AABB identiques : 14 recouvrements XY, 0 intersection AABB calculée avec les géométries hypothétiques. Le statut de compatibilité réelle reste non validé.


## 2026-12-09 — Deux variantes conceptuelles d'échappement v1

### Clarification des références
- Hyundai OEM Parts Direct (SE 2.0L 2025) décrit 28600-AA600 avec catalyseur arrière / SULEV et 28650-AA600 sans catalyseur arrière ; cette fiche indique aussi que 28650 est inclus avec le silencieux central.
- HyundaiPartsDeal identifie 28650-AA600 comme Center Muffler Assembly pour Elantra 2024–2026 et 28600-AA600 comme Center Muffler Complete. Son listing 2025 associe 28650-AA600 au 2.0L NU PE MPI / LEV-3 SULEV 30.
- Cette relation de nomenclature n'est donc pas complètement résolue ; les deux branches ont été gardées comme hypothèses de design en attendant VIN/code d'émissions/EPC.

### Modélisation séparée
- Script : cad/vehicle/build_exhaust_option_variants.py.
- Branche 28600-AA600 / avec rear catalyst : 25 composants communs + un canister magenta optionnel + deux segments de conduite pour le contourner (27).
- Branche 28650-AA600 / sans rear catalyst : 25 composants communs, sans canister optionnel (25).
- Le canister magenta est placé à X=-1110, Y=0, Z=230 mm, enveloppe 280×144×110 mm ; ces coordonnées et dimensions sont hypothétiques. Deux raccords sont également hypothétiques ; aucun diamètre/point d'attache OEM n'a été fourni.
- Exports glTF : vehicle_exhaust_with_rear_cat_v1.gltf et vehicle_exhaust_without_rear_cat_v1.gltf.
- Rapports : exhaust_variant_with_rear_cat_report_v1.json, exhaust_variant_without_rear_cat_report_v1.json, index exhaust_variants_index_v1.json.
- Rendus : 6 vues iso/top/side ; planche de comparaison assets/references/exhaust_variants/exhaust_variants_comparison_v1.jpg.
- Mise en évidence du canister optionnel par couleur magenta + légende ; la vue de dessus rend la différence visible.
- Contrôle sous hypothèses : avec rear cat, 16 overlaps XY / 0 AABB 3D ; sans rear cat, 14 overlaps XY / 0 AABB. Écart vertical global nominal reste 29,7 mm. Ces contrôles ne valident pas le véhicule réel.

### Viewer et documentation
- Ajout des modes exhaust-with-rear-cat et exhaust-without-rear-cat à cad/view_model.py.
- README, étude de soubassement et matrice OEM étendus avec l'ambiguïté de catalogue. Aucune cote OEM d'installation inventée.


### Vérification finale et visualisation des variantes d'échappement
- Les deux exports glTF sont distincts et valides en version 2.0 :
  - avec rear catalyst : 154 maillages / 154 matériaux ;
  - sans rear catalyst : 152 maillages / 152 matériaux.
- Six rendus PNG vérifiés (isométrique, dessus, côté pour chaque variante).
- La planche de comparaison a été mise à jour avec le canister optionnel magenta et une note explicite sur le statut hypothétique.
- Contrôle de séparation : le canister arrière et les deux raccordements n'existent que dans la branche avec catalyseur ; le segment central arrière continu n'y est remplacé que dans cette branche.
- Les rapports confirment 16 recouvrements planimétriques pour la branche avec catalyseur et 14 pour celle sans catalyseur ; aucune intersection AABB 3D sous les coordonnées hypothétiques.
- Viewer exhaust-with-rear-cat et planche comparative ouverts sur le PC. exhaust-without-rear-cat est accessible comme seconde option du viewer.
- git diff --check OK ; journal local ignoré. Aucun commit/push.


## 2026-12-09 — Comparaison des deux échappements avec les robots et enveloppe union

### Méthode
- Script : `cad/vehicle/compare_exhaust_robot_clearance.py`.
- Chargement des deux scénarios géométriques précédents : 27 composants pour la branche avec catalyseur arrière ; 25 sans catalyseur arrière.
- Pour chaque robot (avant X=+1360 mm, arrière X=-1360 mm), test d'intersection planimétrique XY et de distance verticale AABB à partir des coordonnées de composants actuellement supposées.
- Deux trajectoires d'entrée longitudinales ont également été estimées : depuis X=+2800 mm vers l'essieu avant et depuis X=-2800 mm vers l'essieu arrière.
- Génération d'une enveloppe union conservative avec toutes les formes des deux variantes, même si certaines conduites sont alternatives et ne coexistent pas sur la voiture réelle.

### Résultats
- Avec catalyseur arrière : avant 9 recouvrements XY / jeu AABB minimal 37 mm ; arrière 7 / 38 mm.
- Sans catalyseur arrière : avant 9 / 37 mm ; arrière 5 / 38 mm.
- Enveloppe union : 28 composants ; avant 9 / 37 mm ; arrière 8 / 38 mm.
- La zone la plus contraignante est l'avant : cross-member arrière du sous-châssis (Zmin supposé 147 mm, robot Zmax 110 mm, gap AABB 37 mm), suivi du tuyau avant d'échappement (gap 38 mm).
- À l'arrière : raccordement du catalyseur optionnel (gap 38 mm) dans la variante avec cat ; conduite centrale arrière (gap 38 mm) dans la variante sans cat.
- Les trajectoires rectilignes X reprennent les mêmes ensembles d'interactions dans le proxy courant : 9/7, 9/5 et union 9/8.
- Aucun AABB 3D ne s'intersecte sous ces coordonnées supposées. Cela ne prouve pas la compatibilité physique.

### Décision de conception
- La variante avec catalyseur arrière est plus encombrée en projection côté robot arrière, mais le minimum de jeu AABB est identique aux deux variantes.
- Utiliser l'union des deux conduites comme enveloppe d'exclusion temporaire.
- Conserver la hauteur robot 110 mm ; la garde au sol minimale globale Hyundai 139,7 mm n'offre que 29,7 mm de marge brute, sans tolérances ni réserve dynamique calculée.
- Priorité de conception : sous-châssis avant et tuyau d'échappement avant ; ensuite raccordements arrière et traverse de torsion.

### Exports
- `cad/robot/exhaust_robot_clearance_comparison_v1.json` et `.csv`.
- `cad/robot/vehicle_exhaust_conservative_union_v1.gltf`.
- Rendus `assets/renders/vehicle_exhaust_conservative_union_{iso,top,side}_v1.png`.
- Planche `assets/references/exhaust_variants/exhaust_robot_clearance_comparison_v1.jpg`.
- Mode de visualisation `exhaust-conservative-union` ajouté à `cad/view_model.py`.

## 2026-12-09 — Conception du robot compact split-frame v2

- Nouvelle architecture : deux longerons latéraux, tunnel central de 216 mm, traverses aux extrémités et quatre bras repliés longitudinalement.
- Enveloppe issue des bornes de pièces : 620 × 384 × 90 mm ; STL relu avec VTK : X −310…+310, Y −192…+192, Z 0…90 mm.
- Comparaison v1 → v2 : longueur −31,11 %, largeur −16,52 %, hauteur −18,18 %. La marge brute globale (139,7 − hauteur robot) passe de 29,7 à 49,7 mm, sans preuve de passage réel.
- Quatre roues motrices de diamètre 90 mm × 44 mm de largeur ; compromis de franchissement et couple non dimensionné.
- Quatre bras et patins rangés dans l'enveloppe. En déploiement, ils pivotent latéralement vers les flancs intérieurs des pneus. Quatre supports de charnière ajoutés entre les pivots et les longerons.

### Débogage et contrôles
- Première exécution : erreur de clé dans l'export CSV ; corrigée vers le niveau de dictionnaire approprié.
- Contrôle d'enveloppe : 8 mm d'écart entre largeur déclarée et maillage ; centres roues/moyeux recalculés, enveloppe dérivée des AABB et vérifiée à 384 mm.
- Correction de la transformation VTK des cylindres Z : matrice rigide explicite rotation + translation pour les charnières et vis.
- Contrôle interne final : 50 paires AABB positives classées comme assemblages intentionnels, 0 paire non classifiée.
- Export STL rétracté relu : bornes exactes [-310, 310, -192, 192, 0, 90].
- glTF 2.0 et 7 PNG vérifiés (rétracté iso/top/side, déployé iso, système, dégagement, comparaison v1/v2).
- Interactions sous caisse : avant 9 zones v1 → 7 v2, jeu AABB min v2 65 mm ; arrière 8 → 6, jeu AABB min 75 mm. 0 intersection AABB 3D sous hypothèses.
- Trajectoires d'entrée rectilignes : 8 zones avant, 7 arrière, jeu AABB min supposé 58 mm, 0 AABB 3D calculé.
- Limites : composants sous caisse et hauteurs Z non mesurés ; garde au sol globale non uniforme ; tests AABB non booléens ; charge/couple/stabilité et contact pneu non validés.

### Livrables
- Script principal cad/robot/build_robot_compact_v2.py.
- Rapport cad/robot/robot_compact_v2_validation.json.
- STL parking_robot_compact_v2_retracted.stl.
- glTF rétracté, déployé, système et dégagement ; rendus sous assets/renders/.
- Planche assets/renders/parking_robot_v1_v2_comparison.png.
- Viewer enrichi avec modes robot-compact-v2, robot-compact-v2-deployed, system-compact-v2 et clearance-compact-v2.


## 2026-12-09 — Mécanisme de levage sous bande de roulement v1

### Décision d'architecture
- Remplacement du principe de serrage des flancs par un soutien sous la bande de roulement : deux bras par pneu, trois rouleaux par bras.
- Chaque roue reçoit une cassette de levage : chariot à rouleaux, coin de 8°, deux vis TR24×5 synchronisées par arbre, butée articulée et broche de verrouillage indépendante.
- Quatre cassettes sur le véhicule (deux robots), huit bras, 24 rouleaux, huit vis de levage, quatre moteurs de levage et quatre moteurs de déploiement.
- Principe de bras/rouleaux/butée inspiré du brevet Hyundai WIA WO2026089261A1 ; l'étage de coin vertical est une proposition conceptuelle distincte.

### Dimensionnement de scénario
- Hypothèse : véhicule 1 600 kg, avant/arrière 60/40, facteur dynamique 1,5, partage 60/40 sur les deux bras du pneu.
- Charge avant de calcul par roue 7,063 kN ; bras le plus chargé 4,238 kN ; charge arrière par roue 4,709 kN.
- Bras équivalent 70×45 mm en acier S355, portée 668 mm : flexion 119,8 MPa, flèche 3,77 mm, ratio limite élastique/contrainte 2,96. Ce calcul ne représente pas le télescopique réel et n'inclut pas trous, soudures, fatigue, instabilités locales ni assemblages.
- Course verticale 40 mm ; coin 8° ; translation théorique 284,6 mm ; effort horizontal par coin 1,404 kN avec allowance.
- Vis TR24×5 : couple estimé 3,42 N·m par vis et 6,85 N·m par cassette. Avec réducteur 20:1 / rendement supposé 0,80, couple moteur requis théorique 0,428 N·m ; cible provisoire 0,75 N·m à l'arbre moteur avant réducteur.
- Filet auto-freinant uniquement sous hypothèse de coefficient de frottement 0,12 ; verrou mécanique indépendant conservé.
- Rouleaux diamètre 30 mm, broches 15 mm, charge par rouleau 1,413 kN, cisaillement double de broche 15 mm ~8 MPa ; matage/flexion/roulements/contact pneu non vérifiés.

### Corrections d'assemblage / visualisation
- Première planche montrait par erreur les bras déployés dans l'état stowed ; add_module_scene a été corrigé pour montrer les bras rangés séparément, le pneu restant à côté.
- Le chariot initial avait une boîte volumique trop basse, dont la borne inférieure passait sous le sol. Remplacée par deux traverses en échelle, six oreilles de paliers et trois rouleaux ; guides et verrou mécanique représentés séparément.
- Le coin est désormais dessiné sous le bord extérieur du chariot ; le point haut du coin (Z=44 mm) coïncide avec la face inférieure du chariot en position levée. Les écrous de vis ont été remontés au-dessus du plan du sol.
- La course de coin demeure longue : 284,6 mm ; l'encombrement mobile avec le bras de 668 mm doit être vérifié.
- Export glTF : module déployé 79 maillages, levé 86, système deux robots/quatre pneus 333 maillages. Rendus PNG vérifiés.
- Dessin technique schématique assets/technical-drawings/04-tire-lifting-mechanism-v1.svg créé et XML valide.
- Viewer complété avec modes wheel-lift-module-deployed, wheel-lift-module-raised, wheel-lift-system.
- Les limites (masse, partage charge, matériaux, friction, fatigue, soudures, contact pneu, stabilité et simulation dynamique) sont explicitées dans docs/mechanical-design/wheel-lift-mechanism-design.md.

## 2026-12-10 — Supervision et séquence de levage v1
- Ajout de `src/control/lift_supervisor.py` : automate IDLE → DEPLOY → CONTACT → LIFT → VERIFY → LOCK → READY, avec arrêt sur surcharge, arrêt d'urgence et désynchronisation. Les quatre cassettes sont coordonnées; les deux bras et vis de chaque cassette sont traités comme un axe mécaniquement appairé.
- Ajout de `simulation/models/lift_sequence_model.py` : simulation cinématique déterministe à pas de 0,1 s, levée cible 40 mm, vitesse imposée 5 mm/s, tolérance inter-cassettes 1 mm, vérification des charges et confirmation des quatre verrous.
- Résultat nominal attendu : READY, 12,0 s, dispersion de hauteur nulle dans ce modèle; déplacement permis seulement après confirmation des quatre verrous.
- Tests d'interverrouillage : déplacement sans verrou refusé; écart de hauteur de 2,5 mm déclenche FAULT et retire l'autorisation.
- Limites : pas de dynamique multibody, contact pneu/rouleau, déformation, frottement calculé, contraintes structurelles ni temps réel matériel. Charges et vitesses sont des entrées imposées. Ce résultat ne vaut pas certification de sécurité.

## 2026-12-10 — Animation cinématique 3D et correction du contact pneu/bras
- Créé `simulation/models/animate_tire_lift_v1.py` : animation VTK de deux robots et quatre cassettes, 53 images, 13 s simulées; séquence DEPLOY (3 s), CONTACT (0,5 s), LIFT (40 mm à 5 mm/s), LOCK (0,8 s), READY.
- Une première revue de storyboard a révélé que le bras animé (sommet Z=36 mm) chevauchait de 3,44 mm le profil inférieur du pneu à X=±140 mm (`z=32,56 mm`). Le générateur CAD statique précédent (sommet Z=34 mm) présentait aussi un chevauchement de 1,44 mm.
- Correction : déplacement des lignes d'appui à X=±220 mm. Le profil du pneu y est à Z=88,67 mm; la marge verticale du bras animé devient environ 52,7 mm. Le générateur de mécanisme statique et l'animation ont été synchronisés puis régénérés.
- Résultat cinématique : 4 modules, levée max 40 mm, état final READY et quatre verrous engagés dans le modèle idéal.
- Limites explicites : enveloppe voiture simplifiée, absence de solveur contact/collision/dynamique, déformation pneu/suspension/jeux et asymétrie moteurs non simulés. La séquence ne constitue pas une validation physique ou de sécurité.
- Précision d'intégration : le script d'animation contient encore son propre profil temporel (aligné sur l'automate nominal); il n'appelle pas directement `LiftSupervisor`. L'intégration directe du contrôleur et du moteur de rendu reste à réaliser.

## 2026-12-10 — Surveillance en cours de levage et injection de défauts v1
- Renforcé LiftSupervisor : validité des capteurs, plage de hauteur plausible, limite de vitesse de mesure, surveillance de contact et de charge, écart entre cassettes pendant le levage, watchdog individuel d'absence de progression (0,6 s), perte de verrou détectée même après READY.
- Politique FAULT : retrait de drive_permit, arrêt des quatre axes, freins de maintien commandés, maintien des demandes de verrouillage déjà engagées (ne pas libérer un verrou dans le chemin de défaut).
- Scénarios exécutés au pas 0,1 s : nominal READY à 12,5 s; FL ralenti (2 vs 5 mm/s) -> désynchronisation 1,2 mm à 3,9 s; FR bloqué avec axes pairs à 5 mm/s -> écart 1,5 mm à 3,8 s; FR bloqué avec axes pairs à 1 mm/s -> watchdog FR à 4,1 s avec écart 0,6 mm; capteur FR invalidé -> défaut à 3,6 s; saut de mesure FR 8 mm/0,1 s -> défaut à 3,6 s; perte du signal verrou RR après READY -> défaut et drive interdit.
- Les scénarios de faute confirment drive_permit=false, stop=true sur les quatre axes et freins de maintien actifs. Graphe assets/renders/lift_fault_injection_v1.png.
- Limites : modèle déterministe, pas hardware-in-the-loop ni multibody/contact. Les seuils restent provisoires. L'animation cinématique n'est pas encore appelée directement par LiftSupervisor.

## 2026-12-10 — Boucle fermée contrôleur → positions 3D v1
- Créé simulation/models/controller_driven_3d_v1.py. À chaque pas de 0,1 s, la plante simulée met à jour le même objet Sensors transmis à LiftSupervisor.update(); VTK rend ensuite les quatre hauteurs, les verrous, l'état, drive_permit et les ordres stop/frein à partir de ces mêmes données.
- Sept cas exécutés : nominal READY à 12,4 s; FL lent FAULT à 3,8 s (écart 1,2 mm); FR bloqué FAULT à 3,7 s (écart 1,5 mm); FR bloqué avec les autres axes lents FAULT à 4,0 s par watchdog; capteur invalide FR à 3,5 s; saut de capteur FR à 3,5 s; perte du signal verrou RR après READY à 12,6 s.
- Chaque scénario FAULT confirme arrêt des quatre axes, freins de maintien commandés et drive_permit=false. Tous les sept scénarios passent les assertions. Sorties : sept GIF, galerie, courbe d'écart, chronologie CSV et résumé JSON.
- La visualisation est pilotée par l'état/les mesures de la boucle, plus par une timeline autonome. Limites : plante déterministe, pas solveur de contact/collision/dynamique/suspension, pas hardware-in-the-loop. Carrosserie transparente simplifiée.


## 2026-12-10 — Première simulation multibody MuJoCo (quart de véhicule) v1
- Moteur sélectionné après inventaire du PC : MuJoCo 4.1.0, bindings officiels Python. Installation dans /home/richnel/.venvs/vehicle-parking-robot-mujoco, sans modifier Python global; mujoco-core, PyOpenGL et GLFW.
- Créé simulation/models/quarter_car_lift_mujoco_v1.py et le MJCF généré. Le modèle comprend sol/gravité, caisse équivalente 400 kg (heave vertical), suspension glissière + ressort 60 kN/m + amortisseur, roue rigide 18 kg, porte-moyeu 2 kg, chariot de levage et six rouleaux tournants.
- Géométrie de contact exacte : patch pneu à X=±220 mm; centres de rouleaux à X=±230,3 mm et Z=77,77 mm. Axes des rouleaux parallèles à l'axe de roue Y. Les générateurs statiques et cinématiques ont été alignés sur cette orientation et cette tangence.
- Un premier gain de position de 220 kN/m ne levait que 20,5 mm. Avec kp=5 MN/m et kv=9 kN·s/m, résultat final 39,144 mm sur 40 mm commandés; roue +39,113 mm et caisse +39,105 mm.
- Fin de calcul : 6 contacts rouleau–pneu, 0 contact pneu–sol. Normales cumulées 5 717,83 N; composante verticale 4 120,56 N vs poids soutenu prévu (400 kg + 18 kg + 2 kg) 4 120,2 N; erreur 0,36 N. Effort max actionneur 4 330,97 N.
- Cinq contrôles automatiques réussis : course ≥39 mm, 6 contacts conservés, pneu décollé du sol, suivi roue/chariot <2 mm, bilan vertical <50 N.
- Limites : un seul coin, pneu rigide cylindrique, suspension 1 DDL vertical, caisse sans pitch/roll, chariot vertical équivalent (cale/vis non résolues), pas de stress/fatigue/pression caoutchouc/verrou. Ce n'est pas une validation du véhicule réel.


## 2026-12-10 — Efforts individuels des six rouleaux
- Ajout de six canaux individuels de force normale et du nombre de contacts par rouleau dans le CSV MuJoCo.
- Fin de levage : 952,97 N par rouleau, 1 contact actif par rouleau, spread calculé0N dans le cas idéal symétrique. La somme normale vaut5717,83N; sa composante verticale équilibre le poids modélisé à0,36N.
- Ajout du graphe assets/renders/quarter_car_individual_roller_loads_mujoco_v1.png. La répartition uniforme découle de la symétrie rigide, elle ne prédit pas la distribution réelle sur un pneu déformable.
- Documentation du mécanisme et README actualisés.


## 2026-12-10 — Simulation MuJoCo TR24×5 + cale 8° v1
- Créé et exécuté le modèle de cale 8°, deux vis TR24×5 commandées indépendamment à référence égale, galets suiveurs, chariot à six rouleaux, charge roue rigide de 420 kg, goupille/contraintes idéalisées.
- Séquence 23 s : repos, montée 8 s, insertion goupille 1,5 s, maintien 1 s avec perturbation inverse 150 N par cale, retrait, descente 8 s, repos.
- Résultats : course cale au verrou 284,608 mm; chariot max 39,824 mm; six contacts pneu–rouleaux; zéro contact sol en position haute; dérive verrou 0,0068 mm; retour chariot −0,005 mm, roue à 0,402 mm du sol de référence. Neuf contrôles automatiques PASS.
- Vitesse moyenne vis corrigée 426,92 tr/min (56,923 tours sur 8 s). Correction des formules de conversion tr/min et puissance.
- Alerte dimensionnante : couple actionneur moyen 22,395 N·m/vis (pic 32,916), couple filetage corrigé 59,666 N·m/vis; calcul statique indépendant 1,102 N·m/vis (force horizontale 520 N/cale), ratio 20,31. Écart non résolu : couple/puissance MuJoCo diagnostiques, interdits pour sélectionner un moteur.
- Limites : filets non maillés, vis synchronisées par consigne mais non liées par arbre, goupille placeholder 225 mm et verrouillage par égalités idéales, pas de cisaillement/flexion, pneu rigide, charge supposée 420 kg.
- Rendu MuJoCo 15 images et GIF, graphiques course/couple, storyboard; documentation et README mis à jour.


## 2026-12-10 — Audit et correction du couple TR24×5, modèle MuJoCo v3
- Diagnostic v1 : cales centrées à Y=±75 mm (largeur70 mm) et suiveurs à Y=±75 mm ; le pneu couvre Y=±97,5 mm. Contacts pneu–cale pénétrant jusqu'à57,5 mm, suiveur–pneu37,5 mm, forces normales de contact jusqu'à1,13 MN. Les 22,395 N·m/vis de v1 sont non physiques.
- V2 : pistes déplacées à Y=±140 mm. Le bord intérieur est à±105 mm, donc7,5 mm hors du flanc du pneu. Ajout d'un test qui compte les collisions interdites pneu–cale, pneu–suiveur et rouleau–cale ; zéro contact sur les23s simulées.
- Deuxième erreur corrigée : actuator_force était la sortie du contrôleur de position/vitesse, pas le couple de charge transmis par la vis. Le modèle v3 relève la réaction au joint de vis via qfrc_constraint, puis applique séparément le multiplicateur analytique de frottement de filetage.
- Troisième erreur corrigée : le calcul statique appliquait μ=0,12 comme frottement de glissement à un galet qui roule sur la rampe. Le calcul indépendant utilise la composante idéale Fh=Fv·tan(8°), puis le frottement de filetage est appliqué dans la formule TR24×5.
- Le ressort vertical 50kN/m attaché au corps roue a été retiré en v3, car le scénario porte une charge rigide de420kg et ne modélise pas la suspension.
- Résultats v3 : 10/10 contrôles PASS ; max chariot39,879mm ; course verrou284,610mm ; six contacts pneu–rouleaux ; zéro contact pneu–sol en position haute ; zéro interférence ; dérive sous150N/cale0,0048mm ; retour roue−0,003mm.
- Couple : réaction de charge idéale moyenne0,262N·m/vis ; correction filetage×2,664 =>0,699N·m/vis ; estimation statique indépendante0,639N·m/vis ; rapport1,09 (écart9%). Puissance mécanique moyenne estimée paire62,5W à426,92tr/min. Effort moyen du contrôleur1,162N·m/vis conservé comme diagnostic mais exclu du dimensionnement.
- Créé simulation/models/wedge_screw_tr24_mujoco_v3.py, MJCF, CSV461lignes, JSON,15images/GIF, graphes et docs/mechanical-design/tr24x5-wedge-mujoco-v3-audit.md. README et document mécanique actualisés ; v1 marquée comme historique invalidé.
- Limites non levées : filetage idéal corrigé analytiquement, pas d'arbre commun, goupille placeholder et verrouillage par contraintes idéales, pneus/pièces rigides, pas de calcul structurel ni de sélection moteur/réducteur. Pas de commit/push.


## 2026-12-10 — Pré-dimensionnement moteur/réducteur TR24×5 v1
- Base : une cassette de roue, deux vis, couple filetage corrigé moyen 0,699 N·m et pic 0,764 N·m/vis ; course 284,615 mm ; 56,923 tours sur 8 s ; vitesse moyenne 426,92 tr/min et pointe 640,38 tr/min sous profil smoothstep.
- Inertie vis issue du MJCF 0,006 kg·m² ; accélération profil max 33,53 rad/s² => couple inertiel 0,201 N·m/vis. Somme conservative pic 0,965 N·m/vis.
- Facteur de service provisoire 2, rendement global transmission 0,85 ; couple design sortie paire 3,861 N·m ; enveloppe conservatrice puissance moteur 305 W.
- Balayage rapports 2:1 à 5:1. Option de travail 2:1 : moteur moyenne 854 tr/min, pointe 1 281 tr/min, couple requis 2,27 N·m ; classe candidate 500 W/1 500 tr/min (3,18 N·m nominal), marge nominale 40 % au régime et couple visés ; sortie viser 5 N·m et 650 tr/min.
- Découverte importante : damping vis MJCF 0,02 N·m·s/rad équivaut 0,894 N·m moyen et 1,341 N·m pic par vis. C'est un paramètre non calibré ; s'il était physique, couple design sortie 8,421 N·m et puissance enveloppe 664 W. Sensibilité séparée, ne pas l'accepter comme perte réelle sans mesure.
- Créé simulation/models/motor_gearbox_sizing_v1.py, JSON, CSV balayage rapports, graphe et docs/mechanical-design/motor-gearbox-sizing-v1.md. Option 2:1 + classe 500 W/1 500 tr/min retenue comme cible provisoire seulement.
- Limites : rendement 85 % et facteur 2 hypothèses, pertes de palier/guide et inerties transmission inconnues, cycle de service et bus batterie non confirmés, aucune référence commerciale choisie. Pas de commit/push.


## 2026-12-10 — Sensibilité pertes mécaniques et cycle de service v1
- Inspection MJCF : damping vis 0,02 N·m·s/rad non calibré ; damping cale 2 N·s/m ; frictionloss cale 5 N ; damping galets suiveurs et rouleaux porteurs 0,015 N·m·s/rad. Ces coefficients sont paramètres de simulation, pas mesures de frottement.
- Créé mechanical_loss_duty_sweep_v1.py et balayage 35 cas : damping vis 0 à 0,02 N·m·s/rad ; 1 à 40 cycles/h ; cycle supposé 8 s montée + 8 s descente + 7 s maintien/repos.
- Pour c=0, couple pic conservateur 0,965 N·m/vis, couple design sortie paire SF2=3,86 N·m, couple moteur pointe 2,27 N·m et enveloppe de puissance ~305 W à 2:1/η85%.
- Pour c=0,02, couple pic conservateur 2,306 N·m/vis, couple design sortie paire 9,225 N·m, couple moteur pointe 5,43 N·m et enveloppe de puissance ~728 W. Cette valeur reste une sensibilité, non une perte réelle mesurée.
- À 10 cycles/h, temps actif hypothétique 4,44 % ; couple RMS simplifié estimé 0,173 N·m (c=0) à 0,407 N·m (c=0,02). À 40 cycles/h : 0,347 à 0,815 N·m. Hypothèse moteur désactivé pendant verrouillage/attente ; descente approximée, pas de modèle thermique certifié.
- Créé docs/mechanical-design/mechanical-loss-duty-qualification-v1.md et résultats JSON/CSV (35 lignes). Aucun moteur commercial validé ; nécessité de mesurer frottement de démarrage/rotation, pertes de guidage/roulements, définir usage et vérifier courbes thermiques constructeur. Pas de commit/push.


## 2026-12-10 — Protocole de caractérisation expérimentale VP-TEST-01
- Rédigé docs/mechanical-design/mechanical-loss-test-protocol-v1.md : banc vis–écrou, mesure séparée traînée paliers/joints, vis–écrou sans charge, sous charge axiale, guidages de cale et cycle thermique/endurance.
- Défini les niveaux de mesure, vitesses 50–640 tr/min, efforts axiaux proposés sous réserve de validation, trois répétitions, mesures des couples démarrage/stabilisé/pic, force guidage et température. Interlocks et sécurisation de banc explicités ; aucun essai réel déclaré effectué.
- Créé les modèles CSV vides screw_friction_measurements_template_v1.csv et guide_friction_measurements_template_v1.csv.
- Créé simulation/models/analyze_mechanical_loss_tests_v1.py : regroupement moyenne/écart-type/max, correction traînée paliers uniquement pour correspondance exacte configuration-vitesse-sens, calcul de μ apparent optionnel seulement avec diamètre moyen mesuré.
- README et journaux actualisés. Aucun moteur commercial choisi, aucun résultat expérimental inventé. Pas de commit/push.

- Validation complémentaire de l'analyseur : cas synthétiques non conservés dans les CSV ; l'outil retrouve μ=0,12 en montée et en descente après soustraction du baseline de palier. Les CSV ont été restaurés à l'état vierge et le JSON final est bien awaiting_measurements. py_compile et git diff --check passent.


## 2026-12-10 — Cadrage de la démonstration complète et feuille de route
- Créé docs/PROJECT_ROADMAP_COMPLETE_DEMONSTRATION_V1.md (287 lignes) : vision de la démonstration, état des sous-systèmes déjà simulés, phases 0 à 10, critères de fin, architecture technique proposée, décisions ouvertes, règles de crédibilité et définition du résultat prêt à présenter.
- Créé docs/DEMO_STORYBOARD_V1.md (159 lignes) : parking avec une place étroite, tentative conventionnelle et contact illustratif à très faible vitesse, reset, conducteur qui sort, deux plateformes (une par essieu dans l'architecture de travail), insertion sous le véhicule, vue caméra dessous, prise/levage des pneus, perception/localisation, transport, évitement piéton, dépose et plans caméra.
- Créé docs/project-task-register-v1.csv : registre opérationnel avec 67 tâches environ, statuts DONE/PARTIAL/TODO/BLOCKED/FUTURE_PHYSICAL, priorités, dépendances et livrables attendus.
- Le plan distingue les sous-systèmes déjà simulés de l'intégration 3D non commencée ; la locomotion des plateformes et les corridors de passage sous le véhicule restent des décisions/prérequis.
- La cible immédiate est la démonstration numérique destinée à présenter le projet. Les mesures, l'achat de matériel et la validation physique sont une phase future, pas un prérequis pour poursuivre la scène virtuelle.
- README mis à jour. Aucun commit ni push.

## 2026-12-10 — Séparation des stacks logicielles

- Audit du dépôt : les répertoires `src/control`, `src/coordination`, `src/navigation`,
  `src/perception`, `cad/` et `simulation/` existaient déjà, mais aucune frontière de
  dépendances n'était formalisée ; seul `requirements-physics.txt` était présent.
- Décision : conserver un monorepo et les chemins des scripts existants. Une extraction
  multi-repositories ou une migration massive des scripts aurait créé du risque sans
  apporter de bénéfice immédiat, plusieurs stacks fonctionnelles restant à construire.
- Ajout de `pyproject.toml` avec paquet editable `vehicle-parking-robot`, découverte du
  paquet `src` et extras optionnels `visualization`, `perception`, `physics`, `dev` et
  `all`. Compatibilité déclarée Python >=3.12 et <3.15.
- Ajout des profils `requirements-cad.txt`, `requirements-perception.txt`, `requirements-physics.txt` et `requirements-dev.txt`.
- Ajout des initialiseurs de paquets `src/` et sous-modules. Les packages navigation,
  perception et coordination sont des frontières réservées, pas des algorithmes
  prétendument implémentés.
- Documentation des règles de dépendance et de l'état réel dans
  `docs/architecture/STACKS_AND_BOUNDARIES.md`, et mise à jour du README.
- Limite : les scripts CAD/simulation restent à leurs chemins actuels ; leur migration
  en modules importables se fera par étapes. Aucun service distribué/ROS 2 n'est créé.
- Test ajouté : `tests/test_package_boundaries.py` lance le contrôle dans un interpréteur
  Python sans site-packages et vérifie qu'aucun import MuJoCo, VTK, OpenCV, NumPy ou
  Pillow n'est requis. Les environnements locaux `.venv-*` sont désormais ignorés par Git.
- Inspection du venv historique MuJoCo : `include-system-site-packages = true` et
  visibilité des paquets ROS 2 système. Il n'est donc pas considéré comme un venv
  réellement isolé ; la documentation prescrit de nouveaux environnements propres.
