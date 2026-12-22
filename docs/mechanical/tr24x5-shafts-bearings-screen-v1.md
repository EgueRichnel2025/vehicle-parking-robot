# TR24×5 — Arbres, réactions de paliers et flexion-torsion

**Statut : criblage analytique préliminaire. Pas de sélection de roulement, pas de libération d'arbre.**

## 1. Données reprises des études antérieures

Le modèle reprend le couple provisoire de 3,423 N·m par vis, le couple total d'entrée de 6,846 N·m et l'effort axial de vis estimé à 1 403,9 N par vis. Le candidat de renvoi conique m=2,5 / z=20 fournit, au couple de base, Ft=136,92 N, Fr=Fa=35,24 N. L'effort transversal résultant utilisé pour la flexion vaut √(Ft²+Fr²)=141,38 N.

Ces valeurs dérivent d'hypothèses encore non confirmées sur le véhicule (1 600 kg), le transfert de charge, les frottements, la géométrie TR24×5 et les marges précédentes.

## 2. Arbre transversal — cas illustratif

La CAO audite une branche de 220 mm entre le renvoi central et le renvoi latéral, mais ne définit aucun siège de roulement dans les boîtiers. Pour réaliser un premier calcul, on pose explicitement un entraxe de paliers de 40 mm et un porte-à-faux de denture de 15 mm.

Pour une charge ponctuelle sur porte-à-faux e :
- réaction au palier proche : F(L+e)/L ;
- réaction au palier éloigné : Fe/L, de sens opposé ;
- moment maximal au support proche : Fe.

Au cas nominal, les réactions radiales valent environ 194,4 N et 53,0 N ; le moment de flexion vaut 2,12 N·m. Le balayage du script couvre des entraxes de 30 à 60 mm et des porte-à-faux de 10 à 20 mm.

Il ne s'agit pas encore d'une implantation approuvée : les cotes 40/15 mm sont des hypothèses de sensibilité.

## 3. Arbre de vis TR24×5

Les enveloppes CAO montrent deux supports radiaux centrés à y=-240 et +240 mm, soit 480 mm entre appuis. Le boîtier de renvoi est centré à y=-290 mm ; le calcul utilise donc un porte-à-faux de 50 mm jusqu'au point d'application de l'effort de denture. Cette cote est déduite de centres d'enveloppes, pas d'un dessin de fabrication.

Avec le même effort transversal de denture :
- réaction radiale au palier côté entraînement : environ 156,1 N ;
- réaction au palier opposé : environ 14,7 N ;
- moment au support côté entraînement : environ 7,07 N·m.

Le palier fixe côté entraînement doit également reprendre l'effort axial de vis. En ajoutant de façon conservatrice la composante axiale du renvoi conique dans le même sens, le cas axial de calcul atteint environ 1 439 N. Un arrangement conceptuel cohérent est un support localisant bidirectionnel à l'entraînement (paire de roulements à contact oblique ou rouleaux coniques à étudier) et un support radial flottant à l'autre extrémité. Le choix exact dépendra du sens de poussée, du montage et du catalogue.

Le contrôle de contrainte combine axialité, flexion et torsion sur un diamètre égal au diamètre de fond théorique de 18,5 mm. Cela ne prouve pas que le journal usiné ou l'extrémité de vis possède cette section.

## 4. Arbre d'entrée longitudinal

La longueur CAO auditée est de 181,4 mm. Le calcul disponible ne fournit que la torsion sous le couple total de 6,846 N·m. Les efforts du renvoi central et ses sièges de paliers ne sont pas définis ; aucune flexion ni réaction de palier n'est donc inventée.

## 5. Fichiers de résultats

- simulation/results/tr24x5_shafts_bearings_v1/tr24x5_shafts_bearings_v1.json
- cross_shaft_support_sensitivity.csv
- cross_shaft_diameter_sweep.csv
- input_shaft_torsion_sweep.csv

Script : simulation/experiments/mechanical-design/screen_tr24x5_shafts_bearings_v1.py

## 6. Ce qui reste nécessaire avant le choix des roulements

1. Dessiner les arbres étagés avec portées, épaulements, clavettes/cannelures et positions exactes des dentures.
2. Fixer les appuis du renvoi central et des deux renvois latéraux ; confirmer l'orientation des efforts axiaux.
3. Choisir la famille de roulements, l'arrangement fixe/flottant, les ajustements, le jeu ou la précharge et les joints.
4. Calculer les charges équivalentes dynamiques et statiques selon le catalogue du fabricant, puis la durée de vie L10 avec le régime, le cycle et la contamination réels.
5. Vérifier fatigue, concentrations de contraintes, déformation et alignement des dentures, montage, lubrification et température.

Aucun calcul de durée de vie L10 n'est donné ici : il manque une référence de roulement, les facteurs X/Y, le régime, le cycle de service et le contexte de lubrification. Les valeurs 40/15 mm (arbre transversal) sont paramétriques ; les valeurs 480/50 mm (vis) restent des interprétations d'enveloppes conceptuelles. Aucune capacité de levage réelle ni aptitude à la fabrication n'est établie.
