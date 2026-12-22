<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Workflow de création 3D du véhicule — Vehicle Parking Robot

**Version :** 1.0  
**Date :** 12 décembre 2026  
**Statut :** pipeline logiciel recommandé ; installation et production du modèle non commencées  
**Référence visuelle :** Hyundai Elantra SE 2025 (US), provisoire

## 1. Décision logicielle

### Outil principal : Blender 5.2.5 LTS

Blender est retenu pour construire, corriger, habiller, animer et rendre le véhicule destiné au film. La branche 5.2 LTS est retenue pour la stabilité d'un projet de production et son support annoncé jusqu'en juillet 2028. La version corrective officielle identifiée au 12 décembre 2026 est 5.2.5.

Le travail sera organisé autour de :
- **Blender** : carrosserie, vitrages, habitacle, roues, matériaux, caméras, éclairage, transparence contrôlée, animations et rendus ;
- **Python API de Blender** : automatisation des imports, du positionnement à l'échelle, des matériaux, des caméras, des rendus et des contrôles répétitifs ;
- **CAO/glTF déjà présente dans le dépôt** : référence de dimensions et assemblages des plateformes robotisées ; import dans Blender pour les scènes du film ;
- **Fichier .blend** : scène source maîtresse et modifiable ; export .glb éventuellement utilisé pour échanger une version de la scène ou du véhicule avec d'autres outils.

Aucun nouveau logiciel de modélisation payant n'est requis à ce stade.

## 2. Ce qui existe actuellement

Le dépôt contient :
- cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf et .stl ;
- cad/vehicle/builders/build_vehicle_reference.py ;
- les paramètres de référence dans cad/vehicle/specifications/vehicle_reference_parameters.json ;
- les assemblages CAO avec les deux plateformes robotisées.

Le script build_vehicle_reference.py utilise Python et VTK pour produire une **enveloppe simplifiée**. Il représente notamment la carrosserie par des volumes grossiers, les vitrages par des surfaces simplifiées, et les roues par des cylindres. Le script indique explicitement que ce modèle n'est ni une CAO OEM complète ni une preuve de dégagement sous caisse.

Cette géométrie reste utile pour les dimensions, les positions de roues et le cadrage des mécanismes. Elle ne sera pas utilisée seule comme carrosserie de film.

## 3. Stratégie pour obtenir une voiture réaliste

Deux voies seront évaluées dans cet ordre :

1. **Trouver un modèle 3D extérieur détaillé et légalement exploitable** qui corresponde réellement à la génération et à la silhouette de référence. Avant de l'adopter, contrôler la qualité de la carrosserie, les proportions, les détails, les matériaux, la présence des roues et de l'habitacle, le format d'échange et les droits d'utilisation dans une vidéo publique.
2. **Le construire ou le compléter dans Blender** si aucun modèle suffisamment fidèle et exploitable n'est disponible. La modélisation s'appuiera sur des vues de référence cohérentes (avant, profil, arrière et dessus), avec une construction progressive des surfaces de carrosserie et des pièces séparées.

Un modèle trouvé en ligne ne sera pas utilisé sans source, auteur et licence consignés. Une image générée ou une simple silhouette ne remplace pas une vraie géométrie 3D.

## 4. Étapes de fabrication ou d'intégration

1. **Références et proportions** : confirmer la génération visuelle retenue ; rassembler les vues de référence ; garder le modèle à l'échelle et cohérent avec les cotes de travail.
2. **Volumes principaux** : capot, ailes, portes, pavillon, coffre, pare-chocs et bas de caisse ; surfaces lisses et raccords propres.
3. **Détails extérieurs** : calandre, prises d'air, optiques, feux, rétroviseurs, poignées, joints, essuie-glaces, contours de vitres et antenne.
4. **Roues** : pneus avec flancs et sculpture, jantes détaillées, moyeux ; diamètre et position cohérents avec les dimensions de travail.
5. **Habitacle** : sièges, tableau de bord, volant et éléments visibles à travers le vitrage pour les plans rapprochés.
6. **Matériaux** : peinture métallisée vernie, verre, caoutchouc, plastiques et métaux ; rugosités et réflexions différenciées.
7. **Assemblage avec les plateformes** : importer les modèles CAO existants, aligner les essieux et roues, vérifier les proportions et les vues de soubassement. Ne pas considérer une simple correspondance visuelle comme une validation mécanique.
8. **Scène cinématographique** : créer le setup opaque, puis une variante ou un effet de transparence 3D réversible pour révéler les plateformes.
9. **Validation par images fixes** : vues avant, trois-quarts avant, profil, trois-quarts arrière, arrière, dessus et vues basses. Aucun mouvement vidéo du véhicule ne démarre avant validation de ces vues.

## 5. Critères d'acceptation du modèle

Le véhicule doit être convaincant dans des plans rapprochés et sous plusieurs angles. Une carrosserie générique, low-poly ou excessivement lisse est refusée.

Le contrôle inclut :
- volumes et raccords de carrosserie crédibles ;
- optiques avant et feux arrière détaillés ;
- vitrages convaincants et une partie de l'habitacle visible ;
- rétroviseurs, poignées, joints, essuie-glaces et finitions présents ;
- pneus, sculptures, jantes et proportions cohérents ;
- peinture, verre, métal et caoutchouc avec matériaux distincts ;
- même géométrie, mêmes détails et mêmes roues dans tous les plans ;
- échelle et position des roues vérifiées par rapport aux cotes de référence ;
- aucune affirmation de conformité OEM ou de dégagement mécanique sans vérification dédiée.

## 6. Environnement informatique constaté

Au contrôle du 12 décembre 2026 :
- système : Ubuntu 26.04.1 LTS ;
- mémoire installée : 14 Gio ;
- GPU détectés : Intel UHD Graphics et NVIDIA GeForce MX550 ;
- pilote NVIDIA non accessible via nvidia-smi lors du contrôle ;
- Blender absent du PATH et non installé par le gestionnaire de paquets ;
- paquet Ubuntu proposé : Blender 5.0.1, inférieur à la version LTS corrective retenue.

Conséquences :
- privilégier le binaire officiel Blender 5.2.5 LTS plutôt que d'installer une version plus ancienne depuis le dépôt Ubuntu ;
- tester l'affichage et le rendu sur la machine avant de choisir définitivement le moteur et les réglages ;
- commencer par des scènes et textures de résolution raisonnable ; éviter les rendus 4K lourds avant mesure des performances ;
- ne pas présumer que le rendu GPU NVIDIA fonctionne tant que le pilote n'est pas opérationnel.

Aucune installation n'a été effectuée pendant cet audit.

## 7. Transparence sur l'utilisation des outils

Le modèle ne sera pas « dessiné » par une image 2D ni créé par une commande magique. Il s'agit d'un véritable objet 3D constitué de surfaces, de maillages, de matériaux et de pièces distinctes.

L'assistance peut préparer et exécuter des scripts Python dans Blender pour automatiser les tâches répétitives. Les choix de forme, la qualité des surfaces, l'alignement des pièces et le rendu seront contrôlés par des vues intermédiaires. Les images de validation seront examinées avant de poursuivre.

## 8. Livrables attendus

- un fichier Blender source éditable du véhicule et de sa scène de test ;
- un modèle extérieur détaillé, organisé par pièces et matériaux ;
- une exportation d'échange .glb si nécessaire ;
- des rendus de validation sous les angles définis ;
- une fiche de provenance indiquant la source du modèle, son auteur et sa licence si un modèle existant est utilisé ;
- un rapport de contrôle d'échelle et de cohérence avec l'assemblage des plateformes.

**État actuel :** sélection du logiciel effectuée ; Blender reste à installer ; aucune nouvelle carrosserie 3D n'a encore été créée.


## 9. Journal de l'installation — 12 décembre 2026

- Version cible vérifiée sur le site officiel : Blender 5.2.5 LTS, archive Linux x64 de 384 243 164 octets ; somme SHA-256 à contrôler avant extraction.
- Téléchargement officiel démarré depuis download.blender.org, puis essais sur les miroirs listés par le projet Blender (dont Exascale, Tsinghua et TWDS).
- Le débit observé sur cette connexion est trop faible et irrégulier pour terminer de façon fiable le téléchargement de 366 Mio pendant cette session.
- Un fragment de 5,3 Mio de l'archive officielle est conservé dans ~/Downloads/blender-5.2.5-linux-x64.tar.xz.part ; il pourra être repris avec une requête HTTP Range, sous réserve de vérifier le fichier final par SHA-256.
- Alternative locale constatée : le dépôt Ubuntu propose Blender 5.0.1+dfsg-1ubuntu1 (paquet de 64 983 410 octets, installation annoncée de 158 761 Kio). Cette version n'est pas la 5.2 LTS retenue ; elle n'a donc pas été installée.
- Aucun changement système, aucune installation, aucune extraction et aucun raccourci Blender n'ont été créés.
- État final de cette tentative : **installation en attente du téléchargement vérifiable de Blender 5.2.5 LTS**.

Les fichiers temporaires de test réseau ont été supprimés ; seul le fragment de l'archive officielle est conservé pour une éventuelle reprise.


## 10. Première exécution sur le poste — 12 décembre 2026

- Compte Desktop Commander utilisé : richnelegue@gmail.com ; poste HP Laptop 15-dw4xxx en ligne.
- Blender 5.2.5 LTS installé par Snap depuis le canal officiel 5.2lts/stable ; l'application graphique a été lancée par l'utilisateur.
- Vérification en mode arrière-plan : Blender 5.2.5 LTS fonctionne ; opérateur d'import glTF disponible.
- Script créé dans le dépôt : cad/vehicle/blender/create_vehicle_reference_studio.py.
- Import glTF de référence réussi : 33 objets importés.
- Compatibilité Blender 5.2.5 vérifiée : moteur EEVEE exposé sous l'identifiant BLENDER_EEVEE ; le script a été adapté à cet identifiant.
- Première lecture des dimensions : 4,676 × 1,415 × 1,825 m ; l'axe Y/Z importé était inversé par rapport à la scène Blender.
- Première correction d’axe testée à +90° puis rejetée après inspection du rendu ; correction finale retenue : rotation de conversion −90° autour de X, avec X conservé comme axe longitudinal. Le mapping provient du repère VTK exporté en glTF et de la transformation observée dans Blender.
- Nouvelle scène créée et enregistrée : cad/vehicle/blender/vehicle_reference_studio_v1.blend.
- Rapport créé : cad/vehicle/blender/vehicle_reference_studio_v1_report.json.
- Dimensions normalisées après correction : longueur 4,676 m ; largeur 1,825 m ; hauteur 1,415 m. La largeur est à 1 mm de la cote de référence de 1,826 m.
- Un premier rendu EEVEE à 65 % a révélé l’orientation incorrecte et l’affectation uniforme des matériaux ; ce rendu a été écarté. Le script a été corrigé (rotation −90° et affectation par index `mesh0`…`mesh30`) ; le nouveau rendu de contrôle est lancé à 50 % de résolution.
- Limite maintenue : l'objet importé reste une enveloppe simplifiée. La scène n'est pas la carrosserie photoréaliste définitive et ne valide pas les dégagements, la résistance ou l'intégration physique.


## 11. Validation finale de la première scène — 12 décembre 2026

- QA Blender 5.2.5 : 31 maillages présents ; moteur BLENDER_EEVEE ; caméra trois-quarts active.
- Dimensions mesurées en espace monde : 4,676 × 1,825 × 1,415 m.
- Matériaux vérifiés : 2 surfaces de carrosserie, 4 vitrages, 4 pneus, 8 faces de jante, 11 pièces graphite et 2 feux arrière.
- Rendu EEVEE 800 × 450 vérifié : assets/renders/blender_vehicle_reference_studio_v1_preview.png.
- README d'ouverture et de reconstruction ajouté dans cad/vehicle/blender/README.md.
- Verdict : scène de référence créée et vérifiée ; carrosserie cinématographique réaliste non réalisée à ce stade.


## 12. Remplacement du proxy par un modèle cinématographique détaillé — 13 décembre 2026

- Deux modèles GLB gratuits téléchargés dans assets/models/vehicles/free_sources/vinish_dev/ depuis Vinish.dev : Executive Sedan (137 812 triangles) et Sport Sedan (143 045 triangles).
- Contrôle dans Blender 5.2.5 : chaque GLB contient six maillages nommés Body, Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR et Steering_Wheel ; matériaux PBR nombreux ; habitacle et vitres présents.
- Licence annoncée par l'auteur : CC BY 4.0 ; fichier ATTRIBUTION.md et README.md ajoutés. Attribution à conserver dans la description de la vidéo et les crédits du projet.
- Candidat principal créé : Executive Sedan bleu, modèle générique original de vinish.dev, et non une reproduction OEM de Hyundai Elantra.
- Script : cad/vehicle/blender/create_vehicle_cinematic_candidate_v1.py.
- Scène Blender : cad/vehicle/blender/vehicle_cinematic_candidate_v1.blend.
- Rapport : cad/vehicle/blender/vehicle_cinematic_candidate_v1_report.json.
- Rendu : assets/renders/vehicle_cinematic_candidate_v1_preview.png ; rendu EEVEE vérifié visuellement.
- Mise à l'échelle uniforme : 0,933498 ; dimensions résultantes X longitudinal × Y transversal × Z hauteur : 4,676 × 2,0212 × 1,3982 m.
- Le modèle est plus détaillé et exploitable pour le film ; sa largeur dépasse la largeur provisoire Elantra. Vérifier l'enveloppe et les dégagements avec les deux plateformes avant montage définitif. Il s'agit d'une validation visuelle 3D, pas d'une validation physique.
- L'ancienne scène proxy V1 et les fichiers CAO sources sont conservés sans modification.


## 13. Décision de référence véhicule — 13 décembre 2026

- Décision : la voiture du film et des scènes principales doit rester une Hyundai Elantra SE 2025 (spécification US). La berline générique Executive Sedan de Vinish.dev n'est pas adoptée ; elle est conservée uniquement comme référence de comparaison de qualité visuelle et de pipeline Blender.
- Cotes officielles Hyundai USA à retenir : longueur 184,1 in (4,676 m), largeur 71,9 in (1,826 m), hauteur 55,7 in (1,415 m), empattement 107,1 in (2,720 m). Configuration SE : jantes 15 pouces, pneus 195/65 R15, calandre noire, projecteurs Dual-LED et feux arrière à ampoules.
- Recherche gratuite : une fiche Sketchfab intitulée « 2025 Hyundai Elantra » annonce CC Attribution, mais la description contient une publicité sans rapport pour un outil de recherche de clés/crypto-wallet ; provenance jugée insuffisamment fiable, modèle non téléchargé et non adopté.
- Une fiche Sketchfab « hyundai elantra 2024 » de L95XP est visible avec 1,6 million de triangles, mais les informations de licence/download n'ont pas pu être vérifiées ; modèle non adopté à ce stade.
- Une autre Elantra N 2024 est listée sous CC BY-NC-SA ; ce n'est ni une SE ni une licence adaptée à un usage promotionnel/commercial éventuel ; non retenue.
- Option payante identifiée : Zifir3d « Car - Hyundai Elantra 2024 » sur Superhive à 9 USD, avec shaders Cycles/Eevee annoncés et licence Royalty Free. Aucun achat effectué ; le fichier ne sera utilisé qu'après autorisation et vérification du modèle, de la licence et des droits de marque.
- Le modèle générique Executive Sedan doit rester isolé ; ne pas l'utiliser pour valider le dégagement mécanique des plateformes ni la géométrie finale du véhicule.
- Prochaine tâche : obtenir un modèle 3D fiable de la génération Elantra CN7 facelift 2024–2025, ou construire une carrosserie dédiée sous Blender à partir de références avant/profil/arrière/dessus et des cotes officielles, en gardant l'enveloppe CAO comme base dimensionnelle distincte.


## 14. Candidat Elantra 2024 gratuit trouvé — 13 décembre 2026

- Candidat : « Hyundai Elantra 2024 » de zapkolenko07 sur Sketchfab, UID `79d6bb8fde5847fd883c8e0152f08806`.
- Métadonnées publiques vérifiées : téléchargement activé, 181 478 sommets, 318 465 faces, 23 matériaux, UV mapping, aucune animation.
- Licence : Creative Commons Attribution 4.0 (CC BY 4.0), attribution obligatoire, usage commercial autorisé.
- La page ne donne pas de description. Le titre seul ne confirme pas la finition SE 2025 US ; face avant, feux, jantes, intérieur, séparation des pièces et échelle restent à inspecter.
- Page Sketchfab ouverte dans Firefox sur le PC ; le téléchargement officiel nécessite une session authentifiée (API renvoie 401 sans authentification). Aucun contournement ni accès aux identifiants/tokens n'a été tenté.
- Aucun fichier de modèle téléchargé pour l'instant. Le téléchargement doit être effectué depuis la page officielle par le titulaire du compte ; après dépôt du fichier dans Téléchargements, l'import et le contrôle pourront être automatisés dans Blender.
- Dossier de provenance créé : `assets/models/vehicles/free_sources/sketchfab_zapkolenko07/SOURCE_REVIEW.md`.
- Statut : CANDIDAT PRIORITAIRE — TÉLÉCHARGEMENT ET CONTRÔLE REQUIS ; ne pas encore remplacer la référence technique de l'Elantra SE 2025.


## 2026-12-13 — Sketchfab Elantra download and first Blender inspection

The free Sketchfab candidate was downloaded and verified. The original GLB remains in the user's Downloads folder; a preserved copy is stored at `assets/models/vehicles/free_sources/sketchfab_zapkolenko07/hyundai_elantra_2024.glb`. SHA-256: `d796eecc5797320f84ad4f85e1a710335a6b1eddffa8a3d8ed613d35dd3325e6`.

Blender 5.2.5 imports it successfully (133 mesh objects, 23 imported materials, approximately 318,299 triangles). An inspection-only scene and preview were generated at `cad/vehicle/blender/sketchfab_elantra_2024_inspection_v1.blend` and `assets/renders/sketchfab_elantra_2024_inspection_v1.png`. The scene rotates the imported meshes 180° around X for upright presentation; the source GLB is unchanged.

Measured bounds are approximately 4.728946 × 2.037800 × 1.412933 m; estimated wheelbase is 2.6966 m. Compared with the locked 2025 US SE reference (4.676 × 1.826 × 1.415 m; wheelbase 2.720 m), length, height, and wheelbase are relatively close, but total width is materially different. The page labels the asset 2024, so exact US SE 2025 trim and width basis still need verification. Status: downloaded and import-tested; **not yet approved for final fitment or film adoption**.


## Correction après audit séparé de la largeur — 2026-12-13

La première mesure de largeur 2.0378 m était l'enveloppe globale et incluait les cinq maillages identifiés comme candidats des rétroviseurs. Elle ne doit pas être comparée directement à la largeur publiée par Hyundai. En excluant ces cinq maillages, la largeur du corps de véhicule est 1.7858 m, soit environ 40 mm de moins que les 1.8263 m de la référence 2025 SE. Les mesures d'empattement, de voie et de section de pneu montrent aussi des écarts significatifs. Le modèle reste donc un candidat visuel, pas un gabarit de validation mécanique. Voir `docs/project/presentation/ELANTRA_GEOMETRY_AUDIT_V1_2026-12-13.md` et `assets/renders/sketchfab_elantra_2024_orthographic_review_v1.png`.


## 2026-12-13 — detailed Elantra geometry/fitment audit

The Sketchfab GLB imports and renders in Blender. The first global width measurement (2.0378 m) includes five objects around the likely mirror cluster. Excluding those nodes produces a body-only width of 1.785821 m; Hyundai's 2025 US SE page gives 1.82626 m body width. Therefore 2.0378 m must not be compared directly to the published body width. The model is still about 40.4 mm narrower in body width.

Measured model vs official 2025 US SE: length 4.72895 vs 4.67614 m (+52.8 mm); body width 1.78582 vs 1.82626 m (−40.4 mm); height 1.41293 vs 1.41478 m (−1.8 mm); wheelbase estimate 2.69610 vs 2.72034 m (−24.2 mm); front track estimate 1.53069 vs 1.59258 m (−61.9 mm); rear track estimate 1.53069 vs 1.60274 m (−72.0 mm).

The four tyre meshes measure about 627.78 mm outside diameter × 225.90 mm section width. The 2025 SE uses 195/65 R15 (nominal theoretical diameter 634.50 mm, nominal width 195 mm). Thus the outer diameter is close (−1.06%) but the modeled tyre is about 30.9 mm wider (+15.85%). A wheel-related component measured near 0.48 m has not been semantically confirmed as the rim, so it is not treated as certified rim diameter.

Four orthographic inspection renders are stored in `assets/renders/elantra_orthographic_inspection_v1/` (front, rear, side, top). The first width interpretation is superseded by the mirror-cluster exclusion above.

**Decision:** the Sketchfab 2024 asset remains a visual reference/provisional body proxy only, not the authoritative 2025 SE fitment model. Use Hyundai's published SE envelope and 15-inch/195-65R15/track specifications for engineering fitment until a confirmed SE-specific 3D reference is obtained. The source GLB remains unchanged.


## 2026-12-13 — official SE fitment envelope created

A second, independent Blender file was created from the official 2025 US Elantra SE dimensions, rather than altering or trusting the Sketchfab visual proxy:

- Editable scene: `cad/vehicle/blender/elantra_se_2025_fitment_envelope_v1.blend`
- Isometric preview: `assets/renders/elantra_se_2025_fitment_envelope_v1/elantra_se_2025_fitment_isometric.png`
- Top/dimension preview: `assets/renders/elantra_se_2025_fitment_envelope_v1/elantra_se_2025_fitment_top_dimensions.png`
- JSON specification: `assets/renders/elantra_se_2025_fitment_envelope_v1/elantra_se_2025_fitment_reference_v1.json`
- README: `assets/renders/elantra_se_2025_fitment_envelope_v1/README.md`

The envelope uses official length, body width, height, wheelbase, front/rear track and 15-inch / 195/65 R15 tyre values. Four tyres and simplified alloy placeholders are placed at the specified axle centers. The body is a rectangular dimensional envelope, not detailed manufacturer CAD; wheel style, suspension, steering and underbody are not validated. This separate scene is intended for early robot packaging and clearance studies only.


## 2026-12-13 — première carrosserie simplifiée SE 2025

Nouvelle scène créée, séparée du gabarit dimensionnel et du modèle Sketchfab :

- Blender : `cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend`
- Rendus : `assets/renders/elantra_se_2025_body_reference_v1/`
- Rapport : `body_reference_report.json`
- README : `README.md`

La géométrie visuelle comprend une coque inférieure extrudée avec passages de roues, un capot et un coffre sculptés par surfaces loftées, un habitacle/réservoir de vitrage, pare-brise, lunette arrière, vitres latérales, montants, poignées, rétroviseurs avec supports, optiques, calandre, lèvres de pare-chocs et lignes de caisse. Les dimensions de longueur et largeur hors rétroviseurs sont alignées sur la référence officielle (4.67614 m × 1.82626 m). La hauteur publiée, l'empattement, les voies et les pneus 195/65 R15 restent portés par le gabarit de référence séparé.

**Limites** : ce modèle est une première carrosserie stylisée pour mise en scène et études de volume. Ce n'est ni une CAO constructeur, ni un scan, ni un modèle mécanique validé. Les panneaux, vitrages, optiques, jantes et passages de roues sont approximatifs. Ne pas s'en servir pour figer les interfaces mécaniques ou les jeux réels sans mesures complémentaires.
