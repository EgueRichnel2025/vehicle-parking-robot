<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Sensibilité du rapport de réduction et enveloppes moteur

**Statut : budget cinématique couple/vitesse. Aucun moteur, réducteur ou rapport final n'est sélectionné.**

## 1. Objectif

Le mouvement de levage à 8 s impose environ 426,92 tr/min moyens et 640,38 tr/min au pic sur chaque vis TR24×5. Le train de transmission de la CAO V2 ne possède pas encore de rapport de réduction défini : les ébauches coniques et les renvois à angle droit sont des volumes de packaging, sans denture validée.

Cette étude fait varier le rapport global entre le moteur et les vis. Elle convertit la vitesse et le couple requis côté vis vers le côté moteur, avec une efficacité provisoire de 85 %. Les scénarios de charge restent distincts afin de ne pas mélanger les hypothèses analytiques et MuJoCo.

## 2. Cinématique de référence

| Paramètre | Valeur |
|---|---:|
| Vitesse moyenne des vis | 426,92 tr/min |
| Vitesse de pointe des vis | 640,38 tr/min |
| Temps de levée | 8 s |
| Vitesse nominale de référence moteur | 1 500 tr/min |
| Puissance nominale de référence moteur | 500 W |
| Couple nominal associé à 500 W / 1 500 tr/min | 3,183 N·m |
| Rendement combiné supposé moteur-réduction-distribution | 85 % |

Le rapport global `i` est défini comme `vitesse moteur / vitesse vis`. Ainsi :

- à `i = 2`, le moteur tourne à 853,84 tr/min moyens et 1 280,76 tr/min au pic ;
- pour atteindre 1 500 tr/min moteur exactement au pic des vis, `i = 1 500 / 640,38 = 2,34236` ;
- pour atteindre 1 500 tr/min moteur à la vitesse moyenne, il faudrait `i = 3,51354`, mais le pic moteur serait alors proche de 2 250 tr/min.

Pour un moteur de référence 1 500 tr/min, le rapport de 3,51 ne peut donc pas être évalué comme un fonctionnement sous la vitesse nominale pendant toute la trajectoire. Au-delà d'un rapport de 2,342 environ, le pic dépasse 1 500 tr/min ; aucune courbe couple-vitesse constructeur ne permet ici d'extrapoler le couple disponible.

## 3. Scénarios de couple conservés séparément

| Cas | Couple de sortie total des deux vis utilisé | Facteur de service déjà inclus ? | Interprétation |
|---|---:|---|---|
| MuJoCo 420 kg/roue | 3,861 N·m | Oui, SF=2 | Cas de charge nominal inférieur, modèle rigide à 420 kg par roue |
| MuJoCo 720 kg/roue | 5,617 N·m | Oui, SF=2 | Sensibilité de charge de conception à 720 kg par roue, avec inertie des vis incluse |
| MuJoCo 720 kg + damping 0,02 | 10,982 N·m | Oui, SF=2 | Sensibilité du modèle à un damping MJCF non calibré |
| Analytique bras à 60 % sur les deux vis | 6,846 N·m | Non, pas de SF moteur additionnel | Enveloppe analytique défavorable avec frottement de cale, frottement de filet et facteur d'actionneur 1,25 déjà inclus |

Ces quatre valeurs ne représentent pas quatre mesures d'un même mécanisme. Les scénarios MuJoCo utilisent un guidage de cale idéal avec frottement linéaire/frictionloss numérique ; le calcul analytique applique un coefficient de frottement de cale de 0,12 et une charge majorée sur le bras le plus chargé. Le cas analytique de 6,846 N·m ne reçoit pas un nouveau facteur moteur de 2 dans le tableau ci-dessous, contrairement aux couples de sortie MuJoCo qui contiennent déjà SF=2.

## 4. Résultats au rapport 2:1

| Cas | Couple pic demandé au moteur | Puissance mécanique pic moteur | Marge de couple vs 3,183 N·m | Marge de puissance vs 500 W |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 2,271 N·m | 304,6 W | +40,2 % | +64,1 % |
| MuJoCo 720 kg, SF=2 | 3,304 N·m | 443,1 W | −3,7 % | +12,8 % |
| MuJoCo 720 kg, damping 0,02, SF=2 | 6,460 N·m | 866,4 W | −50,7 % | −42,3 % |
| Analytique défavorable, pas de SF moteur ajouté | 4,027 N·m | 540,1 W | −21,0 % | −7,4 % |

La ligne 720 kg sans damping montre pourquoi il ne faut pas regarder uniquement la puissance : 443 W est inférieur à 500 W, mais le couple requis à 1 280,76 tr/min dépasse le couple nominal calculé pour 500 W à 1 500 tr/min. La courbe réelle du moteur, sa capacité de surcharge et la durée de l'effort sont nécessaires pour conclure.

## 5. Résultats autour de 2,342:1

| Cas | Vitesse moteur au pic | Couple pic moteur | Puissance pic | Marge couple vs référence 500 W / 1 500 tr/min |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 1 499,77 tr/min | 1,940 N·m | 304,6 W | +64,1 % |
| MuJoCo 720 kg, SF=2 | 1 499,77 tr/min | 2,822 N·m | 443,1 W | +12,8 % |
| MuJoCo 720 kg, damping 0,02, SF=2 | 1 499,77 tr/min | 5,516 N·m | 866,4 W | −42,3 % |
| Analytique défavorable, pas de SF moteur ajouté | 1 499,77 tr/min | 3,439 N·m | 540,1 W | −7,4 % |

Pour la sensibilité MuJoCo de base à 720 kg, ce rapport rend le couple et la puissance compatibles sur le papier avec la référence 500 W / 1 500 tr/min, avec environ 12,8 % de marge dans les deux comparaisons nominales. L'enveloppe analytique défavorable dépasse toujours 500 W et 3,183 N·m ; le cas de damping 0,02 dépasse largement les deux.

## 6. Pourquoi un rapport plus élevé ne résout pas automatiquement le problème

Pour un couple donné à la vis, le rapport échange vitesse et couple côté moteur. Avec rendement fixé, la puissance mécanique de pointe calculée reste indépendante du rapport :

`P_moteur = T_sortie × ω_vis / η`

Augmenter le rapport réduit le couple moteur demandé, mais augmente sa vitesse dans la même proportion. Un rapport de 2,5:1 entraîne déjà environ 1 601 tr/min au pic ; un rapport de 3:1 entraîne environ 1 921 tr/min et le rapport historique de 20:1 exigerait environ 12 808 tr/min.

La réduction 20:1 provenait d'une architecture analytique historique et ne correspond pas à un moteur 1 500 tr/min. Elle n'est pas une valeur candidate pour la CAO V2 actuelle sans redéfinition complète du moteur et du train de réduction.

## 7. Lecture de conception et décision

1. Le rapport 2:1 est cinématiquement plausible pour rester sous 1 500 tr/min au pic, mais il est légèrement insuffisant en couple nominal dans le scénario MuJoCo 720 kg SF=2.
2. Le rapport 2,342:1 cale le pic proche de 1 500 tr/min et laisse environ 12,8 % de marge nominale dans le cas MuJoCo 720 kg sans damping ajouté. Cela reste une piste à approfondir, pas une sélection.
3. Le cas damping 0,02 demande environ 866 W ; ce coefficient est non calibré et ne doit pas être traité comme perte physique sans mesure.
4. Le cas analytique défavorable demande environ 540 W au pic avec 85 % de rendement ; une référence 500 W ne couvre pas cette enveloppe sans marge supplémentaire.
5. La denture conique et le renvoi à angle droit dans la CAO ne sont pas définis. Le rapport global ne peut pas être affecté aux étapes de transmission avant de fixer l'architecture cinématique et les nombres de dents.

**Aucun rapport ni moteur n'est sélectionné.** Le prochain dimensionnement doit utiliser une courbe couple-vitesse vérifiée pour un moteur réel, une durée de surcharge admissible, un modèle thermique, les pertes mesurées, l'inertie totale de la transmission, le frein et la stratégie de maintien mécanique.

## 8. Limites

- Le rendement combiné de 85 % est une hypothèse, non une mesure.
- Le moteur 500 W / 1 500 tr/min est une classe de référence, pas une référence commerciale sélectionnée.
- Aucune courbe couple-vitesse, limite de courant, surcharge temporaire, thermique, frein, cycle de service ou inertie rotor n'est vérifiée.
- Les rapports de dentures coniques et du renvoi à angle droit ne sont pas modélisés dans la CAO.
- Les charges véhicule, partage des roues et facteur dynamique restent des hypothèses historiques.
- Le damping 0,02 est un input de simulation non calibré.
- Le cas analytique et les cas MuJoCo n'utilisent pas le même modèle de friction ; leurs couples ne sont pas fusionnés.
- Aucun essai physique, validation de sécurité, fabrication ou levage réel n'est autorisé par cette étude.

## 9. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/sweep_tr24x5_motor_reduction_ratio_v1.py`
- Résultats JSON : `simulation/results/tr24x5_motor_reduction_ratio_v1/tr24x5_motor_reduction_ratio_v1.json`
- Tableau CSV : `simulation/results/tr24x5_motor_reduction_ratio_v1/motor_ratio_sweep.csv`
- Tests : `tests/test_tr24x5_motor_reduction_ratio_v1.py`

## 10. Références internes

- `docs/mechanical/lift-drive-reconciliation-audit-v1.md`
- `docs/mechanical/motor-gearbox-sizing-v1.md`
- `docs/mechanical/mechanical-loss-duty-qualification-v1.md`
- `docs/mechanical/tr24x5-dual-support-module-v2-integration.md`
