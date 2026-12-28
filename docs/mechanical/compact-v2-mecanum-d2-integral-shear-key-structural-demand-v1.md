# Compact V2 — dossier préparatoire de demande mécanique des clés de cisaillement Mecanum D2

**Date :** 28 décembre 2026  
**Statut :** `D2_TORQUE_ONLY_STRUCTURAL_DEMAND_SCREEN_COMPLETE_NOT_CAPACITY`  
**Disposition :** demande torsionnelle recalculée sur la géométrie temporaire D2/P0 ; aucune résistance, durée de vie ou libération n'est établie.

## 1. Objet et périmètre

Ce dossier met à jour l'ancien écran de demande des clés intégrales, qui utilisait la géométrie V1 **5 × 3 × 1 mm**. La géométrie considérée ici est le cas dimensionnel temporaire D2, reconstruit à partir du candidat de congé R0,175 mm :

- clé mâle **5,15 × 3,15 mm**, projection **1,10 mm** ;
- mortaise femelle droite **5,15 × 3,15 mm**, profondeur **1,10 mm** ;
- rayon d'implantation **35 mm**, neuf clés par interface ;
- transition de remplissage explorée à **0,190 mm**, soit un début effectif à `q = 0,191 mm` ;
- engagement droit potentiellement porteur sous la transition : **0,909 mm** ;
- jeu latéral nominal sur cette section droite : **0 mm par côté**.

Le cas D2 est un coupon mâle mis à l'échelle anisotrope en mémoire à partir du maillage candidat R0,175. Il ne s'agit pas d'un nouveau fichier CAO autonome ni d'une géométrie libérée. Le maillage de congé est lui aussi transformé ; sa courbure locale réelle et son facteur de concentration ne sont donc pas déduits du simple rayon nominal source.

## 2. Entrée de couple et provenance

La simulation fermée de mission nominale fournit les couples de sortie roue suivants :

| Roue | Couple maximal simulé (N·m) |
|---|---:|
| Plateforme avant W1 / W4 | 3,421 |
| Plateforme avant W2 / W3 | 3,855 |
| Plateforme arrière W1 / W4 | 3,421 |
| Plateforme arrière W2 / W3 | 3,855 |

La valeur de référence de **3,854965 N·m** est le maximum de cette mission logicielle, pas un couple nominal constructeur, un couple de blocage, une limite de courant, une limite de réducteur ou une borne supérieure garantie. Aucun limiteur de couple de sortie roue n'est configuré dans ce modèle.

Pour ne pas inventer un partage entre les deux côtés d'une roue, les écrans appliquent le couple complet de roue à un groupe d'interface de neuf clés. C'est un scénario de calcul explicite, pas la preuve que chaque interface porte physiquement le couple complet ni que les deux côtés se partagent 50/50.

Les sensibilités à **1,0×, 1,5× et 2,0×** sont uniquement des multiplicateurs exploratoires. Ils ne sont ni des facteurs de sécurité normalisés ni des facteurs dynamiques qualifiés.

## 3. Modèle de demande par clé

Pour un nombre hypothétique `n` de clés engagées et un rayon d'implantation `r = 35 mm` :

```text
F_key = T_wheel / (n · r)
A_flank = 5,15 · 0,909 = 4,68135 mm²
p_moyenne = F_key / A_flank
A_racine = 5,15 · 3,15 = 16,2225 mm²
tau_moyenne = F_key / A_racine
Z_racine = 5,15 · 3,15² / 6 = 8,5168 mm³
M_racine = F_key · bras_de_levier
sigma_b = M_racine / Z_racine
```

Deux bras de levier sont reportés :

- **0,6455 mm**, centre de pression si la pression était uniforme sur la paroi droite `q = 0,191–1,100 mm` ;
- **1,100 mm**, borne géométrique où la résultante serait appliquée au bord distal de la clé.

La pression calculée est une moyenne sur l'aire projetée supposée. Ce n'est ni une pression de Hertz, ni une pression locale issue d'un contact non linéaire. Les valeurs de cisaillement et de flexion sont des contraintes nominales de section rectangulaire ; elles ne contiennent aucun facteur de concentration du congé ni effet de bord.

## 4. Résultats : couple maximal de mission à 2×

| Clés supposées engagées | Force par clé (N) | Pression moyenne projetée (MPa) | Cisaillement nominal racine (MPa) | Flexion nominale, pression uniforme (MPa) | Flexion nominale, borne au bout (MPa) | Von Mises nominale, pression uniforme (MPa) |
|---:|---:|---:|---:|---:|---:|
| 1 | 220,284 | **47,056** | 13,579 | 16,696 | 28,451 | 28,843 |
| 2 | 110,142 | 23,528 | 6,789 | 8,348 | 14,226 | 14,421 |
| 4 | 55,071 | 11,764 | 3,395 | 4,174 | 7,113 | 7,211 |
| 9 | 24,476 | 5,228 | 1,509 | 1,855 | 3,161 | 3,205 |

À 1× le couple maximal de mission, le scénario d'une seule clé engagée donne **110,142 N**, **23,528 MPa** de pression projetée moyenne, **6,789 MPa** de cisaillement nominal et **8,348 MPa** de flexion nominale avec le centre de pression uniforme. Le résultat augmente linéairement avec le couple et inversement avec le nombre de clés supposées partager la charge.

La valeur de **47,1 MPa** à 2× est donc un indicateur de demande moyenne dans un cas d'engagement unitaire, pas une capacité admissible ni une contrainte locale maximale. Le von Mises affiché (28,843 MPa) combine les contraintes nominales de flexion et de cisaillement moyen ; avec la borne de bras de levier au bout, le même calcul de section donne 36,914 MPa. Ces valeurs restent des proxies de section, sans concentration de contrainte. La réalité peut être gouvernée par le contact de bord, le jeu, la déformation du monobloc et de la plaque, la séquence de prise de contact, ou le partage entre les deux faces.

## 5. Historique de couple simulé et pré-écran fatigue

Le fichier `hardware_runtime_closed_loop_v1.csv` contient **919 lignes** pour la mission nominale, de 0,24 à 18,60 s. Pour chaque roue, **126 valeurs de couple** sont renseignées entre 9,16 et 11,66 s, avec un pas de **20 ms** ; 125 valeurs appartiennent à `TRANSPORT` et une à `WAIT_FOR_PARKING_SURFACE`. Les cellules vides des autres phases ne sont pas interprétées comme des mesures de couple nul.

Un comptage rainflow à quatre points, appliqué aux valeurs de chaque canal de roue, donne pour cette seule mission :

| Roues | Pic (N·m) | RMS sur l'extrait (N·m) | Cycles rainflow équivalents sur l'extrait |
|---|---:|---:|---:|
| W1 / W4 avant et arrière | 3,421 | 1,174 | 27 |
| W2 / W3 avant et arrière | 3,855 | 1,288 | 25 |

Pour W2/W3, la distribution des plages rainflow équivalentes est : 8 cycles sous 0,05 N·m ; 7 entre 0,05 et 0,10 N·m ; 6 entre 0,10 et 0,25 N·m ; 1 entre 0,25 et 0,50 N·m ; 0,5 entre 0,50 et 1,00 N·m ; 1,5 entre 1,00 et 2,00 N·m ; 1 à partir de 2,00 N·m. Les comptes fractionnaires représentent les demi-cycles résiduels de l'algorithme.

Ce résultat améliore la traçabilité du spectre d'une mission simulée, mais **ne constitue pas une prédiction de durée de vie** :

- la mission est synthétique et n'est pas une mesure sur banc ;
- seuls les canaux couple du segment actif sont renseignés ;
- la résolution de 20 ms ne qualifie pas les impacts plus rapides ;
- le nombre de missions sur la durée de vie, les reversals réels, les surcharges et les périodes d'arrêt ne sont pas spécifiés ;
- aucun matériau ni courbe S–N ou ε–N n'est choisi ;
- la contrainte locale au congé et la correction de contrainte moyenne ne sont pas connues.

Le comptage de cycles peut servir de spectre logiciel d'entrée lorsque le cycle d'utilisation sera confirmé. Il ne permet pas d'appliquer Miner ou de calculer un nombre de cycles admissible à ce stade.

## 6. Charges transversales non attribuées

Le modèle amont fournit aussi des réactions verticales provisoires de **1 865,96 N** (plateforme avant) et **1 243,97 N** (plateforme arrière). Elles proviennent d'un modèle synthétique de support du véhicule. Elles ne sont pas distribuées entre les rouleaux, axes, roulements, flasques, monoblocs et clés, car le chemin physique de réaction n'est pas défini.

Aucune force radiale, latérale, verticale, aucun moment de renversement, aucune charge de décollement ou de prying n'est combiné au couple dans le présent dossier. Il s'agit exclusivement d'un écran torsionnel.

## 7. Matériau : données à obtenir avant comparaison de résistance

Aucun matériau n'est actuellement sélectionné. Les valeurs suivantes restent donc nulles/non renseignées dans le rapport :

- alliage ou nuance, état métallurgique et traitement thermique ;
- procédé de fabrication et orientation matière (usinage, forge, fonderie ou fabrication additive) ;
- limite d'élasticité, résistance ultime, admissible de cisaillement et admissible de matage ;
- module d'Young, coefficient de Poisson et comportement plastique ;
- dureté, état de surface, traitement de surface, corrosion et usure ;
- courbe de fatigue S–N ou ε–N, limite d'endurance éventuelle, effet de taille et correction de contrainte moyenne.

Il serait incorrect de déclarer le composant sûr en comparant 47,1 MPa à une valeur générique d'aluminium ou d'acier sans nuance, état, procédé, épaisseur, orientation, facteur de concentration et condition de contact définis.

## 8. Modèle local et validation requis

Après gel de la géométrie, du chemin d'efforts, de la matière et des tolérances, l'analyse locale devra être une FEA 3D de contact non linéaire comprenant au minimum :

1. le maillage réellement destiné à être fabriqué, y compris congé racine et arêtes de mortaise ;
2. les paires de contact clé–flanc femelle, jeu initial, frottement justifié et prises de contact séquentielles ;
3. la rigidité réelle du monobloc, de la plaque et des fixations, avec conditions de frontière représentatives ;
4. le couple vérifié et les efforts radiaux/latéraux/verticaux issus d'un modèle de contact rouleau–pneu cohérent ;
5. les cas de tolérances, défaut de pose et partage de charge défavorables ;
6. une étude de convergence de maillage sur les contraintes et déformations à la racine et aux bords porteurs ;
7. l'évaluation fatigue à partir du spectre de service confirmé et des données matière certifiées.

Une mesure de torsion/contact sur un coupon représentatif, puis une corrélation avec le modèle, sera nécessaire avant toute décision de résistance. La pression moyenne présentée ici ne remplace pas cette étude.

## 9. Décision

Le dépôt possède désormais une demande torsionnelle D2 recalculée et un extrait rainflow d'une mission logicielle. Il ne possède toujours pas de limite de couple certifiée, de chemin de charge complet, de matériau, de pression locale, de contrainte locale au congé ou de durée de vie en fatigue.

**Aucune cote D2 n'est approuvée. Aucune résistance de clé, plaque ou assemblage n'est validée. Aucune fabrication ni opération chargée n'est autorisée. `ROB-02` reste `BLOCKED`.**

## 10. Artefacts et reproduction

- Script : `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.py`
- Rapport JSON : `simulation/results/compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json`
- Tests : `tests/test_mecanum_d2_integral_shear_key_structural_demand_v1.py`
- Couple de mission : `simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json`
- Historique : `simulation/results/hardware_runtime_closed_loop_v1.csv`
- Géométrie D2 : `simulation/results/compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json`

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.py
python3 -m pytest -q tests/test_mecanum_d2_integral_shear_key_structural_demand_v1.py
```
