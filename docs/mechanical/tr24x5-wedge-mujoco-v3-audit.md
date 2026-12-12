<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit du couple vis TR24×5 + cale 8° — v3

Date : 10 décembre 2026. Moteur : MuJoCo 4.1.0, pas physique 1 ms.

## Conclusion de l'audit

L'écart initial de 20,3× n'était pas une propriété du mécanisme. Il provenait de plusieurs erreurs dans le modèle et dans la lecture du couple : les cales pénétraient dans le volume du pneu, l'effort de sortie d'un contrôleur de position était pris pour le couple de charge transmis par la vis, et le calcul statique traitait le galet suiveur roulant comme un patin en glissement. La version v3 corrige ces points et obtient un accord à environ 9 % entre la réaction dynamique de charge corrigée du frottement de filetage et le calcul statique indépendant.

## 1. Origine de l'anomalie v1

Le pneu a une largeur de 195 mm, donc une demi-largeur de 97,5 mm. Les cales étaient centrées à Y = ±75 mm avec une largeur de 70 mm : leur face intérieure arrivait à ±40 mm, dans le volume du pneu. Les galets suiveurs placés à Y = ±75 mm étaient eux aussi à l'intérieur de l'enveloppe du pneu.

L'inspection des contacts v1 a montré :
- pénétration pneu–cale jusqu'à 57,5 mm ;
- pénétration galet suiveur–pneu de 37,5 mm ;
- contacts pneu–cale dont la force normale affichée dépassait 1,13 MN ;
- forces artificiellement énormes sur les galets et couples de commande atteignant 22,395 N·m en moyenne par vis.

Les couples v1 ne décrivaient donc pas la résistance du mécanisme : ils étaient contaminés par des collisions géométriques impossibles.

## 2. Correction géométrique v2

Les deux pistes cale–galet ont été déplacées à Y = ±140 mm. Avec 70 mm de largeur, leur face intérieure se trouve à ±105 mm, soit 7,5 mm hors du flanc du pneu. Leur face extérieure atteint ±175 mm et reste dans la largeur de base de 380 mm.

Le modèle v2 ajoute un compteur des interférences interdites entre pneu, cales, galets suiveurs et rouleaux de soutien. Résultat : zéro contact interdit sur toute la séquence de 23 s. Les dix contrôles géométriques et fonctionnels passent.

La v2 conservait toutefois un ressort vertical de 50 kN/m attaché au corps roue, alors que le périmètre revendiqué est une charge rigide sans suspension. Ce ressort introduisait une charge additionnelle dépendante du déplacement. Il a été retiré en v3.

## 3. Mesurer le bon couple

Le champ data.actuator_force est la sortie du contrôleur de position/vitesse. Il inclut l'erreur de poursuite de trajectoire et les effets dynamiques de la commande. Ce n'est pas, à lui seul, le couple de charge transmis par le filetage.

Pour mesurer la charge dans ce modèle, v3 relève la réaction généralisée au degré de liberté angulaire de chaque vis (qfrc_constraint au joint de vis), transmise par l'égalité hélicoïdale idéale vis–cale. Le frottement du filetage n'étant pas résolu par contact dans MuJoCo, on applique ensuite le multiplicateur analytique du filetage.

À 4,5 s sur la v2, l'effort du contrôleur valait 1,684 N·m tandis que la réaction de contrainte au joint de vis valait environ 0,313 N·m. Confondre ces deux valeurs surestime donc l'effort de charge.

## 4. Hypothèses statiques cohérentes

Le galet suiveur roule sur la rampe. On ne doit pas utiliser la relation de glissement d'un patin avec une force de frottement μN complète. Le contrôle statique indépendant utilise donc la composante idéale de la rampe :
- masse totale soutenue : 437,1 kg (charge roue 420 kg + chariot 15 kg + six rouleaux 1,2 kg + deux galets suiveurs 0,9 kg) ;
- charge verticale par cale : 2 144,1 N ;
- angle de cale : 8° ;
- force horizontale idéale par cale : 301,3 N ;
- vis TR24×5, avance 5 mm/tr, diamètre moyen supposé 21 mm ;
- coefficient de frottement de filetage supposé 0,12 et demi-angle de flanc 15° ;
- angle d'avance 4,334°, angle de frottement équivalent 7,082°, multiplicateur de couple de filetage 2,664.

Le frottement de roulement et les pertes de palier ne sont pas qualifiés par cette estimation statique. L'accord dynamique/statiquement obtenu reste donc un contrôle d'ordre de grandeur, pas une validation expérimentale.

## 5. Résultats v3

| Indicateur | Résultat |
|---|---:|
| Levée maximale du chariot | 39,879 mm |
| Course de cale au verrouillage | 284,610 mm par cale |
| Contacts pneu–rouleaux au verrouillage | 6 |
| Contacts pneu–sol en position haute | 0 |
| Dérive du verrouillage sous 150 N inverses par cale | 0,0048 mm |
| Écart final roue / sol nominal | −0,003 mm |
| Interférences pneu–cale/galet/rouleau | 0 |
| Contrôles automatiques | 10/10 PASS |
| Réaction moyenne idéale transmise à chaque vis | 0,262 N·m |
| Couple moyen par vis après correction du frottement de filetage | 0,699 N·m |
| Pic corrigé estimé par vis | 0,765 N·m |
| Estimation statique indépendante par vis | 0,639 N·m |
| Rapport dynamique corrigé / statique | 1,09 |
| Couple corrigé moyen de la paire | 1,397 N·m |
| Puissance mécanique moyenne estimée de la paire à 426,92 tr/min | 62,5 W |

Le couple moyen du contrôleur de position reste publié séparément (1,162 N·m par vis en moyenne, pic 1,641 N·m), uniquement comme indicateur de suivi de trajectoire. Il ne sert pas au dimensionnement mécanique.

## 6. Limites restantes

- L'égalité hélicoïdale impose un pas idéal ; les filets, l'écrou et leur pression de contact ne sont pas maillés.
- Le frottement de filetage est une correction analytique fondée sur des hypothèses, pas une mesure fournisseur.
- Les deux vis restent commandées séparément à consigne égale ; aucun arbre commun ni synchroniseur réel n'est modélisé.
- La goupille de 225 mm reste un placeholder dont la commande active deux contraintes idéales. Cisaillement, flexion et contact dans les trous ne sont pas calculés.
- Pneu, cales, galets et rouleaux restent rigides. Pas de pression de contact pneu, fatigue, soudure, contraintes locales, tolérances ou défauts de sol.
- La puissance de 62,5 W est une estimation de puissance mécanique moyenne à la vis dans ce scénario. Elle ne sélectionne ni moteur ni réducteur : rendement, facteur de service, transitoires, démarrage, marge, architecture d'accouplement et conditions réelles restent à calculer.

## Fichiers v3

- simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py
- simulation/models/tr24x5_wedge_lift_mujoco_v3.xml
- simulation/results/tr24x5_wedge_lift_physics_v3.csv
- simulation/results/tr24x5_wedge_lift_physics_summary_v3.json
- assets/animations/tr24x5_wedge_lift_physics_mujoco_v3.gif
- assets/renders/tr24x5_wedge_lift_displacement_mujoco_v3.png
- assets/renders/tr24x5_screw_torque_mujoco_v3.png
- Dossier temporaire simulation/results/wedge_screw_mujoco_frames_v3/ : supprimé le 11 décembre 2026 ; il peut être régénéré par python3 simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py. Les fichiers CSV/JSON v3 restent conservés.

La v1 reste conservée à titre d'historique, mais ses couples et ses forces de contact sont invalidés par les interférences décrites plus haut. La v3 est la référence courante pour la prochaine étape de conception, sous réserve de ses limites explicites.


## Précaution complémentaire — amortissement des joints de vis

Le MJCF de v3 conserve damping=0.02 N·m·s/rad sur les deux charnières des vis. À la vitesse moyenne de 44,71 rad/s, cela représente un couple visqueux de 0,894 N·m par vis ; à 67,06 rad/s, 1,341 N·m. Ce coefficient n'est pas mesuré et ne doit pas être interprété comme une perte réelle de palier. Il explique une part importante de l'écart entre la réaction de charge au joint et la sortie de l'actionneur de position. Voir motor-gearbox-sizing-v1.md pour la sensibilité et les exigences provisoires.
