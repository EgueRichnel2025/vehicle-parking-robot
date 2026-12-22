<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Criblage des réactions de roulements V3, géométrie CAO intégrée

**Statut : recalcul poutre multi-appuis avec les stations de la CAO V2. Ce document ne constitue ni une validation SKF/ISO 281, ni une validation de durée de vie, ni une libération de fabrication ou de levage.**

## 1. Pourquoi une V3

La V2 du criblage des roulements utilisait encore le plan d'engrènement des vis à `Y = −290 mm` et un arbre d'entrée simplifié de 140 mm. L'assemblage CAO intégré V2 a ensuite déplacé le plan de transmission à **Y = −263 mm**, pour éviter le chevauchement entre les ébauches de renvoi conique et les cartouches des 7204. L'arbre d'entrée a été prolongé jusqu'à ce plan et son enveloppe est maintenant `Y = −413 à −263 mm`, soit 150 mm.

La V3 reprend ces positions directement depuis les métadonnées de l'assemblage CAO V2. Elle conserve les facteurs catalogue SKF et les fonctions analytiques testées de la V2 : le changement porte sur la géométrie des portées et non sur les coefficients de roulement.

## 2. Entrées retenues

| Entrée | Valeur | Source / remarque |
|---|---:|---|
| Poussée axiale de calcul par vis | 1 403,865 N | Dimensionnement analytique de cale, hypothèse préliminaire |
| Couple analytique de calcul par vis | 3,423 N·m | Cas défavorable de charge sur un bras, frottements et marges compris |
| Effort tangentiel de denture par renvoi de vis | 136,92 N | Candidat d'engrenage conique module 2,5 / 20 dents |
| Effort radial de denture par renvoi | 35,239 N | Même candidat illustratif |
| Effort axial de denture par renvoi | 35,239 N | Même candidat illustratif |
| Longueur du noyau de vis | 620 mm | Géométrie CAO V2 |
| Diamètre de noyau supposé | 18,5 mm | Hypothèse conservée |
| Section filetée indiquée | Y = −235 à +225 mm | Enveloppe de 460 mm |
| Centres du couple 7204 fixe | Y = −326 / −312 mm | Géométrie CAO V2 |
| Centre du NU204 distal | Y = +240 mm | Géométrie CAO V2 |
| Plan d'engrènement de sortie | Y = −263 mm | Déplacé de 27 mm depuis la V2 du calcul |
| Entrée moteur | Y = −413 à −263 mm | Enveloppe de 150 mm ; modélisée par une poutre uniforme Ø20 mm pour ce criblage |
| Appuis de l'arbre d'entrée | Y = −366 / −312 mm | Centres du 6204 et du NU204 |

### 2.1 Clarification de la base de couple

Le couple MuJoCo V3 de 0,699 N·m moyen / 0,764 N·m au pic correspond à un cas simulé de 420 kg par roue, avec partage égal entre cales et un traitement du frottement différent. Le couple analytique de 3,423 N·m correspond au cas hypothétique de dimensionnement avant à 720 kg par roue, avec 60 % de charge sur un bras, frottement de cale, frottement de filet et marges. Le calcul analytique applique par prudence le cas à 60 % aux deux vis ; il n'est pas une mesure.

La présente V3 conserve donc les forces de denture associées au couple analytique de 3,423 N·m déjà utilisé dans la V2. Elle ne les déduit pas du résultat MuJoCo inférieur et ne change pas la charge axiale.

## 3. Méthode

Le calcul reste un modèle poutre Euler–Bernoulli 1D à plusieurs appuis radiaux. À chaque station de roulement, la translation transversale est contrainte et la rotation reste libre. Les efforts de denture et le poids propre sont résolus dans deux plans orthogonaux, puis les réactions correspondantes sont combinées par norme vectorielle.

La masse de la vis utilise toujours une enveloppe majorante : noyau Ø18,5 mm sur 620 mm et cylindre Ø24 mm sur les 460 mm filetés. Le modèle d'entrée utilise une poutre uniforme Ø20 mm sur 150 mm, même si la pièce CAO est étagée et comporte une extension de 27 mm. Ces simplifications ne remplacent pas une analyse de l'arbre réel.

Les équations de charge équivalente et les facteurs catalogue des 7204 BEGAP DB/O et du 6204 sont repris sans changement de la V2. Aucune raideur interne des roulements, précharge installée, déformation du carter ou contact entre rangées n'est calculé.

## 4. Réactions radiales actualisées

### 4.1 Vis TR24×5

| Support | Position Y | V2, engrènement à −290 mm | V3, engrènement à −263 mm | Variation |
|---|---:|---:|---:|---:|
| 7204 A | −326 mm | 222,35 N | **429,46 N** | +207,10 N |
| 7204 B | −312 mm | 359,05 N | **568,61 N** | +209,56 N |
| NU204 distal | +240 mm | 7,94 N | **7,95 N** | +0,01 N |

Le déplacement du point de denture accroît fortement les réactions locales calculées aux deux stations fixes. La réaction du NU distal reste proche de 8 N.

### 4.2 Résultante externe de la paire 7204 et réaction locale : deux grandeurs différentes

Pour la paire de la vis, la résultante radiale externe calculée est **139,97 N** (contre 141,38 N en V2). La réaction individuelle maximale aux stations d'appui est **568,61 N**.

Ces valeurs ne doivent pas être confondues : la résultante de paire correspond à la somme vectorielle algébrique des réactions des deux appuis fixes, alors que 568,61 N est la réaction locale maximale de la poutre idéale. Le couple de réactions opposées des deux appuis peut être élevé, même lorsque leur résultante externe est faible. Ce couple traduit le moment que la paire doit reprendre dans le modèle poutre.

La charge équivalente calculée pour la paire reste donc proche de la V2 :

| Grandeur de paire | V2 | V3 |
|---|---:|---:|
| Fr externe | 141,38 N | 139,97 N |
| Fa externe défavorable | 1 439,10 N | 1 439,10 N |
| P dynamique paire | 1 418,95 N | 1 418,15 N |
| P0 statique paire | 889,71 N | 888,31 N |
| s0 catalogue simplifié de paire | 18,32 | 18,35 |

Ce résultat de paire, à lui seul, ne détermine pas l'effort interne supporté par chaque rangée du montage DB/O. La répartition réelle dépend de l'orientation, de la précharge montée, des centres de pression, de la rigidité des bagues et du carter. Ces éléments ne sont pas modélisés.

### 4.3 Sensibilité locale sur un seul 7204

Pour rendre visible l'effet d'une charge radiale locale plus élevée, une borne simplifiée applique la totalité de l'effort axial externe de la paire à la rangée qui reçoit la réaction radiale maximale. Ce n'est pas une estimation de partage réelle des rangées ; c'est une sensibilité conservatrice unitaire.

| Multiplicateur des efforts | Fr local | Fa appliqué en borne | P dynamique unitaire | P0 unitaire | s0 unitaire |
|---:|---:|---:|---:|---:|---:|
| 1,0× | 568,61 N | 1 439,10 N | 1 019,30 N | 658,47 N | 12,38 |
| 1,5× | 852,92 N | 2 158,66 N | 1 528,95 N | 987,71 N | 8,25 |
| 2,0× | 1 137,22 N | 2 878,21 N | 2 038,61 N | 1 316,94 N | 6,19 |

Le coefficient `s0` de la ligne unitaire est un indicateur de catalogue calculé avec la borne décrite. Il ne peut être utilisé comme vérification statique finale du montage tant que la répartition des charges et le montage DB/O ne sont pas établis.

## 5. Arbre transversal

Le déplacement du plan de transmission est longitudinal (axe Y). Les stations X et la distribution des efforts appliqués sur l'arbre transversal n'ont donc pas changé dans cette version du modèle.

| Appui | Position X | Réaction radiale V3 |
|---|---:|---:|
| NU204 gauche | −420 mm | 166,28 N |
| 7204 A central | −250 mm | 303,79 N |
| 7204 B central | −236 mm | 539,26 N |
| NU204 droit | −20 mm | 163,85 N |

Ces valeurs sont identiques au criblage V2. La résultante externe radiale de la paire centrale demeure environ 235,48 N et sa charge axiale défavorable environ 140,95 N, sur les hypothèses d'alignement précédentes.

## 6. Arbre d'entrée moteur

Le point d'engrènement a été déplacé de Y = −290 à −263 mm et l'arbre est maintenant représenté par une enveloppe de 150 mm allant de −413 à −263 mm.

| Support | Position Y | V2 | V3 | Variation |
|---|---:|---:|---:|---:|
| 6204 localisant | −366 mm | 115,21 N | **256,59 N** | +141,37 N |
| NU204 flottant | −312 mm | 397,97 N | **539,35 N** | +141,38 N |

Pour le 6204, avec Fa = 70,48 N, le criblage donne P = 305,79 N, P0 = 256,59 N et s0 = 25,53. Le facteur SKF `f0 Fa/C0` reste égal à environ 0,140, légèrement inférieur à la première ligne de facteurs reprise (0,172) ; cette approximation catalogue est conservée et reste sensible à la classe de jeu et aux ajustements.

Le modèle d'entrée est volontairement une poutre uniforme Ø20 mm. Il ne représente pas explicitement le diamètre Ø16 du journal d'accouplement, l'épaulement du 6204, les rondelles/écrous, le joint de l'extension, ni la manière dont le réducteur final portera l'arbre. Un motoréducteur commercial peut déjà avoir ses propres paliers internes : la nécessité du 6204 et du NU204 séparés reste à vérifier.

## 7. Charge minimale des NU204

La réaction du NU204 distal des vis demeure environ **7,95 N**. À 300 tr/min, la formule SKF retenue donne environ **102,19 N** de charge radiale minimale. L'appui reste très inférieur au seuil de criblage.

Les autres NU204 reçoivent environ 166,28 N et 163,85 N sur l'arbre transversal, et 539,35 N sur l'arbre d'entrée dans ce modèle. La seule réaction faible et clairement problématique en charge minimale est donc celle du support distal des vis.

**Conséquence : le NU204 distal des vis n'est toujours pas justifié par le critère de charge minimale.** Il faut revoir sa nécessité, son type ou son emplacement ; il ne suffit pas de le déplacer dans la CAO sans revoir le chemin de charge radial et axial.

## 8. Interprétation et suite de conception

1. Le nouveau plan d'engrènement à −263 mm accroît notablement les réactions locales du couple fixe 7204. L'enveloppe AABB de la CAO a évité un chevauchement, mais n'a pas démontré que ce placement est mécaniquement favorable.
2. La résultante externe de paire reste proche de la V2 ; elle masque cependant des réactions opposées importantes aux deux stations fixes.
3. La précharge, les centres de pression et la raideur réelle des carters doivent être introduits avant de conclure sur la charge individuelle des rangées.
4. Le support NU distal des vis reste sous-chargé au regard du minimum de charge calculé.
5. L'arbre d'entrée a lui aussi des réactions plus élevées ; sa géométrie étagée et le montage du réducteur doivent être revus avant tout choix de composants.
6. Les efforts de denture viennent toujours d'un candidat de module 2,5 / 20 dents sans denture réelle. La charge, la direction des efforts et l'implantation des engrenages doivent être révisées après une vraie sélection de denture.

La V3 ne valide donc pas le train de roulements de la CAO V2. Elle fournit la base actualisée à partir de laquelle reprendre le logement des 7204, le positionnement des renvois et la solution de palier distal.

## 9. Limites

- Modèle poutre linéaire avec appuis radiaux idéaux ; raideur des roulements, jeu interne, précharge DB/O et flexibilité des logements non calculés.
- Les 568,61 N sont une réaction d'appui de la poutre, pas une charge interne mesurée dans une rangée de roulement.
- L'application de Fa complet à la rangée la plus chargée est une borne de sensibilité, pas le modèle réel de partage de charge d'une paire DB/O.
- Arbre d'entrée Ø20 uniforme sur 150 mm ; arbre réel étagé et extension de 27 mm non modélisés en résistance ni en contact.
- Ébauches coniques visuelles et efforts de denture non validés par calcul ISO 10300/AGMA, contact réel ou mesure.
- Aucun L10h ni durée de vie modifiée ISO 281 ; aucun calcul SKF SimPro ; aucune vérification de lubrification, température, contamination, fatigue, défaut d'alignement ou tolérances.
- Aucun dimensionnement de carter, platine, vis, écrou ou assemblage structurel dans cette V3.
- Aucun essai matériel ni levage de véhicule ; aucune autorisation de fabrication ou d'utilisation.

## 10. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v3.py`
- Résultats JSON : `simulation/results/tr24x5_bearing_load_screen_v3/tr24x5_bearing_load_screen_v3.json`
- Réactions : `simulation/results/tr24x5_bearing_load_screen_v3/bearing_reactions_v3.csv`
- Contrôles de roulements : `simulation/results/tr24x5_bearing_load_screen_v3/bearing_pair_checks_v3.csv`
- Tests : `tests/test_tr24x5_bearing_load_screen_v3.py`

## 11. Références internes

- `docs/mechanical/tr24x5-bearing-load-screen-v2.md`
- `docs/mechanical/tr24x5-dual-support-module-v2-integration.md`
- `docs/mechanical/tr24x5-screw-support-architecture-comparison-v1.md`
- `docs/mechanical/lift-drive-reconciliation-audit-v1.md`
