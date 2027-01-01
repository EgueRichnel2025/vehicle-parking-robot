# LOAD-003 — méthode de preuve du centre de gravité et de la distribution de masse

## Objet

Définir les preuves attendues pour établir, dans une configuration et un état de charge identifiés, les propriétés de masse du véhicule, du système robotisé et, lorsque cela est nécessaire, de l'ensemble véhicule–robot. `LOAD-003` porte sur la masse totale, les coordonnées du centre de gravité (CG), leur incertitude et la distribution de masse qui permet de justifier ces résultats.

Ce document ne fournit aucune coordonnée, masse, inertie, hypothèse de partage, géométrie de support ou valeur de charge. La valeur historique `0,55 m` de hauteur de CG est illustrative et ne doit pas être réutilisée comme donnée de conception.

## Entités et configurations à distinguer

Créer un enregistrement distinct pour chaque entité et configuration réellement évaluée :

- véhicule seul, pour une identité/build et un état de charge précis ;
- système robotisé, avec son assemblage/révision réel et l'inventaire de ses deux plateformes ;
- chaque plateforme avant ou arrière séparément si leur répartition propre est utilisée ;
- ensemble véhicule–robot et état de mission correspondant lorsque les calculs de stabilité ou de transfert l'exigent.

Ne pas regrouper des configurations différentes dans une masse moyenne. Chaque enregistrement indique la révision, l'état de charge utile, les accessoires, les pièces installées et les références `LOAD-001` pertinentes. Une donnée de véhicule seul ne décrit pas automatiquement le véhicule avec robot, ni une plateforme isolée l'ensemble robotisé.

## Repères, axes et unités

Appliquer `docs/project/specifications/units-frames-and-naming-conventions-v1.md` : système direct `X × Y = Z`, `+X` avant, `+Y` gauche, `+Z` haut, SI pour les propriétés physiques. Les coordonnées de CG sont exprimées en mètres et rattachées à un identifiant de repère explicitement déclaré.

Chaque repère doit posséder une définition de l'origine, une convention d'axes et une preuve de rattachement aux datums de l'entité. Ne pas supposer que les origines `vehicle_base_link`, `front_base_link` et `rear_base_link` coïncident. Une transformation CAO ou de présentation n'est pas un datum physique vérifié sans preuve de registration.

Les coordonnées `x_m`, `y_m`, `z_m` n'ont de sens que dans le repère déclaré. Une valeur sans repère, origine, sens d'axe et révision contrôlée est rejetée comme preuve exploitable.

## Méthodes de preuve acceptables

L'enregistrement doit désigner une méthode et référencer le rapport complet, la procédure, les données brutes ou le modèle de calcul, ainsi que la base d'incertitude :

1. **Rapport constructeur propre au build** : rapport de propriétés de masse explicitement relié à l'identité, à la finition, au marché et aux options installées.
2. **Rapport de mesure qualifiée** : méthode de métrologie décrite et approuvée, instrumentation/étalonnage, configuration de test, données brutes, répétabilité, incertitude et revue indépendante.
3. **Rapport de calcul qualifié** : modèle de masse des composants, masses et positions sourcées, inventaire de complétude, révision CAO/BOM et validation de l'autorité responsable.

Une méthode mixte est possible seulement si les sources, les transformations entre repères et le traitement des incertitudes sont documentés dans un rapport contrôlé. Les méthodes expérimentales impliquant une inclinaison, un transfert de charge ou un support du véhicule ne doivent être conduites qu'au moyen d'une procédure d'essai qualifiée, avec analyse de risques, dispositifs de retenue indépendants et autorisation spécifique. Ce document ne constitue pas une procédure d'essai ni une autorisation d'effectuer ces opérations.

## Ce que les pesées LOAD-001 et LOAD-002 peuvent établir

- `LOAD-001` établit une masse totale pour un état et une configuration documentés. Elle ne localise pas le CG.
- `LOAD-002` établit les réactions verticales aux quatre coins pour un état de pesée donné. Avec les coordonnées vérifiées des points de support dans le même repère, ces réactions peuvent contribuer à établir la projection horizontale du CG sur le plan de support, selon une méthode de moments qualifiée.
- Une pesée statique sur un plan horizontal ne détermine pas, à elle seule, la coordonnée verticale `z_m` du CG. Toute hauteur de CG doit provenir d'une méthode qualifiée distincte ou d'une source de propriétés de masse qui la documente.
- Ni une masse totale, ni un partage avant/arrière supposé, ni un rapport de simulation ne remplacent une mesure ou un calcul qualifié de CG.

Le calcul à partir de réactions ne doit pas être lancé si les coordonnées physiques des appuis, l'identité des balances, la configuration exacte ou la correspondance des états diffèrent. Ne pas fabriquer les coordonnées des points de support à partir d'enveloppes CAO proxy.

## Distribution de masse

Pour chaque entité, joindre soit :

- un inventaire de composants dans un repère commun, contenant pour chaque élément un identifiant stable, sa masse, son CG, sa source et sa base d'incertitude, avec une preuve de complétude de l'inventaire ;
- soit un rapport de distribution de masse établi par une autorité qualifiée, avec l'étendue de l'inventaire, les exclusions, les éléments non pesés/non modélisés et leur traitement, et la traçabilité vers les révisions exactes.

Les masses de composants, supports, câbles, actionneurs, fixations, batteries, accessoires et charges utiles ne doivent pas être omises silencieusement. Les masses non établies ou les éléments non inventoriés doivent rester explicitement ouverts ; une simple liste partielle ne peut pas être déclarée complète.

Le validateur vérifie la complétude structurelle du dossier et les références déclarées, pas la vérité physique de l'inventaire. L'acceptation de sa complétude appartient au réviseur qualifié.

## Incertitudes et revue

Renseigner une incertitude de masse et une incertitude par axe de CG, en mètres, avec la méthode, le niveau/cadre d'expression et la référence du calcul d'incertitude. Ne pas remplacer une valeur inconnue par zéro. Les incertitudes ne sont pas des tolérances de conception.

Chaque enregistrement doit être revu indépendamment : identité et configuration, repère/datum, méthode, cohérence masse-distribution, exclusions, incertitude, correspondance des états et limites d'utilisation. Conserver nom, qualification, organisme, date ISO (`YYYY-MM-DD`) et référence du rapport d'acceptation.

L'acceptation exige également `review.checklist` avec chaque indicateur explicitement à `true` : identité/configuration, correspondance d'état, repère/datums, méthode/source, masse/incertitude, coordonnées et incertitudes CG par axe, complétude de distribution, exclusions, sensibilité et cohérence des périmètres `LOAD-001`/`LOAD-002`. Une case absente ou fausse bloque l'acceptation.

Même un dossier complet et accepté reste une preuve d'entrée : il n'approuve pas les combinaisons `LOAD-004`, les efforts aux interfaces, le dimensionnement des roues, la FEA, la fabrication ou l'exploitation physique.

## Livrables

- Modèle : `cad/reports/robot/load_003_mass_properties_capture_template_v1.json`.
- Validation : `cad/reports/robot/load_003_mass_properties_capture_validation_v1.json`.
- Script : `simulation/experiments/mechanical-design/validate_load_003_mass_properties_capture_v1.py`.

`LOAD-003` reste `MISSING` jusqu'à l'obtention et à l'acceptation des preuves réelles. `LOAD-001`, `LOAD-002`, `CFG-002` et les révisions de configuration restent des dépendances indépendantes. Aucune valeur illustrative de CG ne doit être promue dans le registre d'évidence.
