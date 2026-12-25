<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — étude d'interface entre le pivot de lacet et la poutre de bras

**Statut : `BEAM_ROOT_INTERFACE_SCREEN_BLOCKED`**  
**Date : 25 décembre 2026**  
**Étude amont :** `compact_v2_mecanum_yaw_bearing_cartridge_study_v1`  
**Scène candidate :** `compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v1.blend`

## But de l'étude

La cartouche de lacet précédente avait passé un dépistage géométrique, mais ne définissait pas comment une poutre de bras réelle se raccorde au moyeu tournant. Cette étude teste une poutre à section constante, un motif de quatre boulons et un raccord intégré entre le patin déporté et le moyeu d'arbre.

La variante est conservée comme étude de conception bloquée. Elle ne remplace pas la scène de cartouche de lacet qui sert de référence géométrique. Le fait de produire une scène et un rapport n'est pas une validation d'assemblage.

## Géométrie candidate

- Huit modules, deux robots, huit poutres et huit patins d'adaptation.
- Poutre proxy pleine : 146 × 54 × 16 mm, section constante pendant le lacet.
- Patin proxy : 56 × 56 × 5 mm.
- Quatre trous de passage Ø5,5 mm dans chaque poutre et patin, motif 32 × 30 mm. « M5 » ne désigne ici qu'un encombrement de passage : aucun boulon n'est choisi.
- Moyeu annulaire intégré à la pièce d'adaptation : Ø24 / alésage Ø10,2 mm ; arbre proxy Ø10 mm prolongé à 39 mm.
- Pont local de transfert moyeu-patin : 22 × 18 × 5 mm, fusionné géométriquement avec le patin et le moyeu.
- Le plan de racine est surélevé au-dessus de la chape fixe. Le déport transversal du bras est asymétrique suivant le côté du véhicule afin d'essayer de contourner l'enveloppe schématique d'échappement.

Ce sont des cotes de conditionnement CAO, pas des dimensions calculées à partir des efforts.

## Résultat du dépistage

Le rapport de validation rouvre la scène Blender enregistrée et teste les interfaces exactes ainsi que le balayage des 181 images pour les 16 pièces nouvelles ou modifiées. Les composants de cartouche inchangés conservent leur propre validation indépendante, référencée dans le rapport.

Le résultat global reste **bloqué** :

- le dégagement AABB vis-à-vis des 176 maillages d'entraînement Mecanum ne montre pas de collision pour les nouvelles pièces ;
- le balayage contre les enveloppes de sous-caisse détecte encore des recouvrements, dont l'enveloppe d'échappement constitue un obstacle déterminant ;
- certaines interfaces exactes gardent des volumes d'intersection positifs entre les éléments de racine ;
- l'intégration géométrique du moyeu et du patin ne constitue pas un assemblage boulonné ou fretté dont le transfert de couple est justifié.

Les nombres exacts, les paires fautives, les jeux et les empreintes de fichiers sont consignés dans `compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1_validation.json`. Les boîtes englobantes sont un dépistage conservateur ; elles ne prouvent ni contact réel ni dégagement dynamique avec flexion.

## Décision d'ingénierie

Ne pas retenir cette variante pour une conception détaillée, un mouvement en charge ou une fabrication. Le réglage de la seule hauteur du patin ne résout pas simultanément les contraintes du carter de sous-caisse, de l'échappement, de la chape fixe et des tiges de guidage. La prochaine itération doit reprendre l'implantation locale du pivot et le chemin de charge de la racine ensemble, plutôt que déplacer encore le patin isolément.

À définir avant toute qualification : section réelle de poutre, type de profilé, liaison positive arbre-moyeu, retenue axiale, fixations du pont et du patin, roulement catalogue, tolérances, matériau, frein/entraînement du lacet, efforts de contact et cas de charge du véhicule.

## Autorisations

Les indicateurs de sélection de fixations, d'approbation du groupe de boulons, d'approbation structurelle, de FEA, de mouvement en charge, de levage de véhicule et de libération de fabrication restent à `false`. Aucun essai en charge, levage réel ou fabrication n'est autorisé par cette étude.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_beam_root_fastener_interface_study.py
```

Rapports :
- `cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1.json`
- `cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1_validation.json`

Rendu : `assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1/beam_root_fastener_interface.png`.
