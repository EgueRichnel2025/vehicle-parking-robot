<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — criblage documentaire de réducteurs planétaires 4:1 v1

**Statut :** comparaison de catalogues uniquement. Aucun réducteur, adaptateur moteur, arbre de distribution ou rapport global n'est sélectionné. La présente fiche a été enrichie le 23 décembre 2026 avec les données supplémentaires du catalogue Neugart PLE 05/2026 et le statut de correction de la fiche moteur.

## 1. Périmètre du criblage

Cette étape prolonge l'écran du servomoteur SM0803GSL-KCY-BNV de 750 W et du rapport global candidat 4:1. Elle compare trois tailles Neugart PLE et un comparateur APEX AB090.

Pour le PLE060 à un étage et rapport 4:1, le catalogue donne 23 N·m continus, 38 N·m cycliques, 60 N·m maximum et 80 N·m pour arrêt d’urgence. La limite d’arrêt d’urgence est distincte des couples cyclique et maximal ; le catalogue lui associe un nombre d’événements autorisés de 1 000 sous conditions de référence. Elle ne constitue pas une fonction de freinage de service. Le catalogue donne également 98 % de rendement à un étage, une durée de vie indicative de 20 000 h sous réserve d’une configuration d’application NCP, un jeu standard <10 arcmin, une raideur torsionnelle de 2,0 à 2,7 N·m/arcmin, une inertie d’entrée de référence de 0,085 à 0,149 kg·cm² et un couple à vide moyen de 0,10 à 0,15 N·m. Les valeurs qui dépendent du rapport et de la configuration de serrage doivent être vérifiées dans Tec Data Finder/NCP.

Le PLE060 possède un arbre de sortie Ø14 h7 avec clavette 5×5×25, un centrage de sortie Ø40 h7 et quatre taraudages de fixation M5×8 ; son boîtier est Ø60 mm. À l’entrée, le catalogue offre bien un serrage Ø19 code E, mais les dimensions réelles de bride et d’arbre moteur doivent être configurées pour le SM0803 exact.

Les valeurs de vitesse sont dérivées de la trajectoire historique des vis :

- vitesse de pointe vis : 640,38 tr/min ;
- rapport candidat moteur/vis : 4:1 ;
- vitesse moteur résultante : 2 561,52 tr/min.

Le moteur SM0803 indique 3 000 tr/min nominaux et 3 900 tr/min mécaniques maximum. Sa fiche de définition donne un arbre Ø19 h6 avec clavette 6 h9, un pilote frontal Ø70 h7 et un corps carré de 80 mm. Ce sont des dimensions d'interface à faire correspondre, pas une preuve de montage compatible.

Le rapport 4:1 est conservé comme hypothèse de comparaison, pas comme décision de conception. La vitesse de sortie du réducteur est assimilée à celle des vis uniquement pour ce premier criblage : la cinématique réelle de distribution devra confirmer les rapports en aval.

## 2. Comparaison des catalogues

| Modèle | Couple continu catalogue | Couple cyclique / nominal | Vitesse d'entrée continue ou nominale | Jeu standard | Masse catalogue | Entrée nominale |
|---|---:|---:|---:|---:|---:|---|
| Neugart PLE040, 4:1 | 12,5 N·m | 15 N·m cycliques | 5 000 tr/min | <15 arcmin | 0,4 kg | Ø8 / 9 / 11 mm |
| Neugart PLE060, 4:1 | 23 N·m | 38 N·m cycliques | 4 500 tr/min | <10 arcmin | 0,9 kg | Ø11 / 14 / 19 mm |
| Neugart PLE080, 4:1 | 82 N·m | 115 N·m cycliques | 3 750 tr/min | <7 arcmin | 2,2 kg | Ø19 / 24 mm |
| APEX AB090, 4:1 | Non établi ici | 140 N·m nominaux | 4 000 tr/min nominaux | ≤4 arcmin P1 | 6,4 kg | C3 moteur-specific jusqu'à 24 mm |

Attention à la sémantique des catalogues : pour les PLE, le catalogue Neugart distingue le couple de sortie continu du couple cyclique. Les valeurs 15, 38 et 115 N·m sont les valeurs cycliques à 4:1 ; les comparaisons continues de ce document reposent sur 12,5, 23 et 82 N·m. Pour l'APEX AB090, 140 N·m est le couple de sortie nominal publié. Faute de valeur continue comparable explicitée dans cette fiche, il n'est pas assimilé à un couple continu.

Les limites de vitesse continue Neugart sont données pour le diamètre de serrage de référence. Le choix réel d'entrée peut donc modifier l'évaluation finale. Pour l'AB090, le catalogue indique une efficacité d'au moins 95 % pour un étage et une classe de protection IP65 ; ces données ne compensent pas l'absence de dimensionnement thermique sur notre cycle.

## 3. Couple de sortie : comparaison minimale, pas dimensionnement

Le couple historique de la paire de vis est comparé au couple catalogue du réducteur uniquement comme proxy minimal. Le couple réellement requis à la sortie du réducteur dépendra des rapports, rendements, pertes et efforts du mécanisme de distribution situé après le réducteur. Il peut donc être supérieur au couple total demandé aux vis.

| Cas historique indépendant | Couple total paire de vis | PLE040 utilisation / marge | PLE060 utilisation / marge | PLE080 utilisation / marge |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF 2 déjà inclus | 3,861 N·m | 30,9 % / 69,1 % | 16,8 % / 83,2 % | 4,7 % / 95,3 % |
| MuJoCo 720 kg, SF 2 déjà inclus | 5,6167 N·m | 44,9 % / 55,1 % | 24,4 % / 75,6 % | 6,8 % / 93,2 % |
| MuJoCo 720 kg + amortissement MJCF non calibré, SF 2 déjà inclus | 10,9816 N·m | 87,9 % / 12,1 % | 47,7 % / 52,3 % | 13,4 % / 86,6 % |
| Modèle analytique adverse indépendant | 6,8458 N·m | 54,8 % / 45,2 % | 29,8 % / 70,2 % | 8,3 % / 91,7 % |

Ces marges sont des écarts arithmétiques par rapport aux valeurs catalogue, pas des coefficients de sécurité. Les cas restent séparés : leurs maxima ne sont pas additionnés. Le facteur de service 2 est déjà inclus dans les trois cas MuJoCo marqués SF2 ; il ne faut pas l'appliquer une deuxième fois.

Le cas 720 kg reste une sensibilité de modèle mono-coin basée sur des hypothèses véhicule non confirmées ; ce n'est pas une charge nominale. Le cas à amortissement 0,02 N·m·s/rad est une sensibilité MJCF non calibrée, pas une mesure de frottement physique.

## 4. Vitesse et interfaces moteur-réducteur

À 4:1, l'entrée du réducteur tourne à 2 561,52 tr/min dans le scénario de pointe :

- PLE040 : sous la limite continue catalogue de 5 000 tr/min, mais aucune entrée de serrage PLE040 ne dépasse Ø11 mm ; elle ne correspond donc pas nominalement à l'arbre moteur Ø19 mm.
- PLE060 : sous la limite continue catalogue de 4 500 tr/min. Une entrée de serrage Ø19 mm est listée. C'est une correspondance de diamètre nominal seulement : la bride, le pilote, la longueur d'arbre, la tolérance réelle, la clavette et l'accouplement restent à confirmer.
- PLE080 : sous la limite continue catalogue de 3 750 tr/min. Une entrée Ø19 mm est listée, mais la même vérification complète de montage reste nécessaire.
- AB090 : sous la vitesse nominale catalogue de 4 000 tr/min. Le catalogue présente une dimension moteur C3 pouvant aller jusqu'à 24 mm ; C3 est une dimension dépendante du moteur, à vérifier dans l'outil APEX avec la référence SM0803 exacte. Ce n'est pas une confirmation de montage.

Le PLE060 semble être le premier candidat à soumettre au configurateur et au fournisseur : il conserve une capacité continue catalogue supérieure au proxy de couple du scénario 720 kg et possède une option d'entrée de 19 mm, tout en pesant beaucoup moins que le PLE080. Le PLE080 reste un comparateur de taille supérieure si les efforts de sortie, les charges transitoires ou les marges réelles l'imposent. Le PLE040 est compact, mais son interface d'entrée Ø19 mm n'est pas directement couverte par les options catalogue relevées. L'AB090 apparaît très surdimensionné pour ces seuls couples de modèle et pèse 6,4 kg ; sa valeur nominale ne permet pas à elle seule de conclure sur le service continu.

Ce classement n'est qu'une priorisation des prochaines vérifications fournisseur. Il ne constitue pas une sélection.

## 5. Charges d'arbre et distribution des deux vis

Le catalogue Neugart donne notamment, pour le PLE060, des limites maximales d'arbre de sortie de 700 N radial, 800 N axial et 25 N·m de moment de renversement ; pour le PLE080, 1 000 N radial, 1 450 N axial et 41 N·m. Pour le PLE040, les valeurs publiées sont 200 N, 240 N et 6 N·m.

L'AB090 indique 3 250 N radiaux et 1 625 N axiaux au centre de son arbre de sortie, pour une vitesse de référence de 100 tr/min. Ces nombres ne doivent pas être transposés directement à 640 tr/min : le fournisseur doit vérifier l'effort au point d'application réel, la vitesse, le moment, la durée de vie et le cycle.

Nous ne supposons aucune répartition 50/50 entre les deux vis. Le couple indiqué est le couple agrégé de la paire de vis. Les couples de branche, la distribution réelle, la synchronisation et le comportement en cas de blocage d'une vis restent à caractériser. Les charges radiales créées par une poulie, une chaîne ou un pignon ne doivent pas être reportées sur l'arbre moteur sans calcul et vérification des limites de l'arbre et des roulements.

## 6. Ce qui bloque encore la sélection

1. Fixer le schéma cinématique exact entre réducteur, arbre commun, renvois et deux vis, avec chaque rapport et chaque rendement.
2. Construire les efforts de branche concomitants et les cas de désynchronisation, de coincement et d'arrêt.
3. Faire confirmer par Neugart le PLE060 et le PLE080 sur le cycle réel, notamment couple continu, couple cyclique, accélération, durée de vie, vitesse, inertie, jeu et charges sur l'arbre de sortie.
4. Faire confirmer l'accouplement et la bride exacte au moteur SM0803 : Ø19 h6, clavette 6 h9, longueur d'arbre, pilote Ø70 h7 et face de montage.
5. Faire vérifier le système de maintien indépendant et le frein de service : le frein électromagnétique moteur n'est pas un frein de décélération.
6. Obtenir prix, délai, disponibilité et conditions d'expédition vers le Bénin.
7. Instrumenter le banc, mesurer le couple de chaque branche, les vitesses, les courants et les températures, puis corréler le modèle.

La fiche d'entrée, les résultats CSV/JSON et les tests automatisés permettent de reproduire le criblage. Tous les verrous de sélection, dimensionnement, FEA, fabrication et chargement restent fermés.

## 7. Sources constructeur

- Neugart, PLE Economy Line, catalogue technique 05/2026 : https://www.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2026/PLE/PLE_2026_05_EN.pdf
- Neugart, Tec Data Finder : https://www.neugart.com/en-us/gearboxes/tec-data-finder
- Neugart, NCP 5.0 : https://www.neugart.com/en/service/tools-training/ncp
- Neugart, page officielle PLE : https://www.neugart.com/fr-fr/reducteurs/reducteurs-economy/ple
- Applied Motion / MOONS', dessin officiel SM0803GSL-KCY-BNV Rev A1 : https://applied-motion.s3.amazonaws.com/documents/2D-Drawing/SM0803GSL-KCY-BNV_RevA1.pdf
- APEX Dynamics, catalogue officiel AB/ABR, version publiée le 29 juillet 2026 : https://www.apexdyna.com/uploadimages/catalog/16/Gearbox-AB-ABR-Series-tw-20260729-TV1.pdf

## 8. Fichiers reproductibles

- Entrée : `simulation/inputs/mechanical-design/tr24x5_gearbox_candidate_screen_v1.json`
- Script : `simulation/experiments/mechanical-design/screen_tr24x5_gearbox_candidates_v1.py`
- Résultat JSON : `simulation/results/tr24x5_gearbox_candidate_screen_v1/tr24x5_gearbox_candidate_screen_v1.json`
- Résultat CSV : `simulation/results/tr24x5_gearbox_candidate_screen_v1/tr24x5_gearbox_candidate_ratio_screen_v1.csv`
- Tests : `tests/test_tr24x5_gearbox_candidate_screen_v1.py`

**Conclusion : aucun réducteur n'est sélectionné.** Le PLE060 devient le premier candidat à faire configurer et vérifier par Neugart ; il reste une piste documentaire. Aucun code article TDF, dessin d’adaptation moteur, fichier STEP d’ensemble ou calcul NCP spécifique n’a encore été généré. Aucun essai physique, dimensionnement final, FEA, fabrication ou chargement n’est autorisé par ce document.
