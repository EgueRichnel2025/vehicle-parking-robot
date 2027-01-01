<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Étude du soubassement — Hyundai Elantra SE 2025

- **Version :** 0.1
- **Date :** 9 décembre 2026
- **Véhicule étudié :** Hyundai Elantra SE 2025, moteur 2.0 L, spécification États-Unis (candidat de référence provisoire)
- **Statut :** étude documentaire préliminaire — géométrie non cotée
- **Objectif :** identifier les éléments sous caisse qui conditionnent l'insertion des robots et préparer les relevés nécessaires à la CAO.

## 1. Conclusion provisoire

Les documents consultés permettent d'identifier plusieurs familles d'éléments sous le véhicule : cache inférieur avant, sous-ensemble moteur/transmission, plancher, ligne d'échappement et protections thermiques, éléments structurels du plancher et zones de support du véhicule.

Ils ne donnent pas, à ce stade, un plan coté complet du volume libre sous une Elantra SE 2025. Nous ne pouvons donc pas encore fixer l'épaisseur maximale des robots ni leurs trajectoires d'insertion sur la seule base de ces documents.

**Aucune cote de dégagement sous caisse n'est déduite des illustrations non cotées.**

## 2. Distinction essentielle : points de levage du châssis et prise en charge des pneus

Le manuel du propriétaire Elantra 2025, section « Changing tires », indique que les positions de cric se trouvent sous le châssis, au plus près de la roue à remplacer. Il les décrit comme des plaques soudées au châssis avec deux encoches. Il précise qu'il faut utiliser uniquement les emplacements désignés.

Un miroir tiers de documentation de service CN7 illustre également des blocs de pont à l'avant et à l'arrière. Cette information est une piste de lecture secondaire, pas une preuve OEM contrôlée : elle doit être comparée à la page `Hoist/Jack` du Shop Manual récupéré sur Hyundai TechInfo avant de figer les positions ou les utiliser dans un modèle coté.

Ces points sont des zones de support du véhicule par un cric ou un pont. **Ils ne sont pas les surfaces de prise en charge de notre robot**, qui doit soulever la voiture par ses roues. Ils restent néanmoins des repères utiles pour l'étude du soubassement et pour éviter les confusions.

Références :
- Manuel officiel interactif Hyundai, Elantra CN7 2025 US, « Changing tires » : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id661305bc6a8.html
- Copie PDF de consultation du manuel 2025 (source secondaire de distribution) : https://cdn.dealereprocess.org/cdn/servicemanuals/hyundai/2025-elantra.pdf#page=408
- Procédure de service CN7 « Lift and Support Points » : https://www.helantra7.com/hyundai_elantra_cn7_lift_and_support_points_general_information-3269.html
- Illustration des blocs avant et arrière : https://www.helantra7.com/images/lift_and_support_points_general_information-3269/3259/sadgi60003l.webp

## 3. Éléments sous caisse identifiés

### 3.1 Cache inférieur avant (engine room under cover)

La documentation de service CN7 identifie un cache inférieur avant démontable, appelé « Engine Room Under Cover ». L'illustration correspondante montre une grande protection sous la partie avant du véhicule, autour de la zone moteur.

Conséquence pour notre robot :
- la partie avant du châssis du robot doit passer sous cette protection sans la toucher ;
- ses bords, fixations et parties en retrait doivent être représentés dans un modèle géométrique ultérieur ;
- une zone ouverte ou un accès de maintenance ne doit pas être considéré automatiquement comme une zone de contact structurelle.

Référence de service :
- https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html
- Illustration : https://www.helantra7.com/images/engine_room_under_cover-3284/3259/scnem10001d.webp

### 3.2 Plancher et protections

Le catalogue de pièces correspondant à la fiche « 2025 Hyundai Elantra SE 2.0L L4 Gas » référence notamment :
- des ensembles de plancher (« Floor Pan Assembly ») ;
- des protections inférieures (« Under Cover ») ;
- des pièces de plancher renforcé et de structure ;
- une ligne avant (« Front Pipe »).

Le catalogue distingue des protections inférieures gauche et droite, avec des références 84217-AA000 et 84227-AA000 dans la configuration de pièces affichée. La description précise toutefois un contexte de fabrication (« Korea built ») : il faudra donc confirmer l'applicabilité exacte à la version américaine du véhicule avant d'utiliser ces références comme données de nomenclature.

Références :
- Catalogue de pièces, plancher Elantra SE 2025 : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5
- Catalogue de pièces, structure/châssis Elantra SE 2025 : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--frame

### 3.3 Ligne d'échappement et protections thermiques

Le catalogue de pièces identifie une ligne avant, un silencieux arrière, des supports et des écrans thermiques. Une photographie d'inspection sous caisse d'une Elantra SEL Sport 2025 montre également, à titre illustratif, un ensemble moteur/transmission à l'avant, une structure avant, une ligne d'échappement centrale et des protections.

La photographie concerne une finition SEL Sport et non la SE ; elle ne sert donc pas à fixer les dimensions ou la position exacte des éléments de la SE.

Références :
- Diagramme de pièces « Front Pipe » : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=4
- Photographie indicative d'une Elantra SEL Sport 2025 : https://vis.iaai.com/resizer?height=633&imageKeys=42703025~SID~B151~S1~I154~RW2576~H1932~TH0&width=845

## 4. Photographies disponibles et limites

Deux pistes visuelles ont été repérées :

1. Une photographie d'inspection sous caisse d'une Elantra SEL Sport 2025. Elle permet de reconnaître visuellement la zone avant, des protections et le chemin de la ligne d'échappement. Elle ne correspond pas exactement à la finition SE.
2. Une annonce d'enchères pour une Elantra SE 2025 comprend une rubrique « Undercarriage », mais le véhicule est signalé avec un cache inférieur avant endommagé. Cette image ne doit pas être prise comme représentation de l'état nominal d'usine.

Référence de la fiche SE avec photographie de soubassement :
- https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south

Ne pas intégrer une photo de véhicule accidenté comme géométrie nominale dans la CAO.

## 5. Première carte des zones à étudier

| Zone | Éléments à rechercher | Risque pour la plateforme |
|---|---|---|
| Avant du véhicule | Lèvre de pare-chocs, cache inférieur moteur, sous-châssis avant | Collision lors de l'entrée |
| Sous le groupe motopropulseur | Carter, boîte, protections et traverses | Contact avec une partie basse ou fragile |
| Tunnel central | Ligne d'échappement, écrans thermiques, conduites et plancher | Réduction du volume disponible |
| Latéraux | Bas de caisse, plaques de levage, renforts et fixations | Contact lors de l'approche latérale |
| Autour des roues avant | Roues, jambes de suspension, bras, éléments de direction | Interférence avec les bras de prise en charge |
| Autour des roues arrière | Roues, suspension, éléments de freinage et passages de roue | Interférence pendant la prise et le retrait |
| Arrière | Plancher arrière, réservoir, échappement et silencieux selon configuration | Collision avec le robot arrière |

Cette table est une liste d'inspection, pas un inventaire confirmé de toutes les pièces présentes sur chaque finition.

## 6. Conséquences pour l'architecture du robot

Le système Hyundai WIA de référence fonctionne avec deux robots coordonnés : une unité intervient au niveau de l'essieu avant et l'autre au niveau de l'essieu arrière. Le récit technique officiel de Hyundai décrit cette implantation avant/arrière ; la communication plus récente confirme la paire synchronisée et la reconnaissance de la position des roues.

Pour notre étude, nous conservons donc provisoirement :
- Robot A : zone de l'essieu avant ;
- Robot B : zone de l'essieu arrière.

Chaque robot doit entrer sous la voiture avec ses bras de levage en position rétractée, atteindre la zone des roues, déployer ses éléments de prise en charge, soulever les roues concernées et se synchroniser avec l'autre unité.

Références :
- Hyundai Robotics, présentation du parking robot : https://robotics.hyundai.com/en/story/log/view.do?ourActivities=ACR&seq=172
- Hyundai Motor Group, fonctionnement du Parking Robot, 20 octobre 2026 : https://www.hyundaimotorgroup.com/en/infographics/parking-robot-smarter-space-utilization-safer-parking-experience

## 7. Repère industriel de hauteur

Hyundai WIA a communiqué une hauteur de robot de 110 mm pour son système de parking robotisé. Cette valeur constitue un repère industriel externe, pas la hauteur de notre futur robot.

La fiche de l'Elantra candidate mentionne une garde au sol minimale de 140 mm. La soustraction arithmétique donne 30 mm, mais **elle ne prouve pas qu'un robot de 110 mm puisse circuler sous le véhicule** : la garde au sol minimale, la forme locale du soubassement, les tolérances, le chargement, les pneus et les mouvements de suspension doivent être considérés.

Source :
- Hyundai WIA, présentation du fonctionnement par paire et hauteur de 110 mm : https://en.hyundai-wia.com/investment/news_view.asp?flag=NEWS&gubun=EN&keyCate=&keyField=&keyIdx=6346&keyWord=&page=2

## 8. Données manquantes avant toute CAO dimensionnée

Les informations suivantes ne sont pas encore établies :
- hauteur minimale réelle du soubassement à plusieurs positions longitudinales ;
- largeur du couloir libre entre les obstacles ;
- profil exact du cache avant ;
- hauteur et largeur des parties basses du tunnel central ;
- position de l'échappement et des écrans thermiques dans la configuration SE précise ;
- position des éléments de suspension par rapport à l'enveloppe des bras ;
- position exacte des roues et enveloppes de pneus en charge ;
- débattement de suspension et variations de hauteur dans les cas de chargement étudiés ;
- détails de la carrosserie inférieure et des renforts latéraux.

## 9. Protocole de collecte complémentaire

1. Obtenir une vue de dessous d'une Elantra SE 2025 non accidentée.
2. Obtenir plusieurs angles : avant, arrière, latéral gauche, latéral droit et zone centrale.
3. Rechercher des vues de service ou des dessins de plancher qui indiquent l'emplacement des pièces.
4. Relever les dimensions uniquement lorsqu'elles sont données par une source fiable ou peuvent être déduites d'un plan coté.
5. Définir les zones interdites et les enveloppes de déplacement des robots.
6. Construire une enveloppe simplifiée et conservatrice du soubassement.
7. Valider les trajectoires d'insertion sur cette enveloppe avant la conception détaillée des mécanismes.

## 10. Décision actuelle

- Le soubassement comporte des protections et des éléments bas à considérer lors de l'insertion.
- Les points de levage du châssis sont distincts des zones où le robot soulève les pneus.
- Les robots avant et arrière restent l'architecture de référence provisoire, cohérente avec la description technique Hyundai.
- La hauteur de 110 mm de Hyundai WIA est seulement un repère industriel.
- L'épaisseur, la largeur et la longueur des plateformes ne sont pas encore dimensionnées.
- Le choix définitif du véhicule reste ouvert jusqu'à confirmation de sa finition et de sa configuration.

**Prochaine action :** compléter la documentation visuelle du soubassement et établir les enveloppes géométriques de passage. Ne pas figer la CAO du châssis robot à ce stade.

## 11. Schémas géométriques préliminaires disponibles

Trois schémas SVG éditables ont été produits :
- `assets/diagrams/preliminary/01-underbody-schematic.svg` : cartographie schématique des zones sous caisse ;
- `assets/diagrams/preliminary/02-side-clearance-schematic.svg` : profil latéral et lecture de la garde au sol minimale ;
- `assets/diagrams/preliminary/03-two-robot-layout-schematic.svg` : implantation conceptuelle d'un robot à chaque essieu.

Leur lecture et leurs limites sont détaillées dans `docs/mechanical/geometric-envelope-preliminary.md`. Le script de génération se trouve dans `tools/diagrams/generate_preliminary_views.py`.

Ces dessins n'ajoutent aucune cote mesurée du soubassement. Ils servent à structurer les prochaines mesures et à éviter de dimensionner les plateformes à partir d'une vue commerciale.


## 12. Enveloppes de risque sous caisse — modèle numérique v0

Une première scène 3D de soubassement a été créée à partir des références précédentes et de nouvelles vues de service CN7. Elle est enregistrée dans :
- Générateur : `cad/vehicle/builders/build_underbody_clearance_envelope.py`
- Paramètres et références : `cad/vehicle/specifications/underbody_hazard_envelopes_v0.json`
- Assemblage glTF : `cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf`
- Rapport : `cad/reports/robot/underbody_collision_report_v0.json`
- Vues : `assets/renders/vehicle_underbody_envelope_iso_v0.png`, `vehicle_underbody_envelope_top_v0.png`, `vehicle_underbody_envelope_side_v0.png`

### Zones représentées

Le modèle comporte onze enveloppes qualitatives :
- protections inférieures gauche et droite du compartiment moteur ;
- sous-châssis avant et zones de bras/essieux avant ;
- enveloppes du tuyau avant, du corridor central d'échappement et des écrans thermiques ;
- silencieux arrière ;
- traverse de torsion arrière ;
- zones de ressorts/amortisseurs arrière.

Les vues de service montrent bien l'existence et l'architecture générale de ces composants : cache avant, sous-châssis et bras avant, traverse de torsion arrière. Le catalogue de pièces de l'Elantra SE 2025 référence les catégories « Front Pipe » et « Under Cover », avec des protections gauche/droite.

Références consultées :
- Catalogue pièces Elantra SE 2025 : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5
- Cache inférieur avant CN7 : https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html
- Emplacement des composants de suspension avant : https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3478.html
- Traverse de torsion arrière CN7 : https://www.helantra7.com/hyundai_elantra_cn7_rear_torsion_beam_axle-3487.html
- Protection thermique avant : https://www.helantra7.com/hyundai_elantra_cn7_engine_and_transaxle_assembly-3286.html

### Méthode de contrôle

Les emprises longitudinales et transversales des composants sont des volumes d'alerte qualitatifs, pas des dimensions constructeur. Les documents consultés n'offrent pas les hauteurs locales installées ni une CAO cotée du dessous de caisse.

Le contrôle utilise donc une borne verticale globale : garde au sol minimale de référence = 140 mm. Le robot rétracté a une hauteur maillée de 110 mm. Le différentiel nominal est donc de 30 mm. Cette borne est représentée par une ligne rouge à 140 mm ; la ligne bleue identifie le haut du robot à 110 mm.

Résultat du calcul AABB sous cette seule borne :
- cinq recouvrements en projection XY entre les robots et les zones de composants ;
- aucun recouvrement 3D AABB dans le proxy vertical (écart de 30 mm) ;
- deux trajectoires simplifiées (entrée avant et entrée arrière) recouvrent en plan certaines zones, mais restent sous la borne verticale de 140 mm dans ce modèle.

### Lecture et limites

Ce résultat **ne prouve pas** la compatibilité mécanique ou le passage réel sous l'Elantra. Il montre précisément où les robots passent sous des composants en projection. La différence verticale de 30 mm reste une borne théorique et potentiellement insuffisante en présence de défauts de planéité, d'enfoncement de suspension, de pneus chargés ou de tolérances.

Les hauteurs et contours locaux des protections, du sous-châssis, de l'échappement, des écrans thermiques et des suspensions doivent être relevés dans une vue de dessous cotée ou dans une CAO fiable avant de conclure. La photo de soubassement consultée concerne une finition SEL Sport 2025, pas la finition SE ; elle n'est utilisée que pour l'orientation visuelle générale.


Complément de source pour la cote de garde au sol utilisée dans le proxy : la page Hyundai USA spécifique à l'Elantra SE 2025 indique 5,5 in de garde au sol minimale, soit 139,7 mm après conversion (arrondi à 140 mm dans les calculs). Cette information reste une cote véhicule globale, pas une hauteur locale du tunnel ou de chaque composant.
- Hyundai USA — Elantra SE 2025, dimensions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se


## 13. Modèle de composants séparés — v1

Une scène plus détaillée est maintenant disponible. Elle distingue les pièces au lieu de les regrouper dans quelques grandes boîtes :
- sous-châssis avant : traverses, longerons, renfort central ;
- direction et suspension : crémaillère, barre stabilisatrice et bras inférieurs gauche/droit ;
- protections : deux caches inférieurs et un volume de protection du carter ;
- échappement : tuyau avant, catalyseur, silencieux avant, tuyaux central avant/arrière, silencieux central et arrière ;
- écrans thermiques avant, central et arrière ;
- traverse de torsion arrière.

Les sources de service CN7 confirment l'existence et la distinction de ces composants, notamment le sous-châssis, l'essieu, la barre stabilisatrice, le boîtier de direction, les bras inférieurs, ainsi que le silencieux avant, l'ensemble catalyseur/silencieux central et le silencieux arrière. En revanche, elles ne fournissent pas leur position installée cotée ou leurs sections.

Génération :
- Script : `cad/vehicle/builders/build_underbody_component_scene_v1.py`
- Assemblage : `cad/exports/vehicle/vehicle_underbody_components_v1.gltf`
- Rapport : `cad/reports/robot/underbody_component_collision_report_v1.json`
- Vues : `assets/renders/vehicle_underbody_components_v1_iso.png`, `vehicle_underbody_components_v1_top.png`, `vehicle_underbody_components_v1_side.png`
- Visualiseur : `python3 cad/tools/view_model.py underbody-components`

### Résultat de l'étude géométrique
- 25 composants séparés.
- 14 recouvrements en projection XY entre un robot rétracté et une emprise de composant.
- 0 intersection de boîtes englobantes 3D dans la configuration actuelle.
- Point le plus bas des composants dans le modèle : 146 mm ; garde au sol minimale Hyundai USA : 139,7 mm ; hauteur maximale du robot : 110 mm.
- Écart statique nominal entre la hauteur du robot et la garde au sol publiée : 29,7 mm.

### Interprétation
Les coordonnées et les sections de toutes les pièces du modèle v1 sont des hypothèses paramétriques. Pour conserver la cohérence avec la cote globale annoncée par Hyundai, les volumes sont placés de manière à ne pas descendre sous 139,7 mm ; le point bas de 146 mm est donc un choix de modèle et non une mesure du véhicule.

Le résultat 0 intersection ne constitue pas une validation physique. Il signifie seulement que les maillages/boîtes du scénario géométrique présent ne se coupent pas. Les recouvrements en plan montrent les zones où les robots passent sous les ensembles représentés et où des relevés dimensionnels devront être prioritaires. Les tolérances, la charge véhicule, les mouvements de suspension, le déplacement sur sol irrégulier et la garde dynamique ne sont pas validés.

Sources de service consultées :
- Implantation du sous-châssis, de la crémaillère, de la barre stabilisatrice et des bras inférieurs : https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3478.html
- Procédure de service du sous-châssis avant : https://www.helantra7.com/hyundai_elantra_cn7_sub_frame-3482.html
- Distinction du silencieux avant, catalyseur/silencieux central et silencieux arrière : https://www.helantra7.com/hyundai_elantra_cn7_muffler-3332.html

**Prochaine étape de dimensionnement :** remplacer d'abord les positions estimées du sous-châssis avant et de la ligne d'échappement par des relevés calibrés (vue de dessous quasi orthogonale, points de référence et mesures locales de hauteur). Ne pas figer les bras du robot à partir des enveloppes actuelles.


## 14. Calibration photographique — préparation du relevé XY

La recherche documentaire montre qu'il existe une documentation de réparation de carrosserie dédiée à la génération CN7 2021–2027, avec des plans de points de contrôle structurels. Le catalogue 17VIN indexe un fichier « 2021 Hyundai Elantra (CN7C) Body Repair.pdf » ; la fiche CarGeometry décrit un manuel CN7 2021–2027 comprenant des données de contrôle dimensionnel. Les échantillons disponibles ne suffisent toutefois pas à reconstituer le volume mécanique installé sous une Elantra SE 2025.

Références :
- Index 17VIN, section Elantra CN7 2021 : https://en.17vin.com/automotive_repair_manual_wiring_diagrams/HYUNDAI.html
- Manuel de réparation carrosserie CN7 2021–2027, catalogue et échantillons : https://cargeometry.org/hyundai/1076-hyundai-elantra-cn7-20212027-body-repair-manual.html
- Manuel de service CN7, implantation du sous-châssis avant : https://www.helantra7.com/hyundai_elantra_cn7_sub_frame-3482.html
- Manuel de service CN7, organisation des organes d'échappement : https://www.helantra7.com/hyundai_elantra_cn7_muffler-3332.html

Un ancien manuel « Hyundai Elantra Body Repair Manual » trouvé pendant la recherche a été écarté : sa page d'introduction précise qu'il concerne l'Elantra HD 2007 et qu'il ne s'applique à aucun autre véhicule. Ses valeurs de soubassement ne doivent donc pas être transférées à la CN7.

### Outil de calibration créé

- Script : `cad/vehicle/tools/underbody_photo_calibrator.py`
- Lancement : `python3 cad/vehicle/tools/underbody_photo_calibrator.py`
- Auto-test : `python3 cad/vehicle/tools/underbody_photo_calibrator.py --self-test`

L'outil prend quatre centres de roues comme points de contrôle, dans l'ordre avant gauche, avant droit, arrière gauche, arrière droit. Les coordonnées XY de référence sont construites avec l'empattement de 2 720 mm, la voie avant de 1 593 mm et la voie arrière de 1 603 mm.

Une homographie rectifie la vue en plan et permet de numériser :
- des surfaces sous caisse en polygones ;
- des conduites et lignes d'échappement en lignes brisées ;
- des points singuliers en points.

Les résultats sont enregistrés en JSON, CSV et image rectifiée dans `cad/vehicle/measurements/`.

### Précautions de mesure

- La photo doit montrer les quatre centres de roues et être prise le plus perpendiculairement possible au plan de référence.
- L'homographie est calibrée sur le plan des centres de roues. Les pièces situées plus haut ou plus bas peuvent apparaître décalées par parallaxe ; les coordonnées XY issues d'une photo en perspective restent approximatives.
- Les quatre repères ajustent exactement la transformation : le résidu de ces mêmes quatre points ne fournit pas une estimation indépendante de l'erreur.
- Une distorsion grand-angle, une voiture inclinée sur le pont, une suspension non symétrique ou une photo oblique peuvent fausser la carte.
- La photo ne fournit pas la cote Z. Les hauteurs doivent provenir d'une mesure indépendante (jauge, règle, scan 3D, plan coté ou CAO fiable). Le champ Z de l'outil reste vide tant qu'aucune mesure indépendante n'est fournie.
- Une photo de SEL Sport, une photo d'un véhicule accidenté ou un cliché d'une autre génération ne doit pas être présentée comme relevé coté de l'Elantra SE 2025.

**Données nécessaires pour le prochain recalage :** une vue inférieure quasi orthogonale, assez large pour voir les quatre centres de roues, puis des mesures locales de hauteur au droit du sous-châssis avant et du tunnel d'échappement. Sans cette entrée, le modèle v1 demeure une maquette d'étude et non une géométrie mesurée.


## 15. Correspondance photographies ↔ composants CAO — v1

Les trois photographies téléchargées ont été annotées et rapprochées des composants du modèle. Les annotations sont consultables dans `assets/references/underbody_photos/annotated/` ; la planche comparative complète est `assets/references/underbody_photos/underbody_photo_to_cad_comparison_v1.jpg`.

### Correspondance visuelle
- **Elantra SEL Sport 2025 — photo IAAI sous pont :** montre les panneaux de protection sous moteur, le groupe moteur/transmission, une structure transversale avant et une portion de la conduite/du bouclier thermique d'échappement. La finition est SEL Sport, et non SE ; la photo est en perspective.
- **Elantra CN7 — photo atelier train avant :** montre les deux roues avant, une partie du sous-châssis et les bras inférieurs. La finition et l'année précise ne sont pas établies ; la photo étaye la topologie générale, pas les positions des sous-composants.
- **Elantra SEL 2021 — rapport NHTSA :** montre le réservoir et un écran thermique adjacent. Il s'agit d'une autre année et finition ; cette image sert seulement de repère qualitatif de la zone réservoir/arrière.

### Traçabilité des 25 composants
Le fichier `cad/vehicle/references/underbody_photo_component_evidence_v1.json` donne, pour chaque identifiant de composant, les références de zone photo, les références de manuel de service, la classe de confiance et l'état de la géométrie.
- 22 composants possèdent au moins une référence visuelle de zone.
- 3 composants restent appuyés uniquement par la documentation de service : tronçon arrière de la conduite d'échappement, silencieux arrière et traverse de torsion arrière.
- Le manuel CN7 sert à distinguer les organes (crémaillère, barre stabilisatrice, bras inférieurs, silencieux avant/central/arrière). Une photo d'ensemble ne suffit pas à identifier ces pièces individuellement.

### Règle appliquée à la géométrie
Les photos ne sont ni orthogonales, ni calibrées sur les quatre centres de roues. Aucune coordonnée des images n'a été projetée en millimètres. Aucune hauteur Z n'a été déduite. Les 25 composants conservent leurs coordonnées et sections v1 hypothétiques ; le rapport indique `geometry_recalibrated_from_photos = false` pour chacun.

La planche ne constitue pas une inspection cotée de l'Elantra SE 2025. Elle sert à contrôler la cohérence des familles et des zones représentées, et à prioriser les futures mesures du sous-châssis avant, des protections moteur et du tunnel d'échappement.


## 16. Références OEM filtrées sur l'Elantra SE 2025 — 2.0L atmosphérique

Une matrice de compatibilité a été établie à partir des catalogues de pièces filtrés sur la configuration 2025 Elantra SE 2.0L L4 essence. Fichiers : `cad/vehicle/specifications/oem_fitment_2025_elantra_se_2.0_na.json` et `.csv`. Elle couvre les 25 volumes présents dans le modèle ; elle n'attribue pas de coordonnées de montage.

### Références de pièces établies
- **Cross-member avant : 62405-AA100**, catalogué pour 2.0L, sans suspension arrière multibras, sans N. Les cinq tubes CAO qui décrivent la traverse/les rails sont une décomposition conceptuelle d'un assemblage, pas cinq numéros de pièce.
- **Bras inférieur gauche : 54500-AA100 ; droit : 54501-AA100.** Le catalogue les nomme comme bras complets et indique l'essieu arrière de type torsion, production à partir d'août 2023. Dans le modèle, les deux tubes par côté sont seulement une simplification de la géométrie du bras complet.
- **Essieu arrière à torsion : 55101-AAHY0**, référencé pour Elantra torsion axle à partir du 7 août 2023 et millésimes 2024–2026. La forme, la section et les points d'ancrage ne sont pas cotés par le catalogue.
- **Échappement :** tuyau avant 28610-AA400 ; assemblies centraux 28600-AA600 (option avec catalyseur arrière) et 28650-AA600 (option sans catalyseur arrière) ; silencieux arrière 28710-AA600. Le choix de l'assembly central dépend du code d'émissions / VIN ; la finition seule ne suffit pas à lever l'alternative.
- **Écrans thermiques :** 28793-AA000 (central, 2.0L sans turbo) et 28795-AA000 (arrière, 2.0L sans turbo).

### Références conditionnelles ou non confirmées
- Les caches inférieurs 84217-AA000 (gauche) et 84227-AA000 (droit) portent une restriction « Korea built » dans la fiche consultée. Le véhicule de référence est une spécification de marché US ; l'usine d'assemblage réelle n'est pas fixée. Ces références restent donc conditionnelles au VIN/à l'usine.
- Le tuyau avant 28610-AA400 et le silencieux arrière 28710-AA600 portent aussi des restrictions « Korea built » dans la description catalogue ; ne pas les attribuer définitivement sans identification de production.
- Le shield avant 28788-BY000 apparaît pour 1.6L hybride ou 2.0L turbo, pas pour la cible 2.0L atmosphérique. Le volume CAO `front_heat_shield` est donc en filigrane et non confirmé pour cette variante.
- La fiche 2.0L consultée ne confirme pas un catalyseur ou un silencieux avant comme pièces séparées sous les identifiants CAO actuels. Les volumes `catalytic_converter` et `front_muffler` sont conservés uniquement comme géométrie illustrative tant que le catalogue VIN/build ne les confirme pas.
- La crémaillère et la barre stabilisatrice sont des familles visibles dans la documentation de service ; leur SKU exact et leur géométrie installée ne sont pas encore établis dans cette extraction.

### Classification visuelle et version de scène
La scène `cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf` et les rendus `assets/renders/vehicle_underbody_components_v1_1_*.png` codent le niveau de confiance par transparence :
- opaque : référence de pièce compatible avec la variante 2.0L filtrée ;
- translucide : restriction d'usine, option d'émissions ou identité de famille seulement ;
- filaire / très transparent : élément non confirmé comme pièce séparée ou non supporté pour la variante cible.

Le rapport `cad/reports/robot/underbody_component_collision_report_v1_1.json` fusionne la matrice OEM avec la traçabilité photo. La géométrie n'a pas été déplacée ni redimensionnée ; les positions, sections et hauteurs restent des hypothèses.

### Sources de catalogues
- Cross-member et suspension avant SE 2.0L : https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/suspension--front-suspension
- Bras inférieurs gauche/droit : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/body/front_suspension_crossmember.html
- Essieu arrière à torsion : https://www.hyundaipartsdeal.com/genuine/hyundai-torsion-axle-complete~55101-aahy0.html
- Échappement et écrans thermiques : https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/exhaust--exhaust-components
- Caches inférieurs : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--floor?assembly=5

**À résoudre avant de figer la nomenclature :** l'usine/numéro VIN de l'exemplaire de référence et la variante d'émissions qui détermine l'assembly central d'échappement. Les éclatés OEM confirment les références et compatibilités listées, pas les coordonnées XYZ d'installation.


### Contrôle de l'export OEM v1.1
- glTF 2.0 : 152 maillages et 152 matériaux ; facteurs alpha observés de 0,12 à 1,00 (huit niveaux), ce qui confirme l'export des niveaux de transparence.
- Trois rendus valides : isométrique, dessus, côté (1440 × 1000 px chacun).
- Planche de comparaison mise à jour : `assets/references/underbody_photos/underbody_photo_to_cad_comparison_v1_1.jpg` ; elle montre maintenant la scène OEM v1.1.
- Les résultats du contrôle spatial ne changent pas : 14 recouvrements planimétriques et 0 intersection AABB sous les coordonnées supposées. Ce n'est toujours pas une validation mécanique sur un véhicule réel.


## 17. Deux variantes conceptuelles d'échappement — v1

Le catalogue Hyundai OEM Parts Direct filtré sur 2025 Elantra SE 2.0L L4 essence distingue :
- 28600-AA600 : « Muffler & Pipe Assembly », 2.0L sans turbo, avec catalyseur arrière, avec SULEV.
- 28650-AA600 : « Muffler & Pipe Assembly », 2.0L sans turbo, sans catalyseur arrière ; la fiche indique également que la pièce est incluse avec le silencieux central.

La page de pièces HyundaiPartsDeal décrit par ailleurs :
- 28650-AA600 comme « Center Muffler Assembly », référence présente dans le catalogue Elantra 2024–2026 ;
- 28600-AA600 comme « Center Muffler Complete », également référencé pour Elantra 2024–2026.
Son tableau de montage associe 28650-AA600 à 2.0L NU PE MPI / SULEV 30, ce qui empêche de traiter les deux lignes du premier catalogue comme deux variantes de montage définitivement résolues sans contrôle VIN/EPC.

### Modèles générés

Script : cad/vehicle/builders/build_exhaust_option_variants.py

- Variante avec catalyseur arrière : cad/exports/vehicle/vehicle_exhaust_with_rear_cat_v1.gltf, assemblage associé dans le catalogue à 28600-AA600.
- Variante sans catalyseur arrière : cad/exports/vehicle/vehicle_exhaust_without_rear_cat_v1.gltf, assemblage associé dans le catalogue à 28650-AA600.
- Index : cad/reports/robot/exhaust_variants_index_v1.json.
- Rapports séparés : cad/reports/robot/exhaust_variant_with_rear_cat_report_v1.json et exhaust_variant_without_rear_cat_report_v1.json.
- Rendus isométrique, dessus et côté : assets/renders/vehicle_exhaust_*_v1.png.
- Planche : assets/references/exhaust_variants/exhaust_variants_comparison_v1.jpg.

La branche avec catalyseur ajoute un volume magenta intitulé rear_catalytic_converter_option et deux segments de raccordement. Ces trois éléments sont des placeholders paramétriques ; le catalogue donne la référence d'assemblage et l'option, mais pas le diamètre, la longueur, la position XYZ ou les fixations du canister arrière. La branche sans catalyseur conserve une liaison centrale en un segment conceptuel.

### Résultats de contrôle sous hypothèses

- Avec catalyseur arrière : 27 composants affichés, 16 recouvrements en plan avec les deux robots, 0 intersection AABB calculée.
- Sans catalyseur arrière : 25 composants affichés, 14 recouvrements en plan, 0 intersection AABB calculée.
- Dans les deux branches, la différence nominale entre garde au sol globale de référence (139,7 mm) et robot rétracté (110 mm) reste 29,7 mm.
- Ces nombres sont des résultats du scénario géométrique supposé ; ils ne prouvent pas la compatibilité de l'Elantra réelle. Le canister optionnel est placé au-dessus de la borne de garde au sol par hypothèse, et non par mesure.

### Références

- Hyundai OEM Parts Direct, 2025 Elantra SE 2.0L, Exhaust & Tail Pipes : https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/exhaust--exhaust-and-tail-pipes
- HyundaiPartsDeal, 28650-AA600 Center Muffler Assembly : https://www.hyundaipartsdeal.com/genuine/hyundai-muffler-assy-center~28650-aa600.html
- HyundaiPartsDeal, 28600-AA600 Center Muffler Complete : https://www.hyundaipartsdeal.com/genuine/hyundai-muffler-complete-center~28600-aa600.html
- HyundaiPartsDeal, tableau Muffler & Exhaust Pipe 2025 : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html

Décision : garder les deux branches comme scénarios d'architecture tant que le VIN, l'usine de production et le code d'émissions ne sont pas établis. Ne pas choisir l'une comme nomenclature définitive.


## 18. Comparaison des options d'échappement avec les deux robots — enveloppe prudente v1

Un contrôle commun a été réalisé sur les deux robots (avant et arrière) pour les scénarios avec et sans catalyseur arrière. Le calcul utilise les boîtes englobantes axis-aligned (AABB) des composants de la géométrie conceptuelle courante.

### Résultats par variante

| Scénario | Robot avant : recouvrements XY | Jeu AABB min. avant | Robot arrière : recouvrements XY | Jeu AABB min. arrière |
|---|---:|---:|---:|---:|
| Avec catalyseur arrière | 9 | 37 mm | 7 | 38 mm |
| Sans catalyseur arrière | 9 | 37 mm | 5 | 38 mm |
| Union prudente | 9 | 37 mm | 8 | 38 mm |

Le robot avant est le plus contraint dans les deux scénarios. Le premier élément limitant dans le modèle est le cross-member arrière du sous-châssis avant, avec un jeu AABB théorique de 37 mm au-dessus du haut du robot. Le tuyau avant d'échappement suit avec 38 mm. Le robot arrière présente un jeu AABB minimal de 38 mm : selon le scénario, il est limité par le raccordement arrière du catalyseur optionnel ou par la conduite centrale arrière.

### Différences entre scénarios

La branche avec catalyseur arrière ajoute le canister magenta et deux tronçons de raccordement autour du composant optionnel. Elle augmente les recouvrements XY côté arrière de 5 à 7, tandis que le robot avant reste à 9. Elle ne diminue pas le jeu vertical AABB minimal du scénario actuel.

La branche sans catalyseur arrière garde une conduite centrale arrière continue. Pour éviter de concevoir le châssis sur une variante incertaine, une enveloppe union a été créée : les deux conduites alternatives sont conservées en même temps, même si elles ne coexistent pas sur un véhicule réel. Cette union est une enveloppe d'exclusion prudente pour la conception, pas un montage mécanique réel.

### Contrôle des trajectoires d'entrée

Les deux trajectoires sont modélisées comme des translations rectilignes selon l'axe longitudinal X : robot avant depuis X=+2 800 mm vers le centre de l'essieu avant ; robot arrière depuis X=-2 800 mm vers le centre de l'essieu arrière. Dans ce modèle, les trajectoires présentent les mêmes zones d'interaction que les stations finales :
- avec catalyseur : 9 recouvrements XY sur la trajectoire avant et 7 sur la trajectoire arrière ;
- sans catalyseur : 9 à l'avant et 5 à l'arrière ;
- union : 9 à l'avant et 8 à l'arrière.

Ces trajectoires sont des hypothèses de mouvement. Elles ne simulent ni la détection réelle, ni la rotation/orientation des robots, ni le mouvement de la suspension ou les variations de sol.

### Règles de conception retenues pour la suite

1. Conserver la hauteur actuelle du robot à 110 mm ; ne pas l'augmenter sur la base de ces résultats. La garde au sol minimale globale publiée de 139,7 mm ne donne que 29,7 mm de marge brute au-dessus du robot.
2. Utiliser l'enveloppe union des deux lignes d'échappement comme volume interdit temporaire, jusqu'à résolution du VIN / code d'émissions.
3. Traiter le cross-member arrière du sous-châssis avant et le tuyau avant comme les zones prioritaires autour du robot avant.
4. Traiter les deux raccordements du catalyseur optionnel, la conduite centrale arrière et la traverse de torsion comme les zones prioritaires autour du robot arrière.
5. Ne pas interpréter le résultat zéro intersection AABB comme une validation physique. Les positions et hauteurs locales sont hypothétiques ; aucun jeu dynamique ou tolérance n'est inclus.

### Fichiers produits

- Script : cad/vehicle/tools/compare_exhaust_robot_clearance.py
- Rapport JSON : cad/reports/robot/exhaust_robot_clearance_comparison_v1.json
- Tableau détaillé : cad/reports/robot/data/exhaust_robot_clearance_comparison_v1.csv
- Assemblage union : cad/exports/vehicle/vehicle_exhaust_conservative_union_v1.gltf
- Rendus union : assets/renders/vehicle_exhaust_conservative_union_iso_v1.png, _top_v1.png, _side_v1.png
- Planche de comparaison : assets/references/exhaust_variants/exhaust_robot_clearance_comparison_v1.jpg

Le rapport rappelle que le jeu AABB de 37/38 mm est issu de coordonnées supposées. La contrainte globale vérifiable demeure la référence 139,7 mm moins la hauteur robot 110 mm, soit 29,7 mm sans réserve de sécurité calculée.

## 19. Nouvelle architecture compacte du robot — v2 split-frame

La v1 avait une enveloppe rétractée de 900 × 460 × 110 mm. La v2 utilise deux longerons latéraux et un tunnel longitudinal ouvert au centre.

### Architecture v2
- Enveloppe STL mesurée : 620 × 384 × 90 mm (X × Y × Z).
- Deux longerons de 560 × 40 × 42 mm, centrés à Y = ±128 mm.
- Deux traverses d'extrémité de 60 × 380 × 36 mm, placées à X = ±280 mm.
- Tunnel central ouvert de 216 mm entre les faces intérieures des longerons.
- Quatre roues motrices de diamètre 90 mm et largeur 44 mm, situées à X = ±180 mm, Y = ±170 mm.
- Modules motoréducteurs compacts montés côté intérieur des roues ; axes de transmission traversant les longerons.
- Quatre bras de prise repliés longitudinalement. Chaque articulation est portée par un support de charnière relié au longeron.
- En service, les quatre bras pivotent latéralement et leurs extensions télescopiques portent les patins au niveau des flancs intérieurs des pneus. La scène déployée illustre le principe ; la pression de contact et la zone admissible du flanc ne sont pas validées.

### Comparaison d'encombrement

| Paramètre | Robot v1 | Robot compact v2 | Évolution |
|---|---:|---:|---:|
| Longueur | 900 mm | 620 mm | −31,11 % |
| Largeur | 460 mm | 384 mm | −16,52 % |
| Hauteur | 110 mm | 90 mm | −18,18 % |
| Marge brute face à la garde au sol globale 139,7 mm | 29,7 mm | 49,7 mm | +20 mm |

La dernière ligne est une simple soustraction à une cote minimale globale ; elle ne correspond pas à un passage libre mesuré.

### Écran AABB des pièces du robot face au soubassement v1.1

| Station | v1 : zones avec recouvrement XY | v2 : zones avec recouvrement XY | Jeu AABB vertical minimal v2 |
|---|---:|---:|---:|
| Avant | 9 | 7 | 65 mm |
| Arrière | 8 | 6 | 75 mm |

À l'avant, les zones restantes comprennent la protection du carter moteur, la traverse centrale avant, le tuyau d'échappement avant, la crémaillère et leurs composants voisins. À l'arrière, elles comprennent le silencieux arrière, la traverse de torsion, la conduite centrale et les écrans thermiques. Le test de trajectoire rectiligne selon X donne 8 zones à l'avant et 7 à l'arrière, avec un jeu AABB minimal supposé de 58 mm.

### Vérification interne et limites
Le STL rétracté a été relu et ses bornes mesurées : X = −310…+310 mm, Y = −192…+192 mm, Z = 0…90 mm. Le contrôle AABB des pièces du robot trouve 50 recouvrements positifs classés comme assemblages intentionnels (axes, moyeux, supports, charnières, bras télescopiques et traverses), et aucun recouvrement positif non classifié. Ce filtre AABB n'est pas un test booléen exact de maillage.

Le diamètre des roues motrices passe de 110 à 90 mm. Cela économise 20 mm sur la hauteur du robot, mais peut réduire le franchissement de seuils, joints de sol et débris ; couple, réduction, traction et charge admissible sont à recalculer. Les patins latéraux touchent conceptuellement les flancs intérieurs des pneus. La pression de contact, la déformation du pneu et la hauteur d'engagement restent à étudier.

Les jeux AABB de 65/75/58 mm sont issus de coordonnées hypothétiques, pas de mesures du véhicule. La garde au sol globale minimale de 139,7 mm ne définit pas une enveloppe libre continue. Aucune validation du passage sous la vraie Elantra n'est acquise.

### Fichiers v2
- Générateur : cad/robot/builders/build_robot_compact_v2.py
- Rapport : cad/reports/robot/robot_compact_v2_validation.json
- STL rétracté : cad/exports/robot/parking_robot_compact_v2_retracted.stl
- glTF rétracté / déployé : cad/exports/robot/parking_robot_compact_v2_retracted.gltf et parking_robot_compact_v2_deployed.gltf
- Assemblage système / dégagement : cad/assemblies/vehicle-robot/vehicle_parking_robot_compact_v2_system.gltf et vehicle_parking_robot_compact_v2_clearance.gltf
- Rendus : assets/renders/parking_robot_compact_v2_*.png et vehicle_parking_robot_compact_v2_*.png
- Comparaison v1/v2 : assets/renders/parking_robot_v1_v2_comparison.png


## 20. Interface de levage sous la bande de roulement

Le principe de serrage latéral des flancs, présent dans les premiers dessins de la v2, est remplacé comme interface de levage par un soutien sous la bande de roulement : deux bras par pneu, chacun portant trois rouleaux. Le chariot de rouleaux se déplace verticalement de 40 mm au moyen d'un coin, puis est repris par un verrou mécanique indépendant.

Le design et son pré-dimensionnement sont documentés dans docs/mechanical/wheel-lift-mechanism-design.md. Le modèle 3D est dans cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_deployed_v1.gltf, wheel_lift_module_raised_v1.gltf et vehicle_two_robot_tread_lift_system_v1.gltf.

Cette modification s'aligne sur le principe général des bras/rouleaux/butées illustré dans le brevet Hyundai WIA WO2026089261A1, sans prétendre reproduire le mécanisme commercial. Les efforts calculés dépendent d'un scénario de 1 600 kg et de charges avant/arrière 60/40 ; ils ne sont pas encore des données véhicule validées. Voir la note dédiée pour les vérifications structurelles et les limites.


## 19. Complément documentaire OEM — audit des sources publiques (1 janvier 2027)

Un audit des sources techniques publiques a été ajouté dans `docs/project/research/elantra-se-2025-underbody-documentation-source-audit-v1.md`. Il distingue les sources officielles Hyundai, les documents publiés par Hyundai via NHTSA et les miroirs/catalogues secondaires.

### Résultats vérifiés

- Le manuel interactif officiel Hyundai CN7 2025 US confirme que les positions de cric sont des plaques soudées au cadre avec deux encoches, à proximité de la roue concernée. Il interdit d'utiliser d'autres zones. Ce sont des points de cric d'urgence, pas des points d'interface ou des capacités admissibles pour nos robots.
- La page officielle d'entretien sous caisse nomme notamment les conduites de carburant, le cadre, le plancher et l'échappement ; elle ne publie pas leurs positions ni leurs cotes locales.
- Le bulletin Hyundai 25-FL-003H (mai 2025, NHTSA) montre que la dépose du réservoir implique de séparer et soutenir l'échappement arrière. Cela identifie une interaction de maintenance à intégrer dans la carte des risques, sans apporter de coordonnées dimensionnelles. L'applicabilité dépend du VIN et de la date de production.
- Hyundai indique que les Body Repair Manuals applicables sont disponibles sur Hyundai TechInfo dans `Service Information > Body`. Le portail vise les véhicules vendus aux États-Unis ; l'accès au manuel complet nécessite un compte et un abonnement. Aucun achat n'a été effectué.
- Les catalogues de pièces et manuels CN7 reproduits par des tiers restent des pistes d'identification seulement. Ils ne remplacent ni le BRM ni la vérification de fitment par VIN.

### Conséquence pour la scène et les statuts

Aucune géométrie ni aucun chiffre du modèle 3D n'a été recalibré dans cet addendum. Les 25 enveloppes de composants restent des volumes de risque qualitatifs ; la garde au sol minimale reste une valeur globale, et non un corridor libre continu. Les matériaux, épaisseurs, coordonnées installées et réactions admissibles restent inconnus. `VEH-04`, `ROB-02` et `MOB-01` demeurent bloqués.

### Prochaine acquisition documentaire

Obtenir dans TechInfo, pour l'Elantra SE 2025 US 2.0L et le VIN/build exact : le Shop Manual (points de levage, under covers, carburant, échappement, suspension avant et essieu arrière), le Body Repair Manual (dimensions sous caisse, points de contrôle, matériaux et procédures de réparation) et les références de pièces/EPC associées. Vérifier la révision, le marché, le code d'émissions et la date de production avant d'appliquer une information au modèle.

## 20. Complément — manuel de service Elantra SE 2025 et structure carrosserie (1 janvier 2027)

Les recherches supplémentaires sont consignées dans `docs/project/research/elantra-se-2025-service-manual-underbody-findings-v1.md`.

### Nouvelles informations documentaires

- L'index I-CAR propre à l'Elantra 2025 distingue les rails avant inférieur/supérieur, le longeron latéral extérieur et ses renforts, le longeron intérieur, le rail arrière et le plancher de coffre. Il répertorie les procédures OEM de remplacement partiel disponibles et les cas sans procédure de sectionnement. Il ne donne pas les dimensions, matières ou capacités des pièces.
- Un miroir tiers d'un manuel de service Elantra SE 2025 expose les rubriques `Lift and Support Points` et `Measuring Body Dimensions`. Il indique une mise en garde de basculement du véhicule sur pont lors du retrait de composants lourds arrière, car le centre de gravité se déplace. Ce rappel impose de conserver l'état de configuration dans `LOAD-003`, mais ne fournit aucun centre de gravité de notre voiture.
- Le même miroir explique la méthode de mesure de carrosserie par jauge de contrôle, dimensions projetées et distances réelles, avec prises de mesure au centre des trous. Ces indications restent secondaires et doivent être comparées à TechInfo.
- Le bulletin officiel Hyundai 25-FL-003H via NHTSA décrit le démontage de deux fixations de bride du silencieux arrière, la séparation/suspension de l'échappement et l'abaissement du réservoir. La procédure établit une interaction de maintenance entre ces ensembles, pas leur géométrie installée.

### Conséquence pour la conception

Ajouter aux volumes d'exclusion qualitatifs les zones de service et d'accès du réservoir, de l'échappement et des supports arrière. Les longerons avant/arrière, bas de caisse et plancher doivent être traités comme structure de carrosserie sensible ; aucune fixation ou découpe de robot ne peut être conçue dessus à partir du seul index I-CAR.

### Limites et statuts

Aucune coordonnée de pièce, hauteur locale, épaisseur, nuance matière ou charge admissible n'a été ajoutée à la scène. Le manuel de service miroir n'est pas l'exemplaire OEM authentifié. `VEH-04`, `ROB-02`, `MOB-01`, `MET-001` à `MET-004` et `LOAD-003` conservent leurs états bloqués/manquants existants.

## 21. Complément — métrologie carrosserie et preuve matériau (1 janvier 2027)

Les pages de service CN7 indexées distinguent les dimensions projetées des distances linéaires réelles entre points. Elles décrivent l'emploi d'une `tracking gauge`, le contrôle du jeu des sondes, la mise à longueur égale des sondes pour les distances réelles et la mesure au centre du trou. Le protocole spécifique du projet enregistre désormais le type de dimension, les points/datum, les sondes, la compensation de hauteur et les incertitudes sans confondre ces cotes de carrosserie avec des coordonnées XYZ complètes. Source secondaire à confirmer dans TechInfo : https://www.helantra7.com/hyundai_elantra_cn7_general_service_information_general_information-3275.html.

I-CAR rapporte que Hyundai représente les familles de matériaux dans les Body Repair Manuals par des illustrations codées en couleur, mais ne publie pas de valeurs MPa correspondantes dans cette documentation. Les classes `mild steel`, HSS et UHSS ne donnent donc pas, à elles seules, une nuance ni une limite d'élasticité/traction exploitable pour le calcul. Voir https://rts.i-car.com/crn-1667.html. La position Hyundai du 30 janvier 2025 sur la réparation thermique établit des restrictions de réparation différentes pour les aciers HSS et UHSS, mais ne fournit pas leurs propriétés de conception : https://rts.i-car.com/images/pdf/oem-info/hyundai/position-statements/77401.pdf.

**Conséquence :** la carte de matériaux du BRM aidera à identifier les zones de carrosserie, mais chaque propriété mécanique numérique utilisée pour dimensionner le robot doit provenir d'une preuve traçable du matériau exact et être examinée indépendamment. Aucun MPa, épaisseur ou grade n'est ajouté au modèle à partir d'une couleur ou d'une famille générique.

## 22. Complément — capture structurée de la métrologie du soubassement (1 janvier 2027)

Le protocole de capture docs/mechanical/elantra-se-2025-underbody-metrology-capture-v1.md et son validateur définissent un dossier structuré pour VEH-001 et VEH-002 : identité/build exact, état de mesure, repère physique, contrôles indépendants, caractéristiques scalaires/XYZ/scans de surface, mesures réelles/projetées et cotes OEM traçables. Le modèle vierge est cad/reports/vehicle/elantra_se_2025_underbody_metrology_capture_template_v1.json.

Le modèle est volontairement vide (TEMPLATE_EMPTY, 0 composants, 0 caractéristiques). Le validateur refuse les identités provisoires, états essentiels inconnus, points de contrôle indépendants réutilisant des points d'ajustement, données sans trois répétitions et métadonnées, cotes OEM sans applicabilité documentée, ainsi que les statuts photo/proxy/non mesuré lorsqu'ils seraient présentés comme une capture complète. Une capture complète reste en attente de revue indépendante et ne donne aucune autorité de dégagement, contact, support, levage, mouvement ou mise à jour du modèle maître.

Aucune observation, coordonnée, hauteur locale, épaisseur, géométrie OEM ou enveloppe de composant n'a été ajoutée par ce travail. Les 25 enveloppes de soubassement restent des proxies qualitatifs ; VEH-001 et VEH-002 demeurent MISSING, et VEH-04, ROB-02 et MOB-01 demeurent BLOCKED.

## 23. Complément — registre des 25 cibles d'inspection du soubassement (1 janvier 2027)

Le générateur cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py produit cad/reports/vehicle/elantra_se_2025_underbody_inspection_target_register_v1.json à partir des métadonnées du rapport de collision qualitatif. Il conserve 25 noms de composants et leurs pistes de provenance, mais exclut tous les champs de géométrie source (centerline, rayons, formes et coordonnées). Chaque entrée reste NOT_INSPECTED, sans autorité géométrique ni valeur mesurée.

L'audit du registre révèle trois clés de preuve d'identité non résolues dans le bloc de sources du rapport, trois cibles sans photo référencée (center_exhaust_pipe_rear, rear_muffler, rear_torsion_beam) et trois cibles sans candidat de pièce OEM (front_steering_rack, front_stabilizer_bar, front_engine_sump_guard). Trois fichiers photo distincts sont suivis dans Git mais non matérialisés dans le sparse-checkout de cette copie. Les états de fitment fournis par le rapport sont conservés tels quels, sans promotion en preuve de géométrie.

Aucune mesure et aucun composant installé ne sont confirmés par cet index. VEH-02 reste PARTIAL, VEH-001/VEH-002 restent MISSING et VEH-04/ROB-02/MOB-01 restent BLOCKED. Voir docs/mechanical/elantra-se-2025-underbody-inspection-target-register-v1.md pour la procédure d'utilisation et les limites.

## 24. Complément — résolution des références documentaires de l'index (1 janvier 2027)

L'audit de provenance docs/project/research/elantra-underbody-source-reference-resolution-v1.md localise les trois clés précédemment absentes du dictionnaire de sources du rapport : le manuel CN7 « Engine Room Under Cover », la fiche de catalogue de caches gauche/droit filtrée sur Elantra SE 2025 2.0L et le chapitre CN7 « Rear torsion beam axle ». Le générateur du registre de cibles associe désormais ces documents avec l'état REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED, une description de portée et des limites.

Le catalogue des caches liste 84217-AA000 à gauche et 84227-AA000 à droite, mais les décrit « Korea built, without N » ; l'usine/VIN de l'exemplaire de référence n'est pas confirmé. 55101-AAHY0 reste un candidat de catalogue pour l'Elantra à essieu torsion, non une preuve du build exact. Le miroir de service CN7 aide à nommer les familles et les procédures, sans fournir de géométrie cotée.

Bilan automatisé : zéro clé d'identité sans référence localisée, trois clés à applicabilité limitée. Cela ne résout aucune observation physique : les trois cibles sans photo référencée et les trois sans candidat OEM demeurent telles quelles. VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04/ROB-02/MOB-01 restent BLOCKED.

## 25. Complément — candidats de pièces du train avant et cache inférieur (1 janvier 2027)

La recherche de catalogues secondaires associée à la route Elantra SE 2025 2.0L a identifié les candidats `56531-AA000` (rack gear), `56500-AA000` (steering gear assembly) et `54810-AA000` (barre stabilisatrice avant, 2.0L sans suspension arrière multibras). Leurs sources, restrictions et limites VIN sont détaillées dans `docs/project/research/elantra-underbody-remaining-part-candidates-v1.md` et matérialisées dans le registre d'inspection. Ils ne prouvent pas les pièces installées sur un VIN exact et n'ajoutent aucune géométrie.

La référence `29110-AA000` décrit un « Radiator Support Splash Shield / Under Cover » avant restreint à « Korea built ». Elle est enregistrée comme référence apparentée seulement, sans équivalence prouvée avec le `front_engine_sump_guard` hypothétique. Cette cible reste donc sans candidat OEM équivalent. Les 25 cibles demeurent non inspectées et sans autorité géométrique. VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.

## 26. Complément — références visuelles externes pour échappement et traverse arrière (1 janvier 2027)

Le registre de cibles porte désormais `external_visual_references` pour `center_exhaust_pipe_rear`, `rear_muffler` et `rear_torsion_beam`. Les sources incluent une annonce Copart d'Elantra SE 2025 avec une catégorie photo Undercarriage (cible réellement visible non examinée), un éclaté de pièces 2025 Elantra 2.0L, une illustration de localisation de traverse CN7 et une galerie de traverse déposée.

Les ressources sont des liens de provenance uniquement : droits de redistribution non établis, aucune copie dans le dépôt, aucun usage métrique et aucune autorité géométrique. Les trois cibles conservent `photo_references=[]`, `NOT_INSPECTED` et restent dans `targets_without_photo_reference`. Voir `docs/project/research/elantra-underbody-missing-visual-references-v1.md`.

Le diagramme de pièces aide à distinguer les sous-ensembles d'échappement et leurs variantes d'émissions/embouts ; il ne définit aucune route, hauteur ou cote. L'illustration de traverse CN7 confirme les noms et la topologie, pas la géométrie installée. La spécification Hyundai SE 2025 corrobore l'architecture d'essieu de torsion, sans confirmer l'identité par VIN du candidat `55101-AAHY0`. Aucun statut mécanique n'est levé : VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.

## 27. Complément — recoupement des variantes de catalogue d'échappement 2.0L (1 janvier 2027)

La revue croisée de la page HyundaiPartsDeal « 2025 Elantra Gas / 2.0L - NU PE » et d'OEM Parts Online permet d'enregistrer les mentions spécifiques suivantes : `28650-AA600` et `28600-AA600` sont catalogués comme ensembles centraux avec des notes différentes de sous-assemblage/catalyseur arrière ; le premier est décrit par un catalogue comme 2.0L NU PE DOHC-MPI / LEV-3 SULEV 30 / embout single twin tip, et le second est également listé sous ce moteur et ces notes par HyundaiPartsDeal. OEM Parts Online les distingue respectivement par « without rr catalytic converter » et « with rr catalytic converter ». Cette divergence de nomenclature doit rester explicite ; aucune option d'émissions n'est choisie.

Pour le silencieux arrière, `28710-AA600` est décrit par HyundaiPartsDeal comme `Muffler Assy-Rear`, moteur 2.0L NU PE DOHC-MPI, embout single twin tip. OEM Parts Online conserve la restriction « Korea built, 2.0L without turbo ». Le candidat reste donc soumis à vérification de l'usine et du VIN, sans modifier `plant_restriction_unresolved`.

Le même catalogue 2.0L sans turbo liste `28793-AA000` comme écran thermique central et `28795-AA000` comme écran thermique arrière. Ces mentions enrichissent la provenance mais ne sont pas des plans dimensionnés ou des preuves de montage. Les ajouts sont inscrits dans `supplemental_catalog_evidence` du registre, séparés des candidats d'origine et des références visuelles. Aucune géométrie ni mesure n'en découle.

Sources et limites détaillées : `docs/project/research/elantra-exhaust-variant-catalog-crosscheck-v1.md`. VEH-02 reste PARTIAL ; VEH-001/002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.


## 28. Complément documentaire — nomenclature du cache inférieur avant (1 janvier 2027)

Le numéro `29110-AA000` apparaît comme `Panel Assy-Under Cover` pour une variante 2.0L NU PE / DOHC-MPI dans un catalogue 2025 Elantra Gas, et comme `Radiator Support Splash Shield / Under Cover` de position avant dans une route filtrée Elantra SE 2.0L avec restriction Korea-built. Le carter moteur lui-même est une ligne distincte (`21510-2J150`, `Oil Pan`, 2.0L à partir du 4 décembre 2024). Voir `docs/project/research/elantra-front-under-cover-catalog-crosscheck-v1.md`.

Cette clarification de nomenclature n'ajoute aucune enveloppe ni cote à la scène. Elle ne permet pas d'associer le panneau 29110-AA000 au proxy `front_engine_sump_guard`, ne confirme pas son montage sur le VIN/build candidat et ne prouve aucune protection distincte du carter d'huile. Aucune donnée géométrique, matériau, épaisseur, charge, interface ou jeu physique n'est ajouté ; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.


## 29. Complément documentaire — référence moteur Protector 21591-2J000 (1 janvier 2027)

Le catalogue 2025 Elantra Gas `Belt Cover & Oil Pan` liste `21591-2J000` sous le libellé `Protector` pour l'option 2.0L NU PE / DOHC-MPI / CVT 2WD ; sa fiche produit indique Elantra 2021–2026 / DOHC-MPI, sans validation VIN automatique. Le numéro opposé `21591-2M800` est associé à la variante 1.6L TCI/GDI / DCT. Voir `docs/project/research/elantra-oil-pan-protector-part-crosscheck-v1.md`.

Cette piste pourrait être pertinente pour la cible historique `front_engine_sump_guard`, mais son rôle précis et l'organe protégé restent indéterminés. Aucun emplacement, volume, cote, matériau ou fixation n'est ajouté à la scène ; l'autorité géométrique reste nulle et `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`.


## 30. Complément documentaire — diagramme du Protector 21591-2J000 (1 janvier 2027)

Le diagramme éclaté du catalogue identifie le Protector par son callout `21097` dans le même panneau que l'ensemble carter d'huile `21510`. Cette preuve est topologique et documentaire seulement : elle ne fournit pas de position installée, d'enveloppe, de cote, de matériau, de fixation ou d'organe protégé. La cible `front_engine_sump_guard` reste sans pièce OEM équivalente confirmée et ne reçoit aucune géométrie nouvelle. Détails : `docs/project/research/elantra-protector-exploded-diagram-review-v1.md`.


## 31. Complément documentaire — détail de la vue éclatée 21097 (1 janvier 2027)

Le callout `21097` pointe vers un composant dessiné distinct près du carter `21510` dans le panneau éclaté du groupe `Belt Cover & Oil Pan`. Les callouts `1140EM` et `1140FX` sont présents dans la même vue, sans relation de fixation interprétée. Les catalogues Elantra US Alabama made 2022/2023 conservent le numéro `21591-2J000` sous le même code PNC. Cela renforce la piste de nomenclature, mais n'établit ni la fonction exacte de la pièce ni sa position installée. Aucune géométrie ou cote n'est ajoutée ; `VEH-04`, `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/project/research/elantra-protector-diagram-detail-review-v1.md`.
