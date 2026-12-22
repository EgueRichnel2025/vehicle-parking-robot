<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — relevé métrologique du joint RHS / selle / cordons

**Date :** 15 décembre 2026  
**Statut :** protocole et contrat de données préparés ; aucune mesure réelle n'a été fournie ou saisie.  
**But :** remplacer les coins carrés et terminaisons idéalisées du modèle V8 par une géométrie locale fondée sur des relevés traçables avant de reprendre l'étude de convergence du joint.

## 1. Pourquoi ce relevé est nécessaire

Le raffinement local de 1,00 / 0,75 / 0,50 mm a stabilisé les déplacements globaux, mais pas les maxima de contrainte de la selle et des solides de cordon. Le pic augmente encore près de la terminaison haute du retour avant et de l'angle supérieur du RHS idéal à coins carrés. Le maillage cut-cell ne représente pas non plus une surface de cordon conforme.

Le prochain modèle doit donc recevoir les caractéristiques mesurées du tube RHS, de la poche usinée, de leur assemblage à blanc et d'un profil de cordon représentatif. Les cotes nominales du modèle conceptuel (RHS 76 × 88 × 4,5 mm, poche 76 × 26 mm, patte de cordon 3 mm) **ne doivent pas être copiées comme mesures**. Elles restent des hypothèses historiques du modèle, pas des données fournisseur ou des tolérances réelles.

## 2. Référentiel de mesure

Conserver le repère local du modèle d'étude pour faciliter la comparaison :

- **X** : axe longitudinal du RHS ;
- **Y** : axe transversal gauche/droite ;
- **Z** : axe vertical.

Pour le relevé seulement, marquer une face plane extérieure comme référence A, une face extérieure adjacente comme B et une face de coupe comme C. Photographier et identifier explicitement les faces retenues. Ces repères sont des références d'inspection proposées ; ils ne deviennent pas des datums de fabrication sans validation du concepteur et du plan.

Pour les mesures le long de X, relever au minimum trois stations distinctes : proche de l'extrémité avant, au milieu de la longueur utile et proche de l'extrémité arrière. Éviter les bavures, zones écrasées, coupes et défauts isolés ; les signaler séparément plutôt que de les masquer par une moyenne.

## 3. Mesures attendues

| Groupe | Caractéristiques consignées | Méthode indicative / remarque |
|---|---|---|
| RHS | largeur et hauteur extérieures | Pied à coulisse ou MMT, trois stations X ; relever l'ovalisation et les écarts locaux. |
| RHS | épaisseurs gauche, droite, supérieure et inférieure | Micromètre sur coupe représentative ou mesure ultrasonore adaptée et étalonnée ; noter préparation, couplant et incertitude. Ne pas déduire l'épaisseur d'une fiche non liée à la pièce mesurée. |
| RHS | quatre rayons extérieurs de coin | Jauges de rayon, profilomètre ou MMT ; chaque coin à trois stations si accessible. Photographier le profil et son orientation. |
| RHS | position du cordon longitudinal de fabrication | Distance signée depuis la référence A, côté concerné, type de couture et état de surface ; relever au même jeu de stations X. |
| Selle | ouverture de poche et profondeur utile | Mesure à l'entrée, au milieu et au fond/proche de l'extrémité selon accessibilité ; distinguer dimension locale et dimension maximale. |
| Selle | rayons intérieurs gauche et droit | Jauge de rayon, MMT ou profil mesuré ; noter toute variation sur la longueur. |
| Assemblage à blanc | jeu gauche, droit, couronne, bout avant et bout arrière | Assembler sans forcer, sans soudure et sans charge. Utiliser des cales/jauges adaptées ; documenter les zones de contact et la méthode. Un jeu non résolu par l'instrument ne doit pas être inventé comme zéro : le marquer non mesuré et expliquer la limite. |
| Cordon représentatif | pattes horizontale/verticale, rayon de pied, rayon de racine, convexité/signature du profil, longueur de run-out et rayon de terminaison | Mesurer sur éprouvette représentative ou macrographie d'un coupon préparé avec le procédé réellement envisagé, après définition par une personne compétente. Ne pas sectionner une pièce critique sans autorisation. |

Le contrat JSON demande **au moins trois observations à des stations identifiées par caractéristique**, ainsi que la méthode, l'instrument, sa résolution et l'incertitude élargie. Pour un cordon, les trois observations doivent provenir d'une éprouvette représentative ou de sections autorisées, pas de trois points choisis arbitrairement sur une image.

## 4. Procédure de relevé

1. Identifier l'échantillon RHS, la selle et toute éprouvette soudée ; photographier chaque pièce, ses faces de référence et l'orientation de la couture.
2. Consigner la provenance, les identifications matière disponibles, l'état de surface, la température et les conditions de mesure. Si la matière ou sa traçabilité est inconnue, l'écrire explicitement.
3. Vérifier l'étalonnage et la plage de l'instrument. Renseigner résolution et incertitude élargie réellement applicables à la méthode et à la géométrie mesurée ; ne pas confondre résolution et incertitude.
4. Relever les trois stations longitudinales indépendamment. Ne pas moyenner avant d'avoir examiné la dispersion et les défauts locaux.
5. Faire l'assemblage à blanc sans contrainte forcée. Relever les jeux et zones de contact ; ne pas supposer une liaison par contact, frottement ou appui dans la FEA.
6. Pour le cordon, enregistrer le procédé/coupon utilisé et mesurer une coupe adaptée. Les dimensions de patte, rayons de pied/racine, face et terminaison sont des observations, non une recommandation de soudage.
7. Compléter `cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json`, puis exécuter le validateur en mode strict. Corriger toute donnée manquante ou incohérente en conservant la provenance des observations.

## 5. Outil et utilisation

Fichiers :

- Formulaire vide : `cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json` ;
- Validateur : `simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_v1.py` ;
- Rapport généré : `cad/reports/robot/front_arm_v8_joint_metrology_validation_v1.json` ;
- Tests : `tests/test_front_arm_v8_joint_metrology.py`.

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_v1.py
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_v1.py --require-complete
```

Le premier appel valide la structure et signale les champs non mesurés. `--require-complete` renvoie le code 2 si l'un des 27 champs n'a pas au moins trois observations distinctes et ses métadonnées de mesure. Une erreur de structure ou de valeur renvoie le code 1.

Le rapport calcule min, max, moyenne, étendue et métadonnées d'incertitude pour les champs complets. Il ne calcule pas la tolérance d'assemblage, ne décide pas qu'un jeu est acceptable et n'autorise pas automatiquement un nouveau calcul FEM.

## 6. Porte d'entrée vers la prochaine étude

Après relevé, une revue d'ingénierie devra :

1. fixer les datums utiles et examiner la dispersion/incertitude des mesures ;
2. vérifier que les rayons RHS et selle correspondent bien à la même géométrie et au même état d'assemblage ;
3. reconstruire un secteur CAO local avec les rayons et transitions mesurés, y compris le cordon, le pied, la racine et les extrémités ;
4. choisir un maillage conforme adapté à ces surfaces, puis comparer contraintes nominales/structurales et maxima locaux ;
5. reprendre les contrôles de contact, de propriété matière, de chargement réel d'actionneur et de transfert M5 séparément ;
6. confronter le modèle à un second solveur ou à un essai instrumenté avant toute conclusion de dimensionnement.

**Décision actuelle :** entrée métrologique préparée, mesures réelles absentes. Le statut `measurements_complete_pending_engineering_review` ne vaut ni conformité dimensionnelle, ni acceptation d'ajustement, ni autorisation de FEA, de soudage, de fabrication, de mouvement télescopique sous charge véhicule ou de levage.
