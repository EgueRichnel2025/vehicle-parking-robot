# Compact V2 — compatibilité catalogue des roulements de support inboard Mecanum

**Date de contrôle catalogue :** 30 décembre 2026  
**Statut :** NO_BEARING_SELECTED_CATALOG_SCREEN_IDENTIFIES_HK0810_AS_RELAYOUT_CANDIDATE_ONLY  
**Décision :** aucun roulement n'est sélectionné. Le INA HK0810 est le candidat à approfondir pour une refonte du support, mais il ne rentre pas axialement dans l'enveloppe actuelle et échoue au critère statique Schaeffler dès le facteur de sensibilité 1,5×. Le présent document ne constitue ni une sélection fournisseur, ni un calcul de durée de vie, ni une autorisation d'achat ou d'utilisation.

## 1. Références du projet et hypothèses de charge

Les trois rapports sources sont rapprochés avant calcul :

- simulation/results/compact_v2_mecanum_physical_load_path_v1.json
- simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json
- simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json

Les deux rapports de charge utilisent la même scène V3 (SHA-256 d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2) et les mêmes réactions de roue : 1 865,96 N avant et 1 243,97 N arrière. Le contact MuJoCo statique et rigide couvre 324 cas, avec un galet actif dans 320 cas et deux galets dans 4 cas. Cette distribution vient d'un écran numérique, pas d'une mesure de contact sur le véhicule.

Le cas de comparaison catalogue prend le cas avant à un seul galet actif. En supposant une répartition symétrique sur les deux appuis du galet, la réaction verticale par roulement est :

P0_screen = 1 865,9603 / 2 = 932,9802 N par roulement.

Les facteurs 1,0×, 1,5× et 2,0× sont des sensibilités appliquées à cette réaction. Ils ne sont pas des coefficients de mission validés ni des charges mesurées. Les composantes axiales, la distribution réelle des contacts, l'inertie, les chocs et l'orientation des résultantes ne sont pas disponibles.

## 2. Enveloppe courante du support

| Paramètre | Valeur courante |
|---|---:|
| Longueur axiale du galet | 25,9932 mm |
| Écart galet–face interne cartouche | 0,25 mm |
| Enveloppe de cartouche actuelle | Ø12 × 2 mm |
| Entraxe axial des deux supports | 28,4932 mm |
| Axe de galet courant | Ø7,8885 × 30,4932 mm |
| Alésage du galet | Ø8,0885 mm |
| Espace axial depuis la face interne du galet jusqu'à la face intérieure de flasque | 8,4912 mm |
| Rayon de l'enveloppe de bande de roulement mesurée dans la scène | 44,2632 mm |
| Rayon extérieur moyen de flasque | 43,7000 mm |
| Rayon de centreline des galets | 35,2 mm |

Le support intégré de la PR #26 reste une sleeve de géométrie : il ne contient ni siège cylindrique Ø12 pour coupelle de roulement, ni matière, ni alésage de précision. Son alésage Ø8,0885 mm n'établit pas une portée de roulement sur un axe durci.

## 3. Comparaison catalogue

Les données de capacité sont les valeurs fondamentales catalogue Cr et C0r, pas les charges admissibles de l'application. Pour les roulements à aiguilles HK, le critère statique Schaeffler S0 = C0/P0 >= 3 est appliqué comme filtre préliminaire.

| Référence | Dimensions nominales | Cr | C0r | Marge axiale dans l'enveloppe actuelle | Résultat préliminaire |
|---|---:|---:|---:|---:|---|
| EZO MR128ZZ | 8 × 12 × 3,5 mm | 545 N | 274 N | +4,991 mm | Enveloppe compatible, mais C0r/P0 ≈ 0,294 au cas avant nominal : charge de base statique très inférieure à la réaction estimée. |
| INA HK0808 | Fw 8 × Ø12 × 8 mm | 2 750 N | 2 600 N | +0,491 mm | Encombrement axial très serré ; S0 ≈ 2,787 au cas nominal, inférieur au minimum 3 indiqué par Schaeffler. |
| INA HK0810 | Fw 8 × Ø12 × 10 mm | 3 800 N | 3 950 N | −1,509 mm | Meilleure piste catalogue dans la famille Ø12, mais il faut refaire l'architecture axiale ; S0 ≈ 4,234 à 1×, 2,822 à 1,5× et 2,117 à 2×. |
| SKF 608 | 8 × 22 × 7 mm | 3 450 N | 1 370 N | +1,491 mm | Diamètre extérieur Ø22 incompatible avec le rayon nominal de bande de roulement : dépassement radial calculé ≈3,94 mm. |

Les candidats HK sont des roulements à aiguilles à coupelle emboutie, ouverts et sans bague intérieure dans leur désignation de base. Fw = 8 mm est le diamètre sous rouleaux, pas l'alésage d'une bague intérieure classique. La fiche HK0810 consultée indique une variante sans lubrifiant et sans étanchéité ; il faudrait spécifier la lubrification, la protection contre la contamination et le montage. Elle liste aussi une bague intérieure compatible IR5X8X12-XL : son alésage de 5 mm n'est pas une solution directement compatible avec l'axe Ø7,8885 mm courant.

### 3.1 Vérification statique HK

Pour le cas avant à un galet actif, la réaction symétrique est 932,98 N par roulement. Les rapports calculés C0r/P0 sont :

| Facteur | P0 estimé par roulement | HK0808 S0 | HK0810 S0 |
|---:|---:|---:|---:|
| 1,0× | 932,98 N | 2,787 | 4,234 |
| 1,5× | 1 399,47 N | 1,858 | 2,822 |
| 2,0× | 1 865,96 N | 1,393 | 2,117 |

Ces rapports ne sont pas des facteurs de durée de vie. Le calcul dynamique Cr/P est conservé dans le CSV pour comparaison brute, mais il ne permet pas de calculer L10h sans le spectre de charge, la vitesse, les cycles, les facteurs de fiabilité et les conditions de lubrification. Le seuil S0 >= 3 est la recommandation Schaeffler pour les coupelles à aiguilles HK ; il n'est pas appliqué aux roulements à billes EZO/SKF.

## 4. Conséquences de géométrie pour le HK0810

Avec le bord intérieur du roulement conservé à 0,25 mm de la face du galet, une largeur de 10 mm dépasse l'espace courant de 8,4912 mm de **1,5088 mm par côté**, mesuré le long de l'axe de galet.

Cette variante conduirait à :

- support station depuis le milieu du galet : 18,2466 mm (contre 14,2466 mm actuellement) ;
- portée entre appuis : 36,4932 mm (augmentation de 8 mm) ;
- axe pour conserver 1 mm de dépassement à chaque extrémité : 38,4932 mm (augmentation de 8 mm par rapport à l'axe proxy actuel) ;
- déplacement normal de flasque nécessaire : environ 1,0669 mm par côté, si les flasques se déplacent symétriquement et si l'axe reste à 45° ; soit environ 2,1338 mm de largeur totale supplémentaire.

Ce déplacement est une géométrie idéale déduite du plan de flasque et de l'angle nominal. Il n'inclut pas les tolérances, les épaulements, les lèvres de retenue, les chanfreins d'entrée ou l'accès de montage.

### 4.1 Enveloppe de logement de la coupelle

La coupelle HK0810 a un diamètre extérieur de 12 mm. Pour avoir un logement fermé autour de cette coupelle, le bossage doit donc dépasser Ø12 mm :

| Diamètre extérieur de bossage | Paroi nominale autour de la coupelle Ø12 | Jeu au rayon de bande nominal 44,2 mm | Dépassement radial au-delà de la flasque existante |
|---:|---:|---:|---:|
| Ø12 mm | 0 mm | +0,710 mm | 0 mm |
| Ø13 mm | 0,5 mm | +0,210 mm | 0,290 mm |
| Ø14 mm | 1,0 mm | −0,290 mm (interférence nominale) | 0,790 mm |

Ø13 mm ne fournit qu'une paroi annulaire idéale de 0,5 mm et un jeu nominal de seulement 0,21 mm par rapport à l'enveloppe de bande de roulement ; cela ne prouve pas une rigidité suffisante. Ø14 mm donne davantage de matière mais entre dans l'enveloppe de la bande de roulement. Il faudra étudier un bossage local/lobé, une autre position du roulement ou une autre architecture de support, sans supposer qu'un simple anneau annulaire est réalisable.

## 5. Contraintes de conception du fabricant Schaeffler

Pour les coupelles HK à aiguilles :

- ce sont des roulements purement radiaux ; toute reprise d'effort axial demande une solution de butée séparée ;
- la coupelle mince doit être soutenue rigidement sur toute sa circonférence et toute sa largeur dans un alésage cylindrique ;
- pour un montage direct sans bague intérieure, la portée d'arbre doit être une piste de roulement durcie et rectifiée ;
- Schaeffler indique h6 pour le diamètre d'arbre, IT3 pour circularité et parallélisme, Ra recommandé 0,2 μm, et dureté nominale minimale 670 HV ;
- pour un logement en acier ou fonte, la recommandation d'alésage est N6, avec circularité/parallélisme IT5/2 et Ra 0,8 μm ;
- le roulement ne compense pas les défauts d'alignement angulaire ; ceux-ci dégradent le bruit, la cage et la durée de vie ;
- le montage presse doit utiliser un mandrin adapté, sans incliner la coupelle ; Schaeffler précise également un anneau torique de retenue adapté au produit.

L'axe actuel Ø7,8885 mm n'a ni nuance, ni dureté, ni rectification, ni tolérance h6, ni mesures de circularité/parallélisme ou rugosité. Le support actuel n'est pas un logement cylindrique Ø12 rigide. Les deux composants doivent être redessinés et qualifiés avant même de pouvoir exploiter les capacités catalogue.

## 6. Décision et prochaines entrées nécessaires

**Décision :** ne pas acheter ni intégrer un roulement sur la base de ce rapport. Le HK0810 est un point de départ de re-layout seulement ; son facteur statique ne passe pas le facteur de sensibilité 1,5× et le chemin radial/axial n'est pas fermé.

Avant une nouvelle CAO d'intégration, il faut fixer :

1. le spectre mesuré des réactions radiales et axiales au niveau de chaque galet ;
2. les vitesses et heures de service, les cycles d'oscillation, le facteur de fiabilité et l'environnement de contamination ;
3. la présence ou non d'une bague intérieure ; si montage direct, matière, dureté, profondeur de durcissement, rectification et tolérances de piste ;
4. la matière et la rigidité du support, son alésage N6 et les tolérances géométriques exigées ;
5. la butée axiale indépendante et la retenue de l'axe ;
6. la lubrification, les joints, la procédure presse et le remplacement en maintenance ;
7. la compatibilité avec les 9 galets, les deux flasques, les moyeux, les pièces sous caisse et les outils de montage sur toute la plage de mouvement.

Après ces choix, la CAO devra contenir les vraies coupelles, pistes, bossages, butées et retenues, puis être auditée en collision et en accessibilité. Ensuite seulement, un calcul de durée de vie et une FEA de contact/support pourront être instruits avec les charges réelles. Aucun essai physique n'est inclus ici.

ROB-02 et MOB-01 restent BLOCKED. Aucun roulement, matériau, ajustement, charge admissible, fabrication, levage ou fonctionnement chargé n'est autorisé.

## 7. Artefacts et sources catalogue

- Audit : simulation/experiments/mechanical-design/audit_compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.py
- Rapport JSON : simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.json
- Sensibilités CSV : simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.csv
- Tests : tests/test_mecanum_inboard_bearing_catalog_compatibility_v1.py

Sources fabricant consultées le 30 décembre 2026 :

- EZO/Kitanihon Seiki, MR128ZZ : https://www.ezo-brg.co.jp/english/product/spec.php?eid=00829
- Schaeffler, INA HK0808 : https://cdn.mscdirect.com/global/images/ProductDataSheet/pds_sku_1660608_technicaldatasheet_technicalspecifications_spec.pdf
- Schaeffler, INA HK0810 : https://medias-at.schaeffler.com/en/p/pdf/381626?timezone=America%2FLos_Angeles&unit=Metric
- Schaeffler, règles de conception des coupelles à aiguilles : https://medias.schaeffler.com.au/en/knowledge-center/rolling-bearings/drawn-cup-needle-roller-bearings
- SKF, 608 : https://www.skf.com/ca/fr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-608
