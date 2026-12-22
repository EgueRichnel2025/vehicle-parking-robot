# V8 — détail du pied de selle, variantes de cordon et accès torche proxy

## Objet

Le candidat C conserve une selle en U, raccourcit ses jambes latérales et déplace le joint au pied afin de sortir le cordon de la zone masquée par la joue. Cette étude examine l'effet de trois hauteurs de pied, trois longueurs de cordon par côté et une enveloppe générique d'accès torche.

**Il s'agit d'une étude géométrique de scénario.** Aucune pièce n'a été mesurée et aucune taille de soudure, nuance, procédure ou architecture n'est sélectionnée.

## Hypothèses

| Paramètre | Scénario |
|---|---:|
| RHS | 76 × 88 × 4,5 mm |
| Rayon extérieur RHS | 4,5 mm |
| Longueur représentée | 100 mm |
| Selle | épaisseur nominale héritée 12 mm |
| Pied de selle balayé | Z = 28 / 30 / 32 mm |
| Ancien pied de référence | Z = 18 mm |
| Longueur de cordon par côté | 12 / 16 / 22 mm |
| Patte triangulaire proxy | 3 mm, non sélectionnée |
| Run-out géométrique | 3 mm à chacune des deux extrémités |
| Centre pilote M5 historique | X = 18 mm, Z = 44,5 mm |
| Pilote M5 représenté | Ø4,2 mm × 9,5 mm de profondeur, marqueur visuel seulement |

Le rayon intérieur du RHS dans le maillage est régularisé numériquement à 0,05 mm afin d'éviter une section intérieure à rayon exactement nul. Ce rayon est une régularisation de maillage, pas une mesure du RHS.

## 1. Famille de neuf variantes

Les neuf cas combinent trois pieds et trois longueurs par côté. Les deux cordons sont centrés sur X=14 mm. Les retraits de chaque extrémité par rapport à la longueur longitudinale historique de la selle sont : 5 mm pour un cordon de 12 mm, 3 mm pour 16 mm, et 0 mm pour 22 mm.

Le profil triangulaire de 3 mm est mis à l'échelle le long de 3 mm à chaque extrémité. Le modèle garde 2 % de section à la station terminale pour fermer le solide numérique ; ce traitement n'est pas un profil de run-out prescrit.

**Correction du 15 décembre 2026 :** les deux sommets mobiles du triangle sont mis à l'échelle linéairement ; son aire décroît donc comme le carré du facteur d'échelle. L'ancienne approximation `aire × (L − run-out)` surestimait le volume de5,32 à11,93%. Le nouveau rapport intègre les deux rampes et correspond au volume des solides Blender à moins de0,00015mm³ par côté. Le calcul de groupe de lignes et les dimensions CAO ne sont pas modifiés par cette correction volumique. Voir aussi [le dépistage du transfert d'efforts](front-arm-v8-toe-weld-transfer-screen-v1.md).

| Longueur par côté | Longueur totale deux côtés | Partie à section pleine par côté | Volume triangulaire idéal deux côtés avec run-outs |
|---:|---:|---:|---:|
| 12 mm | 24 mm | 6 mm | 72,3672 mm³ |
| 16 mm | 32 mm | 10 mm | 108,3672 mm³ |
| 22 mm | 44 mm | 16 mm | 162,3672 mm³ |

Par rapport au chemin historique C de 130 mm au total, ces chemins représentent respectivement des réductions de 81,54 %, 75,38 % et 66,15 %. Ces volumes et longueurs ne renseignent pas, à eux seuls, sur la capacité portante.

## 2. Conséquence géométrique du déplacement du pied

La tangence verticale nominale supérieure est conservée à Z=39,5 mm. Déplacer le pied vers le haut réduit donc la hauteur rectiligne de joue restant jusqu'à cette tangence.

| Pied Z | Hauteur rectiligne restante | Réduction par rapport au pied Z=18 | Réduction d'aire de section de selle estimée par le profil |
|---:|---:|---:|---:|
| 28 mm | 11,5 mm | 46,51 % | 13,10 % |
| 30 mm | 9,5 mm | 55,81 % | 15,71 % |
| 32 mm | 7,5 mm | 65,12 % | 18,33 % |

L'aire est celle du polygone de section de selle, et non une aire résistante validée ni une mesure de résistance. La hauteur rectiligne et l'aire montrent néanmoins que déplacer le pied modifie significativement la géométrie de la joue.

### Zone M5 historique

Le classeur de géométrie conserve deux marqueurs d'axe Ø4,2 mm à X=18 mm/Z=44,5 mm, chacun illustrant une profondeur borgne nominale de 9,5 mm dans 12 mm de matière. Le résidu nominal derrière le fond serait de 2,5 mm. La distance géométrique entre le bas du cercle pilote et le nouveau pied vaut :

| Pied Z | Distance pied → bord inférieur du cercle pilote |
|---:|---:|
| 28 mm | 14,4 mm |
| 30 mm | 12,4 mm |
| 32 mm | 10,4 mm |

Ces marqueurs ne sont pas des perçages soustraits à la selle, ni un taraudage, un filet ou une vis. Les valeurs ne remplacent pas un contrôle de bord, de taraudage, d'arrachement, de matage, de précharge ou de fatigue.

## 3. Accès torche — enveloppe cylindrique générique

Un dépistage indépendant est effectué sur le cas `Z=30 mm`, `L=22 mm` par côté. L'outil représenté est une enveloppe simplifiée :

| Élément fictif | Rayon | Intervalle axial depuis le point d'arc |
|---|---:|---:|
| Buse proxy | 4 mm | 8 à 22 mm |
| Corps proxy | 8 mm | 22 à 52 mm |
| Garde nominale du screen | 2 mm | — |

Six angles ascendants dans le plan Y/Z ont été testés sur les deux côtés. Les distances sont obtenues à partir des sommets de l'enveloppe vers les surfaces obstacles ; l'intersection est contrôlée par recouvrement BVH triangulaire.

| Angle ascendant | Collision | Plus petite distance échantillonnée | Garde proxy de 2 mm |
|---:|---:|---:|---|
| 15° | Oui | 0,001 mm | Échec |
| 20° | Non | 0,477 mm | Échec |
| 25° | Non | 1,256 mm | Échec |
| 30° | Non | 2,036 mm | Passe de justesse |
| 35° | Non | 2,812 mm | Passe |
| 40° | Non | 3,578 mm | Passe |

Ce résultat suggère que, pour l'enveloppe inventée, une approche sensiblement montante est nécessaire ; à 30°, la marge de 0,036 mm au-dessus du seuil est trop petite pour conclure quoi que ce soit sur un outil réel. Les angles de 35–40° donnent plus de marge dans ce modèle, mais ne sont pas une consigne de soudage.

Le dépistage est uniquement au milieu du cordon et dans une section 2D. Il n'inclut pas une torche commerciale, son col, sa buse réelle, ses câbles, les mains, un robot, les bridages, la vision de l'opérateur, les angles de travail/avance qualifiés, les extrémités et le mouvement de balayage sur toute la longueur. La distance est un minimum échantillonné de sommets, pas un minimum continu exact.

## 4. Validation indépendante

Le validateur recharge la scène et recalcule :

- la topologie des 36 solides RHS/selles/cordons : fermeture, manifold, une seule composante et volume positif ;
- les 18 guides visuels orange, légèrement décalés à l'extérieur du solide proxy pour rendre le tracé lisible ; ce sont des courbes de surlignage, pas des volumes de soudure supplémentaires ;
- les neuf variantes et les dix-huit marqueurs M5 ;
- l'absence de recouvrement surfacique positif dans les écrans de section partagés ;
- les douze poses de l'enveloppe torche, avec comparaison du résultat et de l'écart minimum à l'échantillonnage près.

Statut du validateur : `passed_independent_scene_topology_section_and_proxy_tool_recheck`.

## Décision provisoire

Cette étude ne sélectionne aucune des neuf configurations. Elle met en évidence un arbitrage direct : plus le pied est remonté, plus l'accès au cordon est géométriquement ouvert, mais plus la hauteur de joue et l'aire de section de selle diminuent. Les longueurs de cordon testées sont également très inférieures au chemin historique de 130 mm. Le chemin de 22 mm par côté et le pied Z=30 mm restent un cas de travail pour approfondir l'enveloppe d'outillage, pas une solution retenue.

**La prochaine étape avant FEM n'est pas un raffinement de maillage :** il faut établir la géométrie réelle mesurée, définir le chemin et la section de soudure avec les terminaisons qualifiées, vérifier l'interface M5 réelle et démontrer la capacité de transfert d'effort avec les matériaux et les charges réels. Ensuite seulement un modèle structurel représentatif pourra être reconstruit.

## Fichiers

- Générateur : `simulation/experiments/mechanical-design/build_front_arm_v8_toe_weld_detail_sweep_v1.py`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_front_arm_v8_toe_weld_detail_sweep_v1.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_toe_weld_detail_sweep_v1.blend`
- Rendu : `assets/renders/front_arm_v8_toe_weld_detail_sweep_v1/toe_weld_detail_sweep.png`
- Rapport : `cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json`
- Validation : `cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1_validation.json`
- Tests : `tests/test_front_arm_v8_toe_weld_detail_sweep.py`

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_toe_weld_detail_sweep_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v8_toe_weld_detail_sweep_v1.py
pytest -q tests/test_front_arm_v8_toe_weld_detail_sweep.py
```

## Limites et autorisations

Aucune mesure physique, acceptation d'ajustement, taille de soudure sélectionnée, contrôle de code, WPS/PQR, validation de fixation M5, dimensionnement, FEA, fatigue, essai de preuve, fabrication, mouvement télescopique chargé ou levage de véhicule autorisés.
