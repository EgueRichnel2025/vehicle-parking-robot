<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Feuille de route générale — Vehicle Parking Robot
Version : 1.0
Date : 10 décembre 2026
Objectif : construire une démonstration numérique 3D complète, crédible et compréhensible du système de stationnement robotisé, destinée à présenter le projet à un partenaire technique ou financier.

## 1. Vision du livrable final

Nous voulons montrer, dans un parking propre, vivant et réaliste, comment un véhicule peut être pris en charge par deux plateformes robotisées coordonnées, soulevé, transporté puis déposé dans une place de stationnement, sans manœuvre de stationnement conventionnelle effectuée par le conducteur.

La démonstration doit réunir :
- une scène extérieure de parking avec voitures, marquages et piétons ;
- le modèle 3D assemblé des plateformes ;
- un véhicule avec carrosserie et dessous suffisamment détaillés pour comprendre les interactions ;
- les mécanismes de prise des pneus et de levage ;
- le déplacement coordonné du véhicule ;
- la perception, la localisation, la planification de trajectoire et l'évitement d'obstacles ;
- plusieurs caméras, dont une vue sous le véhicule et des vues techniques ;
- une séquence narrative et une vidéo finale de présentation.

**Ce livrable est d'abord un prototype numérique.** Les simulations ne seront pas présentées comme une preuve de sécurité ou de performance physique tant que le matériel réel n'aura pas été construit et testé.

## 2. Scénario général de la démonstration

### Scène A — Le problème de stationnement
1. Montrer un parking moderne, propre, éclairé et déjà occupé par plusieurs véhicules.
2. Ajouter des piétons animés dans les zones de circulation piétonne.
3. Montrer une seule place libre entre deux voitures stationnées.
4. Faire arriver un véhicule et simuler une tentative conventionnelle de stationnement dans cet espace étroit.
5. Illustrer un contact à très faible vitesse avec l'une des voitures voisines, avec arrêt immédiat et indication visuelle du contact. Cette séquence est une illustration contrôlée du problème, pas une collision spectaculaire.
6. Revenir à l'état initial du parking pour rejouer la situation avec le système robotisé.

### Scène B — Prise en charge du véhicule
1. Le véhicule arrive dans une zone de prise en charge dégagée et s'immobilise.
2. Le conducteur sort du véhicule et rejoint une zone piétonne sécurisée.
3. Le système vérifie que la zone de travail est libre et que le véhicule est prêt à être pris en charge.
4. Les deux plateformes robotisées sont affectées à la mission : une pour chaque essieu selon l'architecture de travail actuelle.
5. Les plateformes se dirigent vers le véhicule et s'alignent avec leurs références de position.
6. Une caméra extérieure suit leur approche ; une vue supérieure montre leur position relative au véhicule.

### Scène C — Insertion et prise des roues
1. La caméra descend virtuellement sous le véhicule et révèle le dessous du châssis.
2. Montrer les plateformes entrant dans l'espace disponible sous le véhicule.
3. Afficher des vues rapprochées des roues, des rouleaux, galets suiveurs, vis TR24×5 et cales inclinées.
4. Montrer le positionnement des bras/mécanismes autour des pneus.
5. Les rouleaux viennent au contact des pneus et la prise est vérifiée par les capteurs simulés.
6. Les mécanismes soulèvent progressivement les roues.
7. Montrer l'état du verrouillage et les mesures de course/position.
8. La caméra remonte et révèle le véhicule soutenu par les deux plateformes.

### Scène D — Localisation et déplacement
1. Afficher la carte du parking, la position estimée des plateformes et celle du véhicule.
2. Montrer les obstacles détectés par les capteurs simulés.
3. Afficher la trajectoire planifiée et la trajectoire réellement suivie.
4. Déplacer les deux plateformes de façon coordonnée, en maintenant le véhicule stable.
5. Simuler les corrections de trajectoire.
6. Si un piéton ou un obstacle entre dans une zone de sécurité, les plateformes ralentissent ou s'arrêtent ; elles ne poursuivent pas leur route aveuglément.
7. Montrer l'arrivée à la place de destination.

### Scène E — Dépose et fin de mission
1. Les plateformes s'alignent dans la place cible.
2. Les roues du véhicule sont abaissées progressivement jusqu'au sol.
3. Le contact au sol et la stabilité du véhicule sont vérifiés.
4. Les mécanismes libèrent les pneus et se replient.
5. Les plateformes ressortent de sous le véhicule et quittent la zone.
6. Montrer le résultat final : le véhicule est correctement stationné entre les deux voitures.
7. Terminer par une vue générale du parking et un récapitulatif du fonctionnement.

## 3. État réel du travail au 10 décembre 2026

### Réalisé — sous-systèmes isolés
- Architecture mécanique préliminaire du robot et première enveloppe dimensionnelle.
- Modèle de commande LiftSupervisor relié à une simulation déterministe ; sept scénarios nominaux et de défaut.
- Première simulation MuJoCo d'une roue avec charge représentative, chariot et six rouleaux porteurs.
- Modèle MuJoCo v3 du mécanisme vis–cale TR24×5 à 8°, avec contrôle automatisé de dix assertions.
- Audit des interférences géométriques du modèle vis–cale et correction de la géométrie v3.
- Pré-dimensionnement analytique provisoire du moteur et de la transmission, sans sélection commerciale.
- Étude de sensibilité des pertes et du cycle de service.
- Protocole de caractérisation expérimentale préparé pour une future phase avec matériel.

### Partiellement réalisé
- Le mécanisme de levage d'une roue est simulé, mais il n'est pas encore intégré dans un assemblage 3D complet des deux plateformes.
- Les défauts du contrôleur sont simulés, mais ils ne sont pas encore reliés à la navigation et à la scène du parking.
- Des animations techniques existent, mais il n'existe pas encore de scène complète de parking avec véhicule, conducteur et piétons.
- Les dimensions de référence du véhicule sont disponibles à titre préliminaire, mais son dessous n'est pas un modèle OEM validé.
- La cinématique des vis est idéale dans MuJoCo ; les filetages réels, l'arbre commun, la goupille physique et les résistances structurelles ne sont pas encore modélisés complètement.

### À réaliser
Le modèle assemblé du robot et du véhicule, leur intégration, la scène de parking, la navigation, la coordination des plateformes, la séquence complète, les caméras et la vidéo de présentation restent à construire.

## 4. Plan de travail détaillé

### Phase 0 — Cadrage et règles du prototype numérique
- [x] Définir l'objectif de présentation du projet.
- [x] Recenser les simulations et documents déjà produits.
- [ ] Fixer les dimensions d'encombrement de la plateforme complète.
- [ ] Confirmer l'architecture exacte des deux plateformes et la façon dont chacune prend en charge les roues d'un essieu.
- [ ] Définir les hypothèses du véhicule de référence et distinguer enveloppe approximative et géométrie réellement vérifiée.
- [ ] Fixer les unités, les repères et les conventions de nommage 3D.
- [ ] Choisir le pipeline de production : MuJoCo pour la dynamique et les contacts ; Blender ou un moteur 3D équivalent pour la scène, les personnages, les caméras et le rendu ; Python pour la logique, les capteurs synthétiques et les scénarios. Confirmer la compatibilité sur le PC avant de produire les assets.

### Phase 1 — Environnement 3D du parking
- [ ] Construire le sol et le plan du parking à l'échelle.
- [ ] Créer les places, lignes, bordures, voies et zones piétonnes.
- [ ] Ajouter éclairage, matériaux, végétation et mobilier urbain.
- [ ] Modéliser les deux véhicules voisins et le véhicule pris en charge.
- [ ] Ajouter des personnages animés avec trajectoires confinées aux zones piétonnes.
- [ ] Définir la zone d'arrivée et la zone de prise en charge.
- [ ] Définir une place de destination et la place étroite utilisée pour illustrer le problème.
- [ ] Construire une scène réinitialisable afin de rejouer les deux versions du scénario.

**Critère de fin :** une scène de parking lisible et crédible, avec véhicules, piétons et places correctement dimensionnées.

### Phase 2 — Modèle 3D complet des plateformes
- [x] Fixer la famille d'architecture de levage de référence pour le modèle compact V2 : bras latéraux à pivot relevable et télescopage ; conserver le TR24×5 à rouleaux sous bande de roulement comme alternative/banc séparé.
- [ ] Construire le châssis complet et ses pièces d'assemblage.
- [ ] Intégrer les roues motrices, roulettes ou organes de direction selon l'architecture de mobilité retenue.
- [ ] La cinématique Mecanum idéale et les clés positives restent des candidats d'étude. Le rayon R0,175 mm et sa bouche femelle adaptée passent les écrans géométriques nominaux et l'audit de paroi sur 144 positions ; la scène V3 a été réouverte, les rayons de racine/mortaise contrôlés et quatre gabarits booléens répétitifs testés sans épaisseur volumique d'intersection. Un audit supplémentaire des maillages mâle/femelle sauvegardés couvre 196 booléens exacts sur les 144 clés : aucune interférence volumique nominale ni pour les translations échantillonnées jusqu'à 0,15 mm, puis interférence dès 0,16 mm dans les huit directions. L'écran angulaire/combiné ajoute 156 booléens : le premier lacet interférent échantillonné est ±0,25°, les premières inclinaisons X/Z interférentes ±0,35° ; quatre combinaisons translation+angles produisent une interférence, dont deux cas quasi-tangents de faible volume à raffiner. Ces grilles sont finies et exploratoires, pas des tolérances de fabrication ; empilage dimensionnel, contact chargé et résistance restent ouverts. Un nouvel écran dimensionnel ajoute 172 booléens exacts (4 gabarits / 144 clés) et vérifie 172 plaques femelles sur 4 644 rayons, erreur max 0,002003 mm : les tailles isolées ±0,10 mm restent sans volume ; les empilages donnant 0,05 mm de jeu par côté passent ; les jeux nuls restent partiellement incertains ; à −0,03 mm par côté, les empilages radial, tangentiel et deux axes interfèrent dans 4/4 gabarits. Un jeu axial nul reste sans volume, tandis qu'un dépassement axial de 0,02 mm interfère dans 4/4 gabarits. Résultats : 36 interférences fermées, 12 sorties booléennes topologiquement incertaines et 5 quasi-tangences de faible volume. Ces valeurs restent des sensibilités discrètes, pas des tolérances de plan ; un écran combiné dimensions/profondeurs × translation/lacet/inclinaisons ajoute 140 booléens exacts sur quatre gabarits (16 interfaces / 144 clés), vérifie 140 plaques femelles et 3 780 rayons (erreur max 0,00000331 mm). Le premier moteur Exact avait produit 40 intersections fermées, 76 sorties positives non-manifold et 24 cas vides ; le second moteur Manifold, appliqué aux 140 mêmes cas, produit 115 intersections fermées, 25 cas vides et aucune sortie positive incertaine (75/76 sorties Exact incertaines sont confirmées comme volumes fermés et une devient vide). Dix-neuf intersections sont de très faible volume ≤0,01 mm³. Douze répétitions sur quatre cas limites confirment la stabilité du moteur. Ces résultats restent un écran géométrique discret interne à Blender, pas une tolérance de plan, une certification par un noyau CAO tiers ou une validation physique ; ROB-02 reste bloqué. Voir `docs/mechanical/compact-v2-mecanum-dimensional-pose-interaction-v1.md`, `docs/mechanical/compact-v2-mecanum-independent-boolean-refinement-v1.md`, `simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json` et `simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json`. ROB-02 ne se débloque pas. Cela ne sélectionne pas la locomotion, la matière ou le joint et ne débloque pas ROB-02. Voir `docs/mechanical/compact-v2-mecanum-root-fillet-r0175-candidate-v1.md`, `docs/mechanical/compact-v2-mecanum-key-fit-misalignment-screen-v1.md` et `docs/mechanical/compact-v2-mecanum-key-fit-angular-combined-screen-v1.md` et `docs/mechanical/compact-v2-mecanum-key-mortise-dimensional-stack-v1.md`.
- [ ] Modéliser les deux modules/plateformes et leur synchronisation de mission.
- [ ] Intégrer les mécanismes de levage déjà étudiés : vis, écrous, cales, galets, bras et rouleaux.
- [ ] Compléter la vérification par noyau CAO tiers : un pilote Open CASCADE couvre 20 cas représentatifs (16 intersections, 4 cas vides, accord 20/20 avec Blender Manifold), mais la matrice 140 cas reste non exécutée ; les résultats sont reconstruits depuis STL et ne valent ni tolérance ni qualification de fabrication. `ROB-02` reste `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-opencascade-boolean-refinement-v1.md`.
- [ ] Ajouter moteurs, réducteurs, courroie ou arbre commun comme modèles représentatifs.
- [x] Ajouter une première couche visuelle de capteurs, boîtiers, protections et chemins de câbles génériques pour les deux plateformes.
- [ ] Sélectionner les capteurs et équipements réels, définir l'architecture électrique et valider les montages et le routage dynamique des câbles.
- [ ] Construire les assemblages et vérifier les degrés de liberté.
- [ ] Créer des vues éclatées et des vues rapprochées.
- [ ] Documenter les composants non dimensionnés et les volumes provisoires.

**État au 27 décembre 2026 :** le jalon P0 de cohérence d'architecture est clos par `docs/decisions/compact-v2-lifting-architecture-baseline-v1.md`. Le P1 reste bloqué par l'absence de métrologie physique du châssis et de base de charges vérifiée. Le modèle maître complet et ses quatre bras mécaniquement acceptés ne sont pas terminés.

L'audit d'entrée P1 est consigné dans `docs/mechanical/compact-v2-lift-p1-input-readiness-v1.md` et `simulation/results/compact_v2_lift_p1_input_readiness_v1.json` : 0/17 mesures du membre hôte, masse exacte et charge maximale du véhicule non vérifiées, réactions roue non mesurées, et cas de charge historiques non transférables au bras latéral sans réconciliation.

Le P2 V5/V8 est maintenant dispositionné dans `docs/mechanical/compact-v2-v5-v8-interface-disposition-v1.md` et `simulation/results/compact_v2_v5_v8_interface_disposition_v1.json`. Le chevauchement selle/cordons est supprimé sous le seuil numérique dans une variante V8 isolée et réouverte indépendamment, mais l'accès et les trois séquences rectilignes testées restent bloqués. Surtout, le V5 nominal est un U ouvert 54 × 16 × 2 mm, alors que V8 suppose un RHS fermé 76 × 88 × 4,5 mm : aucun adaptateur ni transfert direct n'est retenu. P2 n'est donc pas une intégration terminée ; toute interface propre au V5 attend la métrologie P1.

La tâche ROB-05 dispose maintenant d'une couche visuelle dans `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend`, avec rapport `cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1.json`, réouverture indépendante `cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1_validation.json` et deux rendus de présentation. Ce sont des enveloppes génériques non sélectionnées ; le task register conserve ROB-05 à `PARTIAL` jusqu'à la sélection matérielle, au schéma électrique et à la validation des câbles.

L'audit `docs/mechanical/compact-v2-dual-platform-presentation-synchronization-audit-v1.md` confirme les deux bases visuelles aux stations X=±1 360 mm, 28 maillages de base par plateforme, quatre chaînes de bras proxies par robot et le même calendrier à sept frames clés pour les 24 maillages de bras animés. Ce résultat n'est pas une synchronisation de mission : les bases sont statiques, les pivots sont des repères non animés et les assemblages détaillés, la mobilité et la coordination de contrôleurs restent à faire. ROB-06 et ROB-07 demeurent PARTIAL.

**Critère de fin :** deux plateformes complètes, assemblées, animables et sans interférences géométriques non prévues.

### Phase 3 — Véhicule 3D et dessous
- [ ] Choisir/produire le modèle extérieur du véhicule de référence.
- [ ] Construire un dessous simplifié mais cohérent : plancher, longerons, traverses, échappement, suspension, roues et zones de dégagement.
- [ ] Positionner précisément les quatre roues dans le repère véhicule.
- [ ] Définir l'enveloppe de passage disponible pour les plateformes.
- [ ] Vérifier la garde au sol locale, et pas seulement la garde au sol minimale annoncée pour le véhicule.
- [ ] Préparer les matériaux transparents ou une carrosserie masquable pour les vues techniques.
- [ ] Définir les points de contact et les limites où les plateformes peuvent circuler.

**Critère de fin :** véhicule visible de l'extérieur et compréhensible par dessous, avec géométrie de dégagement explicitement qualifiée comme approximative ou vérifiée.

### Phase 4 — Intégration robot–véhicule et prise des pneus
- [ ] Placer les deux plateformes dans le parking et définir leurs chemins d'approche.
- [ ] Tester l'insertion sous le véhicule sans collision avec le sol, le plancher, l'échappement ou la suspension.
- [ ] Définir les références de position par essieu et par roue.
- [ ] Synchroniser les plateformes et empêcher une prise en charge si l'une est mal alignée.
- [ ] Animer les bras et les rouleaux jusqu'au contact des pneus.
- [ ] Détecter le contact et vérifier les états de prise simulés.
- [ ] Synchroniser les vis et les mécanismes de levage.
- [ ] Modéliser le transfert progressif de la charge et le décollement des pneus du sol.
- [ ] Vérifier la stabilité du véhicule et les quatre points de prise.
- [ ] Montrer le verrouillage et les interverrouillages.
- [ ] Définir les réactions en cas de contact absent, prise asymétrique ou verrouillage non confirmé.

**Critère de fin :** la séquence d'insertion, de prise et de levage fonctionne dans la simulation sans interférence interdite ni perte de support.

### Phase 5 — Mobilité des plateformes
- [ ] Choisir l'architecture de déplacement : différentielle, roues orientables, omnidirectionnelle ou autre, selon les contraintes géométriques.
- [ ] Définir cinématique, vitesses, accélérations, rayon de braquage et enveloppe au sol.
- [ ] Modéliser roues motrices, contacts avec le sol et limites d'adhérence.
- [ ] Construire un contrôleur de vitesse et de trajectoire.
- [ ] Synchroniser les deux plateformes pour conserver leur écartement et l'orientation du véhicule.
- [ ] Ajouter des arrêts progressifs et des limites de vitesse.
- [ ] Simuler des erreurs de suivi et des pertes d'adhérence.

**Critère de fin :** les deux plateformes transportent ensemble le véhicule sur une trajectoire test sans divergence non maîtrisée.

**État au 30 décembre 2026 :** le dépistage statique MuJoCo des galets Mecanum couvre 324 phases/chiralités/charges ; 320 cas ont un galet actif et 4 cas correspondent au transfert symétrique vers deux galets. Le calcul phase-résolu de flexion du pin utilise désormais la géométrie V3 courante (Ø7,8885 mm, portée 28,4932 mm), et non l’ancienne variante à pin Ø3 mm. Les contraintes restent des sensibilités de poutre sur charges véhicule provisoires : les roulements, matériaux, attaches, contact tangentiel et charges physiques ne sont pas qualifiés. Le candidat Mecanum n’est pas sélectionné ; MOB-01 et ROB-02 restent BLOCKED. Voir `docs/mechanical/compact-v2-mecanum-phase-aware-roller-pin-load-v1.md`. Un écran complémentaire de flexion des 144 entretoises inboard propage les réactions phase-résolues dans un modèle de porte-à-faux idéal : pour le cas avant provisoire, la demande nominale atteint 107,85 MPa à 1,0×, 161,78 MPa à 1,5× et 215,70 MPa à 2,0×. La paroi locale minimale mesurée de 0,2883 mm à la coupe oblique n’est pas représentée dans l’inertie circulaire idéalisée ; les valeurs ne qualifient donc pas la pièce et peuvent être non conservatives. Voir `docs/mechanical/compact-v2-mecanum-standoff-bending-demand-v1.md`. Un candidat géométrique racine intégrée remplace ensuite la portion obliquement amincie : 144 supports répartis dans 16 flasques sont unis par booléen Exact ; les 16 maillages rouverts sont fermés/manifold et chacun forme une seule composante. La racine Ø9,2 mm conserve une paroi géométrique minimale de 0,5557 mm et une marge radiale nominale de 0,1464 mm ; 144/144 couronnes côté cartouche restent à moins de 0,01 mm de leur enveloppe associée. Les contacts BVH cartouche (140 paires) sont conservés comme mesure brute distincte de cette vérification par proximité. Cela ne qualifie ni la résistance, ni un roulement, ni les interfaces, tolérances ou charges réelles ; `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-standoff-root-integrated-candidate-v1.md`. Un dépistage catalogue séparé compare EZO MR128ZZ, INA HK0808, INA HK0810 et SKF 608 : MR128ZZ ne couvre pas la réaction statique nominale provisoire par appui ; HK0808 passe dans l’espace axial avec seulement 0,491 mm de marge mais S0≈2,787 (<3) ; HK0810 donne S0≈4,234 à 1×, mais dépasse l’espace courant de 1,509 mm par côté et tombe à S0≈2,822/2,117 à 1,5×/2×. Son re-layout ferait croître la portée entre appuis et la longueur d’axe d’environ 8 mm, avec un déplacement normal des flasques estimé à 1,067 mm par côté. Le bossage de logement Ø13 n’offre qu’une paroi nominale de 0,5 mm et 0,21 mm de garde au rayon de bande ; Ø14 interfère nominalement. Schaeffler exige pour HK une reprise radiale seule, le support rigide de la coupelle sur toute sa circonférence et largeur, et pour le montage direct une piste d’arbre h6, IT3, Ra 0,2 μm, dureté ≥670 HV. L’axe et le support actuels ne remplissent pas ces exigences. Aucune sélection, durée de vie ou qualification n’est établie ; charges et partages restent hypothétiques. Voir `docs/mechanical/compact-v2-mecanum-inboard-bearing-catalog-compatibility-v1.md`. ROB-02 et MOB-01 restent BLOCKED. Un écran complémentaire Bunting C93200 CBM008012008 est ajouté dans docs/mechanical/compact-v2-mecanum-c93200-plain-bushing-catalog-screen-v1.md : la pression conservative avant vaut 14,85/22,27/29,69 MPa à 1×/1,5×/2× contre 27,58 MPa de maximum catalogue (échec à 2×) ; la marge axiale est 0,371 mm à longueur maximale. L’ajustement, le logement, la lubrification, la poussée et la cinématique de rotation galet/axe restent non définis ; aucune bague n’est sélectionnée. ROB-02 et MOB-01 restent BLOCKED. Une comparaison cinématique des supports de galets est ajoutée dans docs/mechanical/compact-v2-mecanum-roller-support-kinematics-v1.md : l'audit Blender en lecture seule aligne les axes sur 72 galets, 72 pins et 144 enveloppes, mais ne trouve aucun joint mécanique ni retenue axiale. Trois variantes sont comparées : axe fixe avec bagues C93200 internes (noyau central min. 9,753 mm, paroi géométrique 1,996 mm ; P dépasse le maximum catalogue à 2×), axe fixe avec HK0810 internes (noyau 5,993 mm ; S0 passe seulement à 1×), et pin/galet tournants avec C93200 externes (portée 34,613 mm, pin 36,613 mm, +6,12 mm). Aucun montage n'est sélectionné ; les ajustements, sièges, butées, couplages, charges réelles, calculs structuraux et essais restent ouverts. ROB-02 et MOB-01 restent BLOCKED.

### Phase 6 — Perception, localisation et navigation
- [ ] Définir les repères du parking, du véhicule, de chaque plateforme et de chaque capteur.
- [ ] Ajouter des caméras RGB et/ou profondeur simulées.
- [ ] Ajouter un LiDAR simulé pour la géométrie et les obstacles.
- [ ] Ajouter des capteurs de proximité pour la zone sous le véhicule.
- [ ] Ajouter encodeurs et IMU simulés.
- [ ] Générer des observations synthétiques avec bruit, latence et pertes contrôlées.
- [ ] Détecter et classifier véhicules, piétons, murs et objets.
- [ ] Construire une carte du parking et une représentation des zones libres/occupées.
- [ ] Estimer la position et l'orientation des plateformes.
- [ ] Fusionner odométrie, IMU, LiDAR et repères visuels selon le pipeline retenu.
- [ ] Détecter la place de destination et calculer une trajectoire.
- [ ] Suivre la trajectoire avec retour capteurs.
- [ ] Détecter les obstacles dynamiques et appliquer ralentissement/arrêt/replanification.
- [ ] Afficher ce que chaque plateforme voit et estime.

**Critère de fin :** la plateforme ne se déplace pas à partir d'une simple trajectoire préenregistrée sans retour : sa position est estimée, les obstacles sont représentés et le contrôleur réagit aux changements.

### Phase 7 — Coordination, sécurité et scénarios de défaut
- [ ] Créer une machine à états globale : attente, arrivée, autorisation, insertion, prise, levage, verrouillage, transport, dépose, retrait et fin.
- [ ] Définir l'échange d'état entre plateformes et superviseur central.
- [ ] Ajouter les interverrouillages : zone libre, véhicule immobilisé, prise confirmée, levage synchronisé et verrouillage confirmé.
- [ ] Simuler perte caméra/LiDAR, incohérence de localisation et perte de communication.
- [ ] Simuler obstacle ou piéton entrant dans la zone de sécurité.
- [ ] Simuler défaut moteur, asymétrie de levage et perte d'un capteur de position.
- [ ] Simuler arrêt d'urgence et reprise contrôlée.
- [ ] Vérifier que les plateformes s'arrêtent dans un état cohérent et ne déposent pas le véhicule sans autorisation.

**Critère de fin :** chaque défaut majeur a un comportement défini, visible et testé.

### Phase 8 — Orchestration et validation de la simulation complète
- [ ] Relier la scène 3D, les modèles mécaniques, la perception et les contrôleurs dans une seule chronologie.
- [ ] Créer les deux versions de la démonstration : stationnement conventionnel difficile puis intervention robotisée.
- [ ] Ajouter des traces horodatées des positions, états, contacts, forces et capteurs.
- [ ] Définir des tests automatiques pour chaque phase.
- [ ] Tester plusieurs dimensions de véhicules et tolérances géométriques si le modèle le permet.
- [ ] Tester obstacles statiques et dynamiques.
- [ ] Tester les scénarios de défaut.
- [ ] Vérifier la répétabilité de la mission après réinitialisation.
- [ ] Documenter les hypothèses, simplifications et limites.

**Critère de fin :** la mission complète est rejouable du début à la fin, avec résultats, tests et limites explicitement documentés.

### Phase 9 — Caméras, rendu et vidéo de présentation
- [ ] Caméra générale du parking.
- [ ] Caméra latérale de la manœuvre et du transport.
- [ ] Caméra supérieure pour la coordination et les trajectoires.
- [ ] Caméra embarquée sur chaque plateforme.
- [ ] Caméra sous le véhicule.
- [ ] Gros plans sur les rouleaux, pneus, cales, vis et verrouillage.
- [ ] Vue technique/HUD : perception, carte, position, orientation, trajectoire et états.
- [ ] Réaliser un storyboard et une liste de plans.
- [ ] Enregistrer une séquence cinématique complète.
- [ ] Ajouter légendes et explications à l'écran.
- [ ] Monter la vidéo finale et exporter une version haute résolution.
- [ ] Préparer une courte démonstration en direct et un dossier de présentation au partenaire.

**Critère de fin :** une personne extérieure comprend le problème, le fonctionnement mécanique, la navigation autonome et les limites du prototype numérique sans explication préalable longue.

### Phase 10 — Validation physique ultérieure
Cette phase ne commence qu'après l'obtention du matériel et la construction d'un prototype réel.
- [ ] Acheter/fabriquer les pièces et assembler un premier module.
- [ ] Vérifier les dimensions, jeux et alignements.
- [ ] Tester les actionneurs et capteurs sans charge.
- [ ] Tester levage progressif sur banc sécurisé avec instrumentation.
- [ ] Qualifier verrouillage, stabilité, freinage et arrêt d'urgence.
- [ ] Faire des essais de charge contrôlés et documentés.
- [ ] Comparer mesures et simulation, puis recalibrer les modèles.
- [ ] Tester l'intégration des deux plateformes sur véhicule d'essai dans un environnement contrôlé.
- [ ] Effectuer une analyse de risques et une validation indépendante avant toute utilisation opérationnelle.

## 5. Architecture technique de travail proposée

- **MuJoCo :** dynamique, contacts, articulations et mécanismes déjà étudiés.
- **Blender ou moteur 3D équivalent :** parking, personnages, matériaux, caméras et rendu de présentation.
- **Python :** logique de mission, contrôleurs, orchestration, traitement des capteurs synthétiques et tests.
- **Échange de données :** définir un format stable pour synchroniser états physiques, trajectoires et animation visuelle.
- **Pipeline à confirmer :** un prototype technique court doit vérifier l'import/export des modèles et la synchronisation des temps avant de produire toute la scène complète.

## 6. Décisions techniques à ne pas masquer

1. Architecture exacte de mobilité des plateformes : roues différentielles, orientables, omnidirectionnelles ou autre.
2. Géométrie finale des plateformes et nombre exact de mécanismes de prise.
3. Zones d'entrée sous le véhicule et dégagement réel du dessous.
4. Mode de synchronisation mécanique des vis.
5. Nature du verrouillage physique et résistance de ses éléments.
6. Capteurs réellement installés et leur emplacement.
7. Algorithme de localisation/navigation à retenir après essais comparatifs.
8. Limites de charge, vitesse, pente, adhérence et stabilité.
9. Pipeline de rendu final et format d'échange.
10. Cycle d'utilisation et stratégie énergétique.

Une décision non prise doit rester marquée « à définir » ; ne pas la remplacer silencieusement par une valeur inventée.

## 7. Règles de crédibilité pour la présentation

- Distinguer clairement résultat simulé, hypothèse, calcul analytique et mesure physique.
- Ne pas présenter le dessous du véhicule de référence comme une géométrie constructeur si elle est reconstruite ou approximative.
- Ne pas présenter une collision de démonstration comme un essai réel ; elle sert uniquement à illustrer la difficulté d'une place étroite.
- Ne pas annoncer de performance de sécurité, de charge utile ou de précision non démontrée.
- Montrer aussi les capteurs, les trajectoires et les états de contrôle, pas seulement un rendu esthétique.
- Conserver les scénarios de défaut : ils renforcent la crédibilité technique.

## 8. Définition de « démonstration complète prête à présenter »

Le projet sera considéré prêt pour une première présentation lorsque :
1. le parking et les véhicules sont visibles dans une scène 3D cohérente ;
2. les deux plateformes sont modélisées et assemblées ;
3. elles peuvent être montrées sous le véhicule et interagir avec les quatre roues dans le modèle ;
4. la prise, le levage, le transport et la dépose sont animés et reliés à des états de contrôle ;
5. la localisation, les capteurs et l'évitement d'obstacles sont visibles ;
6. la scène peut être rejouée sans intervention manuelle entre les étapes ;
7. les vues caméra montrent le processus extérieur et sous le véhicule ;
8. la vidéo explique les bénéfices et mentionne honnêtement les limites du prototype numérique.

## 9. Suivi des tâches

Le registre détaillé est dans docs/project/project-task-register-v1.csv. Mettre à jour son statut au fur et à mesure :
- DONE : terminé et vérifié dans le périmètre indiqué ;
- PARTIAL : un sous-système existe, mais l'intégration ou les validations manquent ;
- TODO : à réaliser ;
- BLOCKED : nécessite une décision, une donnée ou un prérequis ;
- FUTURE_PHYSICAL : dépendra de la disponibilité du matériel réel.

Aucune tâche ne doit passer à DONE uniquement parce qu'une animation visuelle existe : le livrable attendu doit être vérifié.


**Mise à jour du 30 décembre 2026 :** Un écran paramétrique de profondeur/diamètre de sièges internes C93200 ajoute 25 combinaisons analytiques : profondeur 8,12 mm par côté laisse 9,753245 mm de ligament axial central ; la différence radiale simple au profil d’extrémité et OD catalogue maximal reste 1,996059 mm. L’écran ne connaît pas le profil intérieur complet et ne qualifie ni paroi réelle, fit, siège, retenue ou résistance ; aucune géométrie n’est sélectionnée et ROB-02/MOB-01 restent BLOCKED. Voir docs/mechanical/compact-v2-mecanum-internal-c93200-counterbore-packaging-v1.md.

**Complément maillage galets du 30 décembre 2026 :** l'audit Blender V3 en lecture seule couvre les 72 proxies et 144 extrémités. 25 anneaux axiaux de 48 points par galet sont relevés ; huit anneaux par extrémité se trouvent dans la profondeur hypothétique de 8,12 mm. Après soustraction du rayon de siège hypothétique 6,038 mm, l'épaisseur radiale résiduelle échantillonnée est 1,996076–1,996110 mm sur les 144 extrémités. Cette mesure discrète (pas axial max 1,09 mm) n'est ni un booléen, ni une tolérance ni une preuve de résistance ; le maillage reste un proxy. Aucun siège/bague/fit n'est sélectionné ; ROB-02 et MOB-01 restent BLOCKED. Voir `docs/mechanical/compact-v2-mecanum-internal-c93200-actual-mesh-wall-v1.md`.

**Prototype booléen isolé du 30 décembre 2026 :** une copie du galet proxy Front/front_left/00 reçoit deux poches internes hypothétiques Ø12,076 × 8,12 mm avec un booléen EXACT et un outil à 384 segments. Le candidat possède 1 639 faces, zéro arête non-manifold, une seule composante et deux épaulements annulaires détectés ; volume retiré ≈1 034,970 mm³. La convergence du volume retiré de 384 à 768 segments est d'environ 0,006 %. Le nouveau `.blend` autonome a été réouvert et contrôlé ; le V3 d'origine et l'assemblage des 72 galets restent intacts. Cela reste une étude booléenne sur un proxy, sans ajustement, tenue de bague, poussée, matériau qualifié ni résistance ; ROB-02 et MOB-01 restent BLOCKED. Voir `docs/mechanical/compact-v2-mecanum-internal-c93200-counterbore-boolean-prototype-v1.md`.

**Écran de retenue axiale du pin et de poussée des galets du 30 décembre 2026 :** pour la piste d'étude à axe fixe et deux bagues internes C93200, les dimensions réconciliées donnent un pin de 30,493245 mm exactement affleurant aux faces extérieures des enveloppes de support (0 mm de dépassement), avec un jeu galet/support de 0,25 mm par côté. Une paire de rondelles hypothétiques de 0,20 mm laisserait 0,10 mm de jeu axial nominal total ; 0,25 mm consommerait toute la marge et 0,30 mm provoquerait une interférence nominale. La bague Bunting étudiée est non épaulée. Une plaque/capuchon capturant les extrémités affleurantes est seulement une piste à comparer à une refonte avec pin plus long (circlip/filetage) ; les interfaces pin→carrier, bague→galet et poussée galet→support restent distinctes et incomplètes. L'étude est analytique et géométrique sur des proxies : aucun carrier connecté, charge axiale mesurée, matériel, ajustement, admissible, essai ou libération n'est établi. `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-pin-axial-retention-thrust-screen-v1.md`, `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.py` et `simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json`.


**Écran de packaging du capot de retenue des pins Mecanum — 30 décembre 2026 :** candidat autonome étudié sur 72 pins et 144 extrémités, sans modification de la scène V3. Un capot 14×14×2 mm et bossage Ø7,95×10,719 mm conserve un jeu axial proxy de 0,10–0,104 mm ; 19 904 rayons donnent un jeu radial minimal échantillonné de 0,0604 mm dans le tunnel. Mais les 144/144 capots présentent des recouvrements de surface avec les structures existantes ; sur l'extrémité représentative Front/front_left/00, les intersections Blender EXACT sont positives et fermées avec 177,442 mm³ dans la flasque, 81,138 mm³ dans le monobloc et 764,670 mm³ dans l'anneau de roue. Les 576 trous de fixation proposés n'ont aucun siège de matière complet selon le test centre + couronne à trois profondeurs. Le capot local est donc rejeté comme retrofit ; la retenue doit être intégrée à une nouvelle architecture flasque/monobloc/porte-roue avec chemin d'efforts et accès outil explicités. Étude de packaging uniquement : aucun fastener, architecture, matière, poussée, FEA, essai ni libération n'est approuvé ; ROB-02 et MOB-01 restent BLOCKED. Voir `docs/mechanical/compact-v2-mecanum-pin-keeper-cap-packaging-v1.md`, le builder, le rapport JSON et le test associé.


**Écran du stem axial simple de retenue des pins — 30 décembre 2026 :** après le rejet du capot local, un prolongement cylindrique Ø7,95 mm sans plaque ni vis est projeté dans les 144 tunnels de support, en conservant un jeu nominal de 0,10 mm au bout des pins. Le stem seul est fermé/manifold, mais l’union Blender EXACT avec le support laisse deux composantes distinctes. Le balayage BVH trouve 52 998 paires de triangles et des recouvrements de surface avec les plaques latérales et monoblocs sur 144/144 sites. Sur un cas représentatif, les intersections EXACT avec la plaque latérale et l’anneau de roue valent respectivement 129,310313 et 532,101832 mm³. L’intersection avec le monobloc dépend de l’application préalable de la rotation de l’objet (45,666447 mm³ contre vide) et n’est donc pas retenue comme preuve volumique. Le stem est rejeté comme retrofit : il n’est pas connecté au support et traverse les structures existantes. Le V3 source reste inchangé ; aucune séquence d’assemblage, charge, matériau, FEA, essai ou libération n’est validée. `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-integrated-pin-stem-screen-v1.md`, le builder, le rapport JSON et le test associé.


**Écran géométrique d’un porte-roue commun à pins traversants — 30 décembre 2026 :** candidat construit sur les 8 roues Mecanum : 16 porte-roues (flasques à racines intégrées + monoblocs de renfort perforés), 144 passages coaxiaux Ø8,088530 mm et 72 axes cylindriques continus Ø7,888637–7,889192 mm, longueur 71,131908–71,140678 mm. Les 16 unions finales sont fermées/manifold et à une composante après suppression tracée de quatre micro-slivers coplanaires (5 sommets/3 faces, aire ~0,00403 mm² chacun, volume ≤1,11×10⁻¹⁵ mm³, étendue max ~0,309 mm). Les 144 extrémités dépassent nominalement la face extérieure du porte-roue de 0,730–1,704 mm ; 16 booléens EXACT représentatifs (pin 00, deux extrémités × 8 roues) donnent zéro volume positif et le BVH par roue ne relève aucun recouvrement de surface entre les 72 axes et les autres maillages visibles de leur ensemble. Limites : dépistage BVH scoped aux racines de roue (pas un dégagement global véhicule/outil), projections encore trop limitées pour approuver un circlip/filetage, aucune gorge, aucun filetage, aucun matériel/ajustement, aucune charge axiale mesurée, aucun chemin de poussée du galet, FEA, fatigue, essai ou validation physique. Le candidat est une architecture de packaging à étudier, pas une retenue ou une mobilité sélectionnée ; `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-through-pin-carrier-screen-v1.md`, le builder, le rapport JSON, la scène candidate et les tests associés.

**Écran des retenues normalisées aux extrémités des axes traversants — 30 décembre 2026 :** comparaison de deux retenues extérieures standard sur les 72 axes / 144 extrémités du candidat PR #36, scène ouverte en lecture seule. Pour DIN 471 taille 8, l'enveloppe axiale simplifiée m+n=1,50 mm n'est atteinte que sur 48/144 extrémités ; aucun axe ne passe aux deux extrémités (48 axes n'ont qu'un côté passant, 24 aucun). Pour DIN 6799 taille 6, m+n=1,94 mm n'est atteint par aucune extrémité (72/72 axes échouent des deux côtés). Les dépassements actuels vont de 0,730 à 1,704 mm. Le contrôle d'appui par 24 rayons BVH sur chacune des 144 extrémités trouve une face extérieure oblique : la médiane des angles entre normale de surface et axe est 45,00004° (médianes par site 44,99991–45,00073°). Aucun siège annulaire coaxial normal à l'axe n'est défini ; les clips/rondelles standard ne sont donc pas retenus comme solutions prêtes à intégrer. Prochaine porte : redessiner une portée coaxiale dans le porte-roue, puis choisir un diamètre/gorge/longueur d'axe sur plan fournisseur et vérifier accès outil et service global. Le calcul m+n est un filtre géométrique simplifié ; les rayons contrôlent des proxies et ne valident ni contact, tolérances, charge, matière, fatigue ou fonctionnement. Retenue du pin et poussée galet/bague restent indépendantes. `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-through-pin-end-retainer-screen-v1.md`, `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_through_pin_end_retainer_screen_v1.py`, `simulation/results/compact_v2_mecanum_through_pin_end_retainer_screen_v1.json` et `tests/test_mecanum_through_pin_end_retainer_screen_v1.py`.

**Contrôle global des axes traversants et rejet du siège coaxial V1 — 30 décembre 2026 :** l'audit véhicule-global en lecture seule couvre les 72 axes continus du candidat porte-roue et compare leur maillage à tous les objets maillés visibles. 32/72 axes présentent des recouvrements de surface avec quatre enveloppes de base (`Front/Rear_Compact_v2_Base_00/_03`), totalisant 3 928 paires BVH. Un booléen `INTERSECT / EXACT` par axe renvoie 32 maillages d'intersection positifs et 40 résultats vides/quasi nuls ; ces volumes sont explicitement non autoritaires car les bases sont ouvertes et non-manifold. Chaque base possède 24 sommets, 30 arêtes, 12 faces, six composantes disjointes, 24 arêtes non-manifold et 24 arêtes de bord. Le siège annulaire coaxial V1 (Ø11,0 / alésage 8,2 mm, 144 extrémités) est rejeté : 40/144 sièges recouvrent ces mêmes quatre enveloppes (4 164 paires BVH), alors que les sièges ne se recouvrent pas mutuellement et les 16 unions porte-roue restent topologiquement fermées/manifold. La scène `compact_v2_mecanum_coaxial_retainer_seat_carrier_rejected_diagnostic_v1.blend` est conservée comme preuve de rejet uniquement. Le dégagement global des axes, la géométrie du châssis et l'intégration de retenue ne sont pas validés. Prochaine porte obligatoire : reconstruire ou obtenir les solides de base fermés et autoritatifs, vérifier repères/positions, puis refaire les 72 contrôles d'axes et 144 sites. Aucun matériel de retenue, gorge/filetage, charge, matière, FEA, essai ou libération n'est approuvé ; `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-global-pin-base-clearance-v1.md`, le script d'audit, le rapport JSON et le test associé.

**Fermeture topologique des 16 membres de base et intersections Mecanum sur solides fermés — 30 décembre 2026 :** les objets Front/Rear `Compact_v2_Base_00` à `_07` contenaient déjà les six faces triangulées de leurs cuboïdes, mais leurs sommets étaient dupliqués par face. Le builder fusionne uniquement les sommets coïncidents (distance locale 1e-6) dans une scène dérivée : chacun des 16 membres passe de 24 sommets/30 arêtes/12 triangles, six composantes, 24 arêtes non-manifold et 24 de bord à 8 sommets/18 arêtes/12 triangles, une composante, aucune arête non-manifold ni de bord. Les 12 triangles, coordonnées, matrices et signatures de surface monde sont inchangés ; volumes locaux égaux à ceux des boîtes. Les scènes source de présentation et through-pin restent inchangées ; la scène candidate dérivée a été rouverte et vérifiée. Le contrôle véhicule-global BVH couvre 746 maillages : 32/72 axes ont toujours des intersections de surface (3 928 paires). Les booléens EXACT contre les volumes de base fermés confirment 32 intersections solides positives, 40 sans volume positif et zéro erreur ; tous les résultats positifs sont fermés/manifold, volume total 5 835,310 mm³ (min 95,233, médiane 213,836, max 217,798). Les 144 sièges coaxiaux V1 rejetés sont recalculés contre les mêmes solides : 40 intersections positives, 104 nulles, zéro erreur, mailles d'intersection fermées/manifold, volume cumulé 3 121,534 mm³ (min 0,0389, médiane 99,730, max 111,643). La réparation résout donc la qualité topologique, mais confirme que les axes traversants et les sièges V1 pénètrent les membres de base. Aucune ouverture, modification géométrique, retenue, charge, matériau, FEA, essai ou libération n'est décidée. Prochaine porte : nouvelle architecture de raccord roue/base supprimant ces interférences et contrôle des 72 axes/144 sites avant tout matériel de retenue. `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-closed-base-solids-screen-v1.md`, builder, rapport JSON et tests associés.


**Recherche d’interface axe/base Mecanum Compact V2 — 30 décembre 2026 :** l’audit exact de localisation confirme 32/72 intersections d’axes traversants concentrées sur `Front/Rear_Compact_v2_Base_00/_03` (8 par membre), avec motifs d’indices répétitifs : `[0,1,5,6]` pour les roues avant et `[4,5,7,8]` pour les roues arrière. Un déplacement en mémoire de 6,5 mm vers l’extérieur par côté annule les 72 intersections d’axes et 144 intersections des sièges coaxiaux V1 rejetés avec les bases, mais n’est pas viable au niveau module : l’écran global sur 640 maillages mobiles / 106 obstacles fixes met en évidence 8 nouvelles intersections `GEARBOX_ENVELOPE`/base. L’audit exact auxiliaire confirme en outre 8/8 intersections de l’arbre de sortie continu avec la base au repos (115 981,929 mm³ cumulés), inchangées par cette translation ; le déplacement introduit 8 intersections boîte/base supplémentaires (38 760,059 mm³). La translation globale est donc rejetée. Ces mesures concernent les solides proxy cuboïdes et les maillages visibles actuels, sans autorité physique/OEM. Prochaine porte : reconcevoir ensemble le passage porteur de l’arbre de sortie et l’interface des axes inclinés Mecanum avec une géométrie de châssis et un chemin d’efforts autoritatifs ; ne pas percer/entailler les bases au hasard. Aucun matériel de retenue, alésage, renfort, tolérance, matériau, FEA, essai ou libération n’est approuvé ; `ROB-02` et `MOB-01` restent `BLOCKED`. Voir `docs/mechanical/compact-v2-mecanum-axle-base-interference-geometry-v1.md`, `docs/mechanical/compact-v2-mecanum-outboard-module-shift-screen-v1.md`, `docs/mechanical/compact-v2-mecanum-outboard-module-global-clearance-v1.md`, `docs/mechanical/compact-v2-mecanum-auxiliary-shaft-base-intersections-v1.md`, les rapports JSON, scripts et tests associés.
