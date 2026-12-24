<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — maquettes CAO comparatives des pieds de base

**Statut :** `SCHEMATIC_MOCKUP_ZERO_THICKNESS_CONNECTOR_MARKERS_NOT_FOR_FABRICATION`  
**Sélection :** aucune — les trois architectures restent ouvertes.

## Objet

Trois scènes Blender distinctes illustrent les familles de liaison pied–bâti décrites dans l'étude d'architecture V3. Chaque vue représente le nœud gauche du bâti inférieur comme exemple représentatif ; elle ne constitue pas un assemblage complet ou symétrique validé.

Les enveloppes des longerons, de la traverse et du pied proviennent du manifeste CAO V3 existant. Les longerons sont recadrés localement pour rendre le nœud lisible : ce recadrage est un artifice de présentation, pas une coupe de profilé ni une définition d'extrémité. Les membres restent des enveloppes proxy et non des sections métalliques sélectionnées.

## Variantes visualisées

| Variante | Principe représenté | Maquette native |
|---|---|---|
| A — Semelle continue sous bâti | Une surface continue relie visuellement les trois membres du nœud | `continuous_underframe_shoe.blend` |
| B — Trois sièges et cassette | Trois surfaces locales distinctes correspondent aux zones d'interaction AABB recensées | `three_local_seats_and_node_cassette.blend` |
| C — Sabot démontable à joues | Une semelle et des joues latérales illustrent le principe d'enveloppement des membres | `demountable_clamping_shoe.blend` |

Chaque variante possède également un export `.glb` pour inspection hors Blender et un rendu PNG. Le manifeste `tr24x5_v3_base_foot_architecture_mockups_v1.json` relie les trois formats à l'option correspondante.

## Convention graphique et limites

Les pièces de liaison sont des surfaces sans épaisseur, accompagnées de petits contours cylindriques purement graphiques. Les compteurs du manifeste indiquent zéro pièce physique de connecteur pour les trois scènes. Aucune épaisseur de platine, gousset, joue ou siège n'est définie.

Le décalage vertical de −35 mm sert uniquement à écarter les surfaces de connecteur dans l'image. Ce n'est ni un jeu réel, ni une cale, ni un ajustement de montage. Il ne faut pas l'utiliser dans un plan, un calcul ou un relevé dimensionnel.

Les scènes ne contiennent pas de trous, boulons, axes, cordons de soudure, ancres, nuance matière, précharge, friction, tolérance ou géométrie de dalle. Les marqueurs ne représentent ni les fixations au bâti, ni l'ancrage au béton. Aucun calcul de résistance ou de rigidité n'est effectué ; aucune FEA, fabrication ou mise en charge n'est autorisée par ces maquettes.

## Fichiers

Dossier : `cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/`

- Générateur : `cad/robot/builders/build_tr24x5_v3_base_foot_architecture_mockups_v1.py`
- Manifeste : `tr24x5_v3_base_foot_architecture_mockups_v1.json`
- Rendus : `renders/continuous_underframe_shoe.png`, `renders/three_local_seats_and_node_cassette.png`, `renders/demountable_clamping_shoe.png`
- Exports natifs et d'échange : les trois `.blend` et les trois `.glb` du dossier.

Régénération depuis la racine du dépôt :

```bash
blender -b -t 2 --python cad/robot/builders/build_tr24x5_v3_base_foot_architecture_mockups_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_architecture_mockups.py
```

**Décision :** utiliser uniquement ces scènes pour comparer visuellement les principes et préparer une revue d'architecture. Ne pas les traiter comme des pièces dimensionnées ou des données de fabrication.
