<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 — relevé de l'interface châssis / longeron du chariot vertical

Date : 15 décembre 2026  
Statut : **audit géométrique CAO terminé ; entrée métrologique physique préparée mais vide. Aucun berceau, assemblage boulonné ou soudé n'est sélectionné.**

## 1. Objet et décision immédiate

Le chariot de levage vertical V5 doit être repris sur le châssis du robot, mais le modèle actuel ne décrit pas une vraie section mécanique du longeron. Le constructeur compact V2 crée le longeron comme un parallélépipède `vtkCubeSource` de 560 × 40 × 42 mm. Il n'y a ni tube creux, ni épaisseur de paroi, ni rayon d'angle, ni matériau, ni zone de perçage/soudage déclarée.

Il serait donc incorrect de concevoir dès maintenant une bride en U, un collier de serrage, des boulons traversants ou des cordons sur une section supposée. Cette étape produit un relevé indépendant de la zone, un formulaire métrologique strict et une géométrie de référence limitée au modèle nominal.

## 2. Audit géométrique réouvert dans Blender

L'audit `audit_front_arm_v5_chassis_interface_geometry_v1.py` rouvre la scène V5 du chariot et recalcule les bornes monde des pièces concernées. Résultats :

| Élément | Bornes ou dimension nominale |
|---|---|
| Longeron gauche `Front_Compact_v2_deployed_03` | X −1640 à −1080 ; Y −148 à −108 ; Z 12 à 54 mm |
| Longerons dans le constructeur compact V2 | 560 × 40 × 42 mm ; générés comme boîte pleine |
| Capot supérieur `Front_Compact_v2_deployed_04` | X −1490 à −1230 ; Y −145 à −111 ; Z 54 à 60 mm |
| Traverse d'extrémité `Front_Compact_v2_deployed_06` | X −1110 à −1050 ; Y −185 à +185 ; Z 12 à 48 mm |
| Platine basse `V5_Lift_Fixed_Lower_Anchor_Plate` | X −1121 à −1077 ; Y −139 à −117 ; Z 54 à 58 mm |

La platine et le longeron ont un plan Z nominal commun à 54 mm. Leur recouvrement projeté en XY vaut environ **902 mm²** (41 × 22 mm), soit environ 93,2 % de la base projetée de la platine. La platine dépasse cependant le bout du longeron de **3 mm** en X. Ses marges latérales nominales sur la largeur du longeron valent 9 mm de chaque côté.

Le capot supérieur finit 109 mm avant le début de la platine : il ne la renforce pas. La traverse d'extrémité recouvre une partie de l'empreinte en plan, mais sa face supérieure est à Z=48 mm, soit **6 mm sous le bas de la platine**. Elle n'est pas comptée comme support ou entretoise.

Ces calculs décrivent uniquement des projections et plans issus de maillages CAO. Ils ne prouvent ni contact sous précharge, ni planéité, ni matière porteuse, ni friction, ni capacité de cisaillement/arrachement. La platine ne possède aucun motif de fixation au châssis.

## 3. Formulaire de mesures physiques

Le fichier `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json` est volontairement vierge. Ne pas y recopier automatiquement les cotes nominales de la CAO. Il demande :

- identification de l'échantillon physique et classification : barre pleine, tube fermé, profilé ouvert ou autre ;
- largeur extérieure et hauteur extérieure à trois stations X ;
- quatre rayons d'angle si la section en possède ;
- planéité et inclinaison de la face supérieure, rectitude longitudinale ;
- longueur et largeur réellement disponibles dans la zone de montage ;
- dégagements au-dessus, au-dessous, côté intérieur et côté extérieur ;
- distances à l'extrémité du longeron et à la traverse adjacente ;
- identification matière traçable ;
- autorisation ou interdiction explicite de percer et de souder ;
- photographies des faces de référence et de la zone de montage.

Pour une section creuse fermée ou ouverte, le formulaire demande les épaisseurs par face déclarée (`required_wall_faces`), mesurées à trois stations. Pour une barre réellement pleine, les épaisseurs de paroi ne sont pas applicables : il ne faut pas inventer quatre valeurs.

Chaque caractéristique mesurée doit consigner sa méthode, son instrument, sa résolution et son incertitude élargie. Les trois stations par dimension permettent de documenter la dispersion ; elles ne définissent pas une tolérance de fabrication.

## 4. Références de mesure proposées

Avant la prise de mesure, identifier et photographier les datums réels :

- A : face supérieure pressentie pour le montage ;
- B : face latérale intérieure ;
- C : face d'extrémité transversale.

Relever les trois stations longitudinales près de l'extrémité pivot, au centre de la future zone de montage et vers l'extrémité éloignée. Ne pas forcer un assemblage à blanc, ne pas meuler de cordon et ne pas percer une pièce pour rendre une mesure accessible.

Les instruments doivent être appropriés à la grandeur : pied à coulisse/micromètre pour les dimensions accessibles, jauges de rayon pour les coins, comparateur ou MMT pour planéité/rectitude, et ultrasons adaptés/étalonnés ou mesure sur coupe autorisée pour les parois. Une résolution affichée n'est pas l'incertitude de la mesure.

## 5. Validation du formulaire

Le validateur `simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py` calcule min/max/moyenne/étendue uniquement lorsque trois observations distinctes et les métadonnées de mesure sont présentes. Il vérifie aussi que les sections creuses déclarent et mesurent chacune de leurs faces.

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py --init-template
python3 simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py
python3 simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py --require-complete
```

Le premier appel crée le formulaire s'il n'existe pas. Le deuxième produit un rapport d'incomplétude sans erreur de structure. Le mode `--require-complete` renvoie le code 2 tant que les dimensions, le type de section, la matière, les autorisations de fixation et les preuves physiques ne sont pas consignés.

Fichiers :

- Audit géométrique Blender : `simulation/experiments/mechanical-design/audit_front_arm_v5_chassis_interface_geometry_v1.py` ;
- Rapport géométrique : `cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json` ;
- Formulaire : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json` ;
- Validateur : `simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py` ;
- Rapport de formulaire : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json` ;
- Tests : `tests/test_front_arm_v5_chassis_interface_metrology_v1.py` ;
- Schéma : `assets/diagrams/mechanical/front-arm-v5-chassis-interface-metrology-v1.svg`.

## 6. Porte d'entrée pour la conception du berceau

Le berceau ne doit être modélisé qu'après revue de la section et des permissions. Selon le résultat physique, l'architecture pourra être : selle enveloppante autour d'un tube, bride d'extrémité sur une barre pleine, ou support rapporté sur une traverse dédiée. Ces architectures ne sont pas interchangeables.

Après entrée métrologique, la suite devra fixer les datums, construire la zone d'interface paramétrique avec les vrais rayons/épaisseurs, examiner l'accès aux outils et aux fixations, calculer le groupe de boulons ou les soudures autorisés, puis valider le chemin d'effort du sous-châssis. Le moment historique de 3,68 kN·m reste une hypothèse de sensibilité tant que les charges réelles ne sont pas approuvées.

**Aucune capacité de charge, taille de boulon/soudure, FEA, autorisation de fabrication, mouvement sous charge ou levage d'un véhicule n'est accordé par cet audit.**
