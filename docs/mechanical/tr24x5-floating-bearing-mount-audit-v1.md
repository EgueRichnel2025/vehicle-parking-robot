<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Audit du montage flottant de l'arbre transversal V3

**Statut : audit d'interface et sensibilité thermique préliminaires. Les portées de roulement nominales sont présentes dans la scène Blender ; leur ajustement, leur continuité mécanique et leur retenue restent à définir. Aucun montage n'est libéré.**

## 1. Objet et périmètre

Cette étude examine si un SKF 6204 peut remplacer les deux NU204 ECP d'extrémité comme palier radial flottant de l'arbre transversal V3. La paire centrale SKF 7204 BEGAP DB/O reste le point de localisation axiale envisagé.

La vérification combine le JSON V3 et une extraction Blender des objets réels de la scène. Le script Blender est en lecture seule : il ne modifie ni ne sauvegarde le fichier CAO.

## 2. Géométrie réellement présente dans Blender

La première lecture du seul champ `cross_shaft_dimensions_mm` ne montrait que la barre centrale Ø18 mm. L'inspection de la scène complète révèle cependant quatre cylindres indépendants représentant des portées Ø20 mm :
- X = −420 mm : Ø20 × 14 mm ;
- X = −250 mm : Ø20 × 14 mm ;
- X = −236 mm : Ø20 × 14 mm ;
- X = −20 mm : Ø20 × 14 mm.

Les deux portées extérieures sont donc à la bonne dimension nominale pour le 6204 et le NU204 : alésage nominal 20 mm et largeur 14 mm. La barre centrale reste Ø18 mm.

**Point important :** les quatre portées Ø20 sont des objets Blender séparés, concentriques et superposés à la barre Ø18. La scène ne dit pas si l'arbre physique sera usiné d'une seule pièce avec des épaulements, ou si ces portées seront des manchons assemblés. Les volumes qui se chevauchent dans Blender ne prouvent ni une continuité matérielle ni un transfert de couple. La transition Ø18/Ø20, sa résistance en fatigue et son procédé de réalisation restent à définir.

## 3. Ajustement de la bague intérieure

La fiche SKF 6204 publie un alésage de 20 mm avec une déviation de −0,008 à 0 mm, soit 19,992 à 20,000 mm. Le journal Blender est nominalement Ø20 mm : il correspond donc à l'enveloppe nominale, mais cela ne suffit pas à établir un ajustement.

Si le journal était réellement 20,000 mm exact, la différence diamétrale avec l'alésage catalogue irait de 0 à 8 µm d'interférence. Mais le journal n'a ni tolérance dimensionnelle, ni cylindricité, ni rugosité, ni classe de précision définies dans le modèle. Cette plage illustrative ne remplace pas le calcul d'ajustement.

Pour un arbre tournant avec une bague intérieure soumise à une charge tournante, le principe SKF est un ajustement serré de la bague intérieure. La classe ISO ne doit toutefois pas être choisie avant de connaître :
- le matériau et le procédé de l'arbre ;
- la magnitude et le sens des charges, y compris les inversions de couple ;
- le jeu interne initial et sa réduction après montage ;
- les températures réelles de la bague intérieure et de l'arbre ;
- les exigences de faux-rond et de précision.

## 4. Épaulements et retenue axiale

La scène contient également :
- un épaulement Ø28 mm, largeur 4 mm, centré à X = −430 mm ;
- un épaulement Ø28 mm, largeur 4 mm, centré à X = −10 mm ;
- une entretoise OD25 mm, largeur 3 mm, centrée à X = −410 mm ;
- une entretoise OD25 mm, largeur 3 mm, centrée à X = 0 mm.

Les portées de roulement extérieures mesurent 14 mm de largeur et s'étendent de X = −427 à −413 mm à gauche, et de X = −27 à −13 mm à droite.

| Interface axiale | Jeu modélisé |
|---|---:|
| Épaulement gauche → portée gauche | 1,0 mm |
| Portée gauche → entretoise OD25 à X = −410 | 1,5 mm |
| Portée droite → épaulement droit | 1,0 mm |
| Épaulement droit → entretoise OD25 à X = 0 | 6,5 mm |

Les épaulements Ø28 dépassent le diamètre minimal d'appui dₐ = 25,6 mm publié pour le 6204. Mais leurs jeux axiaux sont positifs : la scène ne montre donc pas une retenue serrée de la bague intérieure à ces faces. L'ajustement serré du journal pourrait empêcher le glissement radial/axial, mais la retenue et le positionnement axial doivent être confirmés au plan.

Les éléments nommés « end retainer » sont près des extrémités physiques de l'arbre, à environ 48,25 mm des faces extérieures des paliers. Ils ne retiennent pas directement les bagues aux stations X = −420 et −20 mm.

Il faut définir une architecture de retenue qui maintienne la bague intérieure sur l'arbre sans la précharger, sans fermer le déplacement axial interne du NU204 si celui-ci est conservé, et sans empêcher la bague extérieure du 6204 de coulisser si celui-ci est retenu.

## 5. Enveloppe du logement flottant

Les objets de logement extérieurs sont des enveloppes conceptuelles de 22 mm de largeur autour de roulements de 14 mm. Cette enveloppe laisse nominalement 8 mm de largeur supplémentaire, mais elle ne définit pas :
- un alésage cylindrique Ø47 mm ;
- sa tolérance de glissement ;
- la surface et la dureté du siège ;
- la géométrie de la ligne de joint du carter fendu ;
- les couvercles et les jeux axiaux ;
- la lubrification de l'interface de glissement ;
- les moyens de limiter la rotation lente/fluage de la bague extérieure.

Pour un 6204 non localisateur, l'architecture proposée est une bague intérieure serrée sur l'arbre, retenue axialement, et une bague extérieure libre de se déplacer axialement dans le logement. SKF décrit ce principe pour les roulements non séparables qui ne disposent pas de déplacement axial interne. La bague extérieure doit rester supportée radialement sur sa circonférence et sa largeur utile.

SKF distingue la charge stationnaire, la charge tournante et la charge de direction indéterminée pour déterminer les ajustements. Un siège libre peut faciliter le coulissement axial, mais SKF rappelle qu'un ajustement libre peut aussi provoquer du fluage et l'usure de la portée lorsque les conditions de charge le favorisent. Les chocs, vibrations et inversions doivent donc être examinés. Aucune classe H7/G7 ni aucun autre ajustement n'est affecté dans cette étude.

## 6. Sensibilité de dilatation thermique

Le point fixe pris comme référence est le milieu de la paire centrale 7204, à X = −243 mm. Les distances vers les centres des roulements extérieurs sont de 177 mm à gauche et 223 mm à droite.

Le déplacement relatif arbre/logement est approché par :

`δ = L × (α_arbre × ΔT_arbre − α_logement × ΔT_logement)`

Hypothèses de sensibilité uniquement :
- acier : 12 µm/(m·K) ;
- aluminium : 23 µm/(m·K).

| Scénario | Déplacement relatif gauche | Déplacement relatif droit |
|---|---:|---:|
| Arbre acier + logement acier, même ΔT de 80 K | 0 mm | 0 mm |
| Arbre acier + logement aluminium, même ΔT de 80 K | −0,156 mm | −0,196 mm |
| Arbre acier +80 K, logement aluminium +20 K | +0,089 mm | +0,112 mm |
| Arbre acier +100 K, logement acier +0 K | +0,212 mm | +0,268 mm |

Le signe indique le sens du déplacement relatif ; le montage doit permettre le mouvement nécessaire dans les deux directions. Ce calcul ignore les gradients thermiques, les matériaux réels, la déformation de la platine, les fixations et les tolérances.

### Budget de déplacement pour l'étude seulement

Une réserve préliminaire de ±0,50 mm est adoptée pour continuer le dimensionnement :
- déplacement total disponible : 1,00 mm ;
- largeur du roulement : 14,00 mm ;
- fenêtre de siège minimale indicative : 15,00 mm, hors jeux de couvercle et tolérances ;
- sensibilité thermique maximale du jeu de scénarios : 0,268 mm ;
- réserve unilatérale restante après ce seul effet : 0,232 mm.

Ce budget n'est pas une cote de fabrication. Les tolérances cumulées et les gradients réels doivent encore y être ajoutés.

## 7. Comparaison fonctionnelle NU204 / 6204

| Critère | NU204 ECP | 6204 |
|---|---|---|
| Encombrement nominal | 20 × 47 × 14 mm | 20 × 47 × 14 mm |
| Déplacement axial | à l'intérieur du roulement | par glissement de la bague extérieure dans le logement |
| Ajustement de logement | peut rester fixé si la course interne suffit | doit permettre le coulissement axial dans l'architecture envisagée |
| Capacité dynamique catalogue du projet | 28,5 kN | 13,5 kN |
| Capacité statique catalogue du projet | 22 kN | 6,55 kN |
| Point à résoudre | charge minimale dans les cas MuJoCo | risque de fluage/fretting, ajustement glissant, capacité et minimum de charge |

Le NU204 garde un avantage de montage : son déplacement axial est interne et ne dépend pas du glissement de la bague extérieure dans le carter. Le 6204 donne une charge minimale estimée plus faible dans le criblage précédent, mais sa capacité catalogue est plus basse et son siège flottant exige une conception plus délicate.

## 8. Décision et actions bloquantes

1. Les portées nominales Ø20 × 14 mm sont présentes dans la scène : aucune correction de diamètre nominal n'est demandée à ce stade.
2. Définir si la barre et les portées constituent un arbre monobloc usiné ou un assemblage de pièces, puis vérifier le transfert de couple, les concentrations de contrainte et la fatigue.
3. Fixer les tolérances réelles des journaux Ø20 et vérifier l'ajustement de la bague intérieure du candidat.
4. Clarifier le rôle des jeux 1,0 / 1,5 / 6,5 mm entre journaux, épaulements et entretoises et ajouter, si nécessaire, une retenue axiale positive correctement cotée.
5. Concevoir le carter fendu comme une vraie pièce, avec alésage Ø47, surface de glissement, couvercles, espace de float et moyen de limiter le fluage sans bloquer le déplacement axial.
6. Confirmer les matériaux, les températures, les charges inversées et la lubrification avant de retenir le 6204.
7. Conserver le NU204 comme référence alternative tant que la charge minimale et l'interface interne ne sont pas résolues.

Aucune géométrie Blender n'a été modifiée.

## 9. Références fabricant

- SKF 6204 — fiche produit officielle : dimensions, tolérances, butées, C, C₀ et facteurs de calcul : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204
- SKF Bearing Maintenance Handbook, chapitre « Bearing arrangements » et « Selection of fit », pages imprimées 30 à 38 : https://www.skf.com/binaries/pub12/Images/0901d1968013be94-SKF-bearing-maintenance-handbook---10001_1-EN%281%29_tcm_12-463040.pdf

## 10. Fichiers de calcul

- Extraction Blender en lecture seule : `simulation/experiments/mechanical-design/audit_tr24x5_floating_bearing_mount_scene_v1.py`
- Audit d'interface / dilatation : `simulation/experiments/mechanical-design/audit_tr24x5_floating_bearing_mount_v1.py`
- Géométrie extraite de la scène : `simulation/results/tr24x5_floating_bearing_mount_v1/v3_crossshaft_scene_geometry_v1.json`
- Rapport JSON : `simulation/results/tr24x5_floating_bearing_mount_v1/tr24x5_floating_bearing_mount_v1.json`
- Audit d'interface CSV : `simulation/results/tr24x5_floating_bearing_mount_v1/bearing_interface_audit_v1.csv`
- Sensibilité thermique CSV : `simulation/results/tr24x5_floating_bearing_mount_v1/floating_travel_thermal_sensitivity_v1.csv`


## Mise à jour — ajustements et candidat N204 ECP

Le criblage des sièges du 6204 est documenté dans `docs/mechanical/tr24x5-radial-floating-bearing-alternatives-v1.md`. À titre de départ SKF pour la faible charge radiale tournante de la bague intérieure, la classe j6 donne une portée théorique de 19,996 à 20,009 mm ; le jeu/serrage résultant face à l'alésage catalogue du 6204 peut aller de 4 µm de jeu à 17 µm d'interférence. La classe k5 est plus serrée et nécessite le choix approprié de jeu radial interne. Les logements H7/H8 donnent des plages de jeu géométrique, mais ne valident pas l'aptitude au glissement sous charge réversible.

Le N204 ECP (20 × 47 × 14 mm) est maintenant ajouté comme alternative à flottement interne. Son facteur de charge minimale publié (0,12) abaisse le minimum estimé à environ 85,57 N au régime V3, mais ne satisfait toujours pas le cas MuJoCo 420 kg. Il satisfait le cas nominal MuJoCo 720 kg avec une marge limitée. Son orientation de brides et ses appuis de logement (43 à 43,5 mm) sont différents du NU204 ; la CAO V3 doit être reconfigurée uniquement après choix d'une architecture.
