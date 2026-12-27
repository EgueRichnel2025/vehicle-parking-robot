<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Décision — architecture de levage de référence du compact V2

**Date :** 27 décembre 2026  
**Statut :** `PROVISIONAL_WORKING_BASELINE_FROZEN_GEOMETRY_ONLY`  
**Périmètre :** famille de plateformes mobiles Mecanum compact V2 uniquement. Cette décision ferme le jalon P0 de cohérence d'architecture ; elle ne constitue ni un gel de conception détaillée, ni une qualification mécanique.

## Décision

Pour poursuivre la modélisation du robot mobile compact V2, l'architecture de référence est la famille **bras latéraux à pivot relevable et télescopage**, terminés par un patin de contact côté pneu. Les scènes compact V2 existantes, les études du chemin de pivot relevé et du guidage de l'élévateur, puis les études de télescopage, appartiennent à cette même famille cinématique.

Le mécanisme **TR24×5 + cale 8° + rouleaux sous la bande de roulement** reste une architecture alternative et un banc de simulation/essai distinct. Il n'est pas fusionné avec la plateforme mobile Mecanum compact V2 et ne fournit pas de géométrie prête à copier dans son châssis.

Cette décision choisit donc une référence de travail différente du principe initial du document `wheel-lift-mechanism-design.md` (reprise sous la bande de roulement). Ce principe historique est conservé comme alternative ; il n'est pas effacé ni déclaré invalide en général. La portée de la décision est uniquement le modèle mobile compact V2, dont les études récentes ont développé la famille de bras latéraux relevables.

La décision choisit une famille d'architecture pour maintenir un modèle cohérent. Elle ne sélectionne pas les matériaux, sections, roulements, vis, câbles, moteurs, verrous, interfaces de châssis ou charges admissibles. Le risque de pression, glissement, abrasion ou dommage du flanc du pneu reste une porte de conception obligatoire avant de conserver ce principe de contact.

## Motifs et preuves disponibles

1. **Cohérence avec le package compact V2.** Les scènes maîtresses Mecanum contiennent déjà les deux bases mobiles et le véhicule ; les scènes de chemin de bras relevé décrivent huit chaînes de bras autour des roues. Le balayage de 181 images du chemin cinématique relevé n'a pas montré de collision AABB avec les maillages Mecanum ou les enveloppes de sous-caisse utilisées.
2. **Guidage géométrique déjà conditionné.** L'étude d'élévateur de pivot place huit modules de guidage de 47 mm de course. La scène rouverte a passé 328 contrôles booléens d'interfaces et un balayage de 181 images. Les tiges Ø12, vis, plaques, chapes et butées restent des proxies dimensionnés pour le package, pas des composants sélectionnés.
3. **Télescopage étudié dans la même chaîne de bras.** L'étude à deux étages décrit une rétraction séquentielle avec recouvrements minimaux géométriques de 50 mm et 69 mm. Les études de réasage distal ont ensuite produit un mock-up CAO d'un bras et des écrans d'enveloppe véhicule. Les supports fixes de câbles, les ancrages et les joints restent toutefois sans chemin de charge physique qualifié.
4. **Le TR24×5 est une autre génération.** Le principe initial sous bande de roulement utilise deux bras par pneu, six rouleaux, deux vis synchronisées par cassette et un coin de 8°. Une simulation MuJoCo quatre roues existe, mais elle est distincte du modèle maître compact V2 : elle emploie un châssis rigide et des transmissions idéalisées. Les études de base/plaques du banc TR24×5 conservent leurs propres portes de métrologie et d'accès non satisfaites.
5. **Les études ne permettent pas une comparaison de capacité.** Aucune des deux architectures ne dispose ici d'un ensemble cohérent de charges vérifiées, de matériaux certifiés, de calculs de contact pneu, de fatigue, de stabilité et de dispositifs de retenue indépendants. Le choix ci-dessus est donc un choix de cohérence CAO et de trajectoire de travail, pas la preuve que le bras latéral est mécaniquement supérieur.

## Limites qui restent bloquantes

- L'audit de complétude constate qu'il n'existe pas encore un assemblage maître complet réunissant les deux plateformes, quatre mécanismes détaillés, des interfaces structurelles acceptées et les organes de mobilité/commande.
- Le chariot/guidage V5 actuellement audité reste bloqué : 0/6 portes d'entrée mécaniques sont satisfaites. Les tiges Ø8 mm à entraxe 30 mm sont rejetées pour la reprise du moment de service du scénario historique ; le pivot Ø34 mm ouvert et son ancrage ne constituent pas un palier ou une interface de retenue.
- Le joint local V8 selle/cordons présente une interférence et ne correspond pas directement au profil hôte V5. Il ne doit pas être intégré tel quel.
- Les études de pivot et de télescopage sont géométriques. Elles ne valident pas la pression sur le flanc du pneu, le glissement, la tenue locale du pneu, les charges asymétriques, la rigidité du bras, les guidages, les réas, les attaches, les verrous, la fatigue ou le comportement en défaut.
- La métrologie physique du châssis et la base de charges du véhicule restent indispensables avant le dimensionnement du chemin de charge et des attaches.

## Conditions de réouverture de la décision

Réexaminer l'architecture si une mesure physique ou une revue du contact pneu démontre que le patin latéral est incompatible avec la géométrie réelle, la pression admissible, la stabilité ou les enveloppes d'insertion ; si le pivot/télescope ne peut pas disposer d'un support fixe et d'un verrouillage indépendant ; ou si une étude de transfert complète établit que le système TR24×5 s'intègre mieux au package compact avec un chemin de charge vérifiable.

## Prochain jalon

Passer au P1 du registre de complétude : réunir le relevé physique du châssis hôte et une base de charges approuvée, puis redéfinir le support de pivot, le guidage et les verrous autour de cette architecture de référence. Tant que les données ne sont pas disponibles, poursuivre uniquement les études de géométrie et d'accès explicitement non structurelles.

## État du jalon suivant — P1 (27 décembre 2026)

L'audit de readiness P1 a été exécuté : `simulation/results/compact_v2_lift_p1_input_readiness_v1.json`. Il confirme que le formulaire de longeron robot contient 17 définitions mais 0/17 observations, sans échantillon physique, type de section, matériau, permissions de fixation ni photos. Le registre véhicule reste provisoire ; la masse exacte SE, la masse maximale chargée et les réactions d'essieu/roue ne sont pas disponibles.

L'audit identifie aussi que la base 1 600 kg / 4 237,92 N / 3 680 N·m provient de l'ancienne cassette de rouleaux sous bande de roulement TR24×5. Elle n'est pas réconciliée au bras latéral relevable/télescopique compact V2 et ne doit pas être utilisée pour le dimensionner. P1 reste bloqué ; le détail des preuves nécessaires est décrit dans `docs/mechanical/compact-v2-lift-p1-input-readiness-v1.md`.

## Sources internes

- `docs/mechanical/compact-v2-platform-model-completion-audit-v1.md`
- `docs/mechanical/compact-v2-mecanum-pivot-lift-arm-path-study-v1.md`
- `docs/mechanical/compact-v2-mecanum-pivot-elevator-guide-study-v1.md`
- `docs/mechanical/compact-v2-mecanum-arm-two-stage-telescopic-retraction-study-v1.md`
- `docs/mechanical/compact-v2-telescopic-distal-anchor-reeving-v1.md`
- `docs/mechanical/compact-v2-telescopic-distal-anchor-reeving-vehicle-study-v1.md`
- `docs/mechanical/wheel-lift-mechanism-design.md`
- `docs/mechanical/tr24x5-wedge-mujoco-v3-audit.md`
- `cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json`
- `cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json`
