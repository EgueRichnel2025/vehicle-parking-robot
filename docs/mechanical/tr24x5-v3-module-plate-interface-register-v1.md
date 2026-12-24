# TR24x5 V3 — registre des interfaces de la plaque support

## Objet et décision

Ce registre rassemble les interfaces géométriques disponibles pour préparer l'analyse locale de la plaque du module TR24x5 V3. Il ne constitue ni un calcul de résistance, ni une définition de fabrication. La décision reste **bloquée pour la FEA locale** tant que les connexions et les torseurs aux interfaces physiques ne sont pas établis.

Le repère source du module est X transversal entre les deux vis, Y suivant les axes des vis TR24x5 et Z vertical. Le passage vers le repère du portique applique la rotation +90° autour de Z et la translation (-100, +220, +128) mm enregistrées dans l'audit d'intégration.

## Interfaces géométriquement identifiées

Les coordonnées des stations de palier sont des coordonnées d'axe transformées depuis le modèle V3. Elles ne sont pas les coordonnées de trous de fixation.

| Interface | Données géométriques disponibles | Données manquantes |
|---|---|---|
| Paliers fixes des deux vis | Deux stations SKF 7204 BEGAP DB/O par vis, Y = -326/-312 mm dans le repère module; un pied commun par paire | Trous, vis, précharge, épaulements, empreinte réelle, torseur au pied |
| Paliers flottants des vis | Un SKF NU 204 ECP par vis, Y = 240 mm; un pied par palier | Fixation et effort radial signé au pied |
| Arbre transversal | NU 204 ECP aux stations X = -420/-20 mm; paire fixe 7204 aux stations -250/-236 mm; trois pieds | Orientation réelle des forces d'engrènement, torseurs aux pieds et montage |
| Arbre d'entrée moteur | Deux stations Y = -366/-312 mm et deux pieds; références 6204 + NU 204 ECP dans la nomenclature | Attribution explicite de chaque type de palier à une station, réactions et montage |
| Motoréducteur central | Enveloppe d'encombrement seulement, centre et dimensions dans l'intégration | Modèle réel, masse/centre de gravité, bride, fixation et réaction de couple |
| Supports de mesure | Centres X = ±140 mm, entraxe 280 mm | Hauteur, empreinte, orientation et montage des cellules/pédestaux |
| Quatre entretoises de fondation | Quatre datums transformés; empreinte d'enveloppe 42 x 42 mm | Assemblage plaque-entretoise, assemblage entretoise-châssis, boulons/soudures, ancrages et raideurs |

Le modèle V3 compte neuf pieds géométriques de support de paliers. Les surfaces sont montrées en contact avec la plaque, mais ce contact de CAO ne décrit pas une liaison structurale.

## Efforts déjà calculés : limites de réemploi

Le résultat tr24x5_reduced_cross_shaft_v1 traite l'arbre transversal de 516,5 mm et les mêmes quatre stations de palier que le module V3. Il fournit des réactions préliminaires de poutre pour des scénarios analytiques. Il ne fournit pas les six composantes concurrentes du torseur de chaque logement vers la plaque, ni la flexibilité du logement, ni la géométrie des attaches. Les directions des forces d'engrènement sont simplifiées dans cette étude.

L'ancien résultat tr24x5_bearing_load_screen_v2 utilise un arbre transversal physique de 496 mm. Il n'est pas transféré au modèle V3 qui en utilise 516,5 mm. Ses résultats sur vis et arbre d'entrée ne sont donc pas insérés comme charges de la plaque V3.

Les cas nommés 420 kg et 720 kg sont des scénarios d'étude antérieurs. Ils ne constituent pas une charge nominale autorisée, une capacité SWL ou une charge d'épreuve.

## Données nécessaires avant la FEA locale

1. Plans d'interface des neuf pieds de paliers : empreintes, trous, boulonnerie, précharge ou soudures, tolérances et surfaces de contact.
2. Dessin réel et fiche technique du motoréducteur, avec masse, centre de gravité, bride et réaction de couple.
3. Géométrie et montage des cellules de charge/pédestaux, avec direction et plage des efforts appliqués.
4. Matériau et certificat de la plaque, des entretoises et des composants connectés.
5. Torseurs à six composantes, signés et simultanés, au plan de fixation de chaque interface pour chaque cas de charge gouvernant.
6. Raideur des supports, conditions de contact, frottement et précharge documentés.
7. Connexions des entretoises au portique, ancrages et rigidité de la fondation.

Le JSON conserve les stations transformées, les sources et les champs non définis à null. Ne pas déduire les trous des enveloppes visuelles. Ne pas lancer une FEA locale avec des encastrements ou des charges arbitraires.
