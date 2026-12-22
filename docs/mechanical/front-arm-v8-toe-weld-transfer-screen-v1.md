# V8 — dépistage du transfert d'efforts par cordon au pied et contrôle M5

**Date :** 15 décembre 2026  
**Statut :** sensibilité analytique de premier ordre ; aucun admissible de soudure, aucune sélection de vis, aucun verdict de conformité.  
**Décision :** ne pas sélectionner l'architecture à cordon longitudinal seul au pied sur la base de son accès. Le chemin d'effort reste indéterminé tant que le contact selle/RHS et les efforts réels ne sont pas définis.

## 1. Objet

L'étude précédente a rendu le cordon au pied géométriquement accessible avec un chemin nominal total de44mm (22mm par côté). Cette note vérifie si ce seul chemin de soudure est une hypothèse raisonnable de transfert de charge, compare son indicateur de groupe à l'ancien chemin en C et reprend les données héritées de la retenue M5.

Il ne s'agit pas d'une étude de résistance complète. La méthode est un modèle élastique de groupe de lignes de soudure, avec dimensions et matières hypothétiques. Elle ne remplace ni un calcul selon le code applicable ni un modèle de contact représentatif.

## 2. Charges et hypothèses conservées

| Scénario | Effort total | Origine et statut |
|---|---:|---|
| Référence historique | 1 228,8 N | Ancien dépistage V2/V6 ; non recalibré sur le mécanisme final. |
| Sensibilité haute historique | 2 175,5 N | Ancienne sensibilité I1 : μ=0,30, pente5°, charge latérale hypothétique500N, course2s et facteur de service2. Ce n'est pas une poussée de blocage, une limite de courant ni un effort d'arrêt mesuré. |

Les deux valeurs sont reprises pour conserver la continuité avec les études antérieures. La valeur haute contient déjà le facteur de service historique utilisé dans son calcul ; ce rapport ne lui applique pas un second facteur.

Géométrie de scénario : RHS76×88×4,5mm, rayon extérieur4,5mm, flanc extérieur nominal àY=±38mm, face extérieure de selle àY=±50mm, axe M5 historiqueX=18/Z=44,5mm. Aucune cote n'a été relevée sur une pièce physique.

## 3. Méthode de groupe de lignes au pied

Le cas C étudié dans le balayage comporte une ligne de soudure longitudinale par côté, deX=3 à25mm, à la hauteur du pied. Trois pieds (`Z=28/30/32mm`), trois longueurs par côté (`12/16/22mm`) et trois pattes de cordon (`2,5/3,0/3,5mm`) sont balayés. Les deux extrémités utilisent le run-out géométrique de3mm du proxy CAO, dont la section triangulaire décroît linéairement jusqu'à2% de sa taille. Les pattes restent des hypothèses non sélectionnées.

Pour le groupe de lignes, le dépistage combine :

- cisaillement direct réparti sur la longueur efficace ;
- moment dans le plan associé à l'écart vertical entre la ligne de charge `Z=44,5mm` et le cordon au pied ;
- force de ligne normale associée à l'excentricité hors plan entre la face de charge et le flanc du RHS ;
- gorge géométrique d'un triangle égal `a/√2`, où `a` désigne la patte supposée.

Le profil de run-out réduit l'aire triangulaire selon le carré de l'échelle de section. Les propriétés de ligne sont pondérées par `scale²`, et non par `scale`.

**Hypothèse déterminante :** tout l'effort du côté considéré est affecté au cordon longitudinal de ce côté. Aucun appui en compression entre la selle et le RHS, aucune friction et aucun partage de charge par le contact de la couronne ou des flancs ne sont crédités. La réalité peut redistribuer une partie de l'effort par contact, mais cette répartition est inconnue parce que le jeu, la tolérance, la déformation et les surfaces réellement en appui ne sont pas établis.

## 4. Résultat comparatif : cordon au pied contre ancien groupe en C

Cas de comparaison : charge haute historique2,1755kN ; un côté reprend100% de l'effort ; patte égale proxy3mm ; excentricité hors plan nominale `eY=12mm`.

| Indicateur du groupe de lignes | Ancien chemin en C | Cordon longitudinal au pied, Z=30/L=22 |
|---|---:|---:|
| Longueur par côté | 65mm | 22mm |
| Longueur totale des deux côtés | 130mm | 44mm |
| Indicateur von Mises élastique du groupe | 70,28MPa | **468,26MPa** |
| Rapport d'indicateurs | 1,00 | **6,66** |

Cet écart est un signal d'arrêt pour le chemin au pied pris isolément. La ligne courte reprend l'excentricité verticale avec une longueur de groupe beaucoup plus faible et sans les deux retours d'extrémité du groupe C.

Ce n'est **pas** un verdict de non-conformité de la vraie pièce : la méthode suppose que le cordon porte seul toute la charge et ignore le contact selle/RHS. Mais l'inverse ne peut pas non plus être supposé : aucun appui porteur ou coefficient de partage n'est démontré. Il faut définir et mesurer l'interface, puis modéliser le chemin de charge complet avant de créditer un appui.

La comparaison garde le même effort, la même patte proxy, la même excentricité et la même méthode générale de groupe de lignes. Les fins de cordon ne sont cependant pas traitées de façon strictement identique : le toe-only applique la pondération d'aire `scale²` du run-out CAO, tandis que le comparateur C historique reprend son ancien échantillonnage uniforme sans pondération des run-outs arrondis. Le rapport conserve explicitement cette limite ; le ratio6,66 est un indicateur de sensibilité, pas une comparaison de résistance équivalente certifiée.

### Sensibilité à la hauteur et à la longueur

Indicateurs du groupe de lignes au scénario haut, un seul côté à100%, patte proxy3mm, `eY=12mm` :

| Pied Z | 12mm par côté | 16mm par côté | 22mm par côté |
|---:|---:|---:|---:|
| 28mm | 2 013,5MPa | 1 056,8MPa | 519,2MPa |
| 30mm | 1 810,7MPa | 951,2MPa | 468,3MPa |
| 32mm | 1 613,5MPa | 848,6MPa | 418,9MPa |

Ces valeurs très élevées doivent être lues uniquement comme indicateurs de la sensibilité du modèle « soudure seule ». Elles ne sont pas des contraintes de dimensionnement et ne possèdent aucun admissible. Le pied Z=32 réduit l'excentricité en hauteur dans ce calcul, mais il réduit aussi l'engagement rectiligne de selle à7,5mm et l'aire de sa section de18,33% par rapport au scénario de pied Z=18mm. On ne choisit donc pas Z=32 sur la seule base de la baisse de l'indicateur de soudure.

## 5. Retenue M5 — continuité de l'hypothèse V7

La pièce de détail V8 n'intègre toujours pas les trous taraudés : les symboles M5 de la scène sont des marqueurs visuels. Le dépistage ci-dessous reprend l'architecture V7 pour la vis épaulée ISO7379 DS6.5/M5, la patte mobile9,8mm et un levier de4,9mm. Il s'agit d'une comparaison héritée, pas d'une validation de l'assemblage V8 actuel.

| Cas haut historique | Effort sur l'épaulement | Indicateur combiné épaulement | Comparateur proxy | Utilisation indicative |
|---|---:|---:|---:|---:|
| Une seule vis reprend toute la charge d'un côté | 2 175,5N | 420,57MPa | 550MPa | 76,5% |
| Deux vis se partagent cette même charge | 1 087,8N par vis | 210,29MPa | 550MPa | 38,2% |

Le cas « deux vis se partagent une charge latérale » est une sensibilité de répartition supplémentaire ; il ne doit pas être confondu avec la disposition héritée où une vis épaulée est installée sur chaque flanc.

Le calcul combine cisaillement de l'épaulement et flexion comme une interaction simplifiée. Il n'inclut pas le rayon de raccordement au pied de l'épaulement, le soutien du filet, le matage/prying, la précharge réelle, le desserrage, la dispersion de serrage, les tolérances fournisseur ni la fatigue. `screen_pass` reste donc `null`.

### Taraudage et fond de trou

Le contrôle hérité de filetage M5×0,8 utilise9,5mm d'engagement, une aire de cisaillement interne approximative de130,57mm² et une sensibilité de précharge de6,9kN (50% de la charge d'épreuve historique de la vis). La contrainte moyenne calculée est52,84MPa, soit environ51,6% du comparateur de cisaillement S355 utilisé dans le dépistage historique. Cette ligne est une sensibilité de précharge seulement : elle ne vérifie pas la charge de service sur les flancs du filet et ne prescrit aucun couple de serrage.

La géométrie nominale de l'alésage borgne héritée (Ø4,2mm, profondeur9,5mm, axeX=18/Z=44,5mm) donne, dans la section2D du profil RHS à rayon4,5mm, une distance d'environ2,00mm entre le bord du trou et la cavité intérieure du U. La distance entre le bas du cercle pilote et le pied vaut14,4/12,4/10,4mm pour Z=28/30/32mm ; la distance minimale au bord X, après prise en compte du rayon du trou, vaut4,9mm dans le modèle.

Ce ligament de2,00mm n'est pas un ligament de filetage qualifié. Le calcul suppose un profil interne nominal, ignore les tolérances, l'usure d'outil, la sortie de taraud, le revêtement et la fabrication réelle. La pièce physique et son rayon de coin doivent être mesurés avant de conclure.

## 6. Correction du volume des run-outs CAO

La revue du constructeur de cordons a révélé une erreur dans l'ancienne intégration idéale : le volume avait été calculé avec `aire × (L − runout)`, alors que le profil triangulaire est effilé aux deux extrémités et que les deux sommets mobiles du triangle sont mis à l'échelle linéairement. L'aire varie donc comme `scale²`.

Pour un run-out `r=3mm` et une échelle terminale `s0=0,02`, la longueur de section pondérée est :

`L_eff = L − 2r + 2r(1 + s0 + s0²)/3`

| Longueur par côté | Ancien volume idéal total deux côtés | Volume corrigé total deux côtés | Volume du maillage Blender par côté |
|---:|---:|---:|---:|
| 12mm | 81,00mm³ | 72,3672mm³ | 36,1836mm³ |
| 16mm | 117,00mm³ | 108,3672mm³ | 54,1836mm³ |
| 22mm | 171,00mm³ | 162,3672mm³ | 81,1836mm³ |

L'ancienne formule surestimait le volume de5,32 à11,93% selon la longueur. Les neuf rapports ont été régénérés ; l'écart absolu entre le volume analytique corrigé et le solide Blender est inférieur à0,00015mm³ par côté.

Cette correction modifie le volume géométrique reporté, pas la géométrie visuelle ni les dimensions des sections pleines. Elle ne transforme pas le solide proxy en définition de dépôt qualifiée.

## 7. Décision d'ingénierie

Le cordon longitudinal au pied seul n'est pas retenu comme architecture de transfert d'effort. Son indicateur de groupe est trop sensible sous l'hypothèse de transfert intégral par la soudure, par rapport à l'ancien groupe en C. Nous n'avons pas de preuve quantifiée que le contact selle/RHS reprenne une part suffisante de la charge pour réduire cet indicateur.

La suite doit comparer une géométrie qui réintroduit des retours courts ou des oreilles externes, ou bien définir un chemin d'appui/contact intentionnel et mesurable. La prochaine variante ne doit être calculée qu'après définition du jeu, des surfaces portantes et de la façon dont la charge se partage entre contact et soudure.

**Aucune FEM du cordon au pied n'a été lancée.** Le modèle local précédent concerne l'ancien groupe C, pas la géométrie au pied, et ne peut pas être réutilisé comme preuve.

## 8. Fichiers et reproduction

- Calcul de groupe de lignes, M5 et correction de volume : `simulation/experiments/mechanical-design/front_arm_v8_toe_weld_transfer_screen_v1.py`
- Rapport JSON : `simulation/results/front_arm_v8_toe_weld_transfer_screen_v1.json`
- Tableau CSV : `simulation/results/front_arm_v8_toe_weld_transfer_screen_v1.csv`
- Géométrie de neuf variantes : `simulation/experiments/mechanical-design/build_front_arm_v8_toe_weld_detail_sweep_v1.py`
- Validation Blender indépendante : `simulation/experiments/mechanical-design/validate_front_arm_v8_toe_weld_detail_sweep_v1.py`
- Tests : `tests/test_front_arm_v8_toe_weld_transfer_screen.py` et `tests/test_front_arm_v8_toe_weld_detail_sweep.py`
- Étude CAO de détail : `docs/mechanical/front-arm-v8-toe-weld-detail-sweep-v1.md`

Reproduction :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_toe_weld_transfer_screen_v1.py
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_toe_weld_detail_sweep_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v8_toe_weld_detail_sweep_v1.py
pytest -q tests/test_front_arm_v8_toe_weld_transfer_screen.py tests/test_front_arm_v8_toe_weld_detail_sweep.py
```

## 9. Limites et autorisations

L'effort réel de l'actionneur (nominal, blocage, butée, impact) reste inconnu. La matière certifiée du RHS, le rayon de coin réel, les jeux, les contacts, la soudure, le métal d'apport, le WPS/PQR, les tolérances et la référence fournisseur exacte de la vis M5 ne sont pas établis. Aucun code de soudage, admissible de métal d'apport, contrainte locale de paroi, fatigue, distorsion, essai de preuve ou validation par second solveur n'a été réalisé.

**État :** aucun cordon sélectionné, aucun couple M5 spécifié, aucun ajustement accepté, aucune validation structurale, aucune autorisation FEM, aucune libération fabrication, aucun déplacement télescopique sous charge véhicule ni levage autorisés.
