<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage de pression de contact crémaillère–cliquet TR24×5 — V1

Date : 20 décembre 2026  
Statut : **sensibilité de contact uniquement ; aucune géométrie de nez, matière ou pression admissible n'est sélectionnée.**

## 1. Objet et charge d'entrée

Le profil unidirectionnel du prototype utilise une bille de cliquet de rayon 0,75 mm. Le cas de défaut d'un seul côté donne une pointe de contact MuJoCo de 34 234,805 N. Cette force est issue d'un modèle numérique simplifié, pas d'une mesure ni d'une charge de calcul homologuée. La masse de 720 kg utilisée dans le modèle reste une hypothèse non vérifiée.

L'objectif est de montrer la sensibilité de l'interface au rayon du nez et à l'aire projetée d'un patin. Il ne s'agit pas d'une validation de contact.

## 2. Sensibilité sphère sur plan — Hertz

Pour une sphère élastique sur un plan, la formule de Hertz donne :

[
a = \left(\frac{3 F R}{4 E^*}\right)^{1/3}
]

[
p_0 = \frac{3F}{2\pi a^2}
]

[
\delta = \frac{a^2}{R}
]

où (a) est le rayon de contact, (R) le rayon de la sphère, (E^*) le module élastique réduit et (delta) l'approche élastique théorique.

Le balayage combine des rayons de 0,75 à 32 mm et des modules réduits de 50 à 160 GPa. Ces modules sont des paramètres de sensibilité, pas des propriétés attribuées à une matière choisie.

### Géométrie actuelle : bille de 0,75 mm

Pour (E^*=115) GPa :

| Grandeur | Valeur théorique |
|---|---:|
| Rayon de bille | 0,75 mm |
| Rayon de contact (a) | 0,551 mm |
| Rapport (a/R) | 0,735 |
| Pression de pointe Hertz (p_0) | 53 804 MPa |
| Approche élastique théorique | 0,405 mm |

Le rapport (a/R=0,735) est beaucoup trop grand pour considérer le résultat comme une prévision Hertz fiable dans l'hypothèse de petit contact. La pression théorique de 53,8 GPa n'est donc pas une contrainte de conception ni une capacité nécessaire d'une pièce réelle. Elle indique plutôt que la bille miniature du modèle n'est pas une représentation crédible de l'interface matérielle à cette charge.

## 3. Sensibilité de patin plan — pression projetée moyenne

Une seconde comparaison divise la force par une aire rectangulaire nominale supposée :

[
p_{moy} = \frac{F}{bL}
]

| Largeur × longueur du patin | Aire projetée | Pression moyenne projetée |
|---:|---:|---:|
| 4 × 4 mm | 16 mm² | 2 139,7 MPa |
| 8 × 8 mm | 64 mm² | 535,0 MPa |
| 12 × 10 mm | 120 mm² | 285,3 MPa |
| 16 × 12 mm | 192 mm² | 178,3 MPa |
| 20 × 16 mm | 320 mm² | 107,0 MPa |

Ces valeurs supposent que toute l'aire rectangulaire porte uniformément la force. Elles ne modélisent ni l'inclinaison, ni le désalignement, ni l'écrasement local, ni les bords du patin. Elles ne doivent pas être utilisées comme pression admissible.

## 4. Interprétation

La bille de 0,75 mm est un artifice géométrique de contact dans le prototype, pas un choix d'interface. L'effort de retenue impose d'étudier un nez beaucoup plus large ou une surface plane de reprise, avec une géométrie qui transmet la charge sans concentration locale excessive.

Une solution de patin plat ne peut pas être dimensionnée par la seule pression moyenne : l'appui réel, l'épaisseur du patin, le pied de dent, le rayon de raccordement, la dureté et la souplesse de l'ensemble doivent être modélisés.

## 5. Limites

1. La force d'entrée est un pic d'un modèle MuJoCo simplifié, pas une charge mesurée ou nominale.
2. La formule Hertz sphère–plan n'est pas fiable lorsque la zone de contact devient grande par rapport au rayon de sphère ou à l'épaisseur locale du corps.
3. La pression projetée d'un patin plan suppose une distribution uniforme sur une aire rectangulaire arbitraire.
4. Aucun matériau, traitement thermique, dureté, revêtement, état de surface, lubrification ou pression admissible n'est choisi.
5. Aucun écrasement plastique, matage, brinelling, usure ou fatigue n'est étudié.
6. Aucun calcul FEA ni essai avec film de pression ou empreinte instrumentée n'est réalisé.
7. Aucun dimensionnement, fabrication, levage réel ou exploitation n'est autorisé.

## 6. Livrables

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_rack_pawl_contact_pressure_v1.py`
- Hertz CSV : `simulation/results/tr24x5_rack_pawl_contact_pressure_screen_v1/tr24x5_rack_pawl_contact_pressure_screen_v1_hertz.csv`
- Patin plan CSV : `simulation/results/tr24x5_rack_pawl_contact_pressure_screen_v1/tr24x5_rack_pawl_contact_pressure_screen_v1_flat_pad.csv`
- JSON : `simulation/results/tr24x5_rack_pawl_contact_pressure_screen_v1/tr24x5_rack_pawl_contact_pressure_screen_v1.json`
- Tests : `tests/test_tr24x5_rack_pawl_contact_pressure_screen_v1.py`

**Conclusion :** la bille de 0,75 mm doit rester un artifice de simulation et ne doit pas être reprise dans une CAO industrielle. La prochaine itération de contact devra employer un patin de retenue de dimensions réalistes et une géométrie de dent à appui réparti, puis être vérifiée par contact non linéaire et essais physiques.
