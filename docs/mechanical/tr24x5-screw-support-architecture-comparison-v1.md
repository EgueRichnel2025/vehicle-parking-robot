# TR24×5 — Comparaison des architectures d'appui de la vis

**Statut : étude comparative préliminaire. Aucun montage n'est encore sélectionné ni libéré pour fabrication.**

> **Mise à jour du régime :** les tableaux de cette comparaison utilisent 300 tr/min comme point illustratif. Le pré-dimensionnement cinématique existant prévoit 426,92 tr/min moyens et 640,38 tr/min de pointe pour une levée en 8 s. La sensibilité vitesse / viscosité du support distal 6204 à ce régime est traitée séparément dans [tr24x5-distal-bearing-speed-viscosity-sweep-v1.md](tr24x5-distal-bearing-speed-viscosity-sweep-v1.md) ; elle ne valide pas l’option C.

## 1. But de l'étude

Le modèle précédent plaçait une paire de roulements SKF 7204 BEGAP immédiatement adjacents à l'extrémité entraînée de la vis, puis un NU 204 ECP à l'extrémité opposée. Le calcul des réactions donnait seulement 7,9 N sur ce NU éloigné, alors que sa charge minimale indicative SKF à 300 tr/min est d'environ 102,2 N.

L'objectif de cette étude est de comparer des architectures pouvant :
- reprendre la poussée axiale de la vis dans les deux sens ;
- résister au moment créé par le renvoi conique proche du support ;
- maintenir une rigidité radiale acceptable sur la longueur filetée ;
- éviter un roulement radial éloigné insuffisamment chargé ;
- laisser la dilatation axiale se produire sans précharger artificiellement l'arbre.

## 2. Données communes et hypothèses

Les entrées reprises du dépôt sont :
- poussée axiale par vis : 1 403,865 N ;
- couple provisoire par vis : environ 3,423 N·m ;
- efforts de denture par renvoi de vis : Ft = 136,9 N ; Fr = 35,2 N ; Fa = 35,2 N ;
- résultante radiale/axiale de denture traitée comme un cas statique de criblage ;
- vis modélisée sur 620 mm, noyau Ø18,5 mm et enveloppe filetée majorante Ø24 mm sur 460 mm ;
- module élastique acier : 210 GPa ; masse volumique : 7 850 kg/m³ ;
- point d'application des efforts du renvoi : Y = -290 mm.

Le modèle poutre Euler–Bernoulli bloque la translation radiale aux stations d'appui et laisse les rotations libres. Les efforts des engrenages et le poids propre sont calculés dans deux plans perpendiculaires puis combinés vectoriellement. Les supports réels, la précharge, les jeux, la rigidité des carters, les tolérances et les flexibilités locales ne sont pas représentés.

## 3. Les quatre variantes comparées

### A — Architecture actuelle : 2 × 7204 BEGAP adjacents + NU 204 ECP distant

- Paire 7204 DB/O aux positions Y = -326 et -312 mm.
- NU 204 ECP à Y = +240 mm.
- La paire 7204 reprend la poussée axiale.
- Le NU distant laisse la vis se dilater axialement dans le roulement.

Résultat principal : la réaction radiale calculée sur le NU n'est que de 7,94 N.

### B — SKF 3204 A double rangée + NU 204 ECP distant

Référence examinée : **SKF 3204 A-2ZTN9/MT33**.
- Roulement à contact oblique double rangée, arrangement interne dos-à-dos O.
- Alésage 20 mm, diamètre extérieur 47 mm, largeur 20,6 mm.
- Deux centres de pression séparés de 28 mm ; le modèle les représente par deux stations radiales à Y = -340 et -312 mm.
- C = 20,4 kN ; C₀ = 12,9 kN ; contact 30°.

Le roulement double rangée remplace les deux 7204 de la cartouche fixe. Le NU 204 ECP reste au bout éloigné. La réaction maximale à un centre de pression du 3204 est réduite par rapport à la réaction maximale d'un des deux 7204 du cas A, mais le NU reste très sous-chargé.

### C — SKF 3204 A double rangée + 6204 distant en palier flottant

La cartouche fixe est identique au cas B. Le NU 204 ECP distant est remplacé par un SKF 6204 monté dans un logement à portée axiale allongée :
- la bague intérieure est tenue sur l'arbre ;
- la bague extérieure doit glisser axialement dans le logement pour permettre la dilatation ;
- ce montage est un concept de palier non-localisant, pas un simple ajustement libre improvisé.

La charge minimale SKF d'un roulement rigide à billes dépend de la viscosité cinématique du lubrifiant à température de fonctionnement et de la vitesse. À 300 tr/min, le 6204 n'atteint la charge minimale calculée que pour une viscosité d'huile d'environ 16,05 mm²/s ou moins dans ce cas. À 15 mm²/s, la marge calculée n'est que de 4,6 % ; à 30 mm²/s, le minimum n'est pas atteint.

Une bague extérieure coulissante peut aussi subir du fluage, de l'usure ou du fretting si le jeu, la charge et la géométrie de retenue ne sont pas contrôlés.

### D — SKF 3204 A seul côté entraînement, sans palier distant

Cette variante sert de borne de comparaison :
- un SKF 3204 A double rangée près du renvoi ;
- aucun palier radial éloigné ;
- la vis se comporte alors comme un arbre en porte-à-faux sur une partie de sa longueur.

La flèche maximale du modèle poutre atteint 0,428 mm à l'extrémité éloignée, contre environ 0,004 mm dans les trois variantes avec support éloigné. Ce cas est donc nettement moins rigide dans le modèle. Il impose également de requalifier la longueur de flambage réelle de la vis.

## 4. Résultats comparatifs

| Variante | Support fixe | Support éloigné | Réaction radiale éloignée | Réaction max. au support fixe | Flèche max. calculée |
|---|---|---|---:|---:|---:|
| A | 2 × 7204 BEGAP DB/O adjacents | NU 204 ECP | 7,94 N | 359,1 N sur un 7204 | 0,00411 mm |
| B | 1 × 3204 A double rangée | NU 204 ECP | 8,00 N | 246,4 N à un centre de pression | 0,00424 mm |
| C | 1 × 3204 A double rangée | 6204 à bague extérieure coulissante | 8,00 N | 246,4 N à un centre de pression | 0,00424 mm |
| D | 1 × 3204 A double rangée | Aucun | — | 334,8 N à un centre de pression | 0,42786 mm |

La flèche est une sortie de poutre linéaire avec appuis idéalisés. Elle ne constitue pas une tolérance d'alignement garantie.

### Charges équivalentes de premier niveau

- Cas A, paire 7204 DB/O : P ≈ 1 419 N ; P₀ ≈ 890 N ; s₀ de la paire ≈ 18,32.
- Cas B/C, 3204 A double rangée : P ≈ 1 816 N ; P₀ ≈ 1 091 N ; s₀ ≈ 11,82.

Les facteurs de charge du 3204 sont ceux de la variante SKF examinée. Le modèle répartit la flexion sur ses deux centres de pression, mais ne calcule pas les contacts internes de chaque rangée ni la charge locale des billes. Les valeurs P et P₀ sont donc des écrans d'application des facteurs catalogue, et non une validation de moment ou de durée de vie.

## 5. Charge minimale des supports éloignés à 300 tr/min

### NU 204 ECP

SKF publie kᵣ = 0,15 et la formule de charge minimale des roulements à rouleaux cylindriques :

**Fᵣₘ = kᵣ (6 + 4 n/nᵣ) (dₘ/100)²**, en kN.

Avec n = 300 tr/min, nᵣ = 17 000 tr/min et dₘ = 33,5 mm, le minimum calculé est de 102,19 N. Les variantes A et B ne donnent que 7,94 à 8,00 N : environ 7,8 % du minimum.

### 6204

Pour le roulement rigide à billes SKF 6204, la formule de charge minimale utilise la viscosité cinématique ν :

**Fᵣₘ = kᵣ (ν n/1 000)^(2/3) (dₘ/100)²**, en kN.

Le produit 6204 donne kᵣ = 0,025. À 300 tr/min, pour une réaction radiale de 8,00 N :

| Viscosité d'huile à température de fonctionnement | Charge minimale calculée | Résultat |
|---:|---:|---|
| 10 mm²/s | 5,84 N | atteint |
| 15 mm²/s | 7,65 N | atteint de justesse |
| 30 mm²/s | 12,14 N | non atteint |
| 50 mm²/s | 17,06 N | non atteint |
| 100 mm²/s | 27,09 N | non atteint |

La limite théorique est environ 16,05 mm²/s à 300 tr/min. Le fluide, sa viscosité réelle à chaud et le régime ne sont pas encore choisis ; le cas C n'est donc pas validé.

## 6. Sensibilité au flambage pour une architecture sans appui distant

La note de dimensionnement précédente utilise un noyau de vis Ø18,5 mm et une longueur libre de 300 mm, avec Euler articulé-articulé :
- charge critique : environ 132,4 kN ;
- rapport charge critique / poussée axiale : environ 94,3.

Pour étudier la variante D, un cas très conservateur de 540 mm en porte-à-faux (facteur de longueur effective K = 2) donne :
- charge critique : environ 10,22 kN ;
- rapport charge critique / poussée de 1,404 kN : environ 7,28.

Ce dernier cas n'est pas une validation : la longueur libre réelle est déterminée par la position de l'écrou mobile, les guidages, les appuis et les conditions de rotation. Le chemin de charge axial doit être modélisé pendant toute la course.

## 7. Comparaison qualitative

| Critère | A : 7204 + NU204 | B : 3204 + NU204 | C : 3204 + 6204 flottant | D : 3204 seul |
|---|---|---|---|---|
| Localisation axiale bidirectionnelle | Oui, DB/O | Oui, double rangée O | Oui, double rangée O | Oui, double rangée O |
| Support radial distal | Oui | Oui | Oui | Non |
| Minimum de charge distal à 300 tr/min | Non atteint | Non atteint | Dépend de ν ; marge faible à 15 | Sans objet |
| Flèche maxi de poutre | Très faible | Très faible | Très faible | 0,428 mm |
| Complexité du logement fixe | Deux sièges + calage de paire | Un logement double rangée | Un logement double rangée | Un logement double rangée |
| Risque particulier | NU sous-chargé | NU sous-chargé | Fluage de bague coulissante et viscosité requise | Longueur libre/flambage et flexion |

## 8. Conclusion provisoire — aucune architecture ne doit être figée aujourd'hui

- A reste une référence de comparaison ; son palier NU distant ne satisfait pas le criblage de charge minimale à 300 tr/min.
- B simplifie le logement fixe et baisse la réaction maximale à un centre de pression, mais le NU distant reste sous-chargé.
- C est le candidat le plus intéressant à approfondir si un palier 6204 non-localisant est confirmé : il faut une faible viscosité d'huile à chaud, une retenue anti-fluage et une course libre contrôlée. Avec 15 mm²/s, la marge de charge minimale est trop faible pour conclure.
- D est utile pour borner la flexion et le flambage, mais son extrémité libre fléchit beaucoup plus et son effective length reste incertain.

**Il n'y a donc pas encore de gagnant validé.** Le choix dépend maintenant de la vitesse réelle, du lubrifiant, de la température, des tolérances, de la course maximale de l'écrou et de la déformation admissible de la vis.

## 9. Suite requise

1. Fixer la vitesse de rotation de la vis à partir du temps de levage et du rapport moteur-réducteur réellement envisagé.
2. Sélectionner le lubrifiant et obtenir sa viscosité cinématique à température de fonctionnement.
3. Définir une vraie géométrie d'extrémité de vis, les portées, épaulements, écrous et retenues.
4. Vérifier l'architecture 3204 + 6204 avec calcul de glissement de bague, ajustements et anti-fluage, ou conserver une NU avec précharge minimale définie par une méthode constructeur.
5. Faire une analyse de flexion/flambage le long de toute la course de l'écrou.
6. Faire valider les charges internes et les durées de vie via SKF SimPro ou une méthode équivalente.

## 10. Sources fabricant

- SKF 7204 BEGAP : https://www.skf.com/group/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/single-row-angular-contact-ball-bearings/productid-7204%20BEGAP?failover=true
- SKF 3204 A-2ZTN9/MT33 : https://www.skf.com/uk/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/double-row-angular-contact-ball-bearings/productid-3204%20A-2ZTN9%2FMT33
- SKF NU 204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP
- SKF 6204 : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204
- SKF — charges minimales et formules de charge équivalente : https://www.skf.com/jp/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/loads
- SKF — déplacement axial et montage non-localisant : https://www.skf.com/group/products/super-precision-bearings/principles/bearing-selection-process/bearing-interfaces/axial-location-of-bearing-rings

## 11. Limites

Les résultats proviennent d'un modèle poutre linéaire avec appuis radiaux idéalisés. Les contacts internes des roulements, la précharge, les jeux, les ajustements, les carters, les flèches des engrenages et les défauts d'alignement ne sont pas simulés. Aucune durée de vie modifiée ISO 281, aucun calcul fabricant SKF SimPro, aucun essai physique et aucune validation de levage ne sont réalisés. Ce dossier ne constitue ni une libération de fabrication, ni une autorisation de levage réel.
