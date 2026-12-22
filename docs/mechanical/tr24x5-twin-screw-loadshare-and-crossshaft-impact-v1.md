<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Partage de charge des deux vis et incidence sur l'arbre transversal V1

**Statut : modèle statique réduit à deux appuis, sensibilité à l'excentration du chargement et au frottement de filet, puis propagation des couples dans le modèle d'engrenages et de poutre. Ce travail ne mesure pas la répartition réelle sur le véhicule et ne valide ni les roulements ni l'arbre pour fabrication.**

## 1. Pourquoi le 50/50 précédent n'était pas démontré

Les simulations MuJoCo antérieures donnaient exactement les mêmes couples idéaux aux deux vis. L'inspection des scripts explique cette égalité :

- `wedge_screw_tr24_mujoco_v3.py` possède deux actionneurs de position indépendants, avec la même consigne, et des géométries/frictions identiques ; les 160 échantillons de la phase de levage donnent 0,00 % d'écart entre les couples de réaction idéaux.
- `cad_aligned_lift_mujoco_v10.py` relie idéalement la ligne d'entraînement, l'arbre de synchronisation et les deux vis par des contraintes d'égalité cinématique. La torsion du véritable arbre, les jeux et les contacts de dents ne sont pas modélisés.

Ces expériences vérifient la cinématique et le levage dans un cas symétrique. Elles ne démontrent pas que le mécanisme réel partagera le couple 50/50 sous charge excentrée ou avec des frottements différents.

## 2. Géométrie de référence et hypothèses

| Paramètre | Valeur | Origine |
|---|---:|---|
| Axe du support gauche | Y = −140 mm | Position du coin de cale V3 |
| Axe du support droit | Y = +140 mm | Position du coin de cale V3 |
| Entraxe des deux supports | 280 mm | Dérivé des positions V3 |
| Largeur de pneu du modèle | 195 mm | Hypothèse du modèle MuJoCo |
| Demi-largeur du pneu | 97,5 mm | Dérivé |
| Angle de cale | 8° | V3 |
| Vis | TR24×5 | Désignation nominale du projet |
| Diamètre moyen de filet supposé | 21 mm | Hypothèse historique V3 |
| Coefficient de frottement du filet de référence | 0,12 | Hypothèse historique V3 |
| Demi-angle du filet | 15° | Hypothèse historique V3 |
| Masse centrée du mécanisme ajoutée au bilan | 17,1 kg | Chariot 15 kg + six rouleaux 0,20 kg + deux suiveurs 0,45 kg |

Le chargement vertical du coin de véhicule est pris à 420 kg ou 720 kg selon les deux scénarios historiques. La masse du mécanisme est supposée centrée et répartie également entre les deux appuis.

## 3. Modèle statique à deux appuis

On note `b = 280 mm` l'entraxe des appuis et `e` l'excentration du résultant vertical, positive vers le support droit. En supposant que les deux supports restent en compression :

    R_gauche = g × m_payload × (0,5 − e/b) + g × m_mécanisme/2
    R_droit  = g × m_payload × (0,5 + e/b) + g × m_mécanisme/2

Pour un suiveur qui roule sur la rampe, la vérification statique de référence du script V3 utilise la composante horizontale idéale :

    F_h,i = R_i × tan(8°)

L'angle d'avance de la vis vaut `λ = atan(lead/(π × dm))`, soit environ 4,334°. Pour un filet trapézoïdal, l'angle de frottement est pris égal à `φ = atan(μ_thread/cos(15°))`. Le couple de montée par vis est alors :

    T_i = F_h,i × (dm/2) × tan(λ + φ_i)

Le partage de couple est `T_i / (T_gauche + T_droit)`. Si les deux filetages ont le même frottement et les deux transmissions latérales le même rapport/rendement, le partage de couple suit presque exactement le partage des réactions verticales.

## 4. Vérification de cohérence avec les calculs antérieurs

Le cas centré et `μ_thread = 0,12` reproduit les couples statiques déjà calculés dans le script de référence :

| Charge au coin | Couple statique calculé par le nouveau modèle | Référence historique | Écart |
|---|---:|---:|---:|
| 420 kg | 0,63885 N·m par vis | 0,639 N·m | −0,024 % |
| 720 kg | 1,07731 N·m par vis | 1,077 N·m | +0,029 % |

Cette concordance vérifie la transcription de la formule et des masses statiques utilisées. Elle ne valide pas le coefficient de frottement, les contacts ou le partage réel de charge.

Les fichiers MuJoCo antérieurs indiquent respectivement un couple idéal moyen de réaction de filet de 0,262 N·m à 420 kg et 0,417 N·m à 720 kg ; après le facteur de frottement analytique historique de 2,664, les couples moyens corrigés sont 0,699 et 1,112 N·m. Le modèle statique de référence donne 0,639 et 1,077 N·m. Les écarts sont compatibles avec la différence entre un calcul statique et une trajectoire dynamique idéalisée, mais n'établissent pas la répartition latérale.

## 5. Sensibilité à l'excentration

Les appuis sont espacés de 280 mm. Le balayage `e = 0 à ±97,5 mm` couvre le centre jusqu'au bord de la largeur de pneu supposée. Cette plage est une enveloppe géométrique de sensibilité, et non une affirmation que le véhicule est réellement chargé au bord du pneu.

| Excentration absolue | Partage vertical approximatif sans masse centrée | Lecture |
|---:|---:|---|
| 0 mm | 50/50 | Résultant au centre |
| 14 mm | 45/55 | Faible décalage |
| 28 mm | 40/60 | Décalage de 10 % de l'entraxe |
| 42 mm | 35/65 | Sensibilité moyenne |
| 56 mm | 30/70 | Décalage de 20 % de l'entraxe |
| 70 mm | 25/75 | Forte asymétrie |
| 84 mm | 20/80 | Proche du bord de pneu |
| 97,5 mm | 15/85 | Résultant à la limite de la demi-largeur du pneu |

La masse centrée du mécanisme modifie légèrement ces ratios. Avec le bilan complet :

| Charge | Excentration vers la droite | Partage de couple gauche/droite | Couple gauche/droite |
|---|---:|---:|---:|
| 420 kg | 0 mm | 50,0 / 50,0 % | 0,639 / 0,639 N·m |
| 420 kg | +28 mm | 40,4 / 59,6 % | 0,516 / 0,762 N·m |
| 420 kg | +56 mm | 30,8 / 69,2 % | 0,393 / 0,884 N·m |
| 420 kg | +84 mm | 21,2 / 78,8 % | 0,271 / 1,007 N·m |
| 720 kg | 0 mm | 50,0 / 50,0 % | 1,077 / 1,077 N·m |
| 720 kg | +28 mm | 40,2 / 59,8 % | 0,867 / 1,288 N·m |
| 720 kg | +56 mm | 30,5 / 69,5 % | 0,656 / 1,498 N·m |
| 720 kg | +84 mm | 20,7 / 79,3 % | 0,446 / 1,709 N·m |

Le côté chargé reçoit le couple le plus élevé. L'inversion du signe de `e` inverse aussi le côté dimensionnant.

## 6. Sensibilité au frottement de filet

Le coefficient `μ_thread = 0,12` est une hypothèse, pas une mesure sur la vis et l'écrou réellement retenus. Une dispersion entre les côtés déplace aussi le partage de couple, même avec une charge centrée :

| Charge centrée | μ gauche/droite | Partage de couple gauche/droite |
|---|---:|---:|
| 420 kg | 0,12 / 0,12 | 50,0 / 50,0 % |
| 420 kg | 0,09 / 0,15 | 42,1 / 57,9 % |
| 420 kg | 0,08 / 0,16 | 39,5 / 60,5 % |
| 720 kg | 0,12 / 0,12 | 50,0 / 50,0 % |
| 720 kg | 0,09 / 0,15 | 42,1 / 57,9 % |
| 720 kg | 0,08 / 0,16 | 39,5 / 60,5 % |

En combinant l'excentration et le frottement, le biais peut augmenter ou se compenser. Pour une excentration de 28 mm vers la droite à 420 kg :

| μ gauche/droite | Partage de couple gauche/droite | Interprétation |
|---:|---:|---|
| 0,09 / 0,15 | 33,0 / 67,0 % | Le côté déjà chargé a aussi le frottement le plus élevé |
| 0,15 / 0,09 | 48,2 / 51,8 % | Le faible frottement du côté chargé compense une grande partie de l'excentration |

Une tolérance de fabrication ou un état de lubrification différent peut donc modifier sensiblement le partage. Les valeurs 0,08 à 0,16 sont des sensibilités exploratoires ; aucun coefficient de frottement réel n'a été mesuré.

## 7. Propagation dans les engrenages et l'arbre transversal

Les couples gauche/droite calculés sont convertis en couples de branches d'arbre transversal en conservant le rapport conique 47/20 et le rendement par maillage utilisé dans l'écran V2. Les forces de denture restent celles du calcul corrigé au diamètre moyen, avec les largeurs V3 de 8 mm latéralement et 10 mm au renvoi central.

Le balayage de signes garde quatre combinaisons de forces radiales, deux sens de rotation et deux signes possibles de poussée axiale centrale. Il produit 384 scénarios. Le profil d'arbre est le concept monobloc Ø15/Ø18/Ø20/Ø22/Ø28 de l'étude précédente. Aucune CAO n'est modifiée.

### Effet sur le critère minimum NU202

Le seuil estimé reste 58,82 N à 1 504,893 tr/min. Les valeurs ci-dessous sont le plus petit ratio `réaction radiale / charge minimale` d'un des deux NU202 sur toutes les orientations radiales et les deux sens de rotation.

| Charge | Cas de partage | Couple gauche/droite | Ratio minimum NU202 | Résultat du balayage |
|---|---|---:|---:|---|
| 420 kg | Centré, μ=0,12/0,12 | 50,0 / 50,0 % | 1,238 | Passe |
| 420 kg | +28 mm, μ égal | 40,4 / 59,6 % | 1,039 | Passe avec marge réduite |
| 420 kg | −28 mm, μ égal | 59,6 / 40,4 % | 0,997 | Échec marginal |
| 420 kg | +56 mm, μ égal | 30,8 / 69,2 % | 0,790 | Échec |
| 420 kg | −56 mm, μ égal | 69,2 / 30,8 % | 0,758 | Échec |
| 420 kg | +84 mm, μ égal | 21,2 / 78,8 % | 0,543 | Échec |
| 420 kg | Centré, μ=0,09/0,15 | 42,1 / 57,9 % | 1,083 | Passe avec marge réduite |
| 420 kg | Centré, μ=0,08/0,16 | 39,5 / 60,5 % | 1,016 | Passe à peine |
| 420 kg | +28 mm, frottement haut côté chargé | 33,0 / 67,0 % | 0,848 | Échec |
| 420 kg | +28 mm, frottement bas côté chargé | 48,2 / 51,8 % | 1,241 | Passe |

| Charge | Cas de partage | Couple gauche/droite | Ratio minimum NU202 | Résultat du balayage |
|---|---|---:|---:|---|
| 720 kg | Centré, μ=0,12/0,12 | 50,0 / 50,0 % | 1,800 | Passe |
| 720 kg | +28 mm, μ égal | 40,2 / 59,8 % | 1,504 | Passe |
| 720 kg | −28 mm, μ égal | 59,8 / 40,2 % | 1,444 | Passe |
| 720 kg | +56 mm, μ égal | 30,5 / 69,5 % | 1,137 | Passe, marge réduite |
| 720 kg | −56 mm, μ égal | 69,5 / 30,5 % | 1,089 | Passe, marge réduite |
| 720 kg | +84 mm, μ égal | 20,7 / 79,3 % | 0,770 | Échec |
| 720 kg | Centré, μ=0,09/0,15 | 42,1 / 57,9 % | 1,575 | Passe |
| 720 kg | Centré, μ=0,08/0,16 | 39,5 / 60,5 % | 1,477 | Passe |

Le même module NU202 peut donc passer dans un sens d'excentration et être juste sous le seuil dans l'autre sens, car les réactions de l'arbre dépendent aussi de la position des maillages coniques et des signes de forces. Le ratio minimum doit être interprété comme une enveloppe de modèle, pas comme une mesure.

### Contraintes estimées de l'arbre

Sous la borne Kts=3, le cas centré donne environ 13,06 MPa à 420 kg et 19,00 MPa à 720 kg. Pour le cas 720 kg avec 84 mm d'excentration à droite, le maximum estimé atteint environ 30,10 MPa. Les valeurs restent issues d'une poutre 1D avec facteurs théoriques d'épaulement ; elles ne constituent pas une validation matière ou fatigue.

## 8. Conclusion provisoire et décisions

Le partage 50/50 est un cas de référence, pas une hypothèse universelle. Les deux variables structurantes sont désormais explicites :

1. l'excentration du résultant vertical par rapport au milieu des deux rails de cales ;
2. l'écart de frottement de filet entre les deux vis.

Les simulations MuJoCo historiques n'apportent pas une mesure indépendante de ces paramètres : elles imposent une symétrie ou des couplages cinématiques idéaux. Pour déterminer le partage réel, il faut au minimum connaître le décalage du plan de roue par rapport aux deux lignes de support, la flexibilité du chariot, les jeux/contacts, les frottements mesurés et la raideur de la transmission commune.

Avant de sélectionner le roulement NU202, N204, NU204 ou 6204, il faut reprendre les cas de charge avec les dimensions réelles, valider la raideur du chariot et de ses paliers, mesurer le frottement des vis, puis refaire les calculs de durée de vie, de sécurité statique, de fatigue et de contacts. Aucune modification CAO ou sélection de roulement n'est autorisée par ce seul criblage.

## 9. Limites explicites

- Le modèle de partage est un équilibre statique à deux appuis, sans déformation de la traverse, du chariot, des paliers ou de la caisse.
- La masse du mécanisme est supposée centrée et partagée à 50/50 ; son centre de gravité réel n'a pas été mesuré.
- L'excentration balayée est une sensibilité géométrique fondée sur la largeur de pneu modélisée de 195 mm ; la vraie position du résultant de charge sur le véhicule n'est pas connue.
- Les coefficients de frottement de filet 0,08–0,16 ne sont pas mesurés. Le frottement dans les rails et les contacts de suiveurs est réduit à l'hypothèse de roulement de l'analyse statique.
- Le partage de couple est converti en forces coniques au diamètre primitif moyen ; il n'y a toujours pas de denture CAO, de contact réel ou de notation ISO 10300/AGMA.
- Les réactions de roulement proviennent d'une poutre Euler–Bernoulli 1D avec appuis idéalisés. Aucun calcul 3D, fatigue complète ou validation expérimentale n'est fourni.
- Aucun arbre, roulement ou mécanisme n'a été fabriqué ou essayé ; aucun véhicule n'a été soulevé.

## 10. Fichiers reproductibles

- Modèle statique de partage : `simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py`
- Résultats de partage : `simulation/results/tr24x5_twin_screw_loadshare_v1/`
- Propagation dans l'arbre et les roulements : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v3.py`
- Résultats signés V3 : `simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/`
- Tests : `tests/test_tr24x5_twin_screw_loadshare_v1.py` et `tests/test_tr24x5_nu202_loadshare_bevel_loads_v3.py`
- Modèle d'arbre : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py`

## 11. Références internes et techniques

- `simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py` et `simulation/results/tr24x5_wedge_lift_physics_summary_v3.json`
- `simulation/experiments/dynamics/cad_aligned_lift_mujoco_v10.py` et `simulation/results/cad_aligned_lift_mujoco_summary_v10.json`
- `docs/mechanical/tr24x5-nu202-signed-bevel-loads-v2.md`
- Timken Engineering Manual, straight bevel and zerol gearing: https://engineering.timken.com/wp-content/uploads/2024/08/Timken-Engineering-Manual.pdf