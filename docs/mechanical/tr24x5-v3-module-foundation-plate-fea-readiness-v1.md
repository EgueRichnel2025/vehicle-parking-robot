# TR24×5 V3 — préparation de l'étude locale de la plaque module

**Statut :** `BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS`  
**Objet :** plaque de fondation du module double vis, avec réservation locale du réducteur.

## Géométrie connue issue du CAD V3

- Plaque enveloppe : 790 × 680 × 20 mm ; limites X = −395…+395, Y = −340…+340, Z = 76…96 mm.
- Réservation ouverte au bord X positif : X = 294…396, Y = −45…+45, Z = 89,9…96,1 mm.
- Épaisseur locale résiduelle nominale annoncée : 13,9 mm.
- Quatre entretoises 42 × 42 × 16 mm, centres (X,Y,Z) = (±355, ±300, 68) mm.

Ces valeurs décrivent l'enveloppe CAD. Elles ne définissent ni les tolérances de fabrication, ni les congés réels, ni la qualité des surfaces, ni les connexions.

## Pourquoi le calcul local n'est pas encore lancé

L'étude précédente du cadre V3 est un modèle poutre global. Elle ne calcule pas les contraintes de la plaque, les concentrations au fond de réservation, la flexion entre appuis, les efforts d'arrachement, le matage, le glissement ou les contraintes autour des fixations.

Le CAD ne spécifie pas encore les montages du réducteur, des paliers des vis, des supports d'arbre transversal, des cellules de charge et des piédestaux. Il ne contient pas les efforts et moments simultanés appliqués à chacun de ces points. Les attaches des quatre entretoises à la plaque et au cadre ne sont pas détaillées non plus.

Un modèle avec quatre encastrements arbitraires et une charge répartie inventée donnerait un résultat numérique, mais ne représenterait pas une structure démontrée. Aucun solveur local FEA n'a été exécuté.

## Porte de préparation

Le gabarit `simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json` recense 57 entrées requises. L'audit `simulation/experiments/mechanical-design/audit_tr24x5_v3_module_foundation_plate_fea_readiness_v1.py` vérifie ces entrées et bloque l'étude tant que les efforts, les connexions, le matériau et les conditions aux limites ne sont pas définis.

Résultat actualisé : 57/57 entrées requises manquantes. La porte n'autorise pas encore le calcul local. Même complète, elle n'autorise qu'une revue indépendante de la formulation du modèle avant lancement du solveur.

Le rapport expose également les constats géométriques du registre des interfaces : neuf empreintes de pieds, un dégagement plan minimal de 15 mm autour de la réservation du réducteur, deux interpénétrations de 80 × 680 × 15 mm entre pieds inférieurs visuels et traverses, ainsi qu'un écart de 11 mm entre ces pieds et le plan décoratif `STUDIO FLOOR`. Ces valeurs décrivent des enveloppes de CAO ; elles ne définissent aucun appui physique au sol.

Un audit de sensibilité séparé (`tr24x5-v3-base-foot-fitup-sensitivity-v1.md`) chiffre un simple décalage vertical diagnostic des enveloppes de pied : −15 mm donnerait une coïncidence nominale à Z = 10 mm, mais provoquerait 4 mm d'interpénétration avec le plan décoratif et laisserait les marqueurs 14,5 mm au-dessus de la face candidate. La CAO reste inchangée ; ce scénario n'est pas une définition de platine.

Le rapport sépare maintenant explicitement le recensement géométrique des définitions de liaison. Il suit 9 fiches pieds–plaque, 8 fiches de liaison des entretoises, 4 jonctions longeron–traverse, 2 jonctions traverse–montant, 2 jonctions traverse haute–montants et 2 fiches d'interface pied de base–bâti. Toutes ont encore leur méthode de connexion non définie. Les 6 interpénétrations des pieds de base restent des conflits d'enveloppes visuelles distincts des deux fiches d'interface ; elles ne sont pas comptées comme six liaisons. Les 4 marqueurs ne constituent pas des ancrages réels. Aucune section structurale n'est sélectionnée parmi les 9 enveloppes proxy recensées.

## Données à obtenir

1. Plans et détails de fixation du réducteur, des deux paliers de vis, des supports d'arbre, des cellules de charge et des piédestaux.
2. Wrenches (Fx, Fy, Fz, Mx, My, Mz) simultanés, référencés à leurs points physiques, pour les cas de charge gouvernants ; réactions du réducteur/moteur et des transmissions comprises.
3. Nuance et certificat matière de la plaque, entretoises et pièces de liaison.
4. Géométrie des quatre contacts, boulons/soudures, précharge, jeux, contact et rigidité réelle du cadre support.
5. Sections et matériaux certifiés du bâti, jonctions longeron–traverse, traverse–montant, interfaces des pieds inférieurs et chemin de charge physique jusqu'à la dalle/ancrage.
6. Procédé de découpe de la réservation, rayons d'angle, tolérances, états de surface et exigences de fatigue.
7. Choix justifié d'un modèle coque ou solide, non-linéarités, maillage local et critères de convergence.

## Décision

Ne pas déclarer la plaque résistante, ne pas sélectionner son épaisseur sur la seule base des 13,9 mm géométriques, et ne pas lancer une FEA avec des appuis ou charges fictifs. La capacité nominale, la charge d'essai et l'autorisation de fabrication restent non définies.
