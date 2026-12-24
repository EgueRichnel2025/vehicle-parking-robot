# TR24x5 V3 — fiche de définition des liaisons mécaniques

## À quoi sert cette fiche

La géométrie des neuf pieds de paliers et des quatre entretoises du module est connue. En revanche, le modèle actuel ne contient pas leurs assemblages mécaniques réels. Cette fiche rassemble donc les positions et dimensions géométriques déjà vérifiées, puis réserve des champs distincts pour définir les perçages, les boulons ou les soudures et les efforts transmis.

Elle est un formulaire de collecte technique, pas une proposition automatique de dimensionnement.

## Ce que montre réellement la CAO

Le générateur crée les pieds comme des blocs pleins avec arêtes chanfreinées. Il ne perce pas ces blocs. Il ajoute deux cylindres graphiques séparés par pied, de rayon 3 mm et de longueur 6 mm, qui se superposent au bloc plein.

Les centres des 18 cylindres visuels sont conservés dans le JSON pour retrouver les objets dans la CAO. Ils ne constituent ni des centres de trous ni une spécification de vis. En particulier, il ne faut pas en déduire des vis M6.

## Informations à renseigner pour chacun des neuf pieds

1. Méthode retenue : boulonnage, soudage ou autre liaison documentée.
2. Plan d'interface et géométrie réelle des trous, ou préparation de soudure.
3. Référence, diamètre, classe, longueur, engagement, écrou, rondelles et précharge des fixations, ou procédure et dimensions des soudures.
4. Matériaux et certificats du pied/logement et de la plaque.
5. Torseur de calcul simultané à six composantes au plan d'interface, avec cas de charge, repère et conventions de signe.
6. Tolérances, état des surfaces, accès d'assemblage et raideur/contact justifiés.

## Informations à renseigner pour les quatre entretoises

Définir séparément la liaison entretoise-plaque et la liaison entretoise-traverse du portique. Le fait que l'enveloppe 42 × 42 × 16 mm soit en contact dans la CAO ne définit ni les trous ni les soudures. La fiche contient donc huit blocs de définition d'assemblage, deux par entretoise.

## Ordre de travail retenu

D'abord établir les plans et les matériaux réels, ensuite les cas de charge et les torseurs aux interfaces, puis définir les contacts et les conditions aux limites du modèle éléments finis. Ne pas lancer l'analyse locale de la plaque avec des appuis encastrés et des forces arbitraires.
