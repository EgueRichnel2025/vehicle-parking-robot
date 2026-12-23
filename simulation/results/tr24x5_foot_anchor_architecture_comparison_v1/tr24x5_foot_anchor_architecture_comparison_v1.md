# TR24×5 — comparaison des architectures de pied et d'ancrage

**Statut :** CONCEPT_TOPOLOGY_COMPARISON_NO_SELECTION_NO_ANCHOR_DESIGN  
**Relevé dalle :** UNSURVEYED (0/16 champs renseignés).

Aucune architecture n'est sélectionnée. La comparaison est qualitative : les données de dalle, les réactions réelles et les produits d'ancrage manquent. Aucun score artificiel n'est calculé.

## Architectures comparées

### 1. Oreilles latérales extérieures

Ajouter des oreilles/ailes latérales hors des enveloppes des longerons et de la traverse, reliées à la grille par des assemblages conçus pour transférer traction, cisaillement et moment.

**Chemin d'effort :** Dalle → ancrages → oreilles → soudures/boulons et raidisseurs → longerons/traverse → portique.

**Compatibilité géométrique :** Les fenêtres latérales existantes ne font que 40 à 55 mm bruts. Une oreille assez large pour un produit d'ancrage pourrait devoir dépasser l'empreinte actuelle ; aucun encombrement de tête, rondelle ou outil n'est vérifié.

**Atouts**
- Accès visuel et outil potentiellement meilleur qu'un trou sous un profilé.
- Peut déplacer les axes d'ancrage hors des parois des membres.

**Risques**
- Porte-à-faux local et flexion/prying de l'oreille.
- Concentration d'efforts dans la liaison oreille–grille.
- Peut augmenter l'empreinte au sol et rencontrer des obstacles de dalle.

**Vérifications requises**
- Définir l'enveloppe réelle de l'ancrage et les distances d'arête acier.
- Calculer flexion, prying, cisaillement et traction combinés de l'oreille.
- Vérifier soudures/boulons, raidisseurs et parois des profilés.
- Relever rives, joints, armatures, réseaux et épaisseur de dalle.

### 2. Platine continue sous la grille

Employer une platine continue ou segmentée sous les membres, avec ancrages uniquement dans des zones périphériques réellement libres et un transfert explicite vers les trois membres de base.

**Chemin d'effort :** Dalle → ancrages périphériques → platine → contacts/soudures des membres de base → portique.

**Compatibilité géométrique :** L'empreinte héritée de 160 × 650 mm est seulement un contour visuel. Les anciens repères centraux aux extrémités sont interdits ; les couloirs latéraux bruts ne suffisent pas à confirmer le logement d'un ancrage.

**Atouts**
- Peut répartir les réactions entre plusieurs membres de la grille.
- Peut offrir une base de montage et de contrôle géométrique commune.

**Risques**
- Platitude/contact réel difficiles à garantir sans relevé de dalle.
- Flexion locale de platine, prying et partage non uniforme des efforts.
- Masse, soudage, retrait et accessibilité des ancrages potentiellement pénalisants.

**Vérifications requises**
- Relever planéité, niveau et géométrie réelle de la dalle.
- Définir épaisseur, appuis, calage, soudures et continuité de contact.
- Calculer plaque, flexion locale, prying et groupe d'ancrages.
- Vérifier installation, inspection et remplacement des ancrages.

### 3. Appuis indépendants

Créer des pieds ou sabots distincts associés aux zones d'appui de la grille, reliés par des interfaces dédiées plutôt que de placer les ancrages dans l'empreinte des profilés.

**Chemin d'effort :** Dalle → sabots/ancrages → interfaces de liaison dédiées → longerons/traverses → portique.

**Compatibilité géométrique :** Les sabots peuvent être implantés hors des enveloppes de profilés, mais leur position et leur entraxe ne peuvent être définis avant le relevé de la dalle et la vérification des réactions réelles aux quatre appuis.

**Atouts**
- Peut séparer l'accès aux ancrages de l'encombrement des profilés.
- Permet d'adapter chaque appui aux conditions locales de la dalle.

**Risques**
- Risque de redistribution hyperstatique et de perte de contact entre appuis.
- Sensibilité au niveau de dalle et aux tolérances de hauteur.
- Interfaces locales supplémentaires à calculer et inspecter.

**Vérifications requises**
- Extraire les réactions simultanées et enveloppes par appui.
- Relever niveau, planéité, fissures, rives et obstacles à chaque emplacement.
- Définir calage, contact, réglage et verrouillage des sabots.
- Calculer les interfaces locales, groupes d'ancrages et stabilité globale.

## Porte de décision

| Critère | État |
|---|---|
| Relevé dalle | UNSURVEYED |
| Réactions réelles aux quatre appuis | Inconnues / non consolidées pour le dimensionnement du pied |
| Produit d'ancrage | Non choisi |
| Dimensions de platine/oreilles/sabots | Non définies |
| Architecture | Aucune sélection |
| Perçage / fabrication / chargement | Non autorisés |

## Données bloquantes

- Measured slab plan, thickness, levelness, edges, openings and construction joints
- Concrete strength evidence, reinforcement scan and embedded-services scan
- Actual simultaneous force and moment reactions at each of the four supports
- Anchor product approval, installation envelope, edge distances and spacing
- Actual member sections, wall thicknesses, tolerances and base-member joint details
- Workshop welding/fabrication capability and inspection evidence
- Independent structural review and site-owner authorization

## Décision et suite

Obtain a measured slab/workshop survey and actual support-reaction envelope; then develop one or more dimensioned interface concepts for independent review.

**Important :** cette étude ne dimensionne ni ancrage, ni platine, ni soudure. Les fenêtres libres du plan précédent ne démontrent pas qu'un produit d'ancrage peut y être installé. Aucun perçage, fabrication ou essai chargé n'est autorisé.

Générateur : `simulation/experiments/mechanical-design/compare_tr24x5_foot_anchor_architectures_v1.py`
