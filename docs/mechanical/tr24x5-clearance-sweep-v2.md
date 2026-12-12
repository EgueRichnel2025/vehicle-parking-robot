<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Balayage géométrique de course — module TR24×5 / V2

Date : 10 décembre 2026
Moteur : MuJoCo 4.1.0
Modèle source : `simulation/models/tr24x5_wedge_lift_mujoco_v3.xml`

## Objectif

Vérifier les interfaces géométriques du module de levage entre la position basse et la levée nominale de 40 mm, en séparant les interfaces fonctionnelles des pénétrations non prévues.

## Protocole

- 41 configurations statiques de 0 à 40 mm, par pas de 1 mm.
- Chariot et pneu rigide déplacés ensemble de 0 à 40 mm.
- Deux cales inclinées à 8° déplacées selon la même consigne ; les deux vis TR24×5 reçoivent la rotation théorique correspondante.
- Broche de verrouillage laissée rétractée pendant ce balayage.
- Distances géométriques évaluées avec `mj_geomDistance` pour les interfaces fonctionnelles. Les contacts discrets MuJoCo sont conservés comme information complémentaire ; une tangence cylindre/cylindre peut ne pas créer une paire de contact discrète.
- Toute paire de géométries collisionnables hors liste blanche est considérée problématique si sa pénétration dépasse 0,01 mm.
- Tolérance retenue pour les interfaces fonctionnelles : ±0,10 mm.

## Résultats

| Mesure | Résultat | Critère | État |
|---|---:|---:|---|
| Configurations échantillonnées | 41 | 41 | PASS |
| Levée verticale | 0–40 mm | 40 mm nominal | PASS |
| Course horizontale complète des cales | 284,615 mm | 40 / tan(8°) | PASS |
| Écart absolu maximal pneu–rouleaux (6 interfaces) | 0,0481 mm | ≤ 0,10 mm | PASS |
| Écart absolu maximal galet–cale (2 interfaces) | 0,00000275 mm | ≤ 0,10 mm | PASS |
| Écart maximal entre sections adjacentes de rouleaux | < 0,00000001 mm | ≤ 0,10 mm | PASS |
| Pénétrations imprévues > 0,01 mm | 0 | 0 | PASS |
| Clairance pneu–sol en haut de course | 40,0 mm | 40,0 mm géométriques | PASS |

Les huit assertions automatisées du résumé V2 passent. Le premier balayage V1 fondé uniquement sur le nombre de contacts discrets avait signalé à tort l'absence de contacts pneu–rouleaux : les distances directes révèlent des tangences/contacts géométriques, certains sans manifold MuJoCo discret. V2 corrige la méthode de mesure et conserve ce point dans les limites.

## Livrables

- Script de balayage : `simulation/experiments/mechanical-design/clearance_sweep_tr24x5_v2.py`
- Script de rendus : `simulation/experiments/visualization/render_clearance_sweep_tr24x5_v2.py`
- CSV des 41 configurations : `simulation/results/tr24x5_clearance_sweep_v2.csv`
- Résumé JSON : `simulation/results/tr24x5_clearance_sweep_summary_v2.json`
- Animation 9 positions : `assets/animations/tr24x5_clearance_sweep_v2.gif`
- Graphique des interfaces : `assets/renders/tr24x5_clearance_sweep_interfaces_v2.png`
- Graphique de cinématique : `assets/renders/tr24x5_clearance_sweep_kinematics_v2.png`
- Planche de synthèse : `assets/renders/tr24x5_clearance_sweep_board_v2.png`

## Périmètre et limites

Ce résultat est un balayage géométrique statique du modèle MuJoCo réduit. Les géométries testées sont le pneu rigide, les six rouleaux, les deux cales, les deux galets suiveurs et le sol. Les bras télescopiques, chapes, tiges et bagues de guidage, paliers, arbres, carters de renvoi, moteur, enveloppe détaillée du châssis et verrou mécanique réel ne sont pas inclus dans le maillage de collision de ce XML. Le train d'engrenages réel n'est pas simulé : les deux cales sont prescrites cinématiquement.

Le pas spatial de 1 mm peut manquer une interférence très étroite entre échantillons. Il n'y a pas d'intégration temporelle, de calcul de contraintes/déformations, de vibration, de fatigue, de pression de contact, ni de validation de fabrication. La clairance pneu–sol de 40 mm est obtenue en prescrivant la même levée au pneu rigide et au chariot ; elle ne constitue pas une prédiction dynamique de la suspension ou du véhicule complet.

Conclusion limitée : aucune pénétration inattendue supérieure à 0,01 mm n'est détectée parmi les géométries collisionnables de ce modèle réduit aux 41 positions échantillonnées, et les interfaces fonctionnelles modélisées restent dans la bande de tolérance retenue. Le module CAO complet n'est pas encore validé contre les collisions sur toute la course.

## Vérification dynamique complémentaire — MuJoCo V3

Après le balayage statique, le scénario temporel complet `simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py` a été relancé. Il dure 23 s simulées avec un pas de 1 ms et couvre : stabilisation, levage pendant 8 s, insertion de broche, maintien verrouillé sous perturbation inverse de 150 N par cale, libération de broche, descente contrôlée et retour au repos.

| Mesure dynamique | Résultat |
|---|---:|
| Assertions dynamiques | 10/10 PASS |
| Levée maximale du chariot | 39,879 mm |
| Cales en position verrouillée | 284,61 mm chacune |
| Dérive maximale pendant le maintien verrouillé | 0,0048 mm |
| Contacts pneu–rouleaux au maintien | 6 |
| Contacts pneu–sol au maintien | 0 |
| Interférences interdites comptées par les contrôles V3 | 0 |
| Erreur finale de retour de la hauteur de roue | −0,003 mm |
| Retour du chariot à moins de 2 mm | 0,008 mm |

Cette vérification dynamique porte sur le même modèle réduit et ses contacts explicitement définis. Les deux vis sont encore positionnées par deux actionneurs ayant une consigne identique (pas d'arbre commun modélisé) ; la broche déclenche des contraintes d'égalité idéales et ne possède pas de géométrie de cisaillement/contact réel. Les bras télescopiques, guides, paliers, engrenages internes, arbres et carters du modèle CAO complet ne sont pas couplés à cette simulation. Les résultats ne constituent donc pas une validation du robot complet ou un dimensionnement final des actionneurs.

Animation dynamique : `assets/animations/tr24x5_wedge_lift_physics_mujoco_v3.gif`. Rapport détaillé : `simulation/results/tr24x5_wedge_lift_physics_summary_v3.json`.
