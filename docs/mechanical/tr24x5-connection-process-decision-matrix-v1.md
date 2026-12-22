<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — matrice comparative des topologies et procédés de liaison

**Date :** 22 décembre 2026  
**Statut :** `QUALITATIVE_TOPOLOGY_AND_PROCESS_SCREEN_NO_SELECTION_NO_DIMENSIONING`  
**Décision :** `KEEP_ALL_OPTIONS_OPEN_PENDING_ACTUAL_PROFILE_SHOP_AND_SLAB_EVIDENCE`

## 1. Ce que cette étape ajoute

L'étude d'architecture V1 contenait déjà neuf topologies conceptuelles : trois pour le raccord traverse–montant, trois pour le raccord montant–base et trois pour le pied–sol. Cette matrice ne refait pas les schémas. Elle compare, pour chacune des neuf topologies, trois routes de réalisation :

- liaison principalement soudée ;
- liaison principalement boulonnée ;
- assemblage mixte (sous-ensemble soudé en atelier, interface boulonnée au montage).

Les qualificatifs « compatible », « conditionnel » ou « difficile » décrivent uniquement la compatibilité conceptuelle du procédé avec la topologie. Ce ne sont ni une note de résistance, ni une validation de fabricabilité, ni une recommandation finale.

## 2. Synthèse par interface

| Interface | Topologie | Route soudée | Route boulonnée | Route mixte |
|---|---|---|---|---|
| Traverse haute ↔ montant | Plaques latérales externes | Conceptuellement compatible | Conditionnelle : reprise dans les parois creuses à concevoir | Conceptuellement compatible : plaques soudées puis boulonnées |
| Traverse haute ↔ montant | Goussets jumelés | Conceptuellement compatible | Conditionnelle : supports et renforts locaux nécessaires | Conceptuellement compatible |
| Traverse haute ↔ montant | Diaphragmes internes | Naturelle mais accès critique | Difficile : accès intérieur et ouvertures à justifier | Conditionnelle/difficile |
| Montant ↔ base | Goussets de pied | Conceptuellement compatible | Conditionnelle : attache des supports au SHS et à la base à concevoir | Conceptuellement compatible |
| Montant ↔ base | Siège / selle | Conceptuellement compatible | Compatible sous réserve de renforcement et de contrôle de l'appui | Conceptuellement compatible |
| Montant ↔ base | Diaphragmes internes | Naturelle mais accès critique | Difficile : accès intérieur et chemin de charge à démontrer | Conditionnelle/difficile |
| Pied ↔ dalle | Ailes extérieures | Soudure possible entre pièces acier seulement | Boulonnage acier et ancrages béton à concevoir | Sous-ensemble soudé + ancrages mécaniques |
| Pied ↔ dalle | Platine agrandie | Soudure possible entre profilés et platine seulement | Liaison acier démontable + ancrages béton | Sous-ensemble soudé + ancrages mécaniques |
| Pied ↔ dalle | Clé de cisaillement | Clé soudée à la platine, appui béton à détailler | Attache de clé boulonnée conditionnelle ; ancrages séparés | Clé/platine soudées + ancrages + poche de béton/coulis |

**Point essentiel pour les pieds :** une soudure peut réunir le tube et la platine en acier, mais elle ne fixe pas à elle seule le banc à une dalle en béton existante. Il faut concevoir séparément les ancrages mécaniques, les distances aux bords, le béton, le ferraillage, le contact/coulis et, le cas échéant, la clé de cisaillement. Une liaison annoncée « soudée » ne suffit donc pas à décrire le chemin complet jusqu'au sol.

## 3. Comparaison des familles de procédé

### 3.1 Assemblage soudé

**Atouts potentiels :** continuité géométrique, encombrement extérieur parfois plus faible, peu de pièces de fixation à perdre, possibilité de préparer en atelier un sous-ensemble répétable.

**Points de vigilance :** procédure qualifiée correspondant à la nuance, à l'épaisseur et au procédé réel ; qualification du personnel ; accès à la racine et aux terminaisons ; déformation et retrait ; contraintes résiduelles ; zone affectée thermiquement ; inspection ; corrosion des cavités fermées.

**À demander à l'atelier :** procédé réellement disponible, positions soudables, procédure WPS/PQR ou voie de qualification appropriée, moyens de bridage, contrôle dimensionnel après soudage et capacité d'inspection.

### 3.2 Assemblage boulonné

**Atouts potentiels :** démontage, remplacement, assemblage sur site sans soudage, contrôle visuel possible si les fixations restent accessibles.

**Points de vigilance :** groupes de boulons et excentricités ; traction/cisaillement combinés ; matage, arrachement de bord, section nette, rupture en bloc ; glissement si pertinent ; prying ; écrasement des parois RHS/SHS ; accès d'insertion et de serrage ; trous et tolérances ; corrosion des surfaces en contact.

**À demander à l'atelier :** capacité de perçage et de positionnement, gabarits, accès aux deux côtés, méthode de serrage/contrôle, maintien des filetages et fabrication de douilles ou renforts internes si nécessaires.

Un boulon traversant une paroi creuse mince n'est pas automatiquement une connexion correcte. Les efforts de serrage et de service doivent trouver un chemin de charge dans les parois, les entretoises ou des renforts dimensionnés.

### 3.3 Assemblage mixte

**Atouts potentiels :** conserver les opérations soudées complexes dans un environnement d'atelier contrôlé, tout en gardant une interface démontable pour le montage, l'entretien ou le remplacement.

**Points de vigilance :** les soudures et les boulons doivent chacun être vérifiés ; le partage d'effort dépend de la rigidité des chemins et ne peut pas être supposé égal ; les tolérances s'accumulent entre soudage, perçage et montage ; il faut contrôler la déformation du sous-ensemble avant assemblage.

**À demander à l'atelier :** capacité de soudage et d'inspection, perçage après soudage, gabarit de contrôle, tolérances réalisables, ordre d'assemblage et méthode de serrage sur site.

## 4. Analyse ciblée des trois interfaces

### 4.1 Traverse supérieure–montant

Le raccord haut transmet un effort et un moment importants dans le modèle poutres, mais les maxima publiés proviennent de cas potentiellement différents. L'enveloppe n'est donc pas un torseur simultané à appliquer tel quel à une plaque ou à une soudure.

- **Plaques latérales externes :** voie simple à observer et éventuellement à rendre démontable. Il faut contrôler la flexion locale des faces du RHS/SHS, l'arrachement, le prying, les dégagements de l'organe mobile et l'accès aux outils.
- **Goussets jumelés :** chemin d'effort plus explicite dans l'angle, mais les goussets peuvent flamber, introduire des excentricités et concentrer les contraintes aux terminaisons de soudure.
- **Diaphragmes internes :** intéressants pour distribuer les efforts concentrés vers plusieurs parois, mais la séquence d'insertion, le soudage intérieur et l'inspection doivent être réalisables avant fermeture des profilés.

La pré-étude d'ajustage montre aussi des recouvrements géométriques différents selon le couple de sections. Il ne faut pas choisir une forme de liaison avant les dimensions réelles, les rayons d'angles et l'orientation de la traverse.

### 4.2 Montant–base

Cette interface doit transférer les efforts du montant dans les deux traverses de base qui se croisent.

- **Goussets de pied :** visibles et accessibles, mais leur emprise doit être vérifiée contre les traverses longitudinales et transversales.
- **Siège/selle :** fournit un concept de surface d'appui et peut faciliter le positionnement à l'assemblage. Il ne suffit pas à retenir le montant en cas de soulèvement ou d'inversion d'effort : une retenue dédiée doit être calculée.
- **Diaphragmes internes :** peuvent répartir la charge dans la traverse, mais il faut prouver l'accès, la continuité avec les parois et la protection anticorrosion interne.

Les interférences géométriques observées entre enveloppes de profilés sont des drapeaux de fit-up, pas des surfaces portantes admises. Les croisements de tubes creux et les coupes de parois devront être dessinés avant le détail des joints.

### 4.3 Pied–dalle

Les trois idées existantes sont les ailes extérieures, la platine élargie et la clé de cisaillement. Elles ont toutes besoin d'une conception complète du chemin vers le béton.

- **Ailes extérieures :** peuvent éloigner les ancrages de l'enveloppe des tubes, mais créent des porte-à-faux de platine, du prying et des contraintes de bord.
- **Platine agrandie :** donne de la liberté pour placer le groupe d'ancrages et répartir l'appui, au prix d'une platine plus flexible/volumineuse et de contraintes d'encombrement.
- **Clé de cisaillement :** peut fournir un chemin de cisaillement distinct si la poche, le béton et le coulis sont conçus pour cela ; la clé ne supprime pas les vérifications d'ancrage en traction/soulèvement.

Il manque notamment le plan de dalle, la résistance et l'épaisseur du béton, le ferraillage, les joints, les bords, l'état du support et les conditions de mise en place. Les repères rouges d'ancrage des anciennes scènes CAO ne sont pas des trous ni des positions approuvées.

## 5. Contexte des demandes mécaniques

Les enveloppes de référence existantes sont reprises du registre V2 :
- raccord haut : environ 9,23 kN de force résultante et 1,464 kN·m de moment résultant maximum ;
- raccord montant–base : environ 13,84 kN et 0,927 kN·m ;
- appuis au sol : environ 13,85 kN et 0,645 kN·m.

Ces maxima ne sont pas nécessairement simultanés. Les valeurs sont des actions aux nœuds de référence du modèle de poutres 3D avec déports rigides, pas des efforts dans une plaque, une soudure, un boulon ou un ancrage. Le modèle explore un multiplicateur de sensibilité jusqu'à 2,0 ; ce n'est pas un coefficient réglementaire.

Le détail ultérieur doit reprendre les vecteurs de force et de moment de la même ligne de torseur, au même cas et au même point. Pour les pieds, les réactions globales de support doivent être distribuées dans un modèle de platine/ancrages/béton, et ne peuvent pas être prises comme les tractions directes d'une tige d'ancrage.

## 6. Critères à renseigner avant tout choix

| Critère | Preuve ou information nécessaire |
|---|---|
| Sections réelles | Profil exact, nuance, épaisseur, rayons de coins, orientation, tolérances et certificat de lot |
| Code de conception | Juridiction et règles de calcul applicables, combinaisons de charges et critères de service |
| Usage | Cycle de fonctionnement, nombre de cycles, inversions, fatigue, cas accidentels et rigidité permise |
| Soudage | Procédé, qualification, accès, position, inspection, retrait, séquence et protection anticorrosion |
| Boulonnage | Type/classe, trous, distances aux bords, serrage, verrouillage, accessibilité et renfort des parois |
| Montage | Gabarits, moyens de levage, ordre d'assemblage, réglage, démontage et remplacement |
| Pied/dalle | Dessins de dalle, béton, épaisseur, ferraillage, joints, bords, ancrages et coulis |
| Environnement | Corrosion, humidité, nettoyage, cavités et accessibilité d'inspection |
| Atelier et coût | Capacités, tolérances, prix, délais, minimums de commande et coûts de reprise |

Aucun score pondéré n'est produit. Les données qui permettraient de pondérer fabrication, coût, maintenance et risque ne sont pas encore disponibles ; une note chiffrée donnerait une fausse précision.

## 7. Décisions conservées ouvertes

Les champs suivants restent volontairement vides dans `tr24x5_connection_definition_template_v1.json` :
- topologie choisie pour le raccord haut ;
- topologie choisie pour le raccord montant–base ;
- topologie choisie pour les pieds ;
- procédé de liaison choisi pour chaque interface ;
- toutes les épaisseurs, dimensions de goussets/platines/diaphragmes, soudures, boulons et ancrages.

La matrice donne le statut `NOT_SELECTED` et `NOT_DIMENSIONED` aux neuf alternatives. Son statut le plus avancé est une comparaison qualitative de concepts, pas une préparation de FEA locale.

## 8. Fichiers et reproduction

- Source des neuf topologies : `cad/assemblies/test-benches/tr24x5_connection_architecture_study_v1/tr24x5_connection_architecture_study_v1.json`
- Générateur de la matrice : `simulation/experiments/mechanical-design/build_tr24x5_connection_process_decision_matrix_v1.py`
- Résultat JSON : `simulation/results/tr24x5_connection_process_decision_matrix_v1/tr24x5_connection_process_decision_matrix_v1.json`
- Fiche d'entrées structurelles : `simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json`
- Tests : `tests/test_tr24x5_connection_process_decision_matrix_v1.py`

Reproduction :

```bash
python3 simulation/experiments/mechanical-design/build_tr24x5_connection_process_decision_matrix_v1.py
pytest -q tests/test_tr24x5_connection_process_decision_matrix_v1.py
```

## 9. Décision

**Aucune option n'est sélectionnée. Aucun joint n'est dimensionné.** Il faut d'abord obtenir les profils réels, les capacités de l'atelier, le cadre de calcul, les besoins de maintenance et les informations de dalle. Le précontrôle FEA reste bloqué jusqu'à ce que les entrées nécessaires soient renseignées et revues indépendamment.

Ne pas fabriquer, ne pas ancrer sur une dalle existante et ne pas mettre en charge le banc à partir de cette matrice.
