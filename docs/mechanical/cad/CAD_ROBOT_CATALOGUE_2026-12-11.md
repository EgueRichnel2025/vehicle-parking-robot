<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Catalogue CAD — `cad/robot/`

**Snapshot : 11 décembre 2026**
**Portée :** inventaire, rattachement aux générateurs/rapports, structure glTF/STL et classement des versions. Audit non destructif : aucun modèle ni générateur n’a été supprimé ou modifié pendant cette passe.

## 1. Inventaire global

- 64 fichiers directement dans `cad/robot/` (17.07 Mio), hors cache Python.
- Extensions : `.csv` 3, `.gltf` 25, `.json` 21, `.py` 11, `.stl` 3, `[sans extension]` 1
- Cache séparé : `__pycache__/` présent, avec 5 fichiers `.pyc` générés. Ce n’est pas une source CAD.
- Modèles : 25 exports glTF VTK d’origine, 1 copie glTF standard pilote et 3 STL binaires.
- Générateurs locaux dans `cad/robot/` : 11 scripts Python; certains modèles de véhicule sont produits depuis `cad/vehicle/`.
- Rapports et paramètres : 21 JSON; données/tabulations : 3 CSV.

Le détail des 29 fichiers de géométrie (dimensions issues des bornes des attributs `POSITION`, tailles, empreintes SHA-256, générateur et rapport associés) est dans [`CAD_ROBOT_MODEL_INVENTORY_2026-12-11.csv`](CAD_ROBOT_MODEL_INVENTORY_2026-12-11.csv).

## 2. Catalogue par famille

### Robot unitaire / historique

- `parking_robot_axle_unit_v0.gltf` — Premier concept d’un robot unitaire sous roue. Générateur : `build_parking_robot_concept.py`. Rapport : `robot_generation_report_v0.json`. Concept historique; aucune preuve de capacité ou de compatibilité véhicule.

### Robot replié V1

- `parking_robot_retracted_v1.gltf` — Robot unitaire replié, enveloppe 900 × 460 × 110 mm. Générateur : `build_robot_retracted.py`. Rapport : `robot_retracted_validation_v1.json`. Passage véhicule explicitement non validé.

### Robot compact V2

- `parking_robot_compact_v2_deployed.gltf` — Robot compact en configuration déployée. Générateur : `build_robot_compact_v2.py`. Rapport : `robot_compact_v2_validation.json`. Variante d’état; garde ses limites d’hypothèses sous véhicule.
- `parking_robot_compact_v2_retracted.gltf` — Robot compact replié. Générateur : `build_robot_compact_v2.py`. Rapport : `robot_compact_v2_validation.json`. État replié; export STL compagnon.

### Intégration robot / véhicule

- `vehicle_parking_robot_compact_v2_clearance.gltf` — Scène de dégagement sous véhicule avec robot compact V2. Générateur : `build_robot_compact_v2.py`. Rapport : `robot_compact_v2_validation.json`. Contrôle AABB et références de composants hypothétiques; pas une preuve de passage.
- `vehicle_parking_robot_compact_v2_system.gltf` — Système véhicule avec robots compacts V2. Générateur : `build_robot_compact_v2.py`. Rapport : `robot_compact_v2_validation.json`. Intégration de concept.
- `vehicle_parking_robot_retracted_system_v1.gltf` — Deux robots repliés sous véhicule. Générateur : `build_robot_retracted.py`. Rapport : `robot_retracted_validation_v1.json`. Passage véhicule non validé.
- `vehicle_parking_robot_system_v0.gltf` — Système initial à deux robots sous véhicule. Générateur : `build_parking_robot_concept.py`. Rapport : `robot_generation_report_v0.json`. Concept historique.

### Module de levage roue

- `wheel_lift_module_deployed_v1.gltf` — Module en configuration déployée. Générateur : `build_tire_lift_mechanism_v1.py`. Rapport : `wheel_lift_mechanism_report_v1.json`. État cinématique/packaging; pas de preuve de résistance.
- `wheel_lift_module_exploded_v1.gltf` — Vue éclatée de la transmission. Générateur : `build_tire_lift_mechanism_v1.py`. Rapport : `wheel_lift_mechanism_report_v1.json`. Vue d’inspection/communication, pas un état assemblé.
- `wheel_lift_module_raised_v1.gltf` — Module en configuration levée. Générateur : `build_tire_lift_mechanism_v1.py`. Rapport : `wheel_lift_mechanism_report_v1.json`. État levé; à ne pas confondre avec déployé au sol.
- `wheel_lift_transmission_inspection_v1.gltf` — Vue d’inspection de la transmission. Générateur : `build_tire_lift_mechanism_v1.py`. Rapport : `wheel_lift_mechanism_report_v1.json`. Géométrie d’inspection pour le train de transmission.

### Levage sous roue / véhicule

- `vehicle_two_robot_tread_lift_system_v1.gltf` — Assemblage global de deux robots et du mécanisme de levage sous véhicule. Générateur : `build_tire_lift_mechanism_v1.py`. Rapport : `wheel_lift_mechanism_report_v1.json`. Assemblage le plus riche de ce dossier; cela ne vaut pas validation de résistance, de dynamique ou de passage réel.

### Transmission double écrou

- `double_nut_arm_linkage_v2.gltf` — Cinématique de liaison écrou-bras. Générateur : `build_double_nut_arm_linkage_v2.py`. Rapport : `double_nut_arm_linkage_v2_report.json`. Proxy visuel; pas de dimensionnement de résistance.
- `double_nut_deployment_transmission_v1.gltf` — Architecture initiale moteur + réducteur + courroie + vis opposée. Générateur : `build_double_nut_deployment_transmission_v1.py`. Rapport : `double_nut_deployment_transmission_v1_report.json`. Vis à pas 10 mm/rév. d’essai; architecture de concept.
- `double_nut_deployment_transmission_v2.gltf` — Révision du packaging et des appuis de vis. Générateur : `build_double_nut_deployment_transmission_v2.py`. Rapport : `double_nut_deployment_transmission_v2_report.json`. Vis à pas 10 mm/rév. d’essai; package détaillé mais couple et structure non dimensionnés.
- `double_nut_deployment_transmission_v3.gltf` — Révision avec vis type TR24x5 et pas d’essai 5 mm/rév. Générateur : `build_double_nut_deployment_transmission_v3.py`. Rapport : `double_nut_deployment_transmission_v3_report.json`. Version la plus récente de cette famille; fournisseur, couple et durée de vie à confirmer.

### Pivots de bras

- `arm_pivot_crossroller_v1.gltf` — Pivot à roulement croisé, écran de charge préliminaire. Générateur : `build_arm_pivot_crossroller_v1.py`. Rapport : `arm_pivot_crossroller_v1_report.json`. Concept préliminaire; integration_ready=false.
- `arm_pivot_support_frame_v2.gltf` — Cadre de support d’essieu à quatre pivots. Générateur : `build_arm_pivot_support_frame_v2.py`. Rapport : `arm_pivot_support_frame_v2_report.json`. 16 contrôles géométriques; integration_ready=false; pas de calcul structurel complet.

### Référence véhicule / soubassement

- `vehicle_underbody_clearance_scene_v0.gltf` — Scène d’enveloppes de dégagement sous caisse V0. Générateur : `build_underbody_clearance_envelope.py`. Rapport : `underbody_collision_report_v0.json`. Ancienne scène simplifiée; garder pour historique comparatif.
- `vehicle_underbody_components_v1.gltf` — Scène de composants sous caisse V1. Générateur : `build_underbody_component_scene_v1.py`. Rapport : `underbody_component_collision_report_v1.json`. 25 composants; positions et sections modélisées par hypothèses.
- `vehicle_underbody_components_v1_1.gltf` — V1.1 avec style visuel de fitment OEM. Générateur : `build_underbody_component_scene_v1.py`. Rapport : `underbody_component_collision_report_v1_1.json`. Géométrie identique à V1; matériaux révisés. AlphaMode manquant: transparence non garantie.

### Référence véhicule / échappement

- `vehicle_exhaust_conservative_union_v1.gltf` — Enveloppe conservative combinant variantes d’échappement. Générateur : `build_exhaust_option_variants.py`. Rapport : `exhaust_variants_index_v1.json; exhaust_robot_clearance_comparison_v1.json`. Scénario conservateur; variantes OEM pas résolues par VIN.
- `vehicle_exhaust_with_rear_cat_v1.gltf` — Variante avec catalyseur arrière optionnel. Générateur : `build_exhaust_option_variants.py`. Rapport : `exhaust_variant_with_rear_cat_report_v1.json`. Position et raccords du catalyseur arrière en partie supposés.
- `vehicle_exhaust_without_rear_cat_v1.gltf` — Variante sans catalyseur arrière optionnel. Générateur : `build_exhaust_option_variants.py`. Rapport : `exhaust_variant_without_rear_cat_report_v1.json`. Absence du catalyseur soutenue par catalogue; géométrie de remplacement supposée.

## 3. Pilote de conversion glTF standard

- Source conservée : `parking_robot_compact_v2_retracted.gltf` (export VTK historique, X/Y/Z projet et millimètres).
- Copie pilote : `parking_robot_compact_v2_retracted_standard_pilot.gltf`, convertie par `cad/tools/convert_project_gltf_to_standard.py`. Aucun fichier source n’a été écrasé.
- Conversion testée : `x_gltf = y_projet / 1000`, `y_gltf = z_projet / 1000`, `z_gltf = x_projet / 1000`; transformation parent unique, à déterminant positif. Les paramètres de caméra orthographique (xmag, ymag, znear, zfar) sont convertis eux aussi.
- Import VTK 9.5.2 : 48 acteurs, limites monde exactement attendues `[-0.192, 0.192, 0, 0.09, -0.31, 0.31]` m. Les buffers, bufferViews, accessors, maillages et matériaux sont inchangés entre la source et le pilote. Aperçu : `assets/renders/parking_robot_compact_v2_retracted_standard_pilot.png`.
- Rapport détaillé : `cad/reports/robot/parking_robot_compact_v2_retracted_standard_pilot_report.json`.
- Ce résultat valide un pilote dans l’environnement VTK local; il ne constitue pas encore une validation indépendante par le validateur Khronos, Blender ou Assimp. Les autres glTF restent en repère projet.

## 3. Lecture des versions et décisions de conservation

### Robot sous véhicule

- `parking_robot_axle_unit_v0` / `vehicle_parking_robot_system_v0` : première génération conceptuelle. À conserver comme historique, pas comme référence de fabrication.
- `parking_robot_retracted_v1` / `vehicle_parking_robot_retracted_system_v1` : proposition repliée à enveloppe nominale 900 × 460 × 110 mm. Le rapport dit explicitement que le passage sous le véhicule n’est pas validé.
- `parking_robot_compact_v2_*` et `vehicle_parking_robot_compact_v2_*` : révision compacte avec états replié/déployé et scène de dégagement. Les contrôles d’interférence reposent sur des composants sous caisse hypothétiques et des boîtes englobantes; ce n’est pas une validation de passage réelle.
- `vehicle_two_robot_tread_lift_system_v1.gltf` : assemblage d’intégration le plus fourni de l’inventaire (439 maillages, 437 primitives). Il associe deux robots et le système de levage des roues. « Plus complet » décrit ici la richesse de l’assemblage, pas son niveau de validation.

### Levage et transmission

- Les quatre fichiers `wheel_lift_module_*`/`wheel_lift_transmission_inspection_v1.gltf` représentent des états ou vues différents : déployé, levé, éclaté et inspection. Ce ne sont pas des doublons.
- `double_nut_deployment_transmission_v1` → `v2` → `v3` : trois itérations de packaging. V2 et V3 gardent la même hiérarchie et le même nombre de maillages, mais deux maillages de pièces changent effectivement. Le rapport V3 passe du pas d’essai 10 mm/rév. à 5 mm/rév. type TR24x5. V3 est donc l’itération la plus récente de cette famille; le choix réel de la vis et de ses écrous reste à confirmer.
- `double_nut_arm_linkage_v2` est un modèle de liaison cinématique distinct, et non un doublon du sous-ensemble de transmission complet.

### Pivots

- `arm_pivot_crossroller_v1` : écran préliminaire basé sur un roulement candidat; rapport 9/9 mais `integration_ready=false`.
- `arm_pivot_support_frame_v2` : packaging à quatre pivots; rapport 16/16 mais `integration_ready=false`. Les notes excluent notamment calculs complets de soudures, rigidité, fatigue, FEA et validation physique.

### Référence véhicule

- `vehicle_underbody_components_v1_1.gltf` réutilise la même géométrie de sommets, la même hiérarchie et les mêmes maillages que `v1`; les différences concernent les couleurs/alphas de 15 matériaux. Garder les deux seulement si le comparatif visuel/trace de version est utile. Il n’y a pas de motif géométrique pour considérer V1.1 comme une nouvelle pièce.
- La V1.1 exprime le niveau de confirmation OEM par l’alpha des matériaux, mais les matériaux concernés n’ont pas de propriété `alphaMode`. En glTF 2.0, l’absence de cette propriété revient à `OPAQUE` : l’alpha est ignoré. La légende de confiance peut donc ne pas apparaître comme prévu dans un viewer glTF conforme. Voir [Khronos glTF 2.0, alphaMode](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).
- Les deux scènes sous caisse contiennent 25 composants, mais leurs rapports disent que positions, hauteurs et sections restent des hypothèses; ils ne sont pas issus d’un assemblage CAO OEM dimensionné.
- `vehicle_exhaust_with_rear_cat_v1`, `vehicle_exhaust_without_rear_cat_v1` et `vehicle_exhaust_conservative_union_v1` couvrent des scénarios distincts. L’index indique que la sélection exacte n’est pas résolue au VIN/code de fabrication. Garder ces scénarios séparés.

## 4. Contrôles techniques réalisés

- Structure JSON/glTF : 25/25 exports d’origine lus et contrôlés; le pilote standard supplémentaire a aussi été importé et vérifié dans VTK.
- Buffers : données intégrées en URI `data:`; aucune dépendance de buffer externe manquante.
- Références contrôlées : indices `bufferView`/buffer, plages de bytes, références de maillages des nœuds, enfants et racines de scène.
- Résultat du contrôle structurel local : aucune anomalie détectée.
- Les 3 STL sont binaires, et leur longueur correspond au nombre de facettes annoncé dans l’en-tête.
- Les modèles glTF sont chacun constitués d’une scène avec une racine; les buffers sont embarqués et le maillage est morcelé en primitives/pièces séparées.
- Le validateur officiel Khronos, Assimp et Blender ne sont pas installés sur cette machine. Il ne s’agit donc pas d’une validation officielle de conformité complète ni d’un test d’import dans plusieurs moteurs.
- Références de fichiers examinées dans les 21 JSON : 159 occurrences. Les 3 photographies de référence du soubassement sont présentes dans `assets/references/underbody_photos/`; les générateurs et fichiers glTF/STL référencés existent.
- 12 chemins de PNG de sortie ne correspondent plus à des fichiers présents : les 8 aperçus double-écrou V1/V2 et les 4 aperçus des robots V0/V1. Ils ont été volontairement retirés lors du nettoyage des rendus du 11 décembre 2026. Les chemins `outputs` des JSON restent des destinations régénérables, et non des dépendances nécessaires pour ouvrir les modèles glTF. Les scripts producteurs permettent de les recréer si besoin.

## 5. Point critique : unités et repère des exports glTF

Les sources VTK construisent la géométrie dans un repère mécanique qui apparaît comme **X longitudinal, Y transversal, Z vertical**, avec des dimensions et paramètres calculés en **millimètres** (ex. longueurs véhicule proches de 4 676 unités et hauteurs de caisse en unités millimétriques). Les appels `vtkGLTFExporter` visibles dans les générateurs font l’export inline sans conversion d’unités ni rotation d’axes. Les scènes de caméra utilisent également `ViewUp=(0,0,1)`.

Le standard glTF 2.0 définit un repère droitier avec **+Y vers le haut, +Z vers l’avant**, et des distances exprimées en **mètres**. Les fichiers actuels ne documentent pas de conversion ni d’`asset.extras` pour signaler un repère propriétaire. Ils peuvent donc être correctement compris par les outils internes qui connaissent la convention VTK du projet, mais apparaître mal orientés ou à une échelle erronée dans un viewer glTF standard. Référence : [Khronos glTF 2.0, §3.4 Coordinate System and Units](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).

**Recommandation prioritaire :** décider d’un contrat d’export unique (millimètres/Z-up en interne, mètres/Y-up dans glTF, par exemple), puis appliquer et tester une transformation déterministe sur un modèle pilote avant de régénérer les 25 exports. Ne pas convertir individuellement les fichiers à la main. Conserver les STL avec leur convention d’unités documentée dans un manifeste, car STL n’embarque pas d’unité explicite.

## 6. État des contrôles d’ingénierie

- Les rapports de géométrie ou de packaging peuvent déclarer tous leurs contrôles logiques vrais sans démontrer la résistance, la fatigue, la durée de vie des roulements, le couple moteur réel, les tolérances de fabrication, les assemblages, le comportement dynamique, ou le dégagement complet sous le véhicule.
- Les termes `PASS`, `generated` et `checks_passed` sont donc à lire strictement selon le périmètre et les limites du rapport correspondant.
- Aucun des modèles n’est déclaré ici « prêt à fabriquer ». Il faut des plans cotés, références fournisseurs exactes, calculs de dimensionnement, tolérances, analyses de collision en mouvement et essais physiques adaptés.

## 7. Actions proposées pour la suite

1. Soumettre le pilote `parking_robot_compact_v2_retracted_standard_pilot.gltf` à un validateur indépendant Khronos et à Blender/Assimp avant de décider d’une conversion batch.
2. Généraliser le convertisseur seulement après la validation indépendante du pilote; prévoir les effets sur le viewer interne et les caméras embarquées.
3. Corriger le mode alpha de `vehicle_underbody_components_v1_1.gltf` si son code couleur de fitment doit rester visible dans les viewers glTF.
4. Faire une revue visuelle des familles actuelles et désigner les modèles de référence, les variantes historiques et les exports de travail.
5. Après seulement, examiner les caches et les rapports redondants, puis envisager un nettoyage ciblé avec sauvegarde manifeste.

## 8. Périmètre et traçabilité

- Aucune géométrie, aucun script et aucun rapport existant n’a été supprimé ou réécrit pendant cet audit.
- Les empreintes SHA-256 du CSV identifient précisément les modèles audités.
- Le catalogue est un snapshot de l’état du dépôt au 11 décembre 2026; il devra être régénéré après toute modification ou nouvel export CAD.
- Aucun commit ni push n’a été effectué.
