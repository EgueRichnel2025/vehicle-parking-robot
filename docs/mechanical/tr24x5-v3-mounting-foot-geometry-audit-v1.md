# TR24x5 V3 — audit géométrique des pieds de paliers

## Résultat

L'export GLB du module V3 contient les neuf objets de pied répertoriés dans l'audit CAO des pieds de paliers, ainsi que **18 objets séparés nommés comme boulons de pied**, soit deux objets visuels par pied.

Les 18 objets ont chacun une enveloppe locale de maillage de 6 x 6 x 6 mm. Cette dimension décrit uniquement l'objet graphique : le modèle ne les désigne pas comme M6 et ne définit ni classe mécanique, ni engagement, ni précharge.

Un dixième objet dont le nom se termine également par « mounting foot » est présent dans le GLB mais ne figure pas dans la liste des neuf pieds de l'audit CAO. Il reste identifié comme objet non classé et n'est pas ajouté au registre des interfaces.

Les dimensions des neuf pieds et leurs centres extraits sont conservés objet par objet dans le JSON associé, avec conversion des centres vers le repère du portique.

## Méthode

L'audit lit le JSON du GLB v2, extrait les bornes POSITION des maillages, puis applique la hiérarchie de transformations des nœuds. Les dimensions obtenues sont des enveloppes de maillage ; elles ne constituent pas des surfaces de contact qualifiées ni une vérification des trous.

## Ce qui n'est pas démontré

La présence d'objets graphiques de boulon ne prouve pas l'existence de trous traversants correctement dimensionnés, d'un taraudage, d'un écrou, d'une rondelle ou d'un assemblage serré. Les dimensions d'enveloppe du pied ne sont pas assimilées à une surface de contact qualifiée. Aucun grade de boulon, précharge, couple de serrage, cordon de soudure, matériau ou torseur d'effort n'est défini.

Il faut confirmer si ces objets représentent une intention de fixation réelle ou seulement un détail de présentation, puis fournir les coordonnées et dimensions des trous et la spécification de liaison retenue.

**Décision :** audit géométrique terminé, mais liaison structurale non définie. La FEA locale de la plaque reste bloquée.


> Avis de remplacement : cet audit V1 est supersédé. Il interprétait les axes d’export GLB comme le repère mécanique du module. Utiliser exclusivement la documentation V2 et son résultat, dont la transformation d’axes est vérifiée sur les limites de la plaque.
