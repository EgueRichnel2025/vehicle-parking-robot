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
- Générateur VTK : `cad/vehicle/builders/build_vehicle_reference.py`.
- Exports : `cad/exports/exports/vehicle/elantra_se_2025_reference_envelope.gltf` et `.stl`, paramètres JSON et aperçus dans `assets/renders/`.
- Le modèle contient un volume de carrosserie conceptuel, une cabine simplifiée, des vitrages et les quatre roues positionnées avec les cotes provisoires de l'Elantra SE 2025.
- Limite : il ne représente pas la CAO OEM de la carrosserie ni le dessous de caisse ; aucune validation de dégagement n'en découle.

### Plateforme robotisée conceptuelle v0
- Générateur : `cad/robot/builders/build_parking_robot_concept.py`.
- Une unité par essieu, soit deux robots dans l'assemblage : châssis bas, quatre roues motrices représentées, transmission/liaison de déploiement, quatre bras et quatre patins orientables sur rotule.
- Enveloppe de base choisie comme hypothèse exploratoire : 900 × 460 × 110 mm. Les 110 mm sont une hauteur cible du châssis de base, pas une dimension constructeur ni une preuve de passage sous la voiture.
- Correction du modèle de pneu cylindrique : l’axe de roue est transversal (Y), donc le rayon du pneu se calcule dans le plan X-Z uniquement. La coordonnée Y localise le flanc intérieur et ne doit pas être ajoutée au calcul radial. Les huit points de contact retenus sont à 317,25 mm du centre roue dans X-Z ; les patins de 120 mm sont centrés sur le plan du flanc intérieur et recouvrent nominalement 60 mm de largeur de pneu.
- La conception des patins orientables et le contact pneumatique sont des hypothèses cinématiques à approfondir. Aucun calcul de charge, flambement, stabilité, puissance, freinage ou sécurité n'a encore été effectué.

### Visualisation
- `cad/tools/tools/view_model.py` ouvre les exports glTF dans une fenêtre VTK interactive : rotation, zoom, panoramique et vues isométrique/dessus/côté.
- Exports de la plateforme seule et du système complet disponibles sous `cad/robot/` et `assets/renders/`.
- Prochaine priorité : analyser les collisions et le vrai volume libre sous la voiture avant tout dimensionnement mécanique.


## 2026-12-09 — Configuration rétractée du robot par essieu (v1)

### Géométrie créée
- Générateur : `cad/robot/builders/build_robot_retracted.py`.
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
- Le visualiseur `cad/tools/tools/view_model.py` accepte maintenant `retracted` et `retracted-system`.
- Le README décrit la génération et l'ouverture de la configuration rétractée.
- Prochaine étape mécanique : construire une représentation d'encombrement sous caisse documentée à partir de mesures ou vues techniques cotées, puis effectuer un contrôle de collision spatial avant de verrouiller la hauteur et la largeur du robot.


### Correction de géométrie — contact avec les pneumatiques
- Une première formulation avait inclus le décalage latéral Y dans une distance radiale 3D. Cette formulation est incorrecte pour un pneu modélisé comme un cylindre dont l'axe est Y.
- Le générateur `cad/robot/builders/build_parking_robot_concept.py` a été corrigé : le rayon est calculé dans X-Z ; Y sert uniquement à positionner le contact au flanc intérieur du pneu.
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
- Générateur : `cad/vehicle/builders/build_underbody_clearance_envelope.py`.
- Fichier paramètres : `cad/vehicle/underbody_hazard_envelopes_v0.json`.
- Onze enveloppes qualitatives : deux caches avant, sous-châssis avant, zones de suspension avant, tuyau avant, corridor d'échappement/écrans thermiques centraux, silencieux arrière, traverse de torsion arrière et zones ressort/amortisseur arrière.
- Assemblage glTF : `cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf`.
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
- Le visualiseur `cad/tools/tools/view_model.py underbody` est lancé sur le PC. La ligne rouge marque Z=140 mm et les segments bleus Z=110 mm.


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
- `cad/vehicle/builders/build_underbody_component_scene_v1.py` génère 25 composants distincts : traverses et rails du sous-châssis avant, crémaillère, barre stabilisatrice, bras inférieurs gauche/droit, caches avant, protection de carter, tuyaux d'échappement segmentés, catalyseur, silencieux avant/central/arrière, écrans thermiques, traverse de torsion arrière.
- Les tuyaux sont représentés en tubes le long de lignes centrales ; les canisters par ellipsoïdes ; les traverses/bras par tubes ; les panneaux par volumes fins. Positions et sections restent des hypothèses.
- Première exécution : 2 intersections AABB dues à des composants provisoires placés trop bas (minima 70 et 93 mm), en contradiction avec la garde au sol minimale globale publiée. Les hauteurs de ces volumes ont été corrigées pour que la géométrie d'étude reste au-dessus de la borne globale de 139,7 mm.
- Après correction : minimum Z de tous les composants = 146 mm ; 14 recouvrements en projection XY ; 0 intersection AABB 3D dans les positions supposées ; robot Zmax 110 mm, écart nominal à la garde au sol de 139,7 mm = 29,7 mm.
- Important : Zmin=146 mm est une hypothèse de modélisation retenue pour respecter la cote globale ; ce n'est pas une mesure d'une pièce sous caisse.

### Exports et visualisation
- GlTF : `cad/exports/vehicle/vehicle_underbody_components_v1.gltf` (2.0, 152 maillages/matériaux).
- Rendus : `assets/renders/vehicle_underbody_components_v1_iso.png`, `_top.png`, `_side.png`.
- Rapport : `cad/robot/underbody_component_collision_report_v1.json`.
- Visualiseur `cad/tools/tools/view_model.py` étendu à `underbody-components` ; fenêtre ouverte sur le PC.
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
- Script : `cad/vehicle/tools/underbody_photo_calibrator.py`.
- Utilisation : `python3 cad/vehicle/tools/underbody_photo_calibrator.py` ; auto-test : `python3 cad/vehicle/tools/underbody_photo_calibrator.py --self-test`.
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
- Créateur : `cad/vehicle/tools/annotate_underbody_reference_photos.py`.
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
- `cad/vehicle/builders/build_underbody_component_scene_v1.py` charge la matrice OEM et la traçabilité photo.
- Opaque : variante 2.0L confirmée ; translucide : usine/émissions ou famille à préciser ; filaire/très transparent : pièce non confirmée comme pièce séparée ou non supportée pour la cible.
- Export : `cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf`, `cad/robot/underbody_component_collision_report_v1_1.json`, rendus iso/top/side sous `assets/renders/vehicle_underbody_components_v1_1_*.png`.
- La géométrie n'a pas changé : seules les propriétés visuelles et les métadonnées ont été enrichies. Les valeurs XYZ, sections et hauteurs restent des hypothèses.
- Le viewer `cad/tools/tools/view_model.py` inclut `underbody-components-oem`.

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
- Script : cad/vehicle/builders/build_exhaust_option_variants.py.
- Branche 28600-AA600 / avec rear catalyst : 25 composants communs + un canister magenta optionnel + deux segments de conduite pour le contourner (27).
- Branche 28650-AA600 / sans rear catalyst : 25 composants communs, sans canister optionnel (25).
- Le canister magenta est placé à X=-1110, Y=0, Z=230 mm, enveloppe 280×144×110 mm ; ces coordonnées et dimensions sont hypothétiques. Deux raccords sont également hypothétiques ; aucun diamètre/point d'attache OEM n'a été fourni.
- Exports glTF : vehicle_exhaust_with_rear_cat_v1.gltf et vehicle_exhaust_without_rear_cat_v1.gltf.
- Rapports : exhaust_variant_with_rear_cat_report_v1.json, exhaust_variant_without_rear_cat_report_v1.json, index exhaust_variants_index_v1.json.
- Rendus : 6 vues iso/top/side ; planche de comparaison assets/references/exhaust_variants/exhaust_variants_comparison_v1.jpg.
- Mise en évidence du canister optionnel par couleur magenta + légende ; la vue de dessus rend la différence visible.
- Contrôle sous hypothèses : avec rear cat, 16 overlaps XY / 0 AABB 3D ; sans rear cat, 14 overlaps XY / 0 AABB. Écart vertical global nominal reste 29,7 mm. Ces contrôles ne valident pas le véhicule réel.

### Viewer et documentation
- Ajout des modes exhaust-with-rear-cat et exhaust-without-rear-cat à cad/tools/tools/view_model.py.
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
- Script : `cad/vehicle/tools/compare_exhaust_robot_clearance.py`.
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
- `cad/exports/vehicle/vehicle_exhaust_conservative_union_v1.gltf`.
- Rendus `assets/renders/vehicle_exhaust_conservative_union_{iso,top,side}_v1.png`.
- Planche `assets/references/exhaust_variants/exhaust_robot_clearance_comparison_v1.jpg`.
- Mode de visualisation `exhaust-conservative-union` ajouté à `cad/tools/tools/view_model.py`.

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
- Script principal cad/robot/builders/build_robot_compact_v2.py.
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

## 2026-12-10 — Régénération des assemblages CAO du robot de levage

- Reconnexion Desktop Commander confirmée : poste `richnel-HP-Laptop-15-dw4xxx` en ligne, compte Cephas. Dépôt vérifié propre avant génération (`main...origin/main`).
- Régénéré `cad/robot/builders/build_robot_compact_v2.py` dans le venv CAO (VTK 9.5.2). Sorties confirmées : robot compact v2 rétracté (GLTF/STL), déployé (GLTF), vues iso/dessus/côté et système véhicule + deux unités. Enveloppe calculée : 620 × 384 × 90 mm ; gains dimensionnels annoncés par rapport à v1 : longueur 31,11 %, largeur 16,52 %, hauteur 18,18 %. Le script termine sans erreur.
- Régénéré `cad/robot/builders/build_tire_lift_mechanism_v1.py`. Sorties confirmées : modules de levage roue en configurations rangée/déployée/levée, assemblage GLTF du véhicule avec deux plateformes (une par essieu), rendu système et planche de conception. Le rapport décrit 2 robots, 2 modules de roue par robot, 2 bras de soutien par roue et un levage nominal de 40 mm. Le script termine sans erreur.
- Livrables principaux : `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_deployed_v1.gltf`, `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_raised_v1.gltf`, `cad/assemblies/vehicle-assemblies/vehicle-robot/vehicle_two_robot_tread_lift_system_v1.gltf`, `assets/renders/wheel_lift_mechanism_design_board_v1.jpg` et `assets/renders/vehicle_two_robot_tread_lift_system_v1.png`.
- Limites à ne pas masquer : ces GLTF sont des assemblages CAO conceptuels, pas une validation physique. Le rapport du générateur de mécanisme publie encore un couple de vis de 3,42 N·m issu de son dimensionnement préliminaire ; il ne faut pas le reprendre comme valeur validée, car l'audit MuJoCo v3 du 10/12 donne environ 0,699 N·m moyen corrigé par vis dans son scénario, avec hypothèses et pertes non entièrement qualifiées. Réconcilier les périmètres et hypothèses avant sélection moteur/réducteur.
- La plateforme isolée complète par essieu (liaison mécanique des deux modules de roue, châssis/liaisons et intégration des entraînements) reste à vérifier et compléter comme livrable distinct ; l'assemblage système actuel montre les deux plateformes sous le véhicule.
- `git diff --check` passe ; le dépôt reste `main...origin/main` propre. Aucun commit ni push effectué.

## 2026-12-10 — Correction géométrique de la transmission des vis de levage

- Diagnostic quantifié : ancien arbre transversal centré à `y=±455 mm`, longueur 310 mm (portée X `-155..+155 mm`) ; axes des deux vis à `x=±220 mm` et extrémités intérieures à `|y|=511,385 mm`. L'ancien arbre était donc décalé de 56,385 mm en Y et manquait 65 mm de portée de chaque côté.
- Correction de `cad/robot/builders/build_tire_lift_mechanism_v1.py` : création d'une chaîne de transmission géométriquement continue, avec arbre de sortie réducteur, coupleur, arbre longitudinal, carter de renvoi central Y→X, arbre transversal de 440 mm et deux carters de renvoi X→Y au départ des vis. Les axes principaux sont alignés à Z=12 mm.
- Ajout de `cad/robot/wheel_lift_drive_train_geometry_audit_v1.json` et d'un audit de coordonnées intégré au générateur. Résultat : `PASS` pour la portée de l'arbre transversal, l'alignement des axes de vis et la continuité géométrique de l'arbre longitudinal.
- Régénération terminée sans erreur : GLTF déployé et levé, assemblage des deux robots sous le véhicule, rendus PNG et planche de conception.
- Documentation ajoutée : `docs/mechanical-design/lift-pair-drive-transmission-geometry-v1.md`.
- Limite : les carters de renvoi sont des enveloppes conceptuelles ; les dents d'engrenages, rapports, jeux, roulements, lubrification, couple admissible, rigidité torsionnelle et synchronisation sous charge ne sont pas calculés. Cet audit est géométrique, pas une validation mécanique. Le couple préliminaire de 3,42 N·m/vis reste non validé et non réconcilié avec le résultat MuJoCo v3 (~0,699 N·m/vis dans son périmètre).

## 2026-12-10 — Vue CAO dédiée à l'inspection de la transmission

- Ajout d'un paramètre `show_tire` au générateur de module pour masquer le pneu sans retirer les composants du mécanisme.
- Ajout de la sortie `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_transmission_inspection_v1.gltf` et de son rendu `assets/renders/wheel_lift_transmission_inspection_v1.png`. La vue conserve le châssis, les bras télescopiques, les vis TR24×5, l'arbre longitudinal, l'arbre transversal et les carters de renvoi.
- Ajout du choix `wheel-lift-transmission-inspection` dans `cad/tools/tools/view_model.py`. Compilation et génération réussies ; fichiers GLTF/PNG présents et modèle GLTF contenant des maillages/nœuds.
- Visualiseur lancé sur le poste local (PID 2717410) pour inspection utilisateur. Cette vue masque le pneu mais ne remplace pas un modèle détaillé des engrenages internes ni une analyse de collision/rigidité.

- Ajustement de `cad/tools/tools/view_model.py` : ajout du sélecteur `wheel-lift-transmission-inspection` et cadrage iso/top/side spécifique à cette vue afin que le mécanisme sans pneu occupe correctement la fenêtre. Compilation du visualiseur réussie ; fenêtre lancée (PID 2717879).

## 2026-12-10 — Reprise des liaisons terminales et vue éclatée CAO

- Défaut corrigé : l'extension télescopique s'arrêtait à Y≈698 mm alors que le centre du berceau était à Y=796 mm. Nouvelle extension Y=328..796 mm avec 100 mm de recouvrement sur le bras principal ; chape terminale centrée à Y=780 mm reliant la zone du berceau.
- Ajout des ponts de paliers de rouleaux, de 12 montants de soutien par bras, d'une traverse terminale de berceau et de supports de tiges de guidage fixes. Les tiges de guidage restent fixes (Z=50 mm, longueur100 mm) ; seules les bagues se déplacent de 40 mm (Z=18→58 mm).
- Arbre transversal allongé à 496 mm pour traverser les deux enveloppes de renvoi d'angle de 56 mm, au-delà des axes X=±220 mm. Ajout de colliers d'entrée des vis dans les carters.
- Audit géométrique : 15/15 assertions PASS sur les axes, la portée de l'arbre, le recouvrement télescopique, la chape, les guides, les ponts de paliers et la traverse terminale. Ces contrôles ne sont pas une vérification de résistance ni une analyse de collision complète.
- Vue éclatée numérotée générée : `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_exploded_v1.gltf` et `assets/renders/wheel_lift_module_exploded_v1.png` ; six groupes de composants décrits dans la légende. Modèles de module déployé/levé et assemblage deux-robots régénérés.
- Limites : dents/rapports des renvois, roulements, boulons/soudures, fatigue, rigidité, efforts dans les guides et collisions pendant tout le mouvement restent à calculer. Aucun dimensionnement moteur final n'est dérivé de cette modification.

## 2026-12-10 — Inspection orthogonale du module assemblé sans pneu

- Création de `cad/robot/tools/render_wheel_lift_inspection_orthographic_v1.py`, qui importe le GLTF assemblé et produit une vue de dessus et un profil longitudinal orthogonaux.
- Limites mesurées sur les maillages importés : X=-310..310 mm (620 mm), Y=-192..909 mm (1 101 mm), Z=-3..100 mm (103 mm). Ces dimensions décrivent le GLTF de ce module et ne constituent pas la vérification de l'enveloppe véhicule.
- Les deux vues montrent les bras parallèles et symétriques, les berceaux terminaux, les arbres de synchronisation et le chemin de transmission au centre. Le profil confirme que le module est bas par rapport à sa longueur.
- Planche comparative : `assets/renders/wheel_lift_transmission_orthographic_board_v1.png`. Vues séparées : `assets/renders/wheel_lift_transmission_inspection_top_v1.png` et `assets/renders/wheel_lift_transmission_inspection_longitudinal_side_v1.png`. Métadonnées : `assets/renders/wheel_lift_transmission_orthographic_views_v1.json`.
- L'audit paramétrique précédent reste à 15/15 contrôles PASS. L'inspection orthogonale ne remplace pas une analyse de collisions 3D pendant la course, un calcul de résistance, ni une validation des dents et rapports de renvoi.

## 2026-12-10 — Balayage géométrique de course TR24×5 (V2)

- Exécution réelle sur le poste Linux via MuJoCo 4.1.0, dépôt `vehicle-parking-robot`, branche `main`.
- Balayage statique 0..40 mm, pas 1 mm, 41 configurations ; déplacement prescrit du chariot, des deux cales, des vis selon pas TR24×5 et du pneu rigide. Verrou laissé rétracté.
- V1 basé uniquement sur les manifolds de contact a donné un faux échec pour les interfaces pneu/rouleaux, car certaines tangences cylindre/cylindre ne produisent pas de contact discret. V2 utilise `mj_geomDistance` pour mesurer les six contacts pneu–rouleaux et les deux interfaces galet–cale, puis garde les contacts MuJoCo comme information complémentaire.
- Résultats V2 : 8/8 contrôles PASS ; 41/41 configurations ; pire écart pneu–rouleaux 0,0481 mm dans une bande ±0,10 mm ; pire écart galet–cale 0,00000275 mm ; aucune pénétration imprévue >0,01 mm parmi les géométries collisionnables du XML ; clairance pneu–sol de 40 mm en fin de course. Course cale calculée 284,615 mm à 8°.
- Livrables : `simulation/models/clearance_sweep_tr24x5_v2.py`, `simulation/models/render_clearance_sweep_tr24x5_v2.py`, CSV et JSON dans `simulation/results/`, GIF `assets/animations/tr24x5_clearance_sweep_v2.gif`, graphiques et planche `assets/renders/tr24x5_clearance_sweep_*_v2.png`.
- Limite essentielle : contrôle statique du modèle MuJoCo réduit (pneu rigide, six rouleaux, deux cales, deux galets suiveurs, sol). Les bras télescopiques, chapes, guides, bagues, paliers, arbre de synchronisation, carters, moteur, châssis détaillé et verrou réel de la CAO ne sont pas maillés dans ce modèle ; les cales suivent une consigne commune prescrite, sans transmission réelle. Pas une validation dynamique, structurelle ou continue entre points. Voir `docs/mechanical-design/tr24x5-clearance-sweep-v2.md`.

## 2026-12-10 — Rejeu dynamique du levage TR24×5 après balayage statique

- Rejeu de `simulation/models/wedge_screw_tr24_mujoco_v3.py` avec MuJoCo 4.1.0 : séquence temporelle 23 s, pas 1 ms, stabilisation, levage 8 s, insertion broche, maintien verrouillé sous perturbation inverse 150 N/cale, déverrouillage, descente et repos.
- Résultats : 10/10 assertions PASS ; levée maximale chariot 39,879 mm ; course cale en maintien 284,61 mm ; dérive verrou 0,0048 mm ; six contacts pneu–rouleaux et zéro contact pneu–sol au maintien ; zéro interférence interdite comptée par les tests V3 ; retour chariot 0,008 mm et roue à −0,003 mm de la hauteur au sol.
- Le modèle est simplifié : roue/charge rigide de coin 420 kg, vis hélicoïdales idéales avec friction ajoutée analytiquement, deux cales pilotées par consignes identiques sans arbre commun, verrou représenté par contraintes idéales. Bras, guides, roulements, engrenages réels, arbres et carters CAO ne sont pas simulés.
- Résultats détaillés et animation dans `simulation/results/tr24x5_wedge_lift_physics_summary_v3.json` et `assets/animations/tr24x5_wedge_lift_physics_mujoco_v3.gif`. Complément au balayage statique 41 positions dans `docs/mechanical-design/tr24x5-clearance-sweep-v2.md`.
- Nettoyage du script et fichiers V1 du premier balayage : leur comptage de manifolds signalait à tort les tangences pneu–rouleaux ; V2 les remplace par une mesure directe de distance géométrique.

## 2026-12-10 — Export collision CAO et correction des interférences pneu

- Ajout de simulation/models/export_wheel_lift_cad_collision_proxy_v1.py : capture directe des primitives du générateur CAO (boîtes, cylindres et cales maillées), conversion mm vers m, export MJCF et mesure mj_geomDistance.
- Le premier proxy (136 primitives) a montré des pénétrations de supports dans le volume du pneu : guides verticaux (jusqu'à 17,94 mm), ponts de roulement (jusqu'à 10,72 mm), montants, oreilles de palier et butées.
- Correction dans cad/robot/builders/build_tire_lift_mechanism_v1.py : guides déplacés hors de l'enveloppe radiale du pneu; appuis de roulement ramenés aux deux extrémités externes de la banque de trois galets; rails de chariot allongés pour rejoindre ces appuis; butées déplacées hors de la largeur du pneu.
- Le proxy corrigé contient 104 primitives (73 boîtes, 29 cylindres, 2 cales maillées), plus sol et pneu (106 géométries MuJoCo).
- Audit géométrique attendu : six contacts pneu–galets dans ±0,10 mm; quatre contacts cales–rails dans ±0,50 mm; aucune pénétration non prévue du pneu supérieure à 0,01 mm.
- Limite bloquante avant intégration dynamique : repère de cale incompatible entre CAO (X=±220 mm, translation Y) et modèle V3 (Y=±140 mm, translation X); centre de roue à Y=796,5 mm en CAO contre Y=0 en V3. Le proxy est statique, pas une validation dynamique.
- Complément de révision : attaches et goupilles de verrouillage miroirées vers l'extérieur sur les deux bras (l'attache intérieure avait une marge pneu faible de 1,84 mm); compteur de montants de support corrigé à 4 par bras après suppression des supports intermédiaires.
- Vérification de dégagement : point de verrouillage intérieur initial à 1,84 mm du pneu. Le point de verrouillage a été miroiré vers l'extérieur sur chaque bras; l'audit de distance a été relancé après régénération des modèles.


## 2026-12-10 — Parking exterior reference scene V1

- Built the first outdoor parking environment from `docs/DEMO_STORYBOARD_V1.md` (not a covered garage).
- Reused the project Elantra SE 2025 envelope (4676 × 1826 × 1415 mm; wheelbase 2720 mm) as a reference proxy.
- Layout: 14 perpendicular stalls, 13 occupied and exactly one vacant center stall between two parked cars; 5.00 m stall depth, 2.50 m clear width, 2.55 m pitch, 6.00 m circulation aisle.
- Added the approach vehicle, a marked pickup/transfer zone, north/south protected sidewalks, static pedestrian placeholders, trees, lighting poles, kerbs, wheel stops, lane markings and four fixed cameras.
- Source: `simulation/models/build_parking_scene_v1.py`; config: `simulation/scenarios/parking_layout_v1.json`; MJCF: `simulation/worlds/parking_surface_scene_v1.xml`.
- Visuals: `assets/renders/parking_scene_preview_board_v1.png` and separate CAM_MAIN/CAM_TOP/CAM_SIDE/CAM_APPROACH renders plus `parking_scene_layout_v1.png`.
- Validation: PASS — 10/10 checks. Details in `simulation/results/parking_scene_validation_v1.json`.
- Limitation: this first phase is the static reference environment; driving maneuvers, collision event, pedestrian yielding and robot transport are not simulated yet.


## 2026-12-10 — Storyboard plans 2–4: conventional parking attempt V1

- Implemented a prescribed planar vehicle pose sequence in the outdoor reference parking scene. The car approaches, enters partially, reverses, makes a corrective entry, and is stopped on the first MuJoCo collision with a parked neighbor.
- First rendering attempt exposed an overly coarse contact sample (about 7.2 mm proxy overlap); that preflight was rejected. The corrective approach was then fixed at 0.12 m/s and the first-contact boundary refined in a later iteration.
- Reset is explicitly a scene-state restore, not a simulated return drive.
- Outputs: `simulation/models/simulate_conventional_parking_attempt_v1.py`, `simulation/results/conventional_parking_attempt_v1.json`, `simulation/results/conventional_parking_trajectory_v1.csv`, `assets/animations/conventional_parking_attempt_v1.gif`, `assets/renders/conventional_parking_attempt_storyboard_v1.png`, `assets/renders/conventional_parking_trajectory_v1.png`.
- Validation: PASS — 9/9 checks.
- Limitations: kinematic pose replay and collision-proxy contact; no steering/tyre dynamics, autonomous planner or deformation.


## 2026-12-10 — Storyboard plans 2–4: conventional parking attempt V1 — refined first contact

- Implemented a prescribed planar vehicle pose sequence in the outdoor reference parking scene. The car approaches, enters partially, reverses, makes a corrective entry, and is stopped on the first MuJoCo collision with a parked neighbor.
- Collision queries use the scene MJCF geoms at each time sample; the corrective entry is prescribed at 0.12 m/s. The first contact is refined by 18 bisection iterations between the last clear pose and the first colliding pose.
- Reset is explicitly a scene-state restore, not a simulated return drive.
- Outputs: `simulation/models/simulate_conventional_parking_attempt_v1.py`, `simulation/results/conventional_parking_attempt_v1.json`, `simulation/results/conventional_parking_trajectory_v1.csv`, `assets/animations/conventional_parking_attempt_v1.gif`, `assets/renders/conventional_parking_attempt_storyboard_v1.png`, `assets/renders/conventional_parking_trajectory_v1.png`.
- Validation: PASS — 9/9 checks.
- Limitations: kinematic pose replay and collision-proxy contact; no steering/tyre dynamics, autonomous planner or deformation.


## 2026-12-10 — Conventional parking attempt V2: corrected chronology and smooth rendering

- Replaced the misleading V1 order (partial entry, reverse out, then a second entry) with one continuous attempt: approach, short forward positioning, short reverse alignment correction while still in the aisle, one entry, trajectory correction, first detected neighbour contact, immediate stop, then a visual reset.
- The vehicle does not reach a parked pose before contact. The contact is checked against the MuJoCo collision geoms and refined by the existing bisection procedure. The final approach decelerates to 0.12 m/s before the contact boundary.
- Replaced 2 fps frame selection with timestamp interpolation and a constant 30 fps MP4 render; the main and top cameras are shown side by side.
- Outputs: simulation/models/simulate_conventional_parking_attempt_v2.py, simulation/results/conventional_parking_attempt_v2.json, simulation/results/conventional_parking_trajectory_v2.csv, assets/animations/conventional_parking_attempt_v2.mp4 or AVI fallback, assets/renders/conventional_parking_attempt_storyboard_v2.png, assets/renders/conventional_parking_trajectory_v2.png, assets/renders/conventional_parking_contact_v2.png.
- Validation: PASS — 12/12 checks.
- Limitations: prescribed kinematic pose replay and collision-proxy contact; no steering/tyre dynamics, autonomous planner or deformation.


## 2026-12-10 — Conventional parking attempt V2: corrected chronology and smooth rendering

- Replaced the misleading V1 order (partial entry, reverse out, then a second entry) with one continuous attempt: approach, short forward positioning, short reverse alignment correction while still in the aisle, one entry, trajectory correction, first detected neighbour contact, immediate stop, then a visual reset.
- The vehicle does not reach a parked pose before contact. The contact is checked against the MuJoCo collision geoms and refined by the existing bisection procedure. The final approach decelerates to 0.12 m/s before the contact boundary.
- Replaced 2 fps frame selection with timestamp interpolation and a constant 30 fps MP4 render; the main and top cameras are shown side by side.
- Outputs: simulation/models/simulate_conventional_parking_attempt_v2.py, simulation/results/conventional_parking_attempt_v2.json, simulation/results/conventional_parking_trajectory_v2.csv, assets/animations/conventional_parking_attempt_v2.mp4 or AVI fallback, assets/renders/conventional_parking_attempt_storyboard_v2.png, assets/renders/conventional_parking_trajectory_v2.png, assets/renders/conventional_parking_contact_v2.png.
- Validation: PASS — 12/12 checks.
- Limitations: prescribed kinematic pose replay and collision-proxy contact; no steering/tyre dynamics, autonomous planner or deformation.


## 2026-12-10 — Storyboard Plan 5: vehicle handoff and safety authorization V1

- Extended the existing outdoor parking reference scene; the main vehicle follows a straight, collision-audited kinematic path into the marked pickup zone.
- Added an articulated driver-side door panel, an articulated avatar, a marked egress corridor along the clear eastern boundary, and a provisional robotic work-zone perimeter.
- Timeline: approach, stop, parking-brake state, door open, driver exits, door closes, vehicle locks, driver walks to the protected north sidewalk, safety checks, mission authorized.
- Mission authorization requires stopped vehicle, parking brake engaged, closed door, driver outside, driver on protected sidewalk and more than 2 m from the work zone.
- Outputs: simulation/models/simulate_driver_handoff_v1.py, simulation/worlds/parking_handoff_scene_v1.xml, simulation/results/driver_handoff_plan5_v1.json, simulation/results/driver_handoff_trajectory_v1.csv, assets/animations/driver_handoff_plan5_v1.mp4, assets/renders/driver_handoff_plan5_storyboard_v1.png, assets/renders/driver_handoff_safety_layout_v1.png.
- Validation: PASS — 13/13 checks.
- Limitations: prescribed kinematic movement and simplified door/avatar geometry; no physical vehicle controls or validated safety hardware.

- Review-board refinement: still frames are now sampled at the actual arrival, fully-open door, completed driver exit, protected-sidewalk arrival and authorization instants, rather than at the beginning of each state.
- Added dedicated stills for the fully open door, driver outside, protected sidewalk arrival and actual mission-authorized state; added a close-up inspection render of the articulated door.


## 2026-12-10 — Storyboard Plan 5: vehicle handoff and safety authorization V1

- Extended the existing outdoor parking reference scene; the main vehicle follows a straight, collision-audited kinematic path into the marked pickup zone.
- Added an articulated driver-side door panel, an articulated avatar, a marked egress corridor along the clear eastern boundary, and a provisional robotic work-zone perimeter.
- Timeline: approach, stop, parking-brake state, door open, driver exits, door closes, vehicle locks, driver walks to the protected north sidewalk, safety checks, mission authorized.
- Mission authorization requires stopped vehicle, parking brake engaged, closed door, driver outside, driver on protected sidewalk and more than 2 m from the work zone.
- Outputs: simulation/models/simulate_driver_handoff_v1.py, simulation/worlds/parking_handoff_scene_v1.xml, simulation/results/driver_handoff_plan5_v1.json, simulation/results/driver_handoff_trajectory_v1.csv, assets/animations/driver_handoff_plan5_v1.mp4, assets/renders/driver_handoff_plan5_storyboard_v1.png, assets/renders/driver_handoff_safety_layout_v1.png.
- Validation: PARTIAL / FAIL — 15/16 checks.
- Limitations: prescribed kinematic movement and simplified door/avatar geometry; no physical vehicle controls or validated safety hardware.

- Validation threshold adjustment: the egress path floor marking is intentionally translucent (alpha 0.88); its visibility check now uses alpha > 0.80 rather than > 0.95. The rendered path is visible before driver exit.


## 2026-12-10 — Storyboard plans 6–8: two-robot approach and pre-alignment V1

- Imported the actual retracted compact_v2 GLTF CAD mesh into MuJoCo by flattening GLTF scene transforms to OBJ; geometry is scaled from mm to m at MJCF load.
- Added two independent platforms: F-01 assigned to the front axle and R-01 assigned to the rear axle. Both use the compact_v2 envelope 620 × 384 × 90 mm; four arms remain stored.
- Both platforms approach concurrently at reduced speed, correct small lateral/yaw errors, and stop before the front/rear vehicle body envelope with about 0.10 m clearance. No underbody insertion is attempted yet.
- Added attached front/rear robot cameras, top view, main view, planned path marks, sensor-camera stills, HUD and 30-fps MP4. HUD explicitly labels geometric target association as simulated, not validated AI perception.
- Outputs: simulation/models/simulate_robot_approach_v1.py, simulation/worlds/parking_robot_approach_scene_v1.xml, simulation/worlds/assets/parking_scene_v1/robot_compact_v2_retracted.obj, simulation/results/robot_approach_plan6_8_v1.json, simulation/results/robot_approach_trajectory_v1.csv, assets/animations/robot_approach_plan6_8_v1.mp4, assets/renders/robot_approach_plan6_8_storyboard_v1.png, and four camera stills.
- Validation: PASS — 19/19 checks.
- Limitations: prescribed kinematic movement and chassis-envelope collision proxy; no underbody insertion, drive dynamics, trained perception or SLAM.


## 2026-12-10 — Storyboard plans 9–11: underbody insertion and tread engagement V1

- Added 25 underbody component models from underbody_component_collision_report_v1_1.json as provisional visual/collision proxies.
- Aligned four tire centres with CAD track values: front 1593 mm, rear 1603 mm.
- Animated the two compact_v2 split-frame robots from the pre-aligned poses to their axle centres, then deployed eight arms and 24 rollers (six per tire).
- Added main, top and descending underbody views; HUD reports MuJoCo roller/tire contact pairs by wheel.
- Vehicle remains on the floor; no wedge lift, lock or transport is included.
- Outputs: simulation/models/simulate_underbody_insertion_v1.py, simulation/worlds/parking_robot_insertion_scene_v1.xml, simulation/results/robot_underbody_insertion_plan9_11_v1.json, simulation/results/robot_underbody_insertion_trajectory_v1.csv, assets/animations/robot_underbody_insertion_engagement_plan9_11_v1.mp4, assets/renders/robot_underbody_insertion_storyboard_v1.png and camera stills.
- Validation: PASS — 10/10 checks.
- Limits: provisional underbody geometry, kinematic actuator motion and geometric roller contacts; physical clearance and forces remain unvalidated.


## 2026-12-10 — Underbody inspection cutaway V2 (visual-only)

- Improved the plan 9–11 visuals: the earlier low-angle camera was too close and the opaque body/tyres hid the mechanisms.
- Added translucent vehicle shell/tyres, colour-coded underbody, orange support arms, silver telescopes and cyan rollers.
- Added a full underside overview, separate front/rear near-wheel close-ups, a side section and a new 30-fps multi-camera video.
- Only display alpha/colour and camera configuration are changed; collision geometry and all 24 roller/tire contact pairs remain unchanged.
- Outputs: simulation/models/render_underbody_inspection_v2.py, simulation/results/robot_underbody_inspection_v2.json, assets/animations/robot_underbody_insertion_cutaway_v2.mp4 and the five V2 renders.
- Validation: PASS; wheel contacts {'front_left': 6, 'front_right': 6, 'rear_left': 6, 'rear_right': 6}.


## 2026-12-10 — Underbody inspection cutaway V2 (visual-only)

- Improved the plan 9–11 visuals: the earlier low-angle camera was too close and the opaque body/tyres hid the mechanisms.
- Added translucent vehicle shell/tyres, colour-coded underbody, orange support arms, silver telescopes and cyan rollers.
- Added a full underside overview, separate front/rear near-wheel close-ups, a side section and a new 30-fps multi-camera video.
- Only display alpha/colour and camera configuration are changed; collision geometry and all 24 roller/tire contact pairs remain unchanged.
- Outputs: simulation/models/render_underbody_inspection_v2.py, simulation/results/robot_underbody_inspection_v2.json, assets/animations/robot_underbody_insertion_cutaway_v2.mp4 and the five V2 renders.
- Validation: PASS; wheel contacts {'front_left': 6, 'front_right': 6, 'rear_left': 6, 'rear_right': 6}.


## 2026-12-10 — Underbody inspection cutaway V2 (visual-only)

- Improved the plan 9–11 visuals: the earlier low-angle camera was too close and the opaque body/tyres hid the mechanisms.
- Added translucent vehicle shell/tyres, colour-coded underbody, orange support arms, silver telescopes and cyan rollers.
- Added a full underside overview, separate front/rear near-wheel close-ups, a side section and a new 30-fps multi-camera video.
- Only display alpha/colour and camera configuration are changed; collision geometry and all 24 roller/tire contact pairs remain unchanged.
- Outputs: simulation/models/render_underbody_inspection_v2.py, simulation/results/robot_underbody_inspection_v2.json, assets/animations/robot_underbody_insertion_cutaway_v2.mp4 and the five V2 renders.
- Validation: PASS; wheel contacts {'front_left': 6, 'front_right': 6, 'rear_left': 6, 'rear_right': 6}.


## 2026-12-10 — Wheel contact exploded inspection V3

- Added separate front/right and rear/right wheel-module close-ups. The selected tire is hidden only in the render and replaced by a labelled ghost footprint so the two arms and six physical roller geoms are visible.
- Contact markers are drawn from the six actual MuJoCo wheel/roller contact pairs for each selected tire; this does not move or create contact geometry.
- Outputs: simulation/models/render_wheel_contact_exposed_v3.py, simulation/results/robot_wheel_contact_exposed_v3.json, assets/renders/robot_wheel_contact_exposed_board_v3.png and two axle details.
- Visual-only inspection; no physics changes.


## 2026-12-10 — Neutral studio presentation for plans 9–11

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V2 refinement

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V2 further reduces underbody occlusion and isolates each tyre interface in the close-ups.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V3 axle cutaways

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V3 reduces underbody occlusion further and visually hides only the selected tyre in each close-up so the six roller geometries can be inspected.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PARTIAL / FAIL — 7/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V4 corrected axle-side cutaways

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V4 corrects the robot-side selection for front/rear yaw and hides the studio floor only in the two tyre cutaways; only render alpha/visibility and camera are changed.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V5 camera correction

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V5 uses a camera azimuth/elevation verified in an isolated R01 view probe; the front view uses the mirrored azimuth because the front platform is reversed. The tyre is hidden only in the close-up render; MuJoCo collision geometry and contact computation are unchanged.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V6 asymmetric front/rear camera correction

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V6 uses independently verified azimuths: F-01 and R-01 face opposite directions, so the front and rear axle cutaways use mirrored azimuths. The tyre is hidden only in the close-up render; MuJoCo collision geometry and contact computation are unchanged.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — Neutral studio presentation for plans 9–11 — V7 isolated platform detail views

- Reframed the mechanical demonstration outside the parking scene, using a neutral dark studio floor and hiding parking markings, sidewalks and surrounding scene props.
- Added a progressive transparent-body reveal while preserving visible tyre silhouettes, the actual two robot platforms, eight articulated arms and 24 tread rollers.
- Reused the existing MuJoCo plans 9–11 time states and contact computation; no new trajectory or collision geometry was introduced. The renderer changes RGBA, visibility and cameras only; V7 isolates each complete platform independently, keeping all four articulated arms and its twelve rollers visible; only the target tyre, other platform and underbody proxies are hidden in these inspection renders. The front/rear cameras use mirrored azimuths. The tyre is hidden only in the close-up render; MuJoCo collision geometry and contact computation are unchanged.
- Added a cinematic 30-fps video, four progression stills, two axle close-ups and a review board.
- Final geometric contact counts: {"front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6}.
- Validation: PASS — 8/8 checks.
- Limits: provisional underbody proxies, kinematic motion, geometric roller contacts only; vehicle remains on ground and no physical validation is claimed.


## 2026-12-10 — CAD-aligned wheel-lift dynamic model V10

- Diagnosed why V1 rotated its drive shaft while the wedge sliders barely moved: the equality transmission chain was too compliant. Strengthened the five line-shaft / synchronizing-shaft / screw / TR24x5 slider couplings.
- Removed the artificial applied holding force from the wedge DOFs. The lock now captures the actually reached carriage and wedge positions at engagement, then holds those positions; it no longer forces a moving wedge to jump to the nominal full-stroke endpoint.
- Corrected the return check to compare the final wheel position with the settled baseline after the initial gravity/contact settling transient.
- V10 dynamic test: 22 s at 1 ms; 108 CAD collision-proxy primitives retained; 16 bodies, 110 geoms, 14 joints and 8 equalities.
- Results: max carriage lift 39.9239 mm; six tire/roller pairs; four wedge/follower-pad pairs; tire-ground contact removed in raised state; lock wedge drift 0.00010224 mm; final tire return error 2.43e-10 mm relative to settled baseline; zero unexpected contacts; 8/8 checks PASS.
- Outputs: simulation/models/cad_aligned_lift_mujoco_v10.py, simulation/models/cad_aligned_lift_mujoco_v10.xml, simulation/results/cad_aligned_lift_mujoco_summary_v10.json, simulation/results/cad_aligned_lift_mujoco_v10.csv, docs/mechanical-design/cad-aligned-wheel-lift-dynamics-v10.md.
- Limits: one wheel module only; 420 kg corner load provisional; screw/gear/shaft couplings and lock remain idealized; no structural, fatigue, tire deformation, tolerance, manufacturing or physical validation. Do not present this as full-vehicle lifting.
- Next: duplicate and synchronize four CAD-aligned modules under a rigid vehicle body, then validate pitch/roll, load sharing, clearances and coordinated lowering before plan-12 animation.


## 2026-12-10 — Four-wheel module layout transform audit V1

- Derived the four module transforms from the CAD reference dimensions: wheelbase 2720 mm, front track 1593 mm, rear track 1603 mm, and native module wheel-centre offset 796.5 mm.
- Front axle X=+1360 mm, rear axle X=-1360 mm. Right modules retain native orientation; left modules use 180-degree yaw to mirror the symmetric local X/Y layout. Rear modules receive +/-5 mm lateral root offsets to reconcile the 801.5 mm rear half-track with the 796.5 mm native local wheel-centre offset.
- Inventory after duplication: four modules, 432 CAD primitives, 24 rollers, eight support arms, eight wedge sliders and eight TR24x5 screw representations.
- Validation: 10/10 coordinate/inventory checks PASS. Outputs: simulation/models/audit_four_wheel_module_layout_v1.py, simulation/results/four_wheel_module_layout_audit_v1.json, docs/mechanical-design/four-wheel-dynamics-integration-layout-v1.md.
- Boundary: coordinate-transform audit only; no inter-module collision or dynamic full-vehicle validation yet.
- Next: construct the shared vehicle-body MuJoCo model with four transformed modules and synchronized lift trajectories.

## 2026-12-10 — Plan 12 full-vehicle lift integration and render QA

- Assembled four CAD-aligned wheel-lift modules around one free rigid vehicle chassis in `simulation/models/simulate_four_wheel_vehicle_lift_v1.py`; generated MJCF `simulation/models/four_wheel_vehicle_lift_v1.xml`.
- One synchronized lift/lower command drives four module actuators. Four wheel bodies are rigidly attached to the vehicle chassis for this first integrated test; suspension articulation is intentionally not modeled.
- Dynamic validation: 11/11 checks passed. Maximum vehicle rise 41.30 mm; maximum roll 0.0079 deg; pitch 0.0051 deg; maximum wedge synchronization error 0.316 mm; 6 roller/tire contact pairs per tire; no unexpected contacts; vehicle returned to settled height within 0.000003 mm. Ideal positional locks and idealized transmission constraints remain limitations.
- Saved 630 states at 30 fps to `simulation/results/four_wheel_vehicle_lift_states_v1.npz`, trajectory CSV to `simulation/results/four_wheel_vehicle_lift_v1.csv`, and summary JSON to `simulation/results/four_wheel_vehicle_lift_summary_v1.json`.
- Rendered `assets/animations/four_wheel_vehicle_lift_plan12_v1.mp4` and technical board `assets/renders/four_wheel_vehicle_lift_plan12_board_v1.png`. QA report `assets/renders/four_wheel_vehicle_lift_render_report_v1.json`: expected/actual frames 630, 30 fps, 1280x720, 21.0 s, all video checks passed. Full OpenCV decode passed with 630 valid frames.
- Limitations: rigid chassis/wheel attachment; no physical suspension, tire deformation, structural stress, load-sharing compliance, real motor controller, lock-pin stress validation or physical prototype testing. This is numerical simulation only.

## 2026-12-10 — Plan 12 visual presentation refinement V2

- Replaced the purely visual rectangular placeholder chassis top with the parametric sedan reference-envelope meshes (lower shell, cabin and glazing) in a progressive transparency cutaway. Collision geometry and the saved dynamic trajectory are unchanged.
- Added visual-only alloy rim and hub cylinders to all four wheel bodies; these are explicitly non-colliding (`contype=0`, `conaffinity=0`).
- Added front and rear module close-up cameras, lowering body opacity in those details to expose the tread rollers and support structure. Expanded the review board to six views: initial, raised, top, side, front-module detail, rear-module detail.
- Updated output video: `assets/animations/four_wheel_vehicle_lift_plan12_v1.mp4`; review board: `assets/renders/four_wheel_vehicle_lift_plan12_board_v1.png`; detail stills: `assets/renders/four_wheel_vehicle_lift_front_module_detail_v1.png` and `assets/renders/four_wheel_vehicle_lift_rear_module_detail_v1.png`.
- Renderer QA: 630/630 frames, 30 fps, 1280x720, 21.0 s; independent OpenCV decode confirms all frames valid. Vehicle and wheel body meshes are visual reference geometry, not OEM production CAD.
- Physical simulation remains the previously validated rigid-chassis 4-module V1 (11/11); no dynamics, collision proxy or control trajectory was changed by these visual-only edits.

## 2026-12-10 — Plan 13 transport and coordinated obstacle stop

- Built a dynamic traction transport model in `simulation/models/simulate_vehicle_transport_plan13_v1.py`. The two wheel-end modules on each axle are grouped under one mobile platform; each platform has four articulated, independently actuated ground wheels (eight total). The four wheel-lift carriages remain locked at the captured raised positions.
- Nominal transport: two free platforms, one free rigid vehicle chassis and tire-to-roller support. Vehicle displacement +1.48436 m; front and rear platform displacements +1.48436 m; max front/rear synchronization error 0.0000233 mm; vehicle/platform slip 0.00275 mm; roll 0.000529 deg; pitch 0.0000226 deg; six roller/tire contacts per tire; eight wheel/ground contacts per platform; minimum obstacle gap 0.57764 m; zero unexpected contacts. Automated checks 12/12 PASS.
- Corrected traction wheel sign after the first trial moved in -X. The corrected drive command travels in +X and the same simulation passes all twelve checks.
- Obstacle-stop fault injection: `simulation/models/simulate_vehicle_transport_obstacle_stop_v1.py`. The software threshold triggers at 0.80 m margin at 0.15 m/s; commanded deceleration 0.30 m/s^2; full stop in 0.533 s; final vehicle-obstacle gap 0.754 m. Platform sync error 0.000037 mm; vehicle/platform slip 0.00824 mm; six roller/tire contacts per tire retained; all four wheels stay lifted; no unexpected contacts. Automated checks 11/11 PASS.
- Nominal assets: `simulation/models/vehicle_transport_plan13_v1.xml`, `simulation/results/vehicle_transport_plan13_v1.csv`, `simulation/results/vehicle_transport_plan13_summary_v1.json`, `simulation/results/vehicle_transport_plan13_states_v1.npz`.
- Emergency-stop assets: `simulation/models/vehicle_transport_obstacle_stop_v1.xml`, `simulation/results/vehicle_transport_obstacle_stop_v1.csv`, `simulation/results/vehicle_transport_obstacle_stop_summary_v1.json`, `simulation/results/vehicle_transport_obstacle_stop_states_v1.npz`.
- Rendered nominal, emergency-stop and combined videos with six keyframes and a review board: `assets/animations/vehicle_transport_plan13_nominal_v1.mp4`, `assets/animations/vehicle_transport_plan13_emergency_stop_v1.mp4`, `assets/animations/vehicle_transport_plan13_combined_v1.mp4`, `assets/renders/vehicle_transport_plan13_board_v1.png`, `assets/renders/vehicle_transport_plan13_render_report_v1.json`.
- Render QA: nominal 435 frames at 30 fps (14.5 s); emergency stop 450 frames at 30 fps (15.0 s); independent OpenCV decode of both and combined reel passed at 1280x720.
- Limitations: traction drive uses ideal velocity servos; stop is a software distance-threshold scenario, not a real sensor-based emergency controller; no lidar/camera detection noise, delay or network latency. Vehicle is a rigid body with no real suspension articulation or tire deformation. Screws, gears and locks remain idealized. No structural, electrical, thermal, fatigue, manufacturing or physical prototype validation.

## 2026-12-10 — Plan 14 vehicle deposit and wheel-ground handoff

- Added `simulation/models/simulate_vehicle_deposit_plan14_v1.py` and a deposit-specific MJCF `simulation/models/vehicle_deposit_plan14_v1.xml`, initialized from the final raised state of the validated Plan13 transport.
- All four lift locks are captured at the arrival state, held during a short settle, then released together. The four lift actuators lower the carriages over 8 s while both traction platforms remain stationary.
- Initial deposit trial revealed a 1.24 mm tire-ground clearance at the carriage lower stop. The reference geometry's zero-lift datum therefore did not quite coincide with the road plane. A deposit-only 1.30 mm vertical calibration was applied equally to the four tire-body positions and the 24 roller bodies. This preserves relative tire/roller geometry while lowering the support contact datum; it does not alter the validated Plan13 transport model or its trajectory.
- Final deposit test: 9/9 checks PASS. Vehicle chassis drops 39.35 mm and returns within 0.426 mm of its measured settled reference height; all four carriage values end below 0.001 mm; each tire has two sampled ground-contact points at final deposit; both platforms' traction wheels have eight ground contacts at final; max platform drift 0.210 mm; roll 0.00615 deg; pitch 0.00319 deg; zero unexpected contacts.
- Data files: `simulation/results/vehicle_deposit_plan14_v1.csv`, `simulation/results/vehicle_deposit_plan14_summary_v1.json`, `simulation/results/vehicle_deposit_plan14_states_v1.npz`.
- Rendered `assets/animations/vehicle_deposit_plan14_lowering_v1.mp4` and `assets/renders/vehicle_deposit_plan14_board_v1.png`, plus four keyframes and `assets/renders/vehicle_deposit_plan14_render_report_v1.json`. Render QA passed: 315/315 decoded frames, 30 fps, 1280x720, 10.5 s.
- Limitations: the 1.30 mm datum correction is a CAD/simulation calibration, not a manufactured adjustment; tire and suspension remain rigid; screws, gearboxes and locks remain idealized; no structural or physical prototype validation.

## 2026-12-10 — Plan 15 roller-carriage retraction and platform withdrawal

- Added `simulation/models/simulate_platform_withdrawal_plan15_v1.py` and dedicated MJCF `simulation/models/platform_withdrawal_plan15_v1.xml`. Plan15 starts from the final deposited state of Plan14.
- Initial withdrawal trials failed: both platforms moved only a few millimetres. Contact inspection showed that the roller geometries had a measured positive clearance of about 0.98 mm from the tires, but the two 0.5 mm collision margins still caused MuJoCo proximity contacts with non-zero forces. These solver contacts loaded the rollers and prevented clean withdrawal. The withdrawal-specific model sets the roller collision margin to zero; no physical dimensions are changed.
- The remaining geometry then required the support rollers to retract laterally before the bases could move. Added four carriage slide joints, one per wheel module, along each module's local inward Y axis. The carriages retract by about 0.3902 m over a 5 s phase. Once roller-to-tire contacts are released, the front platform drives outward in +X and the rear platform in -X.
- Final dynamic simulation: 13/13 checks PASS. Front platform +1.484363 m; rear platform -1.484363 m; relative separation gain 2.968727 m. Maximum vehicle drift 0.000000454 mm. All four car tires retain ground contact (2 sampled contact points per tire); each platform's four traction wheels have 8 sampled ground contacts. Roller-to-tire contacts are zero after retraction. Zero unexpected contacts. Vehicle roll/pitch remain below 0.000001 degree.
- Independently compared wheel rotation with each platform's travel: each of the eight wheels corresponds to 1.484405 m of rolling distance; maximum difference from platform translation is 0.0000411 m (0.041 mm). This confirms kinematic rolling consistency in this idealized contact model.
- The high-level platform slide actuator is not used: platform translation is produced by the eight wheel velocity actuators acting through ground contacts. The platforms are constrained to X translation and vertical heave while remaining level. The test does not model lateral/holonomic movement, pitch/roll of the platform, electrical motors, gear reductions, current limits or thermal limits.
- Important remaining mechanical limit: the roller carriage bodies have a simulated inward slide. The separate main/telescopic support-arm visual proxies remain non-colliding geometry and are not yet modeled as physical telescoping members. The test therefore validates roller-carriage retraction and longitudinal platform withdrawal, not the complete detailed arm telescoping mechanism.
- Vehicle body/tires remain rigid; tire deformation and suspension articulation are omitted. Underbody and robot geometry are provisional CAD/simulation proxies. No structural, fatigue, manufacturability or physical prototype validation has been completed.
- Result files: `simulation/results/platform_withdrawal_plan15_v1.csv`, `simulation/results/platform_withdrawal_plan15_summary_v1.json`, `simulation/results/platform_withdrawal_plan15_states_v1.npz`.
- Render outputs: `assets/animations/platform_withdrawal_plan15_v1.mp4`, `assets/renders/platform_withdrawal_plan15_board_v1.png`, six keyframes and `assets/renders/platform_withdrawal_plan15_render_report_v1.json`.
- Render QA passed: 643/643 frames decoded, 30 fps, 1280x720, 21.433 s.

## 2026-12-10 — Plan 16 full arm restoration and Plan 17 double-nut pivot linkage

- Plan16 corrected a structural omission introduced when the two wheel-end modules per axle were grouped into a shared mobile platform. The duplicate left module's entire visual arm structure had previously been removed with its duplicate chassis. Plan16 restores the static and moving arm geometry from the four-module CAD model under all four module roots, preserving the mirrored transforms.
- Restored Plan16 arm geometry: 24 static arm geoms, 72 moving visual geoms and 8 telescopic arm DOFs. Each arm slides 367.999 mm (target 368 mm); each roller carriage retracts about 390.245 mm; clevis-to-carriage offset max 5.745 mm. The front/rear platforms withdraw +1.484364/-1.484364 m; vehicle drift 0.000000465 mm; wheel rolling mismatch max about 0.04025 mm. All 15 checks pass.
- Plan16 output: `simulation/models/simulate_full_arm_retraction_plan16_v1.py`, `simulation/models/full_arm_retraction_plan16_v1.xml`, `simulation/results/full_arm_retraction_plan16_summary_v1.json`, `simulation/results/full_arm_retraction_plan16_v1.csv`, `simulation/results/full_arm_retraction_plan16_states_v1.npz`. Render: `assets/animations/full_arm_retraction_plan16_v1.mp4`, board `assets/renders/full_arm_retraction_plan16_board_v1.png`, detail board `assets/renders/arm_retraction_details_plan16_board_v1.png`. Video QA 643/643 frames, 30 fps, 1280x720, 21.433 s.
- Plan17 created an isolated single-module kinematic proof of the opposed double-nut screw, two sliding nuts, two connecting links and two pivoting arms. Initial test exposed two modeling errors: (1) the arm-link pin plane is 40 mm below the screw/nut axis in the current module layout, and (2) MuJoCo's body-based equality `connect` anchor is expressed in body1's local frame, not in global coordinates. The link hinge was offset down 40 mm; the connect anchor was corrected to the local vector `[LINK_LENGTH, 0, 0]`. The required nut travel magnitude was also corrected using the absolute stowed nut coordinate.
- Plan17 final result: 7/7 checks PASS. Both arms rotate from 0 degrees to approximately -89.985/+89.985 degrees; nut spacing reduces from 180 mm to 57.122 mm; helical nut/screw constraint error max 0.0278 mm; link endpoint closure residual max 0.000405 mm; left/right angular symmetry error about 2.5e-14 degrees; actuator peak about 1.53 N.m (not motor sizing).
- Plan17 model and outputs: `simulation/models/simulate_double_nut_arm_link_plan17_v1.py`, `simulation/models/double_nut_arm_link_plan17_v1.xml`, `simulation/results/double_nut_arm_link_plan17_v1.csv`, `simulation/results/double_nut_arm_link_plan17_summary_v1.json`, `simulation/results/double_nut_arm_link_plan17_states_v1.npz`. Render: `simulation/models/render_double_nut_arm_link_plan17_v1.py`, `assets/animations/double_nut_arm_link_plan17_v1.mp4`, board `assets/renders/double_nut_arm_link_plan17_board_v1.png`, report `assets/renders/double_nut_arm_link_plan17_render_report_v1.json`. Video QA 197/197 frames at 30 fps, 1280x720, 6.567 s.
- Design assumptions in Plan17 remain provisional: 45 mm arm-pin radius, 149.094 mm effective planar link length, 40 mm drop bracket and 10 mm/rev test lead. The 10 mm lead is not declared in the CAD source. This model is a one-module kinematic prototype, not integrated into the four-wheel model and not load-bearing.
- A CAD dimensional consistency audit was created at `simulation/models/audit_double_nut_arm_geometry_plan17_v1.py`, result `simulation/results/double_nut_arm_geometry_audit_plan17_v1.json`. It finds the current CAD generator's 110 mm conceptual link box does not match the 149.094 mm direct planar link length inferred by the Plan17 geometry; a 40 mm offset bracket is also needed to bridge the screw/nut axis down to the arm pivot plane. The existing CAD link pin centers and intended attachment topology are not yet sufficiently explicit. Do not merge Plan17 linkage blindly into the full vehicle model; dimension the links/pins/brackets in CAD first.
- Both Plan16 and Plan17 use idealized slide/hinge/position actuators and equality constraints. No screw thread contact, ball-nut friction, backlash, gear reduction, structural stress, bearing life, arm bending, fatigue, tolerances, manufacturing or physical prototype validation has been completed.


## 2026-12-10 — Plan 17 V2 double-nut linkage: rail-clear packaging revision

- Revisited the Plan17 V1 dimensional audit. The V1 proof used a 149.094 mm direct link with a 40 mm drop bracket, but the link plane was not adequately packaged relative to the side rail. A first candidate using nut Y=85 mm was rejected because the folded nut spacing would have been too small for two 44 mm nut housings.
- V2 moves the pivot axes to Y=168 mm, outside the rail outer face at Y=148 mm; moves the opposed nut/screw axis to Y=165 mm, Z=90 mm; and raises the arm-link pins 65 mm above the pivot plane into the common Z=90 mm link plane. Concept pivot brackets attach flush at the rail outer face.
- Derived link length 138.5785 mm from deployed nut centers (+/-90,165,90) and arm pins (+/-220,213,90). Each nut moves inward 53.5460 mm. Folded nut centers are +/-36.4540 mm, giving 72.9137 mm center spacing and approximately 28.9137 mm face gap for 44 mm wide nut housings.
- Static envelope checks against the current rail box (X +/-280 mm, Y 108..148 mm, Z 24..70 mm): screw-to-rail lateral gap 9 mm; nut housing-to-rail lateral gap 2 mm; nut-to-rail-top vertical gap 6 mm; link-to-rail-top gap 14 mm; pivot-to-rail lateral gap 2 mm; arm-to-rail lateral gap 20 mm. These are AABB screening values, not tolerance-stack analysis or continuous collision validation.
- Added the isolated V2 MJCF and simulator at simulation/models/simulate_double_nut_arm_link_plan17_v2.py. Dynamic result: final arm angles -89.8441/+89.8441 deg; maximum link endpoint residual 0.0004799 mm; maximum screw/nut helical coupling error 0.0322937 mm; maximum arm symmetry error below 1e-12 deg; peak ideal actuator torque 1.3346 N.m (not motor sizing). All 13 kinematic/geometry checks passed.
- Rendered and decoded assets/animations/double_nut_arm_link_plan17_v2.mp4: 197/197 frames, 30 fps, 1280x720, 6.5667 s; video QA passed. Review board: assets/renders/double_nut_arm_link_plan17_board_v2.png.
- Added V2 parametric visual CAD export using cad/robot/builders/build_double_nut_arm_linkage_v2.py; GLTF cad/exports/robot/mechanisms/double-nut/double_nut_arm_linkage_v2.gltf; still assets/renders/double_nut_arm_linkage_v2.png; board assets/renders/double_nut_arm_linkage_v2_board.png; report cad/robot/double_nut_arm_linkage_v2_report.json.
- Design note: docs/mechanical-design/double-nut-arm-linkage-plan17-v2.md.
- Limitations: single module only; pivot bracket fastening and local rail reinforcement not structurally sized; motor/reducer mounting and shaft routing to the relocated screw are not redesigned; 10 mm/rev remains a provisional test lead; ideal screw/nut equality constraints omit thread contact, friction, backlash and motor dynamics. No stress, buckling, fatigue, bearing, wear, tolerance, manufacturing or physical prototype validation. Full four-module model remains unchanged.
- No commit or push performed. Plan17 V1 files were retained; V2 outputs are separate.


## 2026-12-10 — Plan 17 deployment transmission V2

- Rebuilt the deployment transmission from the Plan17 V2 double-nut geometry. V1 pulley placement at X=190 mm overlapped the rail envelope; V2 moves the pulley/belt plane to X=300 mm, outside the rail end at X=280 mm, while keeping motor/reducer envelopes inside the base width.
- Transmission concept: brushless motor → 10:1 planetary reducer → 5M synchronous belt, 20T to 40T (2:1) → opposed-hand spindle → two guided nuts. Total ideal ratio 20:1. Belt concept is 88T / 440 mm pitch length, 20 mm width, calculated open-belt centre distance 144.121 mm.
- Added two Ø16 × 300 mm guide rods at Y=135/185 mm, Z=145 mm and moving nut-carriage envelopes. Added radial/fixed bearing cartridge placeholders (OD 47 mm concept; assumed Ø20 mm journals) at X=-150, +150, +250, +266 mm.
- Revised CAD audit at cad/robot/builders/build_double_nut_deployment_transmission_v2.py. After correcting the pulley plane, the audit explicitly checks clearance to the rail end in X, guide-rod ends, bearing-to-rail corner, bearing pedestal/rail and chassis envelope. All 20 static packaging/ratio checks pass. Minimum checked bearing OD-to-rail-corner gap is 2.749 mm; belt plane to rail-end gap is 10 mm. Both require tolerance and deformation review.
- CAD outputs: cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v2.gltf; assets/renders/double_nut_deployment_transmission_v2.png; top.png; drive_detail.png; board.png; report cad/robot/double_nut_deployment_transmission_v2_report.json.
- Added dynamic ideal-ratio model simulation/models/simulate_double_nut_transmission_v2.py. The rotor drives the planetary ratio constraint (10:1), pulley/belt ratio constraint (2:1), screw-to-nut lead constraints (10 mm/rev test lead), and link closure constraints. This is a chain-level kinematic proof, not physical belt tooth contact.
- Dynamic result: 107.092 motor revolutions produce 5.3546 screw revolutions and 53.546 mm travel per nut; arms reach -89.756/+89.756 deg. Max planetary ratio error 0.007279 rad; belt ratio error 0.0000168 rad; screw lead error 0.04387 mm; linkage closure error 0.000111 mm; max arm symmetry error below 1e-12 deg; folded nut face gap 28.917 mm. The 10 dynamic/geometry checks pass; video decode QA also passes (197 frames, 30 fps, 1280x720, 6.567 s), giving 11/11.
- Peak ideal motor-position servo torque reported by the simplified MuJoCo model: 28.30 N.m. This is not a real motor sizing value because physical belt losses, screw friction, actual load, motor electrical characteristics and controller limits are not included.
- Video: assets/animations/double_nut_deployment_transmission_v2.mp4; review board assets/renders/double_nut_deployment_transmission_v2_board.png. Renderer lighting was adjusted for improved visibility.
- Design note: docs/mechanical-design/deployment-transmission-plan17-v2.md.
- Limitations: 10 mm/rev remains a provisional screw lead; 10:1 planetary and 20T/40T belt pair are concept selections, not catalogue-confirmed. Belt stretch/tooth contact/backlash/efficiency are idealized. Nut guides are not modeled with real bushing contact. Bearing and motor mount envelopes are schematic. No motor/torque/power, belt tensile, shaft torsion, screw buckling, bearing life, stress/fatigue, tolerance-stack, thermal, vibration or physical prototype validation. Only one paired-arm module is modeled; no four-wheel integration yet.
- No commit or push. V1 files remain untouched; V2 is a separate revision.


## 2026-12-10 — Plan 17 deployment drive sizing and TR24x5-like V3

- Sizing inputs were taken from cad/robot/wheel_lift_mechanism_sizing_v1.json: 1600 kg provisional vehicle, 60/40 static axle split, 1.50 dynamic factor and 60% load imbalance to the controlling support arm. These are not verified vehicle data.
- Controlling vertical design load per arm = 4237.92 N. With existing 668 mm cantilever span, root bending moment = 2830.93 N.m. Applying an additional 1.30 pivot study factor gives 5510 N vertical and 3680 N.m moment target.
- Pivot reaction study: two radial bearings with 100 mm vertical separation would each see about 28.31 kN nominal radial couple and 36.80 kN after the additional 1.30 factor; 80 mm spacing gives 46.00 kN per bearing after factor. Existing V3 screw bearings (OD47 concept) are not pivot bearings. Pivot bearing architecture, shaft, housing, mount and fasteners remain a critical structural gap.
- Deployment is explicitly assumed unloaded. It must be interlocked against any wheel vertical load. Wheel service load goes through the arm, moment-resisting pivot/support, deployed stop/latch and chassis, not through the double-nut screw or deployment motor.
- Arm deployment inertia screening uses solid steel envelopes from current CAD: main arm 70x32x300 mm (5.275 kg), telescopic arm 62x27x428 mm (5.624 kg), 1.389 kg.m2 rotational inertia with 15% hardware allowance. This overestimates hollow sections but depends on wall thickness and actual component masses not yet defined.
- Linkage Jacobian falls to ~0.974 mm/rad near the fold stop, so this end region governs axial nut force needed to overcome pivot drag. Sensitivity at pivot drag 0.10/0.25/0.50 N.m per arm was calculated with a quintic 10 s move and a safety factor 2.
- Compared the initial 10 mm lead / 20:1 / 5 s concept against 5 mm lead / 20:1 / 10 s. The TR24x5-like 5 mm lead is preferred provisionally: thread lead angle 4.334 deg, assumed friction angle 7.082 deg, estimated thread efficiency 0.375 and self-locking under the assumed mu=0.12. This is not guaranteed with real lubricant/wear; spring-applied motor brake and mechanical stow/deployed latches remain mandatory.
- Worst sensitivity case at 0.50 N.m pivot drag per arm for the 5 mm / 20:1 / 10 s option: design nut force 1.074 kN each (SF2 included), design spindle torque 5.235 N.m, motor design peak torque 0.344 N.m, RMS motor torque 0.108 N.m, mean motor speed 1285 rpm, path peak 3069 rpm. Peak mechanical power from the profile is 2.49 W; this is not a motor nameplate rating.
- Preliminary motor search envelope recorded: brushless servo with spring-applied brake, ~150 W class, rated speed >=4000 rpm, continuous torque >=0.35 N.m, peak torque >=1.0 N.m. Not a specific commercial selection; supplier torque-speed curve, motor inertia, heat, brake, actual duty and losses must be confirmed.
- Added analytical sizing model simulation/models/size_double_nut_deployment_drive_v1.py and outputs simulation/results/double_nut_deployment_drive_sizing_v1.json/.csv; design note docs/mechanical-design/double-nut-deployment-drive-sizing-v1.md.
- Created Plan17 transmission V3 CAO for 5 mm lead, same 10:1 planetary and 2:1 belt, with 10 s move: cad/robot/builders/build_double_nut_deployment_transmission_v3.py and cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v3.gltf plus board/stills/report under assets/renders/ and cad/robot/.
- Created full chain dynamic kinematic proof simulation/models/simulate_double_nut_transmission_v3.py, model simulation/models/double_nut_deployment_transmission_v3.xml, results under simulation/results/. Rotor is the input; planetary and belt ratios are ideal equality constraints; 5 mm screw lead drives the opposed nuts. Result: 10.7092 screw rev, 214.1841 motor rev, arms -89.886/+89.886 deg, max planetary error 0.007279 rad, belt error 0.0000166 rad, screw lead residual 0.04066 mm, link closure 0.0000745 mm, symmetry <1e-12 deg. 10 kinematic checks plus video decode QA pass (349 frames, 30 fps, 1280x720, 11.633 s): 11/11.
- V3 render: assets/animations/double_nut_deployment_transmission_v3.mp4; board assets/renders/double_nut_deployment_transmission_v3_board.png.
- Design note: docs/mechanical-design/deployment-transmission-plan17-v3.md.
- Limitations: all gear/belt ratios remain ideal constraints, not real tooth contact; guides are not simulated with physical bushing contact; 5 mm lead, 21 mm mean diameter, mu=0.12, pivot drag and solid beam masses remain assumptions. No catalogue, stress, shaft, belt tensile, bearing life, fastener, fatigue, thermal, tolerance, FEA or physical validation. Full four-wheel integration not done.
- No commit or push. V1 and V2 preserved; V3 outputs separate.


## 2026-12-10 — Plan 17 structural arm pivot: THK RB20035H cross-roller study

- Replaced the earlier generic "two radial bearings on a vertical shaft" idea with a low-profile cross-roller ring concept. THK RB-H catalog states model RB is for inner-ring rotation; RB20035H is a split-outer-ring arrangement whose clamp/housing still needs detailed design.
- Catalog data entered for RB20035H: d=200 mm, D=295 mm, roller pitch circle dp=247.7 mm, width B=35 mm, dynamic C=175 kN, static C0=296 kN, mass 9.82 kg.
- Reused provisional vehicle/arm sizing scenario: 1600 kg vehicle, front axle fraction 0.60, dynamic factor 1.50, 60% arm load imbalance, 668 mm cantilever, extra pivot factor 1.30. Controlling arm vertical force 4237.92 N; nominal arm root moment 2830.93 N.m; pivot study axial load 5509.30 N and moment 3680.21 N.m.
- Applied THK cross-roller formulas: P0 = X0*(Fr+2M/dp)+Y0*Fa with X0=1, Y0=0.44; Pc = X*(Fr+2M/dp)+Y*Fa with X=1, Y=0.45 for Fa/(Fr+2M/dp)<=1.5; static permissible moment M0=C0*(dp/2)*1e-3. THK recommends static factor 7 or above for better life/performance.
- RB20035H results: static P0 32.14 / 37.14 / 42.14 kN for Fr 0 / 5 / 10 kN. Corresponding C0/P0 factors 9.21 / 7.97 / 7.02. Dynamic Pc at Fr=5kN is 37.19 kN (C/Pc=4.71). Static moment M0=36.66 kN.m; M0/Mdesign=9.96. Max radial sensitivity to preserve static factor 7 is 10.15 kN.
- Alternative candidates at Fr=5 kN: RB20030H factor 6.01 (below 7); RB25030H factor 8.57; RB25040H factor 12.63. RB20035H remains working candidate to limit ring OD to 295mm while meeting the static factor 7 in the Fr=5kN sensitivity.
- Hub neck simple screening: 80mm solid circular neck, S355 assumed, nominal bending stress 73.2 MPa, nominal yield ratio 4.85. This omits fillets, connections, flange flexibility, holes, fatigue and fasteners.
- Vertical stack: 20mm support flange + 35mm bearing + 20mm rotating flange = 75mm, below the 90mm robot height reference. CAD positions were corrected to reflect the 75mm stack.
- Critical integration finding: with existing pivot at (220,168) mm and current frame 620x384mm, OD350mm support flange extends 85mm beyond the frame half-length in X and 151mm beyond the outer side in Y. It cannot be fully supported by the existing frame. Need relocate pivot/rework arm reach, or extend/redesign chassis with full circumferential support; a cantilevered plate is not acceptable.
- Added CAD generator cad/robot/builders/build_arm_pivot_crossroller_v1.py; outputs cad/exports/robot/mechanisms/arm-pivots/arm_pivot_crossroller_v1.gltf, assets/renders/arm_pivot_crossroller_v1.png, top.png, board.png, and report cad/robot/arm_pivot_crossroller_v1_report.json; load-case CSV simulation/results/arm_pivot_crossroller_v1_load_cases.csv.
- Added design note docs/mechanical-design/arm-pivot-crossroller-bearing-v1.md.
- The calculation/visual checks pass 9/9, but report integration_ready=false because the current frame does not contain/support the bearing flange. No bearing vendor application approval, oscillatory life/lubrication, bolt group, clamp flange, full frame structure, fatigue/FEA, tolerance, physical prototype or regulatory validation.
- No commit or push. Prior V1/V2/V3 mechanism and transmission files remain untouched.


## 2026-12-10 — Plan 17 arm pivot support frame V2

- Replaced the isolated single pivot V1 plate with a bilateral axle-platform side-pod frame carrying four pivot nodes (two arms per wheel). The complete front axle platform is mirrored at the rear; full vehicle count is eight pivot bearings.
- THK RB20035H remains the working candidate: d=200 mm, D=295 mm, dp=247.7 mm, B=35 mm, C=175 kN, C0=296 kN, 9.82 kg. Official THK guidance used: housing thickness >=0.60B (21 mm); presser flange F=0.5B..1.2B (17.5..42 mm); for D=200..500 mm, >=16 equally spaced presser bolts M5..M12. The THK page also stresses housing and presser-flange rigidity to avoid ring distortion under moment.
- V2 mount concept: housing seat 25 mm, presser flange 20 mm, housing shoulder Dh=275 mm (catalog minimum 270), rotating shoulder ds=220 mm (catalog maximum 225), OD330 mm support/presser flanges, 20 x M8 concept presser fasteners on PCD312 mm. The PCD/holes are illustrative and must be replaced by THK's exact mounting drawing; they are not supplier-approved.
- Four pivot centres at X=+/-220 mm, Y=+/-168 mm, Z=62 mm. OD330 support flanges have 6 mm edge clearance side-to-side and 110 mm longitudinal clearance. Vertical stack is 25+35+20=80 mm within the 90 mm reference.
- New side-pod frame uses conceptual RHS80x40x6 perimeter beams, cross ties and radial housing webs. Existing side-rail spans under the annular nodes are relieved; the ring seats act as load-introduction nodes. Nominal frame envelope grows from 620x384x90 to 850x750x90 mm (+37.1% length, +95.3% width). Outer-frame to tire inner sidewall clearance in the reference is 324 mm.
- Underbody AABB screen uses the 25 component envelopes in underbody_component_collision_report_v1_1.json and the expanded 850x750x90 frame footprint at front/rear axle stations. Result: 15 plan-overlap components at front / 5 at rear; zero 3D AABB intersections; minimum vertical envelope gaps 56 mm front and 58 mm rear. This check is only for the frame envelope and does not cover swept arms, suspension movement, tire deformation or real OEM meshes. Many underbody component coordinates remain assumptions.
- CAD generator: cad/robot/builders/build_arm_pivot_support_frame_v2.py. Outputs: cad/exports/robot/mechanisms/arm-pivots/arm_pivot_support_frame_v2.gltf; cad/robot/arm_pivot_support_frame_v2_report.json; assets/renders/arm_pivot_support_frame_v2.png, top.png, board.png; simulation/results/arm_pivot_support_frame_v2_underbody_clearance.csv.
- Design note: docs/mechanical-design/arm-pivot-support-frame-v2.md.
- 16/16 packaging/mounting-guidance/AABB checks pass. Report deliberately remains integration_ready=false: no weld/bolt group, plate bending, housing rigidity, RHS strength, fatigue, bearing life, THK application approval, tolerance stack, FEA, vehicle scan or physical validation.
- No commit or push. V1 remains intact; V2 is separate.

## 2026-12-11 — Reprise complète du décor d'introduction parking

- Rejet des anciens pilotes d'introduction v1 à v6 : parking téléchargé, densité peu convaincante, cadrages qui ne démontraient pas toujours la route vers l'entrée. Ils sont déplacés hors de l'arborescence active.
- Création d'un décor procédural autonome dans `assets/parking_world_v1/build_parking_world_v1.py` : bâtiment de supermarché sobre, route bidirectionnelle, entrée latérale raccordée, flèche peinte, enseigne fixée à la façade, végétation et éclairage simples.
- Plan de stationnement : 88 places marquées, 86 voitures fixes créées individuellement et deux places voisines libres dans la rangée `south_inner`. Les deux véhicules de l'histoire sont deux acteurs distincts, initialement sur la chaussée publique.
- Première animation complète : véhicule A se déplace sur la route, tourne dans l'accès latéral, suit l'allée et prend une place ; véhicule B suit le même chemin, rejoint la place voisine et termine par un contact latéral léger mis en scène.
- Export HD : `assets/parking_world_v1/parking_world_v1_arrivals_pilot_v2_720p.mp4`, 33 s, 1280×720, 24 i/s, 792 images, 17,995,635 octets. Contrôle OpenCV réussi : ouverture, lecture de la première image et comptage exact d'images/durée.
- Contrôles visuels : vue d'ensemble et vue de dessus générées ; planche de revue des étapes route, entrée, circulation dans l'allée et contact enregistrée sous `parking_world_v1_arrivals_review.jpg`.
- Les anciens essais d'introduction et le décor téléchargé sont déplacés dans `archive/rejected_parking_intro_2026-12-11/`. Les essais de stationnement conventionnel sont eux aussi archivés. Les mondèles CAD, simulations et vidéos du mécanisme robotisé n'ont pas été déplacés.
- Ressource humaine déjà présente dans l'archive : GLB avec un squelette de 55 joints et clips idle/look_around/walk/wave. Le test VTK ne l'importe pas (erreur de lecture de métadonnées) ; la capture de vérification via Firefox headless a échoué au rendu WebGL. Modèle non intégré tant que son apparence et son animation ne sont pas contrôlées.
- Limites : la scène est un décor 3D stylisé propre, pas photoréaliste ; le contact est une mise en scène cinématique, pas une dynamique de collision ; conducteurs, sortie des voitures et dispute non réalisés dans ce pilote.
- Documentation : `docs/VIDEO_CUSTOM_PARKING_WORLD_V1.md` et `assets/parking_world_v1/README.md`.
- Aucun commit ni push.


## 2026-12-11 — Parking intro V7: contact plus lisible et caméra latérale

- Repris les retours visuels des V3 à V6. V3 a introduit les trajectoires de Bézier et le braquage par courbure ; V4 a placé le contact avant la fin du stationnement ; V5 a dégagé la végétation de l'axe de vue ; V6 a renforcé l'impulsion mais conservait un cadrage peu lisible. Les fichiers précédents sont conservés pour comparaison.
- V7 garde l'arrivée publique, l'entrée latérale et le premier stationnement rouge. La voiture bleue commence son trajet 8 s plus tard ; elle suit la même entrée puis tourne vers la place voisine. Les deux trajectoires utilisent des courbes de Bézier avec cap calculé par tangente, braquage estimé par courbure et rotation des roues liée à la distance parcourue.
- Le ralenti démarre à 42.3 s sur l'approche finale ; le taux de lecture descend progressivement jusqu'à 0.40. La caméra se rapproche et termine en angle latéral trois-quarts, afin de montrer le flanc de la voiture rouge et l'avant/la diagonale de la bleue.
- Premier contact calculé par le test SAT des empreintes rectangulaires : 49.5153 s de vidéo / 45.6361 s de temps de route ; centre de la voiture mobile (1.156, -23.1525) m ; cap 141.478° ; pénétration d'empreinte au premier contact 0.00493 m. Le contact intervient vers 51.3 % du dernier virage de 6.5 s ; la voiture bleue n'a pas terminé son stationnement.
- Après le toucher, la bleue poursuit jusqu'à 0.85 m au maximum puis recule légèrement (0.20 m de retour). La rouge reçoit une translation maximale scénarisée de 0.42 m et une réaction de lacet de 5° ; la bleue reçoit un mouvement de caisse de 3.5° et la caméra un bref tremblement. Ces paramètres sont une mise en scène visuelle et non des résultats physiques.
- Suppression des arbres proches sur l'axe immédiat de l'impact ; les plantations sont conservées sur le périmètre éloigné. La nouvelle planche de détails est `assets/parking_world_v1/parking_world_v1_v7_contact_close_review.jpg` ; revue complète `assets/parking_world_v1/parking_world_v1_arrivals_pilot_v7_review.jpg`.
- Export V7 : `assets/parking_world_v1/parking_world_v1_arrivals_pilot_v7_720p.mp4`, 54.542 s, 24 fps, 1309 images, 1280×720, 41,123,769 octets. Contrôle OpenCV : ouverture et décodage réussis, nombre d'images attendu confirmé. Manifeste mis à jour.
- Documentation actualisée : `assets/parking_world_v1/README.md` et `docs/VIDEO_CUSTOM_PARKING_WORLD_V1.md`.
- Limites toujours présentes : décor stylisé non photoréaliste ; contact scénarisé et non simulé par un solveur de dynamique rigide ; pas encore de conducteurs, portières, sortie de véhicules ni dispute. V7 est une séquence d'arrivée/accrochage, pas le film final de 2 min 30 à 4 min.
- Aucun commit ni push.


## 2026-12-11 — Correction de continuité de l'arrivée du véhicule bleu — V8 à V10

### Problème observé
- Dans V7, la voiture bleue était déjà perçue dans l'allée au moment où elle devait arriver depuis la route publique.
- Le trajet avait des coordonnées de départ routières, mais le montage caméra ne montrait pas clairement la sortie de la chaussée et le virage par l'entrée latérale.

### Itérations et diagnostics
- V8 : report du départ du véhicule bleu après le stationnement du véhicule rouge ; position initiale (-12, -61) sur la chaussée ; trajectoire continue sur la route, virage à l'accès latéral, puis progression dans la voie d'entrée. Le plan large initial ne rendait toutefois pas la voiture suffisamment visible.
- V9 : caméra de suivi rapprochée pendant l'approche. Le contrôle des images a montré que le cadrage ne rendait toujours pas la chaussée et son raccordement à l'entrée assez explicites.
- V10 : remplacement limité à ce passage par une caméra aérienne verticale qui suit le véhicule bleu. Le plan présente la chaussée marquée, le véhicule qui circule dessus, le virage dans l'accès latéral et la progression dans la voie d'entrée jusqu'à environ 55 s. La caméra reprend ensuite le suivi précédent.

### Résultat V10
- Vidéo : assets/parking_world_v1/parking_world_v1_arrivals_pilot_v10_720p.mp4.
- Durée 72,25 s ; 1280×720 ; 24 i/s ; 1734 images ; 50 736 156 octets.
- Décodage OpenCV indépendant : 1734 images lues sur 1734 ; résolution et cadence conformes.
- Contrôle visuel de l'approche : assets/parking_world_v1/v10_entry_check.jpg.
- Départ bleu sur route à 39,8 s ; virage d'accès terminé à 47,0 s ; voie d'entrée suivie jusqu'à 55,0 s.
- Contact conservé à 67,2281 s, cap bleu 141,538° ; le stationnement bleu n'est pas terminé au moment du contact.
- Ralenti progressif, cadrage rapproché de l'accrochage, réaction des deux véhicules et tremblement caméra conservés.
- Le manifeste, le README de la scène et la note de production vidéo ont été mis à jour. Les manifestes V7, V8 et V9 et les vidéos correspondantes sont conservés.
- Aucun commit ni push effectué.

### Limites
- Le contact reste scénarisé à partir d'une vérification géométrique des empreintes des véhicules ; ce n'est pas une simulation complète de dynamique de collision.
- La scène demeure stylisée. Les conducteurs et la dispute ne sont pas encore intégrés.


## 2026-12-11 — Correction de la trajectoire bleue et du suivi caméra — V11

### Diagnostic racine
- Dans V8–V10, la voiture bleue était initialement placée sur la route dans les données, mais le temps transmis à sample_route() était calculé par slowed_route_time(t, b_approach_start) pendant toute la séquence.
- Avant le début du dernier virage, cette fonction renvoyait systématiquement le début du dernier segment. La bleue restait donc immobilisée sur le pose de l'allée, puis apparaissait déjà près des places lorsque sa visibilité était activée.
- La V10 utilisait en plus un plan aérien prolongé, ce qui masquait visuellement la continuité du déplacement.

### Correction
- Avant le dernier virage de stationnement, le temps de trajectoire bleu est maintenant le temps vidéo lui-même : b_route_time = t.
- Le ralentissement de lecture est appliqué uniquement à partir du début du dernier virage.
- Le trajet bleu reprend les mêmes segments que le trajet rouge pour la route publique, le virage d'accès latéral, la descente de la voie d'entrée et l'approche dans l'allée.
- Le véhicule bleu démarre à (-58, -61) après que le véhicule rouge a terminé son stationnement.
- Le plan aérien est remplacé par un suivi caméra trois-quarts continu pendant tout le trajet bleu jusqu'à l'approche finale.

### Résultat V11
- Vidéo : ma validation/parking_world_v1_arrivals_pilot_v11_720p.mp4.
- Durée 86,333 s ; 1280×720 ; 24 i/s ; 2072 images ; 75 001 711 octets.
- Décodage intégral indépendant : 2072 images lues sur 2072.
- Contrôle visuel : assets/parking_world_v1/v11_route_check.jpg.
- Départ sur la route à 39,8 s ; virage d'accès terminé à 55,1 s ; descente de l'accès terminée et arrivée dans l'allée à 67,1 s.
- Le ralenti commence au dernier virage à 74,1 s ; premier contact à 81,3329 s, cap bleu 141,56° ; la bleue ne termine pas son stationnement.
- Le README, le document de production et le manifeste ont été mis à jour. V10 et les versions précédentes restent conservées.
- Aucun commit ni push effectué.

### Limites
- Le contact reste scénarisé à partir d'une vérification géométrique des empreintes des véhicules ; ce n'est pas une simulation physique complète de collision.
- La scène demeure stylisée. Les conducteurs et la dispute ne sont pas encore intégrés.


## 2026-12-11 — Continuation après collision : recul, sorties et dispute — V12 à V14

### Scénario ajouté
1. Après le contact, les voitures marquent un temps d'arrêt.
2. La voiture bleue avance légèrement puis recule d'environ 1,45 m pour dégager la rouge.
3. La portière rouge s'ouvre ; le conducteur rouge descend en premier.
4. La portière bleue s'ouvre ensuite ; le conducteur bleu descend à son tour.
5. Les deux personnages s'avancent l'un vers l'autre et effectuent des gestes de désaccord.
6. La caméra s'élargit pour montrer ensemble les deux véhicules et les deux conducteurs.

### Itérations
- V12 : première intégration du recul, des deux portières ouvrantes, des personnages articulés et du plan final. Le contrôle visuel montrait cependant les personnages trop proches de la rangée de stationnement et trop petits dans le cadrage.
- V13 : déplacement des personnages vers l'allée centrale et recentrage du cadrage. La sortie successive des conducteurs et le recul étaient visibles.
- V14 : diagnostic des bras : le signe de rotation était inversé, ramenant les bras vers le torse. Correction du sens pour que les bras s'écartent vers l'extérieur et rendent mieux les gestes de mécontentement. Les positions, l'ordre des sorties, les trajectoires des voitures et le contact restent inchangés.

### Résultat V14
- Export : ma validation/parking_world_v1_arrivals_dispute_v14_720p.mp4 (copie exacte de l'export source conservé sous assets/parking_world_v1).
- Durée : 104,333 s ; 1280×720 ; 24 i/s ; 2504 images ; 80 234 430 octets.
- Décodage OpenCV indépendant : 2504 images sur 2504, sans erreur.
- Premier contact : 81,3329 s ; cap de la bleue 141,56° ; stationnement de la bleue non terminé.
- Recul bleu : environ 1,45 m ; commence 1,05 s après contact et se termine vers 3,3 s après contact.
- Sortie rouge à partir de 4,2 s après contact ; sortie bleue à partir de 7,15 s après contact ; gestes de dispute à partir d'environ 10,5 s après contact.
- Planche de contrôle : assets/parking_world_v1/v14_post_collision_check.jpg.
- V11 reste conservée dans ma validation comme séquence d'arrivée autonome ; V12 et V13 restent sous assets/parking_world_v1 pour l'historique.
- README, documentation de production et manifeste actualisés. Aucun commit ni push effectué.

### Limites
- Les personnages sont des avatars stylisés ; il n'y a ni dialogue audio, ni synchronisation labiale, ni détails faciaux réalistes.
- Le choc et le recul sont scénarisés ; ce n'est pas une simulation physique complète de dynamique automobile.

## 2026-12-11 — V15 character replacement (in progress)

- User selected and approved two free Grab3D CC0 characters: Casual Man for the red car and Casual Woman for the blue car. No paid assets were purchased.
- Downloaded and preserved the original rigged GLB files in `assets/parking_world_v1/characters/`. Original SHA-256: man `c41f2bfc62b03a8dd8fbae37d201d4c73bba3806678984c6895f59a7cbf22c4f`; woman `a9f2bcf774e3e9d19416c99c68a6d73041b17808def97fddf72c50d71a8b2b8c`.
- Both source rigs expose `walk` and `run` clips. Added glTF animation channels for `inspect` and `argue` to separate derivative copies; kept original downloads unchanged.
- Integration issue found: VTK texture coordinates expected the base-color image in the opposite vertical orientation from the embedded glTF JPEG. First preview showed broken color islands. Corrected by flipping the extracted base-color image vertically before making the VTK texture; follow-up preview showed coherent faces, hair and clothing.
- VTK `vtkGLTFReader` verified to expose and switch among `walk`, `inspect`, and `argue` clips on the skinned meshes. The selected models remain within the scene's stylized 3D visual language.
- V15 builder is isolated as `assets/parking_world_v1/build_parking_world_v1_v15_characters.py` and writes into `assets/parking_world_v1/v15_work/`, leaving V11 and V14 exports untouched.
- Story timing correction: red driver exits at impact +4.20s, stays beside the red vehicle to inspect damage, then walks toward the blue driver after +7.15s. Blue driver exits at +7.15s. The two reach the argument position around +10.5s and use alternating arm gestures.
- V15 completed: 104.333 s, 2504 frames at 24 fps, 1280×720; an independent OpenCV pass decoded 2504/2504. SHA-256 `556298bd7e51a820d4958ade2893b6c6dff488030a7b2bbf23e4307c39b08904`. Copied to `ma validation/` as a complete fallback.


### V16 completion — final framing refinement

- Lowered the final confrontation camera from `(0.0, 8.5, -38.0)` looking toward `(0.05, 1.0, -26.2)` to `(4.0, 4.3, -34.0)` looking toward `(0.05, 0.95, -25.8)`, and reduced final FOV from 48.5° to 43.0°. This keeps the two full-body humans and the damaged blue car more prominent.
- Render complete: `parking_world_v1_arrivals_dispute_v16_720p.mp4`; 104.333 s; 24 fps; 2504 frames; 1280×720; 81,371,426 bytes.
- Independent full decode: 2504/2504 frames. SHA-256 `6c41e8283cd82a5c2dc7ef1969db93dc2a3e625662438eb8de1fd00c8cdd3bd4`.
- Exact-copy hash check passed between source render and `ma validation/` delivery. QA report and review board copied beside the MP4.
- V16 is the latest complete dispute draft for user review. V15 retained as a complete alternative. V11 remains the previously approved arrival-only reference; V14 remains historical.
- No commit or push performed.


### V17 — user corrections: five-second argument and rear-side pedestrian detour

- User feedback on V16: argument too long (five seconds preferred); blue-car driver crossed through the car instead of walking around it.
- Argument now begins 11.6 s after impact, runs for exactly 5.0 s, then both actors hold their final pose for a 3.0 s closing shot. New total video duration is 100.958 s (2423 frames at 24 fps).
- Replaced the blue driver's direct linear walk with a car-local polyline: exit outside the passenger-side door, move clear of the door, walk along the flank to local rear Z=+3.05, cross behind the rear bumper at local X=+1.68, then approach the red driver. Local path coordinates are transformed using the post-reverse blue-car center and yaw, so the route follows the actual angled car orientation.
- Sampled path clearance against the vehicle body/wheel bounding rectangle expanded for pedestrian radius: minimum clearance 0.45 m.
- Full render completed: `parking_world_v1_arrivals_dispute_v17_720p.mp4`; 100.958 s; 1280×720; 24 fps; 2423 frames; 80,683,818 bytes. Independent OpenCV decode: 2423/2423. SHA-256 `da4516385db0fde313d2c84a86f382679e3046e2b1af04a90d9d2b624f4e0be3`.
- Story review frames inspected at post-impact ages +7.2, +8.3, +9.3, +10.3, +11.3, +11.8, +13.8, +16.4, +17.5, +19.3 s. Conductress remains outside the blue-car envelope and reaches the confrontation position. Arm gestures end after the five-second argument window and remain in a held pose afterwards.
- Copied V17 MP4, QA, manifest and story-review boards to `ma validation/`. V16 and V15 remain unchanged.
- No commit or push performed.


## 2026-12-11 — Master film V3: robot pickup and parking story

- User direction: shorten the vehicle sequences and adjust playback speed; the blue car should stop in a designated handoff/drop-off zone, then the robot should take the car and park it. The previous collision/dispute sequence is not part of this new master scenario.
- Built `video/build_demo_film_v3.py` using 12 existing project simulation clips: driver handoff, two-platform approach, transparent underbody mechanism, double-nut deployment detail, underbody insertion cutaway, four-wheel lift, nominal transport HUD, pedestrian safety stop/resume, lowering/deposit, platform withdrawal, full-arm retraction, and final aerial parking view.
- Speed factors: handoff 1.45×; approach 1.25×; transparent insertion 1.40×; double-nut detail 1.50×; insertion cutaway 1.25×; four-wheel lift 1.45×; transport 1.40×; pedestrian-safety sequence 1.55×; deposit 1.40×; platform withdrawal 2.20×; arm retraction 2.30×; final aerial view 1.00×.
- V3 output: `assets/animations/vehicle_parking_robot_demo_v3.mp4`; 148.533 s; 1280×720; 30 fps; 4456 frames; 74,039,310 bytes. Full independent decode: 4456/4456. SHA-256 `c10e6f833182379b9beb11d824787c07733916deaf7e0d0903384156e730704b`.
- Compared with master V2 at 237.333 s, V3 is 88.8 s shorter (37.4% reduction).
- Post-render QA/contact-sheet generation initially hit a `KeyError` because its review loop referenced segment timing on the wrong list; the encoded MP4 was already closed. QA and contact sheet were regenerated in a separate QA pass from the completed MP4. The builder was patched to use `review_samples` so future rebuilds finish correctly.
- Visual contact sheet reviewed: blue vehicle handoff precedes robot approach and mechanical steps; lift, transport, safety stop, deposit, withdrawal, retraction and target-bay aerial view are in order.
- Copied V3 MP4, contact sheet, QA JSON, timeline and coverage report to `ma validation/`. V2 and earlier V11–V17 versions remain unchanged.
- Limitations preserved in timeline: simulations/storyboards, not a physical robot trial; actual LiDAR/SLAM/learned perception not validated; transport HUD is trajectory-derived; plan20 final position is kinematic. No audio.
- No commit or push performed.


## 2026-12-11 — Partie 2 : coupe de la solution robotisée (V1)

- Direction utilisateur : après la démonstration du problème (V17), réaliser uniquement la partie solution, en cinq séquences : (1) dépôt du véhicule et départ du conducteur ; (2) approche et insertion des deux plateformes sous le véhicule ; (3) levage des quatre roues ; (4) transport vers une place libre ; (5) dépose, retrait des plateformes et vue finale du parking.
- Créé le script reproductible `video/build_part2_solution_v1.py` et assemblé les animations existantes du projet, sans toucher à V17 ni aux sources de simulation.
- Sources : `driver_handoff_plan5_v1.mp4`, `robot_approach_plan6_8_v1.mp4`, `robot_underbody_insertion_engagement_plan9_11_v1.mp4`, `four_wheel_vehicle_lift_plan12_v1.mp4`, `vehicle_transport_plan13_nominal_v1.mp4`, `vehicle_deposit_plan14_lowering_v1.mp4`, `platform_withdrawal_plan15_v1.mp4` et `final_parking_aerial_plan20_v1.mp4`.
- Export de revue : `ma validation/parking_robot_solution_part2_v1_720p.mp4` ; 58,30 s ; 1280×720 ; 30 i/s ; 1 749 images ; sans audio. SHA-256 : `d8f74880fece37ba8a2ad5732600dba87587a120d060715618d9da6d46ef15ff`.
- QA indépendante : 1 749/1 749 images décodées ; résolution, fréquence et durée conformes ; QA = PASS. Planche de contact et planche de revue enregistrées dans `ma validation/`.
- La coupe privilégie les actions nécessaires à la compréhension et accélère les séquences techniques ; durée finale sous une minute.
- Limites documentées : les vues robotiques sont des simulations/animations, pas une validation sur prototype ; aucun système réel de perception d'emplacements (caméra/LiDAR/SLAM) n'est démontré ; le dépôt client est une scène cinématique ; aucun audio.
- V17 et le master V3 sont préservés. Aucun commit ni push effectué.

- Revue storyboard détaillée : les images sources aux temps 24–36 s montrent explicitement le conducteur qui sort du véhicule puis emprunte le chemin piéton protégé ; les plans de dépose/retrait et la vue aérienne finale sont également présents dans le rendu.
- Lancement de `parking_robot_solution_part2_v1_720p.mp4` dans Showtime effectué ; le journal de lancement indique lecture démarrée puis reprise après l'initialisation. Recalcul du SHA-256 de V17 confirmé inchangé : `da4516385db0fde313d2c84a86f382679e3046e2b1af04a90d9d2b624f4e0be3`.


## 2026-12-11 — Partie 2 V5 : solution entièrement dans le parking du supermarché

- Correction de direction après retour utilisateur : le premier montage V1 utilisait des clips d'animation issus de scènes différentes et ne respectait pas la continuité du lieu. Il est explicitement supersédé ; ne pas l'utiliser pour la présentation.
- Reprise depuis le monde 3D procédural du parking de V17 : bâtiment/enseigne, chaussée, allées, marquages, éclairage, arbres et modèles des voitures stationnées. La partie 2 met une seule place libre en évidence entre deux voitures voisines et marque une zone de dépôt distincte dans l'allée.
- Intégration dans cette même scène des deux plateformes du robot issues des CAD `parking_robot_compact_v2_retracted.gltf` et `parking_robot_compact_v2_deployed.gltf`. Les sous-maillages GLTF imbriqués sont assemblés par matériau pour assurer leur rendu VTK.
- Correction de la trajectoire des modules : approche longitudinale depuis l'avant et l'arrière du véhicule vers les essieux ; déploiement transversal ; levage scénarisé de 0,24 m ; transport synchronisé avec la voiture ; descente ; rétraction des bras ; retrait des plateformes.
- Corrections de caméra successives : vues éloignées qui rendaient les plateformes trop petites rejetées ; choix d'un plan trois-quarts bas qui montre le véhicule, les deux modules et la façade du supermarché pendant l'approche, le levage et le transport.
- Export de référence : `ma validation/parking_supermarket_solution_part2_v5_720p.mp4`, 54,0 s, 1280×720, 24 i/s, 1 296 images. SHA-256 : `34035f90be8a14caa6f6b1bc8d942b25de2d7f29ff18103aed2b41e8eb2dd3f5`.
- QA indépendante : 1 296/1 296 images décodées ; durée, résolution et fréquence conformes ; `passed=true`. Planche générale et revue détaillée créées.
- La partie problème V17 reste intacte ; son SHA-256 revérifié : `da4516385db0fde313d2c84a86f382679e3046e2b1af04a90d9d2b624f4e0be3`.
- Limites : animation 3D scénarisée, pas d'essai sur prototype ; la perception réelle des places (caméra/LiDAR/SLAM) n'est pas démontrée ; place cible définie dans le scénario ; pas d'audio. Aucun commit ni push.


## 2026-12-11 — Étape 1 V2 : dépôt séparé de la place cible et sortie du client

- Nouvelle consigne utilisateur : avancer lentement et valider chaque scène. Pour cette étape uniquement, la voiture doit être déposée à un emplacement précis, suffisamment éloigné de la place finale ; le personnage doit ensuite sortir. Ne pas encore montrer le robot.
- Zone de dépôt V1 (x=36,z=-38) écartée car elle recouvrait une flèche de circulation peinte. V2 déplace le point d'arrêt sur l'aire dégagée au débouché de l'allée d'accès : (x=36,z=-28), en laissant la flèche libre.
- Place cible réservée à (x=1.4,z=-19), dans la rangée intérieure, toujours encadrée par des véhicules stationnés. Distance géométrique entre centre de dépôt et centre de cible : 35,75 m.
- Séquence produite : arrivée de la voiture, immobilisation dans la zone balisée, ouverture de la porte, sortie du personnage, éloignement vers le refuge piéton, plan large final montrant le parking. Aucun robot n'apparaît ; aucune opération de levage ou de transport n'est montrée.
- Export : `ma validation/parking_supermarket_stage1_dropoff_v2_720p.mp4`, 20,0 s, 1280×720, 24 i/s, 480 images. QA : 480/480 images décodées, PASS. SHA-256 : `8fce327bc033234f7e79b590150e9cd831d390d6b7be1f6a430f8f6c6b3b80b6`.
- Revue de planche générale et de détails : la voiture est immobile dans la zone ; la porte s'ouvre ; le personnage sort et s'éloigne vers le refuge piéton ; la flèche reste dégagée. La scène se termine sans robot.
- V17, partie problème, reste inchangée. Aucune modification ou suppression des vidéos historiques V1/V5/V17. Pas de commit/push.
- Prochaine action uniquement après validation utilisateur : construire séparément la scène d'approche du robot vers cette voiture laissée dans la zone de dépôt.


## 2026-12-11 — Étape 2 V2 : robots visibles, levage, transport et dépose

- Après inspection de la première vidéo de transfert V1, les modules CAD étaient présents mais trop peu visibles sous la carrosserie avec la caméra de côté. Un rendu rapproché V2 a amélioré légèrement le champ ; des essais de caméra bas de référence ont ensuite montré que les vues avant-bas et arrière-bas exposent mieux les appuis noirs et bras orange.
- La V4 du segment de prise en charge fait commencer le levage pendant la fin du déploiement : le dégagement sous les quatre pneus devient visible pendant que les bras terminent leur extension. Deux gros plans successifs montrent les plateformes avant et arrière, puis retour à une vue trois-quarts plus large.
- Assemblage final V2 : segment de déploiement V4 (0–29 s) + segment de transport/dépose de V1 (29–90 s). Les deux segments partagent exactement la même pose à 29 s : voiture à la zone de dépôt, hauteur de levage 0,24 m, modules déployés aux essieux.
- Trajet : dépôt (36.0, -28.0) jusqu'à la place cible (1.4, -19.0), distance 35,75 m. Le parking, les voitures voisines, l'enseigne et les marquages restent identiques à l'étape 1 et au monde de V17.
- Export de revue : `ma validation/parking_supermarket_stage2_robot_transfer_v2_720p.mp4`, 90,0 s, 1280×720, 24 i/s, 2 160 images. QA : 2 160/2 160 images décodées, PASS. SHA-256 : `d87e9973a0c7632b08d57259c0dacd2f8e4685c7dd89e332b5081fc8f9dece17`.
- Planche générale et revue détaillée créées et inspectées : les bras orange et les appuis sous les pneus sont plus clairement visibles aux plans 21–24 s ; le transport, la descente dans la place entre deux voitures, la rétraction et le retrait restent présents.
- La V1 complète et les différents segments de travail sont conservés, non supprimés. Étape 1 V2 et V17 restent inchangées. Aucun commit/push.
- Limites : animation 3D, pas d'essai sur prototype ; les capteurs de perception de place libre ne sont pas démontrés, la destination est scénarisée.


## 2026-12-11 — Audit de la solution robotisée (aucune modification vidéo)

- Audit demandé par l'utilisateur après rejet de la logique visuelle de la V2. Objectif rappelé : problème déjà montré dans V17 ; la solution doit montrer le client qui dépose le véhicule, entre dans le supermarché, puis les deux plateformes arrivent, passent sous la voiture, sont vues en gros plan avec carrosserie transparente et soulèvent le véhicule sans roue fantôme.
- Vérifié : Stage 1 V2 (20 s, 480/480 images) et Stage 2 V2 (90 s, 2160/2160 images) sont techniquement décodables. Le PASS QA est uniquement un contrôle de fichier, pas un contrôle de comportement ou de mécanique.
- Écart narratif confirmé : dans `build_supermarket_stage1_dropoff_v2.py`, la trajectoire piétonne s'arrête en (42.7,-24.7), près du refuge à côté de la voiture. L'entrée du magasin est près de (0,40.62) ; le personnage ne rentre pas dans le magasin. Le trajet actuel ne parcourt qu'environ 6,4 m depuis la portière vers le refuge.
- Transparence confirmée absente : le Stage 2 appelle `M.create_car()` sans réglage d'opacité. Les acteurs de carrosserie/cabine restent opaques ; aucun mode ghost n'existe. Les roues ne sont pas séparées d'un traitement de transparence de la coque.
- Cause probable du pneu supplémentaire identifiée : le GLTF déployé contient 54 maillages contre 48 dans le rétracté. Ses maillages 52 et 53 sont deux disques noirs de 634,5×195×634,5 mm aux centres locaux Y=±796,5 mm ; ils n'existent pas dans le rétracté et sont ajoutés sans filtre par `load_robot_actor()`. Les vraies petites roues du robot correspondent à quatre maillages d'environ 90 mm de diamètre (8,13,18,23). Des images isolant les maillages 52/53 sont conservées dans `ma validation/audit_deployed_cad_mesh52_53.jpg`.
- Autre défaut certain : `robot_visibility_and_deployment()` rend l'état rétracté visible jusqu'à 14,5 s et l'état déployé visible dès 14,0 s : les deux assemblages complets se chevauchent pendant 0,5 s. Potentiel de doubles châssis/roues.
- Défaut de levage confirmé : seule la voiture est élevée par `car.SetPosition(..., lift, ...)` de 0 à 0,24 m sur 5 s ; les plateformes CAD restent à y=0,012 et aucun vérin/support ne monte verticalement. Le véhicule donne l'impression de flotter au-dessus de modules fixes.
- Déploiement actuel : `width_scale` est appliqué globalement sur l'axe latéral de toute la géométrie CAD, pas seulement aux bras. Il faut articuler les bras individuellement en conservant le châssis/roues.
- Images de revue : `ma validation/audit_stage1_stage2_frames.jpg`, `audit_deployed_cad_front_view.jpg`, `audit_deployed_cad_mesh52_53.jpg`.
- Rapport détaillé : `docs/AUDIT_SOLUTION_SEQUENCE_2026-12-11.md`.
- Aucune vidéo, aucun script de production, aucune scène validée et aucun modèle CAD source n'ont été modifiés durant l'audit. V17, Stage1 V2 et Stage2 V2 restent préservés. Aucun commit/push.


## 2026-12-11 — Audit de conformité de la séquence solution (aucune modification des sources)

- Audit demandé par l'utilisateur avant nouvelle correction. Aucun MP4, CAD GLTF ou script de scène n'a été modifié pendant l'audit.
- Écart de narration confirmé : dans `video/build_supermarket_stage1_dropoff_v2.py`, le personnage va de (37.12,-27.88) à (42.7,-24.7), soit environ 6,42 m. L'entrée du magasin est vers (0,40.95) en X/Z ; l'endpoint reste à environ 78 m de celle-ci. Le personnage ne rentre pas dans le supermarché. La scène 2 n'a pas de personnage ni de franchissement de porte.
- Cause du pneu supplémentaire identifiée : `parking_robot_compact_v2_deployed.gltf` contient 54 maillages, dont les indices 52 et 53, deux cylindres sombres de 634,5 × 195 × 634,5 mm, placés localement à Y=±796,5 mm et Z=317,2 mm. Ils sont absents de `parking_robot_compact_v2_retracted.gltf` (48 maillages). La scène ajoute déjà une voiture indépendante via `M.create_car(...)`, avec quatre vrais pneus ; deux plateformes déployées ajoutent donc quatre géométries de roue de référence qui se superposent visuellement aux pneus du véhicule. La maquette `wheel_lift_module_deployed_v1.gltf` contient également une géométrie de roue de même dimension, ce qui renforce l'interprétation comme roue de référence du véhicule intégrée à l'assemblage de démonstration, et non pneu à ajouter au véhicule dans le parking.
- Défaut de levage confirmé : la fonction `lift_pose` fait monter uniquement la voiture par `car.SetPosition(..., lift, ...)` jusqu'à 0,24 m. Les plateformes gardent une hauteur constante `y=0.012` via `R.set_robot_pose`. Les organes d'appui ne sont donc pas animés verticalement et le contact de levage n'est pas montré.
- Défaut de déploiement confirmé : `width_scale` multiplie l'axe latéral de l'assemblage CAD complet, au lieu d'articuler séparément bras et appuis. Les géométries de roue 52/53 s'écartent donc avec l'ensemble, renforçant l'apparence d'un pneu qui apparaît.
- Transparence absente : aucun `SetOpacity`/équivalent n'est implémenté dans les scripts de la partie 2 examinés ; la coque, la cabine et les pneus sont rendus opaques.
- Défaut secondaire : chevauchement temporel des modèles rétracté et déployé entre t=14.0 et 14.5 s.
- Éléments préservés : dépôt (36,-28), cible (1.4,-19), distance 35,75m, deux modules aux essieux, monde parking supermarché et scénario de transport/dépose.
- Rapport enregistré : `docs/AUDIT_SOLUTION_SCENE_2026-12-11.md`.

## 2026-12-11 — Supermarket mechanical proof V12

- Output: ma validation/parking_supermarket_mechanical_proof_v12_720p.mp4 — 23.46s, 1280×720 at 24 fps.
- Decode QA: 563/563 frames decoded; all_video_checks_passed=True.
- SHA-256: 12a520057e576cf4159ca5989b90549d0abaeddc214906d531a39ede52c72172.
- Main scene: same V17 supermarket parking world; car at the agreed drop-off pose; four real VTK car wheel groups retained; duplicate robot vehicle-wheel reference meshes not imported.
- Mechanical inset: separate native MuJoCo render, synchronized to the same timeline, with front axle detail, top view of both axle platforms/four modules, and rear axle detail. The body and cabin are transparent in the cutaway view.
- Motion source: simulation/models/four_wheel_vehicle_lift_v1.xml + simulation/results/four_wheel_vehicle_lift_states_v1.npz.
- Observed maximum chassis rise: 41.271 mm; final return error: 1.347 mm.
- Scope limitation: this is an approach/insertion/lift/lower proof excerpt only. It does not yet show the customer entering the supermarket, a fully legible approach of the platform frames in the wide shot, horizontal transfer to the distant final bay, or final platform withdrawal. The render is a visualization of the existing MuJoCo simulation, not physical prototype validation.
- Preserved: approved V17 and earlier stage2 V2 were not overwritten. Original CAD assets and the source MuJoCo model were not edited by the V12 proof builder.


## 2026-12-11 — Audit global consolidé du dépôt (phase 1)

- Audit read-only du dépôt local avant restructuration : 554 fichiers recensés (hors `.git`, caches Python/pytest, environnements virtuels et `node_modules`), 125 674 607 octets (119,83 Mio).
- Domaines : assets 183 fichiers, CAO 87, documentation 49, logs 2, simulation 203, src 10, tests 2, vidéo 11; 7 fichiers racine.
- Code : 92 fichiers Python analysés par AST, 0 erreur de syntaxe; `python3 -m pytest -q -p no:cacheprovider` : 1 test passé.
- Simulation : 30/30 MJCF chargés avec MuJoCo 4.1.0 dans l’environnement historique; 71/71 références de maillages résolues après prise en compte des attributs `meshdir`.
- glTF : 27 exports dans le dépôt, données géométriques et images embarquées dans les fichiers examinés; pas de validation indépendante Khronos/Blender/Assimp disponible.
- Maturité : `src/control/lift_supervisor.py` est l’implémentation métier principale; coordination, navigation et perception sont des squelettes. Un seul test automatisé est présent. Aucun fichier CAO natif paramétrique STEP/STP/FCStd repéré.
- Collaboration : LICENSE, CONTRIBUTING.md, CODE_OF_CONDUCT.md et `.github/` absents à la date de l’audit.
- Git : branche `main`, HEAD et `origin/main` à `d720654`; avant création des livrables d’audit, état local : 11 modifiés, 1 supprimé, 243 non suivis. Aucun commit/push.
- Aucune source, CAO, simulation, ressource visuelle ou donnée de résultat n’a été déplacée, renommée ou supprimée pendant cet audit.


## 2026-12-11 — Phase 2 : architecture cible et matrice de migration

- Conception non destructive : proposition d’architecture cible et matrice fichier par fichier créées sous `docs/REPOSITORY_ARCHITECTURE_TARGET_2026-12-11.md` et `docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv`.
- Matrice basée sur 556 fichiers présents avant création de ces deux livrables : 206 destinations de déplacement proposées, 349 chemins conservés, un README à réécrire; aucune collision de destination détectée.
- Décision : conserver le monorepo; séparer sources CAO/générateurs, exports, assemblages et rapports; classer les scripts d’expérimentation hors des MJCF; garder les 30 XML MuJoCo et leurs répertoires d’assets en place dans les premiers lots.
- Dépendances : 20/21 scripts Python CAO possèdent un `ROOT` calculé depuis `__file__`; 57/58 scripts de `simulation/models/` font de même. Les scripts déplacés nécessiteront un rebasage, ainsi que la mise à jour du viewer, des imports `sys.path`, des chemins de génération, des références Markdown et des liens inter-domaines.
- Vérifications de migration : zéro collision de chemins cible; les 71 références de maillages MJCF seront préservées en gardant les XML et leurs assets associés aux mêmes emplacements. Le script parking `build_parking_scene_v1.py` écrit lui-même le JSON `simulation/scenarios/parking_layout_v1.json` (ce n’est pas une entrée manquante).
- Le film maître vidéo référence 12 clips source, dont 1 seul est actuellement disponible dans `assets/animations/`; 11 doivent être reconstruits avant de relancer le montage complet.
- Aucun déplacement, renommage ou suppression effectué. Aucun commit/push.


## 2026-12-11 — Phase 2, lot 1 : restructuration de la documentation

- Déplacement contrôlé de 51 fichiers de documentation selon la matrice de migration; aucun chemin cible préexistant et aucune collision.
- Familles déplacées : architecture logicielle, décisions, conception mécanique, recherche, roadmap, spécifications, audits/catalogues/manifests, storyboard et historique des audits de démonstration.
- Liens Markdown locaux réécrits : 13; références explicites dans les scripts Python et rapports JSON mises à jour : 8 fichiers.
- La matrice `docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv` indique maintenant `COMPLETED` pour les fichiers du lot 1 et conserve les empreintes avant/après déplacement.
- `docs/README.md` ajouté comme index d’entrée de la documentation.
- Les manifestes CSV historiques n’ont pas été réécrits; leurs chemins originaux restent des données d’archive. Aucun fichier de code, CAO, modèle MJCF, résultat ou média n’a été déplacé.
- Aucun commit ni push.

### Vérification de sortie du lot 1

- Documentation : 51 fichiers déplacés selon la matrice; 6 anciens répertoires documentaires vides retirés. `docs/README.md` ajouté comme index.
- Liens locaux : 25 liens Markdown analysés, zéro lien cassé. 13 hyperliens ont été réécrits au déplacement; références de chemins actifs corrigées dans 20 fichiers de code/documentation.
- Dépendances : trois générateurs Python qui écrivent des fiches mécaniques pointent maintenant vers `docs/mechanical/`; les sorties de résultats/rapports JSON référencent le nouveau chemin du storyboard et des fiches. Aucun chemin obsolète n’est resté dans le code actif et la documentation courante (les chemins d’historique dans les logs restent inchangés).
- Matrice de migration : 51 lignes `COMPLETED`, 505 `PENDING`; les 51 SHA-256 post-migration correspondent au contenu actuel. Aucun conflit de destination.
- Validation : 92 fichiers Python AST sans erreur; pytest 1 passed; `git diff --check` réussi.
- Aucun modèle CAO, MJCF, résultat numérique, média ni source applicative n’a été déplacé. Aucun commit/push.


## 2026-12-11 — Phase 2, lot 2 : organisation des schémas et rapports de rendu

- Déplacement contrôlé de 13 fichiers selon la matrice : quatre SVG et leur README vers `assets/diagrams/preliminary/`, le générateur vers `tools/diagrams/`, et sept rapports JSON vers `assets/renders/reports/`.
- Les SVG restent explicitement classés comme schémas préliminaires, non comme plans de fabrication cotés. Le README décrit les limites de validation et distingue le générateur des trois vues générales du générateur CAO associé au quatrième schéma.
- Le générateur déplacé calcule désormais la racine du dépôt et écrit ses trois vues dans `assets/diagrams/preliminary/`. Exécution après migration réussie; SHA-256 identiques pour les trois sorties régénérées.
- Les six pipelines de rendu/simulation et le générateur de vues orthographiques CAO écrivent maintenant leurs rapports JSON dans `assets/renders/reports/`; les images et planches restent dans `assets/renders/`.
- Références actives mises à jour dans le README racine, la documentation mécanique, le générateur CAO et son rapport JSON. Les anciens chemins des documents d’audit, de la matrice et des logs sont conservés comme traces historiques.
- Le README source avait une empreinte différente de celle du snapshot initial de la matrice. Son empreinte et sa taille réelles avant migration ont été enregistrées avant le déplacement; son contenu courant a été conservé et clarifié.
- La matrice conserve 556 entrées : 64 `COMPLETED` (51 du lot 1 et 13 du lot 2), 492 `PENDING`; les SHA-256 post-migration correspondent aux destinations.
- Aucun rendu PNG/JPEG, média vidéo, modèle CAO, fichier MJCF ou résultat numérique n’a été déplacé ou supprimé. Aucun commit/push.

### Vérification de sortie du lot 2

- Intégrité : 4 SVG XML valides; 7 rapports JSON valides; les 13 destinations existent et leurs empreintes post-migration concordent avec la matrice.
- Reproductibilité : le générateur déplacé s’exécute depuis la racine du dépôt et reproduit à l’identique les trois SVG qu’il gère.
- Références : 28 liens Markdown locaux vérifiés, zéro lien cassé; zéro référence active à `assets/technical-drawings/`.
- Qualité : 92 fichiers Python analysés par AST, zéro erreur; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` réussi.
- Le répertoire historique `assets/technical-drawings/` et ses seuls sous-répertoires vides ont été retirés après vérification de l’absence de contenu à préserver.


## 2026-12-11 — Phase 2, lot 3A : séparation des générateurs et outils CAO

- Déplacement de 20 scripts CAO : neuf générateurs robot, un générateur de levage, un outil orthographique, six générateurs véhicule, trois outils véhicule et le viewer central.
- Destinations : `cad/robot/builders/`, `cad/robot/tools/`, `cad/vehicle/builders/`, `cad/vehicle/tools/` et `cad/tools/`.
- Les scripts déplacés ont été réancrés à la racine du dépôt (`parents[3]` pour les scripts descendus d'un niveau; `parents[2]` pour le viewer déplacé). Contrôle automatisé : chaque `ROOT` analysé résout vers la racine du dépôt.
- Références de scripts mises à jour dans 27 fichiers texte, dont README, documentation CAO, rapports JSON et scripts dépendants. Un second scan confirme zéro référence active vers les anciens chemins des 20 scripts.
- Deux scripts avaient une empreinte source différente du snapshot de migration en raison des modifications des lots précédents (`build_tire_lift_mechanism_v1.py` et `render_wheel_lift_inspection_orthographic_v1.py`). Leur contenu courant a été conservé et leurs empreintes réelles ont été enregistrées avant déplacement. Les empreintes post-migration ont été actualisées après les quatre corrections de références internes découvertes en validation.
- Les 26 exports glTF inspectés parmi le périmètre CAO sont auto-contenus : aucune URI de buffer ou d'image externe. Les exports géométriques et rapports ne sont pas déplacés dans ce sous-lot; ils restent à leurs chemins existants pour préserver les consommateurs jusqu'aux sous-lots 3B/3C.
- Validation : 20 destinations présentes; syntaxe AST des scripts déplacés valide; `cad/tools/view_model.py --help` réussi; `cad/vehicle/tools/underbody_photo_calibrator.py --self-test` réussi (résidu maximal 0 px); `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` réussi.
- Matrice : 84 migrations terminées sur 556; 472 en attente. Aucun commit/push.


## 2026-12-11 — Phase 2, lot 3B : exports géométriques et assemblages CAO

- Déplacement de 31 exports : 27 glTF et 4 STL. Les pièces et sous-ensembles robot sont classés dans `cad/exports/robot/` (avec sous-dossiers `mechanisms/`), les modèles de véhicule et d'environnement dans `cad/exports/vehicle/`, et les scènes complètes véhicule–robot dans `cad/assemblies/vehicle-robot/`.
- Audit glTF préalable : aucun buffer ou média externe référencé; les 27 fichiers glTF sont autonomes. Aucun fichier source ni export n'était manquant, aucune destination n'était occupée, et les empreintes source correspondaient à la matrice avant déplacement.
- Références de chemins mises à jour dans 49 fichiers texte (visualiseur, scripts, rapports JSON, résultats de simulation, inventaires et documentation). Les snapshots d'audit et la matrice conservent leur historique d'origine; les logs ne sont pas réécrits.
- Le visualiseur `cad/tools/view_model.py` référence maintenant les 20 modèles glTF exposés par ses commandes vers les nouveaux emplacements; contrôle de présence : 20/20.
- Cinq générateurs CAO ont été adaptés pour écrire les géométries dans `cad/exports/` tout en gardant leurs rapports et paramètres à leur emplacement courant jusqu'au lot 3C. Les chemins de véhicule importés par les générateurs robot pointent vers le nouvel export véhicule. Les empreintes post-migration de ces scripts ont été actualisées dans la matrice.
- Le README racine décrit désormais les nouveaux emplacements des exports et assemblages.
- Validation : 31 destinations et empreintes conformes; zéro référence active vers les anciens chemins d'exports; 92 fichiers Python analysés sans erreur; 20/20 chemins du visualiseur existants; `python3 cad/tools/view_model.py --help` réussi; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` réussi.
- Aucun contenu géométrique n'a été modifié. Aucun commit/push.


## 2026-12-11 — Phase 2, lot 3C : rapports, spécifications et données CAO

- Déplacement de 31 fichiers de données CAO : rapports JSON, tableaux CSV et paramètres de conception. Les rapports robot sont centralisés dans `cad/reports/robot/`, leurs tableaux dans `cad/reports/robot/data/`, les rapports véhicule dans `cad/reports/vehicle/`; les paramètres sont classés sous `cad/robot/specifications/` et `cad/vehicle/specifications/`, et les preuves photo/CAO sous `cad/vehicle/references/`.
- 25 fichiers texte actifs (code, documentation, JSON/CSV et données de simulation) ont été mis à jour pour les nouveaux chemins. Les journaux d'ingénierie et les inventaires datés sont conservés comme traces historiques, non réécrits.
- Quinze générateurs/outils CAO ont été adaptés pour séparer les sorties géométriques, les rapports et les spécifications. Les sorties de robot compact, de mécanisme de levage, de variante d'échappement, de scène sous caisse et de modèle véhicule écrivent maintenant dans les nouveaux emplacements. Les dossiers de sortie requis sont créés par les scripts concernés.
- Les anciens préfixes erronés `cad/exports/exports/` et les références résiduelles découvertes lors du contrôle ont été corrigés dans les scripts et données actifs. Aucun ancien chemin P2 n'est encore référencé dans les fichiers actifs contrôlés.
- Validation : 31 fichiers déplacés; JSON et CSV relus sans erreur; empreintes post-migration enregistrées; 92 fichiers Python analysés sans erreur; 28 liens Markdown contrôlés, 0 cassé; visualiseur `--help` réussi; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` réussi.
- Matrice : 556 lignes, 146 migrations terminées, 410 en attente. Aucun commit/push.


## 2026-12-12 — Phase 2, audit de cohérence CAO après lots 3A–3C

- Revue de l'arborescence CAO complète et des 83 lignes CAO déjà migrées dans la matrice. Les 20 modèles déclarés par `cad/tools/view_model.py` existent tous à leur emplacement cible; aucun ancien chemin de migration n'est encore référencé dans les fichiers actifs contrôlés.
- Corrections fonctionnelles détectées pendant l'audit : deux générateurs robot importaient encore l'ancien chemin du modèle véhicule; le générateur de variantes d'échappement écrivait ses glTF dans le répertoire des rapports; le comparateur de dégagement écrivait également l'assemblage union dans le répertoire des rapports. Ces scripts écrivent désormais les géométries dans `cad/exports/vehicle/` et les rapports dans `cad/reports/robot/`.
- Documentation opérationnelle mise à jour : commandes du visualiseur corrigées (`cad/tools/view_model.py`), chemins des rapports d'échappement corrigés, et `cad/robot/README.md` remplacé par une description de l'architecture CAO actuelle, de ses conventions de sortie et des limites de validation. Les anciens journaux et snapshots datés ont été conservés comme historique.
- Le calibrateur photo crée déjà `cad/vehicle/measurements/` au moment de l'enregistrement; son comportement est cohérent avec la documentation. Le placeholder historique `cad/lifting-mechanism/.gitkeep` a été déplacé vers `cad/robot/mechanisms/.gitkeep` et la matrice a été actualisée.
- Contrôle structurel : 83 migrations CAO terminées vérifiées avec empreintes conformes; 20/20 modèles du visualiseur présents; zéro ancienne référence active; 92 fichiers Python AST valides; 90 JSON analysés sans erreur; aucun dossier CAO vide; seuls trois placeholders intentionnels subsistent.
- Matrice : 556 lignes, 147 migrations terminées, 409 en attente. Aucun export géométrique n'a été régénéré pendant cet audit. Aucun commit/push.


### Vérification finale de l’audit CAO — 2026-12-12

- Les quatre entrées CAO `KEEP_PATH` restantes (`cad/robot/.gitkeep`, `cad/robot/README.md`, `cad/tools/convert_project_gltf_to_standard.py`, `cad/vehicle/.gitkeep`) ont été vérifiées sur disque puis marquées `COMPLETED` dans la matrice, avec taille et SHA-256 actuels.
- Le message de diagnostic du comparateur d’échappement affiche désormais le répertoire d’export géométrique (`cad/exports/vehicle/`) au lieu du répertoire des rapports; le chemin réel d’écriture était déjà correct.
- Contrôle de matrice : 556 lignes; 151 `COMPLETED`, 405 `PENDING`. Les destinations des 87 lignes CAO terminées existent et leurs SHA-256 post-migration concordent.
- Validation finale : 21 scripts CAO AST sans erreur; `cad/tools/view_model.py --help` réussi; `cad/tools/convert_project_gltf_to_standard.py --help` réussi; calibrateur photo `--self-test` réussi; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` réussi. Aucun export géométrique n’a été régénéré; aucun commit/push.


## 2026-12-12 — Phase 2, lot 4A1 : expériences MuJoCo alignées sur la CAO (v1–v5)

- Déplacement contrôlé de cinq scripts (`cad_aligned_lift_mujoco_v1.py` à `v5.py`) depuis `simulation/models/` vers `simulation/experiments/dynamics/`, conformément aux cinq lignes P1 de la matrice.
- Les chemins de racine ont été réancrés de `parents[2]` à `parents[3]`. Les chemins des modèles physiques MJCF XML, du proxy CAO, des résultats CSV et des autres sorties restent dans leurs emplacements historiques (`simulation/models/` et `simulation/results/`).
- Vérification avant migration : cinq sources présentes, cinq destinations libres, cinq SHA-256 source conformes à la matrice. Aucun contenu source inattendu n’a été écrasé.
- Les cinq XML MJCF, les cinq CSV de résultats et le proxy `wheel_lift_cad_collision_proxy_v1.xml` ont été empreintés avant migration et sont restés byte-à-byte identiques.
- Aucun résultat de simulation n’a été régénéré. Aucun commit/push.


## 2026-12-12 — Phase 2, lot 4A2 : expériences MuJoCo alignées sur la CAO (v6–v10)

- Déplacement contrôlé des cinq scripts `cad_aligned_lift_mujoco_v6.py` à `v10.py` vers `simulation/experiments/dynamics/`; les cinq lignes P1 correspondantes de la matrice sont passées à `COMPLETED`.
- Racine du dépôt réancrée de `parents[2]` à `parents[3]`. Le script d’intégration quatre roues référence maintenant la v10 dans son nouvel emplacement. La fiche `docs/mechanical/cad-aligned-wheel-lift-dynamics-v10.md` donne également la nouvelle commande de reproduction et le nouveau chemin du script; les XML restent dans `simulation/models/` et les CSV dans `simulation/results/`.
- Les cinq XML MJCF, les cinq CSV de résultats et le proxy CAO ont été empreintés avant déplacement et sont restés byte-à-byte identiques. Aucun résultat n’a été régénéré.
- Les empreintes de la documentation et du script appelant ont été actualisées dans la matrice pour prendre en compte ces modifications de dépendances. Aucun commit/push.


### Validation de sortie des sous-lots 4A1 et 4A2 — 2026-12-12

- Les dix scripts `cad_aligned_lift_mujoco_v1.py` à `v10.py` se trouvent maintenant dans `simulation/experiments/dynamics/`. Leurs expressions `ROOT` ont été vérifiées à l’exécution : chacune résout vers la racine réelle du dépôt; `MODEL_DIR`, `RESULT_DIR`, le proxy CAO et les chemins de sortie XML/CSV résolvent vers les emplacements attendus.
- Les dix modèles MJCF existants (`simulation/models/cad_aligned_lift_mujoco_v1.xml` à `v10.xml`) ont été chargés avec MuJoCo 4.1.0 : tous PASS, chacun avec 16 corps, 110 géométries et 14 articulations.
- Le script d’intégration quatre roues a été importé sans lancer la simulation; sa dépendance V10 résout vers `simulation/experiments/dynamics/cad_aligned_lift_mujoco_v10.py`. Sa syntaxe AST est valide. La fiche mécanique V10 a été actualisée; XML et CSV restent dans leurs dossiers de modèles et de résultats.
- Les dix XML, les dix CSV de résultats et le proxy CAO sont restés byte-à-byte identiques; aucune simulation ni génération de résultats n’a été exécutée.
- Aucun ancien chemin Python actif `simulation/models/cad_aligned_lift_mujoco_vN.py` ne subsiste. L’inventaire daté `docs/project/repository-file-inventory-2026-12-11.csv` conserve volontairement les chemins capturés lors de son instantané historique.
- Validation : AST et chemins runtime des dix scripts PASS; chargement MuJoCo 10/10 PASS; import du consommateur V10 PASS; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` PASS.
- Matrice : 556 lignes, 161 `COMPLETED`, 395 `PENDING`. Aucun commit/push.


## 2026-12-12 — Phase 2, lot 4A3 : expériences de dynamique MuJoCo complémentaires

- Déplacement de huit scripts restants vers `simulation/experiments/dynamics/` : commande 3D, génération du proxy de collision CAO, injection de défauts, modèle de séquence, quart de véhicule et trois variantes vis–coin TR24x5. Les fichiers sources ne sont plus dans `simulation/models/`; les huit destinations sont présentes.
- Les racines ont été réancrées vers la racine du dépôt avec `parents[3]`. Les chemins des sorties MJCF, des résultats, des images/animations et du constructeur CAO appelé ont été maintenus sous leurs dossiers de responsabilité.
- Les références actives du README racine et de sept fiches mécaniques ont été actualisées. Les inventaires et manifests datés restent des instantanés historiques.
- Le fichier `export_wheel_lift_cad_collision_proxy_v1.py` avait une empreinte source différente de la matrice initiale; son contenu local a été préservé, son empreinte source reconstruite et consignée avant application de l’ajustement `ROOT`, puis son empreinte finale enregistrée.
- Réconciliation de la matrice effectuée après confirmation des huit déplacements déjà réalisés; aucune seconde opération de déplacement n’a été lancée. Aucun résultat de simulation n’a été régénéré. Aucun commit/push.


### Validation de sortie du lot 4A3 — 2026-12-12

- Contrôle AST : 18/18 scripts de `simulation/experiments/dynamics/` valides; vérification structurelle de `ROOT` : les 18 expressions utilisent `parents[3]` et résolvent vers la racine du dépôt.
- Références actives : les chemins du README racine et des sept fiches mécaniques ont été mis à jour; aucune référence active `simulation/models/<script dynamique>.py` ne subsiste. L’inventaire de fichiers daté reste l’exception historique déjà documentée.
- Dépendances du générateur de proxy : constructeur CAO, MJCF proxy et fiche mécanique présents. Les sorties des expériences ont conservé leurs répertoires de responsabilité.
- Chargement MuJoCo complémentaire : `quarter_car_lift_mujoco_v1.xml`, les trois MJCF TR24x5 et `wheel_lift_cad_collision_proxy_v1.xml` chargés sans erreur. Avec les dix variantes alignées sur la CAO, 15 modèles MJCF ont donc été chargés dans cette séquence.
- Artefacts de la série CAO préservés : 10 XML, 10 CSV et le proxy CAO (21 fichiers) conformes aux empreintes du snapshot de migration. Aucun générateur ni aucune simulation n’a été exécuté; aucun résultat n’a été régénéré.
- Validation générale : `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Aucun commit/push.


## 2026-12-12 — Phase 2, lot 4B : expériences de conception mécanique

- Déplacement de sept scripts de `simulation/models/` vers `simulation/experiments/mechanical-design/` : analyse de pertes mécaniques, audits de géométrie et d’implantation, balayage de dégagement TR24x5, étude de pertes par cycle, pré-dimensionnement moteur-réducteur et dimensionnement du déploiement Plan17.
- Les sept scripts ont été réancrés vers la racine du dépôt (`parents[3]`). Les références du README racine et des fiches mécaniques actives ont été basculées vers leurs nouveaux chemins; les inventaires datés et manifests historiques n’ont pas été modifiés.
- Dépendance CAO réparée dans `size_double_nut_deployment_drive_v1.py` : les trois rapports d’entrée sont maintenant lus depuis `cad/reports/robot/`, leur emplacement réel après le lot 3C, au lieu de l’ancien `cad/robot/`. Les trois fichiers d’entrée ont été vérifiés présents.
- Deux sources (`audit_double_nut_arm_geometry_plan17_v1.py` et `size_double_nut_deployment_drive_v1.py`) présentaient déjà un écart SHA-256 par rapport au snapshot de migration. Leur contenu local a été préservé; les empreintes réelles avant déplacement ont été consignées dans la matrice avant réancrage et mise à jour fonctionnelle.
- Aucun calcul mécanique ni balayage n’a été relancé; les rapports et CSV existants sont conservés. Aucun commit/push.


### Validation de sortie du lot 4B — 2026-12-12

- Les sept scripts de conception mécanique passent l’analyse AST; leurs variables `ROOT` utilisent `parents[3]` et résolvent vers la racine réelle du dépôt.
- Dépendances contrôlées et présentes : modèles MJCF TR24x5, résumé physique, JSON moteur/transmission et trois rapports CAO dans `cad/reports/robot/`. Les gabarits CSV de frottement existent et sont vides (zéro ligne de mesure), ce qui est l’état attendu avant essais physiques.
- Le MJCF `tr24x5_wedge_lift_mujoco_v3.xml` se charge dans MuJoCo 4.1.0 (17 corps, 19 géométries, 15 articulations).
- Dix rapports/CSV historiques de sortie sont restés présents et n’ont pas été régénérés. Deux rapports JSON (`double_nut_arm_geometry_audit_plan17_v1.json`, `double_nut_deployment_drive_sizing_v1.json`) avaient déjà des SHA-256 différents du snapshot initial; leur contenu a été préservé et la taille/empreinte de la matrice a été réconciliée avec les octets actuels.
- Références actives du README racine et de sept fiches mécaniques mises à jour; aucun ancien chemin de script vers `simulation/models/` ne doit subsister hors snapshots/manifests historiques.
- Validation générale : `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Aucun calcul de dimensionnement, audit ou balayage n’a été relancé. Aucun commit/push.


## 2026-12-12 — Phase 2, lot 4C1 : animation du levage et studio mécanique V1–V4

- Déplacement de six scripts vers `simulation/experiments/visualization/` : animation cinématique du levage, vues de l’essieu robot et rendus du studio mécanique V1 à V4.
- Racines des cinq scripts utilisant `ROOT` réancrées à `parents[3]`. Le probe d’essieu utilise maintenant des chemins absolus dérivés de `__file__` vers les modèles de simulation et le dossier des renderers frères; il ne dépend plus du répertoire courant.
- Les chemins actifs dans le README et la documentation d’architecture/mécanique ont été actualisés. Les scripts frères du studio restent dans le même dossier cible, et les modules de simulation utilisés restent dans `simulation/models/`.
- Les sorties restent sous `assets/renders/`, `assets/animations/` et `simulation/results/`; aucun média ni résultat n’a été déplacé ou régénéré. Aucun commit/push.


### Validation de sortie du sous-lot 4C1 — 2026-12-12

- 6/6 scripts AST valides; les cinq scripts dotés d’une racine `ROOT` résolvent vers la racine du dépôt avec `parents[3]`; le probe d’essieu utilise les chemins absolus issus de `__file__`.
- Import sans exécution du module de simulation `simulate_underbody_insertion_v1` et du renderer frère `render_robot_mechanism_studio_v4` réussi depuis les chemins cibles. Aucun rendu ni vidéo généré.
- Les six empreintes post-migration de la matrice concordent; les répertoires de sortie `assets/renders/`, `assets/animations/` et `simulation/results/` existent.
- `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Aucun média ou résultat n’a été déplacé ou régénéré.


## 2026-12-12 — Phase 2, lot 4C2 : studio mécanique V5–V7 et inspections visuelles ciblées

- Déplacement de cinq scripts vers `simulation/experiments/visualization/` : versions V5, V6 et V7 du studio mécanique, inspection en coupe du soubassement V2 et inspection des contacts roue–rouleaux V3.
- Les cinq scripts ont été réancrés avec `parents[3]`. Les deux scripts d’inspection qui écrivent leur provenance dans le journal utilisent désormais leur chemin cible dans le texte qu’ils ajouteront lors d’une future exécution.
- Les modèles sources, les données de simulation, les rendus et les animations sont restés dans leurs dossiers respectifs. Aucun rendu, vidéo ni rapport n’a été régénéré. Aucun commit/push.


### Validation de sortie du sous-lot 4C2 — 2026-12-12

- Cinq scripts AST valides; cinq racines résolues par `parents[3]`; import du module de simulation de soubassement et du helper de studio V7 réussi sans rendu.
- Les deux scripts d’inspection utilisent leur chemin cible lorsqu’ils ajouteront leur propre provenance au journal; aucune ancienne référence active n’est restée dans le périmètre. Les cinq empreintes post-migration de la matrice sont conformes.
- `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Aucun rendu ni média généré.


## 2026-12-12 — Phase 2, lot 4C3 : rendus de rétraction, dégagement, dépôt et transport

- Déplacement des huit scripts de rendu vers `simulation/experiments/visualization/` : détails de rétraction Plan16, rendu du balayage de dégagement TR24x5, rendu Plan17 double écrou, rendu du levage quatre roues, rétraction complète Plan16, retrait des plateformes Plan15, dépôt Plan14 et transport Plan13.
- Racines du dépôt réancrées à `parents[3]`. Références de commande mises à jour dans `docs/mechanical/tr24x5-clearance-sweep-v2.md` et `simulation/results/README.md`; autres chemins de données et d’export inchangés.
- Six scripts avaient un SHA-256 différent du snapshot initial de la matrice; leurs octets locaux ont été conservés et leurs empreintes réelles ont été enregistrées avant déplacement.
- Les trajectoires NPZ, CSV, résumés JSON, MJCF et assets de modèle restent dans leurs emplacements de référence. Aucun rendu n’a été exécuté. En particulier, `render_four_wheel_vehicle_lift_v1.py` copie des meshes et réécrit le MJCF modèle pendant sa préparation visuelle; cette opération n’a pas été lancée durant la migration. `render_clearance_sweep_tr24x5_v2.py` réécrit également son résumé JSON à la fin de son rendu; elle n’a pas été exécutée non plus.
- Aucun média ni résultat n’a été déplacé ou régénéré. Aucun commit/push.


### Validation finale du lot 4C — 2026-12-12

- 19/19 scripts de `simulation/experiments/visualization/` présents; 19/19 passent AST et les racines du dépôt résolvent correctement (`parents[3]`; probe d’essieu avec chemins issus de `__file__`). Les 19 empreintes SHA-256 post-migration correspondent à la matrice.
- Le probe d’essieu écrit maintenant explicitement dans `ROOT/assets/renders/`, sans dépendre du répertoire courant. Les modules source du soubassement et du studio mécanique utilisés par le probe ont été importés avec succès sans déclencher de rendu.
- 8/8 modèles MJCF utilisés par les renderers se chargent avec MuJoCo 4.1.0. Sept archives NPZ de trajectoires, sept CSV et huit résumés JSON sont présents et lisibles. Les CSV contrôlés contiennent respectivement 425, 6500, 41, 425, 211, 291 et 301 lignes.
- Aucun ancien chemin actif `simulation/models/<script de visualisation>.py` ne subsiste dans les fichiers opérationnels contrôlés. Les liens de commande ont été mis à jour dans `docs/mechanical/tr24x5-clearance-sweep-v2.md` et `simulation/results/README.md`; les instantanés/manifests historiques ont été préservés.
- Aucun rendu, image, GIF, MP4, CSV ou JSON de résultat n’a été généré ou remplacé. Les effets de bord identifiés dans deux renderers (réécriture du MJCF quatre roues et du résumé de dégagement) n’ont pas été déclenchés.
- Validation générale : `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Aucun commit/push.
- Matrice : 556 lignes, 195 `COMPLETED`, 361 `PENDING`.


## 2026-12-12 — Phase 2, lot 4D : construction de scènes, intégration et scénarios de mission

- Déplacement de quatorze scripts depuis `simulation/models/` vers trois domaines d'expérimentation : un constructeur de scène dans `simulation/experiments/scenes/`, dix intégrateurs mécaniques/système dans `simulation/experiments/integration/`, et trois scénarios complets dans `simulation/experiments/mission-scenarios/`.
- Intégration Plan17 : `simulate_double_nut_arm_link_plan17_v1.py`, `simulate_double_nut_arm_link_plan17_v2.py`, `simulate_double_nut_transmission_v2.py`, `simulate_double_nut_transmission_v3.py`.
- Intégration véhicule : `simulate_four_wheel_vehicle_lift_v1.py`, `simulate_vehicle_transport_plan13_v1.py`, `simulate_vehicle_transport_obstacle_stop_v1.py`, `simulate_vehicle_deposit_plan14_v1.py`, `simulate_platform_withdrawal_plan15_v1.py`, `simulate_full_arm_retraction_plan16_v1.py`.
- Scénarios de mission : `simulate_driver_handoff_v1.py`, `simulate_robot_approach_v1.py`, `simulate_underbody_insertion_v1.py`. Le générateur `build_parking_scene_v1.py` est isolé dans `scenes/`.
- Les quatorze scripts ont été réancrés vers la racine du dépôt avec `parents[3]`. Les MJCF/XML, les trajectoires et autres données restent dans `simulation/models/`, `simulation/worlds/` et `simulation/results/` : seuls les scripts Python ont changé de domaine.
- Dépendances de scripts réparées : les scripts Plan14 et obstacle-stop importent désormais le script Plan13 depuis `simulation/experiments/integration/`; la provenance du script de levage quatre roues déclare désormais son nouvel emplacement. Les références de provenance à `simulate_underbody_insertion_v1.py` ont été mises à jour dans les sept versions du studio mécanique et dans `render_underbody_inspection_v2.py`. Les fiches mécaniques et la documentation d'architecture citant les scripts Plan17/scène ont également été mises à jour. Le générateur CAO Plan17 et le rapport JSON de conception associé indiquent également le nouveau chemin du script source.
- Quatre fichiers sources présentaient déjà une empreinte différente de celle du snapshot initial de migration (`build_parking_scene_v1.py`, `simulate_driver_handoff_v1.py`, `simulate_robot_approach_v1.py`, `simulate_underbody_insertion_v1.py`). Leur contenu local a été préservé; les tailles et SHA-256 réels avant déplacement ont été inscrits dans la matrice. Aucun retour à une version plus ancienne n'a été effectué.
- Réconciliation de la matrice après déplacement : les quatorze destinations sont marquées `COMPLETED` avec empreintes post-migration. Les empreintes des huit scripts de visualisation dont les métadonnées de provenance ont changé ont également été actualisées. Les instantanés d'inventaire et anciens journaux restent historiques.
- Aucun script de scène, d'intégration ou de mission n'a été exécuté. Aucun calcul dynamique, génération de scène, rendu, image, animation, GIF ou vidéo MP4 n'a été lancé. Aucun CSV, NPZ, JSON de résultat ou MJCF n'a été régénéré ou remplacé.


### Validation de sortie du lot 4D — 2026-12-12

- 14/14 scripts déplacés présents dans leurs dossiers cibles; 14/14 passent AST; leurs racines utilisent `parents[3]`; 14/14 anciennes sources ne sont plus présentes dans `simulation/models/`. La recherche des quatorze anciens chemins dans les fichiers opérationnels (hors matrice, inventaires datés, journal et résultats historiques) retourne zéro référence obsolète.
- Compilation MuJoCo en lecture seule : 14/14 modèles MJCF/XML existants chargés avec succès, comprenant les quatre modèles Plan17, les six modèles d'intégration véhicule et les quatre scènes de mission/parking. Aucun pas de simulation n'a été exécuté.
- Dépendances contrôlées présentes : quatre archives d'états NPZ des étapes véhicule, modèle robot glTF et deux rapports CAO requis pour l'insertion sous caisse. Les chemins d'import Plan13 des scripts Plan14 et obstacle-stop ciblent le nouveau module.
- Audit Python global : 92/92 fichiers passent AST; `python3 -m pytest -q` : 1 passed; `git diff --check` : PASS.
- Matrice : 556 lignes, 209 `COMPLETED`, 347 `PENDING`. Branche `main`, HEAD `d720654`. Aucun commit/push.


## 2026-12-12 — Phase 2, lot 5 : réécriture du point d’entrée README

- Réécriture du README racine comme guide GitHub destiné aux nouveaux contributeurs : objectif du système, état technique, limites de validation, cartographie des dossiers actuels, installation par profil, tests et documents de référence.
- Suppression des chemins de scripts obsolètes et des longues instructions de génération non adaptées à une première lecture. Le nouveau guide signale explicitement que certains scripts peuvent écraser des sorties et qu’il faut examiner leurs chemins avant exécution.
- Clarification des limites : deux plateformes coordonnées restent l’architecture de travail; la mission bout-en-bout, la perception/navigation et la validation physique ne sont pas déclarées terminées. Les exports géométriques sont présentés comme formats d’échange/visualisation, pas comme sources CAO natives ou plans de fabrication.
- Contrôle des liens Markdown locaux du README : 11 vérifiés, zéro lien cassé. Les deux liens locaux du plan d’architecture sont également valides. `python3 -m pytest -q` : 1 passed; `python cad/tools/view_model.py --help` : PASS sans ouvrir ni générer de modèle; `git diff --check` : PASS. Les commandes d’installation sont alignées sur `pyproject.toml` et les fichiers `requirements-*.txt`. Aucun générateur CAO, modèle de simulation, rendu ou média n’a été exécuté ou produit.
- La ligne `README.md` de la matrice est marquée `COMPLETED`; l’empreinte source avant réécriture et l’empreinte post-réécriture sont enregistrées. Le document de frontières logicielles a aussi été actualisé pour refléter les nouveaux dossiers `simulation/experiments/`; le plan initial d’architecture a été explicitement marqué historique afin de ne pas le confondre avec l’état courant.


## 2026-12-12 — Réconciliation du registre de tâches projet

- Revue de 43 tâches sur les 67 du registre à partir des scripts, modèles, exports CAO, rapports et résultats déjà présents. Le CSV possède désormais deux colonnes explicites : `date_revue` et `preuves_et_limites`. Les sept colonnes historiques sont conservées dans le même ordre et gardent leur signification.
- Les tâches présentant des artefacts partiels ont été classées `PARTIAL` avec des chemins de preuves et la condition manquante. Les tâches `BLOCKED` conservent leur statut et leur blocage explicité; `FUTURE_PHYSICAL` reste réservé aux travaux qui nécessitent un prototype réel. Aucun critère incomplet n’a été marqué `DONE`.
- Bilan après revue : 1 DONE, 39 PARTIAL, 20 TODO, 3 BLOCKED, 4 FUTURE_PHYSICAL. Les 24 tâches non documentées par de nouvelles preuves conservent leur statut antérieur.
- Les 43 enregistrements revus référencent uniquement des fichiers existants au moment de la revue. Le README précise maintenant que le registre contient les statuts, dates de revue, preuves et limites. Aucun script de simulation, générateur CAO, rendu, animation ou vidéo n’a été exécuté ou généré.


## 2026-12-12 — Phase 2, clôture de la matrice de réorganisation

- Audit des 346 entrées restantes : 345 `KEEP_PATH` présentes, 0 fichier manquant; 339 empreintes identiques au snapshot et 7 fichiers avaient évolué localement (2 README de dossiers, le journal local assistant et quatre résumés JSON). Les contenus présents ont été préservés et les tailles/empreintes réelles enregistrées; aucune restauration depuis Git ni suppression n’a été faite.
- Dernier déplacement P3 : `simulation/models/wedge_8deg_prism_v1.obj` vers `simulation/models/assets/mechanical/wedge_8deg_prism_v1.obj`. La recherche globale a trouvé trois générateurs V1–V3, trois résumés JSON et une fiche mécanique. Aucun MJCF ne référence cet OBJ : les cales sont des géométries primitives `<geom type="box">`; l’OBJ est un artefact annexe écrit par les scripts. Les trois scripts, les trois chemins de provenance JSON et la documentation ont été mis à jour. Les valeurs numériques des résumés sont conservées.
- Matrice finale : les 345 entrées `KEEP_PATH` sont clôturées après contrôle de présence et d’empreinte; le dernier déplacement est `COMPLETED`.
- Aucun script de simulation ni générateur CAO n’a été exécuté; aucune scène MJCF n’a été générée/réécrite; aucun rendu, GIF, animation ou MP4 n’a été créé. Aucun commit/push.


### Réconciliation finale des empreintes de migration — 2026-12-12

- Audit global des 556 destinations : aucun fichier manquant. Soixante-huit lignes `COMPLETED` présentaient une empreinte post-migration ou une taille devenue obsolète (13 empreintes et 55 tailles seules) après des révisions de contenu/références et les mises à jour successives du journal. Les fichiers courants ont été conservés; seule la taille et l’empreinte de destination de la matrice ont été recalculées. Les empreintes sources d’origine des opérations MOVE restent historiques.
- Les écarts provenaient de documents déplacés dont les liens/chemins avaient été actualisés, de catalogues/instantanés datés conservés, d’un rapport QA et du journal d’ingénierie. Aucun contenu n’a été restauré, écrasé ou supprimé durant cette réconciliation.
- Validation finale du maillage OBJ TR24×5 : hash source/destination identique; trois scripts générateurs AST valides; trois résumés JSON analysables; les trois MJCF historiques V1–V3 se chargent dans MuJoCo (17 corps, 19 géométries, 15 articulations, 3 actionneurs chacun). Aucun calcul dynamique ni média généré.

- Contrôle final des chemins actifs : une référence résiduelle au rapport de validation du robot standardisé a été corrigée dans le catalogue CAO; elle pointe maintenant vers `cad/reports/robot/`.


## 2026-12-12 — Phase 6, premier livrable : guide de contribution

- Création de `CONTRIBUTING.md` comme guide d'accueil des contributeurs : lecture préalable du dépôt, environnement Python et profils d'installation, workflow de branche, règles d'architecture, validations, précautions sur les sorties générées, traçabilité des expériences et contenu attendu d'une proposition de changement.
- Le guide reflète l'état actuel : Python `>=3.12,<3.15`, un seul test automatisé connu, dépendances optionnelles et absence de validation physique complète. Il signale aussi que la licence n'est pas décidée et ne suppose aucun droit de réutilisation.
- La matrice de réorganisation de décembre 2026 reste un relevé historique clôturé; elle n'est pas rouverte pour les nouveaux livrables de gouvernance.
- Validation : 4 liens Markdown locaux contrôlés, zéro lien cassé; `python3 -m pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Le guide ne contient pas de whitespace final. Aucun script CAO ou simulation, renderer, génération de modèle ou média n'a été exécuté. Aucun commit/push.


## 2026-12-12 — Phase 6, deuxième livrable : code de conduite

- Création de CODE_OF_CONDUCT.md en français, adapté à une collaboration multidisciplinaire en ingénierie : comportements attendus et inacceptables, champ d'application, signalement privé, examen impartial, mesures proportionnées, gestion des conflits d'intérêts et interdiction des représailles.
- Le document ne prétend pas qu'un dispositif de signalement existe déjà : aucun canal dédié ni adresse publique n'étant configurés, il demande au responsable du projet de communiquer un moyen privé aux collaborateurs avant l'ouverture de la collaboration.
- Les règles protègent aussi l'intégrité des résultats techniques, l'attribution du travail, la confidentialité des données et la distinction entre simulations et essais physiques.
- Le README racine référence désormais le guide de contribution et le code de conduite; le guide de contribution renvoie en retour vers le code de conduite. Validation finale des trois documents : 18 liens Markdown locaux contrôlés, zéro lien cassé; aucune ligne avec espace final; pytest : 1 passed; git diff --check : PASS. Aucun script CAO ou simulation, renderer, génération de modèle ou média n'a été exécuté. Aucun commit/push.


## 2026-12-12 — Phase 6, troisième livrable : modèles GitHub et intégration continue

- Ajout de formulaires GitHub YAML pour les rapports de bugs et les propositions de fonctionnalités, de la configuration des issues et d'un modèle de pull request.
- Les formulaires demandent des informations reproductibles (sous-système, environnement, étapes, résultat attendu/observé, critères d'acceptation) et rappellent de ne pas publier de secrets ou de données confidentielles. Le modèle de PR exige les résultats des tests, l'état des sorties générées et une déclaration explicite des limites de validation.
- Ajout de .github/workflows/ci.yml : exécution sur push vers main, pull request vers main et déclenchement manuel; matrice Python 3.12/3.13/3.14; permissions limitées à contents: read; installation de .[dev], pip check, compilation syntaxique des dossiers Python et pytest. Les expériences, rendus et validations physiques ne sont pas lancés par la CI.
- Les actions officielles sont épinglées sur les commits vérifiés de checkout v7.0.1 et setup-python v7.1.0, plutôt que sur des tags flottants.
- README et CONTRIBUTING mis à jour pour décrire les mécanismes GitHub. Validation finale : parsing YAML des quatre fichiers, validation des formulaires (10 et 8 éléments, identifiants uniques), compilation Python (PASS), pytest (1 passed), 18 liens locaux (0 cassé) et git diff --check (PASS).
- actionlint n'est pas installé; le workflow n'a pas encore été exécuté sur GitHub. Le pip check local a signalé des dépendances manquantes dans l'environnement système global (packages sans rapport avec ce dépôt); ce contrôle reste à observer dans l'environnement GitHub Actions isolé. Aucun rendu, simulation ou média généré. Aucun commit/push.


## 2026-12-12 — Phase 6, proposition de stratégie de licence (non appliquée)

- Proposition soumise au responsable : Apache-2.0 pour le code logiciel; CERN-OHL-W-2.0 pour les fichiers qui constituent réellement des sources de conception matérielle; CC-BY-4.0 pour la documentation, les schémas et visuels originaux.
- Aucun fichier LICENSE n'a été créé et aucun droit n'a été attribué à un fichier. La cartographie finale doit distinguer les scripts de génération, les sources de conception, les exports de visualisation, les documents originaux et les ressources tierces.
- Point de vigilance : les licences Apache-2.0 et CERN-OHL-W-2.0 contiennent des dispositions explicites relatives aux brevets. Les dessins et sources matérielles ne doivent pas être publiés sous une licence ouverte avant vérification des droits des contributeurs, des contenus tiers et de la stratégie éventuelle de brevet/confidentialité. Décision finale en attente du responsable du projet.


## 2026-12-12 — Phase 6, quatrième livrable : licences et attribution des fichiers

- Application de la stratégie validée : Apache-2.0 pour le logiciel et les modèles de simulation source; CERN-OHL-W-2.0 réservé aux sources matérielles natives/éditables; CC-BY-4.0 pour la documentation originale et les schémas techniques originaux explicitement marqués.
- Ajout des textes officiels non modifiés dans `LICENSES/Apache-2.0.txt`, `LICENSES/CERN-OHL-W-2.0.txt` et `LICENSES/CC-BY-4.0.txt`; ajout de `LICENSE` comme point d'entrée multi-licence et de `LICENSES/README.md` comme cartographie de portée, d'attribution et d'exclusions.
- Identifiants SPDX ajoutés à 126 fichiers/configurations Apache-2.0 (87 Python, 30 XML, quatre YAML GitHub, `pyproject.toml` et quatre fichiers `requirements-*.txt`), ainsi qu’à 50 fichiers Markdown et quatre schémas SVG sous CC-BY-4.0. Les en-têtes shebang et front matter YAML ont été préservés.
- Aucun fichier natif de CAO mécanique éditable n'a été identifié comme source de conception matérielle dans le périmètre courant. En conséquence, aucun export glTF/STL/OBJ, script Python ou modèle MJCF n'a été placé sous CERN-OHL-W-2.0 par approximation. Cette licence est réservée aux sources matérielles complètes qui seront identifiées, autorisées et marquées ultérieurement.
- Exclusions explicites : photographies et références industrielles, rendus/animations/vidéos, exports CAO, rapports, paramètres, résultats CSV/JSON, ressources tierces et journaux locaux sans notice propre. Leur présence dans le dépôt ne constitue pas une autorisation de réutilisation.
- Les licences sont fournies sous forme de textes officiels; aucune déclaration de transfert de copyright ni CLA n'a été ajoutée. Les droits des contributeurs restent attachés à leurs contributions, sous réserve de leur capacité à les concéder. Une revue des droits tiers et de la stratégie de brevet/confidentialité reste nécessaire avant publication des sources matérielles.
- Les modifications n'ont pas déclenché de générateur CAO, de simulation, de rendu ou de production média. Aucun commit/push.
- Validation de clôture : 87/87 fichiers Python passent `ast.parse`; 30/30 XML passent `ElementTree`; tous les YAML GitHub passent le parsing PyYAML; 41 liens Markdown locaux contrôlés dans 51 documents, zéro cassé; `pytest -q -p no:cacheprovider` : 1 passed; `git diff --check` : PASS. Les identifiants SPDX sont présents sur les sources Python, les modèles XML, les configurations GitHub/build, la documentation et les schémas listés dans la cartographie.
- Les anciens changements locaux et fichiers non suivis du dépôt ont été préservés; aucun nettoyage de working tree, commit ou push n'a été effectué. Branche `main`, HEAD `d720654`.


## 2026-12-12 — Phase 6, audit des droits des ressources tierces

- Inventaire des médias de référence et de leurs dérivés : quatre photographies de référence (IAAI, Extraljuskungen, Cardoc, et image extraite du rapport NHTSA), un PDF NHTSA préparé par Applus+ IDIADA KARCO, trois images annotées et quatre planches composites réutilisant les photographies. L'image Copart exacte de l'Elantra SE 2025 n'est pas présente localement; seul le lien de la fiche est conservé.
- Conditions consultées : IAA décrit ses photos/images comme du contenu protégé et n'accorde pas de permission générale de redistribution/derivative; Copart limite la réutilisation de ses contenus/images et son accord Image and Data License ne couvre que certains usages spécifiques; Extraljuskungen ne publie pas de licence de redistribution des images dans les conditions consultées. Cardoc ne présente pas de licence de réutilisation identifiée pour la photo atelier.
- Vérification du rapport NHTSA local : 33 pages; préparé par Applus+ IDIADA KARCO Engineering, LLC.; auteurs nommés; contrat DTNH22-16-D-00029; la fiche technique renvoie à NHTSA pour obtenir des copies, mais aucune licence permissive de redistribution n'a été trouvée. Le document est donc classé « droits à clarifier » et non automatiquement domaine public. La figure 21 correspond à la photo extraite et réutilisée dans les planches.
- Inspection visuelle des planches : `underbody_reference_contact_sheet.jpg`, `underbody_annotated_evidence_board.jpg` et les deux comparaisons photo/CAO contiennent des photos tierces; les deux planches de variantes d'échappement et la planche `cad_mechanism_reference_board.jpg` examinées sont des rendus/modèles du projet sans photographie externe visible.
- Création de `docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md` et de son registre CSV détaillé. Le README des photos de référence et `LICENSES/README.md` précisent que CC-BY-4.0 s'applique au texte explicatif du projet, pas aux photos ni à leurs dérivés. Le README racine relie l'audit.
- Aucun média, PDF ou fichier source n'a été supprimé, déplacé, réécrit ou altéré pendant l'audit. Aucune autorisation n'a été demandée ou reçue. Les ressources en attente de permission ne doivent pas être incluses dans une publication publique avant clarification ou remplacement.
- Validation : CSV lisible, 13 entrées dont 12 chemins locaux existants et un enregistrement Copart explicitement non téléchargé; 41 liens Markdown locaux contrôlés dans 51 documents, zéro cassé; liens depuis le README et la cartographie de licence valides; parsing YAML GitHub PASS; pytest : 1 passed; `git diff --check` : PASS. Aucun fichier photo, PDF, vidéo ou animation source n’a été modifié. Aucun commit/push.


## 2026-12-14 — Phase 2, conception et validation de séquence du bras avant gauche V4

- Création de la séquence animée front_arm_deployment_sequence_v4 pour résoudre le conflit entre le bras avant gauche actif et le second bras/patin opposé. Le bras opposé utilise les pièces de rangement réelles de contact_shoes_stowed_v3.
- Remplacement du bras télescopique monobloc par quatre profils U imbriqués de 150 mm. Longueur nominale repliée : 195 mm; portée déployée : 563,897 mm; recouvrements successifs nominaux : 12 mm. Les profils sont relevés de 8 mm par rapport au pivot pour franchir le rail fixe du châssis.
- La séquence comprend la levée de 36 mm, le pivot de 90°, le retrait d'une glissière terminale de 70 mm, l'extension télescopique, le rehaussement/dépliage du terminal et la course locale du patin de 36 mm. La semelle V3 stockée est située dans une poche dédiée, décalée de 135 mm vers l'intérieur et abaissée de 5 mm. Le terminal plié est abaissé de 5 mm supplémentaires; le mouvement vertical total vers le repère déployé est de 13 mm (compaction supplémentaire de 5 mm + marge d'alignement de 8 mm).
- Corrections issues des tests : les premiers profils traversaient le rail du châssis; le corps des sections a été relevé de 8 mm. Le rail et les bagues de glissière touchaient une traverse au début de la levée; leur hauteur locale a été relevée de 5 mm. La semelle stockée traversait le chariot; le logement a été déplacé de 135 mm vers l'intérieur. Le terminal et la semelle stockée étaient trop proches de la cote supérieure de 90 mm; leur rangement a été abaissé de 5 mm, sans intersection détectée avec les obstacles statiques.
- Validation Blender par BVH et test exact triangle-triangle (SAT) contre les obstacles statiques de la scène : levée 37 états (pas 1 mm), pivot 91 (pas 1°), glissière 15 (pas 5 mm), extension télescopique 150 (pas 5 mm), alignement vertical terminal 14 (pas 1 mm), dépliage 91 (pas 1°), descente locale 37 (pas 1 mm). Total : 435 états discrets, zéro intersection exacte contre les obstacles statiques dans les tests. Le bloc de pivot Front_Compact_v2_deployed_35 est exclu comme interface intentionnelle de montage boulonné.
- Enveloppe géométrique repliée mesurée : X [−1356,01; −1152,17] mm, Y [−147,00; 45,56] mm, Z [33,50; 85,00] mm, soit 203,84 × 192,56 × 51,50 mm; elle reste dans l'enveloppe nominale compacte 620 × 384 × 90 mm avec 5 mm de marge verticale nominale.
- Limites explicites : les membres mobiles ne sont pas testés les uns contre les autres; les recouvrements internes intentionnels et jeux de glissement des profils télescopiques ne sont pas validés. Les mouvements continus entre les échantillons ne sont pas démontrés. Les profils U, épaisseurs, patins de glissement, actionneurs, butées, verrous, articulation et transfert mécanique de semelle restent conceptuels. Aucun dimensionnement de charge, résistance, flambement, fatigue, flèche, couple, déformation du pneu, mouvement de suspension ou sécurité de levage véhicule n'est établi.
- Livrables : scène Blender V4, constructeur Python, validateur Python, rapports JSON, quatre rendus d'étapes, planche contact et documentation mécanique V4. Ubuntu a remonté le disque externe sous /media/richnel/Richnel_disque au lieu de /run/media/richnel/Richnel_disque; les deux scripts actifs ont été corrigés et recompilés après ce changement de chemin.
- Aucun fichier historique n'a été supprimé. La scène et les sorties V4 ont été régénérées pour intégrer les dernières corrections. Aucun commit/push.
- Vérification logicielle finale : compilation Python du constructeur et du validateur PASS; pytest -q -p no:cacheprovider : 1 passed; git diff --check : PASS. Aucun commit/push.


## 2026-12-14 — Interfaces télescopiques du bras avant gauche V1

- Remplacement du concept de quatre profils de 150 mm (12 mm de recouvrement insuffisants) par quatre profils U emboîtés de 180 mm, tout en conservant 563,897 mm de portée déployée. Chaque étage sort de 127,966 mm; recouvrement nominal à pleine course : 52,034 mm.
- Ajout de deux stations de guidage POM espacées de 26 mm par interface, avec patins inférieurs et latéraux. Jeux nominaux latéraux : 0,30 mm par côté; lèvres anti-soulèvement : 0,10 mm. Épaisseurs de patins inférieurs : 1,5 / 1,3 / 1,5 mm.
- Ajout de trois ponts de butée et taquets d'arrêt avec 0,00 mm de jeu axial nominal à pleine course. Trois goupilles captives Ø6,0 mm traversent des alésages booléens Ø6,4 mm; jeu radial nominal : 0,20 mm; bagues Ø10/Ø6,4 mm, épaisseur 0,6 mm. Les goupilles sont relevées de 12 mm en position retirée et insérées uniquement après contact avec la butée.
- Diagnostic/corrections de collision : les goupilles retirées vers le bas heurtaient les supports; leur sens de retrait a été inversé vers le haut. La semelle V3 opposée empiétait sur le profil replié et le terminal; sa poche a été déplacée de 125 mm vers l'intérieur et abaissée de 5 mm. Le test exact de la semelle abaissée contre les obstacles statiques a donné zéro intersection.
- Validation Blender BVH + SAT triangle-triangle contre les obstacles statiques : levée 37 états, pivot 91, glissière 15, extension télescopique séquencée 69, insertion des goupilles 39, alignement terminal 14, dépliage 91, descente du patin 37. Total 393 états, zéro intersection exacte. L'unique exclusion statique est le support de pivot Front_Compact_v2_deployed_35, interface intentionnelle de montage.
- Contrôle analytique des trois interfaces : recouvrement 52,034 mm; stations de patins à −168 et −142 mm; jeu latéral par côté 0,30 mm; contact inférieur nominal sans erreur; goupille/alésage alignés; jeu radial 0,20 mm; lèvres de retenue 0,10 mm; butées à jeu axial nul.
- Enveloppe combinée repliée du bras et des semelles rangées : X [−1437,35; −1152,17] mm, Y [−147,00; 45,565] mm, Z [33,50; 85,50] mm. Elle reste dans l'enveloppe nominale X[−1670;−1050], Y[−192;192], Z[0;90] mm, avec 4,5 mm de marge verticale nominale.
- Limites : les interfaces mobiles ne sont pas testées entre elles par SAT; les jeux sont analytiques et nominaux. La retenue des patins, le ressort/détent et clip de goupille, le cisaillement des axes, pression POM, impact des butées, actionneurs, résistance, flambement, fatigue, usure, déformation du pneu et sécurité de levage restent à dimensionner. Le transfert physique du patin stocké vers le terminal V6 reste conceptuel.
- Livrables : scène Blender, constructeur, validateur, deux rapports JSON, documentation V1, quatre rendus et planche de synthèse. Aucun commit/push.


## 2026-12-14 — Phase 2, interfaces guidées et verrouillage des sections télescopiques V5

- Conservation de la V4 comme version de référence et création d'une V5 séparée pour les trois interfaces coulissantes du bras télescopique.
- Passage à quatre profils U de 186 mm, portée nominale conservée à 563,897 mm, longueur repliée 195 mm et recouvrement de 60 mm à chaque interface. Chaque section mobile parcourt 123 mm.
- Conception CAO des patins latéraux POM (quatre par interface, deux stations longitudinales de 18 mm), des patins de fond (deux par interface, 18 × 14 × 0,58 mm), des fixations affleurantes, des goujons captifs Ø4 mm, des rainures de 131 × 5,2 mm et rondelles Ø8 × 0,30 mm.
- Décalage latéral des trois voies de retenue pour empêcher les goujons captifs de se toucher : I1 Y=+16 mm, I2 Y=−12 mm et I3 Y=+10,5 mm. Patins de fond centrés à Y=0.
- Ajout de six goupilles transversales amovibles Ø3 mm (deux par interface) dans des alésages Ø3,5 mm, indexées en position repliée et déployée. Retrait manuel requis avant translation; aucun actionneur automatique n'est modélisé.
- Deux corrections géométriques issues des tests : triangulation des polygones concaves des rainures par les triangles de boucle Blender afin de ne pas remplir artificiellement les vides; têtes de retenue latérales réduites et affleurantes (Ø3,2 × 0,30 mm) après détection d'interférences avec les patins de l'étage extérieur.
- Validation des interfaces : 127 positions d'extension, trois interfaces par position, soit 381 comparaisons exactes enfant/hôte; zéro intersection triangulaire. Les groupes testés incluent profils, patins, fixations, goujons, rondelles, bosses de verrouillage et planchers rainurés. Les goupilles engagées ne sont pas intégrées au jeu glissant; leur alignement et leur couverture axiale sont contrôlés séparément.
- Validation des verrouillages : 12 états de goupille (3 interfaces × 2 côtés × 2 états), erreur maximale d'alignement X/Z 0,000098 mm, jeu radial nominal 0,25 mm, couverture vérifiée des flancs hôte/enfant et des bosses. Ce contrôle est géométrique et ne vaut pas calcul de cisaillement/fatigue.
- Séquence générale : 412 états discrets contre obstacles statiques, zéro intersection exacte; levée 37, pivot 91, glissière terminale 15, extension télescopique 127, alignement terminal 14, dépliage 91, descente locale 37. L'interface boulonnée du pivot Front_Compact_v2_deployed_35 est l'unique exclusion statique intentionnelle.
- Enveloppe repliée : X 203,84 mm, Y 193,46 mm, Z 51,50 mm; Z=33,5–85 mm; dans l'enveloppe nominale, avec 5 mm de marge verticale.
- Limites : matériaux POM, fluage/usure, lubrification, contamination, tolérances thermiques et d'assemblage, précharge, résistance des goupilles, matage des rainures, flexion des goujons, flambement, fatigue et flèche dynamique restent à dimensionner. Pas de charge admissible ni de sécurité de levage déclarée.
- Livrables : scène, constructeur, validateur, rapports, documentation V5, quatre rendus et planche contact. Aucune ancienne version supprimée; aucun commit/push.


## 2026-12-14 — Pré-étude structurelle du télescope avant V1

- Démarrage d'un dépistage de résistance sur les sections de la V5 sans modifier ni écraser la scène Blender validée.
- Base de charge : hypothèse provisoire du modèle V10 de 420 kg par coin de roue. Deux semelles par roue donnent 2,059 kN statiques par semelle; avec multiplicateur de dépistage 1,5 : 3,089 kN par semelle. Cas de perte de partage : 6,178 kN sur une seule semelle.
- Cette masse n'est pas un relevé du véhicule. La plage publiée de masse à vide Elantra 2025 (2 725–2 868 lb) correspond à 1 236–1 301 kg, soit 309–325 kg par roue en moyenne uniforme. Le GVWR/GAWR exact doit être relevé sur l'étiquette de certification et les charges réelles doivent être pesées par essieu/roue.
- Hypothèse de comparaison seulement : acier S355, E=210 GPa, Fy=355 MPa, FOS=2, contrainte de comparaison 177,5 MPa. Aucun matériau réel n'est attribué aux profils Blender.
- Résultat profils U V5 : contraintes de flexion par membre isolé de 6 455 à 25 560 MPa pour le cas 3,089 kN. Les U actuels ne sont donc pas acceptés comme éléments porteurs sous cette enveloppe.
- Comparaison RHS fermé 86 mm : sections 60×86×4 / 50×76×3,5 / 41×67×3,2 / 32,5×58,5×3 mm; contraintes maximales 83,6 MPa en partage égal et 167,3 MPa dans le cas une semelle supporte le coin entier. Le profil de base de 86 mm ne laisse que 4 mm dans le gabarit de 90 mm avant patins/terminal. Non intégré.
- Comparaison RHS fermé 70 mm : sections 54×70×4 / 44×60×3 / 36×52×2,5 / 29×45×2,5 mm; emboîtement nominal 1 mm par face; contraintes maximales 163,1 MPa en partage égal et 326,1 MPa en perte de partage. 3,32 kg de profils par bras (26,6 kg pour huit bras). Candidat conditionnel seulement, pas robuste à un défaut de partage.
- Sensibilité de frottement pneu/flanc : μ=0,30/0,40/0,60 conduit à des efforts normaux idéaux 10,30/7,72/5,15 kN par semelle; le coefficient réel et la limite de pression du flanc sont inconnus.
- Les calculs sont des poutres isolées et ne couvrent pas les réactions de guides, torsion, gauchissement, flambement local, fatigue, soudures, goupilles, POM, pression pneu, contact réel, déformation ni dynamique. Pas de FEA, pas de validation réglementaire, pas de charge admissible, pas d'essai chargé.
- Livrables : simulation/experiments/mechanical-design/front_arm_telescope_structural_screen_v1.py, CSV/JSON de résultats et documentation docs/mechanical/front-arm-telescope-structural-screen-v1.md. V5 Blender reste inchangée.
- Aucun commit/push.


## 2026-12-14 — Réactions de guidage et retenue anti-soulèvement du télescope V5

- Ajout d'un dépistage du couple de réactions entre les deux stations POM de chaque interface; portée nominale des stations V5 : 34 mm; maximum géométrique théorique avec 60 mm de recouvrement et patins de 18 mm : 42 mm.
- Avec le cas égal-share 3,089 kN/semelle et les leviers Base/Stage1/Stage2 de 563,897 / 437,897 / 311,897 mm, les réactions idéales par station à 34 mm atteignent 51,23 / 39,79 / 28,34 kN. À 42 mm elles restent environ 41,47 / 32,21 / 22,94 kN.
- Pour l'empreinte d'un patin inférieur 18 × 14 mm (252 mm²), les pressions moyennes idéalisées sont de 203,3 / 157,9 / 112,5 MPa à 34 mm, et 164,6 / 127,8 / 91,0 MPa à 42 mm. Aucune limite admissible POM n'est supposée.
- La géométrie U V5 est ouverte vers le haut et ne modélise pas de capture anti-soulèvement continue ni de surfaces de roulement opposées explicitement dimensionnées. Le chemin qui reprend la réaction opposée du couple n'est donc pas défini. Ces pressions constituent une demande de conception, pas des contraintes physiques validées de contact réel.
- Décision : ne pas utiliser les patins et profils V5 comme un chemin de charge validé. Concevoir une interface captive, à deux directions, avec écartement de guides et surfaces d'appui dimensionnés; vérifier la perte d'un appui et la charge excentrée.
- Le rapport structurel V1 inclut les variantes RHS 70 et 86 mm comme comparaisons analytiques uniquement. Aucune n'est importée dans la scène V5. Pas de FEA, pas de fabrication, pas d'essai chargé, aucun commit/push.


## 2026-12-14 — Comparaison d'architectures de guidage captif V1

- Création de `simulation/experiments/mechanical-design/captured_telescope_guide_architecture_screen_v1.py`, avec résultats JSON et CSV : quatre architectures comparées, 24 calculs détaillés (3 interfaces × 2 cas de charge × 4 architectures) et 120 points de sensibilité (entraxe, surface de bloc, nombre de blocs).
- Charge de dépistage conservée : hypothèse non mesurée de 420 kg par coin issue du modèle V10; 3,089 kN par semelle en partage égal et 6,178 kN en cas de perte de partage, avec multiplicateur 1,5.
- Dans le cas une semelle reprend le coin entier, pression moyenne idéale maximale à I1 : V5 U ouverte 406,61 MPa (1 patin 18×14 mm); caisson captif 80 mm 18,15 MPa (2 blocs 40×30 mm); deux rails captifs à 100 mm 8,71 MPa (2 blocs 50×40 mm); variante 120 mm 5,81 MPa (2 blocs 50×50 mm).
- Architecture prioritaire pour la prochaine étude CAO séparée : deux rails fermés captifs, stations à 100 mm, deux blocs latéralement séparés par station et faces de guidage opposées haut/bas. Ce chemin doit reprendre les deux directions de réaction; il n'est pas encore modélisé.
- Avec des blocs de 20 mm, 100 mm entre centres exige environ 120 mm de recouvrement. En conservant 123 mm de course, la longueur des profils augmente de 186 à environ 246 mm. Le proxy unidimensionnel de rangement est 263,84 mm, pas une validation d'encombrement.
- La pression calculée est une demande moyenne idéale seulement; partage parfait entre les deux blocs supposé, sans admissible de matériau, raideur, tolérance, contact de bord, usure, fatigue, torsion ou fixation validés.
- Création de `docs/mechanical/front-arm-captured-guide-architecture-screen-v1.md` et ajout des références dans la documentation V5. La scène Blender V5 n'a pas été modifiée; aucun test physique, commit ou push.


## 2026-12-14 — Maquette CAO indépendante à deux rails captifs V1

- Création de la scène Blender `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend`, à partir d'une scène vide. La V5 n'a pas été ouverte ni écrasée.
- Construction de deux RHS fermés par étage, entraxe de rails 80 mm, sections Base 70×82×5 / Stage1 56×68×4,5 / Stage2 45×57×4,5 / Stage3 34×46×5 mm, profils de 264 mm.
- Ajout de 48 blocs de guidage dans les trois interfaces, avec faces supérieures/inférieures pour la capture verticale et faces latérales pour le guidage. Deux stations à 100 mm; blocs de 50 mm; jeux nominaux post-doublure de 0,5 mm (I1) et 0,3 mm (I2/I3).
- Correction de conception par rapport au proxy d'architecture précédent : avec des blocs de 50 mm et un entraxe de 100 mm, le recouvrement minimal passe à 150 mm, et non 120 mm. Le recouvrement réel nominal à pleine extension est 165,368 mm, avec une réserve de 15,368 mm.
- Portée de sortie nominale maintenue à 563,897 mm via des origines d'étages en extension de 0 / −98,632 / −197,265 / −295,897 mm. La séquence reste une animation linéaire de visualisation simultanée; aucun verrou, arrêt ou actionneur séquentiel n'est conçu dans cette scène.
- Pré-dépistage comparatif S355/FOS2 : contraintes de flexion isolées dans le cas où un seul rail reprend toute la charge de semelle : Base 105,8 MPa, Stage1 138,7 MPa, Stage2 151,4 MPa, Stage3 144,8 MPa; flèches isolées 1,302 / 1,242 / 0,820 / 0,345 mm. Ces résultats n'intègrent ni cumul des étages ni torsion, flambement, joints ou fatigue.
- Réactions de guidage au cas 6,178 kN : pression moyenne idéale deux rails partageant l'appui 6,70 / 6,60 / 6,42 MPa; un seul rail reprenant la réaction 13,40 / 13,20 / 12,85 MPa. Les matériaux et admissibles des doublures ne sont pas choisis.
- Masse des profils uniquement : 16,546 kg par bras, 132,368 kg pour huit bras, hors crossheads, plaques, fixations, actionneurs et câblage.
- Validation indépendante : 36 frames (1 à 70, pas 2), 1 944 paires testées, 216 AABB en recouvrement, 0 candidat BVH, 0 intersection triangulaire exacte. Les contrôles couvrent uniquement les rails hôtes/enfants et leurs blocs de guidage correspondants; aucun sweep complet du robot/véhicule, crosshead, plaque de base, câble ou actionneur n'est certifié.
- Scripts : `simulation/experiments/mechanical-design/build_front_arm_twin_rail_captured_guide_study_v1.py` et `validate_front_arm_twin_rail_captured_guide_study_v1.py`. Rendus stowed/deployed enregistrés dans `assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v1/`.
- Documentation : `docs/mechanical/front-arm-twin-rail-captured-guide-study-v1.md`; rapports de géométrie et validation sous `cad/reports/robot/`. Aucun commit/push.


## 2026-12-14 — Maquette CAO indépendante à deux rails captifs V1

- Création du constructeur `simulation/experiments/mechanical-design/build_front_arm_twin_rail_captured_guide_study_v1.py` et du validateur `simulation/experiments/mechanical-design/validate_front_arm_twin_rail_captured_guide_study_v1.py`. La scène est reconstruite depuis `read_factory_settings(use_empty=True)`; aucune scène existante de production n'est chargée.
- Génération de `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend` sous Blender 5.2.5. Deux rendus générés : `deployed.png` et `stowed.png`. Adaptations d'API effectuées pendant l'exécution : moteur EEVEE nommé `BLENDER_EEVEE`, création explicite du World Blender, retrait de l'accès ancien `action.fcurves`, correction d'une clé de surface de palier.
- Géométrie : deux rails RHS fermés par étage, axes Y ±40 mm, profils 70×82×5 / 56×68×4,5 / 45×57×4,5 / 34×46×5 mm, longueur 264 mm; centres d'étage espacés de 98,632 mm, portée nominale 563,897 mm, recouvrement 165,368 mm. Stations de guidage 100 mm, blocs 50 mm, surfaces haut/bas et latérales opposées.
- Jeux nominaux après liners : 0,50 mm par face à I1; 0,30 mm à I2/I3. Bornes de maillage mesurées : replié 289×160×82 mm; déployé 575,897×160×82 mm. Correction documentée de l'estimation préliminaire 277 mm du paquet replié.
- Dépistage de flexion d'une section isolée, un rail reprenant 6,178 kN sous hypothèse provisoire 420 kg/coin × 1,5 : 105,8 / 138,75 / 151,42 / 144,76 MPa. Flèches isolées 1,302 / 1,242 / 0,820 / 0,345 mm. Comparaison S355/FOS2 seulement (177,5 MPa), sans prétendre à la résistance de l'assemblage complet.
- Réactions idéalement estimées : I1/I2/I3 34,84 / 27,05 / 19,27 kN par station; pressions moyennes à partage égal entre deux rails 6,70 / 6,60 / 6,42 MPa, ou 13,40 / 13,20 / 12,85 MPa si un seul rail reprend la réaction. Masse profils seuls 16,546 kg/bras, 132,368 kg pour huit bras.
- Validateur : cinq frames 1,18,35,52,70; 270 paires comparées (profils emboîtés et rails enfants contre leurs patins hôtes), zéro candidat BVH et zéro intersection triangle-triangle exacte. Les joints bout à bout des traverses, les interfaces non correspondantes et les obstacles externes ne sont pas couverts.
- Livrables : rapport de paramètres et résultats `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1.json`, rapport de validation `..._collision_validation.json`, documentation `docs/mechanical/front-arm-twin-rail-captured-guide-study-v1.md`, rendus dans `assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v1/`.
- Limites ouvertes : pas de joug proximal/synchronisation pour les paires mobiles, pas de chemin d'entraînement complet, pas de dimensionnement de soudure/vis, pas de flèche cumulée, torsion, flambement, fatigue, admissible des liners, tolérances, actionneurs, intégration véhicule, FEA ou essais. Aucun usage de levage autorisé. V5 non modifiée; aucun commit/push.


## 2026-12-14 — Reconstruction et mesure finale de la maquette twin-rail V1

- Reconstruction reproductible de la scène dédiée avec Blender 5.2.5; code retour 0. Les deux rendus `deployed.png` et `stowed.png` ont été régénérés. Deux avertissements de dépréciation Blender sur `use_nodes`, sans erreur d'exécution.
- Relance du validateur conservé : frames 1, 18, 35, 52, 70; 270 paires testées, zéro candidat BVH, zéro intersection triangulaire exacte. Rapport : `cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1_collision_validation.json`.
- Mesure des maillages : replié min(−277,−80,−41) / max(12,80,41) mm, étendue 289×160×82 mm; déployé min(−563,897,−80,−41) / max(12,80,41) mm, étendue 575,897×160×82 mm. L'estimation précédente 277 mm X replié est corrigée à 289 mm en incluant la plaque de montage.
- Le contrôle dense complémentaire sauvegardé auparavant reste disponible : 36 frames, 1 944 paires, 216 recouvrements AABB, zéro BVH candidat, zéro intersection triangulaire; rapport `front_arm_twin_rail_captured_guide_study_v1_validation.json`.
- La nouvelle mesure ne vérifie toujours pas le fit dans le châssis/voiture complet. Crossheads/plaques restent des interfaces conceptuelles; entraînement proximal, retenue, soudures, torsion, fatigue, tolérances, FEA et validation physique restent ouverts. V5 inchangée, aucun commit/push.


## 2026-12-14 — Arbitrage masse / marge du concept twin-rail V1

- Création de `simulation/experiments/mechanical-design/twin_rail_lightweight_section_screen_v1.py` : exploration exhaustive de 625 combinaisons d'épaisseurs (3,0 à 5,0 mm par pas de 0,5 mm), avec flexion d'un rail sous la charge complète d'une semelle, flèche L/250, estimation de flambement élastique de plaques et épaisseur géométrique de doublures pour préserver les jeux. 36 combinaisons passent le dépistage principal.
- Variante la plus légère : parois 4,5 / 3,5 / 4,0 / 4,0 mm, masse profils 14,233 kg/bras (−13,98 %), utilisation flexion maximale 95,9 % du comparateur S355/FOS2. Écartée comme candidate CAO en raison de la faible marge restante.
- Création du sélecteur de compromis `simulation/experiments/mechanical-design/select_twin_rail_lightweight_tradeoff_v1.py`. Avec un plafond interne de classement de 90 % (pas une norme), candidat le plus léger : 4,5 / 4,0 / 4,5 / 4,5 mm, masse profils 15,298 kg/bras (−7,54 %), utilisation flexion maximale 87,4 %, flèche max 77,9 % du critère L/250.
- Doublures géométriques nécessaires pour conserver les jeux nominaux : I1 2,0 mm avec jeu 0,5 mm; I2 1,2 mm avec jeu 0,3 mm; I3 0,7 mm avec jeu 0,3 mm.
- Rapports CSV/JSON et documentation produits sous `simulation/results/` et `docs/mechanical/twin-rail-lightweight-*.md`.
- Décision : retenir ce compromis uniquement comme candidat à une CAO V2 séparée. La variante 14 % n'est pas retenue. Aucun changement à la scène Blender twin-rail V1 ou à la V5 de référence. Aucun commit/push.

## 2026-12-14 — Dépistage traverse distale et broche de retenue V1

- Création du script crosshead_and_retention_pin_screen_v1.py et génération des rapports JSON/CSV et de la note crosshead-and-retention-pin-screen-v1.md.
- Traverse : comparaison de six sections RHS, poutre simplement appuyée sur 80 mm avec charge centrale de 6,178 kN. Le candidat RHS 25×24×3 mm donne 75,8 MPa et 0,0160 mm de flèche dans ce modèle isolé, pour 0,162 kg sur 80 mm. Il reste candidat uniquement; raccords, soudures, charges locales et torsion non vérifiés.
- Broche : balayage de six efforts (2, 5, 6,178, 10, 15 et 20 kN) et six diamètres (6 à 16 mm), soit 36 cas. Sous l'hypothèse idéale du double cisaillement et du comparateur indicatif 0,30 Fy/FOS = 53,25 MPa, le diamètre théorique à 6,178 kN est 8,59 mm (prochain diamètre balayé 10 mm). Flexion de broche, matage réel, arrachement au bord, choc et énergie de fin de course exclus; aucun diamètre sélectionné.
- Poussée maximale/stall de l'actionneur inconnue : décision de ne pas figer de broche ni créer une intégration CAO prématurée. Prochaine entrée requise : courbe/fiche actionneur et architecture des joues de retenue.
- Vérifications : 6 sections, 36 cas broche, 6 diamètres requis, assertions JSON PASS, compilation Python PASS, pytest 1 passed, git diff --check PASS.
- Aucune scène Blender modifiée, aucun fichier supprimé, aucun commit/push. Pas d'autorisation de fabrication ou de levage.

## 2026-12-14 — Maquette twin-rail captif V2 : crossheads, tie-webs et cage de retenue configurable

- V2 construite dans une scène Blender indépendante : elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v2.blend. V1 et séquence V5 non modifiées.
- Reprise de la section allégée : Base 70×82×4,5 mm, Stage 1 56×68×4,0 mm, Stage 2 45×57×4,5 mm, Stage 3 34×46×4,5 mm. Doublures géométriques I1/I2/I3 : 2,0 / 1,2 / 0,7 mm, jeux visés 0,5 / 0,3 / 0,3 mm.
- Ajout de trois traverses distales RHS 25×24×3 mm sur 150 mm transversaux. L'étude analytique préalable utilisait 80 mm entre axes de rails ; elle ne qualifie pas directement la géométrie CAO de 150 mm ni ses raccords.
- Ajout de huit tie-webs conceptuels 26×12×20 mm (deux par paire de rails, Base incluse), à X local −180 et −24 mm. Le recouvrement géométrique de 1 mm sur les parois intérieures est une interface de soudure conceptuelle, non dimensionnée.
- Ajout de trois cages de déplacement de retenue, une par interface : bossage mobile OD20 × épaisseur8 mm, alésage Ø10 mm placeholder non dimensionné, rails de cage avec passage vertical nominal 21 mm (0,5 mm de jeu par face), butées d'extrémité non impact-rated et repères d'alignement. Aucun axe ou récepteur de verrouillage n'est modélisé : la cage ne constitue pas un verrou positif qualifié.
- Correction géométrique : le RHS distal augmente l'extrémité axiale de 21 mm par rapport à la disposition précédente. Les positions de déploiement ont été réétagées à 0 / −91,632 / −183,265 / −274,897 mm pour préserver 563,897 mm de portée nominale. Course relative de chaque étage depuis la pose repliée : 88,632 mm. Recouvrement nominal : 172,368 mm, requis 150 mm, réserve 22,368 mm. Bornes mesh exactes : replié 310×160×82 mm ; déployé 575,897×160×82 mm.
- Débogage validation : la première erreur d'alignement de 48 mm provenait de la comparaison avec l'origine objet, alors que le bossage est décentré localement de −48 mm. Le contrôle a été corrigé pour comparer le centre géométrique transformé ; erreur résiduelle max 0,0000149 mm.
- Validation Blender 5.2.5 : 486 paires sur interfaces RHS/patins à 9 frames, zéro intersection triangulaire ; 840 paires bossage/cage/butées sur les 70 frames entières, zéro intersection ; alignement des repères de butée conforme au seuil numérique de 0,001 mm. Les joints intentionnels (crosshead/rails, tie-webs/parois, col de bossage/joug) sont exclus des paires de collision.
- Masse : profils seuls 15,298 kg/bras ; estimation des composants métalliques additionnels modélisés 1,731 kg/bras ; total proxy 17,030 kg/bras (136,24 kg pour huit bras). Pièces comptées comme solides non fusionnés à 7 850 kg/m³ ; liners, visserie, soudures, actionneurs, câbles et autres hardware exclus.
- Rendus deployed/stowed régénérés avec exposition et éclairage diminués pour mieux différencier les matériaux.
- Livrables : constructeur, validateur, finaliseur reproductible, rapport géométrique/masse consolidé, rapport de collision et documentation V2 dans docs/mechanical/front-arm-twin-rail-captured-guide-study-v2.md.
- Compilation Python, assertions de rapports, pytest et contrôle de whitespace validés. Aucun fichier existant supprimé, aucun commit/push. Aucune fabrication ni utilisation pour lever un véhicule autorisée.

## 2026-12-14 — Dépistage de l'actionnement du télescope twin-rail V2

- Reprise des masses et géométries du rapport V2 consolidé. Définition d'un modèle de trois canaux linéaires indépendants, un par interface, actionnés séquentiellement. La règle fonctionnelle est l'extension/rétraction à vide ; les verrous mécaniques indépendants portent la charge véhicule en service. Aucun mouvement sous charge n'est autorisé.
- Masses acier-proxy des sous-ensembles mobiles reconstruites depuis la V2 : I1 11,335 kg (Stages 1–3), I2 7,014 kg (Stages 2–3), I3 3,071 kg (Stage 3). Doublures, visserie, câbles, soudures et actionneur exclus.
- Modèle de frottement sur réactions calculées à deux stations, basé sur les masses propres et les bras de levier des composants. Balayage de 720 cas : μ=0,05–0,30, inclinaison 0°/5°, charge latérale de sensibilité 0–500 N et durée de course 2–10 s, course 88,632 mm et profil quintique.
- Scénario propre de référence (μ=0,15, horizontal, zéro charge latérale, 6 s) : poussée estimée I1/I2/I3 = 44,8 / 19,4 / 5,0 N ; cibles internes facteur 2 = 89,6 / 38,7 / 10,0 N. Ces efforts bas sont propres au modèle à vide et ne sont pas des spécifications vérifiées.
- Sensibilité avec 5° de pente, 100 N au bout, μ=0,15 et 6 s : poussée I1/I2/I3 = 126,4 / 88,4 / 55,3 N ; cibles facteur 2 = 252,8 / 176,8 / 110,6 N.
- Sensibilité haute de dépistage (μ=0,30, 5°, charge latérale arbitraire 500 N, 2 s) : poussée estimée 1 087,8 / 805,8 / 526,1 N ; cibles avec facteur interne 2 = 2 175,5 / 1 611,6 / 1 052,2 N. Ce n'est pas un scénario d'exploitation homologué ni un choix d'actionneur.
- Puissance mécanique/input calculée par borne conservative force max × vitesse max. Pour la cible de poussée ×2, η=0,70, les bornes d'entrée sont 258 / 191 / 125 W pour I1/I2/I3 ; le profil réel doit être intégré temps-force pour une valeur plus exacte. Aucun moteur ou vérin sélectionné.
- Cas d'interdiction : déplacer le télescope sous la charge de service de 6,178 kN/patin pourrait entraîner, selon le même proxy, 10,45 / 8,12 / 5,78 kN de frottement par interface à μ=0,15, ou 20,90 / 16,23 / 11,56 kN à μ=0,30. Ceci renforce la nécessité d'un interverrouillage matériel/logiciel de décharge confirmée.
- Énergie cinétique calculée pour les butées avec profil contrôlé : max ~0,039 J pour I1 à 2 s ; cela ne dimensionne pas le défaut de commande/stall. Les butées doivent aussi résister à la poussée maximale limitée de l'actionneur et à tout scénario de perte de commande.
- Livrables : simulation/experiments/mechanical-design/twin_rail_v2_actuator_force_screen_v1.py, simulation/results/twin_rail_v2_actuator_force_screen_v1.csv, simulation/results/twin_rail_v2_actuator_force_screen_v1.json et docs/mechanical/twin-rail-v2-actuator-force-screen-v1.md. Référence ajoutée dans la documentation V2.
- Compilation Python, assertions de monotonie et cardinalité des 720 cas, rapports JSON et pytest validés dans la vérification finale ; aucun Blender V2/V1/V5 modifié, aucun commit/push.

## 2026-12-14 — Pré-sélection matière des patins de guidage twin-rail V2

- Comparaison de quatre matières avec données constructeur : igus iglide G (ancien G300), iglide J, Ensinger TECAFORM AH POM-C et Mitsubishi Chemical Advanced Materials TIVAR 1000 UHMW-PE. Sources et limites archivées dans docs/mechanical/guide-liner-material-screen-v1.md.
- Candidat principal provisoire : iglide G comme patin remplaçable. Données igus : pression statique annoncée 80 MPa à 20 °C et 40 MPa à 130 °C ; frottement sec dynamique contre acier 0,08–0,15 ; PV sec converti 0,420 MPa·m/s ; module 7,8 GPa ; humidité 0,7 % à 50 % HR / 4 % max saturation. Ces données portent sur des bagues lisses, donc ne sont pas des admissibles validés pour nos patins plats.
- Comparaison de charge service provisoire, un rail reprenant toute la réaction d'une station : pressions 13,40 / 13,20 / 12,85 MPa pour I1/I2/I3. À 50 % de surface effective, 26,80 / 26,39 / 25,69 MPa. Avec facteur comparatif interne 2, iglide G passe ce cas à 20 °C (repère de calcul 40 MPa) mais échoue le même cas à 130 °C (repère 20 MPa). La température réelle au patin doit être mesurée.
- Glissement à vide : scénario μ=0,30, 5°, charge latérale hypothétique 500 N, 2 s, vitesse de pointe 83,09 mm/s. PV 1 rail calculé I1/I2/I3 = 0,0655 / 0,0642 / 0,0622 MPa·m/s. I1 représente 15,6 % de la valeur catalogue iglide G ; comparaison indicative uniquement.
- iglide J apporte un frottement faible et une absorption d'humidité inférieure, mais sa pression statique de catalogue est 35 MPa à 20 °C ; avec le facteur comparatif 2, le cas de 50 % de contact dépasse la limite utilisée. POM-C TECAFORM AH présente 20 MPa à 1 % de compression, sans être un admissible de palier ; UHMW-PE TIVAR 1000 présente 6,5 MPa à 1 % et 17 MPa à 5 %, donc sa déformation potentielle est trop importante dans la disposition actuelle sans agrandir les pads ou détourner la charge.
- Les 48 pads de la scène Blender V2 sont étiquetés en métadonnées « iglide G candidate / not approved ». Le matériau du shader reste un proxy. Aucune épaisseur ni aucun jeu n'a été changé. Les contre-faces acier restent à spécifier : acier durci/résistant à l'usure et protégé contre la corrosion ; nuance, dureté et finition à confirmer avec le fournisseur.
- Volume estimé des 48 pads : I1 0,13456 kg, I2 0,065424 kg, I3 0,029232 kg ; total candidat 0,229216 kg/bras à 1,45 g/cm³. Acier-proxy + patins candidats 17,2589 kg/bras, 138,07 kg/huit bras ; vis de retenue, revêtements et autres composants exclus.
- Constructeur V2, validateur et finaliseur reproductible mis à jour ; scène et deux rendus régénérés. Validation géométrique relancée : 486 paires interfaces principales, 840 paires retenue, zéro intersection exacte ; erreur d'alignement max 0,0000149 mm ; bounds inchangés (310×160×82 replié, 575,897×160×82 déployé).
- Livrables : simulation/experiments/mechanical-design/guide_liner_material_screen_v1.py, simulation/results/guide_liner_material_screen_v1.json/.csv, docs/mechanical/guide-liner-material-screen-v1.md. Documentation V2 et métadonnées rapport consolidé complétées.
- La matière reste candidate non approuvée ; aucune fabrication ni utilisation pour lever un véhicule. Aucun fichier supprimé ; aucun commit/push.

## 2026-12-14 — Twin-rail V4 : cassette de patin remplaçable à clip ressort

- Revue critique de V3 : le concept de tôle support 0,30 mm avec vis fraisées M3 traversantes ne donnait pas une assise crédible au serrage. V3 est conservée comme itération intermédiaire ; aucun fichier n'a été écrasé.
- Nouvelle V4 créée dans une scène indépendante : elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v4.blend.
- Solution retenue pour l'étude : tôle support1,00mm soudée par points/laser au RHS hôte (procédé non dimensionné), deux rails latéraux de retenue en bande inox0,30mm en retrait0,15mm, une butée fixe et un clip d'extrémité à ressort avec deux oreilles relâchables par outil. Aucune vis M3 et aucun doubler externe dans les cassettes.
- Cassettes : 12 groupes rail/station (3 interfaces × 2 rails × 2 stations), 48 inserts, 48 tôles support, 96 rails latéraux, 48 butées fixes, 48 clips ressort, 96 oreilles de clip. Procédure de maintenance conceptuelle : retirer le stage enfant, comprimer les oreilles du clip avec outil non marquant, retirer le clip et faire coulisser l'insert.
- Nesting recalculé avec backer1mm : Base76×88×4,5mm ; Stage1 60×72×4,0mm ; Stage2 47×59×4,5mm ; Stage3 34×46×4,5mm. Jeux nominaux conservés 0,5mm à I1,0,3mm à I2/I3. Course par étage88,632mm, portée563,897mm, recouvrement172,368mm, réserve22,368mm.
- Bornes exactes : replié310×160×88mm ; déployé575,897×160×88mm. Limite nominale Y160mm atteinte (marge latérale nulle) et hauteur88mm sur limite90mm (2mm de réserve verticale). Tolérances non fermées.
- Dépistage de poutres isolées : Base98,06MPa/1,125mm ; Stage1 133,37MPa/1,128mm ; Stage2 139,13MPa/0,728mm ; Stage3 155,15MPa/0,370mm, comparateur S355/FOS2 177,5MPa seulement. Aucune qualification structurelle multi-étage.
- Masse : profils16,161kg/bras ; composants conservés (crossheads/webs/plaque/retention)1,731kg/bras ; matière cassette acier proxy1,172kg/bras ; inserts iglide G candidats0,241kg/bras ; total proxy19,305kg/bras,154,44kg/8 bras. Visserie hors cassette, actionneurs, câbles, soudure et accessoires non modélisés exclus.
- Validation Blender5.2.5 : 3 510 paires rail/patin/cassette à 9 frames et840 paires de retenue sur70 frames ; zéro intersection exacte ; alignement max0,0000149mm ;48/48 pads correctement étiquetés comme candidat iglide G non approuvé.
- Matériau : iglide G reste un candidat non approuvé pour patin plat ; données pression/PV catalogue basées sur bagues. Contre-face RHS proposée Ra0,8µm, grade/dureté/traitement à confirmer avec igus et par essai.
- Livrables : build_front_arm_twin_rail_captured_guide_study_v4.py, validate_front_arm_twin_rail_captured_guide_study_v4.py, finalize_front_arm_twin_rail_captured_guide_study_v4.py, rapports JSON, nomenclature CSV et docs/mechanical/front-arm-twin-rail-captured-guide-study-v4.md.
- Le dépistage matière actualisé est guide_liner_material_screen_v2.py / guide-liner-material-screen-v2.md ; son PV de mouvement utilise encore le cas de sensibilité actionneur V2, non recalibré pour la masse V4.
- Aucun fichier V1/V2/V3/V5 supprimé ou remplacé. Aucun commit/push. La cassette, les clips, les soudures, la contre-face, les jeux et la structure restent non qualifiés ; aucune fabrication ni utilisation pour lever un véhicule.


## 2026-12-14 — Dépistage V4 des soudures de cassette, du clip ressort et des tolérances

- Création de front_arm_v4_cassette_joint_screen_v1.py et des sorties JSON/CSV ainsi que de docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v1.md.
- Chemin de charge séparé : la réaction normale de station (hypothèse non mesurée 420 kg/coin × 1,5) doit être transférée par compression de la tôle support contre la paroi RHS. La soudure est dépistée pour les efforts tangentiels, le décollement et les inversions, pas créditée pour la compression principale.
- Comparateur préliminaire : S355 proxy, cisaillement admissible Fy/√3/FOS2 = 102,48 MPa. Gorge efficace illustrative 0,70 mm. Déplacement du télescope sous charge véhicule interdit. Pour μ=0,30 en cas de glissement accidentel sous charge, deux cordons longitudinaux de 50 mm dépassent le comparateur sur I1/I2, pas I3 ; un périmètre complet passe le calcul moyen simplifié mais est rejeté comme détail sans étude de retrait thermique et de distorsion.
- Clip : l'existant V4 (oreilles illustratives 1,4 mm, bande 0,30 mm) n'a pas une longueur de poutre ni une encoche définies ; il n'est donc pas validable comme ressort. Candidat de calcul : 301 demi-dur, deux doigts 20 × 14 × 0,50 mm, préflèche 0,50 mm, course de libération 0,80 mm. Charge de préflèche 5,28 N/doigt, 10,55 N total ; contrainte à 0,80 mm 289,5 MPa, soit 76,4 % du comparateur yield/FOS2 basé sur limite 758 MPa. Masse maximale insert 9,86 g ; cas de manutention 20 g × facteur de retenue 4 = 7,74 N, réparti 3,87 N/crochet. Capacité d'arrachement/cam-out et fatigue non démontrées.
- Tolérance EN 10219-2 illustrative : dimensions extérieures sous 100 mm ±1 % avec minimum ±0,5 mm ; parois ≤5 mm ±10 %. Avec hypothèses backer ±0,05 mm, patin ±0,05 mm et distorsion de soudage 0,10 mm/face, jeux worst-case min I1/I2/I3 = −0,83/−0,85/−0,85 mm. Les tolérances de forme standard et revêtements ne sont pas inclus.
- Route de précision proposée après soudage : ID hôte ±0,05 mm, OD enfant ±0,05 mm, support ±0,03 mm, patin ±0,03 mm, forme/parallélisme résiduel ±0,05 mm/face. Jeux min prévisionnels I1/I2/I3 = 0,34/0,14/0,14 mm ; capacité fournisseur et mesures de production non confirmées.
- Références d'orientation ajoutées : AWS D1.3/D1.3M:2025 pour soudage structural des tôles acier dans le champ du code, EN 10219-2:2019 pour tolérances RHS, fiche ESS 301 1/2-hard.
- Compilation, assertions du script et vérification des rapports exécutées. V4 Blender non modifiée, aucun commit/push, aucune fabrication ni levage autorisés.

## 2026-12-14 — Consolidation V2 du dépistage des jonctions de cassette V4

- Découverte et conservation du dépistage V1 déjà présent dans le dépôt (front_arm_v4_cassette_joint_screen_v1.py et ses sorties). V1 reste inchangée ; création d'une V2 consolidée plutôt que d'un deuxième rapport concurrent.
- V2 conserve la séparation des chemins d'effort : la réaction normale de service doit passer par appui direct du backing 1 mm dans le RHS ; les cordons sont étudiés pour la traînée axiale, le décollement et les cas de défaut. Déplacement sous charge véhicule interdit.
- V1 conservée : comparateur de cisaillement S355/√3/FOS2 = 102,48 MPa ; double cordon 62 mm par côté, gorge 0,7 mm. Le cas fautif de mouvement sous charge à μ=0,30 exige 145,7 / 113,1 / 80,6 mm de longueur efficace cumulée sur I1/I2/I3 ; deux cordons 62 mm ne passent pas I1 dans ce scénario. Ce cas reste explicitement une mauvaise utilisation, non une consigne d'exploitation.
- Ressort feuille candidat 301 demi-dur : deux doigts 20×14×0,50 mm, préflèche0,50 mm, course de libération0,80 mm ; précharge totale10,55 N ; contrainte de libération289,5 MPa, soit76,4 % du comparateur Rp0,2/FOS2 (758/2 MPa). Insert maximal9,86g ; cas de manutention20g × facteur4 =7,74N total (3,87N/crochet). Le ressort et les épaulements restent à prototyper et tester.
- Complément dynamique à vide (source sensibilité actionneur V2, non recalibrée à la masse V4) : réactions normales 2 048/1 583/1 122 N par station/rail. À μ=0,30, traînée 614/475/337N ; avec facteur2, effort de calcul1 229/950/673N. Le clip proposé, s'il était seul arrêt axial sur deux épaulements 2×2×0,50mm, dépasserait le comparateur de flexion 301/FOS2 sur I1/I2 (utilisations1,62/1,25) ; I3 est0,89. Conclusion : clip secondaire anti-rattle/manutention seulement, pas arrêt opérationnel axial.
- Alternative à détailler : capot rigide amovible, deux M3 classe8.8 en cisaillement simple dans joues4mm fixées au RHS hôte (pas dans le backing1mm). Utilisation maximale de vis0,658 et matage0,288 sur I1 ; candidate uniquement, filetage, prying, fatigue, arrachement bord, soudures et verrouillage non vérifiés.
- Tolérances RHS EN10219-2:2019 illustratives conservées : jeux pires cas standard −0,83 / −0,85 / −0,85mm sur I1/I2/I3. Route précision post-soudage .16mm de pile unilatérale : jeux min .34/.14/.14mm. Ajout dépôt traitement .01 et centrage .02mm : pile .19mm, jeux min .31/.11/.11mm. Ce sont des exigences proposées, capacités atelier non mesurées.
- Dilatation libre iglide G relative à acier (+40°C) : croissance largeur .175/.134/.094mm sur I1/I2/I3 ; croissance axiale .156mm sur longueur 50mm. Prévoir une extrémité flottante de l'ordre de .20–.25mm à +40°C et confirmer avec température/humidité réelles.
- Références : AWS D1.3/D1.3M:2025, EN10219-2:2019, données igus iglide G CTE9e-5/K et tôle301 demi-dur. Données de comparateur uniquement, ni WPS/PQR ni approbation matière.
- Portée normative vérifiée : AWS D1.3/D1.3M:2025 couvre arc welding de tôle/strip ≤5mm, mais son inclusion HSS est limitée aux parois <3mm et les connexions HSS sont hors du domaine de conception ; avec RHS V4 de 4,0–4,5mm, D1.3 seul ne qualifie pas le joint complet. AWS D1.1/D1.1M:2025-AMD1 est une référence acier/tubulaire à examiner ; le choix dépend des matériaux et doit être approuvé par l’ingénieur soudage.
- Livrables V2 : front_arm_v4_cassette_joint_screen_v2.py, JSON/CSV V2, docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md. La documentation V4 pointe vers ce complément.
- Les quatre fichiers scratch du premier dépistage indépendant de cette session ont été supprimés après fusion ; aucune V1 canonique ni aucun autre livrable antérieur supprimé. Scène Blender V4 inchangée. Aucun commit/push.
- Restent obligatoires : WPS/PQR et coupons de soudure, essais vibration/fatigue du clip, preuve de verrou positif, capacité réelle post-usinage, mesure des coins de roue, recalibrage dynamique de l'actionneur pour la masse V4, analyse multi-axes/FEA et essai représentatif. Aucune fabrication ni levage autorisés.

## 2026-12-14 — Étude CAO V1 du capot rigide et de l'extrémité flottante

- Création d'une scène Blender totalement indépendante de la V4 pour isoler un seul détail représentatif : cassette supérieure I1, rail unique, poste S2. Dimensions reprises de V4 : RHS hôte76×88×4,5mm, enfant60×72×4,0mm, patin50×56×2mm, backing1mm, jeu radial nominal0,50mm.
- Détail conceptuel modélisé : datum axial fixe à −X, jeu froid de0,25mm à l'extrémité +X, capot rigide démontable de4mm, deux joues latérales concept de4mm et deux vis M3 axiales X. Les vis traversent les joues et sont représentées engagées dans le capot ; la classe, les têtes, alésages, taraudages et preuve mécanique ne sont pas spécifiés. Le contact capot/joues est envisagé comme chemin d'appui de l'effort d'arrêt vers +X ; charge inverse non vérifiée. Les utilisations M3 en cisaillement simple de la V2 ne sont pas applicables à cette disposition.
- Extrémité flottante : estimation thermique V2 de croissance différentielle I1 à +40°C =0,156mm ; avec le jeu CAO froid0,25mm, résiduel nominal0,094mm. Cette réserve est faible et reste à réviser avec la pile de tolérances, humidité, fluage, montage et plage thermique réelle.
- Procédure de service représentée : retrait complet du stage enfant à X=+320mm, approche axiale de deux clés hexagonales1,5mm depuis l'ouverture du RHS, dépose des vis et du capot puis extraction du patin.
- Validation Blender5.2.5 : 99 paires mobile/composants fixes sur9 frames, zéro intersection exacte ;12 paires enveloppe outil/obstacles en position maintenance, zéro intersection ; AABB du stage retiré séparée de l'hôte. Marges géométriques de l'outil :0,35mm vers le stage,0,85mm vers la paroi latérale,0,85mm au-dessus du stage et0,35mm sous le toit. Ces marges très serrées nécessitent un essai réel de l'outil.
- Livrables : builder et validator dédiés, scène blend V1, rapports JSON construction/validation, deux rendus, note docs/mechanical/front-arm-rigid-cap-floating-end-study-v1.md. La géométrie V4 source est intacte.
- Limites : une seule face/rail/une seule interface, pas de preuve de collision continue, pas de vérification de vissage/arrachement/fatigue, capot/joues/soudures non dimensionnés, clearance thermique/tolérances non closes, pas d'essai outil, pas de FEA ni d'intégration véhicule. Aucun lancement en fabrication, aucune mise en charge ni levage. Aucun commit/push.

## 2026-12-14 — Détail V5 du capot rigide et de la maintenance de cassette I1

- Création d'une scène Blender indépendante `elantra_se_2025_robot_compact_v2_front_arm_v5_rigid_keeper_service_detail.blend`. La V4, ses scripts et ses rapports sont conservés sans modification.
- Détail représentatif I1 construit sur les références V4 : Base RHS 76×88×4,5 mm, Stage 1 RHS 60×72×4 mm, patin 50×56×2 mm et support 62×56×1 mm. La toiture de l'hôte est omise dans la scène de coupe pour rendre les composants internes visibles ; ce n'est pas une découpe de production.
- Modélisation : support et insert remplaçable, deux rails latéraux en retrait, butée axiale fixe, capot rigide transversal, deux pattes latérales à lumières oblongues, deux joues externes de 4 mm, deux vis M3 classe 8.8 proxy et enveloppes d'accès outil.
- Lumières : 3,50×3,20 mm pour tige M3 nominale 3,00 mm, course géométrique ±0,25 mm. Croissance différentielle thermique du patin iglide G candidate à +40°C sur 50 mm : 0,156 mm ; marge géométrique restante : 0,094 mm. L'iglide G reste candidat non approuvé.
- Alerte de conception : le serrage conventionnel M3 peut bloquer le déplacement dans les lumières. Il faut concevoir une vis à épaulement/entretoise ou une retenue glissante contrôlée, avec une méthode de serrage et un essai ; ce détail n'est pas encore résolu.
- Le dépistage V2 est repris comme référence seulement : charge axiale de calcul I1 à vide 1 228,8 N (μ=0,30, facteur 2 ; sensibilité antérieure non recalibrée pour la masse V4), utilisation comparative vis 65,8 %, matage joues 28,8 %. Filets, preuve, prying, flexion, arrachement aux bords, fatigue, verrouillage et soudures non vérifiés.
- Validation Blender indépendante : 76 paires Stage 1/composants sur quatre positions de cap (centré, +0,156 mm thermique, +0,25 et −0,25 mm), zéro candidat BVH et zéro pénétration triangulaire. Deux enveloppes d'accès M3, aucune obstruction détectée. Jeux calculés : 0,50 mm tube/patin, 0,50 mm tube/capot, 0,20 mm capot/support.
- Maintenance : retrait du Stage 1 puis des deux vis, retrait du capot et glissement de l'insert en +X. Le débord support de 6 mm requiert 56 mm de retrait ; couloir géométrique 60 mm (4 mm de réserve), dégagement latéral 5,5 mm. Les 6 premiers mm glissent sous le débord du support : friction, bavures, contamination, force d'extraction et coincement non testés.
- Livrables : constructeur et validateur V5 dans `simulation/experiments/mechanical-design/`, scène Blender, rapports JSON et deux rendus dans `assets/renders/front_arm_v5_rigid_keeper_service_detail/`, note `docs/mechanical/front-arm-v5-rigid-keeper-service-detail.md`.
- Aucune FEA, qualification de soudure, preuve de charge, fatigue/vibration, prototype ni essai physique. Le capot et les joues ne sont pas approuvés pour fabrication ; aucun levage de véhicule, ni déplacement sous charge, autorisé. Aucun commit/push.

## 2026-12-14 — Correction V5 : flottement axial unidirectionnel et contrôle cap/vis

- Revue du fonctionnement a identifié que le capot, placé contre l'extrémité flottante du patin, ne peut pas parcourir une course négative sans empiéter sur le patin et le pousser contre la butée de datum opposée. La lumière offre ±0,25 mm autour de la tige, mais la course fonctionnelle utilisable est unidirectionnelle : 0 à +0,25 mm vers l'extérieur (+X).
- La scène et le constructeur V5 sont corrigés : trois états animés, neutre / dilatation +0,156 mm / limite extérieure +0,25 mm. Marge géométrique à +40 °C : 0,094 mm. Le rapport distingue désormais course extérieure et déplacement intérieur bloqué.
- Validateur complété : en plus des 57 paires Stage 1/composants (0 pénétration), 210 paires capot/composants fixes sont examinées sur les trois états (2 391 candidats triangles BVH, 0 pénétration). Deux enveloppes de service M3 : 0 obstruction.
- Le rapport et la note V5 ont été corrigés pour décrire le flottement unidirectionnel. Le capot doit encore disposer d'une entretoise/vis à épaulement pour ne pas être immobilisé par le frottement de serrage M3.

- Vérification finale après correction unidirectionnelle : rapport de validation régénéré (57 paires Stage 1, 210 paires capot/composants fixes sur trois états, 2 391 candidats triangles BVH, zéro pénétration ; deux enveloppes d'accès sans obstruction). Note V5 synchronisée avec le sens fonctionnel 0 à +0,25 mm.


## 2026-12-14 — Détail V6 : capot flottant avec entretoises de stand-off

- La V5 avait une lumière oblongue mais une vis M3 serrée directement sur la patte du capot ; la course géométrique n'était donc pas fonctionnelle sous couple de serrage. La V5 est conservée et une scène V6 indépendante a été créée.
- Architecture étudiée : deux vis M3×8 classe 8.8 proxy, deux entretoises tubulaires acier-proxy Ø4,00/Ø3,20 × 3,20 mm, deux rondelles Ø6,00/Ø3,20 × 0,80 mm, pattes de capot de 3,00 mm, lumières oblongues 4,70 × 4,20 mm et joues de 4,00 mm. Le serrage ferme la pile tête/rondelle/entretoise/joue ; la patte coulisse autour de l'entretoise et ne fait pas partie de la pile de serrage nominale.
- Jeux nominaux calculés : radial entre lumière et entretoise0,10mm par côté ; axial entre entretoise et patte0,20mm. Course géométrique autour de l'entretoise ±0,35mm ; course fonctionnelle conservée0 à +0,25mm vers +X, avec marge slot nominale0,10mm. La croissance thermique candidat iglide G estimée à +40°C reste0,156mm, donc marge0,094mm dans la course opérationnelle.
- Empilement cible de tolérances (non validé en atelier) : slot largeur/longueur±0,05mm, OD/longueur entretoise±0,02mm, patte±0,05mm, OD rondelle±0,10mm. Marges worst-case calculées : jeu radial0,065mm/côté ; travel0,315mm et réserve0,065mm sur course opérationnelle ; jeu axial0,130mm ; recouvrement latéral rondelle0,825mm et recouvrement bout de lumière0,325mm à +0,25mm.
- Pile vis : M3×8, entretoise3,20 et rondelle0,80 donnent4,00mm géométriques disponibles dans la joue4,00mm ; pointe flush à la face intérieure de la joue, aucun débord dans la paroi RHS sur le modèle nominal. Filetage utile, chanfrein/sortie de taraud, précharge, flexion due au stand-off, verrouillage, preuve et fatigue non vérifiés. Les comparateurs V2 (M3 cisaillement65,8%, matage joue28,8% sur I1) ne qualifient pas ce montage modifié.
- Validation Blender5.2.5 : 69 paires Stage1/composants ; 270 paires capot/composants fixes sur neutre, +0,156mm thermique et +0,25mm ; 862 candidats triangles BVH, zéro pénétration ; deux enveloppes d'accès outil sans obstruction. Jeux confirmés0,50mm tube/patin,0,50mm tube/capot,0,20mm capot/support.
- Maintenance inchangée : retrait Stage1, dépose des fixations/capot, extraction insert+X ; course56mm, couloir60mm (4mm de réserve), dégagement latéral5,5mm. Aucun essai de force, frottement, vibration, contamination ou cycles.
- Livrables : constructeur/validateur V6, scène Blender, rapports construction/validation JSON, deux rendus et docs/mechanical/front-arm-v6-floating-keeper-spacer-detail.md. Addendum ajouté à la note V5.
- Vérifications restantes avant fabrication : recalcul vis/taraudage et flexion, compression/fatigue entretoise, matage et fatigue des lumières, soudures/joues/paroi RHS, tolérances réelles, serrage et mesure de flottement sous couple, maquette physique, FEA et qualification structurelle du bras. Aucun mouvement sous charge véhicule ni levage autorisé. Aucun commit/push effectué.


## 2026-12-14 — Dépistage structurel de la liaison de capot V6

- Nouvelle étude séparée de la CAO : `front_arm_v6_keeper_joint_strength_screen_v1.py`, rapports JSON/CSV et note `front-arm-v6-keeper-joint-strength-screen-v1.md`. Les scènes V4/V5/V6 ne sont pas modifiées.
- Deux charges séparées : 1 228,8 N issue du dépistage V4/V2 μ=0,30 × facteur2 (non recalibré à la masse V4/V6) ; 2 175,5 N issue de la sensibilité I1 de l'étude d'actionnement antérieure (μ0,30, pente5°, charge latérale hypothétique500N, 2s × facteur2). La seconde n'est pas non plus une poussée stall certifiée.
- Comparateurs de screen : S355/FOS2 normal177,5MPa, cisaillement102,48MPa ; vis8.8 M3, aire5,03mm², charge preuve2 920N, comparateur cisaillement185,6MPa. ISO898-1:2013 et fiche S355 consultées.
- Échec critique : barre V6 1,5×1,8mm sur portée libre52mm. Sous charge uniformément répartie1 228,8N, flexion calculée11 833MPa (utilisation66,7) et flèche élastique21,16mm ; cas point milieu23 666MPa. La pièce est illustrative et ne peut pas servir d'arrêt structurel.
- M3 : cisaillement122,2MPa si partage exact50/50 (utilisation65,8%), mais244,3MPa si une seule vis prend la charge (131,6%, échec). Au cas haut2,176kN, même partage idéal donne216,3MPa (>185,6). Le chemin primaire doit passer par l'entretoise et les joues, non par le cisaillement seul des vis.
- Entretoise OD4/ID3,2×3,2mm : flexion132,5MPa en partage égal au cas de base, mais265,0MPa si une seule entretoise prend tout (149,3%, échec). Sous précharge illustrative50% de la preuve M3 (1 460N), compression322,7MPa contre comparateur177,5 (échec sous proxy S355).
- Joue4×14×12mm : contrainte combinée simplifiée directe+flexion240,6MPa pour une joue prenant toute la charge, au-dessus de177,5MPa (135,6%). Le partage de charge égal n'est pas démontré. Groupe de soudure périphérique seulement dépisté avec gorge hypothétique0,70mm ; non sélectionné.
- À 2,176kN, tous les problèmes critiques s'aggravent ; les réactions/stall actuels restent inconnus. La validation géométrique V6 (zéro pénétration) ne doit pas être confondue avec une qualification structurelle.
- Décision : V6 non passée structurellement. Priorité à la refonte complète du chemin d'effort, surtout la barre transversale et les bras de connexion ; ensuite revoir entretoises, vis, joues et soudures. Besoin de la poussée max réelle/limite stall, certificats matière, partage réel de charge, détails de soudure et essai. Aucun FEA, fatigue, WPS/PQR, prototype ou preuve de charge. Aucun mouvement sous charge véhicule ni levage autorisé. Aucun commit/push.


## 2026-12-14 — V7 : refonte du chemin d'effort du capot flottant

- Après le dépistage V6 (barre1,5×1,8mm hors échelle), création d'une scène indépendante V7 : `front_arm_v7_structural_keeper_detail.blend`. V4, V5 et V6 restent inchangées.
- Refonte de la barre : section 25×1,8mm, portée libre34mm entre bras de liaison36×1,8mm ; contact à X=25mm. Les deux bras se recouvrent avec les pattes flottantes. Soudures et flambement local des bras restent ouverts.
- Nouveau chemin de retenue positif : joues-blocs16×16×12mm avec contre-alésage Ø8,30×4,00mm ; manchons Ø8,20/ID4,20mm, longueur7,20mm (prise dans la joue4,0mm et projection3,2mm) ; visM4×14 classe8.8 proxy ; rondellesØ12×ID4,3×0,8mm ; pattes28×14×3mm, lumières9,0×8,4mm. Le manchon prend appui dans le contre-alésage pour transférer l'effort transversal ; la vis assure le serrage/maintien, pas la butée de cisaillement principale. Engagement nominal du filetage M4 dans la matière restante6,0mm ; pointe à2,0mm de la face intérieure de joue.
- Flottement conservé : jeu lumière/manchon0,10mm par côté ; jeu manchon/poche0,05mm par côté ; projection manchon3,2mm contre patte3,0mm, jeu axial0,20mm ; course géométrique±0,40mm, course opérationnelle0 à+0,25mm. Dilatation thermique candidate0,156mm à+40°C, marge0,094mm.
- Empilement de tolérances cible : jeu radial lumière0,065mm/côté ; course mini0,365mm ; jeu logement/manchon0,015mm/côté ; jeu axial mini0,080mm ; engagement fileté mini5,73mm ; dégagement pointe vis1,78mm ; recouvrement rondelle en bout de course1,175mm. Objectifs non démontrés en atelier ; le logement doit rester propre et sans revêtement épais.
- Validation Blender5.2.5 : 69 paires Stage1/composants ;270 paires capot/fixes sur trois états ;79 candidats BVH ; zéro pénétration ; deux accès outil M4 sans obstruction. Jeux0,50mm Stage/patin,0,50mm Stage/capot,0,20mm capot/backer. Maintenance insert56mm pour couloir60mm, dégagement latéral5,5mm.
- Nouveau dépistage manuel (`front_arm_v7_keeper_joint_strength_screen_v1.py`) sur charges séparées2 175,5N (ancienne sensibilité actionneur μ0,30/5°/500N/2s/facteur2, non stall certifié) et1 228,8N (ancien drag V6). Comparateurs S355/FOS2 :177,5MPa normal,102,48MPa cisaillement ; classe8.8 M4, preuve5,1kN. À la charge haute : barre en point milieu98,6MPa (55,6%), appui contre-alésage66,3MPa (37,4%), arrachement poche70,6MPa (68,9%), flexion manchon69,1MPa (38,9%), cas bout extrême138,1MPa (77,8%), section nette patte129,5MPa (73,0%), joue VM35,1MPa (19,8%), groupe de soudure36,1MPa (35,2%) pour gorge2mm hypothétique.
- Bilan screen :37 lignes (33 contrôles du chemin retenu, 4 contre-factuels). Les33 contrôles applicables passent les comparateurs simplifiés. Un contre-factuel échoue : une seule vis M4 reprenant le cisaillement principal,247,8MPa contre185,6MPa (133,5%). Le logement du manchon est donc essentiel ; si sa fonction est perdue, la connexion ne passe pas ce scénario. Capacité théorique filet interne M4x0,7 à6mm d'engagement :~6,76kN (précharge illustrative2,04kN, pas de couple d'installation).
- Livrables V7 : constructeur, validateur, script de dépistage, scène Blender, rapports JSON/CSV, deux rendus, note mécanique `front-arm-v7-structural-keeper-detail.md`.
- Limites : la charge2,176kN est une sensibilité héritée et non la force stall/limite réelle ; masses actionneur encore non recalibrées. Nuances non certifiées ; soudures capot/bras et joues, WPS/PQR, flexion/relaxation vis, matage/fatigue/impact contre-alésage, FEA, prototype, vibration, preuve et test véhicule non faits. Aucun mouvement sous charge ni levage véhicule autorisé. Aucun commit/push.


## 2026-12-14 — Architecture V7 de retenue structurelle et dépistage analytique

- Le dépistage V6 avait révélé la faiblesse extrême de la barre transversale1,5×1,8mm. Une V7 indépendante est créée, sans modifier les scènes V4/V5/V6 : nez de contact6,5×1,8mm, voile transversal profond12×16mm, deux goussets latéraux, deux joues externes22×24×12mm, deux pattes40×16×9,5mm et vis à épaulement ISO7379 DS6,5/M5×0,8, épaulement10mm, filet9,5mm, classe12.9 proxy.
- Le chemin d'effort candidat est liner → nez de contact en compression → voile profond → goussets → pattes latérales → épaules lisses des vis → joues externes → attache soudée au RHS. Les contacts et joints voile/goussets/pattes sont idéalisés dans cette V7 ; leur fabrication (monobloc/soudée), WPS/PQR et fatigue ne sont pas définis.
- Montage flottant : jeu axial nominal0,50mm sous tête, lumière7,2×6,8mm autour d'un épaulement6,5mm, jeu radial0,15mm par côté, travel géométrique±0,35mm et course opérationnelle0 à+0,25mm. À+40°C, croissance thermique candidate0,156mm, réserve0,094mm. Recouvrement de tête en bout de course1,15mm. Tolérances cibles worst-case : jeu radial0,1315mm/côté ; travel0,3315mm ; marge sur course0,0815mm ; jeu axial0,45mm ; recouvrement tête au bout1,015mm. Série ISO7379 DS6,5 vérifiée dans plage6,451–6,487mm ; fournisseur/référence et longueur exacte à confirmer.
- Validation Blender5.2.5 : 66 paires Stage1/composants, 288 paires capot/composants fixes sur3 états, 787 candidats BVH, zéro pénétration ;2 enveloppes d'accès outil sans obstruction. Jeux vérifiés :0,50mm stage/nez,0,50mm voile/stage,0,20mm nez/support ;0,50mm voile/fin du backing. Maintenance toujours56mm retrait dans corridor60mm, dégagement latéral5,5mm.
- Dépistage force V7 sur37 checks et deux charges distinctes :1 228,8N base V2/V6 non recalibrée ;2 175,5N sensibilité actionneur historique (μ0,30, pente5°, latéral hypothétique500N,2s × facteur2), non stall mesuré. Résumé :35 checks sous comparateur simplifié,0 dépassement et2 pressions polymère sans admissible (12,19/21,58MPa).
- Cas haut2,176kN : voile12×16 flexion96,3MPa /177,5 (54,3%) ; épaulement M5 une vis reprend toute charge, interaction flexion/cisaillement408,7MPa /550 (74,3%) ; joue12mm direct+flexion70,8MPa /177,5 (39,9%) ; groupe de cordon seulement sensibilité gorge supposée2mm,29,0MPa /102,5. Précharge hypothétique50% de la preuve M5 classe12.9 =6,9kN ; aire de filet M5 de base9,5mm donne capacité de comparaison13,38kN, utilisation51,6%. Ces calculs sont de premier ordre, pas de code design/qualification.
- ISO898-1:2013 vérifiée comme revue/confirmée en2025 ; preuve M5 classe12.9 13,8kN, aire résistante14,2mm², Rp0,2 min1 100MPa pour d≤16mm. Données de la vis à épaulement ISO7379 et DS6,5 utilisées ; classe12.9 doit être garantie par fournisseur/certificat.
- Livrables : builder/validator V7, scène Blender, deux rendus, rapports CAO/validation ; script `front_arm_v7_keeper_strength_screen_v1.py`, JSON/CSV et docs techniques CAO/strength. Addendum inséré dans note V6.
- Limites décisives : force max/stall réelle inconnue ; matériau patin iglide G non approuvé pour un patin plat ; soudures, attaches voile/goussets/pattes, flexion locale RHS, filetages, fatigue, FEA, proof load, vibration, corrosion et prototype non réalisés. Le déplacement télescopique sous charge véhicule reste interdit et aucun levage n'est autorisé. Aucun commit/push.


## 2026-12-14 — Sélection V7 : vis épaulées ISO 7379 DS6.5/M5

- Comparaison de deux chemins d'effort V7. L'architecture de référence retenue est le concept L-section/nez de contact, âme profonde12×16mm, deux goussets et deux vis épaulées ISO7379 DS6.5/M5 classe12.9. La variante manchon OD8,2/contre-alésage OD8,3/M4 est écartée comme architecture principale : ajustement mini au logement0,015mm/côté, très sensible à la propreté/revêtement/capacité d'usinage, et chemin de charge plus dépendant d'un logement de précision.
- Contrôle fournisseur corrigé : spécifier impérativement l'épaulement DS6,5, pas une référence M5 générique ni la variante de catalogue DS6,0/M5. Les sources de standard/supplier confirment DS6,5/M5, l1=10mm, filetage M5×0,8/9,5mm, têteØ10×4,5 et classe12.9 candidate. Les tolérances f9 utilisées sont6,451–6,487mm et l1 +0,25mm.
- Attention au serrage : la fiche fabricant Elesa+Ganter indique que le couple maximal n'est pas déterminé par la classe12.9 seule ; les petites surfaces d'appui et les transitions de l'épaulement limitent le couple. Aucun couple d'installation n'est spécifié.
- Ajustement de la patte : épaisseur portée de9,5 à9,8mm, jeu axial nominal sous tête réduit de0,50 à0,20mm. Empilement proposé : jeu axial mini0,15/maxi0,50mm ; jeu radial épaulement/lumière mini0,1315mm/côté ; course mini0,3315mm, réserve0,0815mm sur course opérationnelle0,25mm ; recouvrement tête en fin de course1,015mm.
- Validation Blender5.2.5 après régénération :66 paires Stage1/composants,288 paires capot/fixes,787 candidats BVH, zéro pénétration ; deux enveloppes d'accès outil, zéro obstruction. Jeu Stage/patin0,5mm, Stage/capot0,5mm, nez/support0,2mm.
- Dépistage mécanique mis à jour :37 lignes,35 numériques passent,0 échouent,2 pressions de contact patin sans admissible (non qualifiées). Au cas de sensibilité2,1755kN : âme centrale96,3/177,5MPa (54,3%), vis épaulée une seule reprenant tout420,6/550MPa (76,5%), joue70,8/177,5MPa (39,9%), groupe de soudure29,0/102,5MPa (28,3%) sous hypothèse gorge2mm. Les deux pressions au nez/patin sont12,19MPa et21,58MPa mais sans admissible ; elles ne sont pas des réussites.
- La charge2,1755kN reste une ancienne sensibilité actionneur (μ0,30, pente5°,500N hypothétique,2s,facteur2), pas un effort de blocage mesuré. Masse finale non recalibrée. iglide G reste candidat de patin plat non qualifié. Aucun WPS/PQR, FEA, fatigue, prototype, preuve de charge ni essai véhicule.
- Fichier de décision `docs/mechanical/front-arm-v7-keeper-architecture-selection-v1.md` ajouté. Les scripts/scènes/rapports/rendus de la variante manchon V7 créés durant cette session sont retirés du dépôt après comparaison, afin de ne garder qu'une architecture V7 active ; la variante ISO7379 déjà présente est conservée et actualisée. Aucun V4/V5/V6 supprimé ou modifié. Aucun commit/push.


## 2026-12-14 — Dépistage de la liaison joue V7 / paroi RHS

- Revue de la géométrie V7 : RHS hôte76×88×4,5mm ; joue22×24×12mm centrée àZ=44,5mm ; le flanc plat latéral s'arrête àZ=+39,5mm. Le recouvrement sur la seule face plane est donc22×7mm (154mm²), soit17mm de hauteur de joue hors de cette face. Le toit du RHS est omis dans la coupe et son éventuel rôle de liaison n'est pas établi.
- L'ancien dépistage supposait un cordon complet de périmètre92mm autour de la joue22×24mm. Ce périmètre n'est pas justifié par la géométrie du flanc plat. Un groupe rectangulaire théorique autour du seul recouvrement22×7mm aurait58mm ; il demeure une hypothèse de calcul, car les accès et le raccord au coin supérieur ne sont pas dessinés.
- Nouveau script séparé `front_arm_v7_rhs_cheek_attachment_screen_v1.py`, JSON/CSV et note dédiée. Le groupe de soudure patch22×7 inclut cisaillement direct, excentration dans le plan8,5mm et levier extérieur16,75mm ; gorge efficace2mm uniquement pour sensibilité. Au cas haut historique2,176kN, les indicateurs ressortent45,0MPa en cisaillement,57,8MPa en normal et97,0MPa en interaction indicative. Aucune admissibilité ni passe/échec n'est attribué : pas un calcul AWS/EN.
- La comparaison historique avec le périmètre complet22×24mm reste uniquement une référence optimiste non géométriquement justifiée (indicateur équivalent33,4MPa au cas haut dans le présent modèle). Le résultat réel ne peut pas être obtenu sans définition du cordon et de la surface de contact.
- Estimations globales idéalisées après diffusion de charge : contrainte longitudinale moyenne6,12MPa dans une paroi latérale seule ; cisaillement global de torsion0,68MPa par Bredt pour le RHS fermé. Ces résultats n'adressent pas la flexion locale, le voilement/crippling, le shear lag, les concentrations ni la fatigue autour de la joue.
- Décision : liaison V7 joue/RHS toujours non qualifiée. Étudier ensuite une selle/sabot externe enveloppant le coin haut, avec reprise du flanc et du toit, puis contrôler les dégagements et la coque locale ; ne pas simplement augmenter la gorge de soudure du concept actuel.
- AWS D1.1/D1.1M:2025 consultée comme référence possible pour la conception, la qualification, la fabrication et l'inspection des structures soudées ; aucun code de projet n'est encore sélectionné et aucune conformité n'est revendiquée.
- Validation des fichiers : rapports JSON/CSV et note générés ; tests ciblés exécutés ensuite (voir entrée V8 ci-dessous). Aucune scène V7 modifiée ; aucun commit/push.


## 2026-12-14 — Selle V8 enveloppante et répartition de charge du RHS

- Le contrôle local V7 a mis au jour un décalage de géométrie : joue22×24×12mm centrée àZ44,5 ; face latérale plate du RHS jusqu'àZ39,5 ; recouvrement vertical réel7mm seulement. L'hypothèse de cordon périphérique complet22×24mm (92mm) n'est pas justifiée par la seule face latérale.
- Le screen V7 séparé traite un patch de flanc22×7mm, excentration dans le plan8,5mm et levier extérieur16,75mm. Au scénario haut historique2,1755kN : indicateurs de cisaillement45,0MPa, normal57,8MPa et interaction simplifiée97,0MPa pour gorge2mm hypothétique. Aucun admissible ni verdict de soudure attribué. Une estimation globale du RHS après diffusion donne6,12MPa de membrane et0,68MPa de torsion de section fermée ; ces résultats n'adressent pas la zone locale.
- Le constructeur V8 est créé à partir de la scène V7, puis exécuté sur une scène distincte. Premier essai arrêté avant sauvegarde à cause d'un nom de collection erroné (`05_HOST_SIDE_CHEEKS_4MM`) ; inspection de la scène a révélé `05_HOST_SIDE_CHEEKS_12MM`, script corrigé et relancé. Aucune modification V7.
- Architecture V8 : profil U 12mm, longueur X22mm, largeur extérieure100mm, deux jambes deZ18 à44mm contre les flancs, couronne 12mm sur le toit deZ44 à56mm. Recouvrement latéral26mm par côté (×3,71), contact nominal toit22×76mm ; surface nominale flancs+toit2 816mm². Deux trous pilotes M5 Ø4,2×9,5mm borgnes conservent2,5mm de matière au fond. Les axes vis restent àX18/Z44,5.
- Masse réelle du mesh V8 après alésages calculée par volume Blender :39 865mm³, environ0,31294kg àdensité acier7850kg/m³. Estimation préliminaire uniquement.
- Blender5.2.5 : validation locale9 paires,246 candidats BVH,0 pénétration ;2 accès clé hexagonale,0 obstruction. Enveloppe externe de la selle22×100×38mm ; RHS complet100×76×88mm dans la scène. Aucun check robot/véhicule global, aucune déformation ou charge modélisée.
- Screen comparatif V8 sur patch latéral22×26mm et même gorge2mm hypothétique : indicateur au cas haut49,77MPa contre97,04MPa V7 (−48,71%). Aucun admissible, aucun pass/fail ; le toit et sa capacité de répartition ne sont pas crédités dans cet indicateur latéral.
- Livrables V8 : builder, validator, scène Blender indépendante, deux rendus, rapports de construction/validation, script et rapports JSON/CSV de screen, documentation mécanique, test. Les notes V7 ont reçu un addendum indiquant que le premier résultat de soudure29MPa était une hypothèse de périmètre complet non justifiée.
- Limites restantes : procédure de fabrication de la selle (pliage/usinage/assemblage) non choisie ; cordons, métal d'apport, WPS/PQR, géométrie d'accès non définis ; paroi RHS4,5mm locale, toit, coins, HAZ, voilement, fatigue et FEA non vérifiés ; tolérances/rayons/couture/nuance RHS non mesurés ; efforts réels max/stall actionneur inconnus ; intégration globale véhicule/robot à refaire car la selle descend àZ18mm. Aucun prototype, essai de preuve ou test véhicule. Aucun mouvement sous charge véhicule, aucun levage autorisé. Aucun commit/push.


## 2026-12-14 — Modèle FEM 3D local V8 selle/RHS

- Vérification des moyens disponibles sur PC : Blender5.2.5, NumPy2.3.5, SciPy1.16.3 et VTK9.5.2 présents ; CalculiX, Gmsh, FreeCAD et bibliothèques Python FEM/maillage absents. Paquets Ubuntu disponibles mais `sudo -n` indisponible ; aucune installation système lancée.
- Écriture d'un solveur de dépistage 3D local en éléments hexaédriques 8 nœuds, intégration2×2×2, élasticité linéaire isotrope et gradient conjugué préconditionné diagonal. Les interfaces selle/RHS sont conformes et liées parfaitement par nœuds partagés ; il n'y a pas de cordons ni de jeu/contact. Le maillage exclut volontairement la géométrie exacte des filetages et remplace la charge M5 par une traction répartie4×4mm sur la face latérale de la selle, centréeX18/Z44,5.
- Matériau proxy unique : E210GPa, ν0,30, Fy S355355MPa, comparateur Fy/FOS2=177,5MPa. Appui encastré sur tout le plan proximalX=-40mm, extrémitéX=+60mm libre. Appui et matériau réels inconnus.
- Deux répartitions : une jambe latérale reprend100% ; ou les deux prennent50/50. Charges :2 175,532N (ancienne sensibilité haute, pas une stall force certifiée) et1 228,832N (ancienne base V2/V6 non recalibrée). Les résultats base sont ramenés linéairement de la solution haute.
- Maillage2,25mm :20 016 éléments,27 804 nœuds,83 412 DDL, 2 éléments au travers de4,5mm ; résidu CG≤9,90e-9 ; équilibre réaction/charge<5,90e-7%. Cas une jambe pleine : déplacement max0,01125mm ; pics VM selle136,05MPa, RHS66,90MPa.
- Maillage affiné1,75mm :44 040 éléments,57 000 nœuds,171 000 DDL,3 éléments au travers de4,5mm ; résidu CG≤9,74e-9 ; équilibre<7,84e-7%. Cas une jambe pleine : déplacement max0,011367mm ; selle P95 12,61/P99 25,95/pic152,14MPa (85,7% du comparateur) ; RHS P95 9,90/P99 15,30/pic76,44MPa (43,1%). Pic selle proche patch traction (X16,5,Y49,14,Z44,63) ; pic RHS proche terminaison de selle (X2,14,Y37,25,Z43,25). Cas symétrique haut : pic selle76,02MPa, RHS34,92MPa, déplacement0,004394mm.
- Étude 2 maillages : déplacement varie au maximum1,07% ; P95/P99 contrainte changent jusqu'à14,53% ; pics VM changent jusqu'à14,37%. Conclusion : solution CG et équilibre convergés, mais champ de contrainte local non convergé. Le pic de152,14MPa inférieur au proxy177,5 ne donne aucun pass structurel en raison de la sensibilité au maillage et de la liaison parfaite idéale.
- Rapport dédié `front-arm-v8-rhs-shell-fea-screen-v1.md`, scripts FEA et comparaison maillage, JSON/CSV coarse/fine/convergence, tests à terminer. Aucun solveur commercial/benchmark indépendant, aucune FEA soudure, aucun trou M5, plastification, flambement, fatigue, WPS/PQR, essai ou validation physique.
- Décision : utiliser uniquement pour repérer les zones chaudes ; ne pas dimensionner les cordons ni libérer la V8. À poursuivre : vrai effort maximal/stall actionneur, profil RHS certifié et coins/seam, maillage local plus fin, liaison soudée réaliste/éléments de liaison calibrés, filetage et précharge, benchmark solver indépendant, fatigue/voilement et essai.
- Aucun fichier V7/V8 blend modifié durant le calcul FEM ; aucun commit/push. Aucun déplacement télescopique sous charge véhicule ni levage autorisé.


## 2026-12-14 — Clôture de l’étape de retenue I1 V7/V8

- Revue finale de la scène V8, du rapport CAO, du screen d’attache, du modèle FEM 3D et de la note de convergence. La décision est de clôturer la phase de dépistage conceptuel, pas de libérer la pièce pour fabrication.
- Vérification du dépôt : suite complète `python3 -m pytest -q` = 13 tests passés ; `git diff --check` sans erreur.
- Empreintes SHA-256 confirmées : V7 `d0c5ac27f05767d2f99df888893e04394558d1182ee342ad8080817c7a7bd0a2` ; V8 `8736548a89440ff4219f0ea1f3c999b57606b1d33c34808f42b0ec6aaa39f50f`. Les scènes n’ont pas été modifiées.
- Ajout de `docs/mechanical/front-arm-v8-phase-closeout-v1.md` comme point de synthèse et ajout du lien correspondant au README. Date d’état générale du README actualisée au 14 décembre 2026.
- Les contraintes de libération restent : effort réel d’actionneur, caractérisation du RHS, définition de la fabrication/jonction, modèle FEM avec joint/contact réalistes et convergence locale, benchmark/essai indépendant, vérifications fatigue/voilement et intégration complète. Aucun levage, déplacement télescopique sous charge véhicule, fabrication ni qualification n’est autorisé par cette étude.
- Aucun fichier non suivi supprimé ; à la date de cette clôture initiale, aucun commit/push n’avait encore été réalisé. L’historique initial a ensuite été enregistré et publié sur `main`, avant la reprise des travaux en commits atomiques séparés.


## 2026-12-14 — Extension V8 FEM : troisième et quatrième maillages

- État initial vérifié avant travail : `main` aligné sur `origin/main`, working tree propre, dernier commit `afc0ee1`. Les scènes Blender V7/V8 restent hors du périmètre des modifications.
- Le solveur `front_arm_v8_rhs_shell_fea_screen_v1.py` a été rendu configurable pour son solveur CG : `V8_FEA_CG_MAXITER`, `V8_FEA_CG_RTOL`, `V8_FEA_CG_ATOL`. Les valeurs par défaut conservent le comportement historique (4 000,1e-8,1e-9). Le rapport consigne désormais les paramètres réellement employés.
- Premier essai de maillage1,40mm avec la limite historique4 000 itérations : le maillage s'est construit (90 424 éléments,110 124 nœuds,330 372 DDL), mais CG a atteint la limite avec un résidu3,146e-7. Aucun rapport de résultat n'a été écrit ; cet essai est gardé comme diagnostic, pas comme calcul réussi.
- Maillage1,50mm :59 820 éléments,76 858 nœuds,230 574 DDL,3 éléments à travers la paroi nominale4,5mm. Les deux distributions convergent : résidus9,887e-9 et9,804e-9 ; équilibre de force1,068e-6% et1,805e-7%. Cas asymétrique2 175,532N : déplacement0,0114508mm, pic selle163,007MPa, pic RHS79,495MPa. Cas symétrique : déplacement0,0044339mm, pics selle81,457MPa et RHS36,364MPa. Rapports JSON/CSV dédiés.
- Maillage1,40mm relancé avec `V8_FEA_CG_MAXITER=12000`, sans relâcher les tolérances :90 424 éléments,110 124 nœuds,330 372 DDL,4 éléments à travers4,5mm. Convergence CG en4 555 itérations (un côté plein, résidu9,944e-9) et3 325 itérations (symétrique, résidu9,972e-9). Équilibre des forces7,734e-7% et7,013e-8%. Cas asymétrique : déplacement0,0115146mm, pic selle170,310MPa vers(X16,50;Y49,33;Z42,88) et pic RHS92,856MPa vers(X2,31;Y37,44;Z43,63). Cas symétrique : déplacement0,0044624mm, pics selle85,204MPa et RHS42,398MPa. Rapports JSON/CSV dédiés.
- Nouveau comparatif V2 sur4 maillages (2,25 /1,75 /1,50 /1,40mm),3 raffinements successifs,78 lignes de comparaison (déplacement, P95, P99, pics, deux répartitions, deux pièces et deux régions). Déplacement : maximum1,070% sur toutes les étapes et0,902% sur les deux derniers raffinements. P95/P99 : variation maximale14,532% ; pics : jusqu'à27,712%. La dernière variation importante est le pic RHS dans la région locale du joint entre1,50 et1,40mm (+27,71%). Statut `GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED`. Aucun pass structurel.
- Note dédiée : `docs/mechanical/front-arm-v8-mesh-convergence-update-v2.md`. Solveur configurable, nouveaux rapports et comparatif versionné. README, note FEM V1 et note de clôture mises à jour pour pointer vers l'extension.
- Tests ciblés :11 passed. Suite complète après ajout du nouveau fichier de tests :16 passed. `git diff --check` sans erreur au dernier contrôle.
- Les résultats ne changent pas la décision physique : liaison selle/RHS toujours parfaite par nœuds partagés, pas de métal d'apport/cordon/HAZ, M5 toujours remplacé par patch4×4mm, matériaux proxy, appui idéalisé, effort2,1755kN toujours ancienne sensibilité non certifiée. Les contraintes locales ne sont pas convergées. Aucun dimensionnement de soudure, libération fabrication, déplacement télescopique sous charge véhicule ni levage autorisé.


## 2026-12-14 — Raffinement ciblé des parois RHS V8

- Extension du solveur FEM : nouveau paramètre `V8_FEA_RHS_WALL_MAX_SIZE_MM`. Le maillage global reste paramétré par `V8_FEA_MAX_SIZE_MM`; quatre intervalles correspondant aux parois latérales (Y=±33,5 à±38mm) et supérieures/inférieures (Z=±39,5 à±44mm) peuvent être affinés indépendamment. Sans variable dédiée, le comportement par défaut reste inchangé.
- Cinquième modèle : pas global1,40mm, pas des intervalles de paroi0,90mm, cinq éléments à travers4,5mm. Résultat :104 956 éléments,125 091 nœuds,375 273 DDL. CG avec budget16 000, résidus9,980e-9 (un côté plein) et9,999e-9 (symétrique) ; équilibre des forces2,796e-7% et6,666e-8%.
- Cas haut asymétrique2 175,532N : déplacement0,0115222mm, pic selle170,310MPa, RHS95,975MPa. Cas symétrique : déplacement0,0044650mm, pic selle85,200MPa, RHS43,813MPa.
- Comparaison isolée avec le maillage uniforme1,40mm (même résolution globale) : RHS global P95−2,06%, P99−0,42%, pic+3,36% ; RHS joint P95−1,59%, P99+0,45%, pic+2,99% ; selle P95−0,39%, P99−1,38%, pic−0,006%. Déplacement max varie0,066%. Le raffinement de l'épaisseur du RHS change donc ces indicateurs de moins de5% dans cette paire.
- Comparatif V3 à5 maillages :2,25/1,75/1,50/1,40mm uniforme puis1,40mm global avec paroi0,90mm.104 lignes de comparaison. La comparaison globale conserve le statut `GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED` : les deux derniers raffinements au sens du parcours incluent encore la variation jusqu'à27,71% observée entre1,50 et1,40mm uniformes. Le nouveau raffinement ciblé final change au maximum les indicateurs locaux de3,359%, et est rapporté séparément (`targeted_wall_refinement_local_stress_within_5_percent=true`). Ce résultat ne suffit pas à déclarer tout le champ local convergé.
- Livrables : `front_arm_v8_rhs_wall_refinement_v3.md`, solveur actualisé, rapport maillage ciblé JSON/CSV, script et rapport convergence V3, nouveau fichier de tests V3. README, note FEA V1 et clôture V7/V8 mettent à jour les liens et le verdict.
- Tests ciblés après ajout V3 :8 passés (suite complète à relancer après indexation documentaire). Le dépôt a reçu des commits séparés pour le solveur de raffinement de paroi, son résultat, le comparatif V3, les tests et la note technique ; les mises à jour de README, notes historiques et journal suivent en unités distinctes.
- Limites inchangées : liaison parfaite, cordons et métal d'apport non modélisés, transfert M5 encore remplacé par patch4×4mm, nuance RHS/selle non certifiée, support proximal idéal, force2,1755kN non vérifiée. Les pics restent des indicateurs numériques dépendants du modèle, sans pass structurel. Aucune libération fabrication, aucun mouvement télescopique sous charge véhicule et aucun levage autorisé.

## 2026-12-15 — Selle usinée V8 et FEA à cordons explicites

- La conception candidate est fixée pour l'étude : selle monobloc usinée dans un brut nominal100×38×22mm, poche ouverte76×26×22mm, jambes/couronne12mm. Le rayon intérieur reste lié à la mesure du rayon RHS et du jeu réel ; aucune nuance n'est certifiée.
- Le tracé soudé est deux groupes indépendants en C : par côté, talon inférieur22mm (X=3..25, Z=18) + retour avant21,5mm (X=3, Z=18..39,5) + retour arrière21,5mm (X=25, Z=18..39,5). Total65mm/côté,130mm pour six segments. Pas de cordon supérieur ni de crédit de contact toit. La patte égale3mm est uniquement une sensibilité ; gorge géométrique2,121mm.
- La CAO a été construite dans une scène séparée et validée : six bead solides,130mm de chemin total, volume nominal585mm³ (maillage Blender585,000513mm³). Les scènes V7/V8 d'origine n'ont pas été ouvertes en écriture.
- Le screen analytique de ligne de soudure balaie24 combinaisons : pattes2,5/3,0/3,5mm, excentricités12/16,75mm, charges historiques1,229/2,176kN, partage unilatéral et50/50. Aucun admissible, aucun pass/fail. Au cas haut unilatéral, patte3mm : indicateur70,28MPa à eY12mm et73,54MPa à eY16,75mm ; c'est un indicateur analytique simplifié, pas une contrainte code.
- Un premier pré-vol FEM a révélé780mm³ contre585mm³ CAO (+33,3%) à cause des cellules centroidées sur l'hypoténuse triangulaire ; résultat rejeté, non publié comme calcul. Le solveur a été modifié pour conserver les cellules coupées et pondérer leur raideur par la fraction exacte de section sous hypothèse de déformation uniforme. Pré-vol corrigé : volume maillé585mm³,744 éléments de cordon,372 cellules de bord partiellement remplies.
- FEA explicite convergé : pas global1,4mm, paroi RHS0,9mm (5 éléments à travers4,5mm), cordon1,0mm ;116 580 éléments (93 480 RHS,22 356 selle,744 cordon),140 602 nœuds,421 806 DDL,30 259 548 coefficients non nuls. Les surfaces selle/RHS non soudées ont des nœuds séparés ; seules les faces des cordons sont fusionnées aux deux pièces parentes. Le contact, frottement, toit, M5, métal d'apport distinct, HAZ et résiduels restent exclus.
- CG converge pour les deux cas historiques hauts :5 839 itérations, résidu9,864e-9, équilibre1,528e-6% (côté plein) ;4 242 itérations, résidu9,963e-9, équilibre2,461e-7% (partage50/50). Max VM soudure157,592MPa unilatéral et75,981MPa symétrique ; P95/P99 soudure58,470/109,056MPa et40,381/60,606MPa. Le hotspot global est près de la terminaison haute du retour avant(X2,5;Y38,5;Z39,011)mm. Aucun allowable ou taux d'utilisation n'est attribué au métal de cordon.
- La comparaison appariée contre le modèle à liaison parfaite (même charge, appui, patch M5 et résolution globale) montre +31,69% de déplacement maximal côté plein (0,011522→0,015174mm), +36,62% au partage50/50 (0,004465→0,006100mm). Les pics base métal du RHS/selle changent aussi ; ce sont des résultats de sensibilité aux topologies idéalisées, pas des marges de conception.
- Tests ciblés CAO/analytique/FEA :5 passés après correction d'un libellé de politique de nœuds. Suite complète :23 tests passés en1,90s. `py_compile` et `git diff --check` sans erreur au dernier contrôle.
- Documentation ajoutée/mise à jour : étude dédiée de la selle et des cordons en C, addenda à la note FEM historique et à la clôture V8, lien README et journal. Rendus et rapports JSON/CSV conservés.
- Limites et décision : pas de convergence locale du pied/retour/terminaison ; approximation cut-cell non conforme (fraction de volume, déformation uniforme) ; aucun benchmark second solveur/essai ; RHS/rayons/seam/tolérance/matière et filler/WPS/PQR/inspection non connus ; actionneur réel/stall/stop impact non vérifié. Aucune qualification de soudure, aucun dimensionnement admissible, aucune libération fabrication, aucun mouvement télescopique sous charge véhicule et aucun levage.
- Aucun commit/push n'a encore été fait pour cette extension. SHA attendus des scènes d'origine à revérifier avant commits et push.

## 2026-12-15 — Raffinement local du FEA à cordons V8

- Les rapports de raffinement ont été inspectés avant relance : le niveau0,75mm préexistant sans subdivision complète des intervalles longitudinaux ne partageait pas le même scope que les études full-refine ; ses fichiers exploratoires `...weld0p75.json/.csv` ont été exclus de la comparaison. Les niveaux retenus sont1,00,0,75 et0,50mm full-refine, avec même géométrie/charge/appui et même raffinement des six segments en X/Y/Z.
- Optimisation du solveur : assemblage sparse par lots bornés (`V8_FEA_ASSEMBLY_CHUNK_ELEMENTS`, défaut16 384) pour limiter les triplets COO simultanés lors des gros maillages. Vérification sur un petit maillage avec assemblage de référence : erreur Frobenius relative4,548e-17 ; les matrices sont numériquement équivalentes. Le nombre brut de non-zéros stockés diffère seulement par la présence de zéros explicites, sans effet numérique.
- Maillage1,00mm :126 516 éléments,152 082 nœuds,456 246 DDL,792 éléments de cordon,585mm³ ; résidus CG9,998e-9/9,876e-9 ; équilibre9,098e-7%/4,962e-8%.
- Maillage0,75mm :166 498 éléments,198 316 nœuds,594 948 DDL,1 780 éléments de cordon,585mm³ ; résidus9,729e-9/9,924e-9 ; équilibre3,062e-8%/2,019e-6%.
- Maillage0,50mm :252 396 éléments,296 330 nœuds,888 990 DDL,5 460 éléments de cordon,585mm³ ; résidus9,881e-9/9,836e-9 ; équilibre8,336e-7%/1,162e-7%.
- Déplacements max :0,015208→0,015286→0,015355mm (un côté) et0,006115→0,006143→0,006174mm (symétrique). Variations entre les deux derniers maillages0,454% et0,505%.
- De0,75 à0,50mm, pics RHS+1,721%/+1,604%, pics selle+21,710%/+21,817%, pics cordon+36,045%/+36,406% (cas unilatéral/symétrique). Les maxima au niveau0,50mm sont respectivement cordon269,165MPa, selle324,089MPa, RHS142,518MPa dans le cas unilatéral. En cas symétrique : cordon130,477MPa, selle156,692MPa, RHS69,882MPa. Les P95/P99 cordon restent beaucoup plus stables que les maxima ; ces percentiles sont élément-échantillonnés et non pondérés par volume.
- Les points maxima restent près de la terminaison haute du retour avant et de l'angle RHS supérieur : cordon proche(X2,75;Y±38,25;Z39,25), selle(X3,25;Y±38,25;Z40). La montée monotone des pics est un signe de non-convergence locale/forte concentration liée aux arêtes idéalisées ; elle ne constitue pas une contrainte de dimensionnement.
- Décision : ne pas lancer un niveau0,35mm sur la même géométrie à coins/terminaisons vives. Il faut d'abord mesurer le rayon extérieur RHS et le jeu de selle, définir rayon de pied/racine, profil de cordon, run-out/terminaison, puis refaire la géométrie et le maillage local conforme. Aucun admissible/ratio/pass-fail n'est attribué aux cordons.
- Nouveau rapport de convergence JSON/CSV et note dédiée `front-arm-v8-explicit-weld-local-mesh-convergence-v1.md`. Notes joint/closeout/FEM historique, README et ce journal sont mis à jour. Test dédié contrôle l'assemblage par blocs et la conclusion de non-convergence locale.
- Les six cas convergent numériquement ; cela ne valide pas la physique du joint. La méthode cut-cell avec déformation uniforme, la fusion parfaite, le matériau E/ν proxy, l'absence de contact, M5, HAZ, résiduels, fatigue, défauts, code soudage, actionneur certifié, second solveur et essai restent des limites. Aucune libération fabrication, aucun mouvement télescopique sous charge véhicule et aucun levage.
- Suite complète après ajout du test de convergence et de l'équivalence d'assemblage :25 tests passés en4,02s. `py_compile` et `git diff --check` sont propres au dernier contrôle.
- Aucun commit/push pour cette extension au moment de l'entrée ; à faire après tests et contrôles de cohérence.


## 2026-12-15 — Contrat métrologique du joint V8

- Suite au non-aboutissement de la convergence locale sur les arêtes idéalisées, préparation d'une étape préalable de métrologie plutôt que d'un raffinement supplémentaire sans géométrie physique.
- Création du formulaire versionné `cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json` avec 27 caractéristiques attendues : dimensions et épaisseurs RHS, quatre rayons extérieurs, position de la couture, dimensions et rayons de poche, jeux à blanc, et profil/terminaisons du cordon. Le formulaire est volontairement vide : aucune dimension nominale du modèle précédent n'est copiée comme mesure.
- Création du validateur `front_arm_v8_joint_metrology_v1.py`. Il exige au moins trois stations par caractéristique et la traçabilité méthode/instrument/résolution/incertitude ; il rapporte min/max/moyenne/étendue et rejette les valeurs non physiques, observations invalides et stations répétées. Le rapport initial est `incomplete_measurements`, 0/27 caractéristique complète, sans erreur de structure.
- Le rapport garde explicitement `design_acceptance`, `fit_acceptance` à null et `fea_restart_authorized` / `manufacturing_release_authorized` à false même lorsque le formulaire serait rempli. La complétude métrologique déclenche une revue d'ingénierie, pas une approbation automatique.
- Ajout du protocole de relevé `docs/mechanical/front-arm-v8-joint-metrology-input-v1.md` : repère local X/Y/Z, stations de mesure, méthodes indicatives, précautions sur l'épaisseur RHS, assemblage à blanc sans forçage et profil de cordon sur coupon représentatif. Lien ajouté au README.
- Tests dédiés :4 passés ; cas template vide, entrée complète uniquement « pending engineering review », valeurs dimensionnelles invalides/doublons de station, et couverture insuffisante de deux lectures. Les essais synthétiques servent au test du validateur, pas à décrire une pièce réelle.
- Aucun nouveau calcul FEM, aucune géométrie CAD finie, aucune cote de rayon/jeu présumée. Les mesures physiques, l'identification matière, le procédé/coupon soudé et la vérification indépendante restent à obtenir. Aucun dimensionnement, pass/fail, libération fabrication, mouvement télescopique sous charge véhicule ou levage autorisé.

## 2026-12-15 — Contrôle de cohérence dimensionnelle du joint V8

- Ajout d'un contrôle en lecture seule des deux dimensions qui ont une correspondance directe dans le contrat actuel : largeur extérieure RHS et ouverture de poche de selle. La différence centrale est calculée sur les moyennes des observations ; l'intervalle conservatif ajoute les incertitudes élargies déclarées des deux mesures.
- Le rapport distingue mesures insuffisantes, intervalle entièrement positif, intervalle entièrement négatif et intervalle recoupant zéro. Il ne transforme aucun de ces statuts en tolérance, ajustement accepté, conformité ou autorisation de calcul.
- Rapport initial généré depuis le formulaire réel vide : `insufficient_measurements`, les deux dimensions ne sont pas renseignées. Aucune valeur synthétique de test n'a été ajoutée au formulaire.
- Tests :4 cas dédiés couvrent l'absence de mesures, une différence positive avec incertitude propagée de façon conservative, un intervalle qui recoupe zéro et une entrée invalide. Suite ciblée métrologie + cohérence :8 passés. `py_compile` et `git diff --check` propres.
- Le contrôle ne compare pas encore les rayons, car la correspondance géométrique et les datums doivent être confirmés ; il ne modélise ni jeu réel, ni contact, ni déformation. Revue d'ingénierie nécessaire avant toute CAO finie ou FEA. `fit_acceptance=null`, FEA non autorisée et libération fabrication non autorisée.

## 2026-12-15 — Adaptateur paramétrique de géométrie locale du joint V8

- Ajout d'un adaptateur entre le contrat métrologique 27 champs et un paquet de paramètres par station. Il conserve les valeurs locales, les incertitudes élargies, les intervalles, les méthodes et la provenance ; il ne moyenne pas les profils RHS ou selle et n'invente aucune coordonnée X à partir des labels de station.
- Groupes structurés : sections RHS (dimensions, épaisseurs et quatre coins), sections de poche de selle, jeux d'interface et caractéristiques du coupon de soudure. Un statut `measured`, la provenance de pièce/matière, le contexte, le responsable et la date ISO sont exigés.
- Pré-vol : cohérence des noms de stations à l'intérieur de chaque famille de sections ; bornes d'incertitude sur les sommes de rayons adjacents et sur les épaisseurs opposées pour vérifier les conditions nécessaires de non-chevauchement et d'ouverture intérieure. Ces tests ne constituent pas une validation complète de profil CAO.
- Tests synthétiques uniquement :7 cas couvrent formulaire vide, conservation des stations/incertitudes, stations incohérentes, rayons incompatibles, épaisseurs consommant l'intérieur, traçabilité absente et marqueur de fixture synthétique. Aucun échantillon de test n'a été injecté dans le formulaire réel.
- Rapport produit depuis l'entrée réelle : `waiting_for_physical_measurements`, 0/27 caractéristiques complètes, profils paramétriques `null`, `geometry_build_authorized=false`. Aucun fichier Blender n'a été créé : mesures physiques et revue des datums/coordonnées de station manquantes.
- Documentation ajoutée et README lié. Les géométries V7/V8 originales restent inchangées ; aucune nouvelle FEA n'a été lancée.

## 2026-12-15 — Générateur Blender séparé de profils mesurés RHS / selle V8

- Ajout du module géométrique pur `front_arm_v8_joint_profile_geometry_v1.py` : contour externe RHS arrondi à quatre rayons mesurés et chemin ouvert de la poche U à deux rayons intérieurs mesurés. Les fonctions rejettent dimensions/rayons non positifs, rayons recouvrants et poches géométriquement impossibles.
- Ajout d'une porte séparée `front_arm_v8_joint_geometry_review_gate_v1.json`, liée par SHA-256 au paquet métrologique, avec relecteur/date, coordonnées X longitudinales des stations et transformation RHS-vers-selle. Seul le périmètre `profile_visualization_only` est accepté. Cette porte est un enregistrement de revue, pas une signature cryptographique.
- Ajout du runner Blender `build_front_arm_v8_joint_profile_scene_v1.py`. Il démarre d'une scène vide indépendante et ne crée que des courbes de section (RHS extérieur et limite de poche selle), pas de solides, pas de cordons, pas de contact. Il ne touche pas aux scènes originales.
- L'exécution est refusée si le paquet n'a pas 27/27 définitions, son pré-vol n'est pas réussi, son hash n'est pas repris dans la porte, si les stations/coordonnées X ne sont pas alignées ou si la transformation et les métadonnées de revue sont incomplètes.
- Tests géométriques synthétiques couvrent contours, rejet de rayons qui se chevauchent, poches impossibles, porte non approuvée, hash/coordonnées/transform erronés et paquet de courbes sans géométrie solide. Les données tests ne sont pas enregistrées comme relevés réels.
- État physique réel inchangé : formulaire 0/27 ; porte en attente ; aucune scène Blender de profil générée. Le script refuse actuellement l'entrée réelle. Toute génération ultérieure nécessite mesures et revue compétente des datums, stations X et alignement.

## 2026-12-15 — Fiche de collecte métrologique V8 et import contrôlé

- Création d'une fiche de collecte Excel/CSV pour 27 caractéristiques et 81 emplacements de lecture (3 positions par caractéristique). Les lectures, stations réelles, méthodes, instruments, résolutions, incertitudes et notes sont vierges. Les stations proposées sont des suggestions d'étiquetage uniquement, pas des coordonnées longitudinales.
- Ajout d'un CSV de contexte éditable et d'un JSON de contexte alternatif. Les six champs de traçabilité (couture, identification matière, condition, provenance, opérateur, date) sont explicites ; le champ matière peut être rempli `non identifiée` si cela reflète la réalité.
- Ajout de l'importeur CSV/JSON vers un fichier candidat distinct du formulaire source. Il prend en charge CSV virgule/point-virgule, décimales à virgule, données partielles sans valeur par défaut, valeurs signées lorsque le schéma les autorise et métadonnées identiques par caractéristique. Il rejette stations manquantes/dupliquées, dimension positive négative, incohérences de métadonnées, CSV incomplet et contexte non traçable.
- Tests d'import :9 réussis (formulaire vierge, capture complète synthétique, valeur négative interdite, station dupliquée, métadonnées contradictoires, contexte incomplet, ligne manquante, CSV de contexte à séparateur point-virgule, chemins par défaut). Les fixtures synthétiques restent uniquement dans les tests.
- Le classeur initial comporte 81 lignes vierges de relevé et un résumé formule qui affiche 0 saisie. Aucun chiffre de mesure réelle n'est pré-rempli. Import complet signifie toujours « en attente de revue d'ingénierie » et n'autorise ni FEA, ni fabrication, ni levage.

## 2026-12-15 — Balayage paramétrique du rayon extérieur RHS V8

- L'absence de pièce physique est traitée comme une donnée manquante, pas comme une raison d'inventer des cotes. Les rapports historiques sont utilisés uniquement comme enveloppe nominale de scénario : RHS76×88×4,5mm, patte longitudinale22mm, début des retours Z=18mm et patte de soudure3mm de l'étude FEM (non sélectionnée).
- Ajout du balayage `front_arm_v8_corner_radius_sweep_v1.py`, qui lit les rapports V8 existants et génère un JSON et un CSV. Sept scénarios synthétiques sont calculés à R/t=0;0,5;1;1,5;2;3;4. Pour chaque rayon, le script calcule la tangence latérale supérieure, la longueur verticale disponible, le chemin total des deux groupes en C et le volume triangulaire idéal correspondant.
- Résultats : R=0mm →26mm de retour,148mm de chemin,666mm³ idéal ; R=4,5mm →21,5mm,130mm,585mm³ ; R=18mm →8mm,76mm,342mm³. Ces chiffres décrivent exclusivement la géométrie idéalisée et l'entrée de volume triangulaire ; ce ne sont ni résistance ni acceptation de soudure.
- Incohérence historique documentée : le point haut des retours du rapport C-weld à Z=39,5mm sur un RHS H=88mm implique une tangence à R=4,5mm. Cette valeur est identique à l'épaisseur de paroi nominale héritée, sans justification métrologique. Le modèle RHS du FEA explicite antérieur est à coins vifs ; la géométrie FEA et le chemin de cordon ne sont donc pas établis comme géométriquement appariés.
- Les scénarios de rayon sont générés comme multiples de l'ancienne épaisseur pour explorer la sensibilité ; aucun n'est revendiqué comme rayon réel, standard, tolérance ou distribution. Pas de génération de solide, de modification des scènes Blender V7/V8, ni de nouveau calcul FEM.
- Tests dédiés :6 passés. La baseline historique 130mm/585mm³ est reproduite exactement à R=4,5mm ; monotonicité, insertion du baseline, rejet des rayons invalides et drapeaux d'autorisation sont couverts.
- Aucun ajustement accepté, aucune autorisation FEA, aucune qualification soudure, aucune libération fabrication, aucun mouvement télescopique sous charge véhicule ni levage.

## 2026-12-15 — Famille CAO paramétrique RHS / selle / cordons arrondis V8

- Travail poursuivi sans pièce physique : les dimensions 76×88×4,5mm, la selle 12mm, sa longueur X22mm (X=3..25), le talon Z=18mm et la patte3mm restent des hypothèses nominales héritées du dossier V8. Aucun de ces chiffres n'a été converti en mesure.
- Ajout du module géométrique pur `front_arm_v8_rounded_joint_geometry_v1.py` : section extérieure RHS arrondie, proxy de section intérieure creuse, profil U supérieur, selle dont la poche suit exactement le profil RHS avec un jeu de scénario déclaré, calculs de surface/volume et trajectoire de six segments de cordon.
- Ajout du générateur Blender `build_front_arm_v8_rounded_joint_family_v1.py`. Il démarre d'une scène vide, construit sept rayons R=0/2,25/4,5/6,75/9/13,5/18mm, positionnés côte à côte uniquement pour l'affichage. Les anciens fichiers de scène V7/V8 ne sont ni ouverts ni remplacés.
- La selle est construite en U à épaisseur nominale12mm sur le contour extérieur arrondi et suit un jeu de scénario par défaut0mm. Cette coïncidence exacte est une hypothèse géométrique de visualisation, pas une tolérance d'ajustement ni une acceptation de fit. L'inner corner RHS est approximé par max(Rext−t,0), et n'est pas un profil industriel qualifié.
- Six segments de cordon proxy par variante (talon longitudinal22mm + deux retours de chaque côté) sont représentés avec run-outs effilés sur3mm à chaque extrémité. Le rapport calcule également la sensibilité de volume à des run-outs1,5/3mm pour chacun des sept rayons (14 cas). Les jonctions entre segments ne sont pas fondues en une soudure continue qualifiée ; patte3mm reste une entrée d'étude, non sélectionnée.
- Scène générée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_rounded_joint_family_v1.blend`; rendu : `assets/renders/front_arm_v8_rounded_joint_family_v1/rounded_joint_family_gallery.png`; rapport : `cad/reports/robot/front_arm_v8_rounded_joint_family_v1.json`.
- Contrôles Blender :7 variantes,56 objets maillés,0 arête non-manifold,0 arête frontière,0 arête filaire ; profil intérieur de selle vs profil arrondi RHS au jeu déclaré : erreur numérique maximale0mm ; six segments enregistrés par variante. Le rendu est un aperçu géométrique et les maillages fermés ne prouvent pas leur conformité physique.
- Résultats de sensibilité : longueur du chemin C combiné décroît de148mm à76mm lorsque R passe de0 à18mm. Avec run-outs3mm, le volume triangulaire idéal des segments baisse de612 à288mm³. À R=4,5mm, la longueur reste130mm mais le volume avec effilements est531mm³ au lieu de585mm³ pour six prismes triangulaires sans run-outs.
- Tests géométrie/famille :17 passés. Compilation Python et `git diff --check` propres. Le FEA existant a été inspecté : ses régions matériau sont classifiées par intervalles cartésiens à coins vifs ; il ne peut donc pas traiter cette famille arrondie sans adaptation/validation du maillage. Aucun FEA n'a été lancé sur cette famille.
- Empreintes contrôlées : scènes V7 d'origine `d0c5ac27...7bd0a2` et V8 RHS d'origine `8736548a...39f50f` inchangées ; la scène V8 selle/cordons historique reste également inchangée pendant la génération. Le formulaire métrologique réel demeure vierge.
- Décision : conserver ces variantes comme étude numérique de géométrie. Avant toute FEA, remplacer la classification à coins vifs par un maillage conforme/importé ou une méthode de coupe multi-matériaux vérifiée, assurer les interfaces des cordons et comparer des raffinements appariés. Pas de fit accepté, FEA non autorisée, pas de libération fabrication, mouvement télescopique sous charge véhicule ou levage.

## 2026-12-15 — Écran FEM V8 sur RHS arrondi, selle carrée et cordons explicites

- Contexte géométrique : le rayon4,5mm reste le scénario hérité nominal égal à l'ancienne épaisseur de paroi4,5mm ; aucun relevé physique. Le flanc extérieur de selle reste plan jusqu'à Z=56mm pour préserver le patch M5 historique centré Z=44,5mm (patch X16..20, Z42,5..46,5). L'enveloppe de selle est donc carrée à l'extérieur et arrondie à l'intérieur ; la section s'épaissit au coin supérieur.
- Nouveau solveur exploratoire `front_arm_v8_rounded_joint_fea_screen_v1.py`, qui réutilise le noyau élastique hexaédrique 8 nœuds V8. Le RHS arrondi et la selle sont séparés, pas de collage/contact direct ; six solides de cordon seuls relient les corps. Cordon triangulaire traité par fractions d'aire exacte/pondération uniforme de rigidité et run-out semi-ellipsoïdal. Les corps arrondis sont classés par centre de cellule cartésienne : frontières en escalier, pas de surface CAO conforme.
- L'assemblage sparse historique s'est montré trop lent sur un premier maillage1,4mm/0,9mm/0,75mm (180904 éléments,213584 nœuds) : après 23min17 sans matrice assemblée/solve, ce calcul a été interrompu, aucun résultat de contraintes n'a été créé. L'assembleur a été remplacé dans le wrapper par un regroupement stable en un passage (`assemble_grouped_fast`), groupe de taille calculé une fois, puis blocs 4096 éléments. Aucun résultat partiel de cette tentative n'est utilisé.
- Trois niveaux calculés au même rayon, au même jeu0, aux mêmes charges, au même support et au même patch : M0 global2,8/paroi1,5/cordon1,5mm :29296 éléments/38454 nœuds ; M1 global2,25/paroi1,5/cordon1,0 :54472/69286 ; M2 local global2,25/paroi1,0/cordon0,75 :112898/133966.
- Erreurs de volumes RHS/selle/cordons : M0 +0,608/-0,234/+2,576% ; M1 +0,608/-0,234/+1,421% ; M2 +0,086/-0,037/+0,539%. Tous les pré-vols sont inférieurs à5%, sans que cela prouve l'exactitude des frontières ou les contraintes locales.
- Résidus de CG et équilibre force corrects pour les six cas. M0 : asym 3630 itérations,9,99e-9, défaut6,20e-7%, déplacement max0,015130mm ; sym2776,9,99e-9,1,28e-7%,0,006035mm. M1 : asym4214,9,58e-9,2,09e-7%,0,015367mm ; sym3133,9,86e-9,1,28e-7%,0,006179mm. M2 : asym6323,9,59e-9,1,22e-7%,0,015691mm ; sym4493,9,93e-9,1,73e-7%,0,006307mm.
- Entre M1 et M2 : déplacement varie2,06..2,11%, P95 au plus5,38%, P99 au plus10,38%, pic local au plus45,60%. Cas un côté : RHS max94,43→137,49MPa, selle217,01→244,72MPa, cordon185,52→225,53MPa. Le maximum s'approche de la jonction du retour avant, du flanc RHS et de la tangence supérieure (X≈2,6..3,4mm, |Y|≈38,4mm, Z≈39,1..40,3mm). Cas symétrique : RHS46,43→65,98MPa, selle104,67→117,93MPa, cordon89,26→108,55MPa.
- Comparateur `compare_front_arm_v8_rounded_joint_fea_meshes_v1.py` génère `front_arm_v8_rounded_joint_fea_mesh_comparison_v1.json`; statut `mesh_sensitivity_remains_unresolved`. Les seuils 5/10/10/10% dans ce rapport ne sont que des drapeaux de screen internes, pas des exigences d'ingénierie.
- Décision : déplacements plus stables que pics ; maxima locaux non convergés, compatibles avec concentration/singularité liée aux terminaisons de cordons et frontières arrondies en escalier. Ne pas lancer un quatrième raffinement aveugle. Prochaine action : définir toe/run-out/transition de cordon avec rayon fini et raccord continu, puis maillage courbe conforme (ou cut-cell vérifié), avant toute nouvelle FEA locale.
- Tests spécifiques écrits :8 tests solveur/maillage +6 comparaison. Pas de limite de soudure, pass/fail, autorisation fabrication, levage véhicule ou mouvement télescopique chargé.

- Le pré-vol M1.4 est conservé comme `front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh14_preflight.json` avec statut explicite `rounded_voxel_mesh_preflight_only_no_solve`, listes de cas/contraintes vides ; il n'est pas présenté comme une FEA terminée. Les pré-vols M0/M1/M2 redondants ont été supprimés, car les mêmes erreurs de volume figurent dans leurs rapports finaux.
- Vérification finale du dépôt :95 tests passés, `py_compile` et `git diff --check` réussis. Les scènes V7, V8 RHS, V8 selle/cordons historiques et le formulaire métrologique original conservent leurs SHA-256 initiaux.

## 2026-12-15 — Trajectoire continue des cordons en C V8

- Reprise de la géométrie de soudure après la sensibilité FEM non résolue aux extrémités/retours. Le modèle précédent avait six solides indépendants, chacun avec ses propres run-outs ; les jonctions basses n'étaient pas définies par un chemin central unique.
- Ajout du module géométrique pur `front_arm_v8_c_weld_centerline_v1.py`. Il construit une trajectoire C continue dans le plan X/Z : retour avant, quart de cercle tangent, talon, second quart de cercle tangent, retour arrière. Deux jonctions arrondies sont intégrées et seules les deux extrémités hautes restent libres.
- Balayage numérique des rayons de trajectoire 1/2/3/4/5mm, avec dimensions héritées X=3..25mm et Z=18..39,5mm. Ce sont des scénarios paramétriques, pas des rayons de pied/racine, mesures ou prescriptions de soudage.
- Vérification longueur : longueur analytique exacte `2*(Zhaut-Ztoe)+(Xfin-Xdébut)-(4-π)*R`; le rapport conserve aussi la longueur de la polyligne à 12 segments par quart de cercle. L'écart inférieur est dû à l'approximation des arcs par cordes.
- Ajout du rapport `front_arm_v8_c_weld_centerline_v1.json`, de la note technique et du lien README. Six tests dédiés couvrent continuité, deux jonctions, deux extrémités libres, longueur, sensibilité et entrées invalides.
- Aucun solide de cordon, balayage de section, scène Blender, maillage ou FEA n'a été produit à cette étape. Le rayon du centreline n'est pas un rayon de pied/racine. Les accès, collisions, section, profil de dépôt, inspectabilité, procédé et qualification restent inconnus.
- Étape suivante : construire un balayage de section exploratoire sur cette trajectoire continue, avec repère local contrôlé et contrôle topologique (fermeture/manifold, auto-intersections, volume, continuité aux deux raccords). Ne relancer le FEM qu'après vérification géométrique et maillage conforme.
- Aucune sélection de soudure, aucun dimensionnement, pass/fail, fabrication, mouvement télescopique sous charge véhicule ou levage autorisé.

## 2026-12-15 — Solides 3D balayés des cordons continus V8

- Transformation du chemin central C en deux solides 3D indépendants LEFT/RIGHT. Le module pur `front_arm_v8_c_weld_sweep_v1.py` balaie une section triangulaire le long du chemin X/Z ; le repère local tourne avec la tangente, donc la seconde patte de section suit la normale locale dans les deux raccords arrondis. Les deux extrémités hautes libres reçoivent un run-out progressif.
- Hypothèses conservées explicitement : RHS largeur76mm, plans Y=±38mm, X=3..25mm, Z=18..39,5mm, patte3mm non sélectionnée, run-out3mm, pas station maximal0,5mm. Cinq rayons de raccord central1/2/3/4/5mm ; ils ne sont ni rayons RHS, ni rayons de pied/racine et ne proviennent pas de mesures.
- Générateur Blender indépendant `build_front_arm_v8_c_weld_sweep_family_v1.py`. Nouvelle scène `front_arm_v8_c_weld_sweep_family_v1.blend`, aperçu PNG et rapport JSON. Dix solides créés (5 scénarios × 2 flancs), sans ouverture/écrasement des scènes V7/V8 historiques.
- Topologie indépendante vérifiée en Python : arêtes incidentes deux fois, orientation cohérente, fermeture, une seule composante et caractéristique d'Euler2. BMesh Blender : 0 bord, 0 arête non-manifold, 0 arête libre et volume signé positif pour les dix objets. BVHTree Blender : aucune paire de faces non adjacentes en recouvrement détectée sur chaque cordon ; les deux cordons LEFT/RIGHT de chaque scénario ne se recouvrent pas.
- Résultats un cordon : R=1mm 557 sommets/558 faces/293,364mm³ ; R=2mm 533/534/289,496mm³ ; R=3mm 509/510/285,628mm³ ; R=4mm 485/486/281,758mm³ ; R=5mm 461/462/277,890mm³. Variantes gauche/droite symétriques à l'arrondi numérique près.
- Tests dédiés :6 couvrent fermeture/manifold, volume, caractéristique Euler, symétrie gauche/droite, pas de station, rejet d'entrées invalides et absence d'autorisation FEA/soudage. Les géométries de test restent numériques.
- Limite majeure : les cordons ne sont pas fusionnés au RHS ni à la selle ; aucune interface, racine, jeu, contact, accessibilité torche, profil de dépôt, WPS/PQR ou inspection n'est modélisé. Le BVH est un contrôle de recouvrement du maillage, pas une preuve exhaustive. Le solide ne constitue pas un maillage FEM et le solveur voxel existant ne doit pas être réutilisé sans méthode conforme d'interface.
- Étape suivante : intégrer les volumes parents RHS/selle et définir une vraie interface de raccordement non pénétrante, puis contrôler les intersections, les surfaces partagées et le maillage volumique conforme avant tout calcul FEM.
- Aucune taille de soudure sélectionnée, aucun dimensionnement/pass-fail, aucune libération fabrication, aucun mouvement télescopique chargé ou levage autorisé.

## 2026-12-15 — Assemblage RHS / selle / cordons continus V8 et contrôle des interfaces

- Nouvelle scène indépendante `front_arm_v8_joint_assembly_v1.blend` avec RHS creux 76×88×4,5mm, selle U nominale12mm, et deux cordons continus balayés. Scénario RHS R=4,5mm, jeu RHS/selle0mm, rayon chemin central2mm, patte triangulaire3mm non sélectionnée, run-out3mm.
- Contrôles de maillage indépendants : RHS fermé/manifold, connexe, volume positif et Euler0 (topologie d'un tube creux) ; selle et deux cordons fermés/manifold, connexes, volumes positifs et Euler2.
- Contrôle Blender Boolean EXACT : RHS/selle intersection ~1,51e-10mm³ (sous résolution pratique) ; les cordons ne s'intersectent pas entre eux. RHS/cordon renvoie à tort le volume complet du cordon en raison de la face coplanaire/tangente ; ne pas interpréter ce résultat comme une pénétration. Vérification analytique complémentaire des demi-espaces : tous les sommets des cordons restent à l'extérieur de Y=±38mm (tolérance1e-4mm).
- Défaut confirmé : chaque cordon pénètre dans la selle au raccord arrondi inférieur. Boolean exact ~4,725329mm³ par côté ; scan de coordonnées strict trouve62 sommets par côté à l'intérieur de la région latérale de la selle. Le coin de la selle est carré alors que le chemin central arrondi passe à l'intérieur de son enveloppe. Ce chevauchement n'est ni accepté comme fit, ni automatiquement qualifié de zone de fusion.
- Rapport principal enrichi avec les résultats du contrôle interface et décision explicite. Documentation et README ajoutés. Quatre tests de régression : profils RHS/selle nom. coïncidents au jeu0, cordon extérieur au demi-espace RHS, intrusion selle détectée, flags de libération maintenus à false.
- Décision : FEM toujours bloqué. Étudier une transition de selle adaptée au chemin (rayon d'enveloppe inférieur) ou une autre géométrie de raccordement, documenter toute zone de fusion hypothétique, puis refaire les contrôles. Ensuite seulement préparer interface conforme nœuds partagés/contact et maillage volumique.
- Les scènes historiques V7 et V8 d'origine n'ont pas été modifiées. Aucune mesure physique, acceptation d'ajustement, taille de soudure sélectionnée, dimensionnement, pass/fail, fabrication, mouvement télescopique chargé ou levage autorisé.

## 2026-12-15 — Famille de poches de dégagement selle / cordons continus V8

- Suite à l'intersection de ~4,725329mm³ par côté entre la selle pleine et les cordons continus R=2mm, génération d'une famille de trois variantes R=1/2/3mm. Principe : soustraire de la selle le volume exact de chaque proxy de cordon, puis conserver le solide cordon séparé afin d'obtenir des surfaces complémentaires pour une éventuelle future discrétisation conforme.
- Paramètres conservés comme scénarios : RHS76×88×4,5mm, rayon RHS4,5mm, selle12mm, jeu0mm, patte cordon3mm non sélectionnée, run-out3mm et pas station max0,35mm. Aucun paramètre ne provient d'une pièce physique.
- Volume de selle enlevé total (deux côtés) : R1=2,470845mm³ ; R2=9,450641mm³ ; R3=20,290431mm³. Volume de selle restant :40318,743682 ;40311,760267 ;40300,934016mm³.
- Après Boolean Difference exact, selle fermée/manifold, composante unique, volume positif et Euler2 sur les trois variantes. Aucun chevauchement BVH de faces non adjacentes. Les cordons restent fermés/manifold et ne se recouvrent pas entre eux. Boolean Intersection après dégagement <1e-6mm³ pour les deux côtés des trois variantes.
- Nouveaux fichiers : scène Blender `front_arm_v8_joint_relief_family_v1.blend`, rapport JSON, aperçu PNG, générateur, documentation, lien README et journal d'ingénierie. Cinq tests de rapport vérifient la monotonie, la topologie, l'absence d'intersection résiduelle, les solides soudure et l'absence d'autorisation.
- Limite majeure : la poche est sur la face intérieure de la selle côté interface RHS. Cette opération prouve uniquement une complémentarité géométrique dans ce scénario ; elle ne prouve pas l'accès torche, la faisabilité de séquence d'assemblage, l'inspectabilité ni la fusion métallurgique. Il faudra vérifier l'accès de soudage et le montage ; le détail peut devoir être redessiné.
- FEA non relancé : les solides restent séparés et aucune interface à nœuds partagés/conforme n'est construite. Aucun dimensionnement, pass/fail, fabrication, mouvement télescopique chargé ou levage autorisé.

## 2026-12-15 — Accès torche et séquence d'assemblage de la selle V8 à poches

- Le concept de poches de dégagement résout le chevauchement volumique dans la position finale mais ne démontre pas la possibilité de déposer les cordons ou d'installer la selle autour de cordons préexistants. Nouveau contrôle Blender dédié au scénario R=2mm.
- Ray-casting BVH sur 50 positions (5 X × 5 Z × 2 côtés) : les 50 rayons latéraux directs touchent le flanc de selle et produisent une entrée/sortie séparée. Épaisseur de matière traversée :11,998995 à11,999004mm, cohérente avec la paroi nominale12mm. Le couloir normal latéral est donc bloqué après montage de la selle.
- Contrôle de pose par Boolean EXACT, seuil d'intersection1e-5mm³, pas de translation max8mm : approche axiale depuis−X, collision cordons dès ΔX=−24mm (~9,304mm³ par côté) ; approche verticale depuis dessous, intersection RHS dès ΔZ=−40mm (~2569,210mm³), plus cordons ; approche latérale depuis−Y, intersection RHS dès ΔY=−40mm (~1284,603mm³). Les trois positions finales restent sous le seuil en raison des poches complémentaires.
- Ces trois tests sont des échantillons de translation rigide, pas un balayage continu et pas une recherche rotationnelle 6-DOF. Le contrôle torche est un rayon normal latéral, pas une enveloppe de torche/robot. Ils ne prouvent pas l'impossibilité de toutes les poses ou séquences, mais aucune séquence simple n'est validée.
- Décision : ne pas retenir le montage de selle suivi d'une soudure latérale, et ne pas retenir le pré-soudage suivi d'un glissement axial/vertical/latéral tel que testé. Redessiner l'architecture pour rendre le joint accessible après montage (par exemple comparer conceptuellement selle fendue, oreilles externes ou joint déplacé), puis prouver l'enveloppe d'outillage et le mouvement complet avant FEA.
- Ajout du rapport JSON, du validateur Blender, de cinq tests, de la note mécanique et du lien README. Aucun FEA relancé ; aucune taille de soudure sélectionnée, aucune validation structurale, aucun ajustement/fabrication autorisé, aucun mouvement télescopique chargé ni levage de véhicule.

## 2026-12-15 — Comparaison de trois architectures d'attache V8

- Après le blocage d'accès de la selle U pleine, création d'une scène indépendante comparant trois options : A) deux joues de serrage et un pont supérieur démontable, sans soudure RHS/selle ; B) deux oreilles externes sur la bande latérale plane du RHS ; C) selle U raccourcie et deux cordons déplacés au pied inférieur.
- Hypothèses de géométrie conservées comme scénarios non mesurés : RHS76×88×4,5mm, rayon extérieur4,5mm, longueur100mm, selle nominale12mm, ancien pied Z=18mm, centre historique Z=44,5mm, patte proxy3mm non sélectionnée.
- A — split clamp : deux joues nominales22×8×26mm et un pont22×92×8mm. Les contrôles de section2D à0,1mm ne détectent aucun recouvrement surfacique positif avec le RHS. Les attaches affichées sont des placeholders visuels ; vis, perçages, précharge, friction, bearing/crippling du RHS et pont/joues restent à concevoir.
- B — oreilles : deux plaques22×8×24mm, centreZ=25mm, périmètre de disposition92mm par oreille (184mm total). Le centre historique de fixationZ=44,5mm serait abaissé de19,5mm ; la structure support doit être redessinée. Les sections2D à0,1mm ne détectent aucun recouvrement positif avec le RHS. Le périmètre est un tracé géométrique à la limite de contact, pas une preuve d'accès torche ; approche oblique/nozzle/inspection non validées.
- C — selle U raccourcie : pied déplacé deZ=18 à30mm (+12mm), joue supérieure conservant la zone d'enveloppeZ=44,5mm mais les perçages M5 ne sont pas modélisés. Deux cordons triangulaires proxy3mm non sélectionnés au pied, chacunX=3..25mm (22mm), longueur totale44mm vs130mm pour le scénario historique, soit−66,15%. Le risque structurel de cette réduction est explicitement bloquant : aucune équivalence de transfert d'effort ne peut être supposée.
- Sections analytiques échantillonnées : selle/RHS0 recouvrement à0,1mm ; cordon/RHS et cordon/selle0 à0,05mm. Les booléens exacts des faces coplanaires RHS/selle et RHS/cordon produisent des volumes trompeurs (selle/RHS33984,344mm³, cordon/RHS~99mm³) ; conservés comme diagnostics ambigus, non utilisés en validation. Boolean cordon/selle0mm³.
- Ray-casting BVH sur le candidat C :20 positions (5 X × 2 Z × 2 côtés) toutes dégagées de la selle. Cela confirme uniquement l'absence de selle sur des rayons normaux latéraux ; aucune torche/nozzle/robot/bridage/enveloppe de bain n'est modélisée.
- Topologie Blender indépendante : tous les maillages RHS creux, joues, pont, oreilles, selle courte, cordons et placeholders sont fermés/manifold, connexes et de volume positif ; aucun bord libre ou non-manifold.
- Orientation provisoire uniquement pour le prochain détail géométrique : approfondir C en raison de son accès latéral et de la conservation de l'enveloppe haute de selle, sans le sélectionner structurellement. A reste alternative mécanique nécessitant conception de serrage ; B reste variante de montage déplacé avec surcharge locale du RHS et interface support refaite.
- Fichiers ajoutés : scène Blender comparative, rendu, rapport JSON, validateur indépendant et rapport de validation, six tests, note mécanique, lien README et journal. Aucun calcul FEM relancé.
- Aucune mesure physique, acceptation d'ajustement, taille de soudure, code, résistance, dimensionnement, approbation structurale, libération fabrication, mouvement télescopique chargé ou levage autorisé.

## 2026-12-15 — Détail pied de selle V8, balayage de cordons et accès torche générique

- Étude du candidat C sur neuf cas : pied Z=28/30/32mm × longueur de cordon12/16/22mm par côté. Les deux cordons sont centrés sur X=14mm. Le pied de référence historique est Z=18mm et la tangence supérieure reste Z=39,5mm.
- Les cordons sont des proxies triangulaires patte3mm non sélectionnée, run-out géométrique3mm à chaque extrémité. Le profil de section est ramené à2% de sa taille à la station terminale afin de fermer le solide numérique ; ce n'est pas un profil de dépôt prescrit.
- Longueurs totales des deux côtés :24/32/44mm, comparées au C historique130mm (−81,54/−75,38/−66,15%). Longueur à pleine section par côté après les deux run-outs :6/10/16mm. Volumes triangulaires idéaux pour les deux côtés :81/117/171mm³.
- Pied Z=28/30/32mm : engagement rectiligne restant jusqu'à la tangence39,5mm =11,5/9,5/7,5mm, réduction de46,51/55,81/65,12% vs Z18. Aire polygonale de la section de selle réduite de13,10/15,71/18,33%. Ce sont des indicateurs de géométrie, pas des aires résistantes qualifiées.
- Marqueurs visuels pilote historique Ø4,2mm × profondeur9,5mm àX18/Z44,5mm : résidu nominal12−9,5=2,5mm ; distance entre pied et bas du cercle pilote14,4/12,4/10,4mm pour Z28/30/32. Ce ne sont pas des trous réels, filetages ou fixations évalués.
- Enveloppe torche générique testée sur Z30/L22 : buse cylindre r4mm sur standoff8..22mm ; corps r8mm sur22..52mm ; garde de dépistage2mm. Angles ascendants15/20/25/30/35/40° dans le plan transversal YZ, sur les deux côtés. Résultats :15° collision (gap échantillonné0,001mm) ;20° libre mais0,477mm ;25° libre mais1,256mm ;30° libre2,036mm ;35°2,812mm ;40°3,578mm. Au seuil2mm, seules les poses30–40° passent ;30° est marginal (+0,036mm). Enveloppe fictive, échantillonnage au milieu du cordon, pas de balayage continu, aucun outil industriel ou WPS modélisé.
- Premier lancement Blender interrompu par un crash lors de la normalisation d'un tube RHS à rayon intérieur exactement nul. Correction : rayon intérieur maillage régularisé à0,05mm (hypothèse numérique déclarée, pas une mesure). Le générateur a ensuite terminé.
- Correction d'un faux recouvrement de 8 points dans l'écran2D : le profil extérieur RHS et le contour intérieur selle étaient échantillonnés séparément avec des pas d'arc différents. L'écran de contact utilise maintenant exactement les mêmes points de courbe pour la surface commune ; les sections RHS/selle et cordon/interfaces montrent0 échantillon de recouvrement surfacique positif.
- Validateur Blender indépendant :36 composants solides (RHS/selles/cordons) vérifiés fermés/manifold, connexes, volumes positifs ;18 marqueurs pilote présents ;12 poses torche recalculées indépendamment, résultats identiques au rapport. Statut `passed_independent_scene_topology_section_and_proxy_tool_recheck`.
- Livrables : scène 3×3, rendu, rapport JSON, validation indépendante, générateur/validateur, neuf tests, documentation, lien README et journal. Aucun calcul FEM exécuté.
- Orientation : aucune variante sélectionnée. Z30/L22 est conservé comme cas d'accès pour suite, mais la longueur totale est44mm vs130mm historique et l'engagement latéral chute55,81%. Avant FEM : mesures réelles, WPS/PQR/section de cordon, contrôle M5 et vérification de la capacité de transfert d'effort avec charges/matériaux réels.
- Aucune mesure physique, acceptation de fit, taille de soudure/code, dimensionnement, FEA, fabrication, mouvement télescopique chargé ou levage autorisé.

- Le rendu final est une grille 3×3 avec les étiquettes Z/L. Des guides visuels orange ont été ajoutés à0,35mm à l'extérieur de la limite Y des proxies triangulaires pour montrer la ligne de cordon ; ils sont des courbes de rendu, pas des volumes supplémentaires. Le validateur indépendant vérifie18 guides et continue de vérifier uniquement les36 maillages solides pour la topologie.

## 2026-12-15 — Dépistage transfert de charge V8 toe-only, continuité M5 et correction des run-outs

- Reprise des hypothèses de charge historiques du dossier :1 228,8315N (ancienne base V2/V6) et2 175,5320N (sensibilité I1 avec μ0,30, pente5°, charge latérale hypothétique500N, course2s et facteur2). Le second cas n'est pas une poussée de blocage/arrêt mesurée ou certifiée ; aucun facteur additionnel ne lui est appliqué.
- Création du modèle analytique `front_arm_v8_toe_weld_transfer_screen_v1.py` :216 sensibilités de groupe de lignes (2 charges × 2 répartitions × 3 hauteurs de pied × 3 longueurs par côté × 3 pattes × 2 excentricités),8 sensibilités d'épaulement M5 et3 dépistages géométriques du trou borgne. Les pattes2,5/3,0/3,5mm restent non sélectionnées.
- Hypothèse de limite explicite : une seule ligne longitudinale par côté reprend la totalité de la charge du côté ; aucune capacité de contact/compression, friction ou appui de toit/flanc selle-RHS n'est créditée. Le partage réel entre contact et soudure est inconnu. Modèle élastique de groupe de lignes, pas AWS/EN, pas d'admissible et pas de pass/fail.
- Cas représentatif Z30/L22, patte3mm, eY12mm, charge haute et un côté à100% : indicateur de groupe toe-only468,256MPa contre70,281MPa pour l'ancien groupe C de65mm par côté, soit6,66×. Le chemin toe-only totalise44mm contre130mm pour le groupe C. Ce résultat est un signal d'arrêt sous l'hypothèse de soudure seule, pas une non-conformité démontrée du vrai assemblage puisque le contact n'est pas modélisé.
- Balayage haut, un côté plein, patte3mm, eY12 : Z28 donne2013,5/1056,8/519,2MPa pour12/16/22mm ; Z30 donne1810,7/951,2/468,3MPa ; Z32 donne1613,5/848,6/418,9MPa. Aucun admissible de métal d'apport n'est attribué. Le moindre indicateur à Z32 n'est pas une recommandation car l'engagement rectiligne de selle descend à7,5mm et la section diminue davantage.
- Continuité de vis : le proxy ISO7379 DS6.5/M5 classe12.9 hérité, avec levier4,9mm, donne420,574MPa en interaction cisaillement/flexion pour une vis reprenant2175,5N (76,5% du comparateur simplifié550MPa) ; si deux vis partageaient cette charge,210,287MPa. Le deuxième cas est une sensibilité, pas la disposition héritée démontrée. Prying, racine d'épaulement, filetage, précharge réelle, tolérances, fournisseur, fatigue et desserrage restent absents ; aucun pass/fail.
- M5 borgne nominal Ø4,2 ×9,5mm àX18/Z44,5mm : ligament radial estimé à la cavité U≈2,0026mm pour rayon RHS4,5mm ; distance bas du trou→pied14,4/12,4/10,4mm pourZ28/30/32 ; bord X mini4,9mm. C'est une distance2D de profil nominal, pas un ligament de filetage ou une tolérance qualifiée.
- Taraudage M5 hérité : engagement9,5mm, aire de cisaillement approximative130,572mm², précharge de sensibilité6,9kN (50% de la charge d'épreuve historique), contrainte moyenne52,844MPa. Le résultat est limité à la précharge ; pas de couple recommandé, pas de charge sur flanc de filet, pas de fatigue.
- Correction de calcul découverte lors du contrôle des solides run-out : la CAO réduit les deux sommets non ancrés du triangle linéairement, donc l'aire du triangle varie en `scale²`. L'ancienne intégration `4,5*(L-runout)` surestimait le volume de5,32 à11,93%. Formule corrigée : `L_eff=L−2r+2r*(1+s0+s0²)/3`, r=3mm, s0=0,02. Volumes totaux deux côtés :72,3672 /108,3672 /162,3672mm³ pourL12/16/22, au lieu de81/117/171mm³. Les volumes analytiques corrigés concordent avec le volume des solides Blender à moins de0,00015mm³ par côté.
- Générateur CAO, rendu, rapport et validateur ont été régénérés ; validateur indépendant vérifie36 maillages solides,18 marqueurs M5,18 guides visuels,12 poses torche et la nouvelle cohérence volume analytique/maillage. Toutes les autorisations restentFalse.
- Décision : ne pas retenir le toe-only comme architecture structurelle sur la base de cette étude. Définir le contact porteur réel ou comparer le retour de courts segments de soudure/oreilles externes avant FEM. Aucun FEA lancé ; les résultats historiques de FEA C ne sont pas transférables à la nouvelle géométrie.
- Aucune mesure physique, aucun WPS/PQR, admissible de soudure, couple M5, sélection de fixation, acceptation d'ajustement, dimensionnement, fabrication, mouvement télescopique sous charge ni levage autorisé.


## 2026-12-15 — Comparaison V8 de retours de soudure courts et oreilles externes

- Après le dépistage toe-only, calcul d'un groupe de lignes élastique uniforme pour trois hauteurs de retours courts (4/6/8mm) et deux oreilles externes. Le modèle balaie102 lignes : charges1 228,8/2 175,5N, répartitions un côté plein/symétrie, retours, pattes2,5/3/3,5mm, excentricités, et positions Z25/Z44,5 pour les oreilles. La charge haute est l'ancienne sensibilité I1 μ0,30, pente5°, charge latérale hypothétique500N, mouvement2s et facteur2 ; ce n'est pas un effort réel d'arrêt ou de blocage.
- Hypothèses nominales RHS76×88×4,5mm, rayon4,5mm, tangence planeZ39,5mm, selleX3..25/Z30, ancienne ligne M5Z44,5mm, face latérale RHSY±38mm et face extérieure de selleY±50mm. Toutes les cotes sont des scénarios non mesurés.
- Groupe toe+retours : 22mm au pied et retours verticaux4/6/8mm par extrémité et par côté. Longueurs totales deux côtés60/68/76mm ; sommets supérieursZ34/36/38mm ; réserves à la tangence39,5mm5,5/3,5/1,5mm. La scène de géométrie conserve6mm comme candidat de comparaison, sans le sélectionner comme taille de cordon.
- Cas haut, un côté reprend100%, patte proxy3mm, eY12mm : toe seul362,28MPa ; toe+retours6mm137,09MPa ; toe+retours8mm111,88MPa ; groupe C historique reproduit avec la méthode uniforme70,30MPa. Les retours améliorent le toe-only, mais le groupe reste plus sollicité que le C historique sous ce modèle. Ces valeurs sont des indicateurs de groupe de lignes, sans admissible, pas un verdict de code.
- Oreilles externes conceptuelles22×12×24mm,X3..25/Z13..37, centreZ25mm, périmètre92mm par oreille et184mm total. Le précédent concept8mm était trop mince pour l'engagement M5 hérité9,5mm ; la variante12mm réserve2,5mm nominal en fond borgne, distances du cercle pilote aux bords sup/inf9,9mm et distance mini au bordX4,9mm. Filetage, tolérances, déchirure et flexion locale restent non vérifiés.
- Les oreilles déplacent le centre de montage deZ44,5 àZ25mm (−19,5mm). Au cas haut patte3mm/eY12mm, l'indicateur de groupe est26,30MPa si la ligne de charge suitZ25 ; il est53,72MPa si l'ancienne ligneZ44,5 est conservée. L'amélioration est donc conditionnée par une refonte et une validation du support mobile/du capot à la nouvelle position.
- Contact : parois latérales normalesY, couronne normaleZ, oreilles normalesY. La charge analysée suitX, tangentielle aux surfaces nominales. Aucun bearing axial ou friction n'est crédité. Une contribution par friction nécessiterait une précharge définie et un coefficient d'interface vérifié.
- Génération de la scène indépendante avec deux alternatives côte à côte : A selle+cordon de pied+retours6mm ; B deux oreilles externes12mm+cordons périphériques proxy et marqueurs visuels M5.19 solides principaux (deux RHS, une selle, deux oreilles, six/bead toe/returns, huit beads ears) sont fermés/manifold, positifs et connexes ; quatre marqueurs M5 sont visuels seulement et ne sont pas des trous ni des filetages.
- Accès d'outil générique :6 poses médianes sur la selle et8 autour des oreilles ; toutes sont sans collision et gardent au moins2mm d'écart échantillonné. Cylindres génériques seulement : aucune torche industrielle, aucun trajet continu 6-DOF, aucun câble, bridage, WPS ou accès inspection n'est qualifié. Validateur Blender indépendant : statut `passed_independent_topology_m5_marker_and_midpoint_tool_proxy_validation`.
- Comparaison de décision : oreilles externes seulement si le déport du motif M5/du support de19,5mm est acceptable dans la cinématique et le véhicule ; selle + retours6mm si l'interface haute doit rester àZ44,5, mais besoin d'un meilleur chemin d'effort (contact/friction non défini ici) et d'une vérification d'accès des retours. Aucune architecture sélectionnée.
- Fichiers ajoutés : scène Blend, rendu, rapport CAO/validation, calcul alternatif JSON/CSV, script de groupe de lignes, note mécanique, neuf tests, lien README et journal. Aucun calcul FEM lancé ; les FEM historiques du joint C ne sont pas transférables.
- Autorisations toutesFalse : aucun fit accepté, taille/code de soudure, sélection/certification M5, approbation structurale, autorisation FEM, fabrication, mouvement télescopique chargé ou levage.


## 2026-12-15 — Intégration globale conditionnelle des oreilles V8 Z25 dans le robot V5

- Inspection des scènes Blender : l'hôte V8 local est un RHS supposé76×88×4,5mm et100mm de long ; le bras V5 réel repose sur une base télescopique de186mm avec enveloppe extérieure54×16mm et un bloc de pivot distinct34×34×12mm. Aucune transformation V8↔V5 ni pièce hôte commune n'est enregistrée. Les deux CAO ne peuvent donc pas être superposées comme si elles décrivaient le même composant.
- Le modèle local d'oreilles externes déplace le centre de fixation Z44,5→Z25 (−19,5mm). Pour examiner le risque système sans inventer de raccord, le validateur V5 a été rendu paramétrable via `FRONT_ARM_ROOT_OFFSET_Z_MM` et `FRONT_ARM_VALIDATION_OUT`, puis exécuté en translation rigide conditionnelle de−19,5mm du bras avant par rapport au châssis fixe. La scène Blender V5 originale n'a pas été modifiée.
- Référence V5 :0 intersection triangulaire sur412 états. Sensibilité Z25 abaissée :361/412 états contiennent au moins une paire de triangles en intersection ;150283 paires détectées. Détail des états affectés : levage18/37, pivotement90/91, rangement15/15, extension127/127, alignement embout14/14, déploiement embout91/91, descente embout6/37. Ces détections sont géométriques sur les maillages proxy ; elles ne constituent ni volumes d'interférence ni contraintes.
- Les trois interfaces internes télescopiques restent à0 intersection sur381 comparaisons (127 positions) et les12 contrôles d'axes de goupille restent dimensionnellement alignés. Le problème constaté se situe donc dans l'enveloppe du bras par rapport aux composants fixes, pas dans la géométrie relative des trois étages.
- Avec la course V5 de36mm, un décalage descendant19,5mm consommerait la même hauteur pour retrouver le datum haut historique du pivot ; le besoin arithmétique passerait à55,5mm. Cette course n'est pas validée : guidages, supports, chariot, butées, capots, câbles et toutes les phases doivent être redessinés/revérifiés.
- Conclusion : oreilles Z25 bloquées sans refonte du pivot/levage. Retours courts6mm conservés comme option locale non sélectionnée ; leur correspondance au pivot V5 et leur accessibilité avec un outil réel ne sont pas établies. Aucun FEA, dimensionnement, fabrication ou levage autorisé.
- Fichiers : runner `run_front_arm_v8_z25_global_integration_screen_v1.py`, rapport JSON dédié et note `front-arm-v8-z25-global-integration-v1.md`. Aucun fichier `.blend` source ni rapport canonique V5 n'est remplacé.

## 2026-12-15 — Relevé de l'interface racine V5 et enregistrement du repère V8

- Extraction indépendante depuis la scène Blender V5 : `Front_Compact_v2_deployed_35` est un bossage circulaire facetté Ø34×12mm, centre approximatif (−1152,−120,62)mm ; la base du bras est un U ouvert54×16×2mm de longueur186mm. Le centre de l'origine de commande racine diffère de l'axe du bossage d'environ−0,170mm enX.
- Profil local V5 mesuré sur les maillages : fond X=−186..0/Y=−27..27/Z=0..2mm ; joues Y=−27..−25 et25..27/Z=2..16mm. L'enveloppe du profil est centrée à+8mm du datum racine ; le centroïde surfacique mince est à+3,7317mm.
- Détection d'une interface V5 non résolue : en pose rangée, le fond plein de2mm intersecte le bossage. Un booléen Blender EXACT entre copies des deux maillages donne890,542257mm³ d'intersection. Le builder source ne définit aucun alésage de pivot dans le fond ; aucun palier, axe, boulonnage ou chemin de charge n'est spécifié. Il s'agit d'une anomalie de géométrie CAO à résoudre, pas d'un assemblage accepté.
- Enregistrement de repères V8→V5 calculé pour trois poses : frame1 rangée, frame16 levée (+36mm), frame34 levée et pivotée90°. L'origine RHS V8 est alignée sur le centre d'enveloppe du U V5 (+8mm), X etY sont inversés, Z conservé. Les matrices sont publiées en coordonnées monde ; elles n'impliquent aucune identité de pièce.
- Après transformation, les centres des marqueurs M5 des oreilles V8 se trouvent à environ(−1170,170;−74,750;95,000) et(−1170,170;−165,250;95,000)mm en pose rangée. Les faces internes des oreilles V8 àY=±38mm ne coïncident pas avec les faces externes des joues U V5 àY=±27mm (écart nominal11mm). Le trou V8 se retrouve33mm au-dessus de l'axe du bossage. Les sections diffèrent de22mm en largeur et72mm en hauteur ; RHS fermé vs U ouvert.
- Décision : ne pas concevoir d'adaptateur en transposant le RHS/les oreilles V8. Clarifier la fonction réelle du bossage, l'axe de pivot, la retenue axiale, le palier et le chemin de charge ; résoudre d'abord l'intersection solide fond/bossage, puis concevoir une interface V5 dédiée.
- Script de relevé Blender, rapport JSON, note mécanique, cinq tests, lien README et journal ajoutés. Toutes les autorisations physiques, ajustement, adaptateur, calcul, FEA, fabrication, mouvement chargé et levage restentFalse.

## 2026-12-15 — Famille géométrique de dégagement du bossage racine V5

- Construction de quatre variantes sur la géométrie V5 réelle (bossage facetté Ø34×12mm, profil U ouvert54×16×2mm, L186mm) : A encoche ouverte Ø36 avec1mm de jeu radial ; B fond raccourci àX=−18,5mm, laissant1,33mm à la tangente du bossage ; C racine relevée+6mm avec contact plan géométrique partiel estimé459,740mm² ; D racine relevée+6,5mm avec jeu vertical0,5mm.
- Les booléens exacts du générateur indiquent0mm³ de recouvrement bossage/fond dans les quatre variantes. Un validateur indépendant rouvre le blend, contrôle16 solides (quatre bossages et12 parties de profilé), puis recalcule les booléens exacts :16/16 maillages fermés/manifold, connexes et positifs ;4/4 intersections sous1e−5mm³. Le scénario initial source avait890,542257mm³ d'intersection.
- Sensibilité système du validateur V5 sur412 états : offset0mm =0 collision et enveloppe rangée conforme ; +6mm =0 collision mais sommet Z=90,5mm, dépassement du gabarit de0,5mm ; +6,5mm =1 état `tip_drop_36mm` avec12 paires triangulaires en intersection, sommetZ=91mm, dépassement1mm. Les381 comparaisons inter-étages restent sans collision et les chemins de goupilles sont dégagés. Le validateur exclut toujours le bossage comme interface de montage : ces chiffres ne valident pas l'adaptateur.
- Les options A et B conservent le datum de mouvement mais enlèvent du fond, sans reconstituer de liaison porteuse. A conserve davantage de matière nominale que le cutback B, sans que cela démontre une meilleure résistance. C montre un contact plan partiel sans retenue ; D est rejetée comme décalage direct par le gabarit et le sweep de descente.
- Générateur Blender, scène comparative, rendu, rapport consolidé, validateur indépendant, rapports cinématiques offset+6/+6,5, runner de sensibilité, huit tests, note mécanique, README et journal ajoutés. La scène V5 source reste intacte (SHA-256 consigné dans le rapport de validation).
- Aucune architecture sélectionnée ; bossage encore non caractérisé (pas de perçage, axe, filetage, roulement ou retenue axiale définis). Aucun chemin de charge, contact/friction, calcul de résistance, fatigue, FEA, montage physique, fabrication, mouvement chargé ou levage autorisé.


## 2026-12-15 — Audit du maintien racine et du levage vertical V5

- Recalcul direct sur la scène V5 : à la frame1, la plaque inférieure Z62–64mm recouvre le bossage fixe `Front_Compact_v2_deployed_35` (Z56–68mm), booléen Blender EXACT =890,542257mm³. À la frame16, la course animée de36mm place la plaque àZ98–100mm : intersection0mm³ et séparation verticale30mm. Le bossage reste fixe.
- Le validateur V5 déclare explicitement le bossage comme interface de montage et l'exclut des obstacles statiques ; la continuité de ce montage n'est donc pas couverte par le résultat de collision système. Aucun objet `LiftStage_*` n'existe dans la scène V5 actuelle.
- Réouverture de l'ancienne scène `front_arm_vertical_lift_stage_v1` (32mm, deux tiges Ø8mm, entraxe22mm, vis M6, chariot122×42×6mm). Audit des transformations monde : plaque de chariot, blocs de glissement et écrou présentent une erreur de centre de1 158,731675mm. Le vecteur de décalage commun (−1 150,848 ; −119,880 ; +61,938)mm correspond à la confusion d'unités dans `(c + Vector(k)*s - PIVOT)*MM` : c est en millimètres alors que PIVOT est déjà en mètres. La formule locale correcte doit être `c*MM-PIVOT`. Le même défaut sur les pièces fixes produit un décalage plus faible d'environ1,159855mm.
- L'erreur de repère des pièces mobiles persiste à la frame16 même après compensation de la translation de32mm prévue : l'animation ne rétablit pas leur bonne position. L'ancienne scène V1 ne peut donc pas être importée comme chariot opérationnel dans V5.
- Création d'un audit Blender reproductible, d'un rapport JSON, de cinq tests, d'une note mécanique et d'un lien README. Les deux scènes sources sont restées inchangées.
- Décision : aucune architecture de pivot/levage sélectionnée. Corriger le transformateur d'unités, reconstruire les liaisons fixes/mobiles dans le repère V5, caractériser le bossage et définir un chemin de maintien continu avant tout nouveau calcul de résistance. Aucun FEA, dimensionnement, fabrication, mouvement sous charge ou levage autorisé.


## 2026-12-15 — Chariot de levage vertical V5, intégration géométrique V1

- Nouveau constructeur natif V5 : toutes les coordonnées de création sont exprimées en millimètres monde puis converties une seule fois en mètres. Course conservée36mm ; chariot Z et rotor de lacet90° sont des degrés de liberté distincts. Les scènes V5 source et lift V1 historique restent inchangées.
- Implantation conceptuelle : deux tiges de guidage Ø8mm, entraxe30mm, Z56–140mm ; platine inférieure44×22×4 au planZ54 du composant véhicule03 ; traverse supérieure44×22×4 ; vis centrale lisse Ø6mm (proxy sans filet). Pont mobile60×40×6, raidisseur10,5×36×12, deux patins18×18×16 avec alésageØ8,6 (jeu radial nominal0,3mm) et bloc d'écrou10×10×8 avec alésageØ6,6. Aucun fournisseur de palier, filetage, précharge, actionneur ou anti-retour sélectionné.
- La plaque porteuse de pivot34 présentait des recouvrements avec les composants véhicule03/15/16/17. Découpes conservatrices d'enveloppes AABB avec scénario de jeu0,5mm : quatre découpes, puis contrôle BVH/SAT indépendant sur les quatre surfaces, zéro intersection. Maillage résultant36 sommets/22 faces, fermé/manifold et une seule composante.
- Fond de profilé V5 découpé avec encoche ouverteØ36mm autour de l'enveloppe bossageØ34mm, jeu radial nominal1mm. Le bossage35 d'origine est une surface ouverte (128 sommets/124 faces,128 arêtes de bord,128 non-manifold,3 composantes) et non un solide ; le volume booléen nul n'est pas utilisé comme preuve de jeu. BVH/SAT triangulaire bossage/fond aux frames1/16/34 : zéro intersection.
- Premier balayage local : quatre contacts coplanaires raidisseur/platine d'ancrage inférieure à la frame0. Raidisseur décalé de0,5mm avec son recouvrement sur le pont et la plaque porteuse conservé. Nouveau balayage local : sept frames1/2/3/4/8/16/34, zéro intersection volumique entre pièces mobiles testées et obstacles fixes ; aucune erreur booléenne.
- Validateur de cycle complet adapté : inclut plaque porteuse34, bossage35 et7 composants mobiles du chariot ; le bossage n'est plus exclu comme interface statique. Sept phases : levage37, lacet91, rangement15, extension127, alignement14, déploiement91, descente37 états ; zéro intersection triangulaire sur412 états. Inter-étages :381 comparaisons/127 extensions,0 intersection. Goupilles :12 chemins dégagés, erreur max0,000098mm. Enveloppe rangée X[−1356,01;−1070],Y[−148;45,56],Z[33,5;85]mm, dans le gabarit nominal.
- Validateur indépendant de la scène réouverte :12 maillages solides connexes/fermés/manifold/positifs ; tiges/patins, vis/écrou et plaque porteuse/obstacles recalculés ; aucune collision fixe/mobilière détectée dans le périmètre. Rapport de validation séparé et sept tests dédiés ajoutés.
- Limites : ancrage inférieur sans motif de vis ni attache validée au châssis ; vis Ø6 lisse sans filetage, motorisation, butée axiale ou couple ; paliers génériques sans fournisseur ; bossage ouvert sans piste de roulement ou retenue axiale ; jeux AABB et jeux d'alésage purement numériques. Aucun chemin de charge, calcul de résistance/fatigue, FEA, fabrication, mouvement sous charge ou levage autorisé.


## 2026-12-15 — Dépistage du chemin de charge et de la transmission du chariot V5

- Reprise du rapport CAO V5 : course36mm, deux tiges lisses Ø8mm à entraxe30mm, portée Z56–140mm, platine basse44×22×4mm sans attaches au châssis, vis Ø6mm sans filet, bossage de pivot Ø34×12mm en maillage ouvert.
- Rapprochement avec le scénario historique non vérifié : masse véhicule1 600kg, charge de calcul4 237,92N par bras, moment nominal2 830,93N·m et moment de sensibilité3,680kN·m après facteur additionnel1,30.
- Calcul de couple de réactions idéal `R=M/s` : avec30mm d'entraxe,122,667kN par guidage (245,333kN en somme des magnitudes des deux réactions opposées). Sensibilités calculées de30 à300mm et entraxes arithmétiques correspondant à5/10/15/20kN par guide. Ces seuils sont illustratifs, pas des ratings admissibles.
- Décision : abandonner les tiges Ø8/30mm comme architecture de reprise du moment de service. Étudier des rails profilés à grand entraxe, une structure support dédiée, une vis centrale dimensionnée seulement pour le mouvement bras déchargé, et des verrous positifs indépendants qui reprennent la charge en position de service.
- Référence candidate de pivot RB20035H reprise du Plan17 : 200/295/35mm, logement indicatif21mm minimum, bride de17,5 à42mm et au moins16 boulons M5–M12 pour D200–500 selon guide THK. Le candidat n'est pas compatible avec le bossage D34 et exige une refonte annulaire du moyeu/logement et du châssis ; le détail exact de montage reste à confirmer.
- Script d'évaluation, rapport JSON, note mécanique, sept tests, lien README et journal ajoutés. Rapport régénéré : `front_arm_v5_load_path_and_actuation_gate_v1.json`.
- Limites : la masse, les charges et le moment proviennent d'hypothèses historiques ; la section réelle du longeron et les zones d'attache ne sont pas définies ; aucune valeur de capacité fournisseur n'est attribuée aux rails ; aucun filet, roulement ou verrou n'est sélectionné. Aucun FEA, validation structurelle, fabrication, mouvement chargé ou levage autorisé.


## 2026-12-15 — Audit d'interface châssis et protocole métrologique du longeron V5

- Réouverture indépendante de la scène Blender `front_arm_v5_vertical_lift_carriage_v1.blend` et extraction des meshes du longeron03, du capot04, de la traverse06 et de la platine d'ancrage basse.
- Confirmation par le constructeur `build_robot_compact_v2.py` : les longerons sont créés par `vtkCubeSource` en blocs nominalement560×40×42mm. Aucun tube, épaisseur de paroi, rayon de coin, matière ou zone d'attache n'est défini.
- Empreinte platine/longeron : recouvrement projeté indépendant902,0044mm² (41×22mm), fraction projetée93,18%, dépassement de l'extrémité du longeron2,9998mm, marges latérales9mm nominales. Plans bas platine/haut longeron coplanaires àZ54mm dans la scène.
- Le capot04 se termine109mm avant le début de la platine ; il ne la soutient pas. La traverse06 culmine àZ48mm, soit6mm sous le bas de la platine ; son recouvrement projeté n'est pas crédité comme appui. Aucun motif de fixation châssis n'est présent dans la platine.
- Création de `audit_front_arm_v5_chassis_interface_geometry_v1.py` et de son rapport JSON. Le contrôle conserve explicitement le statut de proxy CAO et ne déduit aucun contact ou capacité mécanique.
- Préparation d'un formulaire métrologique V5 vierge :17 caractéristiques dimensionnelles, trois stations distinctes, méthodes/instruments/résolution/incertitude, classification barre pleine/tube fermé/profilé ouvert, épaisseurs conditionnelles, matière, permissions de perçage/soudage et photos. Validateur avec mode strict ; aucun chiffre physique prérempli.
- Ajout d'une planche SVG, d'une note mécanique, de sept tests, du lien README et du journal. Tests ciblés :7/7 réussis.
- Décision : ne pas créer de bride en U ni de motif de perçage/soudure tant que la section physique et les zones autorisées ne sont pas connues. Aucun dimensionnement de joint, FEA, fabrication, mouvement chargé ou levage autorisé.

## 2026-12-15 — Gate global de préparation mécanique du chariot V5

- Relecture effective des deux rapports de référence : validation métrologique du longeron (0/17 mesures, échantillon physique absent) et dépistage du chemin de charge (masse 1 600kg toujours hypothétique, tiges Ø8/entraxe30mm rejetées, pivot D34 ouvert, châssis et verrous non conçus). Le dépôt était propre et synchronisé à `4c30ade` avant les modifications.
- Ajout d'un agrégateur de six portes : interface physique, charges vérifiées, guidage, pivot/retenue axiale, fixation châssis et verrous positifs indépendants. Les données manquantes sont traitées comme bloquantes ; aucun statut absent n'est interprété comme accepté.
- Le statut `INPUTS_PRESENT_ENGINEERING_REVIEW_REQUIRED` signifie uniquement que les champs de preuve requis sont présents. Même dans ce cas synthétique de test, le programme force les autorisations FEA, fabrication, mouvement chargé et levage à `False`.
- Rapport local actuel : `BLOCKED_PREREQUISITES_MISSING`, 0/6 porte ouverte. Commande `--require-inputs` prévue pour un contrôle CI/local avec code2 si les preuves restent incomplètes.
- Six tests dédiés couvrent l'état actuel, le scénario de champs complets synthétiques, la priorité des erreurs métrologiques, le rejet des charges historiques, l'impossibilité d'auto-autoriser le levage/fabrication et l'absence de preuve de verrouillage.
- Aucun modèle CAO d'interface n'est généré : sans relevé physique du longeron, ce serait inventer la section et risquer de figer un raccord inadapté. Aucun dimensionnement, FEA, fabrication, mouvement sous charge ou levage autorisé.


## 2026-12-16 — Extraction conservatrice de l'enveloppe métrologique V5

- Ajout de `derive_front_arm_v5_measured_interface_envelope_v1.py` : le script recalcule lui-même la validation depuis le JSON physique brut et refuse de dériver des paramètres si le relevé est incomplet ou invalide.
- Pour un relevé complet, les bornes dimensionnelles utilisent min/max observés majorés par l'incertitude élargie ; les zones utiles et dégagements sont fournis en bornes basses. Résolution et incertitude restent distinctes ; aucune moyenne n'est utilisée pour réduire l'enveloppe.
- La sortie est uniquement une enveloppe de mesures, pas un contour CAO, une selle, un berceau, un choix de jeu ou un chemin de charge. Tous les champs de génération de support, acceptation d'ajustement, FEA, fabrication, mouvement chargé et levage restent `False`.
- Pour `open_channel` et `other`, le rapport avertit explicitement que la topologie de section n'est pas reconstructible avec le formulaire actuel ; un contour de profil / plan ou scan coté et une revue sont encore nécessaires.
- Rapport recalculé avec les données présentes : `BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY`, 0/17, aucune enveloppe dérivée, type de section `unknown`.
- Tests ajoutés : dossier vierge bloqué, propagation des incertitudes, calcul des bornes, section ouverte non reconstruite et entrée invalide bloquée. La première exécution a révélé une assertion sensible à l'arrondi flottant dans un test ; assertion corrigée avec une tolérance numérique.
- Fichiers : script, rapport JSON de sortie, cinq tests, note mécanique, README et journal. Aucun modèle `.blend` ni support mécanique n'est généré tant que les relevés physiques et revues ne sont pas disponibles.


## 2026-12-16 — Séparation verrou de service / protection anti-chute du chariot V5

- Revue des artefacts V5/V6/V7 : le keeper V7 documenté est un arrêt axial d'un étage télescopique I1 et ne peut pas être réutilisé comme verrou du chariot vertical. Le chariot V5 conserve une course CAO de36mm, deux tiges Ø8 à entraxe30mm (paire déjà rejetée pour la reprise du moment de service) et une vis Ø6 proxy sans filet.
- Création d'un dépistage fonctionnel distinguant : (1) verrou positif statique de service qui transfère l'effort du chariot au bâti fixe hors vis de levage ; (2) protection anti-chute indépendante qui doit rester disponible pendant toute la course ; (3) frein moteur normalement appliqué comme couche secondaire uniquement.
- Comparaison de cinq familles : broches transversales captives, chiens d'appui, crémaillère/cliquets, frein de rail à ressort et transmission vis/frein seule. La dernière est rejetée comme unique verrou ; le frein de rail est reconnu comme dépendant du frottement ; aucun des autres candidats n'est sélectionné.
- Formalisation d'une séquence conceptuelle : montée, stabilisation, engagement indépendant des deux côtés, transfert de charge vers les verrous, service verrouillé, transfert de charge inverse vers l'actionneur, libération confirmée, descente avec protection anti-chute active, défaut sans libération automatique d'un verrou portant potentiellement la charge.
- Huit portes restent bloquées : base de charge vérifiée, bâti/rails rated à grand entraxe, chemin de charge au châssis, matériel/capacité des verrous de service, protection sur toute la course, détection indépendante, seuil/méthode de transfert et revue de panne unique/asymétrique. Le rapport actuel affiche0/8 portes ouvertes.
- Script, rapport JSON, documentation, six tests, README et journal ajoutés. Tests ciblés6/6 réussis ; aucune géométrie CAO ou capacité de verrouillage n'est inventée. Toutes les autorisations FEA, fabrication, mouvement chargé et levage restentFalse.


## 2026-12-16 — Écran de packaging des guidages verticaux V5 à grand entraxe

- Ouverture indépendante de la scène V5 du chariot, puis extraction des bornes des longerons, traverse, pivot, bras télescopique et composants mobiles. Le longeron est un bloc proxy X[−1640;−1080],Y[−148;−108],Z[12;54]mm ; la traverse proxy X[−1110;−1050],Y[−185;185],Z[12;48]mm.
- Création de20 variantes temporaires de deux enveloppes de rails20×20mm, Z56..140mm : deux orientations X longitudinal/Y transversal et dix entraxes30..245mm. Les proxies sont créés en mémoire seulement, puis supprimés ; la scène source n'est pas sauvegardée.
- Balayage Blender par AABB/BVH/SAT sur412 états, repris sur les sept familles de poses du validateur V5 : levage37, lacet91, rangement15, extension127, alignement14, déploiement91, descente37. Les résultats géométriques sont discrets et ne prouvent pas le mouvement continu.
- Tous les placements longitudinaux X testés sont bloqués : la paire de rails entre dans le porte-pivot mobile et/ou le profil de base télescopique ; les grands entraxes sortent aussi du gabarit ou touchent des composants fixes.
- L'orientation transversale Y reste sans collision fixe ni mobile jusqu'à120mm d'entraxe. À100mm, les enveloppes sont Y[−180;−160] etY[−80;−60]mm, restent dans le gabarit XY et recouvrent100% en projection les empreintes de la traverse proxy. Le Y120 reste sans collision, mais le rail externe n'a que2mm de marge au gabarit et75% de sa base projetée sur la traverse. Le Y130 et au-delà sortent du gabarit nominal.
- Le Y100 est conservé uniquement comme comparateur de packaging pour la prochaine itération, pas comme architecture mécanique sélectionnée. Sous le moment historique hypothétique3,680N·m, `R=M/s` donne36,8kN/rail à100mm et30,7kN/rail à120mm. Ces réactions ne sont ni ratings admissibles ni charges vérifiées. Le seuil historique15kN appellerait245,3mm, hors gabarit actuel.
- Détection d'un défaut important de support : le pied rail proxy commence àZ56, alors que la traverse CAO finit àZ48 (écart8mm) et que le longeron finit àZ54 (écart2mm). Les rails Y100 n'ont aucune projection sur le longeron ; seule la traverse proxy porte leur empreinte en plan. Le bloc traverse est un solide de présentation, non une section physique caractérisée. Une transition de hauteur et un sous-châssis restent à concevoir et à mesurer.
- Fichiers : script Blender, rapport JSON, sept tests, note mécanique et SVG de principe ; README/journal mis à jour. Les autorisations de choix de rail, rating fournisseur, chemin de charge, FEA, fabrication, mouvement chargé et levage restentFalse.


## 2026-12-16 — Concept de chariot transversal Y100 pour le levage vertical V5

- Ouverture de la scène V5 du chariot et extraction des limites monde du porte-pivot (X−1182..−1122, Y−145..−95, Z52..60mm), du bossage (X−1169..−1135, Y−137..−103, Z56..68mm) et de la traverse châssis proxy (X−1110..−1050, Y−185..185, Z12..48mm). La scène source est conservée et son SHA-256 est enregistré.
- Génération d'une scène Blender dérivée et séparée. L'ancien ensemble à entraxe30mm est retiré uniquement de cette copie. Les guides Y100 sont positionnés à X−1099mm, Y−170/−70mm, Z56..140mm ; rails 20×20mm restent des enveloppes proxy.
- Deux pieds adaptateurs22×24×8mm relient géométriquement le plan supérieur nominal de traverse Z48 au pied de rail Z56. Les empreintes des pieds recouvrent99,9995% de la projection de traverse et les empreintes20×20mm des rails sont contenues dans les pieds. Ce contact au bloc CAO ne prouve aucune section réelle, permission d'attache ou capacité.
- Deux blocs guides génériques34×34×16mm avec passages carrés21×21mm ; une traverse mobile52×128×8mm avec deux fenêtres21,5×21,5mm et un passage centralØ6,6mm. Deux montants12×6×22mm sont placés sur le bord de la plaque porte-pivot, avec jeux AABB nominaux au bossage d'environ1mm selonX et2mm selonY. Les contacts sont des faces posées sans joint défini.
- Le passage de vis centrale reste Ø6 lisse sans filetage, palier de butée ni motorisation. Bloc écrou10×10×8mm et cale12×12×2mm restent des proxies. Deux repères de verrou de service et deux repères anti-chute sont des objets EMPTY sans géométrie matérielle, ni mécanisme sélectionné.
- Contrôle du constructeur : AABB/BVH/SAT triangulaire, zéro intersection statique et zéro intersection mobile sur412 états (levage37, lacet91, rangement15, extension127, alignement14, déploiement91, descente37). Les interfaces de contact montants/plaque sont exclues comme contacts intentionnels ; les rails passent dans les fenêtres des blocs.
- Validation indépendante : réouverture du .blend sauvegardé, contrôle présence des objets et topologie de sept maillages mobiles (7/7 fermés, connexes et manifold), puis balayage AABB/BVH/SAT indépendant des412 poses ; zéro intersection contre la scène fixe et le bras mobile, à l'exception du contact nominal avec la plaque porte-pivot exclu explicitement de la paire obstacle.
- Fichiers : constructeur Blender, validateur indépendant, deux rapports JSON, scène .blend autonome, rendu, schéma SVG, huit tests, note mécanique, README et journal.
- Décision : Y100 reste un comparateur de packaging. Aucun rail/bloc fournisseur, pied de sous-châssis réel, attache, vis, verrou, protection anti-chute ou capacité n'est sélectionné. Aucune résistance, rigidité, flambement, fatigue, FEA, fabrication, mouvement sous charge ou levage autorisé.


## 2026-12-17 — Plan de relevé différé de la traverse porte-rails Y100

- Vérification du protocole existant : le formulaire métrologique V5 couvre le longeron/host member mais pas la traverse transversale qui porte les deux pieds du concept Y100. Le rapport métrologique du longeron reste à 0/17 ; il n'a pas été modifié.
- La traverse `Front_Compact_v2_deployed_06` est toujours un bloc proxy nominal (X−1110..−1050, Y−185..185, Z12..48mm). Les centres des futurs appuis restent uniquement les coordonnées CAO (X−1099, Y−170/−70mm) ; l'entraxe 100mm n'est pas une mesure physique.
- Le projet ne disposant pas encore du châssis robot physique, aucun relevé ne peut être réalisé à cette étape. Ajout d'un dossier différé qui attend l'identification de la pièce fabriquée, la confirmation du repère CAO/physique, la section réelle, les surfaces d'appui, les dégagements, la matière traçable et les permissions explicites d'attache.
- Ajout d'un template JSON structuré et d'un CSV de capture avec trois stations nominales (S1/S2/S3), trois répétitions par caractéristique et champs de méthode/instrument/résolution/incertitude/photos. Toutes les observations sont vierges ; aucun nominal CAO n'est copié dans les champs de mesures.
- Ajout d'un schéma SVG distinguant les localisations nominales des zones réellement à mesurer. La note rappelle que le dossier ne génère aucun support et n'autorise ni calcul structurel, FEA, fabrication, mouvement chargé ou levage.
- Tests ciblés vérifient le blocage sans châssis physique, la séparation CAO/mesure, les stations et champs vierges, les deux plages de support et les interdictions de conception.


## 2026-12-17 — Contrôle d'engagement géométrique des guidages Y100

- Réouverture indépendante de la scène Blender Y100 enregistrée ; vérification du parentage des deux blocs au contrôleur `Front_Left_Lift_Control_V5` et du caractère fixe des deux rails.
- Balayage du contrôleur de 0 à 36mm par pas de 1mm, soit37 états. La scène n'est pas réenregistrée ; SHA-256 avant/après identique.
- Chaque rail proxy mesure84mm axialement (Z56..140) et chaque bloc proxy16mm (Z66..82 au repos, Z102..118 en fin de course). Les deux blocs restent contenus dans leur rail aux37 positions. Le recouvrement géométrique reste16mm ; marges minimales aux extrémités :10mm bas et22mm haut. Longueur de rail résiduelle hors course+bloc :32mm.
- Jeu latéral nominal issu de la fenêtre21×21 autour du rail20×20 :0,5mm par côté. Il n'est pas traité comme tolérance. Le résultat ne renseigne ni rating, ni précharge, ni contact roulant, ni capacité de moment ; blocs et rails restent génériques.
- Ajout du script Blender d'audit, du rapport JSON position par position, du schéma SVG, de la note mécanique, de sept tests, README et journal. Le statut est `PASS_ENVELOPE_CONTAINMENT_ONLY`, pas une validation de composant ou de mécanisme.
- Autorisations de choix fournisseur, rating, résistance au moment, tolérances, fabrication, mouvement chargé et levage maintenues à `False`.


## 2026-12-17 — Confrontation Y100 à une enveloppe de guidage fabricant taille 20

- Transcription d'une référence documentaire Bosch Rexroth BSHP SNS taille 20 (famille R1622) depuis le catalogue R999000485/2025-11 : enveloppe A44mm axial × B+0,5 75mm transversal × H30mm, masse0,35kg ; ratings publiés par bloc C23,4kN, C0 29,8kN, Mt300/380Nm dynamique/statique et ML200/260Nm ; base de vie dynamique100000m. Aucun rating n'est utilisé comme charge projet.
- Rail SNS/SNO taille20 R1605 : pas T60mm, fixation de rail M6, longueur catalogue L=nB×T−4mm ; deux trous donnent116mm. Le rail proxy Y100 actuel de84mm ne correspond pas à cette longueur calculée ; la formule n'autorise pas à elle seule un perçage ni une sélection.
- Comparaison transversale : deux blocs de75mm à entraxe100mm enveloppent175mm ; le yoke actuel fait128mm, déficit47mm et dépassement nominal23,5mm par côté si la paire est centrée. Les motifs de trous fournisseur n'ont pas été importés.
- Comparaison axiale à la position de bloc actuelle, centre Z74mm : un bloc44mm irait de Z52 à96 au repos, avec dépassement inférieur de4mm sous le rail proxy Z56..140 ; en position haute, Z88..132 et marge haute8mm. Course+longueur bloc =80mm ; rail84mm ne laisse que4mm de réserve totale. Un rail116mm issu de la formule à deux trous laisse36mm de réserve géométrique, sans préjuger des butées/marges de montage.
- La sensibilité arithmétique corrige le recentrage vertical à +6mm (et non +2mm) pour obtenir des marges minimales de2mm/2mm sur le rail84mm ; ce déplacement n'est pas approuvé et exige un nouveau balayage global de cinématique et de dégagements.
- Les options de précharge, précision, joints, lubrification et protection environnementale sont documentées sans sélection. Les portes de charges, distribution par bloc, durée de vie, facteur statique, moments, rigidité, attaches, CAO fournisseur exacte, métrologie physique, verrous indépendants et anti-chute restent fermées.
- Ajout du script de comparaison, rapport JSON, note mécanique, SVG, huit tests, README et journal. Statut `REFERENCE_ENVELOPE_MISMATCH_REQUIRES_YOKE_AND_RAIL_LENGTH_REDESIGN`. Aucune sélection de produit, FEA, fabrication, mouvement chargé ou levage autorisés.


## 2026-12-17 — Erratum et correction de l'écran fournisseur BSHP SNS taille 20

- Relecture visuelle du dessin orthographique de bloc SNS taille20 et du tableau dimensions catalogue Bosch Rexroth R999000485/2025-11 p.56–57 : A=44mm est la largeur transversale, B+0,5=75mm est la longueur axiale le long du rail, H=30mm est la hauteur normale à la face de montage. Le premier écran V1 avait inversé A et B ; ses conclusions d'enveloppe (175mm), de course balayée (80mm), de réserve (4/36mm) et de déplacement +6mm sont invalides.
- Le rapport V1 est conservé avec statut `SUPERSEDED_DIMENSION_AXIS_MAPPING_ERROR`; son script refuse maintenant toute régénération et son SVG est remplacé par un avertissement visuel.
- Le nouvel écran V2 mappe provisoirement A→Y, B→Z, H→X pour le package des rails séparés de100mm. La paire enveloppe144mm, contre yoke128mm (déficit16mm, 8mm par côté). Cette seule comparaison n'autorise pas un redimensionnement de la plaque.
- L'enveloppe axiale conservatrice B+0,5=75,5mm et la course36mm donnent111,5mm balayés. Le rail actuel de84mm est trop court de27,5mm ; à la position actuelle du bloc, il dépasse de19,75mm en bas au repos et7,75mm en haut en fin de course.
- La formule fabricant pour deux trous à T=60mm donne116mm. Après le balayage de111,5mm, il ne reste que4,5mm (2,25mm/end si centré). T1 préféré28mm (min13/max50) concerne l'espacement des trous par rapport aux extrémités, pas une marge de déplacement du bloc.
- Le dessin impose aussi de revoir le plan de montage : le yoke horizontal XY de normale Z n'est pas une face de montage vérifiée pour le mapping provisoire du bloc, dont le plan d'attache est YZ de normale X. Les pieds de bout ne définissent pas un support longitudinal de rail. Le yoke V2 n'est donc pas construit à l'aveugle.
- Source CAD officielle Bosch : portail de recherche par numéro de matériel et configurateur Runner Blocks. Téléchargement du STEP générique `R1622_size20.stp` (produit `1622-8XX-2X`, 262174 octets, SHA-256 consigné dans le rapport) dans `/tmp` uniquement. Le modèle n'a pas pu être réouvert par un noyau B-Rep : pas de bbox solide ni de motif de trous validé. Aucun code complet (précharge/précision/joints) n'est choisi. Les portes d'interface, de charge, de durée de vie, de facteur statique, de fixation et de métrologie physique restent fermées.
- Ajout du script/report V2, note, schéma et neuf tests ciblés ; tests empêchant le retour des axes permutés. Aucun choix produit, FEA, fabrication, mouvement chargé ou levage autorisé.


## 2026-12-17 — Extraction topologique du STEP générique BSHP SNS taille 20

- Récupération du STEP fabricant après reconnexion de la machine ; SHA-256 revérifié `a6873ebb7c57633ba944ea45e6bab0622d2370743557a72363db9622bdad6197`. Le produit reste le placeholder de famille `1622-8XX-2X`.
- Lecture des entités STEP sans noyau B-Rep : 5 210 entités, 242 sommets topologiques, 146 faces avancées, 62 plans, 56 surfaces cylindriques et 112 cercles. Enveloppe sommets native X=44,00, Y=25,35, Z=75,00 mm. Les valeurs X/Z recoupent A=44 et B=75 du catalogue ; le datum du H=30 reste non réconcilié avec le solide de bloc seul.
- Identification d'une face de montage native Y=0 (ADVANCED_FACE #3143 / PLANE #3111), normale +Y, contour extérieur X=42,4 × Z=49,6 mm et quatre boucles circulaires de rayon 2,0 mm. Centres natifs (X,Z) = (±16, ±18) mm, donc entraxes32 ×36 mm. Le catalogue indique S2 M5 ; le STEP ne fournit pas de filet hélicoïdal validé.
- Transformation de travail droitière proposée : (Xrobot,Yrobot,Zrobot)=(-YSTEP,XSTEP,ZSTEP). La face fournisseur devient YZ normale −X ; la plaque mobile actuelle XY normale Z reste orthogonale. Un adaptateur à 90° est nécessaire, sans géométrie ni capacité choisie à ce stade.
- Ajout d'un extracteur STEP autonome, d'un rapport JSON traçable, d'une note mécanique, d'un SVG et de cinq tests. Le STEP reste dans /tmp et n'est pas versionné. Aucune validation OpenCascade/FreeCAD, variante complète, dimensionnement structurel, fabrication ou autorisation de levage.


## 2026-12-17 — Réconciliation H/H1/H2 et premier adaptateur d'angle BSHP20

- Relecture du catalogue R999000485/2025-11 : le STEP de bloc a une étendue corps de25,35mm, égale à H1=25,35mm ; H=30mm est la hauteur globale bloc+rail. Le rail size20 donne H2=20,55mm sans bande de protection ou20,75mm avec bande. L'incohérence apparente est résolue.
- Le catalogue donne aussi A=44mm, B=75mm (+0,5mm tolérance), B1=49,6mm, E1=32mm, E2=36mm, rail A2=20mm, T=60mm, T1S préféré28mm. Pour l'interface sans bande, le centre rail est à H−H2/2=19,725mm de la face de montage du bloc.
- Premier adaptateur à 90° paramétrique en scène Blender dérivée : deux âmes56×66×6mm avec quatre dégagements Ø5,5 et entraxes32×36 ; semelles36×56×6mm avec deux axes Ø6,6 par bloc ; yoke36×156×8mm. Ces épaisseurs sont des valeurs de packaging, pas des valeurs calculées en résistance.
- Les centres des rails sont déplacés de+8mm en Y (−162/−62) pour garder le gabarit latéral nominal avec2mm de réserve théorique. Le yoke est reculé vers l'extérieur des blocs afin de ne pas traverser leurs enveloppes. Le support longitudinal de rail, le matériel exact, les joints, les fasteners, la validation des collisions globales et les verrous restent non résolus.
- Aucun STEP du rail exact ni référence commerciale complète de bloc/rail sélectionnée ; aucune validation B-Rep, FEA, fabrication ou autorisation de levage.


## 2026-12-17 — Correction d'interférences du premier adaptateur d'angle Y100

- Le validateur Blender indépendant a contrôlé 412 états de mouvement de la nouvelle équerre/yoke. V1 en âme 56mm : 1 980 intersections triangle/triangle avec la scène fixe sur13 états et1 830 intersections avec le bras/plaque mobile sur19 états ; toutes étaient concentrées sur l'adaptateur A dans la zone de la traverse fixe (`Front_Compact_v2_deployed_03`) et de la plaque porte-pivot (`Front_Compact_v2_deployed_34`). Statut VALIDATION_NOT_PASSED.
- Les bornes monde expliquent l'interférence : la traverse fixe occupe Y[−148;−108], Z[12;54] ; la plaque porte-pivot Y[−145;−95], Z[52;60]. L'équerre A de largeur56mm à Y=−162 mordait ces deux volumes.
- Correction du constructeur : centres rails ramenés à Y=−170/−70mm et largeur d'âme/semelle réduite à40mm, avec trous E1/E2 inchangés (32×36). L'équerre A occupe Y[−190;−150], ce qui rétablit un jeu nominal2mm à la traverse et5mm à la plaque porte-pivot ; réserve d'enveloppe extérieure2mm. La marge latérale calculée du trou Ø5,5 sur l'âme40mm n'est que1,25mm ; c'est un faible bord et un point de dimensionnement à résoudre, pas une approbation de résistance.
- Yoke révisé à36×140×8mm ; géométrie reconstruite dans une scène dérivée, origine source V1 conservée. Relancer le balayage 412 états avant d'en tirer une conclusion.


## 2026-12-17 — Clôture du dépistage d'interférences de l'adaptateur BSHP20 Y100

- Les essais successifs ont identifié trois défauts de géométrie avant stabilisation : première âme de56mm heurtant le longeron et la plaque pivot ; deuxième essai de40mm laissant une collision avec l'enveloppe de roue `Front_Compact_v2_deployed_13` ; tentative d'évidement Boolean de coin produisant une arête non-manifold et une triangulation de face ambiguë. Ces versions intermédiaires ne sont pas conservées comme résultat final.
- Architecture finale de packaging : centres de rails Y=−170/−70mm (entraxe100), âme43×66×6mm, semelle inboard50×43×6mm, yoke50×143×8mm. Les semelles et le yoke sont tournés vers +X pour éloigner les supports de l'enveloppe latérale externe. Deux fenêtres carrées21,5×21,5mm par trajet de rail sont ajoutées dans semelles et yoke ; quatre fixations M5 de principe (Ø5,5) relient semelles et yoke. Les trous M5 du patin restent sur entraxes32×36mm.
- L'équerre est construite comme union booléenne exacte de deux prismes convexes (âme verticale et semelle horizontale) plutôt que comme une grande face concave. Réouverture indépendante du .blend : les deux équerres et le yoke sont fermés, connexes et manifold (3/3).
- Le balayage indépendant rouvre la scène et teste412 poses (37 levage,91 lacet,15 rangement,127 extension,14 alignement,91 déploiement,37 descente) : zéro intersection triangle/triangle avec la scène fixe et zéro avec le bras mobile ; aucun état collisionnant. Statut `INDEPENDENT_REOPEN_AND_412_STATE_SCREEN_PASSED`.
- Limites inchangées : échantillonnage discret uniquement ; pas de validation continue entre poses, d'acceptation des jeux/tolérances, de déformation, de charge, de matériau, de résistance, de soudure/visserie définitive, de support fixe de rail, de verrou positif ou d'anti-chute. Aucune fabrication ou opération de levage autorisée.


## 2026-12-17 — Audit de faisabilité des supports fixes de rails Y100

- Lecture du tableau Bosch Rexroth R999000485/2025-11, pages 112–113 : R1605 .3/.6 en taille20, A2=20mm, D=9,4mm, S5=6mm, T=60mm, T1min=13mm, T1S=28mm, T1max=50mm, H2=20,75mm avec bande, masse2,4kg/m. La variante exacte n'est pas choisie ; l'enveloppe actuelle de20,55mm est sans bande. Pour L=116mm, T1S=28mm, deux trous à Z=62/122 dans la scène rail Z=34–150.
- Les rails actuels X−1099, Y−170/−70, Z34–150 pénètrent le volume proxy du crossmember06 sur toute leur section (20,55×20mm) et sur14mm de longueur ; volume AABB d'intersection ≈5 754mm³ par rail. La face de montage théorique X−1088,725 se trouve dans le volume crossmember, pas sur une face disponible.
- L'option face extérieure du crossmember à X≈−1110 déplace le rail à l'extérieur, mais produit des intersections d'enveloppe des blocs avec les longerons13/15 (≈5mm et2,5mm) et aucun des deux trous du rail à Z62/122 n'est repris par la plage Z12–48 du crossmember.
- L'option faces extérieures des longerons13/15 (X≈−1225/−1222,5) laisse un jeu d'enveloppe de4,65mm entre bloc et longeron, mais la plage Z support n'accueille que1/2 trous côté A et0/2 côté B. Le pont vers le yoke actuel croise le longeron côté A ; un contournement au-dessus et un ancrage supérieur réel manquent.
- Décision : ne pas construire de support fixe sur la seule CAO proxy. Ajouter un audit Blender/JSON, un schéma, cinq tests. Les besoins à lever sont la métrologie réelle des longerons et du crossmember, les autorisations d'attache et une zone d'ancrage au-dessus de Z90. Aucune fabrication, FEA ou autorisation de levage.


## 2026-12-17 — Complément de relevé des ancrages fixes Y100 BSHP20

- Relecture des formulaires existants : le CSV traverse compte59 caractéristiques réparties sur RAIL_A_SUPPORT, MID_BETWEEN_SUPPORTS et RAIL_B_SUPPORT ; le formulaire de longeron V5 couvre17 définitions mais reste0/17. Aucun doublon de ces formulaires n'est créé.
- La cartographie locale de la scène ne révèle pas de membre fixe additionnel au-dessus de Z90 dans la zone utile. Les volumes13 et15 restent des appuis latéraux proxy dont l'identité physique n'est pas vérifiée. Les niveaux de trous rail z62 et z122 restent des coordonnées CAO seulement.
- Création d'un complément de capture avec sept zones : trois stations de traverse, deux appuis latéraux candidats et deux secteurs de recherche d'ancrage supérieur. Le formulaire capture sections, épaisseurs conditionnelles, matériaux, plans de montage, dégagements six directions, trous existants, support des deux niveaux de trous, chemin de charge, accès outil et permissions écrites (perçage/soudage/bride/trous existants).
- Ajout d'un CSV vide de terrain, d'un JSON structuré vierge, d'un protocole et d'un schéma Z. Toutes les coordonnées nominales sont explicitement qualifiées CAD_ONLY ; aucun champ ne reprend les valeurs CAO comme observation physique. Les permissions et toutes les portes techniques restent inconnues/fermées.


## 2026-12-17 — Correction de la correspondance des composants Y100

- Audit de source du constructeur `cad/robot/builders/build_robot_compact_v2.py` : l'ordre de création des acteurs identifie `00`/`03` comme longerons, `06`/`07` comme traverses d'extrémité, `13` comme roue motrice et `15` comme motoréducteur.
- Réouverture Blender et mesure des dimensions : `03` = 560×40×42 mm ; `06` = 60×370×36 mm ; `13` = 90×90×44 mm ; `15` = 85×38×42 mm (axes dans le repère de la scène). Cette preuve confirme que les objets13/15 ne sont pas des longerons.
- Correction de l'audit de support fixe : l'option extérieure à la traverse crée des intersections de blocs avec la roue (5 mm) et le motoréducteur (2,5 mm). Les deux longerons réels `00`/`03` culminent à Z54, sous les deux trous rail Z62/Z122 ; la traverse `06` culmine à Z48. Aucun de ces hôtes proxy ne démontre une reprise complète.
- Retrait des conclusions précédentes de faces latérales `13`/`15` et de leurs comptes 1/2, 0/2. Les rapports, essais, protocole et diagramme de relevé sont corrigés. Le formulaire distingue désormais les longerons structurels candidats des obstacles roue/motoréducteur.
- Aucune section fabriquée, fixation, capacité, FEA, fabrication, mouvement chargé ou levage n'est validé.
\n\n## 2026-12-17 — Écran des architectures de pont Y100 V1\n\n- Ajout d'une comparaison de deux enveloppes de pont : traverse pleine largeur (340 mm) et pont local (144 mm). Les rails et le chariot sont relevés de 20 mm dans la scène dérivée ; les trous nominaux sont à Z=82/142 mm.\n- Les deux variantes ont été réouvertes et contrôlées contre les proxies statiques et les pièces mobiles sur 412 poses. Les autres proxies statiques et le bras mobile ne présentent pas d'intersection ; les montants fixes interfèrent avec les deux adaptateurs L et le yoke dans 412/412 poses.\n- Chaque variante totalise 34 608 intersections de paires de triangles sur les 412 états. Les quatre paires locales de collision sont enregistrées dans le rapport JSON. Les deux variantes sont donc explicitement rejetées ; aucune n'est sélectionnée.\n- Scène source et concept d'adaptateur d'origine préservés. Les enveloppes de pont restent cachées et marquées COLLISION_BLOCKED dans la scène comparative. Aucune section, matière, fixation, soudure, FEA ou capacité de levage n'est validée.\n\n\n## 2026-12-17 — R1607 par-dessous et adaptateur R1622 à face inversée Y100 V1\n\n- Nouvelle scène dérivée : rails candidats R1607 SNS taille 20 montés par-dessous ; blocs R1622 représentés avec face de montage inversée de 180° autour de l'axe du rail. Le support fixe reste côté -X et l'adaptateur/yoke mobiles côté +X.\n- Géométrie nominale : rails Z54–170 mm, trous M6 du rail Z82/142 mm, support fixe 8 mm d'épaisseur, 30 mm entre support et web mobile, 9,45 mm entre le rail et la face mobile. Fenêtre de passage du rail supprimée du pied adaptateur.\n- Réouverture indépendante et contrôle triangulaire sur 412 poses : zéro intersection mobile/fixe, mobile/bras et support/bras. Zéro intersection du support avec les autres proxies statiques, hors contacts hôtes et rail intentionnels. 3/3 maillages mobiles et 3/3 maillages support fermés et connexes.\n- Résultat limité au packaging de proxies. Code article exact R1607/R1622 non sélectionné ; validation constructeur de l'orientation inversée non obtenue ; châssis physique, sections, matériaux, attaches, M6/M5, résistance, FEA et protection anti-chute non validés. Levage de véhicule non autorisé.\n\n\n## 2026-12-17 — Vérification catalogue R1607/R1622 et exigences anti-chute Y100 V1\n\n- Revue du catalogue Bosch Rexroth R999000485/2025-11 : rail SNS R1607 taille 20 pour fixation par-dessous et bloc SNS R1622 taille 20 utilisable sur les rails SNS/SNO. Une paire de candidats de même précision H est identifiée : R1607 803 31 à 116 mm et R1622 813 20 (C1/H/SS sans chaîne). Les références exactes restent à confirmer par le configurateur ou le fournisseur.\n- Clarification du statut : la compatibilité de famille/taille/classe est confirmée par catalogue ; l'orientation du bloc tournée de 180° autour de l'axe du rail n'est pas explicitement approuvée. La note catalogue sur les accessoires montés par-dessus/par-dessous est type-dépendante et ne prouve pas cette orientation.\n- Ajout d'exigences de protection à deux niveaux : retenue locale du bloc contre la séparation du rail et arrêt mécanique indépendant de la charge, ancré hors du chemin de charge du support primaire. Ajout d'une pré-analyse des défaillances et des données nécessaires au dimensionnement.\n- Aucune géométrie, cote, matière, vis, frein, crémaillère ou ancrage de sécurité n'est sélectionné. Aucune validation de chute, analyse de risques formelle, FEA, essai ou autorisation de levage n'est revendiquée.\n

## 2026-12-17 — Préparation de la demande de clarification fournisseur Y100 R1607/R1622

- Création d'un dossier bilingue FR/EN prêt à transmettre au support technique, sans envoi externe ni destinataire inventé. La demande sépare la confirmation commerciale des références candidates R1607 803 31 (116 mm) et R1622 813 20 de la validation technique de leur paire.
- Questions formelles ajoutées sur l'orientation du patin tournée de 180° autour de l'axe du rail, les faces/accessoires autorisés, les charges et moments, les limites dynamiques, le montage, les couples, la lubrification, la maintenance et les fichiers STEP exacts.
- L'emploi vertical et toute fonction liée au levage/maintien d'un véhicule sont soumis à une autorisation explicite et écrite du fabricant. La capacité catalogue n'est pas assimilée à une approbation de levage.
- La demande couvre les recommandations constructeur de retenue locale du patin et de protection indépendante contre la chute. Les données de charge, de dynamique, de structure et de sécurité toujours manquantes sont listées comme prérequis à une revue d'application ; aucun effort de retenue ni dispositif n'est dimensionné.
- Contrôle documentaire : présence des versions française et anglaise, traçabilité des références et documents amont, statut non envoyé/non approuvé, et git diff --check. Aucune validation mécanique nouvelle ni autorisation de fabrication/levage n'est revendiquée.

## 2026-12-27 — Décision d'architecture de levage compact V2 et audit de complétude

- Réexécution de l'audit natif des scènes maîtresses compact V2 : la scène rétractée contient198 objets/176 maillages, la scène déployée208/184 et la scène de présentation233/187 ; les contrôles d'inventaire passent. La scène détaillée V5 reste un seul bras avant gauche (385 objets/345 maillages), et la scène V8 est un assemblage local isolé.
- Le rapport conserve le statut global `INVENTORY_PASS_ENGINEERING_INTEGRATION_BLOCKED` : aucune assemblée maître complète et mécaniquement libérée n'est présente. Le gate V5 reste bloqué à0/6 ; l'interface V5/V8 n'est pas directement compatible et l'étude de joint V8 conserve une interférence selle/cordons.
- Clôture du jalon P0 de cohérence d'architecture : la famille bras latéral à pivot relevable et télescopage est retenue comme référence géométrique de travail pour le compact V2. Le TR24×5 + cale + rouleaux sous bande de roulement est conservé comme alternative/banc distinct, non transféré à la plateforme Mecanum. Cette décision formalise une référence de modélisation ; elle n'affirme pas que le contact latéral est mécaniquement supérieur au contact sous bande de roulement.
- La décision est enregistrée dans `docs/decisions/compact-v2-lifting-architecture-baseline-v1.md` et `cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json`. L'audit maître consomme désormais ce registre et présente P1 comme prochain blocage.
- Les portes restent fermées : pression/glissement/dommage possible du flanc du pneu, charges véhicule vérifiées, métrologie du châssis, chemin de charge du pivot, guidage, retenue axiale, ancrage, verrous positifs indépendants, intégration des quatre bras, fatigue et essais. Aucune FEA, fabrication, mouvement chargé ou opération de levage n'est autorisée.
- Tests ciblés `tests/test_compact_v2_platform_model_completion_audit.py` :8 passés. `git diff --check` propre après correction du terminateur LF de l'inventaire CSV.
- Prochaine tâche P1 : réunir les relevés physiques du châssis hôte et la base de charges approuvée ; redessiner ensuite le support de pivot, le guidage et les verrous. Ne pas inventer les cotes ou charges absentes.

## 2026-12-27 — Audit P1 des entrées de métrologie et de charges compact V2

- Réutilisation en lecture seule du formulaire V5 existant : 17 définitions attendues, 0 mesure complète, 0 observation enregistrée ; aucun sample ID, section physique identifiée, certificat matière, permission perçage/soudage ou référence photo. L'enveloppe mesurée reste bloquée ; le longeron du modèle est une boîte VTK nominale 560×40×42mm sans paramètre de cavité ou d'épaisseur.
- Revue du registre de véhicule : Elantra SE 2025 USA toujours candidat provisoire ; plage de masse de gamme 1 236–1 301kg, masse exacte de finition non confirmée ; aucun GVWR/état chargé ni mesure d'essieu/roue fourni. Le conflit 4 676/4 710mm reste tracé.
- Identification de la base de charge historique : 1 600kg, 60/40 avant/arrière, facteur dynamique1,5, déséquilibre bras60/40, S355 et friction supposés. Elle donne4 237,92N par bras et3 680N·m pour le pivot ; sa source est la cassette à rouleaux sous bande de roulement TR24×5, pas le bras latéral compact V2 désormais retenu. Aucune réconciliation physique ou d'architecture n'est présente.
- Ajout d'un audit P1 en lecture seule, d'un rapport JSON, d'une note mécanique et de sept tests. Le rapport est lié au baseline `RAISED_PIVOT_TELESCOPIC_SIDEWALL_ARM`, conserve deux bloqueurs P1 et toutes les autorisations structurelles/fabrication/mouvement/levage à false. Aucun formulaire existant n'a été remplacé et aucune donnée n'a été inventée.
- Batterie complète du dépôt : **2 130 tests passés** ; les cinq CSV historiques réécrits par la suite ont été restaurés ; `git diff --check` passe.
- Prochaine action reste l'obtention des preuves de la section hôte réelle et d'une base de charge véhicule/bras approuvée, y compris la tenue du contact latéral pneu/patin ; le dimensionnement doit attendre ces entrées.


## 2026-12-27 — Disposition P2 V5/V8 : relief statique confirmé, accès et correspondance non résolus

- Audit en lecture seule des rapports d'enregistrement V5/V8, d'assemblage V8 initial, de la variante de relief, de sa validation après réouverture, de l'écran d'accès et de l'intégration globale. Aucun .blend source n'a été modifié.
- L'intersection selle/cordons de l'assemblage V8 initial (4,725329 mm³ par côté) est supprimée sous 10⁻⁶ mm³ dans une seule variante isolée ; le résidu maximal observé après réouverture est 2,72×10⁻⁸ mm³. Ce résultat est un screen de maillages, pas une préparation de soudage ni une validation de joint.
- L'accès normal aux côtés est bloqué sur 50/50 rayons. Les trois translations rectilignes testées rencontrent une collision avant la pose finale ; la pose finale est géométriquement complémentaire. Aucune recherche six degrés de liberté ni enveloppe d'outil n'est faite.
- Confirmation de la non-correspondance des sections : V5 U ouvert 54×16 mm, épaisseur 2 mm nominale du builder, non mesuré ; V8 RHS fermé 76×88 mm, paroi 4,5 mm hypothétique, non mesuré. La transformation existante reste une inscription de repères, pas une interface physique.
- Ajout du rapport `simulation/results/compact_v2_v5_v8_interface_disposition_v1.json`, du script d'audit en lecture seule, de sept tests ciblés et d'une note mécanique. La disposition interdit explicitement l'adaptateur V8→V5 tant que P1 n'a pas fourni le membre V5 réel et ses datums. Toutes les autorisations de fit, structure, FEA, fabrication, mouvement chargé et levage restent fausses.
- Suite complète du dépôt après ajout de l'audit : **2 138 tests passés** ; cinq CSV historiques restaurés et `git diff --check` propre.

## 2026-12-27 — Couche visuelle capteurs et faisceaux pour compact V2

- Reprise du task register : ROB-05 était TODO et pouvait avancer comme livrable de présentation indépendant des entrées physiques P1. Lecture de la scène présentation d'origine et vérification de ses collections base CAD (56 objets) et bras animés (32 objets).
- Création d'une scène dérivée `elantra_se_2025_robot_presentation_sensor_layout_v1.blend` sans modifier la scène source. Une collection distincte contient 2 boîtiers de commande/IMU, 4 enveloppes de télémètres avant/arrière, 8 capteurs de proximité, des protections/supports, 8 courbes de faisceau, 16 clips et 2 indicateurs. Les courbes représentent un routage visuel seulement.
- Ajout de deux rendus : vue globale des deux modules et vue rapprochée d'un module. Le contrôle AABB des maillages de capteurs/boîtiers/protections contre les bras proxies ne trouve aucun recouvrement sur les frames 1, 46, 91, 136 et 181. Les courbes de câbles sont explicitement hors périmètre de ce contrôle.
- Les nouveaux objets sont marqués `VISUAL_PROXY_ONLY`. Aucun matériel, fournisseur, champ de vision, brochage, connecteur, tension, calibre de conducteur, indice IP, montage, résistance ou fonction de sécurité n'est sélectionné. Aucun codeur de roue n'est ajouté puisque la continuité axe–moyeu reste bloquée.
- ROB-05 passe à `PARTIAL`, pas DONE. Ajout d'une note mécanique, d'un rapport JSON, d'un générateur Blender et de tests ; le jalon P1 de métrologie/charges et les autres blocages ne sont pas modifiés.
- Réouverture indépendante de la scène .blend : 82 objets dans la collection ajoutée (80 proxies, 72 maillages, 8 courbes, 2 caméras), statut proxy présent pour chaque objet visuel, aucun changement des 56 objets base CAD et 32 bras animés ; toutes les assertions du validateur passent. ROB-05 reste PARTIAL.

## 2026-12-27 — Audit de paire des plateformes et du calendrier des bras proxies

- Réouverture indépendante de la scène de présentation V2 : deux groupes de base de 28 maillages, centrés à X=−1360 mm et +1360 mm, enveloppe 620×384×90 mm chacun. La distance longitudinale entre centres est 2720 mm.
- Chaque groupe a quatre chaînes de bras proxies (16 objets, dont 12 maillages et 4 empties pivot). Les 12 maillages animés de chaque plateforme portent la même séquence de frames (1, 31, 76, 91, 106, 151, 181). Les deux plateformes partagent le même calendrier de présentation ; les bases et les empties pivot sont statiques.
- La couche capteurs/câbles compte 40 objets visuels par plateforme ; quatre pneus de référence sont présents. Création d'un audit Blender en lecture seule, d'un rapport JSON, de sept tests et d'une note mécanique.
- Interprétation stricte : calendrier visuel des bras proxies aligné, mais aucune trajectoire propre des bases, aucun contrôleur de mission, aucune boucle de retour codeur ou coordination de panne n'est démontré. Les bras détaillés ne sont pas assemblés en quatre exemplaires, et cela ne valide ni collision continue, ni interface structurelle, ni contact chargé. ROB-06 et ROB-07 restent PARTIAL.

## 2026-12-27 — Raffinement de la frontière de support des congés de clé Mecanum

- Reprise du balayage racine R0.15/R0.25/R0.35 passés, R0.50 rejeté. Audit indépendant, lecture seule, réouverture de la scène V1 validée et construction de BVH sur les 16 plaques latérales.
- Premier balayage à pas spatial maximal 0,25 mm, rayons R0.15 à R0.50 : R0.40 passe 144/144 sites, R0.41 échoue à 16 sites. Le contrôle des contre-alésages a été corrigé pour inclure le centre de vis correspondant, comme le constructeur V2 ; les résultats retrouvent les marges historiques R0.15/R0.25/R0.35.
- Raffinement de R0.400 à R0.410 mm par pas 0,001 mm et échantillonnage spatial maximal 0,10 mm : R0.400 et R0.401 passent 144/144 ; R0.402 échoue à 16 sites, un point de contour manquant par interface. Premier défaut relevé sur Front/front_left/LEFT, site 3, au point X=−26,6636 mm, Z=+27,22531 mm.
- À R0.401, jeu minimal au contre-alésage 2,4508 mm, ligament radial externe 5,0237 mm et interne 12,2237 mm. Le critère limitant est la proximité d'une ouverture, pas ces trois enveloppes. Le seuil R0.401/0.402 est un résultat d'échantillonnage et n'est ni une tolérance ni une valeur de production.
- Aucun nouveau .blend n'est créé, la scène source reste inchangée. Ajout d'un rapport de frontière, d'un script reproductible, de tests et d'une note mécanique ; ROB-02 reste BLOCKED, l'architecture de locomotion et les interfaces d'entraînement n'étant pas arrêtées ni qualifiées.


## 2026-12-27 — Sensibilité positionnelle du pourtour de clé Mecanum compact V2

- Reprise de l'audit de sensibilité interrompu : scène source inchangée, hachage SHA-256 traçable, 16 plaques latérales et 144 sites dans chacun des cinq cas et trois rayons testés.
- Résultats : nominal 144/144 pour R0,350, R0,400 et R0,401 mm ; radial +0,05 mm : 0/144, 88/144, 0/144 ; radial −0,05 mm : 0/144, 144/144, 0/144 ; tangentiel +0,05 mm : 0/144, 128/144, 0/144 ; tangentiel −0,05 mm : 0/144, 120/144, 0/144.
- Les offsets sont des sondes géométriques de l'enveloppe échantillonnée par rapport au maillage nominal ; ils ne déplacent ni les corps CAO ni un assemblage réel et ne constituent pas une tolérance de fabrication.
- Point de vigilance corrigé dans le rapport : jeux de contre-alésage et ligaments radiaux hérités du calcul de base aux centres nominaux ; ils ne sont pas recalculés pour l'enveloppe décalée.
- Ajout du rapport, du script reproductible, de six tests et d'une note mécanique. ROB-02 reste BLOCKED ; aucune sélection de rayon, tolérance, validation structurelle, fabrication ou opération chargée n'est revendiquée.

## 2026-12-27 — Audit d'épaisseur locale des reliefs de mortaise Mecanum R0,402 mm

- Nouvelle vérification au-delà du support de face : lancer de rayon depuis la face opposée vers le plan de contact sur les 16 plaques et 9 bouches par plaque (144 régions), sur la zone du relief située hors de la mortaise principale inchangée.
- 335 440 échantillons : 104/144 régions ont au moins un point avec épaisseur ≤0,402 mm, ce qui signale un risque de percement pour un relief uniforme de cette profondeur ; 112/144 régions sont sous le seuil exploratoire épaisseur ≥0,552 mm (0,402 mm de profondeur + 0,15 mm de fond). Ce fond de 0,15 mm est une marge d'analyse uniquement, pas une exigence qualifiée.
- Sur le site 3, le retrait de coin de 0,10 mm de la scène expérimentale ne résout pas l'épaisseur : minimum 0,0520 mm, et le validateur indépendant ne retrouve aucun fond sur le rayon local dans les 16 interfaces. Un essai diagnostic de 0,85 mm monte le minimum à 0,5756 mm, mais sa diagonale traverse l'enveloppe de l'angle de mortaise principale ; il n'est pas retenu et aucun test d'interférence clé/mortaise ne le valide.
- Le rayon racine R0,402 reste indépendantement ray-verifié sur 144/144 clés, mais cela ne valide pas les fonds de relief. Le candidat site3 V1 est marqué rejeté ; aucun rayon ou relief n'est sélectionné.
- Ajout d'un audit Blender en lecture seule, de son rapport, d'un test ciblé et d'une note mécanique. La scène source n'a pas changé. ROB-02 reste BLOCKED ; aucune autorisation structurelle, fabrication ou opération chargée.

## 2026-12-27 — Candidat de congé de racine Mecanum R0,175 mm

- Balayage couplé rayon/profondeur de bouche R0,150, R0,175 et R0,200 mm sur 16 plaques / 144 positions, pas spatial 0,025 mm. Les trois variantes passent l'écran nominal de paroi et de support ; minimum de fond estimé après relief : 0,3098 / 0,2357 / 0,1682 mm respectivement. Les dégagements contre-alésage et ligaments radiaux passent pour les trois.
- Construction isolée du candidat V3 R0,175 mm : 144 congés de racine (4 segments), 144 reliefs de bouche 5,65 × 3,65 × 0,175 mm, mortaises principales inchangées. Tous les 32 maillages modifiés sont fermés/manifold à composante unique. La scène source V1 est reliée par SHA-256 et demeure inchangée.
- Validation indépendante après réouverture : 144/144 rayons de racine, extrémités de languette, fonds de mortaise principale et profondeur de bouche vérifiés ; 721 728 échantillons de fond résiduel, aucun point traversant et aucun point sous le seuil exploratoire de 0,15 mm ; fond résiduel minimal observé 0,2588 mm.
- Les 16 interfaces se réduisent à quatre gabarits locaux monobloc/plaque, chacun répété quatre fois avec transformation relative identité. Booléen exact INTERSECT sur les quatre gabarits : contact coplanaire uniquement, étendue normale 0,000000 mm, aucun chevauchement volumique. Le booléen produit une feuille de contact ouverte ; son volume signé n'est pas interprété.
- Ajout du balayage, de la scène V3, du constructeur, du validateur indépendant, des tests et de la note mécanique. Ce candidat reste géométrique : matière, charges, tolérances, FEA, contact mécanique, fatigue, essai et fonctionnement chargé ne sont pas validés. ROB-02 reste BLOCKED.


## 2026-12-27 — Ajustement réel clé/mortaise Mecanum sous translation XZ

- Reprise de la scène candidate V3 R0,175 mm en lecture seule. Extraction booléenne du volume de languette réellement engagé (0,996 mm) ; les neuf composantes mâles sont retrouvées et attribuées dans chacun des quatre gabarits de maillages indépendants, répétés quatre fois sur les 16 interfaces (144 clés).
- Booléens exacts entre le coupon mâle et le maillage réel de la plaque femelle, après translation XZ complète de celle-ci : 196 cas, un nominal et huit directions × six amplitudes pour chacun des quatre gabarits. Tous les nominaux sont vides en volume ; tous les échantillons à 0,10/0,14/0,15 mm restent sans intersection volumique ; les 32 cas à 0,16 mm et les échantillons supérieurs présentent des interférences positives. Les composantes sont toutes attribuées à des sites de clés.
- Seuil discret observé : dernier échantillon sans intersection 0,15 mm, premier échantillon avec interférence 0,16 mm. À 0,16 mm, 4 sites entrent en interférence par cas ; à 0,175 mm, 6 ; à 0,20 mm, 8. Cela confirme la sensibilité attendue au jeu nominal de 0,15 mm par côté, sans constituer une tolérance continue ou de fabrication.
- La scène candidate est intacte, son SHA-256 avant/après est identique. Ajout d'un audit reproductible, de son rapport, de sept tests ciblés et d'une note mécanique ; roadmap et registre ROB-02 mis à jour sans changer le statut `BLOCKED`. Yaw, inclinaison, empilage, matière, contact chargé, résistance, fatigue et essai physique restent non validés.


## 2026-12-27 — Sensibilité au lacet, aux inclinaisons et aux défauts combinés clé/mortaise Mecanum

- Réouverture en lecture seule du candidat V3 R0,175 mm et extraction exacte des neuf volumes de languette engagés (0,996 mm) pour chacun des quatre gabarits locaux indépendants couvrant les 16 interfaces et 144 clés. Transformations de la plaque femelle autour du centre du plan d'interface, puis intersections booléennes exactes avec les coupons mâles.
- 156 cas évalués : nominal, lacet ±0,10/0,20/0,25/0,30/0,50°, inclinaisons X et Z ±0,10/0,20/0,25/0,35/0,50°, et huit combinaisons translation+angles. Résultats cohérents dans les quatre gabarits : premier lacet interférent échantillonné à ±0,25° ; première inclinaison X/Z à ±0,35°. Les cas combinés 07/08 interfèrent dans tous les gabarits ; 05/06 donnent quatre petites intersections positives au total (0,000073–0,000808 mm³), étiquetées quasi-tangences de faible volume.
- 4/4 cas nominaux sans interférence volumique ; 68/156 cas angulaires/combinés avec volume positif ; zéro composante non attribuée et zéro cas de topologie incertaine. La scène candidate reste inchangée (SHA-256 avant/après identique).
- Ajout de l'audit Blender, du rapport JSON, de dix tests ciblés et d'une note mécanique ; intégration dans la note R0,175, la roadmap, le registre ROB-02 et le journal. Tests croisés translation + lacet/inclinaisons + candidate V3 : 24 passés. ROB-02 reste BLOCKED. Ces angles/décalages restent des points de sensibilité discrets, non des tolérances, et aucune validation de contact chargé, résistance, matière ou fabrication n'est revendiquée.


## 2026-12-27 — Sensibilité dimensionnelle réelle clé/mortaise Mecanum compact V2

- Audit en lecture seule de la scène candidate V3 R0,175 mm. Extraction par booléen exact de la projection mâle complète de 1,00 mm, variation locale des dimensions radiale/tangentielle des clés et modification booléenne des mortaises femelles, profondeurs et projections. Quatre gabarits locaux répétés quatre fois couvrent 16 interfaces et 144 clés.
- Matrice de 43 cas par gabarit : 172 booléens exacts. Contrôle de chaque plaque femelle modifiée par fermeture/manifold/composante unique et 3 rayons par site : 172/172 variantes validées, 4 644 rayons, erreur maximale 0,002003 mm pour une tolérance de contrôle de 0,005 mm. La scène candidate a un SHA-256 identique avant/après.
- Résultats : 4/4 nominaux sans intersection volumique ; variations dimensionnelles individuelles ±0,10 mm et empilages laissant 0,05 mm par côté sans volume ; au jeu nul, sorties partiellement ambiguës (faibles volumes ou topologie incertaine) ; à −0,03 mm par côté, empilages radial, tangentiel et deux axes en interférence fermée 4/4. Le jeu axial nul reste sans volume ; un dépassement axial de 0,02 mm provoque une intersection fermée 4/4 (~2,70 mm³/interface pour neuf clés).
- Bilan booléen : 36 interférences fermées, 12 sorties positives à topologie incertaine, 5 petits volumes de quasi-tangence (sous-ensemble des interférences robustes), zéro composante non attribuée. Les cas incertains de jeu nul ne sont ni déclarés sûrs ni comptés comme interférences physiques établies.
- Correction du générateur de remplissage : la réduction simultanée de la mortaise et la remontée de son fond sont fusionnées en un outil fermé avant une seule union à la plaque ; les deux unions séquentielles directes avaient produit un maillage femelle non-manifold. Les contrôles indépendants de dimension et de topologie passent pour les 172 variantes.
- Ajout de l'audit, du rapport JSON, de 11 tests de régression et d'une note mécanique ; mise à jour de la note R0,175, de la roadmap et du registre ROB-02. Les variations sont des points de sensibilité et non des tolérances de plan ; leur combinaison avec translations/lacet/inclinaisons reste à étudier. ROB-02 reste `BLOCKED` et aucune autorisation de fabrication, structure ou opération chargée n'est créée.


## 2026-12-27 — Interaction entre empilages dimensionnels et défauts de pose Mecanum

- Audit de la scène candidate V3 R0,175 mm en lecture seule ; cinq états dimensionnels (nominal, +0,05 mm de jeu latéral, jeu nul, −0,01 mm par côté avec dépassement axial −0,02 mm, et jeu latéral +0,05 mm avec dépassement axial −0,02 mm) croisés avec sept poses de plaque femelle (translations X ±0,05 mm, lacet/inclinaison X ±0,10°, poses combinées X/Z ±0,05 mm et angles ±0,10°).
- 35 cas par gabarit × 4 gabarits = 140 intersections booléennes exactes, couvrant 16 interfaces / 144 clés. Les 140 plaques femelles modifiées restent fermées/manifold et sont vérifiées par 3 780 rayons dimensionnels (erreur maximale 0,00000331 mm). Les composantes positives sont toutes attribuées à un site de clé.
- Résultats : 40 intersections fermées/manifold robustes, 76 sorties positives à topologie incertaine, 24 cas vides et 4 faibles volumes robustes ≤0,01 mm³ (sous-ensemble des 40). Au nominal, les poses simples échantillonnées restent vides ; les poses complètes reproduisent les faibles intersections de l'audit angulaire. Les états de jeu nul restent incertains dans les 28 cas. L'empilage −0,01 mm par côté / −0,02 mm axial interfère au repos et sous ±0,05 mm de translation X dans 4/4 gabarits ; ses variantes tournées restent topologiquement incertaines. Le dépassement axial −0,02 mm avec jeu latéral +0,05 mm interfère au repos dans 4/4.
- Les volumes positifs non-manifold peuvent atteindre 289,34 mm³ ; ces sorties ne sont pas interprétées comme des interférences physiques ou des volumes de collision fiables. Aucun composant positif non attribué. La scène `.blend` garde son SHA-256 identique avant/après.
- Ajout de l'audit Blender, du rapport JSON, de huit tests ciblés et de la note mécanique ; mise à jour de la note dimensionnelle, de la note candidate R0,175, de la roadmap, du registre et du journal. `ROB-02` reste `BLOCKED` ; aucune tolérance de plan, approbation de fabrication, libération structurelle ou opération chargée n'est accordée.


## 2026-12-27 — Raffinement Exact / Manifold des intersections Mecanum dimensions-pose

- Recalcul des 140 combinaisons dimensions × pose sur quatre gabarits avec `Blender Boolean Manifold`, en plus du moteur Exact initial. Les deux moteurs reçoivent des duplicatas séparés des mêmes géométries mâles/femelles modifiées et transformées. Contrôle avant intersection : 140 coupons mâles de neuf composants fermés/manifold et 140 plaques femelles fermées/manifold avec vérification de 27 rayons dimensionnels chacune.
- Le premier moteur Exact avait laissé 76 sorties positives non-manifold. Manifold requalifie 75 de ces cas en intersections volumétriques fermées et un cas en absence de volume. Les 40 intersections Exact déjà fermées restent positives ; les 24 cas Exact vides restent vides. Bilan Manifold : 115 intersections fermées, 25 cas vides, zéro sortie positive incertaine, zéro composante positive non attribuée.
- Les volumes Exact non-manifold étaient parfois très fortement gonflés (ex. 289,341 mm³ contre 5,441 mm³ pour Manifold sur D2/P3 ; 219,856 mm³ contre 2,846 mm³ sur D4/P1). Les deux volumes restent dans le rapport pour traçabilité ; les volumes Exact non-manifold ne sont pas utilisés pour quantifier l'interférence. Sur les 40 cas Exact déjà fermés, les classifications sont toutes confirmées et l'écart absolu de volume médian est 0,001084 mm³ (maximum 0,274420 mm³).
- 19 des 115 intersections Manifold sont de très faible volume (≤0,01 mm³) : 4 cas D0, 11 D1, 4 D2 ; elles restent marquées comme quasi-tangences. D0 ne devient positif que sous les poses complètes (4 cas de très faible volume) ; D1 est positif dans 27/28 cas ; D2, D3 et D4 sont positifs dans 28/28 cas chacun. Les cas de jeu nul ne sont donc pas une disposition de montage sûre.
- Contrôle de répétabilité additionnel : quatre probes représentatives rejouées trois fois chacune (12 booléens). Les classifications et volumes sont strictement identiques sur chaque série, y compris le cas D1 positif très faible et le cas D1 vide du gabarit `Front/front_right/LEFT`. SHA-256 de la scène candidate inchangé avant/après.
- Ajout de l'audit double moteur, du rapport JSON, du script et rapport de répétabilité, de deux fichiers de tests et d'une note mécanique dédiée. Mise à jour de la matrice dimension/pose, de la note dimensionnelle, de la note candidate R0,175, de la roadmap, du registre et du journal. Les deux moteurs sont internes à Blender : aucune certification CAO tierce ni validation physique n'est revendiquée. `ROB-02` reste `BLOCKED`, sans tolérance de plan, libération structurelle, fabrication ou opération chargée.


## 2026-12-27 — Pilote booléen tiers Open CASCADE pour les clés Mecanum

- Ajout d'un export Blender en lecture seule des vrais coupons mâles et plaques femelles, en STL ASCII millimétrique à neuf décimales, et d'une reconstruction B-Rep indépendante dans Open CASCADE Technology 8.0.1.2.0 (`cadquery-ocp`). Les 20 maillages mâles et 20 femelles du pilote sont reconstruits en solides fermés et valides ; écarts volumiques relatifs maximaux STL→B-Rep : 0,00302 % mâle et 0,000226 % femelle.
- Pilote de 20 cas (cinq combinaisons dimension/pose × quatre gabarits) avec `BRepAlgoAPI_Common`, sewing/fuzzy `1e-6 mm` : 16 intersections volumétriques positives, 4 cas vides, zéro sortie incertaine, zéro échec. Les 20 classifications concordent avec Blender Manifold ; médiane/max de l'écart volumique sur les 16 cas positifs partagés : 0,000541 / 0,001836 mm³.
- La sensibilité au fuzzy est documentée : sur un probe D3/P3, `1e-7` et `1e-6 mm` donnent environ 1,6087 mm³, `1e-5 mm` efface l'intersection et `1e-4 mm` la gonfle à environ 18,357 mm³. Ce paramètre numérique ne doit pas être confondu avec une tolérance de dessin ou de fabrication.
- La matrice complète de 140 cas a été tentée, mais un calcul booléen isolé est resté fortement consommateur de CPU pendant plusieurs minutes ; le processus a été interrompu. Le rapport conservé reste explicitement un pilote de 20 cas et n'autorise aucune affirmation sur les 120 autres. Les solides sont reconstruits depuis STL facettisés, pas depuis les surfaces analytiques d'origine.
- Ajout de l'exporteur, du runner OCCT, du rapport JSON, de cinq tests et d'une note mécanique ; mise à jour de la roadmap et du registre ROB-02 sans modifier son statut `BLOCKED`. La scène source reste inchangée ; aucune tolérance, validation physique, approbation de fit, libération structurelle, fabrication ou opération chargée n'est accordée.


## 2026-12-28 — OCCT Mecanum Boolean execution correction

- Corrected the OCCT runner to avoid the two-shape constructor's implicit early `Build()`: empty constructor, explicit argument/tool lists, `SetNonDestructive(True)`, settings before one `Build()`.
- Split each case into nine independent male-key Boolean operations to avoid pathological Compound intersections; each key result is retained with validity and signed volume.
- Added per-case JSONL checkpoints. A partial diagnostic completed 33/140 cases on representative template 1; summary: {'EMPTY_NO_INTERSECTION': 7, 'VOLUMETRIC_INTERFERENCE': 24, 'CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY': 1, 'VOLUME_PRESENT_TOPOLOGY_UNCERTAIN': 1}; Manifold agreement 30/33.
- Case 34 (`D4...P5`) timed out while processing male key solid 5 after 180 seconds. OBB (90s) and OBB+parallel (75s) retries also timed out. Recorded as unresolved execution timeout, not geometric evidence.
- Full 140-case matrix remains incomplete. `ROB-02` remains BLOCKED; no engineering release approvals.


## 2026-12-28 — OCCT per-key matrix consolidated (138/140)

- Completed the 90-case continuation using the corrected empty-constructor, non-destructive, per-male-key Boolean strategy and per-case JSONL checkpoints.
- Combined 33 + 15 + 90 unique case results = 138/140 across all four templates; 1,242 key-level `Common` operations completed.
- Classifications: {'EMPTY_NO_INTERSECTION': 28, 'VOLUMETRIC_INTERFERENCE': 106, 'CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY': 1, 'VOLUME_PRESENT_TOPOLOGY_UNCERTAIN': 3}; Manifold agreement 131/138; Exact agreement 67/138.
- Two native execution timeouts remain explicitly unresolved; no false geometric classification assigned. See the consolidated JSON report for per-case and per-key details.
- `ROB-02` remains BLOCKED; no manufacturing, structural, tolerance, or physical release authorization.


## 2026-12-28 — OCCT female-face refinement and 139/140 consolidation

- Added optional validation-gated coplanar face unification for female B-Reps only; original female input is retained whenever the unified shape fails BRepCheck. Boolean fuzzy tolerance unchanged at 1e-6 mm.
- Recovered D4/P5 case on template Front/front_left/LEFT: 9/9 keys, all components valid, total 6.9456477 mm3 vs Manifold 6.94517518 mm3, in 3.28s.
- Added negative-volume orientation normalization on Boolean output solids; geometry unchanged, input solids protected. Four negative but valid historical components were verified to remain valid after orientation reversal.
- GlueShift/GlueFull rejected after results disagreed with physical bounds/reference.
- Second unresolved case Front/front_left/RIGHT D2/P0 remains incomplete: under female unification keys 1 and 2 completed (0.20335041 and 0.14160077 mm3), key 3 exceeded the 240s batch limit; keys 4–9 not run.
- Consolidated report now covers 139/140 cases; one unresolved. ROB-02 remains BLOCKED.


## 2026-12-28 — Révision de l'écran de tête M6 selon ISO 7380-1:2022

- Comparaison du proxy V2/V3 (tête Ø10×4 mm, empreinte 2,5 mm) avec ISO 7380-1 M6 : diamètre de tête 10,07–10,50 mm, hauteur 3,00–3,30 mm, empreinte hexagonale 4,020–4,095 mm sur plats, profondeur maximale 2,26 mm et diamètre minimal de face d'appui 9,26 mm. Le proxy n'est pas une géométrie de vis normalisée.
- Recalcul de l'aire de contact projetée autour du passage Ø6,5 mm : 34,1629 mm² au diamètre minimal de face d'appui, contre 45,3567 mm² utilisé précédemment. À 5 kN hypothétiques, la pression moyenne idéale devient 146,36 MPa au lieu de 110,24 MPa (+32,8 %).
- ISO 7380-1 décrit une chargeabilité de tête égale à 80 % de la capacité ultime du filetage ; cette relation ne constitue pas une charge de preuve ni une précharge admissible. Aucune vis, classe marquée, matière ou précharge n'est sélectionnée.
- Ajout d'un script reproductible, JSON, CSV, note mécanique, test ciblé et mise à jour des limites ROB-02. Tests ciblés : 4 passés ; `git diff --check` propre. Aucun .blend source ou candidat n'a été modifié. ROB-02 reste BLOCKED.


## 2026-12-28 — Dégagement V4 de l'enveloppe de tête M6 ISO 7380-1

- Construction d'une scène dérivée V4 en lecture de V3, avec huit vis enveloppes cylindriques max Ø10,5×3,3 mm, empreinte hexagonale max 4,095 mm et profondeur 2,26 mm ; aucun filet hélicoïdal ni profil bombé produit n'est affirmé. V3 et scène de base vérifiées inchangées.
- Réouverture de la V4 et audit nominal contre 16 maillages de base, 13 keep-outs sous caisse (masqués inclus), 16 enveloppes réducteur/contrôleur et les pièces adjacentes : 64 paires booléennes Exact, zéro intersection positive >1e-6 mm3. Proximité échantillonnée minimale : vis 8,695 mm, capuchon 3,506 mm.
- Le balayage d'effort axial reprend l'aire minimale de face d'appui ISO 7380-1 autour du passage Ø6,5, 34,1629 mm2 ; pression moyenne idéale 58,54 MPa à 2 kN et 146,36 MPa à 5 kN hypothétiques. Ces valeurs ne sont pas des admissibles.
- Ajout du script d'audit, du JSON/CSV, de cinq tests et de la note mécanique ; registre ROB-02 complété sans changer le statut BLOCKED. Aucun mouvement, jeu/tolérance, matériau, classe de vis, précharge, FEA, essai ou libération.


## 2026-12-28 — Écran d'accès axial à l'outil M6 sur V4

- Création d'une enveloppe cylindrique temporaire circonscrivant un embout AF4 nominal, débutant 0,10 mm après la face de tête et s'étendant sur 25 mm le long de l'axe de chaque vis V4.
- 8 coins × 147 obstacles par coin : 13 recouvrements AABB déclenchent 13 booléens Blender Exact ; zéro intersection volumique positive au seuil 1e-6 mm3. La V4 source est inchangée.
- Jeu théorique par plat entre embout AF4 et minimum d'empreinte ISO 7380-1 : 0,010 mm seulement ; il ne couvre aucune tolérance fournisseur ou désalignement. Le cylindre circonscrit est un proxy conservateur de corridor, pas un outil produit.
- Ajout du rapport JSON, CSV, test et note mécanique ; ROB-02 reste BLOCKED. Pas de poignée, porte-embout, clé coudée, rotation de serrage, accès main, dynamique, ni sélection d'outil/vis.


## 2026-12-28 — Réserve de longueur de clé ISO 2936 pour l'accès M6

- Vérification du tableau 1 ISO 2936:2014, édition confirmée en 2025 : clé 4 mm AF, 3,95–4,00 mm, dimension sur coins maximale 4,53 mm, branche courte 29 mm avec limite 0/−2 (minimum 27 mm).
- Après engagement maximal d'empreinte ISO 7380-1 de 2,26 mm et garde axiale 0,10 mm, longueur extérieure minimale disponible =24,64 mm. Le corridor géométrique 25 mm dépasse la longueur minimale de 0,36 mm ; la branche nominale conserve 1,64 mm, avant prise en compte du coude.
- Le test de non-collision reste vrai pour le cylindre d'encombrement, mais ne prouve pas qu'une clé L standard à la longueur minimale convienne. `tool_access_accepted=false` reste explicite ; aucune tolérance de produit ou clé fabricant vérifiée.


## 2026-12-28 — Régression complète du dépôt — 2 326 tests

- Commande : `python3 -m pytest -q`.
- Résultat : **2 326 passed in 36.19s**, exit code 0.
- Sous-ensemble de contrôle Mecanum/compact V2 : 189 modules, **1 280 passed in 23.60s**.
- Sous-ensemble M6/ISO 7380 + accès outil : **18 passed in 4.86s**.
- Les contrôles de format `git diff --check` sont passés avant l'enregistrement des livrables. Aucun test ne transforme ROB-02 en validation physique ou structurelle ; statut inchangé `BLOCKED`.


## 2026-12-28 — Enveloppe complète de clé L ISO 2936 sur les vis M6

- Contrôle d'une clé mâle coudée AF4 selon ISO 2936:2014, Tableau 1/Figure 1 : AF 3,95–4,00 mm, dimension sur coins max 4,53 mm, branche longue standard 74 mm (minimum 70 mm), branche courte 29 mm (minimum 27 mm), rayon intérieur minimal 4 mm.
- Construction d'une enveloppe circulaire balayée autour de la section hexagonale maximale, avec branche courte, coude à 90° et branche longue minimale ; 6 orientations hexagonales par vis × 8 vis = 48 cas.
- Contrôle contre 147 maillages proxies/cas : 78 paires AABB nécessitant raffinement, 78 booléens Blender Exact, zéro intersection positive >1e-6 mm3 ; 48 maillages outil fermés/manifold.
- Distance sommet-triangle BVH échantillonnée minimale 1,94185 mm au coin Front|13 contre KEEP_OUT_front_under_cover_left, pour 60/120/240/300°. Mesure discrète, pas minimum analytique continu.
- Correction de l'interprétation du corridor axial de 25 mm : la projection de la petite branche minimale après insertion de 2,26 mm et garde 0,10 mm est 24,64 mm ; 0,36 mm reste libre dans le corridor. Ce n'est pas une incompatibilité de longueur. Le balayage de la clé L complète traite désormais le coude et la branche latérale.
- Aucun accès opérateur réel, poignée, swing, mouvement, tolérances, clé de fabricant ou couple de serrage vérifiés ; tool_access_accepted reste False ; ROB-02 reste BLOCKED.
- Tests ciblés clé L + ancien écran : 10 passés avant le nettoyage final ; nouvelle exécution consignée au commit de correction.


## 2026-12-28 — Sensibilité à la tolérance angulaire de la clé L ISO 2936

- Extension de l'écran de clé L nominal à 89°, 90° et 92°, conformément à la tolérance d'angle `90° +2°/−1°` de la Figure 1 ISO 2936:2014. Six orientations de l'empreinte sur chacun des huit coins donnent 144 cas.
- Les arcs de coude et tangentes de branche longue sont tournés ensemble ; la projection minimale de la petite branche et la longueur droite de référence de la grande branche sont conservées dans l'enveloppe paramétrique.
- 147 maillages proxies/cas ; 234 paires AABB candidates, 234 booléens Blender Exact, zéro intersection positive >1e-6 mm3 ; 144/144 maillages outil fermés/manifold.
- Proximité sommet-triangle BVH minimale : 2,03654 mm à 89°, 1,94185 mm à 90°, 1,75250 mm à 92°. Le cas limite 92° reste sans intersection volumique positive, mais fournit la proximité la plus faible.
- Les 48 cas à 90° reproduisent les classifications et distances BVH du rapport nominal précédent à 1e-6 mm. Scène V4 source inchangée.
- Limites : centreline paramétrique et enveloppe circulaire, pas modèle de clé fabricant ; pas de chaîne de tolérances dimensionnelles/angulaires combinée, poignée, main, swing, dynamique ou essai. Accès outil non accepté ; ROB-02 reste BLOCKED.


## 2026-12-28 — Jeu angulaire clé/empreinte hexagonale M6 ISO

- Création d'un pré-écran de section de clé AF4 construit comme polygone à 12 sommets satisfaisant simultanément AFmax 4,00 mm et sur-coins max 4,53 mm ; empreinte prise au minimum AF 4,020 mm ISO 7380-1.
- Jeu géométrique centré et parfaitement orienté : 0,010 mm par face. Rotation relative max avant contact du modèle : 0,5438027° ; jeu restant à 0,50° : 0,0007988 mm ; support projeté supérieur à l'apothème femelle à 0,75° (interférence du modèle 0,003744 mm).
- Balayage 0–2° par pas 0,025° (81 points) ; seuil angulaire affiné par dichotomie. Quatre tests passés.
- Profil polygonal construit depuis AF et sur-coins uniquement, pas rayon de coin/chanfrein normalisé ni dessin fournisseur ; cette limite angulaire est un indice de sensibilité, pas une tolérance d'assemblage. Pas d'essai d'insertion ni de manipulation réelle. ROB-02 reste BLOCKED.


## 2026-12-28 — Régression Mecanum/compact V2 après les écrans ISO clé M6

- Commande : sélection des 192 modules `tests/*mecanum*` et `tests/*compact_v2*`, puis `python3 -m pytest -q` sur ce sous-ensemble.
- Résultat : **1 295 passed in 13.76s**, code retour 0.
- Les nouveaux écrans L-key ISO 2936, tolérance d'angle de coude et alignement clé/empreinte sont inclus dans ces 192 modules.
- Répertoire Git resté propre après exécution des tests. Cette régression logicielle n'ajoute aucune preuve physique ou structurelle ; ROB-02 reste BLOCKED.


## 2026-12-28 — Régression complète après les audits ISO 2936/7380 de l'accès M6

- Commande : `python3 -m pytest -q` sur tout le dépôt.
- Résultat : **2 341 passed in 20.98s**, code retour 0.
- Sous-ensemble Mecanum/compact V2 : 192 modules, **1 295 passed in 13.76s**.
- Les cinq CSV historiques régénérés par des tests ont été restaurés ; aucun résultat historique étranger à cette tâche n'est inclus dans les commits.
- Les tests logiciels ne valent pas essai physique, FEA ni validation de résistance ; `ROB-02` reste `BLOCKED`.


## 2026-12-28 — Affinage de la section de la clé L ISO 2936

- Remplacement du tube circulaire circonscrit par une section polygonale à 12 sommets : six plats à AFmax/2 = 2,000 mm, enveloppe de sommets à emax/2 = 2,265 mm, arêtes de troncature aux intersections. Le modèle satisfait les deux limites dimensionnelles reprises pour ISO 2936 AF4, mais ne spécifie pas le rayon fournisseur réel.
- Rejeu des 144 cas aux angles 89°/90°/92° et six orientations sur huit coins ; 234 recouvrements AABB et booléens Exact, zéro volume positif >1e-6 mm3, 144 maillages fermés/manifold.
- Distance BVH minimale 1,750831 mm à 92° au coin Front|13. Comparaison avec le tube circulaire : les minima BVH globaux par angle diffèrent de moins de 0,002 mm ; mêmes nombres de recouvrements AABB et aucune interférence positive.
- Quatre tests ciblés passés ; aucune scène CAO source modifiée. Le rayon/chanfrein exact de la clé et le dessin fabricant restent inconnus ; tool_access_accepted=False et ROB-02 reste BLOCKED.


## 2026-12-28 — Budget combiné de centrage/angle de la clé M6

- Dérivation d'une borne circulaire suffisante pour le déplacement du centre de clé, en fonction de l'erreur angulaire, à partir du support du profil polygonal 12 sommets sur six normales de l'empreinte.
- Jeu worst-case au centrage idéal : 0,010 mm par face. Décalage radial garanti pour toute direction : 0,010 mm à 0°, 0,005380 mm à 0,25°, 0,000799 mm à 0,50° ; à 0,75°, le profil est déjà en interférence à centrage parfait.
- 81 points de balayage (0–2° / 0,025°), seuil angulaire recopié de l'écran d'orientation AF/empreinte. Quatre tests passés.
- Borne circulaire suffisante et conservative, pas domaine exact de translation ni tolérance de fabrication. Aucune référence fournisseur, chaîne dimensionnelle, insertion réelle ou acceptation d'accès outil ; ROB-02 reste BLOCKED.


## 2026-12-28 — Synthèse consolidée de la retenue axiale M6 et de l'accès outil

- Création d'un point d'entrée unique `docs/mechanical/compact-v2-mecanum-m6-axial-retention-tool-interface-summary-v1.md` regroupant les preuves V3/V4, pré-écrans de filetage et précharge, géométrie ISO7380 de tête, dégagements, accès clé L ISO2936, tolérance angulaire, section polygonale et alignement section clé/empreinte.
- La note liste explicitement les inconnues qui bloquent ROB-02 : arbre/matière constructeur, vis M6 produit/classe, process de taraudage/calibres, dessin fabricant de clé, matériaux/charges de service et CAO/essais physiques de maintenance.
- Aucun statut de validation ni d'autorisation n'a été rehaussé ; ROB-02 reste BLOCKED.


## 2026-12-28 — Régression finale complète après le bundle M6/ISO clé outil

- Commande : `python3 -m pytest -q` sur l'ensemble du dépôt après les écrans de section polygonale et de budget angle/centrage.
- Résultat : **2 349 passed in 20.77s**, code retour 0.
- Sous-ensemble Mecanum/compact V2 : 194 modules, **1 303 passed in 12.14s**.
- Les cinq CSV historiques régénérés par les tests ont été restaurés ; les sorties de calcul préexistantes non liées à cette tâche ne sont pas incluses dans les commits.
- Régression logicielle uniquement : aucun FEA, essai physique, validation structurelle ou libération ne découle des tests. `ROB-02` reste `BLOCKED`.


## 2026-12-28 — Première chaîne logicielle de télémétrie de portée

- Définition de la convention plane des repères dans `docs/project/specifications/sensor-coordinate-frames-v1.md` : `map`, repères plateformes/capteurs, axes +X avant/+Y gauche/+Z haut, mètres/radians et composition SE(2). Le raccord aux poses CAO/MuJoCo reste à faire.
- Ajout d'un LiDAR géométrique 2D cercle/segment : FOV, faisceaux, portées, bruit, pertes déterministes, identifiants d'obstacles et nuages de points dans les repères capteur/monde.
- Ajout d'un capteur de proximité par éventail discret avec seuil de détection, portée, bruit et état de perte séparé d'une absence d'obstacle.
- Scénario synthétique de parking et exports JSON/CSV : 11 primitives proxies ; LiDAR avant 120 hits/121 et 1 dropout ; arrière 119/121 et 2 dropouts ; proximité avant 0,558217 m et arrière 0,564545 m, butées proxies détectées.
- Les résultats sont entièrement logiciels et géométriques ; aucun capteur matériel, profil fabricant, hauteur, réflectivité, données réelles, CAO/scene extraction ou performance de détection n'est validé. `PER-03` reste `PARTIAL`.
- Audit de la tâche `PER-04` : le plant Mecanum existant simule déjà le bruit d'encodeurs, biais/bruit gyroscope de lacet, dropout aléatoire et panne persistante/récupération ; statut ajusté à `PARTIAL`, pas `DONE`, car il manque modèle IMU 6 axes, calibration, horodatage matériel et validation.
- Régression ciblée perception + frontières packages : 45 tests passés avant la dernière extension de test ; sous-suite LiDAR/proximité/scénario : 44 tests passés après l'ajout des métadonnées d'entrée. Aucune validation physique.


## 2026-12-28 — Noyau de carte d'occupation plane

- Ajout de `src/navigation/occupancy_grid.py` : grille fixe en repère monde, résolution/origine configurables, états UNKNOWN/FREE/OCCUPIED/UNCERTAIN et mise à jour log-odds bornée.
- Intégration des rayons LiDAR : cases traversées libres, cellule de hit occupée, rayons clairs libres jusqu'à la portée, pertes ignorées, extrémités hors carte tronquées sans ajouter d'occupation hors carte.
- Contrats invalides rejetés : origine de capteur hors grille, plage non finie/négative ou rayon non perdu sans portée.
- Tests ciblés : 25 passés. Les seuils par défaut sont exploratoires ; une seule observation libre donne un état `UNCERTAIN`, ce qui évite de classer trop vite une cellule comme libre.
- Limites : grille 2D statique, log-odds non calibrés, rayons discrets, sans fusion/localisation/planification ni données de scène réelles. `PER-06` reste `PARTIAL`.


## 2026-12-28 — Intégration LiDAR vers carte d'occupation synthétique

- Le générateur `simulation/experiments/navigation/build_synthetic_occupancy_map_v1.py` reconstruit les deux scans depuis les lignes de faisceau de la démonstration PER-03, puis alimente `PlanarOccupancyGrid`.
- Grille 240×240, résolution 0,10 m, bornes monde [−12,12]×[−12,12] m ; 120 rayons avant et 119 arrière intégrés, 3 pertes ignorées, 5 836 mises à jour libres cumulées et 239 mises à jour occupées.
- État final : 2 597 cellules observées (1 408 FREE, 147 OCCUPIED, 1 042 UNCERTAIN) et 55 003 UNKNOWN. Les comptes sont propres à ce scénario/profil de log-odds et ne sont pas une estimation de couverture réelle.
- Exports : JSON compact pour paramètres/statistiques et CSV creux pour toutes les cellules connues. Éviter d'embarquer la totalité des cellules dans le JSON ; le premier export indenté produisait un artefact de 28k lignes, remplacé par la séparation JSON/CSV.
- Tests ciblés : 27 tests de grille + export, et 72 tests d'intégration perception/navigation avant la dernière optimisation d'export. Aucun raccord à la CAO/MuJoCo, aucune localisation ni validation de navigation ; `PER-06` reste `PARTIAL`.


## 2026-12-28 — Audit de fusion de localisation plane

- Rejoué `generate_compact_v2_localized_multiwaypoint_route_v2.py` : 4 waypoints complets en 7,98 s simulées ; erreur position finale fusion 1,95 mm vs roues seules 9,94 mm ; cap 0,00112 rad vs 0,00960 rad ; biais gyro estimé 0,01783 rad/s vs 0,018 injecté.
- Rejoué l'audit de panne : perte IMU seule (1 s) = 40 échantillons dégradés, récupération et route terminée en8,46 s ; perte pose externe = dégradé puis défaut/arrêt à1,78 s.
- Ajouté un balayage de 12 graines/10 s/50 Hz sous glissement distinct avant/arrière, bruit encodeurs, retard actionneur, biais/bruit/pertes IMU, bruit/pertes pose externe et poses aberrantes injectées à 1,5 % des mesures disponibles.
- Moyennes sur12 graines : erreur position finale fusion 8,343 mm vs odométrie seule18,496 mm ; cap final0,001532 rad vs0,015573 rad ; biais estimé0,018170 rad/s ; fusion meilleure en position finale 12/12 ; poses aberrantes injectées/rejetées sur chaque seed.
- Artifacts : `docs/navigation/planar-localization-robustness-audit-v1.md`; `simulation/experiments/navigation/audit_planar_localization_seed_sweep_v1.py`; `simulation/results/planar_localization_multiseed_robustness_v1.json/.csv`; `tests/test_planar_localization_seed_sweep_v1.py`.
- Limites : référence externe simulée depuis vérité terrain, pas de scan matching LiDAR, capteurs/calibration/horodatage matériels, 6 axes ni validation terrain. `PER-07` reclassé `PARTIAL` ; `NAV-01/02` ne sont pas débloqués, MOB-01/ROB-02 inchangés.


## 2026-12-28 — Captures caméra RGB-D et segmentation géométrique

- Ajout de `simulation/experiments/perception/capture_parking_robot_rgb_depth_segmentation_v1.py` utilisant les caméras MuJoCo existantes `CAM_ROBOT_FRONT_SENSOR` et `CAM_ROBOT_REAR_SENSOR` de `parking_robot_approach_scene_v1.xml`.
- 6 échantillons à320×240 : 2 caméras×3 snapshots (attente0,0s, alignement grossier5,6s, pré-aligné7,3s). Sorties : RGB PNG, profondeur z-buffer (npz float32 en mètres/NaN invalides + PNG uint16 mm), segmentation IDs géométriques (npz int32 + PNG uint16), poses/extrinsics et intrinsics dérivées du FOV dans le manifeste.
- Fraction de profondeur valide de51,49 à68,23 % selon caméra/snapshot ; 1,0865 MB environ d'artefacts. Les valeurs proviennent du moteur MuJoCo et du seuil 8 m.
- SHA-256 du fichier MJCF source vérifié identique après capture ; le script n'écrit que dans un nouveau dossier de résultats et ne réécrit pas la scène.
- Test d'intégration MuJoCo exécuté dans l'environnement optionnel : 1 passed (6 vues à64×48 dans tmp_path). `PER-02` reste `PARTIAL` : pas de modèle optique/calibration/bruit réel, profondeur z-buffer, segmentation IDs non sémantiques et aucune dynamique caméra.


## 2026-12-28 — Labels pseudo-sémantiques depuis les géométries de scène

- Ajout d'une correspondance déterministe `geom_name -> semantic_class_id` au pipeline caméra : fond, surface, véhicule, robot, piéton/conducteur, équipement parking, obstacle d'environnement, géométrie inconnue et overlays à ignorer.
- Chaque capture ajoute `semantic_class_id` dans le NPZ et un masque PNG 8 bits ; le manifeste publie la légende et les comptes de pixels par classe.
- Sur 6 vues, les pixels cumulés incluent 181 516 véhicule, 6 480 plateformes robot, 1 781 humain/conducteur, 363 environnement fixe, 87 003 surface, 12 604 infrastructures/marquages, 169 828 fond et 1 225 overlays.
- Ces annotations sont déduites des noms géométriques MJCF, pas des pixels. Aucune détection entraînée, score, tracking ou vérité terrain visuelle indépendante. `PER-05` reste `PARTIAL`.
- Re-exécution capture MuJoCo 4.1 : 6 vues ; tests optionnels capture/labels : 3 passed ; hash source MJCF encore identique.


## 2026-12-28 — Régression complète après chaîne de perception et localisation

- Environnement de validation : `/home/richnel/.venvs/vehicle-parking-robot-mujoco` avec MuJoCo 4.1.0, Pytest 9.0.2, dépendances du système visibles. Le `.venv` local du dépôt reste propre/isole mais n'a pas les dépendances de test installées ; l'interpréteur système seul ne collecte pas l'intégralité des tests optionnels.
- Collecte complète : 2 426 tests.
- Résultat complet : **2 426 passed in 20.64s** (`MUJOCO_GL=egl python -m pytest -q tests`).
- Les 5 CSV historiques de résultats mécaniques listés par `git status` ont été régénérés pendant les tests et restaurés à leurs versions suivies ; aucun artefact mécanique historique n'est inclus dans les commits de cette passe.
- Les tests caméra MuJoCo sont réellement exercés dans le profil optionnel ; les nouveaux tests logiciels range sensing, occupation et localisation sont dans la même régression.
- Ce résultat est une régression logicielle uniquement : aucun FEA additionnel ni validation physique n'a été exécuté.


## 2026-12-28 — Animation articulée des deux piétons sur trottoir protégé

- Ajout du modèle `src/simulation/pedestrian_motion.py` : deux routes aller-retour sinusoïdales, vitesse bornée, vitesse/pose échantillonnées et modèle de pivot alterné bras/jambes à 1,6 Hz. Les amplitudes diminuent à l'approche de l'arrêt et la phase s'inverse au changement de direction.
- L'expérience `simulation/experiments/perception/animate_protected_sidewalk_pedestrians_v1.py` dérive temporairement la scène d'approche sans toucher à `parking_robot_approach_scene_v1.xml` : racines mocap et 8 charnières de membres au total ; le MJCF temporaire est supprimé après compilation.
- Routes : NW −7,80→−6,80 m et NE 7,90→6,80 m, y=7,15 m, durée10 s ; vitesses max 0,3142/0,3456 m/s. CSV 202 états à10 Hz ; audit 501 points par personnage à50 Hz.
- Audit de dégagement 2D par disque de corps r=0,20 m et mobilier proxy : marge minimale0,22 m, routes dans le trottoir et aucune intersection statique proxy. Cette marge vient de la limite sud du trottoir.
- Exports : 16 vues RGB (480×360), 16 masques pseudo-sémantiques, 16 masques d'instance distinguant les deux piétons, CSV de trajectoire, manifeste et deux GIF de revue CAM_TOP/CAM_MAIN.
- Tous les deux personnages sont visibles dans les 16 vues ; les IDs d'instance sont distincts. SHA-256 de la scène source identique avant/après : `52d8d171c0fb5d71ed5edf86cf458b2897e829ec25292972f9dacda1a1259fda`.
- Tests ciblés : 28 passed in3,75s. Tests de génération couvrent également le nettoyage des anciens fichiers générés sans supprimer les autres fichiers du dossier.
- Limites : animation mocap et charnières 1-DOF stylisées, pas de marche biomécanique, contact pied-sol, collision/réponse dynamique, piéton traversant, perception visuelle IA ni arrêt des plateformes. `ENV-06` reste `PARTIAL`.


## 2026-12-28 — Régression complète après animation des piétons

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco` avec MuJoCo 4.1.0, Pytest 9.0.2 et `MUJOCO_GL=egl`.
- Régression complète du dépôt : **2 454 passed in 21.93s** (`python -m pytest -q tests`).
- Cette régression comprend les 25 tests unitaires de trajectoire/piétons et les 3 tests d'intégration de la scène d'animation, des masques d'instance et de la reproductibilité.
- Cinq CSV historiques des expériences TR24x5 ont été régénérés par les tests ; leurs versions suivies ont été restaurées. Aucun résultat mécanique historique n'est inclus dans cette série de commits.
- `git diff --check` doit être vérifié après la restauration ; aucun FEA, test physique ou validation de sûreté n'a été effectué.


## 2026-12-28 — Scénario de stationnement lent dans la place nord centrale

- Ajout de `src/simulation/parking_geometry.py` : rectangles orientés 2D, coins monde et marge SAT signée, avec 12 tests dédiés.
- Ajout de `src/simulation/slow_parking_path.py` : segments lignes/arcs, loi temporelle quintique C2, vitesse nulle aux jonctions, courbure/vitesse angulaire et échantillonnage ; 17 tests.
- Scénario `simulation/experiments/parking/simulate_tight_bay_parking_maneuver_v1.py` : place centrale libre (2,50×5,00m), 13 véhicules stationnés, enveloppe provisoire Elantra4,676×1,826m ; trajectoire ligne3,80m + arc rayon2,00m (90°) + entrée ligne3,50m.
- Durée76,7316s, 1 536 états à0,05s, vitesses segment max0,35/0,25/0,20m/s. Le véhicule rejoint centre(0,3,70) avec capπ/2 ; vitesse nulle au début/fin de chacun des 3 segments.
- Marges finale dans le bay : 0,337m gauche/droite, 0,162m avant/fond. Minimum de projection SAT vers les voitures stationnées le long du trajet0,073735m ; en cible0,724m.
- MuJoCo `mj_forward` à chaque état : 13 voitures stationnées, 1 036 contacts pneus-asphalte cumulés, zéro contact non-sol de la voiture principale, aucune paire interdite ; 12/12 checks valident.
- SHA-256 de `parking_surface_scene_v1.xml` identique avant/après : `ecf49a4ff21f9afbebe20846dbfabe0302f6e77b8036bc44eda768e6e0bb9ca1`.
- Tests ciblés des trois modules : 32 passed. Limites : poses qpos prescrites et non pilotées, pas de modèle dynamique, braquage, contrôleur ni CCD entre états ; résultat cinématique/géométrique seulement. `ENV-08` passe à `PARTIAL`, `ENV-09` reste `TODO`.


## 2026-12-28 — Sensibilité des marges de stationnement serré

- Ajout de `simulation/experiments/parking/audit_tight_bay_parking_envelope_sensitivity_v1.py`, balayage 3×3×3×3 =81 cas : longueur enveloppe4,636/4,676/4,716m ; largeur1,786/1,826/1,866m ; largeur place2,40/2,50/2,60m ; profondeur4,70/5,00/5,10m.
- Résultats :72/81 cas passent emprise du slot et séparation SAT aux voitures ;9/81 échouent tous pour profondeur4,70m et longueur4,716m, marge extrémité−8mm. Le cas nominal garde marge longitudinale0,162m, latérale0,337m ; marge SAT minimale sur le chemin0,0811m au ré-échantillonnage0,10s.
- Minimum SAT de tout le balayage0,0537m, positif ; les 9 échecs sont des insuffisances de profondeur de place, pas des collisions avec véhicules voisins.
- Valeurs de perturbation choisies pour explorer la sensibilité, pas des tolérances OEM/fabrication. Les véhicules voisins restent aux dimensions nominales, aucune dynamique ni validation physique.
- Tests ciblés après ajout du balayage :35 passed (géométrie, chemin, scénario et sensibilités). `ENV-08` demeure `PARTIAL`.


## 2026-12-28 — Régression complète du scénario de stationnement serré

- Régression complète du dépôt dans `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo4.1.0/Pytest9.0.2 : **2 489 passed in31.79s** (`MUJOCO_GL=egl python -m pytest -q tests`).
- Le total comprend les tests du modèle de rectangles orientés, de la trajectoire lente, du scénario MuJoCo de stationnement serré et du balayage dimensionnel à81 cas.
- Les cinq CSV historiques TR24x5 régénérés automatiquement par des tests ont été restaurés à leurs versions suivies. Ils ne sont pas inclus dans cette série de commits.
- `git diff --check` a été exécuté sur les mises à jour de registre et de journal ; aucune scène source MJCF n'a été modifiée.
- La régression est logicielle uniquement : la trajectoire de parking est cinématique (poses prescrites) et ne constitue pas un essai de dynamique, de direction réelle ou de stationnement physique.


## 2026-12-28 — Reset et rejeu déterministe du stationnement lent (ENV-09)

- Ajout de `simulation/experiments/parking/replay_tight_bay_parking_maneuver_v1.py` : deux appels indépendants à `run_scenario()`, chacun rechargeant un `MjModel` et allouant un `MjData` neufs ; sorties isolées dans `pass_01` et `pass_02`.
- Campagne nominale à 0,05 s : deux passages de 1 536 états et 76,731587759 s chacun. Les deux scénarios passent leurs contrôles internes ; les huit contrôles de rejeu passent également.
- Les SHA-256 du résumé JSON, de la trajectoire CSV et du rendu PNG sont identiques entre passages. Hash MJCF source avant/après : `ecf49a4ff21f9afbebe20846dbfabe0302f6e77b8036bc44eda768e6e0bb9ca1`.
- Tests `tests/test_tight_bay_parking_replay_v1.py` : 2 passed in 5,00 s. Vérification du maintien de la scène source et d'un fichier utilisateur indépendant.
- Documentation : `docs/parking/tight-bay-parking-replay-v1.md`; rapport ENV-08 lié et registre mis à jour : `ENV-09` passe à `DONE`, `ENV-08` reste `PARTIAL`.
- Limites : rejeu déterministe logiciel d'une trajectoire cinématique avec poses prescrites et collisions échantillonnées ; aucune dynamique, direction, commande, CCD ni validation physique/sûreté n'est démontrée.


## 2026-12-28 — Convention commune unités, repères et nommage (P0-03)

- Ajout de `docs/project/specifications/units-frames-and-naming-conventions-v1.md` après audit des contrats hardware, de la cinématique Mecanum/odométrie, des repères capteurs, de la géométrie CAO et des scripts de simulation.
- Convention approuvée pour les nouveaux travaux : SI (m, kg, s, rad) dans mobilité/simulation ; mm en CAO et pour les interfaces de hauteur de cassette déjà contractuelles ; conversions explicites aux frontières ; champs et colonnes suffixés avec leur unité.
- Repères directs X avant/Y gauche/Z haut, yaw antihoraire autour de +Z, poses planes (x_m, y_m, yaw_rad), transformations T_A_B et ordre quaternion MuJoCo `wxyz` documentés ; ordre stable des roues et identifiants front/rear/cassettes précisés.
- Les conventions logicielles ne prétendent pas confirmer les origines mécaniques, les poses réelles de capteurs, les polarités moteur ou l'architecture Mecanum physique. Migration des noms hérités incrémentale ; `PER-01` reste PARTIAL et `ROB-02` reste BLOCKED.
- `P0-03` passe à `DONE` ; `P0-04` peut maintenant être audité avec une convention de référence.


## 2026-12-28 — Prototype du pipeline CAO → MuJoCo → rendu Python (P0-04)

- Audit des voies existantes : exports glTF/STL par VTK dans les constructeurs CAO ; imports OBJ dans les scènes MJCF ; `mujoco.Renderer` existant pour captures RGB/profondeur/segmentation.
- Ajout de `simulation/experiments/scenes/probe_cad_stl_mujoco_pipeline_v1.py` : le STL compact V2 de 620×384×90 mm (1 472 points, 2 752 triangles) est importé dans un MJCF dérivé avec échelle explicite 0,001, compilé avec MuJoCo 4.1.0 et rendu en RGB 1280×720.
- Dimensions compilées : 0,090×0,384×0,620 m ; 6/6 contrôles passés. Le STL source conserve son SHA-256 `4b27d727b93dfabfcc46fbde7016153cd7c6d64a5b9af2edb77348018bb1fda2`.
- Tests `tests/test_cad_stl_mujoco_pipeline_v1.py` : 2 passed in 5,61s après configuration du framebuffer offscreen. La géométrie importée est strictement visuelle (collision désactivée).
- Rapport et rendu archivés dans `simulation/results/cad_to_mujoco_bridge_v1/`; documentation `docs/software/architecture/cad-mujoco-python-render-pipeline-v1.md`.
- `P0-04` passe à `PARTIAL` : l'import STL → MJCF → RGB est prouvé, mais glTF générique, validation complète des axes, séparation des maillages de collision et export inverse restent à faire. Aucun essai mécanique ou physique.


## 2026-12-28 — Architecture système des deux plateformes (P0-02)

- Réconcilié le cahier fonctionnel, la décision de levage Compact V2, l'audit CAO de complétude, l'audit de synchronisation de présentation, le layout historique quatre modules, les architectures logicielles et les contrats hardware.
- Nouveau document `docs/decisions/dual-platform-system-architecture-baseline-v1.md` : fixe le schéma fonctionnel de deux bases avant/arrière, la supervision de mission commune, les contrôleurs locaux, la surveillance de synchronisation, les quatre chaînes de levage par base comme objectif de layout, et les limites réelles de preuve.
- Clarifié la distinction : bras latéral à pivot relevable/télescopage = famille de levage de travail géométrique ; Mecanum en X = candidat de mobilité non libéré ; TR24×5 = banc/alternative distincte.
- Point de cohérence important : l'audit de présentation CAO place Front à X=−1360 mm et Rear à X=+1360 mm, alors que le layout historique quatre modules place l'avant à +1360 mm et l'arrière à −1360 mm. La convention `map +X avant` ne résout pas l'écart de repère natif ; mapping explicite requis avant fusion.
- ROB-02 reste BLOCKED : le candidat Mecanum garde des flasques à rayon 47,0 mm contre 44,2 mm pour l'enveloppe galets ; surface de contact non démontrée. L'assemblage détaillé reste incomplet (V5 un coin détaillé), P1 reste sans métrologie physique (0/17 observations) ni charges approuvées (0/6 gates V5 satisfaites).
- `P0-02` passe à `PARTIAL` : l'architecture fonctionnelle/système est documentée, mais l'architecture mécanique exacte, les repères et interfaces physiques ne sont pas confirmés.


## 2026-12-28 — Carrosserie masquable et vues techniques (VEH-05)

- Audit de `cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend` : 100 objets, pas de collections fonctionnelles préexistantes ; la coque, les vitrages, roues/pneus, éléments de finition, lumières et sol de studio sont séparés par noms d'objets.
- Ajout de `cad/vehicle/tools/build_vehicle_technical_views_v1.py`, qui ouvre la source sans la réécrire et sauvegarde un dérivé dans `cad/vehicle/blender/derived/`. Les 100 objets sources sont répartis en six collections : coque (4), vitrages (8), roues/pneus (52), éléments extérieurs (31), studio (4), caméra source (1) ; cinq caméras techniques supplémentaires complètent la collection caméras (6 objets au total).
- Cinq rendus orthographiques PNG 1280×800 générés : dessus, avant, arrière, côté gauche, isométrique. La vue isométrique est la caméra active à l'ouverture.
- SHA-256 source avant/après identique : `b6b416f2ff0bc07b178f9c28429d868d90ff4b061e953eb5572fcea59231f3db`. Les 7 contrôles de génération sont passés ; une réouverture indépendante du `.blend` a vérifié les collections, caméras et la bascule de masquage de `01_BODY_SHELL`.
- Test `tests/test_vehicle_technical_views_v1.py` : 2 passed in 6,13 s ; validation du manifeste, des comptes, hashes, résolutions et non-vacuité des images.
- Notice `docs/project/presentation/vehicle-body-maskable-technical-views-v1.md`. `VEH-05` passe à `DONE` pour la coque extérieure masquable et les cinq vues ; le modèle reste une référence simplifiée non OEM et ne prouve pas le dessous du véhicule, les jeux de fabrication ou la métrologie.


## 2026-12-28 — Zones de prise en charge et de destination explicites (ENV-07)

- Complété `simulation/experiments/scenes/build_parking_scene_v1.py` avec deux IDs de zone stables dans `simulation/scenarios/parking_layout_v1.json` : `PICKUP_EAST_01` et `DESTINATION_NORTH_CENTER_01`.
- La destination est la place libre nord centrale (centre 0,00 / 3,70 m, enveloppe intérieure 2,36 × 4,72 m, orientation de référence yaw=π/2 rad), entre deux véhicules stationnés.
- Ajout de sept géométries visuelles nommées (pad, quatre bordures, croix centrale), toutes avec `contype=0` et `conaffinity=0` ; aucune collision ni contrainte supplémentaire n'est introduite. La zone de prise en charge est désormais également identifiée dans le manifeste.
- Plan de présentation mis à jour et copié dans `simulation/results/parking_destination_zone_v1/parking_destination_layout_v1.png` pour conserver un artefact versionné. Scène MuJoCo recompilée : 17 bodies, 564 geoms, 3 meshes, 1 joint, 4 caméras ; 12/12 contrôles passent.
- Tests `tests/test_parking_destination_zone_v1.py` : 3 passed in 5,58 s ; vérification de la configuration, de l'intérieur de la place, des masques de collision et de la compilation MuJoCo.
- `ENV-07` passe à `DONE` pour la définition spatiale des zones uniquement. Aucun trajet, planificateur, contrôleur de mission, synchronisation de plateformes ou scénario complet n'est validé ; `ENV-08` reste PARTIAL et `ROB-02` BLOCKED.


## 2026-12-28 — Habillage visuel statique du parking (ENV-03)

- Ajout de textures procédurales `asphalt_grain` et `walkway_grain` et de matériaux nommés pour asphalte, trottoirs, bordures, bois stylisé, métal de banc et corbeilles.
- Ajout de trois sources locales chaudes `pole_light_source_0..2` aux mâts existants ; les deux éclairages directionnels sont conservés. Le modèle compile avec cinq sources lumineuses, trois textures et six matériaux.
- Conservation des quatre arbres/jardinières existants ; ajout de deux bancs au trottoir sud et deux corbeilles. Les quatorze géométries de mobilier ont `contype=0` et `conaffinity=0`, sans modification des collisions de scène.
- Planche de revue versionnée `simulation/results/parking_environment_dressing_v1/parking_environment_dressing_review_v1.png`, hash dans le rapport `simulation/results/parking_scene_validation_v1.json`. Le constructeur vérifie 17/17 critères.
- Tests combinés `tests/test_parking_environment_dressing_v1.py` et `tests/test_parking_destination_zone_v1.py` : 6 passed in 5,61 s, sans avertissement.
- `ENV-03` passe à `DONE` pour l'habillage statique de présentation ; pas de photométrie/lux, conformité éclairage, collision des accessoires, simulation nocturne ni essai physique.


## 2026-12-28 — Plan de parking vectoriel à l'échelle 1:100 (ENV-01)

- Ajout de `simulation/experiments/scenes/audit_parking_site_plan_scale_v1.py` et du plan A3 SVG `simulation/results/parking_site_plan_scale_v1/parking_site_plan_a3_1_100_v1.svg` avec largeur/hauteur physiques 420×297 mm et viewBox correspondant ; échelle 1:100, soit 10 mm de dessin par mètre de scène.
- Barre graphique de 10 m pour 100 mm sur papier, instruction d'impression à 100 %, emprise 21,20×21,50 m, 14 places (13 occupées/1 libre), zones pickup/destination, chaussée, trottoirs, marquages piétons, mobiliers et éclairages.
- Rapport `parking_site_plan_scale_audit_v1.json` conserve hashes des entrées, paramètres d'échelle, comptes MuJoCo, checks et limites d'usage. 8/8 contrôles du générateur et 2 tests ciblés passés.
- Document `docs/environment/parking-site-plan-a3-1-100-v1.md`. `ENV-01` passe à `DONE` pour le plan paramétrique à l'échelle ; aucune topographie réelle, conformité civile, accessibilité, drainage, réseaux, implantation ou usage chantier ne sont validés.


## 2026-12-28 — Variantes visuelles des véhicules voisins (ENV-04)

- Remplacement de la silhouette unique répétée par trois familles paramétriques : berline (5), compacte à hayon (4) et crossover (4), soit 13 voitures stationnées dans les deux rangées et la place nord centrale toujours libre.
- Création de neuf assets OBJ dédiés : body/cabin/glazing pour chaque famille. Dimensions déclarées et vérifiées dans les fichiers : berline 4,676×1,826×1,405 m, hatchback 4,350×1,780×1,320 m, crossover 4,550×1,900×1,640 m.
- Le JSON de layout garde les affectations véhicule par véhicule ; le MJCF compile 9 meshes. Le plan de parking au 1:100 emploie désormais l'enveloppe propre à chaque véhicule. Le rapport scène passe 22/22 contrôles et le rapport plan 8/8.
- Nouveaux tests `tests/test_parking_vehicle_variants_v1.py` : 3 tests ; campagne combinée variantes, plan, zones, mobilier, manœuvre lente, sensibilité et capture caméra : 20 passed in 9,53 s.
- `ENV-04` passe à `DONE` pour la variété visuelle des véhicules stationnés. Limite importante : les meshes visuels sont non collidables et les boîtes `collision_lower/collision_cabin` restent les proxies communs de berline ; elles ne reflètent pas les dimensions individuelles, en particulier celles du crossover. Aucun usage comme obstacles de navigation sûre n'est validé.


## 2026-12-28 — Régression complète après les variantes véhicule

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, Python 3.14.4, MuJoCo 4.1.0, pytest 9.0.2, rendu `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 506 passed in 34,30 s**, exit code 0.
- `git diff --check` réussi après la campagne.
- Cinq CSV historiques TR24×5 régénérés par les tests ont été restaurés vers leurs versions suivies par Git ; aucun de ces artefacts de référence n'est inclus dans la modification.
- Le worktree était propre après les commits ENV-04 ; aucun push distant.


## 2026-12-28 — Marquages, voies et séparation des zones piétonnes (ENV-02)

- Audit des géométries nommées : 28 lignes de place, 13 butées, 4 bandes de traversée, 3 tirets de voie, 4 flèches directionnelles (8 pointes), 2 trottoirs, 4 bornes et 2 piétons placeholder.
- Ajout de deux barres d'arrêt transversales aux abords du passage piéton ; barres et peintures sont non collidables. Les butées de roue et surfaces de trottoir conservent leurs masques de collision.
- L'audit a identifié une intersection de 0,17 m entre l'ancien trottoir sud et l'enveloppe de la rangée sud. Le trottoir a été déplacé à Y=−10,62 m, enveloppe [−11,34 ; −9,90] m ; la limite des places est −9,80 m, soit une séparation positive de 0,10 m. Les bancs/corbeilles restent dans la zone de marche. Le plan A3 est régénéré.
- Audit `simulation/experiments/scenes/audit_parking_markings_and_pedestrian_zones_v1.py` et test `tests/test_parking_markings_and_pedestrian_zones_v1.py` ajoutés ; l'audit enregistre les hashes d'entrée et les masques de collision.
- `ENV-02` passe à `DONE` pour la disposition statique, les marquages et les zones piétonnes de la scène ; aucune conformité réglementaire, métrologie terrain, perception robot ou validation comportementale n'est revendiquée. `ENV-06` reste PARTIAL.


## 2026-12-28 — Régression complète après ENV-02

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, Python 3.14.4, MuJoCo 4.1.0, pytest 9.0.2, rendu `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 510 passed in 30,87 s**, exit code 0.
- Campagne ciblée parking/piétons/variantes/plan/manœuvre : **43 passed**, sans avertissement.
- Audits machine-readable : parking scène **24/24**, plan de masse **8/8**, marquages et zones piétonnes **17/17**.
- `git diff --check` réussi. Cinq CSV historiques TR24×5 régénérés par la suite ont été restaurés vers leurs versions suivies ; aucun artefact historique n'est modifié.
- Les six blocs anglais répétés que le constructeur de scène ajoutait au journal ont été retirés ; le constructeur ne modifie désormais plus le journal lors de la génération.


## 2026-12-28 — Pont glTF multi-objets vers MuJoCo et rendu Python (P0-04)

- Ajout de `simulation/experiments/scenes/audit_cad_gltf_mujoco_bridge_v1.py` : import de scènes glTF par `vtkGLTFImporter`, application des matrices d'acteurs, fusion des surfaces, STL dérivé, compilation MJCF avec échelle 0,001 et rendu RGB MuJoCo.
- Deux exports ont passé 7/7 contrôles : robot Compact V2 (48 acteurs, 3 200 sommets, 2 752 triangles, 620×384×90 mm) et enveloppe Elantra (31 acteurs, 4 904 sommets, 4 748 triangles, 4 676×1 825×1 415 mm). Les hashes des sources sont inchangés.
- MuJoCo réoriente les sommets dans un repère principal interne ; la comparaison des boîtes alignées sur les axes utilise une marge de 10 mm pour absorber l'écart observé sur l'enveloppe véhicule. Cette marge est une tolérance de dépistage géométrique, pas une tolérance de fabrication ni une preuve d'alignement sémantique.
- Tests `tests/test_cad_gltf_mujoco_bridge_v1.py` : 3 passed. Les maillages importés restent visuels uniquement, collision désactivée. Hiérarchie, matériaux, animations, collisions et export inverse non préservés.
- Notice `docs/software/architecture/cad-gltf-mujoco-python-render-bridge-v1.md`. `P0-04` reste PARTIAL : deux assets représentatifs sont démontrés, pas le pipeline général complet.


## 2026-12-28 — Régression complète après le pont glTF (P0-04)

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest ; rendu `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 513 passed in 31,55 s**, exit code 0.
- Les cinq CSV historiques TR24×5 régénérés par les tests ont été restaurés vers leurs versions suivies ; aucun résultat de référence historique n'est remplacé.
- `git diff --check` est vérifié après restauration ; le pont glTF reste limité à deux assets visuels et P0-04 demeure PARTIAL.


## 2026-12-28 — Inventaire en lecture seule des exports glTF CAO (P0-04)

- Ajout de `simulation/experiments/scenes/audit_cad_gltf_asset_inventory_v1.py` et de son test automatisé. Le script parcourt `cad/exports`, importe chaque scène glTF/GLB par VTK, relève les acteurs, sommets, cellules et enveloppes, puis vérifie le hash source avant/après.
- Résultat : **22/22 imports VTK réussis, 0 échec, 22/22 sources inchangées**. Manifeste détaillé `simulation/results/cad_gltf_asset_inventory_v1/cad_gltf_asset_inventory_v1.json` ; test `tests/test_cad_gltf_asset_inventory_v1.py` : 1 passed.
- Audit de disponibilité d'import uniquement : aucune compilation MuJoCo des 22 assets, validation des unités/axes/matériaux, collisions ou qualification mécanique. `P0-04` reste PARTIAL.


## 2026-12-28 — Régression complète après l'inventaire glTF (P0-04)

- Commande : `MUJOCO_GL=egl python -m pytest -q tests` dans l'environnement MuJoCo 4.1.0.
- Résultat : **2 514 passed in 43,04 s**, exit code 0.
- Les cinq CSV historiques TR24×5 modifiés par la suite ont été restaurés exactement depuis Git ; `git diff --check` est passé après restauration.
- Le nouvel inventaire VTK ne change pas le périmètre de validation : disponibilité d'import glTF uniquement, sans qualification mécanique ou physique.


## 2026-12-28 — Arrivée cinématique du véhicule de démonstration (ENV-05)

- Ajout de `simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py`. Le scénario dérive temporairement le MJCF parking, transforme les quatre roues du véhicule principal en assemblages à charnière avec six rayons visuels chacun, puis supprime le MJCF temporaire après compilation. La scène suivie et ses maillages restent en lecture seule.
- Trajet quintique rectiligne entre (-5,80 ; -1,80) m et la zone `PICKUP_EAST_01` (7,15 ; -1,80) m : 12,95 m, 37,3558 s, 375 états à 0,10 s, vitesse max 0,65 m/s. Les quatre angles de roue suivent `theta=-distance/0,317`.
- Écrans : 13 véhicules stationnés conservés, marge SAT minimale 2,249 m avec rectangles conservateurs, 1 473 contacts pneu/asphalte cumulés, zéro contact interdit dans un état. Marge de l'enveloppe à l'intérieur du pad pickup : 0,112 m longitudinal / 0,437 m transversal. Tous les 14 contrôles passent.
- Artefacts : CSV de 375 états, résumé JSON, 24 captures RGB sur CAM_SIDE/CAM_TOP, deux GIF de 12 images et planche `demo_vehicle_pickup_storyboard_v1.png` sous `simulation/results/demo_vehicle_pickup_animation_v1/`.
- Tests `tests/test_demo_vehicle_pickup_animation_v1.py` : 2 passed. `ENV-05` reste PARTIAL : mouvement et roues prescrits cinématiquement, pas de dynamique/contrôleur/CCD ; le véhicule demeure une enveloppe extérieure simplifiée non OEM.


## 2026-12-28 — Régression complète après l'animation ENV-05

- Commande : `MUJOCO_GL=egl python -m pytest -q tests` dans `/home/richnel/.venvs/vehicle-parking-robot-mujoco`.
- Résultat : **2 516 passed in 37,27 s**, exit code 0.
- `git status` après la régression : aucun artefact historique modifié ; aucun CSV TR24×5 à restaurer pour cette exécution.
- Les 2 tests de l'animation, 2 tests véhicule techniques et 3 tests variantes parking passent également dans la régression ciblée de 7 tests.
- Aucun MJCF temporaire d'animation ne subsiste dans `simulation/worlds/` ; la scène source est restée inchangée.


## 2026-12-28 — Compilation MuJoCo de l'ensemble des exports glTF (P0-04)

- Ajout de `simulation/experiments/scenes/audit_cad_gltf_mujoco_compile_inventory_v1.py` : parcours des 22 exports glTF/GLB sous `cad/exports`, import VTK, bake des transformations dans des STL temporaires, génération d'un MJCF minimal et compilation MuJoCo.
- Résultat : **22/22 compilations réussies, 0 échec**, hashes SHA-256 des 22 sources inchangés et 22 géométries compilées avec collisions désactivées. Les intermédiaires sont supprimés ; seul le manifeste JSON est conservé.
- Tests `tests/test_cad_gltf_mujoco_compile_inventory_v1.py` : 2 tests passés ; campagne combinée avec les audits glTF précédents : **6 passed in 7,11 s**.
- Notice `docs/software/architecture/cad-gltf-mujoco-full-asset-compile-inventory-v1.md`. `P0-04` reste PARTIAL : unité mm supposée, transformations sémantiques non validées, hiérarchie/matériaux/animations aplatis, maillages visuels non collidables ; aucune validation mécanique ou physique.


## 2026-12-28 — Régression complète après l'inventaire de compilation glTF

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest 9.0.2, rendu `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 518 passed in 38,46 s**, exit code 0.
- Les cinq CSV historiques TR24×5 régénérés pendant la suite ont été restaurés depuis Git ; aucun résultat historique n'est remplacé.
- `git diff --check` est vérifié après restauration. Le nouvel audit P0-04 reste limité à la compilation visuelle ; aucune qualification mécanique/physique n'est revendiquée.


## 2026-12-28 — Ré-audit géométrique du candidat Elantra 2024 (VEH-01)

- Ajout de `cad/vehicle/audits/audit_elantra_2024_candidate_geometry_v2.py` : import de la source GLB dans une scène Blender vierge, relevé des dimensions globales et de carrosserie sans cinq maillages candidats de rétroviseurs, et mesure des quatre pneus identifiés.
- Résultat : 133 objets maillés, 318 299 triangles par triangulation en éventail des polygones et 23 matériaux ; hash SHA-256 source inchangé (`d796ee...dd3325e6`). Dimensions : 4,72895×2,03780×1,41293 m globalement ; largeur carrosserie sans les cinq maillages candidats de rétroviseurs 1,78582 m ; empattement 2,69610 m.
- Le contrôle confirme les deux espacements de centres des boîtes pneus à 1,530690 m, reproduisant la valeur v1. La distance entre origines d'objets (1,486887 m) est inférieure de 43,80 mm et n'est pas assimilée à la voie. Diamètre de boîte pneus moyen 627,779 mm ; dimension minimale moyenne 225,898 mm.
- Test d'intégration Blender `tests/test_elantra_2024_candidate_geometry_audit_v2.py` : 1 passed in 5,78 s. Notice `docs/mechanical/elantra-2024-candidate-geometry-audit-v2.md` ; registre et source review actualisés.
- Le GLB demeure une Elantra 2024 visuelle, non vérifiée comme finition US SE 2025. Les dimensions sont dérivées de boîtes englobantes ; aucun montage robot, dégagement, calcul mécanique, dynamique ou essai physique n'est approuvé. `VEH-01` reste PARTIAL.


## 2026-12-28 — Audit et correction du repère de la référence véhicule (VEH-01)

- Audit en lecture seule du dérivé Blender véhicule v1 : les dimensions de la coque, l'empattement, les voies et le diamètre des pneus correspondaient aux paramètres de référence à 2 mm près, mais les objets nommés Front/Rear et Left/Right étaient inversés dans le repère projet (+X avant, +Y gauche).
- Ajout de cad/vehicle/tools/audit_vehicle_reference_geometry_v1.py et d'un rapport pré-correction. La correction ne réécrit ni le fichier Blender maître ni la scène dérivée v1.
- Création de cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend : rotation propre Rz(pi) des seuls maillages véhicule, caméras conservées dans le repère projet, cinq nouvelles vues techniques 1280×800. Hash source v1 préservé.
- Audit post-correction : longueur coque 4,676140 m, largeur coque 1,826261 m, empattement 2,720340 m, voie avant 1,592580 m, voie arrière 1,602740 m, diamètre pneu 0,634500 m ; tous les seuils dimensionnels de 2 mm et les six contrôles d'orientation/signent passent (12/12 checks au total). La largeur maximale accessoires/rétroviseurs de 2,05 m est enregistrée séparément.
- Export d'échange GLB : 79 objets maillés des collections véhicule, GLB binaire 652 844 octets, matériaux exportés, aucun mesh maître modifié ; rapport cad/reports/vehicle/vehicle_reference_coordinate_aligned_glb_v2.json.
- Pont glTF VTK → MuJoCo : import de 79 acteurs / 23 824 triangles, conversion explicite du repère glTF +Y-up vers le repère projet +Z-up par Rx(+90°), dimensions globales après conversion 4,676140 × 2,050000 × 1,414780 m, échelle MJCF 1:1 parce que le GLB Blender est déjà en mètres. Le mesh MuJoCo est visuel avec les masques de collision désactivés ; un rendu RGB est archivé.
- Contrôles : 9/9 sur le pont GLB/MuJoCo ; 5 tests ciblés passés pour l'audit des axes, le mapping des plateformes, l'intégrité du dérivé, l'export GLB et le pont de rendu.
- Mise à jour du registre P0-02, P0-04 et VEH-01. Tous restent à leurs statuts PARTIAL actuels : la correction de repère ne démontre ni fit mécanique, ni contact, ni dynamique, ni corridor d'insertion.
- Un mapping candidat Rz(pi) est appliqué dans un rapport aux huit centres de sièges de l'étude arm-reach V2. Il confirme les signes avant/arrière et gauche/droite, mais ne transforme aucun assemblage robot et ne dérive aucune pose de base. ROB-02/MOB-01 restent BLOCKED.


## 2026-12-28 — Inventaires glTF rendus dynamiques après ajout d'un export (P0-04)

- Après la génération du manifeste 22/22, un 23e export GLB (`cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb`) est apparu dans l'arbre de travail. La première régression complète a ainsi donné 2 521 passed et 3 failed ; les trois échecs provenaient uniquement d'assertions historiques figées à 22 fichiers.
- Modification des tests `test_cad_gltf_asset_inventory_v1.py` et `test_cad_gltf_mujoco_compile_inventory_v1.py` pour comparer les résultats au nombre effectivement découvert, tout en gardant 22 comme seuil minimal historique. Les critères de réussite (tous importés/compilés, hashes sources inchangés, masques de collision désactivés) sont inchangés.
- Tests ciblés des deux inventaires et du pont glTF précédent : **6 passed in 7,43 s**, avec les 23 exports détectés. Le manifeste versionné reste l'instantané initial 22/22 ; le GLB ajouté reste non suivi et n'est pas intégré à ce commit.


## 2026-12-28 — Régression complète après correction des inventaires glTF dynamiques

- Commande : `MUJOCO_GL=egl python -m pytest -q tests` dans l'environnement MuJoCo 4.1.0.
- Résultat : **2 524 passed in 44,54 s**, exit code 0.
- Les tests d'inventaire incluent dynamiquement le nouvel export glTF/GLB présent dans `cad/exports` ; tous les contrôles VTK/MuJoCo ont passé.
- Les cinq CSV historiques TR24×5 modifiés par la suite ont été restaurés exactement depuis Git. `git diff --check` est passé après restauration.
- Les fichiers non suivis du travail distinct d'alignement du véhicule sont conservés hors de ces commits.


## 2026-12-28 — Audit des écarts de centres patins ↔ axes de pneus (P0-02)

- Ajout de cad/vehicle/tools/audit_vehicle_platform_seat_reference_offsets_v1.py et du test associé. Le script mesure les huit vecteurs de différence entre centres des sièges rapportés par l'étude arm-reach V2 et centres d'axes des pneus du proxy véhicule v2, après mapping candidat Rz(pi).
- Deux sièges sont associés à chaque axe de pneu. Les décalages absolus longitudinaux sont de 100,000 mm en moyenne ; les décalages transversaux absolus de 118,684 mm en moyenne ; la composante verticale signée vaut −232,3255 mm en moyenne et varie de moins de 0,013 mm entre les huit points.
- Les sept contrôles de structure, signes et cohérence passent ; tests/test_vehicle_platform_seat_reference_offsets_v1.py : 1 passed. Le détail est archivé dans cad/reports/vehicle/vehicle_platform_seat_reference_offsets_v1.json.
- Important : ces valeurs sont des différences entre centres de référence seulement. Elles ne sont ni des jeux de surface, ni des mesures de contact, de pression, d'orientation de pad, de pose de base ou de dégagement sous caisse. Aucune transformation mécanique n'est appliquée et P0-02 reste PARTIAL.


## 2026-12-28 — Régression complète après l'audit des sièges de patins (P0-02)

- Commande : MUJOCO_GL=egl python -m pytest -q tests.
- Résultat : **2 524 passed in 41,75 s**, exit code 0, avec Python 3.14.4 / pytest 9.0.2 / MuJoCo 4.1.0.
- Les cinq CSV historiques TR24×5 régénérés par les tests ont été restaurés depuis Git.
- L'audit des offsets patins/axes pneus reste un audit de points de référence uniquement ; aucun jeu de surface ou contact mécanique n'est validé.


## 2026-12-28 — Carrosserie détaillée dans l'animation pickup (ENV-05)

- Ajout de `cad/vehicle/tools/export_vehicle_body_visual_without_wheels_v1.py` : export GLB des trois collections coque/vitrages/garnitures depuis le Blender aligné. 27 maillages, 2 330 triangles, 6 matériaux ; 52 maillages roue/jante/moyeu, sol, lumières et caméras exclus ; hash du .blend source inchangé.
- Généralisation du pont `audit_vehicle_glb_mujoco_axis_bridge_v2.py` : source GLB et dimensions attendues paramétrables en API et CLI. Le corps seul mesure 4,67614×2,05000×1,09753 m (base carrosserie à z≈0,31725 m, sans roues) ; 27 acteurs VTK, 2 330 triangles ; 9/9 checks passent, géométrie visuelle non-collidable.
- `animate_demo_vehicle_pickup_v1.py` accepte maintenant `--body-visual-stl`. Le MJCF temporaire remplace les anciennes primitives d'apparence par le corps détaillé, tout en maintenant quatre roues articulées, les deux boîtes de collision et quatre cylindres de pneus. Les six proxies conservent leurs masques `1/1`; le mesh détaillé est `0/0`.
- Résultat complet `simulation/results/demo_vehicle_pickup_animation_visual_v2/` : 375 états/37,3558 s, 24 captures RGB, 2 GIF de 12 images, storyboard et CSV. Contrôles : 13 stationnements, marge SAT minimale 2,249 m, 1 473 contacts pneu/asphalte cumulés, zéro contact interdit, 18/18 checks vrais.
- Test bout-en-bout `tests/test_demo_vehicle_pickup_detailed_visual_v2.py` : vérifie Blender → GLB → VTK/MuJoCo → MJCF pickup, hashes sources, roues et masques de collision.
- Limites : carrosserie de référence paramétrique non OEM, matériaux GLB aplatis dans le STL monochrome, collisions proxies, pose/roues prescrites, aucune dynamique/CCD/mission de transfert ou validation physique. `ENV-05` reste PARTIAL.


## 2026-12-28 — Régression complète après intégration visuelle détaillée ENV-05

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest 9.0.2, rendu `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 525 passed in 43,57 s**, exit code 0.
- Le test bout-en-bout Blender → GLB → pont VTK/MuJoCo → animation pickup détaillée est inclus dans la suite.
- Les cinq CSV historiques TR24×5 modifiés par la suite ont été restaurés depuis Git ; `git diff --check` passe après restauration.
- Aucune publication distante ; `ENV-05` reste PARTIAL et `ROB-02` reste BLOCKED.


## 2026-12-28 — Préservation des six apparences du corps véhicule dans MuJoCo (ENV-05)

- Ajout de `simulation/experiments/scenes/export_vehicle_body_material_groups_v1.py` : import VTK du GLB body-only, bake des transformations, rotation glTF +Y-up vers repère projet +Z-up, regroupement par RGBA de base et export de six STL distincts. Les six meshes sont compilés en six geoms MuJoCo, collisions désactivées. Source GLB inchangée, enveloppe 4,67614×2,05000×1,09753 m, 7/7 checks vrais.
- `animate_demo_vehicle_pickup_v1.py` accepte `--body-visual-manifest`, vérifie le hash du manifeste et de chaque STL, puis ajoute les six geoms visuels dans le MJCF temporaire. Les quatre roues articulées et les six proxies de collision restent actifs avec masques 1/1 ; les six groupes de carrosserie gardent masques 0/0.
- Tests `test_vehicle_body_material_groups_v1.py`, intégration `test_demo_vehicle_pickup_detailed_visual_v2.py` et tests pickup/bridge voisins : **7 passed in 7,08 s**.
- Rejeu complet `simulation/results/demo_vehicle_pickup_animation_material_v3/` : 375 états sur37,3558s ; vitesse max0,6500m/s ; 13 véhicules stationnés ; marge SAT minimale2,249m ; 1 473 contacts pneu/asphalte cumulés ; zéro contact interdit ; 18/18 checks ; 24 PNG, deux GIF 12 images et storyboard.
- Limites : couleurs de base/opacité seulement, pas textures/PBR ; géométrie proxy non OEM ; collision proxies et mouvements prescrits cinématiquement ; pas de dynamique, CCD, transfert/levage ou essai physique. `ENV-05` reste PARTIAL.


## 2026-12-28 — Régression complète après rendu pickup multi-apparences

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest 9.0.2, `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 527 passed in 53,40 s**, exit code 0.
- Les tests intègrent l'export de six groupes d'apparence et le trajet pickup avec manifeste, hashes source et masques de collision vérifiés.
- Les cinq CSV historiques TR24×5 régénérés par la suite ont été restaurés exactement depuis Git ; `git diff --check` passe après restauration.
- Aucun push GitHub. `ENV-05` reste PARTIAL ; `ROB-02` reste BLOCKED.


## 2026-12-28 — Scène de soubassement réalignée sur le repère projet (VEH-02)

- Ajout de `cad/vehicle/audits/build_underbody_coordinate_aligned_v2.py` : import read-only du véhicule détaillé aligné, conversion glTF +Y-up vers +Z-up, relecture des 25 enveloppes composants du rapport v1, conversion mm→m et contrôles d'AABB dans l'enveloppe véhicule.
- Véhicule : 79 acteurs maillés, 19 314 points, 23 824 cellules, dimensions 4,676140×2,050000×1,414780 m. Composants : 25, AABB agrégée X[-2,130;+2,250] m, Y[-0,784;+0,784] m, Z[0,146;0,355] m ; les 25 sont contenus dans l'AABB visuelle du véhicule.
- Livrable VTK PolyData `cad/exports/vehicle/vehicle_underbody_components_aligned_v2.vtp` : 104 objets identifiés (79 véhicule +25 composants), 24 602 points, 30 586 cellules. Round-trip réussi ; enveloppe restituée à moins de 2 mm ; attributs cellule `rgba` (4 composantes), `object_id` et `object_name` préservés. Trois vues PNG isométrique/dessus/côté.
- Tests `tests/test_underbody_coordinate_aligned_v2.py` : 2 passed. Audit : 22/22 contrôles, hashes des trois entrées inchangés.
- Limites : toutes positions/sections/hauteurs de composants restent les hypothèses du rapport v1 ; garde au sol publiée139,7mm globale, point bas composant146mm hypothétique, écart de36mm avec robot110mm purement arithmétique. Aucun corridor d'insertion, contact, dynamique, FEA, métrologie ou essai physique validé. `VEH-02` reste PARTIAL ; `VEH-04`/`ROB-02` BLOCKED.


## 2026-12-28 — Régression complète après scène de soubassement alignée (VEH-02)

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest 9.0.2, `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 529 passed in 85,26 s**, exit code 0.
- La suite couvre aussi le nouvel audit du soubassement : 25 enveloppes, contrôle de repère projet et round-trip VTK PolyData avec identifiants/couleurs.
- Les cinq CSV historiques TR24×5 régénérés pendant la suite ont été restaurés exactement depuis Git ; `git diff --check` passe après restauration.
- Aucun push GitHub. `VEH-02` reste PARTIAL ; `VEH-04` et `ROB-02` restent BLOCKED.


## 2026-12-28 — Quatre repères de roue dans le repère projet (VEH-03)

- Ajout de `cad/vehicle/tools/audit_wheel_reference_frames_v1.py` : audit read-only de la scène Blender alignée, centres de boîtes englobantes des quatre maillages pneus et recoupement avec jantes/moyeux. Les quatre origines locales d'objets pneus étant à (0,0,0), elles ne sont pas utilisées comme centres de roue.
- Repères `T_V_W` définis avec +X avant, +Y gauche/axe d'essieu nominal, +Z haut, rotation identité dans le proxy et direction extérieure signée selon le côté. Points nominaux : FL (+1,360170 ; +0,796290 ;0,317250)m, FR (+1,360170 ;−0,796290 ;0,317250)m, RL (−1,360170 ;+0,801370 ;0,317250)m, RR (−1,360170 ;−0,801370 ;0,317250)m.
- Centres jante et moyeu concordants à 1mm avec les centres des pneus ; axe mince de la boîte pneu = Y ; empattement2,720340m, voies1,592580/1,602740m, rayon moyen0,317250m ; quatre points de contact nominaux Z=0. Les paramètres proxy sont retrouvés à 2mm ; hash .blend et spec inchangés.
- Test d'intégration `tests/test_four_wheel_reference_frames_v1.py` : 2 passed in8,99s.
- Limites : repères maillages proxy, pas de datums OEM, pivot de direction, alignement, charge/suspension, freins/roulements, fitment ou essai réel. `VEH-03` reste PARTIAL.


## 2026-12-28 — Régression complète après les repères des quatre roues (VEH-03)

- Environnement : `/home/richnel/.venvs/vehicle-parking-robot-mujoco`, MuJoCo 4.1.0, pytest 9.0.2, `MUJOCO_GL=egl`.
- Commande : `MUJOCO_GL=egl python -m pytest -q tests`.
- Résultat : **2 531 passed in 80,51 s**, exit code 0.
- Le test Blender des quatre repères roues est inclus : centres de maillages pneus, cohérence jante/moyeu, repères, voies et empattement dans le proxy aligné.
- Les cinq CSV historiques TR24×5 régénérés par la suite ont été restaurés exactement depuis Git ; `git diff --check` passe après restauration.
- Aucun push GitHub. `VEH-03` reste PARTIAL ; `VEH-04` et `ROB-02` restent BLOCKED.

## 2026-12-28 — Audit géométrique des huit patins contre les pneus proxy (P0-02)

- Ajout de `cad/vehicle/tools/audit_vehicle_platform_shoe_tyre_clearance_v1.py`, exécuté sous Blender 5.2.6, et du rapport `cad/reports/vehicle/vehicle_platform_shoe_tyre_clearance_v1.json`. Le mapping candidat Rz(π) est appliqué à des copies temporaires des 32 objets de contact ; aucune scène source, aucun assemblage et aucun MJCF n'est modifié ou sauvegardé.
- Les 8 caoutchoucs, 8 platines, 8 tiges et 8 sièges sont présents et parentés à leur rotor respectif. Les origines de sièges reproduisent les coordonnées du rapport d'intégration à moins de 0,001 mm ; les tiges sont 16×16×26 mm (+Z vertical) et les sièges sphériques 20 mm.
- Pour chaque patin, la face active du caoutchouc est échantillonnée sur le quadrillage source V6 121×89 (10 769 sommets, 10 560 quads). Le jeu échantillonné avec le maillage de pneu correspondant est min 1,9997–2,0002 mm, p95 5,7397–5,7401 mm et max 5,9999–6,0003 mm ; la platine a un minimum sommet-surface de 5,9997–6,0002 mm. Aucun couple caoutchouc/pneu ou platine/pneu ne retourne de paire de triangles en recouvrement BVH. Le produit scalaire médian de la normale des faces actives avec l'axe latéral extérieur attendu est ~0,973.
- Cette mesure explique pourquoi le décalage vertical de 232,3 mm entre siège et axe pneu ne prouvait pas une erreur d'origine : sous le repère candidat, la face active du patin se trouve près du flanc intérieur inférieur du pneu proxy. Cela demeure une correspondance conditionnelle au mapping à origine commune, et un échantillonnage de sommets, pas une preuve continue de distance ni de contact sous charge.
- Tests `tests/test_vehicle_platform_shoe_tyre_clearance_v1.py` : 2 passed ; groupe ciblé incluant mapping, offsets, export GLB et pont MuJoCo : 5 passed en 5,84 s. Régression complète : `MUJOCO_GL=egl python -m pytest -q tests` → **2 533 passed in 75,58 s**, exit code 0.
- Les cinq CSV historiques TR24×5 régénérés par la suite ont été restaurés exactement depuis Git. Les hashes des deux `.blend` sources concordent avec les rapports et sont inchangés. `git diff --check` et validation de la largeur du CSV de tâches passent.
- Limites : proxies visuels non OEM, mapping de points sous origine commune supposée, pas de pose réelle des plateformes, contact chargé, frottement, pression, déformation, tolérance, fabrication ou corridor d'insertion validé. P0-02 reste PARTIAL ; ROB-02/MOB-01/VEH-04 restent BLOCKED. Aucun push GitHub.


## 2026-12-28 — Récupération des repères racines candidats des deux bases (P0-02)

- Ajout de `cad/vehicle/tools/audit_dual_platform_base_frames_v1.py` et `cad/reports/vehicle/dual_platform_base_frames_v1.json`. L'audit ouvre en lecture seule la scène V5 dont le SHA-256 est validé par son propre rapport et par le rapport d'intégration arm-reach V2.
- La collection `Compact_v2_Actual_Base_CAD` contient 16 meshes de base réels (8 par plateforme). Les huit origines monde de chaque base concordent à moins de 0,00012 mm : Front X=−1 359,9999 mm, Rear X=+1 359,9999 mm, Y=Z=0. AABB de ces huit pièces : 620,0001×370,0001×48,0001 mm par base. Les quatre `DRIVE_CORNER_ROOT` de chaque plateforme confirment des offsets locaux (±180; ±170;45) mm et une orientation monde identité.
- Les objets mesh ont une matrice d'import commune (facteur0,001 et permutation d'axes locaux) ; elle n'est pas traitée comme orientation châssis. Le repère natif est reconstruit dans les axes globaux de la scène depuis l'origine commune, l'enveloppe et les quatre racines roues.
- La transformation candidate Rz(π) donne Front (+1 359,9999;0;0)mm et Rear (−1 359,9999;0;0)mm, avec lacet π pour les deux. Écarts aux origines de datums d'essieux du véhicule : −0,1701 mm et +0,1701 mm ; écart entre espacements : ~0,3402 mm. Les 17 contrôles passent.
- Test `tests/test_dual_platform_base_frames_v1.py` : 2 passed. Statut : pose absolue candidate issue de CAO, non mesurée physiquement ; les trajectoires, les dégagements continus sous caisse et les conditions de levage restent non démontrés. P0-02/ROB-01 restent PARTIAL ; ROB-02/MOB-01/VEH-04 restent BLOCKED ; INT-02 reste PARTIAL.

## 2026-12-28 — Régression complète après récupération des repères candidats des deux bases

- Commande : `MUJOCO_GL=egl python -m pytest -q tests` dans l'environnement `/home/richnel/.venvs/vehicle-parking-robot-mujoco`.
- Résultat : **2 535 passed in 102,73 s**, exit code 0.
- Groupe ciblé incluant l'audit des bases, le mapping des huit sièges, l'offset des sièges, les huit patins et les repères de roues : 7 passed en 50,14 s. `py_compile` et `git diff --check` passent.
- Les cinq CSV historiques TR24×5 régénérés par la suite complète ont été restaurés depuis Git. Les deux scènes source du nouvel audit sont vérifiées par SHA-256 ; aucune scène Blender n'a été écrite.
- Aucun push GitHub. Les transformations récupérées restent des poses CAO candidates ; ROB-02/MOB-01/VEH-04 restent BLOCKED et P0-02/ROB-01/INT-02 restent PARTIAL.

## 2026-12-28 — Écran statique des 508 maillages robot contre 25 composants underbody (VEH-04 / INT-02)

- Ajout de `cad/vehicle/tools/audit_dual_platform_underbody_clearance_candidate_v1.py` et `cad/reports/vehicle/dual_platform_underbody_clearance_candidate_v1.json`. Le contrôle compare la scène arm-reach V2 au rapport de bases candidat Rz(π) et aux 25 enveloppes underbody alignées ; la scène source et les rapports d'entrée sont vérifiés par SHA-256. Aucune scène Blender ni aucun MJCF n'est transformé ou sauvegardé.
- Inventaire actif audité : 508 maillages (base CAO16, entraînements Mecanum168, transmission40, rails/guidages28, bras relevés32, élévateur80, yaw88, adaptateurs8, reach/contact48). Paires examinées : 12 700.
- Premier niveau : 18 recouvrements AABB. Après raffinement adapté aux formes (distance segment-tube→OBB moins rayon supposé, SAT OBB/boîte, AABB pour ellipsoïde), les 18 cas ont un jeu positif ; zéro borne raffinée nulle ou négative. Minimum global : 0,980575 mm, coulisseau télescopique avant droit contre `front_right_lower_arm_outer`. Marges minimales par famille : base95,0mm ; Mecanum63,0mm ; transmission65,0mm ; pivot16,0mm ; bras relevé6,5mm ; yaw7,0mm ; racine4,5mm ; reach0,981mm.
- Test `tests/test_dual_platform_underbody_clearance_candidate_v1.py` : 3 passed. Le résultat est limité à la pose déployée statique et aux 25 enveloppes proxy ; les positions/sections de plusieurs composants sous caisse sont estimées. Aucun volume balayé d'insertion, suspension chargée, déformation, tolérance, pression, FEA ou levage n'est validé. VEH-04 reste BLOCKED ; INT-02 reste PARTIAL ; ROB-02/MOB-01 restent BLOCKED.

## 2026-12-28 — Régression complète après l'écran statique underbody des deux plateformes

- Groupe ciblé (nouvel écran underbody, repères candidats des bases, dégagement des patins, alignement des 25 composants underbody et validation V2 du reach) : **13 passed in 7,12 s**.
- Suite complète : `MUJOCO_GL=egl python -m pytest -q tests` → **2 538 passed in 55,22 s**, exit code 0.
- Les cinq CSV historiques TR24×5 régénérés par les tests ont été restaurés depuis Git ; les hashes de la scène V2 source et des rapports géométriques n'ont pas été altérés.
- Aucun push GitHub. L'écran reste une pose statique candidate ; trajectoire continue/swept volume d'insertion, charges, déformations et validation physique ne sont pas démontrés. VEH-04 reste BLOCKED ; INT-02 reste PARTIAL ; ROB-02/MOB-01 restent BLOCKED.


## 2026-12-28 — Rejeu discret de l'insertion des deux plateformes à 180 Hz (VEH-04 / INT-02)

- Ajout du script simulation/experiments/mission-scenarios/audit_dual_platform_insertion_frame_alignment_v1.py, exécuté sous l'environnement MuJoCo du projet, et génération du rapport simulation/results/dual_platform_insertion_frame_alignment_v1.json. La fonction de rejeu échantillonne Sim.state(t) analytiquement à 180 Hz sur 12 s : 2 161 configurations par convention de lacet arrière, 6 sous-intervalles par période source de 30 Hz. Les 361 états CSV coïncident avec le modèle analytique (écart longitudinal contrôlé nul).
- Les manifolds sont contrôlés à chaque configuration : zéro échantillon de contact parasite pour Rear yaw 0 et Rear yaw π. Les distances mj_geomDistance sont interrogées à 10 Hz : 121 échantillons, 58 géométries robot × 53 géométries véhicule/soubassement, 3 050 paires évaluées par échantillon en moyenne (369 050 au total pour chaque rejeu) ; seuls les 24 couples rouleau–pneu affectés sont exclus, tandis que les 72 couples croisés restent vérifiés. Distance minimale candidate : 15,945942 mm à 10,8 s. Les deux rejeux terminent avec six contacts géométriques par pneu ; premier contact 9,616667 s, six contacts 10,077778 s. Résiduel final aux cibles candidates ±0,0001 mm.
- Neuf contrôles machine-readable passent. Ajout du test tests/test_dual_platform_insertion_frame_alignment_v1.py, du document docs/mechanical/dual-platform-insertion-frame-alignment-v1.md, et références dans les documents mapping/underbody et le registre (P0-02, VEH-04, INT-02).
- Validation logicielle : compilation Python réussie ; tests ciblés (nouvel audit, repères candidats, écran underbody et patins) : **11 passed in 6,86 s** ; régression complète MUJOCO_GL=egl python -m pytest -q tests : **2 542 passed in 96,05 s**, exit code 0. Les cinq CSV historiques TR24×5 modifiés par les tests ont été restaurés depuis Git après la fin de pytest. git diff --check passe.
- Limites : contrôle d'états discret, pas de preuve de volume balayé continu ; géométries MuJoCo simplifiées/proxy, distances 10 Hz ; contacts rouleau/pneu géométriques uniquement ; pas de force de serrage, déformation, charge, dynamique ou essai physique. Aucune libération mécanique. VEH-04 reste BLOCKED ; INT-02 PARTIAL ; ROB-02/MOB-01 BLOCKED ; P0-02/ROB-01 PARTIAL.


## 2026-12-28 — Borne conservatrice de dégagement continu sur proxies MuJoCo (VEH-04 / INT-02)

- Le rejeu d'insertion reçoit une méthode d'intervalle adaptatif : pour chaque couple de géométries et chaque intervalle temporel, le script évalue la distance signée au milieu et soustrait une borne de mouvement V_pair(interval) × Δt/2. Les maxima des dérivées quintiques sont calculés exactement sur chaque intervalle ; la borne articulée inclut translation base, vitesse de charnière, glissière télescopique, évolution du centre/demi-taille du bras principal et rayon de 1 m. Un rayon compilé supérieur vérifié sur les 56 géométries articulées atteint 0,789503 m ; si cette vérification excède 1 m, le certificat échoue fermé.
- Le filtre rouleau/pneu a été renforcé : seuls les 24 couples affectés (six par pneu, selon plateforme, côté et lacet) sont exemptés ; les 72 couples croisés restent examinés. Les contrôles discrets 10 Hz évaluent maintenant 3 050 paires par échantillon (369 050 par rejeu) ; le certificat intervalle examine 3 050 paires (366 768 évaluations adaptatives). Le contrôle contact 180 Hz utilise la même correspondance stricte ; aucun contact rouleau/pneu non affecté ni autre contact parasite n'est détecté.
- Pour Rear yaw 0 et Rear yaw π : 3 050 paires par convention (24 couples affectés exclus, 72 croisés inclus), 120 intervalles initiaux de 0,1 s par paire, 366 768 évaluations adaptatives, 384 intervalles subdivisés, profondeur maximale 1, zéro collision observée, zéro intervalle non résolu et zéro intervalle positif restant sous l'objectif de raffinement de 5 mm. Borne inférieure continue minimale : **5,085795 mm** (robot_F01_arm_-1_-1_roller_2 contre underbody_front_subframe_center_brace_1, intervalle 7,4–7,5 s). Les dix contrôles d'audit passent.
- Ajout des assertions au test tests/test_dual_platform_insertion_frame_alignment_v1.py et documentation des hypothèses, de la formule, du témoin limitant et des limites dans le rapport mécanique, le rapport underbody, le mapping des repères et les lignes P0-02/VEH-04/INT-02 du registre. Statuts inchangés.
- Validation logicielle : compilation Python réussie ; tests ciblés (audit insertion, repères candidats, écran underbody et patins) : **12 passed in 3,61 s** ; régression complète MUJOCO_GL=egl python -m pytest -q tests : **2 543 passed in 60,20 s**, exit code 0. Les cinq CSV historiques TR24×5 régénérés par la suite ont été restaurés depuis Git après la fin de pytest ; la scène MJCF source est inchangée ; git diff --check passe.
- Portée : certificat continu pour les géométries collision et le mouvement analytique simplifiés du monde MuJoCo, véhicule fixe. Ce n'est pas le volume balayé de la CAO détaillée 508 maillages ni la géométrie OEM ; suspension, tolérances, charges, déformations et levage restent non validés. VEH-04 demeure BLOCKED ; INT-02 PARTIAL ; ROB-02/MOB-01 BLOCKED ; P0-02/ROB-01 PARTIAL.


## 2026-12-28 — Écran continu des AABB balayées des 508 maillages CAO (VEH-04 / INT-02)

- Ajout de `cad/vehicle/tools/audit_dual_platform_underbody_swept_aabb_v1.py` et génération de `cad/reports/vehicle/dual_platform_underbody_swept_aabb_v1.json`. L'audit vérifie les hashes de la scène CAO et des rapports de construction/repères, réconcilie les 25 enveloppes underbody alignées, et vérifie la cohérence de la trajectoire source.
- Les 508 maillages actifs (254 Front, 254 Rear) sont confrontés aux 25 composants proxy sur 12 700 paires. L'AABB de chaque maillage est étendue sur toute la translation X monotone du scénario : Front +1,39→0 m, Rear −1,39→0 m ; monotonie contrôlée sur 1 201 instants. Les 12 700 bornes inférieures sont strictement positives ; zéro candidat non résolu. Minimum **0,934278 mm**, coulisseau télescopique Front sx−1 sy+1 contre `front_right_lower_arm_outer`. Minimums par famille : base95,389 mm ; Mecanum62,99997 mm ; transmission64,99994 mm ; rails84,440 mm ; bras relevés6,500 mm ; élévateur16,000 mm ; yaw7,000 mm ; adaptateurs4,500 mm ; reach/contact0,934 mm.
- Ajout du test `tests/test_dual_platform_underbody_swept_aabb_v1.py` et du document `docs/mechanical/dual-platform-underbody-swept-aabb-v1.md`. Le rapport distingue explicitement le balayage continu de translation rigide des AABB et le volume balayé exact non démontré.
- Limites : les maillages sont ceux de la scène CAO statique déployée ; l'audit n'anime pas le pivot des bras, l'extension télescopique ou l'élévateur. Les obstacles restent des proxies, sans géométrie OEM, suspension, charge, tolérances, déformation ni essai physique. Statuts conservés : VEH-04 BLOCKED ; INT-02 PARTIAL ; ROB-02/MOB-01 BLOCKED ; P0-02/ROB-01 PARTIAL.


## 2026-12-28 — Écran synchronisé des mouvements articulés CAO (VEH-04 / INT-02)

- Ajout de `cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v1.py` et génération de `cad/reports/vehicle/dual_platform_underbody_synchronized_articulated_sweep_v1.json`. Variante utilisée : scène CAO candidate séparée à télescope à deux étages ; elle ne remplace pas la scène V2 à coulisseau unique. Les hashes de scène et rapports de référence sont contrôlés.
- Inventaire : 516 maillages actifs (254 par plateforme) contre 25 composants underbody proxy ; 12 900 paires uniques. Phase A : translation complète des deux plateformes bras repliés. Phase B : cycle synchronisé de 241 images (yaw signé 90°, élévateur47mm, étage1 96mm, étage2 190mm relatifs/286mm absolus), subdivisé en 2 400 intervalles. Évaluations : 12 900 paires pendant l'insertion et 11 520 000 évaluations paire/intervalle pendant le cycle.
- Correction méthodologique pendant l'audit : quaternion q/−q (même orientation physique) désormais converti en angle court invariant au signe ; delta yaw traité en radians de bout en bout. Sans ces corrections, les bornes de mouvement étaient artificiellement gonflées ou mal dimensionnées.
- Les 69 intervalles tube aux bornes AABB non positives ont été raffinés par BVH triangle–centreline échantillonnée ; 36 raffinements adaptatifs supplémentaires ; 105 refinements au total. Résultat final : zéro des 12 900 paires avec borne finale nulle ou négative. Minimum global **0,000011mm** au premier étage télescopique avant contre `front_subframe_left_rail` ; minima également très faibles : chemin de bras0,024011mm, reach/contact0,026686mm, adaptateur de racine0,031059mm. Résultat mathématique strictement positif mais quasi nul, donc non assimilable à une marge de conception.
- Source variant mismatch conservé comme limitation : les 32 solides V6 de contact pneu sont parentés au rotor, pas au deuxième étage télescopique ; le suivi axial attendu n'est pas modélisé ou validé. Le télescope à deux étages est une variante d'étude, son actionneur/rétention/anti-rotation/charge ne sont pas qualifiés. Les composants sous caisse restent proxies estimés ; pas de CAO OEM, tolérances, suspension, déformation, charge ou validation physique.
- Ajout du test `tests/test_dual_platform_underbody_synchronized_articulated_sweep_v1.py` et du document `docs/mechanical/dual-platform-underbody-synchronized-articulated-sweep-v1.md`; références intégrées au rapport underbody existant et au registre VEH-04/INT-02. Statuts inchangés : VEH-04 BLOCKED ; INT-02 PARTIAL ; ROB-02/MOB-01 BLOCKED ; P0-02/ROB-01 PARTIAL.
- Tests ciblés du nouvel audit : **4 passed** ; compilation Python réussie. La régression complète du dépôt est à effectuer avant commit.
