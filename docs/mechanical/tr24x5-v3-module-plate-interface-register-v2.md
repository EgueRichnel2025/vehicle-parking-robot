# TR24x5 V3 — registre des interfaces de plaque, géométrie corrigée

## Mise à jour

La V2 du registre incorpore les enveloppes réelles des neuf pieds de support de paliers extraites du GLB V3, après application de la transformation d'axes vérifiée contre les six limites de la plaque source. Elle remplace la V1 pour la géométrie des pieds.

Les interfaces d'appui de paliers sont désormais associées à un nom de nœud CAO, un centre dans le repère mécanique du module, un centre dans le repère du portique, une boîte englobante et des dimensions X × Y × Z. La face inférieure des neuf pieds est à Z = -32 mm et leur face supérieure à Z = -18 mm dans le repère module. Cela décrit le contact géométrique avec la plaque, pas la liaison mécanique.

## Association des supports d'arbre d'entrée

La nomenclature module donnait deux stations d'arbre d'entrée à Y = -366 et -312 mm sans mapping explicite dans le tableau de stations. Les objets GLB portent des noms qui associent :
- le pied portant l'étiquette 6204 locating à Y = -366 mm ;
- le pied portant l'étiquette NU 204 ECP floating à Y = -312 mm.

Le registre sépare désormais ces deux interfaces. Cette association provient du libellé CAO et doit être confirmée sur le plan d'assemblage final et les références réellement commandées.

## Boulons graphiques et limites

Dix-huit objets graphiques, deux par pied, sont exportés séparément. Leurs centres et leurs marges d'enveloppe visuelle au périmètre des pieds sont consignés. Il n'existe cependant pas de géométrie de trou vérifiée. Les dimensions graphiques ne permettent pas de conclure qu'il s'agit de vis M6, ni de calculer une distance au bord de trou.

Le registre garde donc à null :
- la topologie réelle de liaison ;
- les caractéristiques et coordonnées des fixations réelles ;
- les précharges, soudures et conditions de contact ;
- les torseurs d'efforts à six composantes au plan de chaque pied.

## Prochaine étape mécanique

Obtenir ou concevoir les plans de fixation : trous, diamètre, forme, entraxes, vis/classe/engagement ou soudures, épaisseurs locales et accès d'assemblage. Ensuite seulement, établir les torseurs simultanés aux interfaces et compléter le modèle FEA. La plaque reste non qualifiée et aucun feu vert de fabrication ou de chargement n'est donné.
