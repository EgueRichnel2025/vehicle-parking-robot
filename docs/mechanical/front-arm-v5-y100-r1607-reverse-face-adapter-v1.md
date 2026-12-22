# Y100 — rail R1607 monté par-dessous et interface R1622 à face inversée — V1

**Statut : écran de packaging indépendant réussi sur 412 poses.**  
**Ce concept n'est ni une définition de fabrication, ni une validation structurelle, ni une autorisation de levage.**

## 1. Pourquoi cette architecture

Les deux premiers ponts Y100 échouaient parce que leurs montants fixes occupaient le même volume que les brides et le yoke mobiles. Le changement d'architecture combine deux choix de montage à confirmer :

1. rail SNS R1607, prévu par Bosch Rexroth pour un montage par-dessous ;
2. bloc R1622 dont la face de montage est inversée de 180° autour de l'axe du rail, vers +X.

Le support fixe reste du côté -X du rail. La face de montage du bloc, les deux adaptateurs en L et leur yoke sont placés du côté +X. Le chemin mobile ne traverse donc plus l'épaisseur du support fixe.

Le catalogue Bosch Rexroth R999000485/2025-11 identifie la famille R1607 .0 comme rail SNS pour montage par-dessous. Pour la taille 20, la table de dimensions donne A2=20 mm, H2=20,55 mm sans bande de protection, filetage M6 côté rail, pas T=60 mm et décalage terminal préférentiel T1S=28 mm. Avec deux trous et le pas de 60 mm, la longueur nominale issue de la formule L=nB·T−4 mm est 116 mm.

La famille de bloc retenue pour l'étude est R1622 SNS taille 20, sur la base du STEP générique déjà analysé. Aucun code article complet n'est sélectionné.

## 2. Implantation nominale

Repère de la scène dérivée, en millimètres :

| Élément | X (mm) | Y (mm) | Z (mm) |
|---|---:|---:|---:|
| Face de montage du rail R1607 | −1109,275 | axes −170 / −70 | 54 à 170 |
| Enveloppe du rail | −1109,275 à −1088,725 | −180 à −160 / −80 à −60 | 54 à 170 |
| Axes des deux trous du rail | côté support −X | −170 / −70 | 82 et 142 |
| Face de montage du R1622 inversé | −1079,275 | axes −170 / −70 | face normale +X |
| Dégagement rail / face de montage mobile | 9,45 mm | — | — |
| Dégagement support fixe / web mobile | 30 mm | — | — |

Le bloc est représenté par une enveloppe de 25,35 × 44 × 75 mm. Son centre X a été replacé dans le repère monde absolu ; il ne s'agit pas d'un solide fournisseur importé.

## 3. Support fixe représenté

Le support est un pont transversal nominal et deux pédestaux :

- traverse : X=[−1117,275 ; −1109,275], Y=[−192 ; +148], Z=[54 ; 66] mm ;
- deux pédestaux : épaisseur X=8 mm, largeur Y=28 mm, hauteur Z≈104 mm ;
- face de montage rail à X=−1109,275 mm ;
- deux trous de passage par rail, Ø6,6 mm provisoire, aux hauteurs Z=82 et 142 mm.

Les trous Ø6,6 sont des enveloppes de passage provisoires pour les vis M6 qui entreraient dans le filetage du R1607. Longueur de vis, classe, engagement, serrage et accès réel ne sont pas définis. Les trois éléments fixes sont des enveloppes fermées séparées : leur contact géométrique n'est pas un assemblage soudé ou boulonné.

La traverse présente une empreinte nominale de 320 mm² sur chacun des deux longerons proxies. Cette valeur est une intersection d'enveloppes CAO, pas une surface physique mesurée ou une capacité portante.

## 4. Interface mobile représentée

Chaque bloc reçoit un adaptateur L :

- web : 6 × 43 × 66 mm ;
- pied : 50 × 43 × 6 mm ;
- quatre trous de passage M5 Ø5,5 par web, motif 32 × 36 mm ;
- deux positions de liaison M5 par pied, sans vis ni écrou sélectionné.

Le yoke mobile transversal est une enveloppe de 50 × 143 × 8 mm, avec quatre positions de passage M5. Le yoke se trouve entièrement du côté +X et aucun passage de rail n'est requis dans le pied.

Ces dimensions conservent les valeurs de packaging du précédent adaptateur V1 ; elles ne sont pas dimensionnées en résistance, rigidité, fatigue ou tenue des vis.

## 5. Résultat de la vérification indépendante

Le validateur a réouvert la scène dérivée et contrôlé les mêmes 412 poses que pour les variantes précédentes.

| Contrôle | Résultat |
|---|---:|
| Poses contrôlées | 412 / 412 |
| Adaptateurs et yoke contre rail, support et autres proxies fixes | 0 intersection |
| Adaptateurs et yoke contre le bras mobile | 0 intersection |
| Support fixe contre le bras mobile | 0 intersection |
| Support fixe contre les autres proxies statiques (hors longerons hôtes et contacts rail intentionnels) | 0 intersection |
| Maillages mobiles fermés et connexes | 3 / 3 |
| Maillages fixes fermés et connexes | 3 / 3 |

Répartition des 412 poses : levage 37, lacet 91, coulissement de rangement 15, extension télescopique 127, alignement vertical 14, déploiement de l'embout 91, descente 37.

Ce résultat établit uniquement l'absence d'intersection triangulaire dans les enveloppes CAO échantillonnées. Il ne prouve pas l'absence de collision entre les poses, ni la tenue mécanique sous charge.

## 6. Vérifications toujours bloquantes

- La référence complète R1607 et sa variante commandable restent à sélectionner.
- L'approbation Bosch pour l'orientation inversée du R1622 n'a pas été obtenue.
- Le STEP du bloc est générique et aucun STEP exact du rail R1607 n'est utilisé.
- Les sections, matériaux, points d'attache et épaisseurs du châssis réel ne sont pas mesurés.
- Les fixations M6 du rail, M5 des adaptateurs, la précharge, le couple et les sécurités ne sont pas dimensionnés.
- Aucun calcul de chemin de charge, contrainte, flèche, flambement, fatigue ou FEA n'est réalisé.
- L'installation verticale des blocs doit suivre les instructions du fabricant et intégrer une protection indépendante contre la chute. Cette protection n'est pas conçue dans cette étude.

**Décision :** retenir cette disposition comme meilleure piste de packaging à approfondir, sans sélectionner une architecture de fabrication ni autoriser un essai de levage.

## 7. Fichiers de preuve

- Construction : simulation/experiments/mechanical-design/build_front_arm_v5_y100_r1607_reverse_face_adapter_v1.py
- Validation indépendante : simulation/experiments/mechanical-design/validate_front_arm_v5_y100_r1607_reverse_face_adapter_v1.py
- Rapport de construction : cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_build.json
- Rapport de validation : cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_validation.json
- Scène dérivée : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_r1607_reverse_face_adapter_v1.blend
- Schéma : assets/diagrams/mechanical/front-arm-v5-y100-r1607-reverse-face-adapter-v1.svg

La scène source et les concepts précédents sont conservés sans modification.
