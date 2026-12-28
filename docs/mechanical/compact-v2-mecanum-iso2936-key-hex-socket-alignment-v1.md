# Compact V2 — jeu d'orientation entre clé ISO 2936 AF4 et empreinte hexagonale M6

**Date :** 28 décembre 2026  
**Statut :** `PARAMETRIC_KEY_SOCKET_ALIGNMENT_SCREEN_COMPLETE`  
**Décision :** dans une section polygonale enveloppe répondant simultanément à `AF = 4,00 mm` et `sur-coins = 4,53 mm`, face à une empreinte minimale `AF = 4,020 mm`, le jeu géométrique à alignement parfait est de 0,010 mm par face. Le modèle atteint la limite de contact à environ **0,5438°** de désalignement relatif. Cela met en évidence une sensibilité importante, mais ne constitue pas une tolérance d'assemblage ni une validation de clé fabricant.

## 1. Entrées dimensionnelles worst-case

| Dimension | Clé mâle ISO 2936:2014 AF4 | Empreinte femelle ISO 7380-1 M6 |
|---|---:|---:|
| Largeur sur plats nominale/min/max | 4,00 / 3,95 / 4,00 mm | — |
| Largeur sur plats de référence min/max | — | 4,020 / 4,095 mm |
| Largeur maximale sur coins | 4,53 mm | dérivée de la cavité hexagonale régulière pour ce pré-écran |

L'association conservatrice retient l'AF maximal de clé et l'AF minimal d'empreinte, soit 4,00 mm et 4,020 mm. Le jeu sur largeur est donc 0,020 mm, ou **0,010 mm par face** si la clé est centrée et parfaitement orientée.

## 2. Modèle de section

La section de clé est approchée par un polygone à 12 sommets : intersection d'un cercle de rayon `e_max/2 = 2,265 mm` (sur-coins maximum) et de six demi-plans de distance `AF_max/2 = 2,000 mm` (sur-plats maximum). Cette construction respecte les deux enveloppes dimensionnelles retenues, mais n'est pas une définition du rayon exact des coins ou de leur profil de fabricant.

L'empreinte est modélisée comme un hexagone intérieur idéal dont l'apothème vaut `AF_socket,min/2 = 2,010 mm`. Pour une rotation relative `δ`, le support maximal de la clé est calculé sur les six normales des faces femelles. La condition géométrique est :

`max_support(key(δ), socket_face_normals) ≤ AF_socket,min / 2`.

La rotation est balayée de 0 à 2° par incréments de 0,025°, et la limite de contact est affinée par dichotomie.

## 3. Résultats

| Désalignement relatif | Support maximal de la clé | Jeu restant par face | Lecture géométrique |
|---:|---:|---:|---|
| 0° | 2,0000 mm | +0,0100 mm | passe |
| 0,10° | 2,00185 mm | +0,00815 mm | passe |
| 0,25° | 2,00462 mm | +0,00538 mm | passe |
| 0,50° | 2,00920 mm | +0,00080 mm | marge presque épuisée |
| **0,5438°** | **2,0100 mm** | **0 mm** | limite de contact |
| 0,75° | 2,01374 mm | −0,00374 mm | interférence du modèle |
| 1,00° | 2,01825 mm | −0,00825 mm | interférence du modèle |

Le désalignement admissible théorique de cette section proxy est donc environ ±0,544° autour de l'orientation idéale (compte tenu de la symétrie 60°). Ce chiffre ne doit pas être transposé directement à un assemblage réel : l'entrée chanfreinée peut faciliter le centrage, tandis que les rayons de coins, les bavures, les revêtements, les défauts d'axe et la torsion du barreau peuvent réduire ou modifier la fenêtre d'insertion.

À désalignement nul, le jeu radial garanti dans toute direction pour une erreur de centrage du centre de clé est au plus 0,010 mm. La marge de translation et la marge d'angle ne sont pas indépendantes ; la courbe de jeu restant doit être utilisée pour toute analyse combinée.

## 4. Interprétation pratique

L'empreinte M6 et la clé L AF4 forment un ajustement géométrique très serré aux pires limites dimensionnelles combinées. Le modèle suggère qu'une mise en place manuelle exige une bonne orientation des plats ; il ne prouve pas que l'opérateur ne puisse pas aligner la clé, ni qu'une référence commerciale donnée présente exactement cette section. Aucune tolérance d'orientation n'est donc libérée.

Ce calcul porte uniquement sur la section de clé engagée dans l'empreinte. Il n'ajoute pas le coude, la branche longue, l'enveloppe véhicule, la main ou le swing de l'outil ; ces aspects relèvent des audits L-key séparés.

**Décision :** pré-écran dimensionnel et d'indexation uniquement. Aucune clé fournisseur ni vis n'est sélectionnée ; pas d'acceptation d'accès outil, de libération de fabrication, structurelle ou d'opération chargée. `ROB-02` reste `BLOCKED`.

## 5. Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.py
python3 -m pytest -q tests/test_mecanum_iso2936_key_hex_socket_alignment_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json`
- Balayage CSV : `simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.csv`
- Test : `tests/test_mecanum_iso2936_key_hex_socket_alignment_v1.py`

## 6. Références

- ISO 2936:2014, Tableau 1 — limites AF et sur-coins pour clé mâle de 4 mm.
- ISO 7380-1:2022, Tableau 1 — empreinte hexagonale M6, limites sur plats 4,020–4,095 mm reprises dans l'écran de tête M6.
