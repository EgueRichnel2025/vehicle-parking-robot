# Elantra SE 2025 — capture structurée de métrologie du soubassement V1

**Date :** 1 janvier 2027
**Statut :** CAPTURE_SCHEMA_DEFINED_TEMPLATE_EMPTY
**Entrées visées :** VEH-001, VEH-002 et préparation de VEH-04.
**Décision :** le contrat de capture et son validateur sont disponibles. Le modèle reste vide : aucune observation physique ou cote OEM n'a été ajoutée. VEH-001 et VEH-002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED.

## 1. Objectif et portée

Le protocole de métrologie physique du soubassement précise les composants et les méthodes à relever, mais il ne fournissait pas encore un contrat de données validable. Ce livrable rend les futures observations traçables, comparables et auditables pour le véhicule exact.

Il couvre les observations géométriques du soubassement, les positions et enveloppes de composants, les points XYZ, les dimensions linéaires réelles ou projetées, les profils/scans de surface et les cotes publiées par une source OEM applicable. Il ne choisit aucun point de levage, ne qualifie aucune surface de contact et n'autorise pas le passage, le contact, le support ou le déplacement du véhicule par les robots.

Le véhicule candidat reste l'Elantra SE 2025 US 2.0L MPI, CN7. La finition, le marché, le moteur et le code carrosserie décrivent le candidat documentaire ; ils ne prouvent pas que l'exemplaire physique correspond. L'identité exacte et le build doivent être confirmés avant qu'une capture puisse être déclarée complète.

Pour confirmer l'usine et le pays, décoder le VIN complet sur le [décodeur officiel NHTSA](https://www.nhtsa.gov/vin-decoder), qui restitue notamment le champ de l'usine de fabrication. Comparer le résultat à l'étiquette de certification du véhicule, à sa date de fabrication, à son groupe motopropulseur et à son étiquette d'émissions. Le WMI seul n'est qu'un contrôle préliminaire. Le VIN brut doit rester dans un dossier à accès restreint : ne pas le copier dans le dépôt, les commits, les PR, les rapports publics ou les journaux. Renseigner `build_id_or_restricted_reference` avec un identifiant contrôlé et lier la preuve restreinte dans `identity_evidence_refs`. Un résultat de décodage NHTSA ne remplace pas une vérification EPC Hyundai par VIN pour chaque pièce. Voir `docs/project/research/elantra-se-2025-vin-build-origin-resolution-v1.md`.

## 2. Fichiers et commandes

- Modèle vierge : cad/reports/vehicle/elantra_se_2025_underbody_metrology_capture_template_v1.json
- Validateur : simulation/experiments/mechanical-design/validate_elantra_se_2025_underbody_metrology_capture_v1.py
- Rapport du modèle vierge : cad/reports/vehicle/elantra_se_2025_underbody_metrology_capture_validation_v1.json
- Tests : tests/test_elantra_se_2025_underbody_metrology_capture_v1.py

Depuis la racine du dépôt, les commandes sont :

    # Recréer le modèle vierge (écrase le fichier cible).
    python3 simulation/experiments/mechanical-design/validate_elantra_se_2025_underbody_metrology_capture_v1.py --init-template

    # Valider le modèle vierge ou un dossier de collecte copié ailleurs.
    python3 simulation/experiments/mechanical-design/validate_elantra_se_2025_underbody_metrology_capture_v1.py
    python3 simulation/experiments/mechanical-design/validate_elantra_se_2025_underbody_metrology_capture_v1.py --input /chemin/vers/releve.json --output /chemin/vers/rapport.json

    # Exiger une capture complète, encore soumise à revue indépendante.
    python3 simulation/experiments/mechanical-design/validate_elantra_se_2025_underbody_metrology_capture_v1.py --input /chemin/vers/releve.json --require-complete

Ne pas saisir les mesures dans le modèle de référence du dépôt : le copier vers un dossier de campagne identifié, préserver le fichier original et versionner les preuves associées selon les règles du projet. Ne jamais publier un VIN complet ; utiliser un identifiant de build contrôlé ou une référence restreinte conforme à la politique projet.

## 3. Identité et état de mesure

Le modèle exige un état d'identité CONFIRMED et une preuve de correspondance build. Les champs couvrent année-modèle, finition, marché, motorisation, transmission, code carrosserie, date de production et identifiant de build/référence restreinte. Une valeur UNKNOWN, PROVISIONAL ou NOT CONFIRMED ne passe pas la validation.

L'état de mesure consigne la date, le lieu, l'opérateur, le chargement du véhicule, le carburant, les occupants et bagages, les options ou pièces déposées, les pneus (marque/modèle/dimension/état/pression), la direction et la suspension, le mode de support et de stabilisation, ainsi que la référence du sol ou du pont. Une campagne dans une configuration différente doit porter un identifiant distinct. Les composants démontés et les variations de charge ne peuvent pas être neutralisés par une simple note de texte.

Un champ absent ou inconnu ne doit pas être remplacé par une valeur typique. La complétude impose l'état réellement observé et sa preuve ; l'impossibilité d'obtenir un champ maintient la campagne incomplète et déclenche une décision sur la méthode ou l'accès.

## 4. Repère physique et contrôle indépendant

Le repère doit être matérialisé sur l'exemplaire mesuré et documenté par des photos. Le schéma demande l'origine, les directions X/Y/Z, la méthode de référence gravitaire, l'instrument, sa calibration, le rapport d'enregistrement et l'incertitude élargie.

Le contrat exige au moins trois références de contrôle utilisées pour l'ajustement et au moins deux points de contrôle indépendants, avec un résidu par point indépendant. Les identifiants des points de contrôle indépendants doivent être distincts de ceux utilisés pour l'ajustement. Cette séparation évite de présenter le résidu nul d'un ajustement sur ses propres points comme une vérification indépendante.

Le repère projet +X avant, +Y gauche, +Z haut reste une convention. Il ne remplace pas la matérialisation et la vérification du repère physique. Les quatre centres de roues utilisés pour rectifier une photographie ne constituent pas, à eux seuls, des contrôles indépendants si ces mêmes points ont servi à ajuster la transformation.

## 5. Composants et caractéristiques

Chaque composant reçoit un identifiant de capture, une description, une localisation observée, une identité/variante ou une référence explicite, les références de preuve d'identification, des notes de visibilité/accessibilité et des photos de contexte. La liste components[] est volontairement vide dans le modèle initial : aucun inventaire de proxy CAO n'est promu automatiquement au rang de composants physiques observés.

Chaque caractéristique a un identifiant et une description ainsi qu'un type de capture :

| Type | Contenu exigé si mesuré |
|---|---|
| scalar | Trois lectures numériques indépendantes et une unité. |
| point_xyz | Trois lectures indépendantes {x, y, z} en mm, rattachées au repère et au datum déclarés. |
| surface_capture | Fichier de scan/nuage de points et rapport d'enregistrement/qualité ; la validation syntaxique ne juge pas le maillage. |

Chaque mesure physique exige la méthode, l'identifiant et la résolution de l'instrument, l'incertitude élargie, la référence de calibration, le datum et au moins une référence de preuve. La résolution instrumentale n'est pas l'incertitude. Les trois répétitions documentent la répétabilité, pas une tolérance de fabrication.

Pour les dimensions actual_linear et projected, deux références de points distinctes sont obligatoires. La distance linéaire réelle et la dimension projetée sont des caractéristiques différentes : le validateur ne les convertit pas et ne permet pas de remplacer l'une par l'autre. Les dimensions projetées doivent référencer la méthode et la compensation de hauteur ; les distances réelles doivent documenter la configuration de jauge correspondante.

Une cote oem_controlled_dimension exige une valeur scalaire, l'autorité, le document, sa révision, la page/section et une justification d'applicabilité au véhicule/build exact. Elle reste une donnée documentaire en attente de revue ; elle ne devient pas une mesure physique.

## 6. États de preuve

Les états de capture permis sont :

- measured : observation instrumentée avec répétitions et métadonnées requises ;
- oem_controlled_dimension : cote issue d'une source OEM identifiée et applicable ;
- photo_identification_only : la photo permet d'identifier un élément, sans lui attribuer une cote ;
- model_proxy_only : donnée provenant d'une CAO ou d'un proxy, explicitement non physique ;
- unknown_not_accessible et not_measured : observation indisponible, avec raison ;
- not_applicable : uniquement avec justification, réviseur et date de revue.

Les statuts photo, proxy, inconnu et non mesuré maintiennent le dossier incomplet. Une valeur numérique ne peut pas être attachée à ces statuts. Un modèle CAO, une photo calibrée en XY ou un tableau de pièces ne suffit pas à créer une hauteur Z, une épaisseur ou une surface mesurée.

Une caractéristique not_applicable ne compte comme résolue qu’avec une justification, un réviseur et une date ; elle reste comptée séparément des mesures. Le rapport peut atteindre CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW lorsque tous les champs obligatoires et toutes les caractéristiques ont des preuves documentées. Il conserve néanmoins physical_acceptance: false, underbody_clearance_authorized: false, vehicle_contact_or_support_authorized: false, loaded_lift_or_operation_authorized: false et cad_master_update_authorized: false.

## 7. Sécurité, revue et intégration CAO

La campagne doit être effectuée par du personnel qualifié, sur un pont/équipement de levage professionnel sécurisé et selon les points de support prescrits par le constructeur. Ne jamais travailler sous un véhicule soutenu uniquement par un cric. Ne pas déposer, desserrer, percer, meuler, couper ou charger un organe pour faciliter la mesure. Les zones cachées restent non mesurées jusqu'à une méthode autorisée.

Une revue indépendante doit vérifier l'identité du véhicule, l'état de configuration, les datums, l'enregistrement, l'instrumentation, la calibration, les répétitions, l'incertitude, les sources OEM et les limites de visibilité. Une validation logicielle ne prouve pas l'exactitude physique ni l'adéquation d'une méthode.

Aucune géométrie n'est injectée automatiquement dans le modèle maître. L'intégration éventuelle exige une décision de revue distincte, la conservation des sources et une comparaison de versions. Les volumes de risque inconnus restent exclus de l'hypothèse de passage libre.

## 8. État des portes

- VEH-001 : MISSING — le modèle est vide ; aucune géométrie OEM/as-built acceptée.
- VEH-002 : MISSING — aucune enveloppe installée de suspension/sous-châssis n'est acceptée.
- VEH-04 : BLOCKED — pas de corridor de passage mesuré ni de validation des volumes balayés.
- ROB-02 et MOB-01 : BLOCKED.
- MET-001 à MET-004, LOAD-001 à LOAD-004 et DRV-001 à DRV-003 : statuts antérieurs inchangés.

Ce livrable améliore la préparation de la collecte. Il ne réduit pas les blocages d'ingénierie tant qu'aucune preuve réelle n'est reçue, revue et acceptée.
