# TR24×5 — écran structurel préliminaire du portique V3

**Statut :** PRELIMINARY_3D_SPACE_FRAME_SCREEN_WITH_RIGID_OFFSETS_NO_STRUCTURAL_RELEASE  
**Géométrie source :** cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/  
**Date :** 23 décembre 2026

## Géométrie reprise du CAD V3

- Centres des longerons : Y = −300 et +300 mm.
- Enveloppe visuelle des longerons et traverses de base : 80 × 50 mm.
- Portée physique transversale de base : 680 mm, de Y = −340 à +340 mm.
- Les quatre références d'appui au sol restent à (X,Y,Z) = (±470, ±300, 5) mm.
- Le modèle utilise un déport rigide de 40 mm aux extrémités des traverses de base pour relier les nœuds d'appui aux axes physiques des membres.

Le modèle V3 reprend les géométries de crosshead et de colonnes de l'écran V2. Il compare trois profils de base, dont RHS 80×50×4 ; aucun profil n'est sélectionné.

## Écran du cadre

Le balayage comprend 486 cas : 3 profils de crosshead × 3 profils de colonnes × 3 profils de base × 2 conditions idéalisées d'appui × 3 excentricités X, avec facteurs de sensibilité de charge intégrés au balayage.

Pour le cas de charge de service historique de 7 063,2 N :
- cas critique de l'enveloppe nominale : RHS 80×60×4 au crosshead, SHS 60×60×4 aux colonnes et RHS 80×50×4 à la base ;
- contrainte nominale maximale du balayage : 63,40 MPa ;
- déplacement maximal du point de charge : 0,746 mm ;
- résidus globaux maximaux : 3,46×10⁻¹⁰ N et 5,64×10⁻¹¹ N·m.

Ces valeurs proviennent d'un modèle linéaire 3D à éléments poutres Euler-Bernoulli avec assemblages parfaitement rigides. Elles ne constituent pas une vérification locale des profils, assemblages ou plaques.

## Poids propre des seuls membres tubulaires

Le balayage du poids propre couvre 162 cas (27 combinaisons de profils × 2 conditions d'appui × 3 excentricités X), avec une masse volumique supposée de 7 850 kg/m³ :

- masse théorique des seuls membres : 49,23 à 81,56 kg ;
- poids propre correspondant : 482,7 à 799,8 N ;
- réactions verticales combinées aux quatre références d'appui : 1 422,0 à 2 448,1 N selon le cas.

Le modèle inclut les tubes droits du crosshead, des colonnes et de la base. Il exclut les platines, raidisseurs, soudures, boulons, ancrages, motorisation, vis, chariot, instrumentation, accessoires, montages d'essai et véhicule.

## Réactions aux quatre appuis

Les 162 cas produisent 648 enregistrements d'appui. Les quatre vecteurs de réaction simultanés sont conservés par cas ; les extrêmes indépendants ne doivent pas être additionnés pour fabriquer un cas fictif.

- erreur verticale maximale d'équilibre : 2,82×10⁻¹¹ N ;
- résidu global maximal en force : 2,03×10⁻¹⁰ N ;
- résidu global maximal en moment : 2,61×10⁻¹¹ N·m.

## Limites et décision

La force de 7 063,2 N est uniquement la référence historique correspondant à 720 kg ; ce n'est ni une capacité nominale approuvée ni une charge d'essai autorisée. Les propriétés de matériau restent des hypothèses de comparaison. Le modèle ne traite pas la flexibilité des plaques, les concentrations locales, le flambement local/distorsionnel, les assemblages soudés/boulonnés, les ancrages, le béton, le contact, la fatigue, les effets dynamiques ou la stabilité réglementaire.

La réservation locale de la plaque V3 laisse une épaisseur géométrique nominale de 13,9 mm ; sa résistance et sa rigidité ne sont pas vérifiées par le présent modèle de cadre.

**Décision : ne pas libérer pour fabrication ou chargement.** Les prochaines étapes sont le dimensionnement des assemblages et platines, l'étude locale coque/solide de la plaque avec la réservation, la conception et vérification des ancrages et du support béton, puis la mise à jour avec les masses réelles des composants et accessoires.
