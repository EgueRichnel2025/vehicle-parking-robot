# LOAD-001 — collecte des masses du véhicule par configuration

## Objet et limites

Cette fiche collecte les masses du véhicule exact pour les états qui alimenteront les analyses mécaniques :

1. une masse à vide (`curb_mass`) dont la définition est celle du constructeur ou, si elle est mesurée, celle de l'état réellement pesé ;
2. une ou plusieurs masses opérationnelles (`operating_payload_mass`), chacune liée à une configuration de charge utile explicitement définie.

La masse d'un véhicule dépend de sa configuration et de la définition utilisée. Ne pas substituer une valeur d'une autre année, finition, marché ou liste d'options. La plage 1 236–1 301 kg déjà mentionnée dans le dépôt reste une référence candidate non confirmée pour le véhicule exact ; elle ne doit pas être copiée dans ce formulaire comme mesure ou masse certifiée.

Ce dossier ne transforme pas une masse totale en réactions d'essieux/roues ou en centre de gravité. Ces grandeurs restent séparées dans `LOAD-002` et `LOAD-003`. Il ne définit pas non plus les charges dynamiques et combinaisons de `LOAD-004`.

## Identité et configuration préalables

Avant de capturer une masse, renseigner l'identifiant du build véhicule, la révision/configuration et une référence prouvant l'identité exacte. Référencer également les options installées. Si l'identité du véhicule ou ses options ne correspondent pas à la source OEM, ne pas accepter la valeur comme spécifique au build.

Chaque état opérationnel doit avoir sa propre référence de définition de charge utile. Décrire notamment occupants, carburant/batterie, liquides, bagages/cargo, accessoires et pièces installées, attache éventuelle du robot, pneus et pression. L'état mesuré doit correspondre à la mission revendiquée ; ne pas additionner à une masse totale un payload déjà inclus dans la pesée.

## Méthodes de preuve acceptées

### Dossier constructeur propre au build

Référencer le document OEM et son émetteur, la date, la définition exacte de la masse publiée, l'identité/version/finition/marché et les éléments démontrant que les options du véhicule correspondent au dossier. Conserver toute tolérance ou incertitude fournie par la source ; ne pas en inventer.

### Pesée sur pont-bascule étalonné

Référencer l'instrument, le certificat d'étalonnage en vigueur à la date de mesure, la capacité, la résolution, le contrôle du zéro, la date et le lieu. Le véhicule entier doit reposer sur la plateforme de pesée sans appui extérieur qui détournerait une partie de la charge. Conserver au moins trois lectures indépendantes dans une configuration inchangée, l'incertitude élargie et les preuves visuelles/de mesure. Une moyenne est dérivée par le validateur ; la répétabilité ne remplace pas l'étalonnage.

Si le pont-bascule, sa capacité ou son installation ne convient pas, arrêter la capture. Ne pas combiner des pesées partielles ou des estimations pour fabriquer une masse totale sans procédure validée séparément.

## Règles de revue

Le validateur vérifie la structure, les références, les dates, la méthode déclarée et les champs de mesure. Il ne vérifie pas l'authenticité des documents ni la correspondance réelle des options : l'autorité de revue doit les contrôler.

Une fiche complète reste `COMPLETE_PENDING_INDEPENDENT_REVIEW` jusqu'à acceptation documentée. Après acceptation, le rapport indique `EVIDENCE_REVIEWED_NOT_DESIGN_APPROVED` et peut soutenir la mise à jour du registre par son propriétaire. Il n'autorise aucun dimensionnement, sélection de roues/moteurs, FEA, fabrication ou exploitation physique.

`LOAD-002` doit mesurer séparément les quatre réactions de roue dans les états nécessaires ; `LOAD-003` doit établir le centre de gravité et sa distribution ; `LOAD-004` doit définir et faire approuver les cas de charge et combinaisons. Aucun de ces éléments n'est déduit automatiquement de la masse totale.

## Exécution

Modèle vierge : `cad/reports/robot/vehicle_mass_load_001_capture_template_v1.json`.

```bash
python3 simulation/experiments/mechanical-design/validate_vehicle_mass_load_001_v1.py
```

Rapport : `cad/reports/robot/vehicle_mass_load_001_capture_validation_v1.json`.

Le modèle initial contient un emplacement vide pour la masse à vide et un pour un état opérationnel. Ajouter un enregistrement distinct pour chaque état opérationnel additionnel ; ne pas écraser l'historique d'une pesée ou d'une configuration antérieure.
