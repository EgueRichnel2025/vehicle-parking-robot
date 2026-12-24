# TR24x5 V3 — fiche de définition des liaisons mécaniques

## À quoi sert cette fiche

La géométrie des neuf pieds de paliers et des quatre entretoises du module est connue. En revanche, le modèle actuel ne contient pas leurs assemblages mécaniques réels. Cette fiche rassemble donc les positions et dimensions géométriques déjà vérifiées, puis réserve des champs distincts pour définir les perçages, les boulons ou les soudures et les efforts transmis.

Elle est un formulaire de collecte technique, pas une proposition automatique de dimensionnement.

Les enveloppes du bâti inférieur, les deux pieds visuels, les quatre marqueurs et le plancher de scène sont publiés dans le manifeste CAO V3 (`geometry.base_frame_proxy_members`, `geometry.base_foot_envelope_proxies`, `geometry.base_anchor_marker_references`, `geometry.studio_floor_reference`). Le générateur de cette fiche lit directement ces entrées ; il ne redéfinit plus leurs coordonnées de façon indépendante.



## Ce que montre réellement la CAO

Le générateur crée les pieds comme des blocs pleins avec arêtes chanfreinées. Il ne perce pas ces blocs. Il ajoute deux cylindres graphiques séparés par pied, de rayon 3 mm et de longueur 6 mm, qui se superposent au bloc plein.

Les centres des 18 cylindres visuels sont conservés dans le JSON pour retrouver les objets dans la CAO. Ils ne constituent ni des centres de trous ni une spécification de vis. En particulier, il ne faut pas en déduire des vis M6.

Le registre contient aussi, pour chacun des neuf pieds, la boîte englobante transformée dans le repère du portique et l'empreinte XY de la face inférieure à Z = 96 mm. Les dimensions de la face sont déduites de l'enveloppe CAO après la rotation de 90° du module ; elles décrivent une surface géométrique nominale, pas une surface réellement usinée, une pression de contact ou un partage des efforts. Un contrôle AABB en vue de dessus confirme que chaque empreinte reste dans le contour extérieur de la plaque et ne recoupe pas la réservation du réducteur. La distance plane minimale au contour de cette réservation est de 15 mm pour le pied du support moteur 6204. Ces distances ne comprennent aucune tolérance de fabrication ou de montage.

## Informations à renseigner pour chacun des neuf pieds

1. Méthode retenue : boulonnage, soudage ou autre liaison documentée.
2. Plan d'interface et géométrie réelle des trous, ou préparation de soudure.
3. Référence, diamètre, classe, longueur, engagement, écrou, rondelles et précharge des fixations, ou procédure et dimensions des soudures.
4. Matériaux et certificats du pied/logement et de la plaque.
5. Torseur de calcul simultané à six composantes au plan d'interface, avec cas de charge, repère et conventions de signe.
6. Tolérances, état des surfaces, accès d'assemblage et raideur/contact justifiés.

Pour chaque entretoise, le registre vérifie aussi que son empreinte 42 × 42 mm reste dans le contour XY du longeron correspondant. La marge minimale calculée au bord de l'enveloppe du longeron est de 19 mm, sur les côtés Y. C'est une vérification d'enveloppes nominales seulement ; elle ne couvre ni les tolérances, ni les rayons de profilés, ni les soudures, ni le perçage.

## Informations à renseigner pour les quatre entretoises

Définir séparément la liaison entretoise-plaque et la liaison entretoise-traverse du portique. Le fait que l'enveloppe 42 × 42 × 16 mm soit en contact dans la CAO ne définit ni les trous ni les soudures. La fiche contient donc huit blocs de définition d'assemblage, deux par entretoise.

## Ordre de travail retenu

D'abord établir les plans et les matériaux réels, ensuite les cas de charge et les torseurs aux interfaces, puis définir les contacts et les conditions aux limites du modèle éléments finis. Ne pas lancer l'analyse locale de la plaque avec des appuis encastrés et des forces arbitraires.

## Extension du chemin de support dans le bâti inférieur

Le registre associe maintenant chaque entretoise à l'enveloppe de longeron correspondante : les deux entretoises de coordonnées Y = -300 mm sont au-dessus du longeron longitudinal avant, celles à Y = +300 mm au-dessus du longeron arrière. L'empreinte géométrique nominale de chaque entretoise est 42 × 42 mm ; son dessous et le dessus de l'enveloppe du longeron sont tous deux à Z = 60 mm. Le jeu géométrique nominal est donc nul. Cela ne définit toujours ni la fixation, ni la pression de contact, ni le frottement, ni la raideur de l'appui.

Les volumes proxy du bâti inférieur enregistrés depuis le générateur CAO sont :

| Élément visuel | Centre (X, Y, Z) mm | Enveloppe (X, Y, Z) mm |
|---|---:|---:|
| Longeron avant | (0, -300, 35) | 1000 × 80 × 50 |
| Longeron arrière | (0, +300, 35) | 1000 × 80 × 50 |
| Traverse gauche | (-470, 0, 35) | 80 × 680 × 50 |
| Traverse droite | (+470, 0, 35) | 80 × 680 × 50 |

Le calcul d'intersection des AABB donne quatre zones de recouvrement de 70 × 80 × 50 mm, centrées à X = ±465 mm, Y = ±300 mm et Z = 35 mm. Ce sont des intersections de volumes de visualisation dans le script, pas des détails de fabrication : aucune soudure, boulonnerie, découpe, préparation de bord, tolérance ou continuité structurale n'est sélectionnée.


La traverse haute `FRAME_PROXY | upper crosshead` est désormais intégrée au registre. Son volume proxy recouvre chacun des deux montants sur 60 × 60 × 80 mm (288 000 mm³ par côté). Le modèle CAO ne représente pas une jonction de fabrication : aucune platine d'extrémité, gousset, diaphragme, découpe, soudure ou boulonnerie n'est défini.

Les deux montants `FRAME_PROXY` ont également leur face inférieure à Z = 60 mm, en contact géométrique avec le dessus des traverses de base. La zone de contact AABB est de 60 × 60 mm (3 600 mm²) par montant, avec un jeu vertical nul. Ces deux contacts sont désormais enregistrés séparément ; aucune soudure, boulonnerie, platine de pied ou rigidité rotationnelle n'est définie.

Le générateur contient enfin deux enveloppes de pied de base de 160 × 680 × 20 mm, centrées à X = ±470 mm et Z = 15 mm. Chacune chevauche le volume de la traverse correspondante sur 80 × 680 × 15 mm (volume d'intersection proxy 816 000 mm³). Il s'agit d'une interpénétration de deux solides de visualisation, pas d'une interface de contact assise : aucune platine réelle, découpe, soudure, boulonnerie ou tolérance de montage n'est définie.

Le plan `STUDIO FLOOR` de la scène Blender est centré à Z = −16 mm et mesure 20 mm d'épaisseur ; sa face supérieure se trouve donc à Z = −6 mm. Le dessous des enveloppes de pied est à Z = +5 mm, soit un écart visuel de 11 mm. Ce plan est un décor de rendu, pas une dalle relevée ni un appui physique. Le modèle ne définit donc encore aucun contact entre le bâti et le sol.

Le registre distingue maintenant les deux interfaces de pied de base vers le bâti, une fiche par enveloppe `left_base_foot_envelope_proxy` et `right_base_foot_envelope_proxy`. Chaque fiche référence les trois interactions AABB associées à son pied : une traverse transversale et les deux longerons longitudinaux. Les six interactions restent des recouvrements géométriques entre solides visuels ; elles ne sont pas six liaisons structurelles. Les champs de méthode, de fixations, de soudure, de matériaux, de tolérances et de torseurs restent volontairement vides tant que les détails réels ne sont pas fournis.


Le générateur contient aussi quatre petits cylindres nommés `ANCHOR MARKER`, aux positions X = ±470 mm, Y = ±275 mm et Z = 27 mm. Leur boîte englobante (20 × 20 × 5 mm) est entièrement contenue dans l'enveloppe de la traverse transversale correspondante. Ils sont donc intégrés au volume proxy : ils ne se trouvent ni sur sa face supérieure, ni sur sa face inférieure, ni sur une surface de contact avec le sol. Ce sont des points graphiques internes, pas des trous traversants, des axes d'ancrage ou des interfaces réelles avec la dalle. Le type d'ancrage, la platine, le support de fondation, la profondeur d'ancrage, les distances aux bords, les efforts et la procédure de pose restent inconnus.

## Conséquence pour la modélisation

Le chemin géométrique est désormais suivi depuis les pieds de paliers, la plaque et les entretoises jusqu'aux longerons, aux traverses et aux deux montants verticaux. Les quatre points `ANCHOR MARKER` ne ferment pas ce chemin : ils sont internes aux volumes proxy et ne définissent aucune interface avec le sol. Le chemin structural n'est pas fermé : sections réelles, matériaux, jonctions longeron–traverse, jonctions traverse–montant, jonctions traverse haute–montants, interface des pieds de base, contact au sol, ancrages, dalle, torseurs simultanés et raideur de fondation manquent encore. Les appuis d'un calcul éléments finis ne doivent donc pas être remplacés par des encastrements arbitraires aux repères d'ancrage. L'autorisation FEA reste explicitement fausse.
