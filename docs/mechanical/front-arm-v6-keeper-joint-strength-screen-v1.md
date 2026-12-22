# Dépistage de résistance V1 — capot flottant V6

**Date :** 14 décembre 2026
**Statut :** dépistage préliminaire non passé ; la V6 existante n'est pas un arrêt mécanique qualifié.

## 1. Objet

Cette étude vérifie si la géométrie V6 du capot flottant peut transmettre l'effort axial estimé sans dépasser des comparateurs simples de résistance. Elle examine la barre transversale, les vis M3, les entretoises, les joues, la lumière du capot et le groupe de soudures hypothétique.

Le but est de détecter les détails manifestement sous-dimensionnés avant toute nouvelle CAO. Les comparateurs de matériaux sont des proxies, pas des certificats matière ni une conception conforme à un code de calcul.

## 2. Charges utilisées — deux niveaux distincts

| Cas | Charge axiale | Origine | Limite |
|---|---:|---|---|
| Base V6 | 1 228,8 N | Dépistage V4/V2 à μ=0,30 avec facteur 2 | Réaction d'actionnement à vide ancienne, non recalibrée pour la masse V4/V6 |
| Sensibilité haute | 2 175,5 N | Étude antérieure I1 : μ=0,30, pente 5°, charge latérale de sensibilité 500 N, course 2 s, facteur 2 | Scénario de sensibilité, pas un choix d'actionneur ni une poussée de blocage vérifiée |

Ces deux valeurs ne représentent pas la poussée de blocage/stall maximale. La poussée réelle limitée par la commande, la butée et le matériel n'est pas connue. Le mouvement du télescope sous charge véhicule reste interdit.

## 3. Comparateurs

- Acier de structure proxy S355 : limite d'élasticité 355 MPa pour une épaisseur de produit ≤16 mm. Comparateur normal Fy/2 = **177,5 MPa** ; comparateur de cisaillement Fy/√3/2 = **102,5 MPa**.
- Vis classe 8.8 selon ISO 898-1:2013 : limite conventionnelle Rp0,2 utilisée ici 640 MPa ; contrainte d'épreuve 580 MPa. Aire résistante filetée M3×0,5 = 5,03 mm² ; charge d'épreuve M3 = **2 920 N**.
- Cisaillement de vis : comparateur simplifié 0,58×640/2 = **185,6 MPa**.

Ces comparateurs incorporent un facteur 2 simplifié uniquement pour le dépistage. Ils ne remplacent pas un calcul réglementaire de liaison boulonnée ou soudée.

## 4. Géométrie V6 soumise au dépistage

- Barre transversale du capot : section 1,50 mm (X) × 1,80 mm (Z).
- Portée libre estimée entre les bords intérieurs des deux bras de liaison : 52 mm. Les bras de liaison existants ont 18 mm de largeur Y, centrés à ±35 mm.
- Fixations : 2 vis M3×8 classe 8.8, partage idéal 50/50 ou cas défavorable 100 % sur une seule vis.
- Entretoises : Ø4,0 / Ø3,2 mm, longueur 3,2 mm ; rondelles Ø6,0 mm.
- Pattes de capot : épaisseur 3 mm ; lumière 4,7 × 4,2 mm ; patte 16 × 8 mm.
- Joues hôte : 14 × 12 × 4 mm ; excentration de la ligne d'effort par rapport au plan de soudure estimée à 5,6 mm.
- Groupe de soudure : périmètre théorique 14 × 12 mm ; gorge efficace de 0,70 mm reprise comme hypothèse de sensibilité V2, pas comme détail retenu.

## 5. Résultats principaux

### 5.1 Barre transversale — échec majeur

Modélisée comme une poutre simplement appuyée sur 52 mm, avec charge répartie sur la portée :

- Moment fléchissant : 7 987 N·mm à 1,229 kN.
- Module de section : 0,675 mm³.
- Contrainte de flexion : **11 833 MPa**, soit **66,7 fois** le comparateur S355/FOS2.
- Flèche élastique théorique : **21,16 mm**.

Même le chargement réparti idéal dépasse massivement le comparateur. Le cas ponctuel au milieu de la portée donne 23 666 MPa et 33,86 mm. La barre V6 de 1,5 × 1,8 mm ne peut donc pas être considérée comme un arrêt axial structurel. Cette conclusion est le blocage prioritaire, avant le choix final des vis.

### 5.2 Vis M3

| Contrôle à 1,229 kN | Contrainte | Comparateur | Utilisation |
|---|---:|---:|---:|
| Cisaillement si partage idéal entre deux vis | 122,2 MPa | 185,6 MPa | 65,8 % |
| Cisaillement si une vis prend toute la charge | 244,3 MPa | 185,6 MPa | 131,6 % — échec |

Le partage parfait n'est pas démontré par la géométrie ni par les tolérances. Le M3 ne doit donc pas être crédité comme chemin de cisaillement unique.

### 5.3 Entretoise V6 Ø4 / Ø3,2

| Contrôle | Contrainte | Comparateur S355/FOS2 | Utilisation |
|---|---:|---:|---:|
| Flexion, deux entretoises partageant également 1,229 kN | 132,5 MPa | 177,5 MPa | 74,6 % |
| Flexion, une entretoise prenant toute la charge | 265,0 MPa | 177,5 MPa | 149,3 % — échec |
| Compression axiale sous une précharge illustrative de 50 % de la charge d'épreuve M3 (1 460 N) | 322,7 MPa | 177,5 MPa | 181,8 % — échec |

La dernière ligne suppose que l'entretoise est du S355. La nuance réelle n'est pas spécifiée. Elle montre néanmoins que l'OD4/ID3,2 ne constitue pas un choix robuste tant que matière, précharge et contact ne sont pas définis.

### 5.4 Joue de 4 mm

En supposant qu'une seule joue reçoive la charge entière, l'excentration de 5,6 mm produit une contrainte combinée simplifiée (traction directe + flexion) de **240,6 MPa**, soit **135,6 %** du comparateur S355/FOS2. Le partage parfaitement symétrique réduirait cette valeur de moitié, mais il n'est pas garanti.

### 5.5 Soudures et patte de capot

- Groupe de soudure périphérique : 54,0 MPa au cas 1,229 kN et 95,6 MPa au cas sensibilité haute, pour une gorge supposée de 0,70 mm. Cela ne qualifie pas la soudure : le chemin d'effort, les défauts, la fatigue, la distorsion, la taille réelle et le WPS/PQR restent ouverts.
- Arrachement simplifié de la patte autour de la lumière : 36,3 MPa au cas 1,229 kN et 64,2 MPa au cas haut, sous réserve d'un matériau S355 et sans concentration de contrainte.
- Matage projeté de la lumière sur une entretoise : 102,4 MPa pour une seule entretoise au cas 1,229 kN ; le cas haut dépasse légèrement le comparateur (181,3 MPa).

## 6. Le scénario d'actionnement plus élevé aggrave les résultats

À 2,176 kN, les échecs de la barre transversale, de la flexion de l'entretoise, du cisaillement des vis et de la joue deviennent plus importants. Même le cisaillement idéalement partagé des deux M3 atteint 216,3 MPa, au-dessus du comparateur 185,6 MPa.

Le scénario 2,176 kN est une sensibilité antérieure et non la force réelle de l'actionneur. Il suffit toutefois à démontrer que la base de 1,229 kN ne peut pas être prise comme enveloppe définitive sans vérifier la courbe force-vitesse, la butée de courant et la poussée de blocage.

## 7. Décision

**La V6 n'est pas acceptée comme arrêt axial structurel.** Son absence d'intersection géométrique ne prouve pas sa résistance. Le premier élément à repenser est la barre transversale de 1,5 × 1,8 mm, dont la flexion estimée est hors échelle. Les entretoises Ø4/ID3,2 et les joues de 4 mm doivent également être revues ; le M3 n'offre pas de marge robuste si un seul côté reçoit la charge.

La suite de conception doit reprendre le chemin d'effort complet : capot/poutre transversale, bras de liaison, pattes, entretoises, vis, joues, soudures et paroi RHS. Une entretoise plus grosse et une fixation M4 peuvent être étudiées, mais elles ne résolvent pas à elles seules la barre transversale ni la connexion des bras.

Données indispensables avant dimensionnement final : poussée maximale réelle de l'actionneur et limite matérielle de blocage, matériau certifié du capot/joues/entretoises/RHS, répartition réelle des charges entre deux côtés, géométrie de soudure, exigences de fatigue/vibrations et tolérances de fabrication.

Aucune FEA, analyse fatigue, qualification de soudure, épreuve, maquette ni essai physique n'est réalisée ici. **Ne pas fabriquer, ne pas lever un véhicule et ne pas faire fonctionner ce capot sous charge.**

## 8. Livrables et sources

- Script : `simulation/experiments/mechanical-design/front_arm_v6_keeper_joint_strength_screen_v1.py`
- JSON : `simulation/results/front_arm_v6_keeper_joint_strength_screen_v1.json`
- CSV : `simulation/results/front_arm_v6_keeper_joint_strength_screen_v1.csv`
- Rapport V6 source : `cad/reports/robot/front_arm_v6_floating_keeper_service_detail.json`
- Dépistage d'actionnement source : `simulation/results/twin_rail_v2_actuator_force_screen_v1.json`

Références utilisées pour les propriétés/comparateurs : ISO 898-1:2013 (classes 8.8 et charges d'épreuve M3/M4), fiche de performances S355 pour tôle ≤16 mm, et ASME B1.13M Appendix B pour les formules de surface de cisaillement des filets. Les calculs ne sont pas une application complète de ces normes.
