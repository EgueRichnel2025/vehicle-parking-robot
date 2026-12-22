<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — avant-métré géométrique des profilés pour demande de prix

**Date :** 22 décembre 2026  
**Statut :** `PRELIMINARY_NET_MEMBER_TAKEOFF_NO_CUTTING_OR_PROCUREMENT_RELEASE`  
**Décision :** `BUDGETARY_QUOTE_ONLY_NOT_A_FINAL_CUT_LIST`

## 1. But

Le registre fournisseur contenait les sept sections candidates mais aucune quantité ni longueur. Cet avant-métré calcule les longueurs nettes des membres du portique à partir des positions physiques et des déports rigides du modèle poutres 3D V2. Les valeurs donnent une base homogène pour solliciter des prix et comparer les fournisseurs.

Le calcul est relancé directement depuis les constantes du script source `analyze_tr24x5_bench_space_frame_v2.py`, plutôt que de recopier les coordonnées dans un second endroit.

## 2. Longueurs physiques issues du modèle

| Sous-ensemble | Quantité | Longueur nette unitaire | Total net | Base géométrique |
|---|---:|---:|---:|---|
| Traverse supérieure | 1 | 1 000 mm | 1,000 m | X de −500 à +500 mm après déports de bout de 30 mm |
| Montants | 2 | 1 080 mm | 2,160 m | Z de 60 à 1 140 mm |
| Longerons longitudinaux de base | 2 | 1 000 mm | 2,000 m | X de −500 à +500 mm après déports de bout de 30 mm |
| Traverses transversales de base — interprétation continue | 2 | 590 mm | 1,180 m | Y de −295 à +295 mm après déports de bout de 25 mm |

Le modèle FEM représente chaque traverse transversale en deux éléments de 295 mm, séparés au nœud de raccord du montant. Il s'agit d'une subdivision analytique. Le modèle ne dit pas qu'une soudure ou une coupe doit exister à cet endroit. L'avant-métré retient l'interprétation d'une traverse physique continue de 590 mm, et garde l'option des quatre demi-segments de 295 mm dans le JSON à titre de traçabilité.

## 3. Longueurs nettes par référence fournisseur

| Section candidate | Rôle(s) | Débit net géométrique | Longueur totale nette |
|---|---|---|---:|
| RHS 80×60×4 | Traverse supérieure | 1 × 1 000 mm | 1,000 m |
| SHS 80×80×4 | Traverse supérieure | 1 × 1 000 mm | 1,000 m |
| RHS 100×80×5 | Traverse supérieure | 1 × 1 000 mm | 1,000 m |
| SHS 60×60×4 | Montants et base | 2 × 1 080 ; 2 × 1 000 ; 2 × 590 mm | 5,340 m |
| SHS 80×80×5 | Montants et base | 2 × 1 080 ; 2 × 1 000 ; 2 × 590 mm | 5,340 m |
| SHS 100×100×6 | Montants | 2 × 1 080 mm | 2,160 m |
| SHS 50×50×4 | Base | 2 × 1 000 ; 2 × 590 mm | 3,180 m |

Les sections réutilisées dans plusieurs rôles sont regroupées en une seule ligne de devis. Les trois groupes de choix restent alternatifs : un projet fini ne consomme pas toutes les références simultanément.

## 4. Masse théorique indicative

La masse par mètre est calculée sur une section creuse rectangulaire idéale à coins vifs :
`A = B H - (B - 2t)(H - 2t)`, puis `m' = A × 10⁻⁶ × 7 850` kg/m.

| Section | Aire idéale | Masse théorique |
|---|---:|---:|
| SHS 50×50×4 | 736 mm² | 5,778 kg/m |
| SHS 60×60×4 | 896 mm² | 7,034 kg/m |
| SHS 80×80×4 | 1 216 mm² | 9,546 kg/m |
| SHS 80×80×5 | 1 500 mm² | 11,775 kg/m |
| SHS 100×100×6 | 2 256 mm² | 17,710 kg/m |
| RHS 80×60×4 | 1 056 mm² | 8,290 kg/m |
| RHS 100×80×5 | 1 700 mm² | 13,345 kg/m |

Les masses totales par ligne de devis sont dans le manifeste. Elles restent théoriques : les rayons de coins, la soudure longitudinale, l'épaisseur réelle, les tolérances du laminage/formage, le revêtement et les tableaux de masse du fabricant ne sont pas inclus. Ne pas additionner les sept masses de ligne, car les profils sont des options.

## 5. Fichiers et reproduction

- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_preliminary_member_takeoff_v1.py`
- Manifeste : `simulation/results/tr24x5_preliminary_member_takeoff_v1/tr24x5_preliminary_member_takeoff_v1.json`
- Détail CSV : `simulation/results/tr24x5_preliminary_member_takeoff_v1/tr24x5_preliminary_member_takeoff_v1.csv`
- Feuille de prix actualisée : `simulation/inputs/mechanical-design/tr24x5_profile_supplier_quote_lines_v1.csv`
- Tests : `tests/test_tr24x5_preliminary_member_takeoff_v1.py`

Reproduction :
```bash
python3 simulation/experiments/mechanical-design/build_tr24x5_preliminary_member_takeoff_v1.py
pytest -q tests/test_tr24x5_preliminary_member_takeoff_v1.py
```

## 6. Ce qui n'est pas inclus

Cet avant-métré ne comprend pas les plaques de liaison, sièges, goussets, diaphragmes, platines, ancrages ou renforts. Il ne calcule aucune surlongueur de sciage, perte de coupe, kerf, cope, onglet, chanfrein, jeu de soudage, dressage des extrémités, usinage, minimum de commande ou optimisation de barres commerciales. Il n'impose pas de longueur standard 6 m, 12 m ou autre.

Les fournisseurs doivent d'abord chiffrer les longueurs nettes demandées et préciser les barres commerciales disponibles, les services de coupe, les chutes, le coût et le délai. Le plan de débit final sera construit après le choix des profilés et les détails d'assemblage.

**Ne pas transmettre ces longueurs comme instructions de coupe pour fabrication.** Elles sont destinées à un devis budgétaire uniquement ; ni la sélection des profilés, ni le dimensionnement structurel, ni la libération de fabrication ne sont réalisés.
