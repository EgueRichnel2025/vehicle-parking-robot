# Compact V2 Mecanum — écran de retenue axiale du pin et de poussée du galet V1

**Date :** 30 décembre 2026  
**Statut :** `AXIAL_RETENTION_AND_THRUST_PATH_UNCLOSED_GEOMETRY_SCREEN_ONLY`  
**Périmètre :** architecture d'étude à axe fixe, deux bagues lisses C93200 dans les extrémités du galet.  
**Décision :** les interfaces de retenue du pin et de reprise de poussée doivent être traitées séparément. Le pin actuel ne dépasse pas les faces extérieures des supports ; la bague catalogue étudiée est sans collerette ; le jeu axial nominal existant ne laisse que 0,25 mm à chaque extrémité. Aucun dispositif n'est sélectionné.

## 1. Pourquoi un écran distinct

Le capuchon M6 étudié dans `compact-v2-mecanum-keyed-hub-axial-retention-variant-v2.md` retient le moyeu sur l'arbre moteur. Il ne retient pas les 72 pins de galets. De même, une bague radiale ne constitue pas à elle seule une butée axiale.

Pour le scénario à pin fixe, trois interfaces doivent être fermées :

1. pin fixe → support/carrier : empêcher le pin de migrer axialement ;
2. bague → galet : empêcher la bague lisse de sortir de son siège dans les deux sens ;
3. galet/bague tournants → support fixe : transmettre la poussée axiale à un arrêt stationnaire tout en conservant le degré de liberté de rotation.

Le candidat C93200 Bunting CBM008012008 est une bague non épaulée. Le fichier CAO booléen PR #32 ajoute deux poches d'étude, mais ne définit ni l'ajustement, ni la retenue de la bague, ni la poussée.

## 2. Géométrie de référence réconciliée

L'audit exploite les rapports de cinématique des supports, de catalogue C93200 et le prototype de poches booléennes. Les empreintes SHA-256 des sources sont conservées dans le JSON.

| Paramètre | Valeur d'étude |
|---|---:|
| Galets / pins | 72 / 72 |
| Bagues internes | 144 |
| Diamètre du pin | 7,888530 mm |
| Longueur actuelle du pin | 30,493245 mm |
| Portée entre centres des supports | 28,493245 mm |
| Largeur axiale de chaque enveloppe de support | 2,000 mm |
| Écart entre faces extérieures des supports | 30,493245 mm |
| Dépassement du pin au-delà de ces faces | **0,000 mm par côté** |
| Longueur axiale du galet | 25,993245 mm |
| Jeu galet–face intérieure du support | **0,250 mm par côté** |
| Bague Bunting CBM008012008 | ID 8 mm ; OD 12 mm ; longueur 8 mm nominale |
| Dimensions catalogue extrêmes de la bague | ID 7,975–8,025 mm ; OD 12,050–12,076 mm ; longueur max. 8,12 mm |
| Profondeur de chaque poche hypothétique | 8,12 mm |
| Pont central du galet restant | 9,753245 mm |

Le pin est nominalement exactement coplanaire avec les faces extérieures des enveloppes de support : il n'existe donc aucune longueur saillante pour loger un circlip ou un écrou tel quel. Les deux supports ne sont toutefois que des enveloppes de 2 mm, pas un carrier de précision validé.

La longueur maximale de bague égale la profondeur de poche hypothétique ; cette égalité représente une bague affleurante dans le modèle d'étude. Elle ne fixe pas une tolérance de montage. La bague catalogue est explicitement **sans collerette** et ne fournit donc aucune butée intégrée.

## 3. Retenue du pin dans son support

| Concept | Compatibilité avec l'enveloppe actuelle | Point bloquant principal |
|---|---|---|
| Plaque/capuchon de retenue fixé au carrier, couvrant l'extrémité affleurante | Le seul concept qui ne demande pas a priori de dépassement du pin | Carrier connecté absent ; plaque, fixation, contact, accès outil et dégagement des neuf axes non dessinés |
| Circlip / anneau d'arrêt sur gorge | Non compatible tel quel | Zéro dépassement ; gorge et longueur de montage à ajouter ; concentration de contrainte et fatigue à vérifier |
| Extrémité filetée avec écrou ou capuchon vissé | Nécessite une refonte axiale | Longueur supplémentaire, filetage, engagement, anti-desserrage et accès outil non définis |
| Vis radiale / serrage par friction | Non retenu comme seule sécurité positive | Dépend de la précharge et du frottement ; ne crée pas un arrêt géométrique si le serrage se perd |
| Goupille transversale | À différer | Perçage transversal dans un pin déjà sollicité en flexion ; réduction de section et concentration de contrainte |

La plaque de retenue est seulement une piste de packaging à examiner : elle doit s'ancrer dans un carrier réel et capter positivement le pin sans gêner galets, bagues, standoffs ni maintenance. Aucune plaque ou attache n'est modélisée dans cette étude.

## 4. Reprise de poussée axiale du galet

Le jeu nominal entre l'extrémité du galet et la face intérieure du support est de 0,25 mm par côté. Un premier balayage purement dimensionnel teste deux rondelles identiques :

| Épaisseur de chaque rondelle | Jeu résiduel par côté | Jeu axial total nominal | Résultat géométrique simplifié |
|---:|---:|---:|---|
| 0,10 mm | 0,15 mm | 0,30 mm | jeu positif |
| 0,15 mm | 0,10 mm | 0,20 mm | jeu positif |
| 0,20 mm | 0,05 mm | 0,10 mm | jeu positif, très faible |
| 0,25 mm | 0,00 mm | 0,00 mm | aucun budget de tolérance |
| 0,30 mm | −0,05 mm | −0,10 mm | interférence nominale ; repositionnement requis |
| 0,40 mm | −0,15 mm | −0,30 mm | interférence nominale ; repositionnement requis |

À titre de comparaison de surface seulement, l'anneau de face minimal de la bague catalogue (OD min. 12,05 mm, ID max. 8,025 mm) représente environ **63,46 mm²**. Une enveloppe de rondelle hypothétique ID 8,10 / OD 12,05 mm représente **62,51 mm²**. Cette rondelle n'est pas une référence commerciale ni une pièce dessinée.

Pour cette aire projetée, une force axiale hypothétique de 50 / 100 / 250 / 500 / 1 000 N donne une pression moyenne de 0,80 / 1,60 / 4,00 / 8,00 / 16,00 MPa si une seule face reprend toute la force. Ce sont des sensibilités arithmétiques ; aucune charge axiale mesurée, limite admissible, vitesse relative ou durée de service n'est disponible.

### Condition cinématique indispensable

La rondelle doit avoir un propriétaire de rotation défini. Une architecture possible met la face de la bague/galet en rotation contre une rondelle immobilisée dans le carrier. Une rondelle simplement libre dans l'entrefer ne ferme pas le chemin de poussée. Il faut également retenir la bague dans le galet dans les deux directions, sinon la poussée peut l'extraire de sa poche.

Une bague C93200 à collerette pourrait intégrer la face tournante de butée, mais ce serait une pièce différente du CBM008012008 catalogue. Le diamètre et l'épaisseur de la collerette, la géométrie de l'extrémité du galet et le dégagement de 0,25 mm devraient être reconçus.

## 5. Conclusion de l'écran

- Le circlip et l'écrou ne peuvent pas être posés sur le pin actuel sans augmenter ou reconfigurer sa longueur.
- Un keeper-cap qui couvre le bout affleurant du pin est le premier concept à tester contre une future géométrie de carrier ; sa faisabilité n'est pas démontrée.
- Un couple de rondelles de 0,20 mm laisse seulement 0,10 mm de jeu axial total nominal, avant tolérances, faux-rond, déformation et dilatation.
- Une rondelle de 0,25 mm consomme exactement tout le jeu nominal : ce n'est pas une marge acceptable de conception.
- La bague catalogue non épaulée ne fournit ni collerette ni arrêt axial intégré.
- La retenue du pin, la retenue de la bague et la poussée du galet ne doivent pas être confondues.

**ROB-02 et MOB-01 restent `BLOCKED`.** Il n'y a ni choix de bague, ni conception de carrier, ni choix de rondelle/colerette, ni charge axiale mesurée, ni qualification structurale ou autorisation de fonctionnement chargé.

## 6. Prochaine porte

Définir d'abord un carrier connecté pour les deux supports de chaque pin. Construire ensuite, dans une scène indépendante, une comparaison géométrique entre (a) un capuchon de retenue capturant les extrémités affleurantes et (b) un chemin de poussée avec rondelles immobilisées ou bague à collerette. Vérifier le dégagement et l'accès de service sur les 72 galets avant tout choix de matériel.

## 7. Reproduction et artefacts

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.py
python3 -m pytest -q tests/test_mecanum_pin_axial_retention_thrust_screen_v1.py
```

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json`
- Tests : `tests/test_mecanum_pin_axial_retention_thrust_screen_v1.py`
