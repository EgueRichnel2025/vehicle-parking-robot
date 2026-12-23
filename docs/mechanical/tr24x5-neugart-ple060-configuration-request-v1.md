<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — demande de configuration fournisseur Neugart PLE060 v1

**Statut : PRÉPARÉE — NON ENVOYÉE.**  
**Objet :** demander à Neugart une configuration moteur-réducteur PLE060 et un pré-dimensionnement NCP, pas commander ni sélectionner un composant.

## 1. Demande proposée

Configuration de départ à soumettre au fabricant :

- Réducteur : Neugart PLE060, un étage, rapport 4:1.
- Entrée : système de serrage Ø19 mm, code E dans le catalogue 2026.
- Sortie : arbre claveté DIN 6885-1, Ø14 h7, clavette 5×5×25 ; centrage Ø40 h7.
- Moteur candidat : Applied Motion SM0803GSL-KCY-BNV, dessin exact Rev A1.
- Interface moteur : arbre Ø19 h6, pilote Ø70 h7, enveloppe carrée 80 mm, cercle de perçage Ø90, 4×Ø6,5.
- Le moteur possède une clavette 6 h9 et un joint d'arbre fournis séparément, non installés. Neugart doit confirmer si l'entrée à serrage exige un arbre lisse sans clavette installée.
- L'interface n'est pas encore configurée dans le Tec Data Finder : aucun code article, dessin d'adaptation ou modèle STEP de l'ensemble n'a été généré.

Le PLE060 dispose d'une option d'entrée de serrage Ø19 mm, mais cette correspondance nominale de diamètre ne prouve pas l'adaptation du moteur. Neugart indique que Tec Data Finder peut produire des données techniques et des fichiers CAD associés à la bride exacte du moteur. Le configurateur permet aussi la saisie manuelle d'un moteur absent de sa base ; il contrôle ensuite la configuration moteur-réducteur.

## 2. Données catalogue à faire confirmer

Pour le PLE060 à un étage, rapport 4:1, le catalogue Neugart PLE 05/2026 donne les valeurs suivantes :

| Paramètre | Valeur catalogue |
|---|---:|
| Couple de sortie continu | 23 N·m |
| Couple de sortie cyclique | 38 N·m |
| Couple de sortie maximal | 60 N·m |
| Couple d'arrêt d'urgence | 80 N·m, limite d'événements indiquée à 1 000 |
| Vitesse d'entrée continue | 4 500 tr/min |
| Vitesse d'entrée mécanique maximale | 13 000 tr/min |
| Rendement catalogue, un étage | 98 % |
| Durée de vie catalogue | 20 000 h, sous réserve de configuration NCP spécifique |
| Jeu standard | <10 arcmin |
| Raideur torsionnelle, un étage | 2,0 à 2,7 N·m/arcmin |
| Inertie d'entrée, référence catalogue | 0,085 à 0,149 kg·cm² |
| Couple à vide moyen, référence catalogue | 0,10 à 0,15 N·m |
| Moment de flexion maximal à l'entrée | 12 N·m |
| Effort radial maximal à la sortie | 700 N |
| Effort axial maximal à la sortie | 800 N |
| Moment de renversement maximal à la sortie | 25 N·m |
| Masse, un étage | 0,9 kg |
| Protection | IP54 |
| Lubrification | Graisse, lubrification à vie |

Les couples cyclique, maximal et d'arrêt d'urgence ont des définitions et conditions d'utilisation distinctes. Les valeurs dépendantes du rapport et de la configuration doivent être confirmées dans Tec Data Finder ou NCP pour le diamètre de serrage réellement commandé. Le couple d'arrêt d'urgence du réducteur ne doit pas être interprété comme un frein de service ni comme une fonction de maintien de charge.

## 3. Données moteur corrigées

Le dessin constructeur exact SM0803GSL-KCY-BNV Rev A1 indique :

| Paramètre | Valeur |
|---|---:|
| Puissance nominale | 750 W |
| Tension de bus de référence | 48 V DC |
| Vitesse nominale | 3 000 tr/min |
| Vitesse mécanique maximale | 3 900 tr/min |
| Couple nominal | 2,4 N·m |
| Couple de calage continu | 3,0 N·m |
| Couple de pointe | 7,2 N·m |
| Courant nominal | 19,2 A RMS |
| Courant de calage continu | 21,7 A RMS |
| Courant de pointe | 56,7 A RMS |
| Inertie rotorique | 0,000097 kg·m² |
| Résistance thermique montée | 1,04 °C/W |
| Constante thermique | 22 min |
| Dissipateur de référence | 240×240×6 mm |
| Température ambiante de fonctionnement | 0 à 40 °C |
| Masse avec frein | 3,4 kg |

Une correction est nécessaire dans le dossier antérieur : le courant nominal est 19,2 A RMS, la vitesse mécanique maximale 3 900 tr/min, et non les valeurs précédemment recopiées de 18,8 A, 3 600 tr/min.

### Frein moteur : révision à confirmer

Le dessin moteur Rev A1 et le manuel MBDV Rev B indiquent 4,0 N·m pour le frein 80 mm. Le manuel MBDV Rev A indiquait 3,2 N·m pour le groupe SM0803 750 W. Le manuel Rev B indique 0,42 A, 10 W à 20 °C, libération <25 ms et application <70 ms ; le manuel Rev A donnait 0,4 A et 9,6 W. La valeur à retenir doit être confirmée par écrit pour la référence et la révision exactes livrées.

Le constructeur interdit d'utiliser ce frein pour la décélération normale. Il est uniquement considéré ici comme frein de maintien statique ; il ne remplace pas un frein de service indépendant ou un verrou mécanique qualifié.

### Point d'attention moteur-variateur

Le variateur MBDV-520AC-H01 est un candidat de 20 A RMS continus et 60 A RMS de pointe par axe. Le moteur demande 19,2 A RMS nominaux (96 % de la limite continue), 21,7 A RMS au calage continu (supérieur à la limite du variateur) et 56,7 A RMS en pointe (94,5 % de la limite de pointe). La compatibilité réelle du couple moteur-variateur et les limites de courant doivent être confirmées par Applied Motion. Le MBDV ne peut pas être déclaré compatible au seul regard de sa référence de gamme.

## 4. Cas de calcul transmis — sensibilités préliminaires uniquement

Le profil de vitesse de l'ancien modèle donne une vitesse de pointe des vis de 640,38 tr/min. Le rapport global candidat 4:1 donne 2 561,52 tr/min côté moteur. L'efficacité de 85 % utilisée dans le précédent calcul est une hypothèse non mesurée pour l'ensemble de la transmission ; ce n'est pas le rendement catalogue du PLE060 et les deux valeurs ne doivent pas être confondues.

| Cas de modèle distinct | Couple agrégé aux deux vis | Couple moteur correspondant estimé |
|---|---:|---:|
| MuJoCo 420 kg, SF2 déjà inclus | 3,861 N·m | 1,136 N·m |
| MuJoCo 720 kg, SF2 déjà inclus | 5,6167 N·m | 1,652 N·m |
| MuJoCo 720 kg + amortissement MJCF non calibré, SF2 déjà inclus | 10,9816 N·m | 3,230 N·m |
| Modèle analytique adverse indépendant | 6,8458 N·m | 2,013 N·m |

Ces scénarios sont des sensibilités numériques historiques, pas des mesures, pas une charge nominale et pas un cycle de service approuvé. Le facteur de service 2 est déjà inclus dans les deux cas MuJoCo SF2. Les couples ne doivent pas être additionnés et le facteur ne doit pas être appliqué une seconde fois.

Le couple transmis est un total pour les deux vis. Aucune répartition 50/50 entre branches ne doit être supposée. La cinématique de distribution aval, ses rapports, ses pertes et ses efforts de branche ne sont pas encore définis.

Un profil de référence cinématique analytique a maintenant été généré à 100 Hz : 8 s de montée, 7 s de non-mouvement placés en haut uniquement pour la trace, puis 8 s de descente. Deux variantes sont fournies : smoothstep cubique historique et profil quintique à accélération nulle aux extrémités. La variante quintique atteint environ 3 202 tr/min au moteur pour le rapport 4:1, au-dessus des 3 000 tr/min nominaux du SM0803 et en dessous de sa limite mécanique de 3 900 tr/min ; cela impose de vérifier la courbe couple-vitesse. Les colonnes de couple, courant, tension, températures et états de frein/verrou sont volontairement vides.

**Il n'existe toujours pas de cycle d'exploitation approuvé, de profil temporel de charge mesuré, de fréquence exigée de cycles par heure, de cycles par jour ou de durée de vie d'application.** Neugart doit confirmer le format d'import exact de NCP 5.0 et indiquer les canaux obligatoires. Le CSV cinématique joint n'est pas un fichier de charge NCP et ne permet pas de réaliser le dimensionnement définitif.

## 5. Ce qu'il faut obtenir de Neugart

Le dossier demande explicitement :

1. Le code article complet exact du PLE060 1 étage, 4:1, entrée Ø19 code E, sortie clavetée.
2. La validation de l'adaptation au SM0803GSL-KCY-BNV à partir du dessin Rev A1 et du modèle STEP.
3. L'interprétation de la longueur d'arbre, de la longueur utile, du pilote, du collier de centrage, du cercle de perçage et du type de bride à saisir dans Tec Data Finder.
4. La confirmation que la clavette moteur doit rester démontée pour le serrage d'entrée et les instructions de montage/serrage.
5. Le dessin d'ensemble moteur-réducteur, le dessin coté et le fichier STEP de la combinaison exacte.
6. Une étude NCP 5.0 avec hypothèses déclarées, puis la liste précise des données manquantes avant le dimensionnement de cycle.
7. Les couples continu, cyclique, maximal et arrêt d'urgence avec durée, fréquence, nombre d'événements et conditions.
8. Le rendement, l'inertie, le couple à vide, les limites de vitesse, les températures et la durée de vie pour la configuration exacte.
9. La vérification des charges radiales, axiales et du moment de renversement sur l'arbre de sortie, au point d'application réel de la distribution.
10. La vérification du moment de flexion d'entrée et des charges admissibles sur l'arbre moteur.
11. Les limites de jeu, raideur torsionnelle, IP54, montage, lubrification, maintenance et comportement réversible en perte d'alimentation.
12. Le devis, le délai, la quantité minimale, les Incoterms et les options d'expédition vers Cotonou, Bénin.

## 6. Brouillon de message fournisseur

**Objet :** Demande de configuration technique et dimensionnement NCP — PLE060 4:1 avec servomoteur SM0803GSL-KCY-BNV

Bonjour,

Nous préparons un banc d'essai de mécanisme de levage à deux vis trapézoïdales TR24×5 et souhaitons étudier une combinaison réducteur-moteur pour un prototype.

Notre piste actuelle est un réducteur planétaire Neugart PLE060, à un étage, rapport 4:1, avec système de serrage d'entrée de 19 mm (code E), associé au servomoteur Applied Motion SM0803GSL-KCY-BNV.

Nous joignons le dessin constructeur du moteur. Celui-ci indique notamment un arbre Ø19 h6, un centrage Ø70 h7, une face carrée de 80 mm et un cercle de perçage Ø90 avec quatre trous Ø6,5. La clavette 6 h9 est fournie séparément et n'est pas installée.

Pourriez-vous vérifier cette interface dans votre Tec Data Finder, ou nous indiquer les dimensions exactes à saisir manuellement si le moteur n'est pas présent dans votre base ? Nous souhaitons notamment obtenir le dessin d'adaptation moteur-réducteur et le modèle 3D STEP de la combinaison.

Nous souhaiterions également une première étude dans NCP 5.0, sur la base des sensibilités de couple et de vitesse jointes. Nous savons que ces scénarios sont préliminaires et ne constituent pas encore un cycle de service approuvé. Merci de nous indiquer le format de trace temporelle et les informations supplémentaires nécessaires à un dimensionnement définitif.

Enfin, merci de confirmer les limites de couple continu, cyclique, maximal et d'arrêt d'urgence, la vitesse, le rendement, la durée de vie, les efforts admissibles sur les arbres, le jeu, la raideur torsionnelle, ainsi que la compatibilité thermique et environnementale de la configuration exacte.

Nous souhaiterions recevoir le code article complet, les dessins, le modèle STEP, le rapport NCP, les instructions de montage et un devis pour une unité prototype, avec délai et conditions d'expédition vers Cotonou, Bénin.

Cette demande est une consultation technique et commerciale préliminaire ; elle ne constitue pas une commande ni une validation de conception.

Cordialement,

[Nom / équipe / organisation]

## 7. Fichiers internes liés

- Demande structurée : `simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_v1.json`
- Cycle cinématique de référence : `simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json`
- Trace kinematique 100 Hz : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_kinematic_trace_v1.csv`
- Lignes de demandes : `simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_lines_v1.csv`
- Écran réducteurs : `simulation/inputs/mechanical-design/tr24x5_gearbox_candidate_screen_v1.json`
- Écran moteur : `simulation/inputs/mechanical-design/tr24x5_servo_motor_candidate_screen_v1.json`

## 8. Sources officielles

- Neugart PLE, catalogue technique 05/2026 : https://www.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2026/PLE/PLE_2026_05_EN.pdf
- Neugart Tec Data Finder : https://www.neugart.com/en-us/gearboxes/tec-data-finder
- Neugart Calculation Program NCP 5.0 : https://www.neugart.com/en/service/tools-training/ncp
- Applied Motion, dessin SM0803GSL-KCY-BNV Rev A1 : https://applied-motion.s3.amazonaws.com/documents/2D-Drawing/SM0803GSL-KCY-BNV_RevA1.pdf
- Applied Motion, MBDV Hardware Manual Rev B : https://applied-motion.s3.amazonaws.com/documents/Manuals/MBDV%20Hardware%20Manual_RevB_920-0164_.pdf
- Applied Motion, MBDV Hardware Manual Rev A : https://applied-motion.s3.amazonaws.com/documents/Manuals/920-0164_RevA_MBDV%20Hardware%20Manual_interactive.pdf

**Conclusion : la demande est prête à être relue, mais n'a pas été envoyée.** Aucun code produit n'a été généré et aucune configuration moteur-réducteur n'est approuvée.
