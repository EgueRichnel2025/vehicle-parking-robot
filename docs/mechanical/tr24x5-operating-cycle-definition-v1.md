<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — définition préliminaire du cycle de fonctionnement v1

**Statut : PROFIL CINÉMATIQUE DE RÉFÉRENCE UNIQUEMENT — CYCLE D'EXPLOITATION NON APPROUVÉ.**

## 1. Objectif

Préparer un jeu de données temporelles reproductible pour discuter avec Neugart de l'import de cycles dans NCP 5.0. Cette version ne contient que des consignes cinématiques analytiques. Elle ne contient ni couple moteur dans le temps, ni courant, ni température mesurée. Ce n'est donc pas un fichier de charge NCP prêt à dimensionner et ce n'est pas un cycle enregistré sur le mécanisme.

NCP 5.0 permet d'importer des cycles pratiques issus de données enregistrées. Le format exact d'import, les colonnes, unités, conventions de signe, fréquence d'échantillonnage et limites d'interpolation doivent encore être confirmés avec Neugart.

## 2. Base mécanique historique

| Paramètre | Valeur | Nature de la preuve |
|---|---:|---|
| Architecture analysée | 1 cassette, 2 vis TR24×5 | Modèle de simulation |
| Course horizontale de cale | 284,615 mm | Géométrie du modèle |
| Élévation verticale | 40 mm | Géométrie du modèle |
| Angle de rampe | 8° | Hypothèse géométrique |
| Pas nominal de vis | 5 mm/tr | Désignation nominale, vis réelle non vérifiée |
| Révolutions par course | 56,923 tours | Valeur dérivée |
| Montée historique | 8 s | Hypothèse de trajectoire |
| Descente historique | 8 s | Hypothèse symétrique |
| Temps sans mouvement | 7 s | Scénario historique, état non défini |
| Durée de référence | 23 s | Somme des trois segments |

La vitesse moyenne pendant une course de 8 s est de 426,92 tr/min pour chaque vis. Elle résulte de la course et du pas nominal. Elle n'est pas une mesure.

Le profil historique est un smoothstep cubique : f(u)=3u²−2u³, avec u=t/T. Il donne une vitesse de pointe égale à 1,5 fois la vitesse moyenne et une accélération non nulle aux instants exacts de début et de fin. Lorsque le profil est raccordé à un palier stationnaire, l'accélération subit donc un saut. Ce profil reproduit l'hypothèse historique ; il ne doit pas être confondu avec une trajectoire de commande industrielle qualifiée.

## 3. Placement de la phase sans mouvement

Pour produire un enregistrement de référence déterministe de 23 s, les 7 s non mouvement sont placées au sommet de la course :

1. montée 0–8 s ;
2. phase sans mouvement 8–15 s ;
3. descente 15–23 s.

Ce placement est une convention de génération uniquement. Le besoin réel ne précise pas si les 7 secondes sont un maintien en haut, un maintien en bas, une attente, un verrouillage, ou un ensemble de ces états. Le frein moteur et le verrou mécanique indépendant ne sont donc jamais marqués comme engagés dans la trace : leurs états sont UNKNOWN/UNDEFINED.

## 4. Deux profils comparés

Le générateur produit deux variantes sur le même temps de course :

| Paramètre | Smoothstep cubique historique | Quintique, vitesse et accélération nulles aux extrémités |
|---|---:|---:|
| Fonction de position | 3u²−2u³ | 10u³−15u⁴+6u⁵ |
| Pic de vitesse / vitesse moyenne | 1,50 | 1,875 |
| Pic vis à 8 s | 640,38 tr/min | 800,48 tr/min |
| Pic moteur à 4:1 | 2 561,54 tr/min | 3 201,92 tr/min |
| Vitesse nominale moteur candidate | 3 000 tr/min | 3 000 tr/min |
| Limite mécanique maximale moteur candidate | 3 900 tr/min | 3 900 tr/min |
| Pic d'accélération vis | 33,53 rad/s² | 32,27 rad/s² |
| Accélération en début/fin de course | Non nulle | Nulle |

La loi quintique donne une transition d'accélération plus douce aux extrémités, mais augmente le pic de vitesse de 25 % pour la même durée. Avec le rapport candidat 4:1, son pic moteur serait d'environ 3 202 tr/min, soit au-dessus de la vitesse nominale de 3 000 tr/min et au-dessous de la limite mécanique de 3 900 tr/min. La limite mécanique maximale ne signifie pas que le couple nominal ou le couple de pointe reste disponible à cette vitesse. La courbe couple-vitesse et les limites du variateur sont nécessaires.

Pour rester à ou sous 3 000 tr/min avec le même profil quintique et un rapport de 4:1, la durée théorique minimale de chaque mouvement est d'environ **8,54 s**. Cette valeur est un résultat cinématique sans marge, pas une consigne de commande recommandée. Le temps final dépendra du cycle, des limites couple-vitesse, de la puissance, des accélérations, de la charge réelle et de la régénération.

## 5. Cadence de cycle : ne pas confondre durée et fréquence

Le balayage historique de 1, 2, 4, 6, 10, 20 et 40 cycles par heure est conservé comme sensibilité. Pour chaque cadence, la période moyenne vaut 3600/N. Les 16 secondes de mouvement (8 s montée + 8 s descente) restent inchangées ; les 7 secondes de non-mouvement de référence sont incluses dans la période et le reste est ajouté comme attente inter-cycle.

| Cycles/h | Période moyenne | Mouvement/cycle | Non-mouvement total/cycle | Attente supplémentaire après le cycle de 23 s |
|---:|---:|---:|---:|---:|
| 1 | 3 600 s | 16 s | 3 584 s | 3 577 s |
| 2 | 1 800 s | 16 s | 1 784 s | 1 777 s |
| 4 | 900 s | 16 s | 884 s | 877 s |
| 6 | 600 s | 16 s | 584 s | 577 s |
| 10 | 360 s | 16 s | 344 s | 337 s |
| 20 | 180 s | 16 s | 164 s | 157 s |
| 40 | 90 s | 16 s | 74 s | 67 s |

Les temps supplémentaires sont un budget d'ordonnancement, pas une phase mécanique connue. Le tableau évite de présenter le scénario 23 s comme un cycle complet sans pause alors qu'on explore aussi des cadences beaucoup plus basses.

## 6. Contenu du fichier temporel

Échantillonnage analytique : 0,01 s (100 Hz), avec points d'extrémité. Les deux variantes contiennent chacune 2 301 échantillons, soit 4 602 lignes de données.

Colonnes cinématiques calculées :

- temps et identifiant de profil ;
- segment, état de mouvement et sens ;
- position horizontale de la cale et élévation verticale dérivée ;
- angle de vis ;
- vitesses cibles gauche/droite, sortie réducteur et moteur ;
- accélérations angulaires cibles ;
- jerk angulaire cible.

Les vitesses gauche et droite sont identiques dans le CSV parce qu'il s'agit de la consigne cinématique de référence de deux vis synchronisées. Ce n'est pas une synchronisation physique démontrée : le modèle historique ne représente pas un arbre ou une courroie commune avec torsion, jeux, pertes et désalignement.

Les colonnes ci-dessous sont laissées vides délibérément :

- couple moteur, couple sortie réducteur et couple de chaque vis ;
- courant moteur, tension bus ;
- températures moteur et réducteur.

Elles ne sont pas déduites de couples moyens ou de pointe non concomitants. Les champs frein et verrou portent UNKNOWN/UNDEFINED, pas un état de sécurité supposé.

## 7. Pourquoi ce n'est pas encore un cycle NCP

Il manque au minimum :

1. couple moteur en fonction du temps pendant montée et descente ;
2. couples gauche/droite synchronisés et partage de charge ;
3. inerties réelles moteur, réducteur, poulies, arbre et accouplements ;
4. rendement et pertes mesurés ou courbes fournisseur de chaque étage ;
5. temps et couple de freinage normal, arrêt et inversion ;
6. énergie régénérée et stratégie bus/résistance ;
7. état de maintien, verrou, frein et moteur pendant chaque phase de non-mouvement ;
8. cadence de pointe et moyenne, cycles/jour, durée de vie cible et température ambiante ;
9. données de courant et de température sur un cycle réel ;
10. format officiel attendu par NCP 5.0 et convention de signe.

Le registre d'entrée NCP doit être complété par une acquisition horodatée du mécanisme et des composants exacts, après définition d'une procédure d'essai sûre. Les colonnes couple/courant/thermiques ne doivent pas être remplies par interpolation libre des maxima existants.

## 8. Demandes à Neugart / Applied Motion

Demander à Neugart :
- le schéma exact du fichier d'import NCP 5.0 et son exemple ;
- les canaux obligatoires (couple, vitesse, position, accélération, puissance) et unités ;
- le sens positif et le traitement des phases d'arrêt/maintien ;
- le pas temporel minimal/maximal, les règles d'interpolation et la gestion des cycles répétitifs ;
- les données moteur minimales à fournir pour une saisie manuelle et une application NCP.

Demander à Applied Motion :
- la courbe couple-vitesse exacte du SM0803 sous bus/variateur spécifiés ;
- les limites de couple, courant et durée de pointe selon la vitesse ;
- les limites du variateur à 20 A continus et 60 A de pointe ;
- la stratégie de freinage régénératif, le besoin de résistance, et la séquence frein/variateur.

## 9. Sources et fichiers

Sources constructeur :
- Neugart, NCP 5.0 et import de cycles pratiques enregistrés (17 novembre 2025) : https://www.neugart.com/en/knowledge-news/news/detail/new-version-ncp-50
- Neugart, Tec Data Finder et géométrie saisie manuellement du moteur : https://www.neugart.com/en/gearboxes/tec-data-finder
- Applied Motion, dessin SM0803GSL-KCY-BNV Rev A1 : https://applied-motion.s3.amazonaws.com/documents/2D-Drawing/SM0803GSL-KCY-BNV_RevA1.pdf

Fichiers :
- Définition : `simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json`
- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_operating_cycle_v1.py`
- Trace cinématique : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_kinematic_trace_v1.csv`
- Sensibilités de cadence : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_frequency_scenarios_v1.csv`
- Registre de segments : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_segment_register_v1.csv`
- Résumé : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_v1.json`
- Audit : `simulation/experiments/mechanical-design/audit_tr24x5_operating_cycle_v1.py`
- Résultat d’audit : `simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_audit_v1.json`
- Protocole d’acquisition synchronisée : `docs/mechanical/tr24x5-synchronized-acquisition-protocol-v1.md`
- Modèle CSV d’acquisition complète V2 : `simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv`
- Tests : `tests/test_tr24x5_operating_cycle_v1.py`

**Conclusion :** un profil temporel cinématique reproductible est prêt pour revue et discussion d'import. Il n'est ni mesuré, ni approuvé, ni chargé en couple. Il ne permet donc pas encore de finaliser le dimensionnement NCP, thermique ou de freinage. Aucun composant, essai, fabrication ou chargement n'est libéré.
