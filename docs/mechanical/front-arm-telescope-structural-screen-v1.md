# Pré-étude structurelle du bras télescopique V5 — V1

**Statut :** dépistage défavorable pour les profils U actuels. Un profil RHS fermé est comparé, mais son intégration géométrique n'est pas validée.

## 1. Base de charge

Le modèle dynamique V10 du dépôt utilise une masse provisoire de **420 kg par roue**. Avec deux semelles par roue, le partage égal donne 2.059 kN par semelle en statique. Le dépistage applique un multiplicateur provisoire de 1.5, soit **3.089 kN par bras**. Le cas où une seule semelle reprend toute la charge du coin de roue donne **6.178 kN**.
La plage officielle Hyundai 2025 de 2 725–2 868 lb correspond à 1236–1301 kg à vide, soit 309–325 kg par roue en simple moyenne uniforme. Les 420 kg du modèle correspondent à 1.29 fois la moyenne par roue à vide haute; cela constitue une hypothèse de coin chargé, pas une mesure réelle.

Cette hypothèse de 420 kg n'est pas une mesure du véhicule. Hyundai publie une plage de masse à vide de 2 725 à 2 868 lb pour la gamme Elantra 2025. Les valeurs GVWR/GAWR exactes doivent être lues sur l'étiquette de certification de la voiture réelle.

## 2. Hypothèses

Matériau de comparaison : S355 steel benchmark (assumed only), E = 210 GPa, limite d'élasticité supposée 355 MPa. Avec FOS = 2.0, la contrainte admissible de dépistage est 177.5 MPa. Chaque section est étudiée isolément comme une poutre encastrée, avec la charge au terminal. La flèche est comparée à L/250, critère interne et non prescription réglementaire.

Les profils Blender ne possèdent pas de nuance d'acier définie. Le nom graphique « alloy » ne constitue pas une spécification matériau.

## 3. Profils U V5 actuels

| Section | U (largeur × hauteur × épaisseur, mm) | I_y (mm⁴) | W_min (mm³) | Levier (mm) | σ à 3,09 kN (MPa) | Flèche isolée (mm) |
|---|---:|---:|---:|---:|---:|---:|
| Base | 54.0 × 16.0 × 2.0 | 3,310.9 | 269.9 | 563.9 | 6,454.7 | 265.6 |
| Stage_1 | 46.0 × 12.0 × 1.6 | 1,140.7 | 122.2 | 437.9 | 11,066.2 | 360.9 |
| Stage_2 | 38.0 × 9.0 × 1.4 | 418.9 | 59.7 | 311.9 | 16,132.4 | 355.1 |
| Stage_3 | 30.0 × 6.0 × 1.2 | 105.0 | 22.5 | 185.9 | 25,559.5 | 300.0 |

La contrainte maximale du dépistage atteint 25,559.5 MPa, contre 177.5 MPa de comparaison S355/FOS2. Les profils U actuels sont donc rejetés comme structure porteuse dans cette enveloppe de charge. Le calcul ne capture pas leur torsion et gauchissement, qui peuvent aggraver le comportement.

## 4. Comparaison RHS fermé emboîté

| Section | RHS extérieur (l × h × t, mm) | Jeu mini nominal (mm/face) | I_y (mm⁴) | W (mm³) | σ à 3,09 kN (MPa) | σ si une semelle porte tout (MPa) | Masse/profil 186 mm (kg) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base | 60.0 × 86.0 × 4.0 | — | 1,123,888.0 | 26,136.9 | 66.6 | 133.3 | 1.612 |
| Stage_1 | 50.0 × 76.0 × 3.5 | 1.00 | 651,909.4 | 17,155.5 | 78.8 | 157.7 | 1.216 |
| Stage_2 | 41.0 × 67.0 × 3.2 | 1.00 | 385,935.5 | 11,520.5 | 83.6 | 167.3 | 0.949 |
| Stage_3 | 32.5 × 58.5 × 3.0 | 1.05 | 222,660.0 | 7,612.3 | 75.4 | 150.9 | 0.745 |

## 5. Alternative RHS compact — hauteur 70 mm

| Section | RHS extérieur (l × h × t, mm) | Jeu mini nominal (mm/face) | σ à 3,09 kN (MPa) | σ si une semelle porte tout (MPa) | Flèche isolée à 3,09 kN (mm) | Masse/profil 186 mm (kg) |
|---|---:|---:|---:|---:|---:|---:|
| Base | 54.0 × 70.0 × 4.0 | — | 96.8 | 193.6 | 1.4 | 1.355 |
| Stage_1 | 44.0 × 60.0 × 3.0 | 1.00 | 138.3 | 276.7 | 1.4 | 0.859 |
| Stage_2 | 36.0 × 52.0 × 2.5 | 1.00 | 163.1 | 326.1 | 1.0 | 0.606 |
| Stage_3 | 29.0 × 45.0 × 2.5 | 1.00 | 140.1 | 280.2 | 0.3 | 0.504 |

Cette variante conserve une hauteur extérieure maximale de 70 mm et laisse donc 20 mm avant le gabarit nominal de 90 mm. Elle passe le cas de partage égal dans ce calcul de flexion simplifié (contrainte maximale 163.1 MPa). Elle échoue toutefois au cas où une seule semelle reprend le coin de roue (contrainte maximale 326.1 MPa). La masse des seuls profils est 3.32 kg par bras (26.6 kg pour huit bras).

Le 70 mm RHS est donc un candidat conditionnel à un partage fiable et vérifiable entre les deux semelles, pas une structure robuste à une perte de contact.


Le premier candidat RHS 86 mm possède lui aussi un jeu nominal positif de 1,00 à 1,05 mm par face. Sa masse de profils est de 4.52 kg par bras contre 0.57 kg pour les U actuels. Il améliore la flexion mais fait 86 mm de haut pour un gabarit robot nominal de 90 mm : les patins, fixations, terminal, câbles et tolérances ne rentrent pas encore dans le bilan.

## 6. Réactions des patins de guidage — deuxième point bloquant

Pour réagir le moment du bras, deux stations longitudinales opposées doivent former un couple. La V5 place les centres à 34 mm. Avec un recouvrement de 60 mm et des patins de 18 mm, l’écartement maximal théorique des centres est 42 mm. Chaque patin inférieur mesure 18 × 14 mm, soit 252 mm².

| Interface | Charge | Réaction par station à 34 mm (kN) | Pression sur 252 mm² (MPa) | Pression à 42 mm (MPa) |
|---|---|---:|---:|---:|
| I1 Base/Stage_1 | 3,089 kN | 51.23 | 203.3 | 164.6 |
| I2 Stage_1/Stage_2 | 3,089 kN | 39.79 | 157.9 | 127.8 |
| I3 Stage_2/Stage_3 | 3,089 kN | 28.34 | 112.5 | 91.0 |

Ces pressions sont des demandes idéales calculées en supposant qu’un seul patin de fond de chaque station reprend la réaction. Elles ne sont pas comparées à une limite POM, car le grade, la durée, la température, la vitesse et la lubrification du POM ne sont pas définis. Les surfaces requises pour réduire la pression, les charges de perte de partage et les autres cas figurent dans le JSON.

Point d’architecture : le profil U est ouvert vers le haut. Le constructeur V5 ne modélise pas de couvercle anti-soulèvement continu ni deux surfaces de roulement opposées explicitement dimensionnées. Un couple de réactions verticales exige pourtant une retenue dans les deux directions. Tant que cette voie d’effort n’existe pas, le modèle ne prouve pas que les sections restent capturées sous moment.

## 7. Serrage du flanc de pneu — sensibilité

Si la composante verticale est transmise par frottement sur le flanc, F_v ≤ μF_n donne :

| μ hypothétique | Effort normal par semelle (kN) | Pression moyenne sur 70 × 50 mm (MPa) |
|---:|---:|---:|
| 0.30 | 10.30 | 2.94 |
| 0.40 | 7.72 | 2.21 |
| 0.60 | 5.15 | 1.47 |

Ces valeurs sont une sensibilité de Coulomb seulement. Le coefficient réel caoutchouc/pneu, la surface réellement en contact et la limite admissible du flanc sont inconnus. L'effort normal est une charge axiale potentielle pour le bras et doit être intégré au flambement et au dimensionnement de l'actionneur.

## 8. Décisions

1. V5 reste une séquence cinématique et une géométrie d'encombrement ; les profils U ne sont pas acceptés comme structure porteuse.
2. Les réactions idéales de couple aux patins sont de 28,3 à 51,2 kN par station pour le partage égal, selon l'interface. Une empreinte POM de 252 mm² donnerait 112 à 203 MPa à 34 mm d'espacement, ou 91 à 165 MPa à 42 mm. Aucun grade POM ni limite de pression n'est défini.
3. Le profil U ouvert n'a pas de retenue anti-soulèvement opposée modélisée; le chemin du couple vertical n'est donc pas établi. Une architecture de guidage capturée à deux directions est nécessaire.
4. Le RHS 86 mm passe la flexion isolée, mais ne laisse que 4 mm dans le gabarit de 90 mm avant autres composants. Le RHS 70 mm passe seulement le partage égal et échoue au cas une semelle porte tout le coin.
5. Le modèle suivant doit traiter les sections emboîtées, les réactions de guides, le contact réparti sur les patins, la retenue verticale, la torsion, l'excentration et le cas de perte d'un appui, puis être vérifié par EF indépendante.
6. Relever les étiquettes GVWR/GAWR et mesurer les charges réelles par essieu/coin du véhicule avant de figer les charges.

## 9. Limites

Pas de FEA, flambement/local buckling, fatigue, matage des goupilles, pression POM, soudure, tolérances, contact pneumatique, stabilité du véhicule ni validation de levage. Aucun essai physique chargé ne doit être fait sur la base de cette étude.

## Fichiers

- simulation/experiments/mechanical-design/front_arm_telescope_structural_screen_v1.py
- simulation/results/front_arm_telescope_structural_screen_v1.csv
- simulation/results/front_arm_telescope_structural_screen_v1.json
- docs/mechanical/front-arm-telescope-structural-screen-v1.md

Références internes : cad-aligned-wheel-lift-dynamics-v10.md (420 kg/coin de roue, hypothèse provisoire) et front-arm-deployment-sequence-v5.md (géométrie V5).
