# Compact V2 — pré-écran géométrique de la transition de mortaise Mecanum D2/P0

**Date :** 28 décembre 2026  
**Statut :** `GEOMETRY_ONLY_SUPPORT_TRADEOFF_SCREEN_NOT_STRUCTURAL`  
**Disposition :** variante D2 de transition 0,190 mm identifiée comme premier niveau exploré qui supprime les échantillons de pénétration au seuil de 0,25 µm ; aucune cote n'est sélectionnée ou libérée.

## 1. Objet et distinction de vocabulaire

Le paramètre balayé dans l'audit précédent n'est pas la profondeur du chanfrein d'entrée visible de la mortaise. Cette dernière reste **0,175 mm** avec une bouche maximale inchangée de **5,65 × 3,65 mm**. Le paramètre `MOUTH_RELIEF_DEPTH_MM` du générateur dimensionnel règle ici le début du remplissage annulaire qui fait passer la mortaise historique **5,30 × 3,30 mm** à la mortaise D2 **5,15 × 3,15 mm**. Son début effectif vaut `paramètre + 0,001 mm` en raison du recouvrement de jonction du booléen.

Le but est de mesurer ce que le niveau 0,190 mm coûte à la géométrie de support latéral, au volume de matière et à l'épaisseur résiduelle de la plaque. Les quatre gabarits D2/P0 sont reconstruits sur des copies Blender en mémoire ; le fichier source `.blend` n'est ni modifié ni sauvegardé.

## 2. Vérification dimensionnelle réelle des variantes

Pour les 36 sites des quatre gabarits, des rayons radiaux et tangentiels ont été lancés aux profondeurs locales `q = 0,050; 0,180; 0,185; 0,190; 0,195; 0,200; 0,600 mm`. Les quatre variantes de chaque niveau restent des solides uniques fermés/manifold. Les rayons de vérification de dimension et de fond sont tous passés ; l'erreur maximale de dimension mesurée reste inférieure à **0,000004 mm**, bien en dessous de la tolérance de vérification géométrique du script (**0,005 mm**).

Pour la variante de paramètre **0,190 mm** (début effectif `q = 0,191 mm`) :

- à `q = 0,050 mm`, la bouche reste à **5,65 × 3,65 mm** ;
- à `q = 0,180–0,190 mm`, le logement conserve temporairement **5,30 × 3,30 mm** ;
- à `q ≥ 0,195 mm`, le logement est revenu à **5,15 × 3,15 mm** ;
- la profondeur principale vérifiée reste **1,10 mm** ; avec une plaque de référence de 3,00 mm, le fond résiduel nominal reste **1,90 mm**.

La géométrie des parois droites profondes demeure donc à **jeu nominal nul** avec la clé D2 de même dimension. La transition ne crée pas de jeu dimensionnel sur les 0,909 mm de paroi droite restants après `q = 0,191 mm`.

## 3. Coût géométrique sur la surface latérale de portée

Le périmètre du logement droit D2 vaut `2 × (5,15 + 3,15) = 16,60 mm`. L'aire géométrique potentiellement disponible sur ses quatre parois droites est estimée par ce périmètre multiplié par la profondeur d'engagement sous le début du remplissage. Ce chiffre est une **surface potentiellement porteuse**, et non une surface réellement en contact sous charge.

| Paramètre du remplissage (mm) | Début effectif `q` (mm) | Engagement droit (mm) | Surface par clé (mm²) | Perte vs référence (%) | Volume plaque Δ par plaque à 9 clés (mm³) |
|---:|---:|---:|---:|---:|---:|
| 0,175 | 0,176 | 0,924 | 15,3384 | 0,000 | 0,000000 |
| 0,180 | 0,181 | 0,919 | 15,2554 | 0,541 | −0,057051 |
| 0,185 | 0,186 | 0,914 | 15,1724 | 1,082 | −0,114081 |
| **0,190** | **0,191** | **0,909** | **15,0894** | **1,623** | **−0,171111** |
| 0,1935 | 0,1945 | 0,9055 | 15,0313 | 2,002 | −0,211036 |

Au niveau 0,190 mm, la perte calculée est **0,249 mm² par clé**, soit **35,856 mm²** sur 144 clés. Le volume supplémentaire de cavité mesuré par différence des volumes BMesh est d'environ **0,171111 mm³ par plaque à neuf clés**, soit **2,738 mm³** pour les 16 plaques. Cela concorde avec la différence analytique des rectangles `5,30 × 3,30` et `5,15 × 3,15` sur la profondeur additionnelle de 0,015 mm.

Ces pertes sont petites dans le modèle géométrique, mais ne sont pas assimilées à une perte de capacité mécanique de même pourcentage : l'aire réellement sollicitée dépend du jeu, des déformations, du partage de charge entre clés et des conditions de contact.

## 4. Paroi et fond résiduels

Le contrôle a été répété dans la couronne de bouche **5,65 × 3,65 mm**, hors mortaise historique **5,30 × 3,30 mm**, au pas de **0,025 mm**. Sur les 36 sites géométriques uniques des quatre gabarits, chaque variante a produit **180 432 échantillons** :

- épaisseur résiduelle minimale mesurée : **0,258836 mm** (arrondie **0,2588 mm**) ;
- surface opposée manquante : **0** ;
- échantillons sous le seuil exploratoire de 0,15 mm : **0** ;
- rayons de fond de mortaise validés : tous les sites, profondeur **1,10 mm**.

Les quatre maillages de plaques restent fermés/manifold à chaque transition testée. Les dimensions de la bouche, le contour radial/tangentiel maximum et les ouvertures en plan ne sont pas agrandis par le changement de transition ; les écrans antérieurs de jeu aux contre-alésages et de ligaments restent des résultats géométriques distincts, pas des validations mécaniques.

## 5. Ce que ce pré-écran permet — et ne permet pas — de conclure

La variante 0,190 mm est le premier niveau discret du balayage qui élimine les échantillons d'interférence confirmés au seuil de 0,25 µm. Elle laisse environ **3,1 µm** entre le début de transition effectif `q = 0,191 mm` et le maximum axial échantillonné de pénétration `q ≈ 0,1879 mm`. Cette marge est numérique et géométrique uniquement ; elle n'absorbe aucune tolérance de fabrication ou d'assemblage.

Le coût calculé de 1,623 % concerne une surface géométrique potentiellement porteuse, pas la capacité réelle. Aucun matériau ni état métallurgique n'est qualifié, aucun couple moteur/effort de clé ou partage de charge entre les neuf clés n'est fourni, et aucune pression de contact, contrainte, concentration de contrainte, fatigue ou FEA n'a été calculée. La fermeture manifold et les rayons de paroi ne prouvent pas la résistance.

Le point de vigilance principal reste le **jeu nominal nul** sur la section droite profonde. Le contrôle D1 à 0,05 mm par côté est un état séparé ; il ne transforme pas le D2 zéro-jeu en ajustement tolérancé. Il faut encore un empilage dimensionnel combiné mâle/femelle, position, orientation et procédé, ainsi que des données matière et de charge, avant toute analyse de capacité.

**Disposition :** conserver 0,190 mm comme niveau de sensibilité géométrique à réexaminer, pas comme correction sélectionnée. Ne pas modifier la scène candidate, ne pas déclarer la tenue mécanique, ne pas autoriser la fabrication ni l'opération chargée. `ROB-02` reste **BLOCKED**.

## 6. Artefacts

- Script : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_transition_mechanical_geometry_v1.py`
- Résultat : `simulation/results/compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json`
- Tests : `tests/test_mecanum_relief_transition_mechanical_geometry_v1.py`
- Balayage causal complémentaire : `simulation/results/compact_v2_mecanum_relief_depth_vtk_sweep_v1.json`
- Validation indépendante de la scène R0,175 : `simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json`
