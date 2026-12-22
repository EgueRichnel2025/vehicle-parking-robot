# TR24×5 — Charges sur roulements, étude V2 intégrée

**Statut : criblage analytique reproductible. Ce document ne constitue pas une validation ISO 281, une validation fabricant ni une libération de fabrication ou de levage.**

## 1. Correction et périmètre

Cette V2 ajoute un script reproductible et des tests. Elle distingue les réactions individuelles, la résultante radiale externe de l'ensemble DB/O et la charge axiale externe de la paire.

La formule statique SKF du 7204 BEGAP DB/O utilise Y0 = 0,52 : P0 = max(Fr, Fr + 0,52 Fa). La formule Fr + 1,7 Fa n'est pas celle de ce produit et ne doit pas être utilisée pour ce dossier.

## 2. Sources et hypothèses

Les entrées reprennent les rapports présents dans le dépôt :
- poussée axiale par vis : 1 403,865 N ;
- couple par vis : environ 3,423 N·m ;
- couple total de l'arbre d'entrée : environ 6,846 N·m ;
- engrenage conique candidat : module 2,5, 20 dents, angle de pression supposé 20°.

Au niveau d'un engrènement de sortie, le criblage précédent donne Ft = 136,9 N, Fr = 35,2 N, Fa = 35,2 N et une résultante transverse de 141,4 N. L'engrènement central est supposé transmettre deux branches et reçoit le double de ces efforts dans le scénario d'alignement défavorable.

## 3. Méthode

Le script utilise un modèle poutre Euler–Bernoulli par éléments finis 1D, à plusieurs appuis radiaux. La translation radiale de chaque appui est bloquée et les rotations restent libres. Les réactions sont calculées séparément dans le plan des efforts de denture et dans le plan du poids propre. Les deux plans sont ensuite combinés par somme vectorielle.

La masse de la vis utilise une enveloppe supérieure : noyau Ø18,5 mm sur 620 mm et cylindre majorant Ø24 mm sur les 460 mm filetés. La raideur en flexion de la vis utilise Ø18,5 mm. C'est une approximation de masse, pas la masse fournisseur d'une vis réelle.

Les supports sont hyperstatiques. Le modèle ne représente pas la raideur réelle des roulements, la précharge montée des 7204, la déformation des carters, les jeux, les ajustements ou les flexibilités locales.

## 4. Réactions calculées

### 4.1 Vis TR24×5

| Appui | Position Y | Réaction radiale résultante |
|---|---:|---:|
| 7204 A | -326 mm | 222,4 N |
| 7204 B | -312 mm | 359,1 N |
| NU 204 ECP | +240 mm | 7,9 N |

La résultante radiale externe de la paire 7204 est de 141,4 N. La réaction individuelle maximale sur un 7204 est de 359,1 N. La charge axiale défavorable de la paire est de 1 439,1 N, poussée de vis additionnée à la composante axiale du renvoi conique dans le même sens.

### 4.2 Arbre transversal

| Appui | Position X | Réaction radiale résultante |
|---|---:|---:|
| NU 204 ECP gauche | -420 mm | 166,3 N |
| 7204 A central | -250 mm | 303,8 N |
| 7204 B central | -236 mm | 539,3 N |
| NU 204 ECP droit | -20 mm | 163,9 N |

La résultante radiale externe de la paire centrale est de 235,5 N. La réaction individuelle maximale sur un 7204 est de 539,3 N. La poussée axiale extrême alignée des trois engrènements est de 141,0 N.

Les trois efforts de denture sont supposés alignés dans le sens le plus défavorable. Le vecteur réel devra être établi à partir de la géométrie finale des engrenages.

## 5. Vérification catalogue des paires SKF 7204 BEGAP

Données de la fiche produit SKF : 20 × 47 × 14 mm, angle de contact 40°, C simple = 14,3 kN, C0 simple = 8,15 kN, Pu = 0,345 kN. Pour une paire Explorer immédiatement adjacente : C paire = 1,62 C simple et C0 paire = 2 C0 simple.

Facteurs SKF pour la paire DB/O : e = 1,1 ; X = 0,57 ; Y1 = 0,55 ; Y2 = 0,93 ; Y0 = 0,52.

Charge dynamique :
- si Fa/Fr ≤ e : P = Fr + Y1 Fa ;
- si Fa/Fr > e : P = X Fr + Y2 Fa.

Charge statique :
- P0 = max(Fr, Fr + Y0 Fa).

| Paire | Fr externe | Fa | P dynamique | P0 statique | s0 |
|---|---:|---:|---:|---:|---:|
| Sur vis | 141,4 N | 1 439,1 N | 1 419,0 N | 889,7 N | 18,32 |
| Centre arbre transversal | 235,5 N | 141,0 N | 313,0 N | 308,8 N | 52,79 |

Ces valeurs sont celles de la paire en tant qu'ensemble. Elles ne donnent pas directement les efforts de contact internes ni la répartition de charge entre les deux roulements.

### Contrôle individuel conservatif

Un contrôle séparé applique toute la charge axiale externe au roulement qui supporte la plus grande réaction radiale issue de la poutre. Cette borne donne environ 946 N de charge dynamique équivalente pour le roulement le plus chargé côté vis et environ 539 N côté arbre transversal. Elle est volontairement conservatrice et ne remplace pas le calcul avec précharge montée et centres de pression.

## 6. NU 204 ECP : charge minimale

Le NU 204 ECP possède C = 28,5 kN, C0 = 22 kN, Pu = 2,75 kN, kr = 0,15, vitesse de référence 17 000 tr/min et déplacement axial interne admissible s ≤ 1 mm.

Pour une rangée de rouleaux cylindriques, l'estimation SKF de charge radiale minimale est :

Frm = kr (6 + 4 n/nr) (dm/100)², en kN,

avec dm = (d + D)/2, n la vitesse réelle et nr la vitesse de référence. Pour dm = 33,5 mm :

| Vitesse | Charge radiale minimale calculée |
|---:|---:|
| 0 tr/min | 100,8 N |
| 50 tr/min | 101,0 N |
| 100 tr/min | 101,3 N |
| 300 tr/min | 102,2 N |
| 600 tr/min | 103,5 N |
| 1 000 tr/min | 105,5 N |

À la vitesse illustrative de 300 tr/min, le NU éloigné de chaque vis ne reçoit qu'environ 7,9 N, très inférieur à cette estimation minimale. Les autres NU reçoivent environ 163,9 à 166,3 N sur l'arbre transversal et 398 N côté arbre d'entrée dans le modèle.

**Conséquence : l'appui NU éloigné des vis ne doit pas être conservé automatiquement.** Il faut revoir sa nécessité et son emplacement, ou étudier une autre solution. La vitesse de 300 tr/min est un point de sensibilité, pas un régime confirmé.

## 7. Support SKF 6204 sur l'arbre d'entrée

Le 6204 possède C = 13,5 kN, C0 = 6,55 kN et f0 = 13. Les facteurs SKF dépendent de f0 Fa/C0. Pour le cas calculé, f0 Fa/C0 est d'environ 0,140, légèrement inférieur à la première ligne publiée (0,172). Le criblage utilise cette première ligne, e = 0,19, X = 0,56 et Y = 2,30. Il s'agit d'une approximation, sensible à la classe de jeu interne, aux ajustements et à la température. Le modèle d'arbre d'entrée reste conceptuel ; le motoréducteur choisi pourrait déjà intégrer ses propres roulements.

## 8. Pourquoi la durée de vie L10h n'est pas calculée

Le script fournit une durée de vie nominale basique en millions de tours pour comparaison. Il ne convertit pas en heures car la vitesse réelle, les cycles par jour, le profil de charge, la durée de service, la lubrification, la contamination et la température ne sont pas définis. La durée de vie modifiée SKF/ISO 281 exige ces paramètres et la répartition de charge réellement montée.

## 9. Fichiers de l'étude

- Script : simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v2.py
- Résultats : simulation/results/tr24x5_bearing_load_screen_v2/tr24x5_bearing_load_screen_v2_results.json
- Réactions : simulation/results/tr24x5_bearing_load_screen_v2/bearing_reactions.csv
- Contrôles des paires : simulation/results/tr24x5_bearing_load_screen_v2/bearing_pair_checks.csv
- Tests : tests/test_tr24x5_bearing_load_screen_v2.py

## 10. Sources fabricant

- SKF 7204 BEGAP : https://www.skf.com/group/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/single-row-angular-contact-ball-bearings/productid-7204%20BEGAP?failover=true
- SKF — méthode des charges équivalentes pour paires à contact oblique DB/DF : https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf#page=192
- SKF NU 204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP
- SKF 6204 : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204

## 11. Limites

Aucune validation SKF SimPro, aucune durée de vie modifiée ISO 281, aucun contrôle final des charges minimales sur le cycle réel, aucune analyse de fatigue, aucun calcul par éléments finis et aucun essai physique ne sont réalisés. Ce travail ne valide ni les roulements, ni les carters, ni la capacité à soulever un véhicule.

## Mise à jour — V3 sur géométrie de l'assemblage CAO intégré

Les résultats numériques de cette V2 utilisent encore le plan d'engrènement des vis à Y = −290 mm et une entrée moteur raccourcie. L'assemblage `tr24x5_dual_support_module_v2` place le plan d'engrènement à Y = −263 mm et porte l'arbre d'entrée à 150 mm. Un nouveau criblage avec cette géométrie est disponible dans [`tr24x5-bearing-load-screen-v3.md`](tr24x5-bearing-load-screen-v3.md). Ne pas utiliser les réactions individuelles et les réactions d'entrée ci-dessus comme valeurs actuelles de la V2 CAO. Le calcul V3 sépare aussi explicitement la résultante externe de la paire 7204 des réactions locales idéales de ses deux stations d'appui.
