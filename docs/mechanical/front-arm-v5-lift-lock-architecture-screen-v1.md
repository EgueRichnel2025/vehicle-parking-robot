# Bras avant V5 — dépistage fonctionnel des verrous du chariot vertical V1

## Objet et distinction essentielle

Cette étude concerne exclusivement le chariot de levage vertical ajouté au bras avant V5. Elle ne reprend pas le capot V7, qui retient axialement un étage télescopique dans une autre interface.

Deux fonctions doivent être traitées séparément :

1. **Verrou positif de service** : reprend la charge statique lorsque le chariot a atteint sa position de service. Le chemin d'effort doit aller du chariot vers le bâti fixe, sans passer par la vis de levage.
2. **Protection anti-chute pendant la course** : limite une descente incontrôlée pendant la montée ou la descente, y compris en cas de défaillance de la transmission. Un verrou placé uniquement à la position haute ne remplit pas cette fonction.

Le frein normalement appliqué du motoréducteur reste une retenue secondaire. Il ne constitue ni un verrou positif indépendant ni une preuve d'immobilisation du chariot.

## État géométrique V5 repris

Les valeurs suivantes proviennent de la scène CAO existante et restent nominales : course verticale **36 mm**, deux tiges Ø8 mm avec entraxe **30 mm**, vis centrale Ø6 mm représentée sans filet. Le rapport de chemin de charge rejette explicitement cette paire de tiges à 30 mm comme reprise du moment de service. Le longeron, le bâti de guidage et leurs attaches ne sont pas caractérisés physiquement.

Le rapport de charge conserve un moment de sensibilité de 3,680 kN·m et une masse véhicule hypothétique de 1 600 kg. Ces valeurs ne sont pas vérifiées et ne sont utilisées ici pour dimensionner aucun verrou, axe, dent, support ou frein.

## Famille de concepts étudiée

| Concept | Fonction possible | Avantage recherché | Points à vérifier avant sélection |
|---|---|---|---|
| Deux broches transversales captives | Verrou statique à une hauteur définie | Engagement géométrique lisible ; effort transmis par appui des broches dans des supports fixes | Cisaillement et flexion des broches, pression dans les alésages, arrachement, fatigue, retenue, engagement partiel et répartition asymétrique |
| Deux chiens d'appui escamotables | Verrou statique sur épaulements positifs | Transfert direct par surfaces d'appui en compression | Pression de contact, écrasement local, flexion du pied, maintien en engagement et déverrouillage sous charge résiduelle |
| Crémaillère et cliquets appariés | Captures positives à plusieurs hauteurs | Possibilité d'un engagement discret sur une partie importante de la course | Racine des dents, impact dynamique, distance de chute, usure, pollution, rebond et synchronisation des deux côtés |
| Frein de rail à ressort | Retenue continue potentielle pendant la course | Application sans alimentation et arrêt à différentes positions | Rating exact du fournisseur, distance d'arrêt, énergie dynamique, état du rail, huile/poussière/eau et usure ; le principe reste dépendant du frottement |
| Vis autobloquante ou frein moteur seul | Maintien par la transmission | Fonction secondaire possible | Défaillance de vis, écrou, palier, accouplement, frein, lubrification ou vibration ; **rejeté comme unique verrou de service** |

Aucun candidat n'est sélectionné. Les broches et chiens d'appui ne couvrent pas la protection anti-chute sur toute la course. La crémaillère/cliquet pourrait remplir une fonction de capture pendant la course, mais sa tenue dynamique et sa géométrie restent à étudier. Le frein de rail peut être une couche supplémentaire uniquement après sélection fournisseur et validation de son application.

## Exigences fonctionnelles proposées

- Le verrou de service doit offrir un engagement géométrique positif et être mécaniquement retenu contre un retrait involontaire.
- Les engagements doivent être distribués sur un bâti suffisamment large pour reprendre les efforts de moment ; ne pas conserver l'entraxe de 30 mm par défaut.
- Chaque côté doit avoir une confirmation indépendante d'engagement complet. Une commande électrique « verrouiller » ne prouve pas l'engagement réel.
- Le transfert de charge vers les verrous doit être contrôlé ; l'actionneur ne doit pas être déchargé avant que le chemin de verrouillage soit effectivement établi.
- Avant déverrouillage, l'actionneur doit reprendre la charge et la réaction dans les verrous doit être abaissée sous un seuil défini par les calculs et essais. L'ouverture sous charge résiduelle inconnue est interdite.
- La protection anti-chute doit rester disponible pendant la montée et la descente. Elle doit être indépendante de la vis et du frein de service moteur.
- Une perte d'alimentation ne doit pas commander la libération d'un verrou déjà engagé. Les mécanismes et leur logique doivent être évalués pour les états intermédiaires et les défauts d'un seul côté.
- L'état READY et l'autorisation de déplacement du véhicule ne peuvent être atteints qu'après confirmation des deux verrous, transfert de charge contrôlé et vérification des autres conditions système.

Ces exigences sont des critères de conception à formaliser avec l'analyse de risques du système ; elles ne constituent pas une revendication de conformité à une norme de sécurité.

## Séquence fonctionnelle de référence à valider

1. **RAISING** : les verrous de service restent libérés ; la protection anti-chute est active et l'actionneur contrôle le mouvement.
2. **SETTLE_AT_SERVICE_HEIGHT** : atteindre la hauteur cible, arrêter le mouvement et confirmer la stabilité de hauteur.
3. **ENGAGE_SERVICE_LOCKS** : commander les deux verrouillages et confirmer indépendamment leur engagement complet.
4. **TRANSFER_LOAD_TO_LOCKS** : transférer progressivement la charge sur les appuis positifs et confirmer l'établissement des chemins de charge.
5. **LOCKED_SERVICE** : maintenir les deux verrous engagés ; le frein moteur reste une couche secondaire.
6. **TRANSFER_LOAD_TO_DRIVE** : avant la descente, rétablir le support de l'actionneur et confirmer que la réaction dans les verrous est suffisamment faible.
7. **RELEASE_SERVICE_LOCKS** : libérer les deux côtés et confirmer leur retrait complet, tout en conservant la protection anti-chute.
8. **LOWERING** : contrôler la descente avec surveillance de la position et de la charge ; la protection anti-chute reste disponible.
9. **FAULT** : arrêter le mouvement, appliquer le frein secondaire, conserver les verrous déjà engagés et inhiber la translation du véhicule. Aucun déverrouillage automatique ne doit être ordonné lorsque le chemin de charge est incertain.

La valeur seuil de décharge des verrous, les tolérances de synchronisation, les délais, les signaux des capteurs et la réaction à chaque défaut restent à définir. La séquence ne doit pas être raccordée à du matériel réel sur la base de ce seul document.

## Portes encore bloquées

Le générateur de rapport inspecte les rapports V5 existants et laisse huit portes fermées :

- cas de charge verticaux, latéraux, de moment, transitoires et asymétriques vérifiés ;
- bâti et guidages largement espacés, avec ratings fournisseur ;
- chemin d'effort du bâti vers le châssis ;
- matériel et capacité des verrous de service ;
- protection anti-chute sur toute la course, sélectionnée et dimensionnée ;
- mesure indépendante des états engagés/libérés ;
- méthode de transfert de charge et seuil de libération ;
- analyse des défauts uniques et des répartitions asymétriques.

Résultat actuel : **0/8 porte ouverte**. Le script n'accorde jamais d'autorisation FEA, fabrication, mouvement chargé ou levage.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/screen_front_arm_v5_lift_lock_architecture_v1.py
python3 -m pytest -q tests/test_front_arm_v5_lift_lock_architecture_v1.py
```

Le rapport généré est `cad/reports/robot/front_arm_v5_lift_lock_architecture_screen_v1.json`. Il est calculé à partir des rapports existants du chariot vertical et du chemin de charge. Les entrées sources ne sont pas modifiées.

## Fichiers associés

- Script : `simulation/experiments/mechanical-design/screen_front_arm_v5_lift_lock_architecture_v1.py`
- Rapport : `cad/reports/robot/front_arm_v5_lift_lock_architecture_screen_v1.json`
- Tests : `tests/test_front_arm_v5_lift_lock_architecture_v1.py`
- Chariot V5 : `docs/mechanical/front-arm-v5-vertical-lift-carriage-v1.md`
- Chemin de charge : `docs/mechanical/front-arm-v5-load-path-and-actuation-gate-v1.md`

## Limites et interdictions de conclusion

Aucune pièce de verrouillage n'est dimensionnée ou modélisée. Il n'y a ni sélection de matière, de fournisseur, de ressort ou de capteur, ni calcul de capacité, de pression de contact, de fatigue, d'impact ou de distance d'arrêt. Aucune analyse de risque complète, FEA, validation indépendante, maquette ou essai physique n'a été réalisé. **Ce travail n'autorise ni fabrication, ni mouvement chargé, ni levage d'un véhicule.**
