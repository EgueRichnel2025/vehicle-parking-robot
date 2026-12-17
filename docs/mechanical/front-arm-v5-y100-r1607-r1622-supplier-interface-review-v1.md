# Y100 — revue fournisseur de l'interface R1607 / R1622 — V1

**Statut : compatibilité de famille et de taille confirmée par catalogue ; orientation inversée et usage de levage non approuvés.**

## 1. Sources Bosch consultées

Catalogue Bosch Rexroth BSHP, référence R999000485, édition 2025-11 :

- page 6 : interchangeabilité des rails et blocs dans chaque classe de précision ;
- page 8 : usage prévu des systèmes à billes et restrictions pour les applications critiques de sécurité ;
- pages 56–57 : bloc SNS R1622, dimensions, tailles et options ;
- page 120 : rail SNS R1607 prévu pour fixation par-dessous, options et dimensions ;
- instructions de montage : le catalogue demande de solliciter les instructions de montage spécifiques.

Le catalogue présente également la possibilité de monter les accessoires du bloc par-dessus ou par-dessous, mais avec une restriction dépendant du type. Cette note générale ne prouve pas à elle seule que le bloc R1622 813 20 autorise l'orientation tournée de 180 degrés autour de l'axe du rail utilisée dans notre scène.

## 2. Références candidates à valider dans le configurateur Bosch

| Élément | Référence candidate | Configuration |
|---|---|---|
| Rail SNS R1607 | R1607 803 31, longueur 116 mm | Taille 20, fixation par-dessous, précision H, rail monobloc |
| Bloc SNS R1622 | R1622 813 20 | Taille 20, précharge C1, précision H, joint standard SS, sans chaîne de billes |

La référence R1607 803 31 est construite à partir des options de catalogue : taille 20 (code 80), précision H (code 3), rail monobloc (31). La longueur à commander est spécifiée à 116 mm.

La référence R1622 813 20 suit l'exemple d'ordonnancement Bosch : taille 20 (code 8), précharge C1 (1), précision H (3), joint standard sans chaîne de billes (20).

Ces numéros sont des candidats reconstruits à partir de la table de codification. Ils doivent être confirmés par le configurateur Bosch / eShop ou le distributeur avant toute commande.

## 3. Compatibilité de famille

Le R1607 est identifié par Bosch comme un rail SNS pour fixation par-dessous. Le R1622 est un bloc SNS taille 20 et sa fiche indique qu'il peut être utilisé sur les rails SNS/SNO. Bosch indique l'interchangeabilité des blocs et rails de même taille dans la classe de précision correspondante.

La paire R1607 taille 20 / R1622 taille 20 en précision H est donc compatible au niveau de la famille, de la taille et de la classe de précision selon le catalogue.

Cela ne vaut pas validation de l'orientation, des fixations de l'adaptateur, de la charge de levage, ni de la résistance du bâti du robot.

## 4. Données dimensionnelles de référence

### Rail R1607, taille 20

- largeur A2 : 20 mm ;
- hauteur H2 sans bande : 20,55 mm ;
- filetage de fixation dans le rail : M6 ;
- pas des trous T : 60 mm ;
- décalage terminal préférentiel T1S : 28 mm ;
- formule de longueur recommandée : L = nB × T − 4 mm ;
- avec deux trous : L = 2 × 60 − 4 = 116 mm ;
- masse linéique catalogue : 2,4 kg/m.

### Bloc R1622, taille 20

- largeur A2 : 20 mm ;
- dimensions principales du bloc : A=44 mm, B=75 mm, H1=25,35 mm ;
- hauteur H2 catalogue : 20,75 mm avec bande et 20,55 mm sans bande ;
- filetage S2 : M5 ;
- motif de montage issu du dessin catalogue et de l'extraction STEP générique : 32 × 36 mm.

La géométrie STEP précédemment extraite est un modèle de famille, et non le B-Rep certifié du code R1622 813 20.

## 5. Questions à transmettre à Bosch Rexroth

1. Confirmer que R1607 803 31 à 116 mm et R1622 813 20 sont commandables ensemble pour une application avec deux rails parallèles.
2. Confirmer le positionnement du rail R1607 et l'accès aux vis M6 pour une fixation par-dessous sur notre support vertical.
3. Confirmer si le bloc R1622 813 20 autorise le retournement de 180 degrés autour de l'axe du rail, avec son interface d'attache orientée vers le côté opposé.
4. Si cette rotation n'est pas autorisée, confirmer quelles faces et quels motifs de fixation d'accessoires sont disponibles par-dessus, par-dessous et en bout pour ce code exact.
5. Fournir le STEP natif exact des références proposées et les instructions de montage correspondantes.
6. Fournir les consignes spécifiques pour une installation verticale et la solution de protection contre la chute recommandée par le fabricant.
7. Confirmer les charges et moments admissibles dans l'orientation et les conditions de montage retenues, sans extrapoler les capacités catalogue à un usage de levage non autorisé.

## 6. Décision

- Compatibilité rail/bloc au niveau taille et famille : **confirmée par catalogue**, sous réserve de la classe de précision identique.
- Fixation du R1607 par-dessous : **fonction catalogue confirmée** ; instructions de montage spécifiques encore requises.
- Montage du bloc R1622 avec face retournée de 180 degrés : **non confirmé**.
- Usage du système comme organe de levage d'un véhicule : **non autorisé par cette étude**.
- Commande fournisseur : **non lancée**.

La scène R1607 reverse-face demeure une hypothèse de packaging réussie géométriquement, pas une configuration fournisseur approuvée.

## 7. Références documentaires

Bosch Rexroth AG, Ball rail systems BSHP, R999000485/2025-11 :
- généralités / interchangeabilité / usage prévu : pages 6 et 8 ;
- R1622 SNS : pages 56–57 ;
- R1607 SNS, fixation par-dessous : page 120 ;
- instructions générales de montage : chapitre correspondant du catalogue et document séparé « Mounting instructions for ball rail systems ».

La documentation avertit qu'un bloc monté en vertical ou suspendu peut se libérer du rail si des billes sont perdues ou endommagées. Il faut sécuriser le bloc contre la chute et prévoir une protection contre la chute des charges. Le catalogue limite par ailleurs l'usage prévu du système aux fonctions de guidage et de positionnement ; une utilisation critique de sécurité n'est possible que si la documentation du produit l'autorise expressément.
