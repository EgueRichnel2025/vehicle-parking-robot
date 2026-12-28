# Compact V2 — reconstruction du chemin d’efforts de la roue Mecanum

**Date :** 28 décembre 2026  
**Statut :** `MECANUM_WHEEL_LOAD_PATH_RECONSTRUCTED_WITH_OPEN_INTERFACES_NOT_STRUCTURAL`  
**Décision :** le chemin géométrique peut être suivi de la bande de roulement jusqu’au monobloc araignée, mais il n’est pas fermé mécaniquement côté entraînement/arbre, roulements, retenue axiale et liaison des supports inboard. Aucune FEA de résistance n’est encore justifiée.

## 1. Périmètre et méthode

L’audit rouvre la scène Blender sauvegardée :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

Il inventorie les pièces, lit leurs métadonnées, mesure les enveloppes radiales sur les maillages, recalcule le recouvrement projeté entre les faces de base des 16 couples flasque–monobloc, et relie ces géométries aux réactions de roue déjà présentes dans les rapports de simulation.

Le calcul de recouvrement a été adapté à la géométrie v3 : les clés mâles dépassent de 1 mm au-delà de la face de base du monobloc. L’audit planaire plus ancien choisissait l’extrémité de ces clés comme plan de référence ; il sélectionnait donc le mauvais plan sur cette scène. Le présent audit identifie la face de base coplanaire à la face intérieure de la flasque, puis réutilise le même découpage triangulaire et le même clipping convexe. Aucune scène n’a été modifiée ni sauvegardée.

**Limite fondamentale :** toutes les familles d’objets de cette scène portent des métadonnées de packaging/étude et `physical_component = false` lorsqu’elles sont renseignées. Les liens de parenté Blender sont des hiérarchies de transformation, pas des assemblages vissés, soudés, emmanchés ou préchargés.

## 2. Inventaire réel de la scène v3

| Famille | Quantité | Lecture mécanique |
|---|---:|---|
| Rouleaux Mecanum | 72 | 9 par roue sur 8 roues ; barillets creux proxy |
| Axes de rouleaux | 72 | Ø7,8885 × 30,4932 mm ; retenue axiale non définie |
| Enveloppes de cartouche inboard | 144 | 2 par rouleau ; Ø12 × 2 mm ; pas de roulement sélectionné |
| Entretoises axiales inboard | 144 | Manchons coniques d’environ 6,491 mm ; support non qualifié |
| Monoblocs araignée | 16 | Deux par roue ; solides fusionnés de géométrie uniquement |
| Flasques latérales | 16 | Deux par roue ; épaisseur 3 mm |
| Enveloppes de vis M3 et écrous captifs | 144 + 144 | Géométrie de passage/serrage ; hardware, grade et précharge non choisis |
| Anneaux de moyeu de référence | 8 | Références cachées ; accouplement au shaft non défini |

La scène décrit huit groupes de roues. Tous les éléments examinés restent des objets proxy ; les 144 enveloppes de cartouche ne doivent pas être comptées comme 144 roulements réels installés.

## 3. Chaîne d’efforts reconstruite

Pour les réactions verticales et les efforts de contact, le chemin visé est :

`Sol → bande de roulement du rouleau → alésage du rouleau → axe de rouleau → deux cartouches de support → entretoises coniques → flasque latérale → clés de cisaillement + assemblage M3 → monobloc araignée → moyeu/arbre d’entraînement → paliers moteur/châssis`

Le couple moteur suit cette même chaîne dans le sens inverse jusqu’aux rouleaux et au contact sol. Chaque segment n’a cependant pas le même niveau de définition :

| Segment | État établi dans la scène | État mécanique restant à définir |
|---|---|---|
| Sol → rouleau | Enveloppes radiales compatibles dans la scène v3 | Patch de contact, friction, déformation, partage des rouleaux et réaction réelle non mesurés |
| Rouleau → axe | Alésage Ø8,0885 mm autour d’un axe Ø7,8885 mm | Palier lisse ou roulement du rouleau, pression de journal, lubrification et usure non définis |
| Axe → cartouches | Deux positions d’appui, à ±14,2466 mm ; portée 28,4932 mm | Cartouche seulement enveloppe pleine, sans races, éléments roulants, matériau ni rating |
| Cartouche → entretoise | Enveloppes géométriques voisines | Siège, ajustement et retenue de la bague extérieure non spécifiés |
| Entretoise → flasque | Contact nominal à la face intérieure | Aucune liaison physique ou intégration résistante n’est définie ; épaisseur locale très mince |
| Flasque → monobloc | Face de base coplanaire, clés mâles/femelles et enveloppes M3 présentes | Précharge, couple de serrage, tolérances, partage entre clés et capacité de matage/flexion non calculés |
| Monobloc → moyeu/arbre | Anneau araignée géométrique et anneau de moyeu de référence présents | Aucun clavetage, cannelure, boulonnage, frettage ou serrage d’arbre défini |
| Roue → châssis | Aucun support de palier moteur/châssis identifié dans cette scène | Réactions de palier, fixation moteur/réducteur et reprise par le châssis manquantes |

Deux retenues distinctes sont absentes : la retenue axiale des axes de rouleaux et la retenue axiale des cartouches. L’objet de moyeu est également annoté sans transfert de couple vers l’arbre ni retenue vers la roue.

## 4. Géométrie mesurée dans la scène actuelle

### 4.1 Enveloppes radiales

| Enveloppe | Rayon radial maximum moyen mesuré |
|---|---:|
| Rouleaux | 44,2632 mm |
| Monobloc araignée | 43,8801 mm |
| Flasque latérale | 43,7000 mm |

Le jeu radial nominal de maillage est donc d’environ **0,5632 mm** entre rouleau et flasque, et **0,3831 mm** entre rouleau et monobloc. C’est une compatibilité d’enveloppes nominales ; elle n’inclut ni tolérances, ni faux-rond, ni déflexion sous charge, ni patch de contact réel.

Le rayon cinématique partagé dans le modèle logiciel vaut 44,2 mm, soit **0,0632 mm de moins** que l’extension radiale maximale mesurée sur la scène v3. Cette différence doit être réconciliée dans les constantes partagées avant de considérer la traction simulée comme alignée avec la géométrie courante.

### 4.2 Écart de version du contrôle de contact

Le rapport `compact_v2_mecanum_contact_geometry_v1.json` décrit une flasque de rayon 47 mm (Ø94 mm), plus grande que son enveloppe de roulement de 44,2 mm. Il conclut à une saillie radiale de 2,8 mm. Cette géométrie ne correspond pas à la scène v3 courante, dont le rayon mesuré de flasque est 43,7000 mm.

**Décision de traçabilité :** ne pas réutiliser la saillie de 2,8 mm comme résultat sur la scène v3. L’ancien rapport et les constantes du modèle logiciel doivent être rattachés explicitement à leurs révisions géométriques respectives.

## 5. Axe, cartouches et supports inboard

| Élément | Valeur courante |
|---|---:|
| Longueur axiale du rouleau | 25,9932 mm |
| Alésage du rouleau | Ø8,0885 mm |
| Axe de rouleau | Ø7,8885 × 30,4932 mm |
| Jeu diamétral axe/alésage | 0,2000 mm |
| Cartouches par rouleau | 2 |
| Enveloppe cartouche | Ø12 × 2 mm ; alésage Ø8,0885 mm |
| Stations d’appui | ±14,2466 mm |
| Portée entre appuis | 28,4932 mm |
| Écart cartouche/fin de rouleau | 0,25 mm par côté |
| Dépassement nominal de l’axe au-delà des centres de support | 1,00 mm par côté |

La cartouche est un volume annulaire proxy, pas un roulement à billes ou à rouleaux : aucune piste, aucun élément roulant, aucune cage, aucun joint, aucune lubrification, aucun jeu interne et aucune durée de vie ne sont définis.

L’entretoise conique va d’un diamètre extérieur de 12 mm côté cartouche à 10 mm côté flasque, avec un alésage de 8,0885 mm et une longueur axiale d’environ 6,491 mm. Son épaisseur radiale minimale mesurée à l’extrémité tronquée est seulement **0,2883 mm**. Elle se termine nominalement sur la face intérieure de la flasque, mais aucun assemblage physique ou calcul de flexion de cette languette n’est donné.

## 6. Réactions de support : sensibilité seulement

La base de charge amont est le modèle véhicule synthétique de 1 268,5 kg, avec 60 % de charge statique sur l’essieu avant et un CG supposé à 0,55 m. Il produit les réactions suivantes par roue Mecanum :

- avant : **1 865,96 N** ;
- arrière : **1 243,97 N**.

Ce ne sont pas des mesures de roues réelles. Les nombres de rouleaux portant simultanément le sol (1, 2 ou 4) et les multiplicateurs dynamiques (1,0 ; 1,5 ; 2,0) sont des axes de sensibilité seulement.

Dans un modèle de poutre simplement appuyée, à charge centrée uniformément répartie sur la longueur du rouleau, les deux cartouches portent chacune la moitié de la charge du rouleau. Exemples à facteur dynamique 1,0 :

| Essieu | Rouleaux supposés partager la charge | Charge par rouleau (N) | Réaction par cartouche (N) | Flexion nominale de l’axe Ø7,8885 mm, charge uniforme (MPa) | Borne ponctuelle centrale (MPa) |
|---|---:|---:|---:|---:|---:|
| Avant | 1 | 1 865,96 | 932,98 | 150,0 | 275,8 |
| Avant | 2 | 932,98 | 466,49 | 75,0 | 137,9 |
| Avant | 4 | 466,49 | 233,25 | 37,5 | 68,95 |
| Arrière | 1 | 1 243,97 | 621,99 | 100,0 | 183,9 |
| Arrière | 2 | 621,99 | 310,99 | 50,0 | 91,93 |
| Arrière | 4 | 310,99 | 155,50 | 25,0 | 45,97 |

Point de vigilance : le Ø7,8885 mm est dimensionné dans l’étude de support à environ **150 MPa** pour le cas avant à un rouleau portant toute la charge, avec une répartition uniforme sur la longueur du rouleau. Pour la même charge, la borne de charge ponctuelle centrale donne environ **275,8 MPa**. À multiplicateur 2,0, ces deux valeurs deviennent environ 300 MPa et 551,6 MPa.

Cette différence montre que le diamètre ne peut pas être accepté sans connaître la distribution réelle du contact rouleau–sol. Ces contraintes sont des résultats élémentaires de poutre, pas des contraintes locales FEA, des admissibles matière ou des preuves de résistance. Les réactions de cartouche ne constituent pas non plus un dimensionnement de roulement : il manque vitesses, durée de service, charges axiales, ratings statiques/dynamiques et conditions de lubrification.

## 7. Interface flasque–monobloc : recouvrement recalculé

Le recouvrement a été recalculé sur les faces de base réellement coplanaires dans la scène v3. Le plan choisi est la face de base du monobloc, en retrait de 1 mm par rapport à l’extrémité des clés mâles.

| Mesure sur 16 interfaces | Résultat |
|---|---:|
| Écart maximal entre plans de contact | 0,0000 mm à la précision affichée (max numérique < 0,000003 mm) |
| Recouvrement projeté moyen | **1 578,045 mm²** |
| Fraction de la face de base du monobloc couverte | **93,75 %** |
| Zone projetée non recouverte | environ **105,25 mm²** par interface |
| Triangles de monobloc entièrement non recouverts | 128 sur 16 interfaces |

Cette mesure est un recouvrement projeté de maillages, pas une aire réellement comprimée. Elle ne fournit ni pression, ni charge de friction, ni capacité des vis, ni contrainte de flexion de la flasque.

La scène sauvegardée contient neuf clés de **5 × 3 × 1 mm** par interface, avec rayon de congé de racine R0,175 mm, et neuf enveloppes M3 par interface. La mortaise sauvegardée mesure 5,3 × 3,3 mm, avec 0,15 mm de jeu latéral par côté. Le calcul D2 à jeu latéral nul (5,15 × 3,15 mm, projection 1,10 mm) demeure une transformation de coupon en mémoire : **il n’a pas été enregistré dans la scène v3**.

Les clés créent un chemin positif de cisaillement/anti-rotation après consommation du jeu. Le nombre de clés qui s’engagent réellement, le matage des flancs, la flexion locale de la racine et la résistance de la mortaise ne sont pas validés. Le groupe M3 n’a ni grade sélectionné, ni précharge, ni couple de serrage, ni partage d’effort démontré.

## 8. Moyeu et entraînement : rupture de continuité mécanique

Le monobloc contient une couronne araignée d’enveloppe radiale intérieure 19,6 mm et extérieure 22,5 mm. La scène conserve aussi huit anneaux `WHEEL_HUB_RING` cachés, de diamètre extérieur 38 mm, alésage 22,2 mm et largeur axiale 8 mm. Leur jeu diamétral de 0,2 mm autour d’un shaft Ø22 mm est une sensibilité d’encombrement uniquement.

Les métadonnées de l’anneau indiquent explicitement :
- `hub_to_shaft_torque_transfer_defined = false` ;
- `hub_to_wheel_retention_defined = false`.

Aucune clavette, cannelure, vis transversale, moyeu de serrage, frettage ou autre liaison n’est spécifiée. Il manque aussi les paliers d’arbre, leur entraxe, leur précharge, leur retenue axiale et les attaches au support moteur/châssis. Le chemin du couple moteur n’est donc pas fermé.

## 9. Liaisons manquantes avant la FEA

1. **Palier de rouleau :** choisir une solution réelle (bague lisse ou roulement), ses dimensions, ses ajustements, sa lubrification et sa durée de vie.
2. **Cartouche inboard :** définir races, retenue intérieure/extérieure, joints, jeu/précharge, charge radiale/axiale, vitesse et durée de vie.
3. **Axe :** retenir axialement les 72 axes et définir la façon dont ils reprennent les composantes axiales de la réaction de contact.
4. **Entretoise :** spécifier sa liaison et son appui sur flasque ; revoir le voile résiduel de 0,288 mm et calculer flexion/matage.
5. **Flasque–monobloc :** définir M3 et précharge, rôle précis des clés, tolérances et séquence de mise en appui ; calculer matage, cisaillement, arrachement et flexion.
6. **Monobloc–arbre :** définir un accouplement positif de couple et la retenue axiale du moyeu.
7. **Arbre–châssis :** positionner et choisir les paliers moteur, les supports et la fixation au châssis.
8. **Charges :** mesurer les charges par roue, résoudre les résultantes des contacts de rouleaux, confirmer la répartition de charge entre rouleaux, et définir couple moteur/limites/impacts.
9. **Matières :** spécifier nuance, état, procédé, certificats, admissibles de matage/cisaillement et données fatigue pour chaque pièce.

Après seulement, construire une FEA 3D de contact non linéaire du modèle exact, avec jeux/tolérances, contacts séquentiels, matériaux certifiés et convergence de maillage, puis corréler par un essai instrumenté.

## 10. Décision ROB-02

Le chemin d’efforts est documenté comme hypothèse d’architecture et non comme assemblage physique validé. Les principales discontinuités sont le palier/retention d’axe, la liaison cartouche–entretoise–flasque, l’accouplement monobloc–arbre et les réactions vers le châssis. Le désaccord de révision entre l’ancien rapport de contact et la géométrie v3 doit également être résolu.

**ROB-02 reste `BLOCKED`.** Aucun roulement, matériau, diamètre d’axe, accouplement, charge admissible, FEA, essai de preuve, mouvement chargé ou fabrication n’est autorisé par ce dossier.

## 11. Artefacts

- Script : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_physical_load_path_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_physical_load_path_v1.json`
- Tests : `tests/test_mecanum_physical_load_path_v1.py`
- Scène auditée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`
- Calcul de demande D2 : `simulation/results/compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json`
- Sensibilité de support/pin : `simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json`

Reproduction :

```bash
blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_physical_load_path_v1.py
python3 -m pytest -q tests/test_mecanum_physical_load_path_v1.py
```

## Addendum — correction d'inventaire arbre de sortie (28 décembre 2026)

L'audit v1 ci-dessus n'avait pas inventorié les objets `CONTINUOUS_OUTPUT_SHAFT`. Une vérification dédiée de la même scène v3 confirme désormais **huit arbres continus proxy Ø22 × 98 mm**, un par coin moteur, avec un emboîtement axial nominal de **8 mm** dans les huit anneaux de moyeu cachés. Il ne faut donc pas interpréter l'état antérieur comme une absence de géométrie d'arbre.

Cette correction ne ferme pas le chemin d'efforts : le moyeu garde environ 0,20 mm de jeu diamétral autour de l'arbre ; aucune clavette, cannelure ou liaison de serrage n'est définie. Le moyeu est également séparé de la couronne du monobloc d'environ 0,60 mm radialement et 0,371 mm axialement. Enfin, les 13 mm d'insertion côté motoréducteur entrent dans un simple volume d'enveloppe, pas dans une sortie de réducteur réelle documentée.

Voir l'étude dédiée `compact-v2-mecanum-output-hub-coupling-study-v1.md` et le rapport `simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json`. Ils complètent et corrigent l'inventaire de la chaîne d'efforts ; les autorisations restent toutes fermées.
