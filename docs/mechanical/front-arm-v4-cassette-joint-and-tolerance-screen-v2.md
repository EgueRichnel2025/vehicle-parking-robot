# Pré-dimensionnement des jonctions de cassette V4 — V2

Date : 14 décembre 2026

**Statut : dépistage analytique préliminaire. Aucun cordon, clip ou tolérance n'est libéré pour fabrication.**

## 1. Base de calcul et séparation des chemins d'effort

Le modèle reprend la charge provisoire de 420 kg par coin × 1,5. Cette masse par coin n'est pas mesurée. Le cas défavorable de guidage suppose qu'un seul rail reprend toute la réaction de station :

| Interface | Réaction totale d'une station |
|---|---:|
| I1 | 34.84 kN |
| I2 | 27.05 kN |
| I3 | 19.27 kN |

La réaction normale de service doit passer par l'appui en compression de la tôle support de 1 mm contre la paroi du RHS. Le cordon ne doit pas être crédité comme chemin primaire de compression. La soudure est dépistée pour les efforts tangentiels, le décollement/reversal et les sollicitations de manutention. Tout déplacement du télescope sous charge véhicule reste interdit.

Le comparateur de cisaillement utilisé est Fy(S355)/√3/FOS2 = 102.5 MPa. S355 est uniquement un proxy : les nuances du RHS et de la tôle ne sont pas affectées.

## 2. Soudures de la tôle support

Hypothèses de sensibilité : gorge efficace a = 0,70 mm sur tôle de 1,00 mm, deux cordons longitudinaux, ou cordon périphérique. Ces hypothèses ne remplacent pas un calcul de code ni une qualification de procédé.

| Interface | Charge tangentielle μ=0,15 | Longueur totale requise |
|---|---:|---:|
| I1 | 5.23 kN | 72.8 mm |
| I2 | 4.06 kN | 56.6 mm |
| I3 | 2.89 kN | 40.3 mm |

| Interface | Charge tangentielle μ=0,30 | Longueur totale requise |
|---|---:|---:|
| I1 | 10.45 kN | 145.7 mm |
| I2 | 8.12 kN | 113.1 mm |
| I3 | 5.78 kN | 80.6 mm |

Les deux cordons de 50 mm (100 mm cumulés) dépassent le comparateur pour μ=0,30 sur I1 et I2, mais le respectent dans ce modèle simplifié sur I3. Le périmètre complet de cassette donne davantage de longueur efficace dans le modèle de cisaillement moyen sur les trois interfaces, mais un cordon continu peut provoquer retrait, voilage et fermeture des jeux. Il n'est donc pas retenu comme détail de fabrication. Les résultats par disposition sont conservés dans le CSV et le JSON.

Attention au domaine des codes : AWS D1.3/D1.3M:2025 couvre le soudage à l'arc de tôle/strip d'épaisseur nominale ≤5 mm, mais l'inclusion explicite des HSS dans son champ est limitée aux parois <3 mm et les connexions HSS sont hors de son domaine de conception. Les RHS V4 ont des parois de 4,0 à 4,5 mm ; il ne faut donc pas présumer que D1.3 couvre à lui seul le joint tôle-support/RHS. AWS D1.1/D1.1M:2025-AMD1 est une référence structurelle à examiner pour les éléments acier/tubulaires, sous réserve du matériau, du projet et de l'ingénieur responsable. Aucun de ces codes ne qualifie un procédé laser par la simple référence à leur nom. Le choix code/WPS/PQR et le détail final doivent être approuvés par l'ingénieur soudage.

## 3. Clip à ressort : dépistage d'une géométrie candidate

La géométrie V4 actuelle (bande de 0,30 mm et oreilles illustratives de 1,4 mm) ne définit ni longueur libre de poutre ni encoche d'accrochage mesurable. Elle ne peut donc pas être validée mécaniquement comme ressort.

Le plus gros insert du tableau V4 pèse environ 9.86 g avec ρ=1,45 g/cm³. Un choc de manutention hypothétique de 20 g, multiplié par un facteur de retenue 4.0, conduit à 7.74 N sur le clip, soit 3.87 N par crochet.

Géométrie candidate de ressort feuille en 301 demi-dur :

| Paramètre | Proposition |
|---|---:|
| Épaisseur | 0,50 mm |
| Largeur de chaque doigt | 14 mm |
| Longueur active en porte-à-faux | 20 mm |
| Préflèche en position verrouillée | 0,50 mm |
| Déflexion maximale pour libération | 0,80 mm |
| Nombre de doigts | 2 |

D'après le modèle de poutre encastrée à charge de bout, la précharge est 5.28 N par doigt (10.55 N totale) et la contrainte à la préflèche maximale est 289.5 MPa. Avec une limite conventionnelle de 2 sur la limite d'élasticité minimale annoncée de 758 MPa pour le 301 demi-dur, l'utilisation du comparateur vaut 76.4 %.

La force du ressort maintient les crochets engagés ; elle n'est pas la capacité ultime d'arrachement. Les crochets doivent reprendre l'inertie via un épaulement géométrique. Le calcul moyen de matage/cisaillement de 2 crochets de 2 × 0,50 mm donne 3.87 MPa à la charge de retenue, mais l'arrachement de l'encoche, la flexion locale, le cam-out, les concentrations de contrainte et la fatigue restent inconnus.

La nuance 301 demi-dur est un candidat de matière, pas une désignation d'achat finale. Il faudra un certificat de bobine/lot à 0,50 mm, un rayon de formage, une procédure de découpe sans bavure et un essai de cycles. Le ressort ne doit pas être soudé dans son état écroui.

## 4. Fermeture des tolérances

Le jeu radial par face se calcule ainsi : (dimension interne hôte − dimension extérieure enfant)/2 − épaisseur support − épaisseur insert.

Pour un approvisionnement RHS selon EN 10219-2:2019, l'exemple de tolérances repris ici est ±1 % (minimum ±0,5 mm) sur les dimensions extérieures sous 100 mm, et ±10 % sur l'épaisseur de paroi ≤5 mm. En ajoutant ±0,05 mm sur le support, ±0,05 mm sur l'insert et ±0,10 mm de déformation de soudage supposée par côté, le worst-case devient :

| Interface | Jeu nominal | Jeu min. avec tolérances RHS | Jeu max. |
|---|---:|---:|---:|
| I1 | 0.50 mm | -0.83 mm | 1.83 mm |
| I2 | 0.30 mm | -0.85 mm | 1.45 mm |
| I3 | 0.30 mm | -0.85 mm | 1.45 mm |

Les jeux négatifs montrent que la tolérance dimensionnelle du RHS standard ne suffit pas. Les tolérances de forme EN 10219-2 (concavité/convexité, torsion, rectitude), les revêtements et la température ne sont même pas inclus dans ce worst-case ; ils aggraveraient le risque.

### Route de précision proposée (non encore démontrée)

| Contrôle après soudage | Tolérance cible |
|---|---:|
| Dimension interne de l'hôte | ±0,05 mm |
| Dimension extérieure de l'enfant | ±0,05 mm |
| Épaisseur de support | ±0,03 mm |
| Épaisseur d'insert | ±0,03 mm |
| Forme/parallélisme résiduel par côté | ±0,05 mm |

Le worst-case radial total de cette route est 0.16 mm. Les jeux obtenus sont :

| Interface | Jeu min. route de précision | Jeu max. route de précision |
|---|---:|---:|
| I1 | 0.34 mm | 0.66 mm |
| I2 | 0.14 mm | 0.46 mm |
| I3 | 0.14 mm | 0.46 mm |

Cette route implique un usinage/rectification des surfaces de guidage après soudage, ou une méthode mesurée et contrôlée équivalente. Les valeurs sont des exigences proposées, pas des capacités fournisseurs garanties. Prévoir une inspection du couple hôte/enfant assemblé, sur plusieurs sections et sur toute la course. Un calage sélectif ne peut être introduit qu'avec une conception de cales prévue à cet effet.

## 5. Mouvement à vide : traînée axiale et arrêt opérationnel

L'étude d'actionnement V2 donne des réactions normales dynamiques à une station/un rail. Ce scénario est repris tel quel et n'a pas été recalibré pour la masse V4. Il ne représente pas le maintien service du véhicule ; le mouvement sous charge véhicule reste interdit.

| Interface | Traînée μ=0,15 | Traînée μ=0,30 | μ=0,30 × facteur 2 |
|---|---:|---:|---:|
| I1 | 307 N | 614 N | 1229 N |
| I2 | 237 N | 475 N | 950 N |
| I3 | 168 N | 337 N | 673 N |

Le contrôle des deux épaulements de crochet 2 × 2 × 0,50 mm, s'ils reprenaient seuls la traînée axiale de calcul, donne des utilisations supérieures au comparateur 301 demi-dur/FOS2 sur I1 et I2. Le clip ressort doit donc rester une retenue anti-rattle et de maintenance, pas le seul arrêt axial de fonctionnement.

Alternative à détailler : capot rigide démontable, repris par deux vis M3 classe 8.8 en cisaillement simple dans deux joues de 4 mm soudées au RHS hôte. Le calcul de premier ordre donne une utilisation maximale de vis de 0.658 et de matage de joue de 0.288 sur I1. Cela reste un candidat ; filets, prying, fatigue, arrachement de bord, soudures et verrouillage ne sont pas dimensionnés.

## 6. Dilatation et tolérance élargie

Avec le CTE iglide G catalogue et un CTE acier supposé de 12 × 10⁻⁶/K, la croissance libre différentielle sur les 50 mm de longueur d'insert à +40 °C est de 0.156 mm. Prévoir une extrémité de référence et une extrémité flottante, avec environ 0,20 à 0,25 mm de course axiale ; confirmer après définition de l'humidité et de la température réelle.

| Interface | Croissance différentielle en largeur à +40 °C | Par côté si centrée |
|---|---:|---:|
| I1 | 0.175 mm | 0.087 mm |
| I2 | 0.134 mm | 0.067 mm |
| I3 | 0.094 mm | 0.047 mm |

Si l'on ajoute au budget de précision V1 0,01 mm de dépôt de traitement et 0,02 mm de centrage d'assemblage, la pile unilatérale passe à 0.19 mm et laisse 0.11 mm de jeu au pire cas sur I2/I3. C'est une exigence de procédé proposée, pas une capacité atelier mesurée.

## 7. Décisions et points bloquants

1. Ne pas libérer la géométrie actuelle du clip V4 : le ressort et son engagement ne sont pas définis.
2. Développer un clip deux doigts en 301 demi-dur, 0,50 × 14 × 20 mm, avec 0,50 mm de préflèche et 0,80 mm de course de libération ; créer les encoches et l'épaulement anti-arrachement.
3. Ne pas imposer un cordon périphérique continu avant une maquette soudée et une mesure de distortion ; vérifier le cisaillement, le pelage, l'arrachement de paroi, la fatigue et l'inspection.
4. Exiger une fabrication de précision post-soudage ; l'approvisionnement RHS EN 10219 seul ne ferme pas les jeux.
5. Mesurer la charge réelle aux coins du véhicule, confirmer le partage entre rails et faces et interdire par interverrouillage tout déplacement sous charge.

## 8. Références

- igus iglide G, coefficient de dilatation : https://www.igus.com/plastic-bearings/resources/iglide-material-g300
- AWS D1.3/D1.3M:2025, portée officielle (tôle ≤5 mm ; HSS <3 mm seulement) : https://pubs.aws.org/Download_PDFS/D1.3-D1.3M-2025-PV.pdf#page=16
- AWS D1.1/D1.1M:2025-AMD1, code structurel acier actuel : https://pubs.aws.org/p/2330/d11d11m2025-amd1-structural-welding-code-steel
- EN 10219-2:2019, dimensions et tolérances RHS (aperçu de la table 2) : https://standards.iteh.ai/catalog/standards/cen/073cb87d-d24a-4cde-b626-79d9b01cb537/en-10219-2-2019
- Type 301, propriétés 1/2-hard : https://www.ess-steel.com/docs/301-stainless-steel_data-sheet.pdf
- 301 Full Hard, AMS 5519 datasheet : https://www.upmet.com/sites/default/files/products/datasheet/301-fh-datasheet.pdf

## 9. Livrables

- Script : simulation/experiments/mechanical-design/front_arm_v4_cassette_joint_screen_v2.py
- JSON : simulation/results/front_arm_v4_cassette_joint_screen_v2.json
- CSV : simulation/results/front_arm_v4_cassette_joint_screen_v2.csv
- Note : docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md

**Aucun dimensionnement de cette note n'autorise la fabrication ou le levage d'un véhicule.**
