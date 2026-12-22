# Criblage torsionnel de la transmission TR24×5 — V1

Date : 20 décembre 2026.

Statut : **calcul analytique de torsion pure d'arbres pleins circulaires. Ce document ne constitue ni un dimensionnement de fabrication, ni une sélection de matériau, de moteur ou d'engrenages, ni une qualification de sécurité.**

## 1. Objet et architecture retenue pour le calcul

Le module CAO double place deux vis TR24×5 parallèles, entraînées par une architecture à arbre transversal et deux renvois d'angle. Le dernier audit géométrique donne une longueur physique de 496 mm pour l'arbre transversal (limites X = -248 à +248 mm par rapport au centre). Les stations d'engrènement représentées dans le sous-ensemble détaillé sont espacées de 440 mm au total : une branche chargée de 220 mm entre le renvoi central et chaque renvoi de vis. L'arbre dépasse de 28 mm au-delà de chaque station d'engrènement de sortie pour rejoindre ses appuis. Le calcul de torsion utilise la longueur de chemin de couple de 220 mm par branche, et non la longueur physique complète de l'arbre.

Le calcul couvre aussi l'arbre d'entrée longitudinal, long de 181,385 mm d'après l'audit géométrique précédent. Dans l'architecture idéale 1:1, cet arbre transmet le couple total des deux vis avant division sur les branches transversales.

Hypothèses cinématiques : deux renvois d'angle de rapport 1:1, arbre central parfaitement symétrique, distribution idéale du couple. Les rapports et dentures réels ne sont pas définis.

## 2. Réconciliation des couples de vis

Trois valeurs antérieures sont à distinguer :

| Source / cas | Couple par vis | Hypothèses principales |
|---|---:|---|
| MuJoCo V3, cas 420 kg | 0,699 N·m moyen corrigé | Charge de coin de 420 kg, partage égal entre deux cales, estimation de rampe sans terme de frottement de glissement de cale |
| Même calcul V3, masse portée mise à l'échelle à 720 kg | 1,078 N·m statique | Mise à l'échelle de la masse totale utilisée par l'estimation statique (720 kg de coin + 17,1 kg d'enveloppes mécaniques), toujours partage égal et sans marges supplémentaires |
| Calcul analytique défavorable existant | 3,423 N·m | 720 kg de charge de roue de calcul, 60 % repris par un seul bras, frottement cale/guide, frottement de filet, marge actionneur 1,25 et marge palier 1,15 |

Le calcul retenu pour le criblage de torsion est donc **3,423 N·m par branche**, et non 0,699 N·m. Il reprend volontairement le cas analytique défavorable déjà enregistré dans wheel_lift_mechanism_sizing_v1.json.

La formule a été réexécutée dans le nouveau script à partir des mêmes hypothèses :

- charge verticale défavorable sur un bras : 4 237,92 N ;
- angle de cale : 8° ;
- coefficient de frottement cale/guide : 0,12 ;
- coefficient de frottement de filet : 0,12 ;
- diamètre moyen de filet supposé : 21 mm ;
- avance TR24×5 : 5 mm/tr ;
- marge actionneur : 1,25 ;
- marge palier : 1,15.

Le couple total transmis par l'entrée centrale vaut donc idéalement 2 × 3,423 = 6,846 N·m.

Le chiffre de 3,859 N·m présent dans l'étude de synchronisation plus récente est un effort de l'actionneur de position, qui comprend aussi les effets de commande et de trajectoire. Il n'est pas assimilé à un couple de charge pur dans ce calcul.

## 3. Équations de torsion

Pour un arbre plein circulaire uniforme :

    J = π d⁴ / 32

    τ_max = 16 T / (π d³)

    θ = T L / (G J)

Le module de cisaillement utilisé est G = 79 GPa, valeur générique supposée pour un acier isotrope. Aucun grade ni aucune contrainte admissible ne sont sélectionnés.

La conversion de l'erreur angulaire différentielle en écart de translation des vis suppose un rapport 1:1 au renvoi et une avance de 5 mm/tr :

    Δx = 5 × Δθ / (2π)

La différence de phase entre les vis dépend de la différence de couple entre les deux branches, pas de la somme. Un couple identique sur les deux côtés produit une torsion commune et un retard commun, mais pas d'erreur de phase différentielle au premier ordre dans cette architecture parfaitement symétrique.

## 4. Résultats pour l'hypothèse de diamètre 18 mm

| Partie d'arbre | Couple transmis | Longueur torsionnelle | Contrainte nominale de cisaillement | Rotation élastique |
|---|---:|---:|---:|---:|
| Une branche transversale | 3,423 N·m | 220 mm | 2,989 MPa | 0,05299° |
| Entrée longitudinale | 6,846 N·m | 181,385 mm | 5,978 MPa | 0,08738° |

Un scénario exploratoire à 1,5 fois le couple donne 4,484 MPa de cisaillement dans une branche transversale et 8,967 MPa dans l'arbre d'entrée. Le facteur 1,5 est une sensibilité choisie pour le balayage ; ce n'est pas un coefficient réglementaire ou de sécurité.

### Désynchronisation différentielle

Deux perturbations sont évaluées :

| Cas différentiel | Différence de couple entre branches | Écart théorique de déplacement des vis, arbre transversal Ø18 |
|---|---:|---:|
| Résistance additionnelle unilatérale de 150 N sur la cale | 0,318 N·m | 0,000068 mm |
| Cas limite de criblage : une branche porte le couple défavorable complet, l'autre zéro | 3,423 N·m | 0,000736 mm |

Le calcul de 0,318 N·m convertit la résistance axiale additionnelle de 150 N au niveau de la cale en couple de vis en ajoutant le facteur de frottement du filet supposé. Il s'agit d'une perturbation isolée, pas d'une mesure réelle du système.

Ces valeurs décrivent uniquement la torsion élastique des arbres idéalisés. Elles n'ajoutent ni jeu d'engrenage, ni backlash d'accouplement, ni flexibilité des carters, roulements, supports ou fixations. Elles ne remplacent donc pas une mesure complète de synchronisation.

## 5. Balayage du diamètre

Le tableau suivant utilise le couple de calcul de 3,423 N·m par branche et 6,846 N·m dans l'arbre d'entrée. Le diamètre et les contraintes nominales de torsion ne changent pas ; la longueur utilisée pour la torsion de chaque branche reste 220 mm, confirmée par les stations d'engrènement du sous-ensemble détaillé.

| Diamètre plein | Cisaillement branche | Rotation branche | Cisaillement entrée | Rotation entrée |
|---:|---:|---:|---:|---:|
| 12 mm | 10,09 MPa | 0,2683° | 20,18 MPa | 0,4424° |
| 14 mm | 6,35 MPa | 0,1448° | 12,71 MPa | 0,2388° |
| 16 mm | 4,26 MPa | 0,0849° | 8,51 MPa | 0,1400° |
| 18 mm | 2,99 MPa | 0,0530° | 5,98 MPa | 0,0874° |
| 20 mm | 2,18 MPa | 0,0348° | 4,36 MPa | 0,0573° |
| 22 mm | 1,64 MPa | 0,0237° | 3,27 MPa | 0,0392° |
| 25 mm | 1,12 MPa | 0,0142° | 2,23 MPa | 0,0235° |
| 30 mm | 0,65 MPa | 0,0069° | 1,29 MPa | 0,0113° |

Le diamètre de 18 mm ne présente qu'une faible contrainte nominale en torsion pure dans ce scénario. Cela ne suffit pas à le valider : les concentrations de contrainte sur clavette/cannelure, la flexion entre paliers, les charges d'engrenage et la rigidité réelle des assemblages peuvent dominer.

## 6. Conclusion de l'étude

Le modèle à arbre rigide précédent ne permettait pas d'estimer la déformation élastique. Le présent calcul comble ce manque au premier ordre et montre que, sous les couples exploratoires retenus, la torsion pure d'une barre pleine de 18 mm est faible.

**Aucune sélection finale de Ø18 mm n'est faite.** Il faut encore calculer et choisir les engrenages coniques, vérifier les arbres en flexion + torsion, définir les paliers et leurs entraxes, intégrer clavettes/cannelures et tolérances, puis simuler un ensemble flexible complet sous charge dissymétrique.

Aucun moteur ni réducteur n'est sélectionné par cette étude. Aucun levage réel de véhicule n'est autorisé sur cette base.

## 7. Fichiers reproductibles

Script :

    simulation/experiments/mechanical-design/screen_tr24x5_cross_shaft_torsion_v1.py

Résultats :

    simulation/results/tr24x5_cross_shaft_torsion_v1/tr24x5_cross_shaft_torsion_v1.json

    simulation/results/tr24x5_cross_shaft_torsion_v1/tr24x5_cross_shaft_torsion_v1.csv

Le CSV contient le balayage des diamètres de 12 à 30 mm, les contraintes nominales, les angles de torsion, le couple d'entrée et les écarts différentiels de déplacement.
