<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Écran synchronisé d'insertion et d'articulation CAO sous caisse — v1

**Date :** 28 décembre 2026  
**Statut :** `SYNCHRONIZED_ARTICULATED_SWEPT_INTERVAL_SCREEN_PASSES_PROXY_ENVELOPES`  
**Décision d'ingénierie :** `NOT_RELEASED`  
**Tâches :** VEH-04, INT-02, P0-02, ROB-01, ROB-02, MOB-01

## 1. Objet et variante de conception

Cet audit combine l'insertion des deux plateformes et le cycle de déploiement articulé, au lieu d'additionner des positions extrêmes qui ne se produisent pas au même instant. Il utilise la variante CAO distincte à télescope à deux étages :

- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.blend`.
- Rapport du générateur : `cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.json`.
- Générateur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py`.

C'est une variante d'étude distincte de l'intégration V2 à coulisseau unique ; ses courses et son statut ne doivent pas être attribués à la conception V2 intégrée d'origine.

## 2. Mouvements vérifiés dans les sources

Le scénario comporte 516 maillages actifs : 254 par plateforme, répartis entre châssis, roues Mecanum, transmission, rails, chemins de bras, élévateurs, pièces yaw, adaptateurs et étages télescopiques.

Les huit modules de bras ont été réconciliés avec les générateurs existants :

| Mouvement | Enveloppe / loi contrôlée |
|---|---|
| Rotation yaw des bras | 0° jusqu'à une course signée de 90°, puis retour suivant la loi du générateur |
| Élévateur de pivot | 47 mm |
| Premier étage télescopique | Course 96 mm |
| Deuxième étage | Course relative 190 mm ; position absolue 286 mm depuis le rotor |
| Chemins de bras relevés | 24 maillages indépendants animés sur 181 images, plus les pièces attachées aux rotors |
| Modules | 8 rotors, 8 chapes d'élévateur et 8 paires d'étages contrôlées |

Les images-clés des deux étages (1, 61, 121, 181, 241) donnent respectivement (0,0), (96,0), (96,286), (96,0), (0,0) mm dans le repère du rotor pour chaque module.

## 3. Deux phases temporelles

**Phase A — insertion plateformes repliées.** Les bases se déplacent sur toute la plage longitudinale archivée : Front +1 390→0 mm ; Rear −1 390→0 mm. Les pivots restent repliés, les élévateurs bas et les télescopes rétractés.

**Phase B — cycle articulé aux cibles d'essieux.** La loi yaw/élévateur du générateur de chemin de bras et les courses télescopiques sont rejouées sur les 241 images de la scène, avec dix sous-intervalles par image. Cela produit 2 400 intervalles. Chaque intervalle est élargi par une borne de déplacement de point calculée à partir de la translation, de la rotation physique la plus courte (quaternions sign-invariants), de l'évolution des coins locaux et de la levée verticale. La borne est appliquée à la moitié de l'intervalle depuis son milieu.

Les 516 maillages sont contrôlés contre 25 composants du soubassement, soit 12 900 paires uniques et 11 520 000 évaluations de paires sur les intervalles articulés.

## 4. Raffinement des cas proches

Les paires sont d'abord contrôlées par AABB balayée, avec distance adaptée au tube proxy. Chaque intervalle tube dont la borne AABB n'est pas positive est ensuite raffiné avec un BVH de triangles du maillage CAO face à des points échantillonnés de l'axe du tube. La borne retranche le demi-espacement maximal entre points d'axe, le rayon supposé du tube et la moitié du déplacement maximal de la géométrie au cours de l'intervalle. Les intervalles exacts encore non positifs sont subdivisés récursivement, avec un espacement d'échantillonnage d'axe plus fin.

| Mesure | Résultat |
|---|---:|
| Paires uniques maillage–soubassement | 12 900 |
| Intervalles articulés | 2 400 |
| Évaluations paire/intervalles | 11 520 000 |
| Intervalles AABB tube candidats | 69 |
| Raffinements BVH initiaux | 69 |
| Raffinements BVH adaptatifs supplémentaires | 36 |
| Raffinements BVH au total | 105 |
| Paires finales à borne non positive | **0** |

Les trois groupes de paires qui avaient une borne BVH négative au premier niveau (deux étages avant contre tubes de bras inférieur, et un chemin de bras arrière contre tube d'échappement central) ont tous été subdivisés jusqu'à obtenir des bornes strictement positives.

## 5. Marge minimale et interprétation

La plus petite borne finale est **0,000011 mm** pour `TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1` face au proxy `front_subframe_left_rail`, pendant l'intervalle [165,9 ; 166,0]. C'est environ onze nanomètres : à l'échelle du modèle et des hypothèses, il faut l'interpréter comme une quasi-coïncidence, et non comme une marge mécanique exploitable.

Les minima par famille confirment d'autres zones de dégagement extrêmement faibles : chemins de bras 0,024011 mm, reach/contact 0,026686 mm, adaptateurs de racine 0,031059 mm et matériel yaw 3,530008 mm. Le fait que toutes les bornes soient strictement positives est seulement un résultat mathématique vis-à-vis des enveloppes actuellement modélisées ; la marge est insuffisante et sensible aux incertitudes.

## 6. Limites de l'assemblage et des proxies

- Les 25 composants du soubassement restent des proxies estimés, non une CAO OEM mesurée ni un relevé installé.
- L'écran combine des AABB balayées et, pour les intervalles tube initialement non positifs, une distance BVH triangle–axe échantillonné. Il ne calcule pas le volume balayé exact de tous les maillages contre des surfaces OEM complètes.
- Les 32 solides V6 de contact pneu restent parentés au rotor, et non au deuxième étage télescopique dans la hiérarchie source. Leur suivi mécanique par l'étage doit être résolu dans l'assemblage ; le présent audit ne valide pas ce mouvement de contact.
- La variante télescopique séparée ne qualifie pas l'actionneur, les paliers/liners, la retenue des étages, l'anti-rotation ou la course sous charge.
- Les lois de mouvement sont des animations cinématiques, non une dynamique d'actionneurs ni une commande en boucle fermée.
- Suspension, irrégularité du sol, déformation des pneus, charge véhicule, flexibilité, tolérances, incertitude de métrologie et efforts de contact ne sont pas inclus.

**Décision :** les bornes du modèle proxy sont toutes positives après raffinement, mais la marge minimale quasi nulle n'est pas acceptable comme dégagement de conception. `VEH-04` reste `BLOCKED`, `INT-02` reste `PARTIAL`, `ROB-02` et `MOB-01` restent `BLOCKED`, et `P0-02` / `ROB-01` restent `PARTIAL`. Aucune libération mécanique, fabrication, opération chargée ou autorisation de levage n'est accordée.

## 7. Reproductibilité

- Script : `cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v1.py`
- Rapport : `cad/reports/vehicle/dual_platform_underbody_synchronized_articulated_sweep_v1.json`
- Test : `tests/test_dual_platform_underbody_synchronized_articulated_sweep_v1.py`
- Commande : `blender -b --python cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v1.py`
