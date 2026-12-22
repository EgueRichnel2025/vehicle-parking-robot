<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — atlas conceptuel des interfaces de liaison

**Date :** 22 décembre 2026  
**Statut :** `CONNECTION_INTERFACE_CONCEPT_ENVELOPES_ONLY_NO_FABRICATION_RELEASE`  
**Décision :** `INTERFACE_ATLAS_ONLY_DO_NOT_FABRICATE_OR_LOAD`

## 1. Objet de cette étape

Cette étape transforme le registre d'interfaces V2 en une maquette 3D plus localisée. Elle montre les enveloppes de membres, les plans de contact géométriques, les nœuds de référence et les repères qui nécessitent une correction.

Ce n'est **pas** une définition d'assemblage. Aucun composant de liaison fabriqué n'a été dimensionné ou créé : ni platine d'about, ni gousset, diaphragme, raidisseur, cordon de soudure, boulon, trou ou tige d'ancrage. Les surfaces cyan sont des surfaces de référence sans épaisseur. Les lignes ambre délimitent des interfaces ; elles ne représentent pas des soudures.

## 2. Trois familles d'interfaces représentées

| Famille | Quantité | Géométrie d'entrée | Ce que la maquette montre |
|---|---:|---|---|
| Traverse haute ↔ montant | 2 | Recouvrement déclaré 60 × 60 × 80 mm dans le registre | Enveloppes génériques, extrémité physique du montant, nœud FEM et contour d'interface |
| Montant ↔ traverse transversale de base | 2 | Montant 60 × 60 ; membre de base 50 × 50 comme enveloppes candidates minimales | Contact géométrique à Z=60 mm et débord nominal de 5 mm par côté |
| Grille de base ↔ sol | 4 appuis | Enveloppe visuelle de pied existante 160 × 650 × 20 mm | Croisement des membres de base, enveloppe existante et anciens marqueurs bloqués |

Les valeurs 60 × 60, 50 × 50 et 80 × 80 sont des enveloppes issues du constructeur CAO ou des profils candidats du balayage. Aucune de ces sections n'est sélectionnée pour fabrication. L'enveloppe visuelle de pied 160 × 650 × 20 mm est reprise du constructeur CAO existant et ne vaut pas dimensionnement d'une platine.

## 3. Défaut des repères d'ancrage

Dans la CAO d'origine, les marqueurs étaient placés à `Y = ±275 mm`, tandis que la traverse transversale de base de 50 mm d'enveloppe est centrée sur `Y = 0` et s'étend jusqu'à `±295 mm`. Les deux axes de marqueur sont donc à l'intérieur du volume de cette traverse. Ils ne constituent ni des trous ni des positions d'ancrage valides.

Ils sont affichés en rouge dans la vue en plan pour signaler le blocage. Aucun nouvel entraxe d'ancrage n'est proposé : sa définition dépend de la géométrie réelle de la platine, du dégagement des profilés, des efforts ramenés au plan de contact et des caractéristiques de la dalle.

## 4. Paramètres à fermer avant une FEA locale

| Domaine | Données nécessaires |
|---|---|
| Profilés | Section réelle, épaisseur mesurée ou certifiée, rayons de coins, nuance et orientation finale |
| Jonction haute | Coupe/ajustage, mode de transfert, position des renforts internes, accessibilité et contrôle des soudures ou boulons |
| Jonction basse | Préparation de contact, reprise de l'écrasement local de la paroi, goussets/diaphragmes et détails de liaison |
| Pied | Dimensions et épaisseur de platine, continuité avec les deux membres, coulis/contact et plan d'appui |
| Ancrages et dalle | Type, diamètre, classe, entraxes, distances aux bords, profondeur utile, béton, épaisseur de dalle et ferraillage |
| Fabrication | Procédé, séquence, tolérances, qualité d'exécution et niveau d'inspection |

L'étude locale devra ensuite définir les conditions de contact et de liaison, les charges de bord extraites au bon point physique, les non-linéarités nécessaires et une vraie étude de convergence de maillage coques/solides. Le maillage d'éléments poutres de la V2 ne constitue pas une convergence locale.

## 5. Fichiers

- Générateur Blender : `cad/robot/builders/build_tr24x5_bench_connection_interface_concept_v1.py`
- Assemblage : `cad/assemblies/test-benches/tr24x5_bench_connection_interface_concept_v1/`
- Fichier Blender : `tr24x5_bench_connection_interface_concept_v1.blend`
- Export 3D : `tr24x5_bench_connection_interface_concept_v1.glb`
- Élévations : `renders/tr24x5_bench_connection_interface_concept_v1_elevations.png`
- Vue en plan du pied : `renders/tr24x5_bench_connection_interface_concept_v1_foot_plan.png`
- Manifeste : `tr24x5_bench_connection_interface_concept_v1.json`
- Tests : `tests/test_tr24x5_bench_connection_interface_concept_v1.py`

Reproduction :

```bash
blender -b -t 2 --python cad/robot/builders/build_tr24x5_bench_connection_interface_concept_v1.py
pytest -q tests/test_tr24x5_bench_connection_interface_concept_v1.py
```

## 6. Limites et décision

La maquette représente les interfaces et leurs enveloppes uniquement. Elle ne représente pas la raideur réelle des plaques, la flexion locale des parois, le glissement, le prying, la rupture des soudures/boulons, l'arrachement des ancrages, le béton ou les défauts de fabrication.

**Ne pas fabriquer, percer, ancrer ou charger le banc à partir de cet atlas.** L'étape suivante doit obtenir les sections et détails réels, puis construire une géométrie locale exploitable pour l'analyse, sans confondre cette maquette d'interface avec un plan de fabrication.
