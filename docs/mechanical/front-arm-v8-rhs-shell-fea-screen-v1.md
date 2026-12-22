# V8 — dépistage éléments finis 3D de la selle et du RHS

**Date :** 14 décembre 2026  
**Statut :** solution élastique linéaire convergée numériquement sur deux maillages ; convergence des pics locaux non atteinte ; liaison parfaite idéalisée, soudure non modélisée. Ce rapport n'est pas une qualification de fabrication.

## 1. Objectif

Évaluer qualitativement le chemin d'effort entre la selle V8 en U et le profil RHS fermé de 76 × 88 × 4,5 mm. Le calcul recherche les zones où le champ de contrainte se concentre dans la selle et dans la paroi mince du RHS. Il ne dimensionne ni les soudures, ni le taraudage M5, ni l'actionneur.

Le solveur est une implémentation de dépistage 3D par éléments solides hexaédriques à 8 nœuds, assemblée avec NumPy/SciPy et résolue par gradient conjugué préconditionné diagonal. Il ne s'agit pas d'un solveur commercial validé ou d'un modèle validé par benchmark indépendant.

## 2. Modèle géométrique et liaison

- RHS fermé de 76 mm en Y, 88 mm en Z et épaisseur uniforme4,5mm, avec coins carrés idéalisés.
- Selle U de12mm, longueur X22mm, deux jambes latérales et couronne supérieure.
- Les nœuds de la selle et du RHS sont partagés aux interfaces latérales et au toit. Cette liaison parfaite sans glissement ni séparation revient à supposer une continuité parfaite plus raide qu'un vrai groupe de cordons partiels.
- Le joint n'a ni gorge, ni métal d'apport, ni zone affectée thermiquement, ni géométrie de cordon dans ce calcul.
- Les trous pilotes M5 et les vis ne sont pas résolus en contact. Leur action est remplacée par une traction répartie sur un patch de4×4mm de la face latérale externe, centré enX18/Z44,5mm.

## 3. Matériau, appuis et charges

**Matériau proxy homogène :** acier isotrope E=210 000MPa, ν=0,30. Fy=355MPa est seulement un comparateur S355, avec Fy/FOS2=177,5MPa. La nuance et les certificats réels du RHS/selle ne sont pas disponibles ; les zones de soudure ne sont pas représentées.

**Appuis :** section du RHS àX=−40mm totalement encastrée ; section àX=+60mm libre. C'est un appui de type console local idéalisé, non la rigidité réelle de la structure robot.

**Charges :**

| Cas | Effort total | Base |
|---|---:|---|
| Base historique | 1 228,8 N | Ancienne sensibilité V2/V6 μ=0,30 × facteur2, non recalibrée à la masse V8 |
| Haut historique | 2 175,5 N | Ancienne sensibilité I1 μ=0,30, pente5°, effort latéral hypothétique500N, course2s et facteur2 |

La valeur haute n'est pas la poussée de blocage mesurée, la poussée nominale vérifiée ni la limite de courant de l'actionneur. Elle est conservée uniquement pour cohérence avec les études antérieures.

Deux répartitions sont étudiées au scénario haut :

1. **Un côté reprend 100 % de la charge**, cas d'asymétrie défavorable ;
2. **Chaque côté reprend 50 %**, partage symétrique idéal.

Le cas de base est obtenu par mise à l'échelle linéaire des résultats élastiques, à répartition et appui identiques.

## 4. Maillages et convergence numérique

Éléments hexaédriques linéaires à8 nœuds, intégration complète2×2×2 points de Gauss. Les coordonnées de rupture sont imposées aux interfaces géométriques afin de partager les nœuds de selle et de RHS.

| Maillage | Pas maximal | Éléments actifs | Nœuds | DDL | Éléments à travers 4,5mm |
|---|---:|---:|---:|---:|---:|
| Grossier | 2,25mm | 20 016 | 27 804 | 83 412 | 2 |
| Affiné | 1,75mm | 44 040 | 57 000 | 171 000 | 3 |

Les deux résolutions par gradient conjugué convergent avec résidu relatif inférieur à1×10⁻⁸ et erreur d'équilibre global des forces inférieure à0,000001%. Ces contrôles vérifient la résolution numérique et l'équilibre, pas l'exactitude physique du modèle.

Entre les deux maillages :

- déplacement maximal : variation absolue maximale **1,07%** ;
- percentiles de contraintes P95/P99 : variation relative absolue maximale **14,53%** ;
- pics de contraintes à un point de Gauss : variation relative absolue maximale **14,37%**.

**Conclusion de convergence :** la rigidité globale et le déplacement sont assez stables pour ce modèle idéal ; les percentiles et les pics de contrainte locaux ne sont pas convergés. Il faut au minimum un maillage plus fin et localement raffiné, notamment près des bords de la selle et de la traction appliquée.

## 5. Résultats du maillage affiné (1,75mm)

Les contraintes sont des maxima von Mises parmi les points de Gauss de chaque élément. Les comparaisons ci-dessous utilisent le maximum local ; P95/P99 sont aussi conservés dans le JSON.

| Répartition, effort haut2,176kN | Pièce | P95 | P99 | Pic maximal | Pic/Fy÷2 |
|---|---|---:|---:|---:|---:|
| Un seul côté,100% | Selle V8 | 12,61MPa | 25,95MPa | **152,14MPa** | 85,7% |
| Un seul côté,100% | RHS hôte | 9,90MPa | 15,30MPa | **76,44MPa** | 43,1% |
| Symétrique,50/50 | Selle V8 | 8,53MPa | 18,10MPa | **76,02MPa** | 42,8% |
| Symétrique,50/50 | RHS hôte | 5,16MPa | 8,03MPa | **34,92MPa** | 19,7% |

Dans le cas un seul côté, le pic dans la selle se situe près du patch de traction, au centre d'élément approximatif **(X=16,5 ; Y=49,14 ; Z=44,63)mm**. Le pic dans le RHS est au voisinage de l'extrémité longitudinale de la selle, près du coin supérieur, vers **(X=2,14 ; Y=37,25 ; Z=43,25)mm**. Cette seconde zone est sensible au raccord brusque selle/RHS et au modèle de liaison parfaite.

Le déplacement maximal est0,01137mm dans le cas un côté et0,004394mm dans le cas symétrique. Ces valeurs décrivent seulement le petit segment et les conditions aux limites choisies.

Le pic de152,14MPa est inférieur au comparateur simplifié177,5MPa, mais son utilisation de85,7% n'est pas une marge de conception exploitable : le pic change encore d'environ12% entre les deux maillages, la soudure n'est pas modélisée, la charge de2,176kN n'est pas certifiée et la matière est un proxy. **Aucun pass structurel n'est attribué.**

## 6. Ce que ce calcul ne prouve pas

- Aucun cordon de soudure réel ; la continuité parfaite est beaucoup plus rigide que l'assemblage soudé possible.
- Aucun métal d'apport, WPS/PQR, gorge, longueur, orientation, séquence, accès ou contrôle de cordon ; aucune contrainte de soudure calculée.
- Aucun trou taraudé, filet M5, vis ISO7379, contact, précharge, glissement ou pression de matage ; le patch4×4mm est un substitut.
- Pas de rayon de coin réel, de couture de fabrication du RHS, de tolérance d'épaisseur, de nuance certifiée ni de zone affectée thermiquement.
- Pas de non-linéarité, de plastification, de contact séparation, de flambement/coquillage, de voilement local, de fatigue, d'impact, de vibration ou de défaut de soudure.
- Pas d'étude de convergence locale complète. Les pics près du patch et du bout de selle sont sensibles au maillage.
- L'appui proximal encastré et l'extrémité distale libre sont des hypothèses ; la fixation réelle du profil au châssis n'est pas intégrée.
- Le modèle n'est pas validé par comparaison à un solveur FEM de référence, à une solution analytique de benchmark ou à un essai physique.

## 7. Décision et travail restant

La V8 est **prometteuse comme chemin de charge à poursuivre**, mais cette étude ne permet pas de la libérer pour fabrication. Prochaines étapes techniques :

1. obtenir la force maximale/stall et l'effort d'impact/butée réel de l'actionneur ;
2. relever la géométrie exacte du RHS (rayons, couture, nuance, épaisseur) ;
3. définir le procédé et un assemblage de soudure ou de fixation mécanique détaillé ;
4. reconstruire la jonction avec cordons explicites ou éléments de liaison calibrés, contact et trous M5 résolus ;
5. effectuer une étude de convergence locale plus poussée, vérifier le voilement et la fatigue, et confronter les résultats à un second solveur ou à un essai de preuve instrumenté.

Aucun déplacement télescopique sous charge véhicule ni levage d'un véhicule n'est autorisé par ces résultats.

## 8. Fichiers

- Solveur : `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_screen_v1.py`
- Comparaison de maillages : `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_mesh_convergence_v1.py`
- Rapport maillage2,25mm : `simulation/results/front_arm_v8_rhs_shell_fea_screen_v1.json`
- Rapport maillage1,75mm : `simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p75.json`
- Convergence initiale à deux maillages : `simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v1.json` et CSV associé.
- Extension à quatre maillages (2,25 / 1,75 / 1,50 / 1,40 mm) : `docs/mechanical/front-arm-v8-mesh-convergence-update-v2.md`, script `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_mesh_convergence_v2.py` et rapports JSON/CSV `simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v2.*`.
- Résultats supplémentaires : `simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p5.*`, `_mesh1p4.*` et `_mesh1p4_wall0p9.*`.
- Extension avec raffinement ciblé de paroi : `docs/mechanical/front-arm-v8-rhs-wall-refinement-v3.md`, script `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.py` et rapports JSON/CSV `simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.*`.

## 9. Addendum du 15 décembre 2026 — modèle à cordons explicites

Le modèle décrit dans cette note reste l'ancien cas à liaison parfaite ; ses résultats historiques ne doivent pas être confondus avec le modèle à cordons. Une seconde étude remplace cette continuité parfaite par six volumes de soudure en C, un groupe par flanc. Le calcul convergé et la comparaison appariée sont documentés dans [V8 — selle usinée et attache RHS par cordons en C](front-arm-v8-machined-saddle-c-weld-study-v1.md). Le modèle explicite augmente le déplacement maximal de31,69% (côté plein) à36,62% (partage50/50) par rapport à cette liaison idéale.

Cette extension améliore la représentation du chemin de charge mais ne qualifie pas le joint : fusion parfaite aux pièces, métal d'apport/HAZ/résistance non définis, contact non traité, approximation de cellules coupées aux hypoténuses, convergence locale des cordons non réalisée. Le pic de cordon157,59MPa n'a aucun admissible attribué. Aucun pass structurel ni libération fabrication n'est permis.

## 10. Référence au raffinement local des cordons explicites

Cette note historique décrit la liaison parfaite ; elle ne doit pas être confondue avec le calcul à cordons explicites. La nouvelle étude de trois niveaux est documentée dans [Sensibilité de maillage locale du joint explicite](front-arm-v8-explicit-weld-local-mesh-convergence-v1.md). Les déplacements globaux sont stables, mais les maxima locaux de cordon et de selle restent non convergés en raison des terminaisons et angles vifs idéalisés. Aucun admissible soudure ni verdict structurel n'est établi.

