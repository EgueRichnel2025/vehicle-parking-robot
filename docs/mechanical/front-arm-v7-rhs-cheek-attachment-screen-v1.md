# V7 — dépistage de l'attache des joues au RHS

**Date :** 14 décembre 2026  
**Statut :** revue géométrique et indicateurs analytiques de premier ordre ; la soudure, la paroi locale du RHS et la liaison complète restent non qualifiées.

## 1. Objet

Cette note reprend uniquement l'interface entre les deux joues externes V7 de 22 × 24 × 12 mm et le RHS hôte de 76 × 88 × 4,5 mm. La scène V7 et son constructeur ne sont pas modifiés. L'objectif est de vérifier si le cordon périphérique de 22 × 24 mm supposé dans le précédent dépistage correspond réellement à la zone de contact plane disponible.

## 2. Constat géométrique

Le flanc plat du RHS s'étend en Z de −39,5 à +39,5 mm. La joue V7 s'étend de Z=32,5 à Z=56,5 mm. Le recouvrement avec le flanc plat est donc limité à **7,0 mm** en hauteur, pour 22 mm en longueur X :

| Paramètre | Valeur |
|---|---:|
| RHS hôte | 76 × 88 × 4,5 mm |
| Joue V7 | 22 × 24 × 12 mm |
| Recouvrement plat réellement géométrique | **22 × 7 mm** |
| Surface de recouvrement projetée | 154 mm² |
| Hauteur de joue au-dessus du flanc plat | 17 mm |
| Périmètre du patch rectangulaire 22 × 7 | 58 mm |
| Périmètre complet supposé précédemment 22 × 24 | 92 mm |

Le toit du RHS est volontairement omis dans la scène de coupe. Sa rive et le rayon du coin peuvent fournir une surface de liaison supplémentaire, mais ils ne sont ni modélisés ni détaillés. Il serait donc incorrect de traiter les 92 mm du périmètre de la joue comme une longueur de soudure entièrement disponible sur le flanc plat.

## 3. Charges et excentrements

Les charges restent les sensibilités historiques du dossier, non des mesures de l'actionneur :

- 1 228,8 N : ancienne base V2/V6 avec μ=0,30 et facteur 2, non recalibrée pour la masse finale V7 ;
- 2 175,5 N : ancienne sensibilité I1 avec μ=0,30, pente 5°, effort latéral hypothétique de 500 N, déplacement en 2 s et facteur 2 ; ce n'est pas une poussée de blocage vérifiée.

L'effort axial est appliqué au niveau de la patte extérieure. Le bras de levier normal au flanc RHS vaut 12 + 9,5/2 = **16,75 mm**. Pour le patch plat 22 × 7 mm, son centre se trouve à Z=36,0 mm alors que l'axe de charge est à Z=44,5 mm : l'excentration dans le plan vaut **8,5 mm**.

## 4. Sensibilité du groupe de soudure

Pour rendre visible l'effet de la géométrie, un groupe de cordons rectangulaire théorique est placé autour du seul patch 22 × 7 mm. Une gorge efficace de 2,0 mm est conservée uniquement comme paramètre de sensibilité. Le calcul évalue séparément le cisaillement direct, la torsion dans le plan due à l'excentration Z et la contrainte normale due au bras de levier de 16,75 mm. Les composantes de cisaillement sont additionnées en borne conservative avant une interaction de type von Mises indicative.

| Scénario | Cisaillement indicatif | Normal indicatif | Interaction indicative |
|---|---:|---:|---:|
| 1,229 kN | 25,4 MPa | 32,6 MPa | 54,8 MPa |
| 2,176 kN | 45,0 MPa | 57,8 MPa | **97,0 MPa** |

Ces valeurs **ne sont pas un résultat de conformité**. Aucun admissible n'est attribué : le métal d'apport, la catégorie du joint, l'orientation réelle des cordons, les accès, la préparation, le code de calcul et la qualité d'exécution ne sont pas fixés. Le calcul ne prouve pas non plus que le périmètre du patch 22 × 7 mm soit entièrement soudable en présence du coin supérieur du RHS.

À titre de comparaison seulement, l'ancien groupe supposait un cordon disponible tout autour de 22 × 24 mm. Il donnait 29,0 MPa d'indicateur équivalent au cas haut ; ce résultat est optimiste par rapport au flanc plat réellement recouvert et ne doit pas être repris comme capacité de la liaison.

## 5. Paroi RHS : global versus local

Après diffusion idéale de l'effort dans tout le profil fermé, une seule paroi latérale plate de 4,5 × 79 mm qui reprendrait les 2,176 kN donnerait environ **6,12 MPa** de contrainte longitudinale moyenne. Le couple excentré de 36,44 N·m, réparti idéalement dans la cellule fermée du RHS par la formule de Bredt, donne environ **0,68 MPa** de cisaillement global dans une paroi de 4,5 mm.

Ces deux faibles valeurs moyennes décrivent uniquement le profil **après diffusion de la charge**. Elles ne résolvent pas l'introduction locale de la charge dans une zone soudée de 22 × 7 mm. Il manque encore l'analyse du voilement local, de la flexion hors plan de la tôle, du cisaillement différé, des concentrations au pied de cordon, de l'effet du coin, de la couture longitudinale du RHS et de la fatigue.

## 6. Décision

**La liaison joues–RHS de la V7 ne passe pas une validation de conception à ce stade.** Le problème n'est pas démontré comme un dépassement de contrainte ; le problème est que la surface d'attache disponible et le chemin d'effort local ne sont pas suffisamment définis pour attribuer une capacité à la soudure ou à la paroi de 4,5 mm.

La suite recommandée est une étude CAO indépendante d'un **sabot/selle de répartition enveloppant le coin supérieur du RHS**, avec une branche verticale engageant davantage le flanc et un retour supérieur s'appuyant sur le toit. Il faudra ensuite vérifier les encombrements, la maintenance, les cordons réellement accessibles, les rayons du profil et les contraintes locales par modèle de coque/FEA. Une autre option serait de déplacer la fixation plus bas, mais elle ne conserverait pas automatiquement la position de la patte V7.

Pour le soudage, AWS D1.1/D1.1M:2025 couvre la conception des assemblages soudés ainsi que les exigences de qualification, fabrication et inspection lorsqu'il est retenu par la spécification du projet. La norme applicable doit toutefois être choisie pour le projet et le contexte de fabrication ; cette note ne revendique aucune conformité AWS ou EN. citeturn626015search0turn626015search39

## 7. Limites et sécurité

- La poussée maximale, la poussée de blocage et la limite de courant de l'actionneur restent inconnues.
- Nuance et certificat du RHS, épaisseur réelle, rayon des coins, position de la couture et état de surface à mesurer.
- Gorge 2 mm purement hypothétique ; pas de choix de procédé, métal d'apport, WPS/PQR, soudeur qualifié, contrôle visuel/NDT ni critère d'acceptation.
- Aucun calcul de coque local, FEA, fatigue, vibration, essai de preuve ou prototype réalisé.
- Aucun mouvement télescopique sous charge véhicule ; aucun levage de véhicule autorisé.

## 8. Livrables

- Script : `simulation/experiments/mechanical-design/front_arm_v7_rhs_cheek_attachment_screen_v1.py`
- Rapport JSON : `simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.json`
- Tableau CSV : `simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.csv`
- Test : `tests/test_front_arm_v7_rhs_cheek_attachment_screen.py`
