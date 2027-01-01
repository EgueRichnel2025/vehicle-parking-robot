# Compact V2 — P1 readiness audit: châssis porteur et base de charges V1

**Statut :** `P1_BLOCKED_PHYSICAL_CHASSIS_METROLOGY_AND_VERIFIED_LOAD_BASIS_MISSING`  
**Date :** 27 décembre 2026  
**Périmètre :** audit en lecture seule des preuves déjà disponibles pour le support du mécanisme de pivot relevable et la base de charges du véhicule. Aucun dimensionnement n'est lancé.

## 1. Conclusion

Le P0 de cohérence d'architecture est clos : le compact V2 utilise comme référence géométrique la famille bras latéral à pivot relevable et télescopage. Le P1 reste bloqué par deux familles de preuves indépendantes :

1. aucune métrologie physique ou source géométrique contrôlée du longeron robot qui doit reprendre le support du pivot ;
2. aucune masse de véhicule exacte et vérifiée, aucune réaction d'essieu/roue mesurée, aucun cas de charge dynamique/asymétrique approuvé et aucun modèle de contact latéral du pneu qualifié.

Le script ne modifie pas le formulaire métrologique existant. Il lit ses valeurs, la validation associée, les rapports de géométrie et de charge, ainsi que le registre provisoire du véhicule.

## 2. Porte métrologique du longeron robot

Le formulaire existant `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json` contient bien les 17 définitions prévues, mais aucune observation : **0/17 mesure complète et 0 observation enregistrée**. Les données de contexte confirment :

- `physical_measurement_available = false`, `sample_id = null` ;
- `structure_type = unknown` ;
- matériau `unverified`, sans nuance ni preuve ;
- permissions de perçage et de soudage `unknown` ;
- aucune référence photographique ;
- aucune face de paroi déclarée.

La géométrie source n'est pas une section réelle de longeron : le constructeur robot crée `Front_Compact_v2_deployed_03` comme boîte pleine nominale 560 × 40 × 42 mm, sans paramètre de tube creux ni d'épaisseur de paroi. L'audit des bornes CAO est donc une référence de package, pas une métrologie physique. Le rapport d'enveloppe mesurée reste `BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY` et interdit de générer une géométrie de support dérivée.

Les 17 cotes déjà couvertes par le formulaire ne sont pas redéfinies ici. Il faut relever au minimum trois stations distinctes, instrument/méthode/résolution/incertitude, datums documentés, section réelle, épaisseurs de parois si applicables, matière traçable, accès/permissions, dégagements et photos. Si aucune pièce réelle n'existe parce que le châssis reste au stade CAO, ne pas inventer une « mesure physique » : il faut soit une source fabricant/plan contrôlé approuvé pour le design, soit garder cette porte fermée jusqu'à la disponibilité d'un échantillon.

## 3. Identité du véhicule et masse

Le registre de spécification conserve l'Elantra SE 2025 USA comme candidat de travail provisoire. Pour la longueur, la décision documentaire est prise : la fiche officielle Hyundai USA spécifique à la finition SE donne 184,1 in, soit 4 676,14 mm ; le modèle de travail retient **4 676 mm**. Les 4 710 mm du manuel propriétaire général sont conservés comme référence secondaire non retenue pour cette finition. La plage de masse de **1 236 à 1 301 kg** concerne la gamme ; la masse exacte de la SE identifiée reste à confirmer. Aucun GVWR ou état de masse maximale chargée, aucune pesée d'essieu ou de roue et aucune position de centre de gravité ne sont enregistrés dans les sources examinées.

La plage de masse de gamme ne doit pas être traitée comme la masse exacte de l'Elantra SE choisie. La masse à vide et la masse en état d'exploitation chargé sont deux données différentes : l'une ne peut pas remplacer l'autre.

## 4. Pourquoi les charges historiques ne sont pas une base de calcul

Les rapports V5 réutilisent une masse hypothétique de 1 600 kg, un partage statique avant/arrière de 60/40, un facteur dynamique de 1,5, un déséquilibre des deux bras de 60/40, un frottement de cale/filet supposé et un acier S355 supposé. Le scénario aboutit à 4 237,92 N par bras dimensionnant, 2 830,93 N·m au pied et 3 680 N·m pour le screen de pivot.

La source `wheel_lift_mechanism_report_v1.json` identifie explicitement son mécanisme comme une **cassette à rouleaux soutenant la bande de roulement, avec chariot à cale** (`tread-supported roller cassette with wedge lift carriage`). Le modèle de référence actuel est un bras latéral à pivot relevable. Les deux chemins de contact et de reprise de charge ne sont pas les mêmes ; aucune note ne démontre que les efforts du système sous bande de roulement s'appliquent directement au patin latéral. La valeur 1 600 kg et les efforts dérivés restent donc un scénario historique, pas une base de dimensionnement du bras sélectionné.

Il faut produire une base spécifique au véhicule et à l'architecture courante. Elle doit inclure masse/charge utile, charges d'essieu et de coin, centre de gravité, partage entre bras et plateformes, charges verticales/longitudinales/latérales, moments, transitoires, arrêts d'urgence, sol non plan, états asymétriques et critères/facteurs approuvés. Le contact sur flanc de pneu exige en plus la référence exacte du pneumatique, les consignes fabricant, la surface de contact, la pression normale, les efforts latéraux et le risque de glissement/abrasion/dommage.

## 5. Éléments requis pour lever P1

### A. Interface du châssis robot

- Identifier le longeron hôte réel du robot, la révision de la pièce et le numéro d'échantillon ou le plan contrôlé utilisé.
- Confirmer barre pleine, tube fermé, profil ouvert ou autre ; ne pas interpréter la boîte VTK comme un tube.
- Compléter les 17 mesures existantes et, si la section est creuse/ouverte, les épaisseurs des faces pertinentes.
- Identifier matériau et preuve traçable ; confirmer les permissions de fixation.
- Compléter les photographies/dessins, datums, conditions et métadonnées de mesure.
- Faire examiner les données avant toute génération d'une interface de support.

### B. Charges du véhicule et du bras latéral

- Fixer précisément le véhicule (année, finition, marché, pneumatiques, options et état de charge).
- Obtenir masse à vide exacte, masse maximale en service, charges d'essieux/roues et méthode de mesure ou source constructeur.
- Définir centre de gravité et états de suspension pertinents.
- Établir les cas combinés verticaux, longitudinaux, latéraux, moments, transitoires, asymétriques et défauts uniques ; documenter facteurs et critères.
- Obtenir une base fabricant/essai sur la sollicitation admissible du flanc et du patin de contact.
- Faire approuver les cas par le responsable d'ingénierie avant de les utiliser pour dimensionner guidages, pivot, attache ou verrous.

Ce document définit les preuves attendues ; il ne crée pas de valeurs de charge ni de formulaires remplis à l'avance.

## 6. Statut des autorisations

L'audit rapporte les deux portes P1 bloquées. Les six portes V5 restent bloquées. Les autorisations suivantes restent `false` : acceptation du fit, approbation des charges, dimensionnement structurel, FEA, fabrication, mouvement chargé et levage du véhicule. Le passage de P1 à « entrées présentes » ne serait lui-même qu'une revue d'entrée, pas une validation mécanique.

## 7. Reproduction et fichiers

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_lift_p1_input_readiness_v1.py
python3 -m pytest -q tests/test_compact_v2_lift_p1_input_readiness_v1.py
python3 simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py
```

Sources utilisées :
- `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json`
- `cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json`
- `cad/reports/robot/front_arm_v5_chassis_interface_measured_envelope_v1.json`
- `cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json`
- `cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json`
- `cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json`
- `cad/reports/robot/wheel_lift_mechanism_sizing_v1.json`
- `cad/reports/robot/wheel_lift_mechanism_report_v1.json`
- `docs/project/specifications/vehicle-reference-parameters.md` — décision de longueur fondée sur la fiche SE officielle Hyundai USA (4 676 mm).
- `docs/project/research/reference-vehicle-study.md`

Sortie : `simulation/results/compact_v2_lift_p1_input_readiness_v1.json`.
