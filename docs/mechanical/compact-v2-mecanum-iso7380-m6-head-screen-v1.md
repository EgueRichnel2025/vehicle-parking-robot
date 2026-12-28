# Compact V2 — écran dimensionnel de la tête M6 ISO 7380-1

**Date :** 28 décembre 2026  
**Statut :** `PARAMETRIC_ISO7380_HEAD_SCREEN_COMPLETE_FASTENER_NOT_SELECTED`  
**Portée :** comparaison de l'enveloppe de tête M6 actuellement dessinée avec les dimensions normalisées de la vis à tête bouton ISO 7380-1:2022, puis correction d'un écran de pression sous tête. Aucun produit n'est sélectionné.

## 1. Écart de la maquette existante

La vis de la variante V2/V3 est un proxy cylindrique : tête Ø10 × 4 mm, empreinte hexagonale sur coins Ø4,7 mm et profondeur 2,5 mm. Ces dimensions ne reproduisent pas intégralement une tête bouton M6 ISO 7380-1.

| Caractéristique | Proxy actuel | ISO 7380-1 M6 | Écart/lecture |
|---|---:|---:|---|
| Diamètre de tête | 10,00 mm | 10,07–10,50 mm | proxy 0,07 mm sous le minimum |
| Hauteur de tête | 4,00 mm | 3,00–3,30 mm | proxy 0,70 mm au-dessus du maximum |
| Hexagone | 4,07 mm sur plats estimés | 4,020–4,095 mm sur plats | dimension compatible à titre indicatif |
| Profondeur d'empreinte | 2,50 mm | 2,08–2,26 mm | proxy 0,24 mm au-dessus du maximum |
| Diamètre minimum de face d'appui | non représenté séparément | 9,26 mm | non disponible dans le proxy |

La norme définit explicitement les têtes bouton comme des vis à capacité réduite. Elle retient une capacité en tête égale à 80 % de la capacité ultime du filetage, du fait de la géométrie de tête et de la profondeur d'empreinte. Cette relation concerne la charge ultime en traction ; ce n'est ni une charge de preuve ni une précharge autorisée.

## 2. Correction de la surface d'appui tête/capuchon

L'audit précédent utilisait le diamètre complet de tête Ø10 mm pour calculer une aire annulaire autour du passage Ø6,5 mm :

`A_ancienne = π/4 × (10² − 6,5²) = 45,36 mm²`.

Pour une tête ISO 7380-1 M6, le diamètre minimal de la face d'appui est `dw,min = 0,92 × dk,min = 9,26 mm`. Avec le même passage Ø6,5 mm, l'aire annulaire projetée minimale devient :

`A_ISO = π/4 × (9,26² − 6,5²) = 34,16 mm²`.

L'aire utilisée précédemment était donc environ **1,33 fois** plus grande. À force égale, l'ancien écran sous-estimait d'autant la pression moyenne projetée. À 5 kN hypothétiques, la nouvelle valeur moyenne idéale est environ **146 MPa**, contre 110 MPa dans l'écran historique.

| Force hypothétique | Pression ancienne | Pression ISO, face minimale |
|---:|---:|---:|
| 0,5 kN | 11,0 MPa | 14,6 MPa |
| 1 kN | 22,0 MPa | 29,3 MPa |
| 2 kN | 44,1 MPa | 58,5 MPa |
| 3 kN | 66,1 MPa | 87,8 MPa |
| 5 kN | 110,2 MPa | 146,4 MPa |

Ces pressions sont des moyennes géométriques : elles n'intègrent ni la courbure réelle de la tête, ni la planéité, les rayons, la plasticité, les concentrations locales ou le matériau du capuchon. Elles ne sont comparées à aucun admissible.

## 3. Vérification de la capacité propre de la tête

Une vis M6 ISO 7380-1 ne doit pas être traitée comme une vis cylindrique à tête standard. La norme décrit une capacité ultime en tête limitée à 80 % de la capacité ultime du filetage. Le catalogue pgb confirme également, pour un exemple M6×20 marqué 010.9, que la géométrie réduit la capacité en traction/torsion.

Le modèle ne convertit pas cette limite ultime en précharge admissible : la nuance réelle, le marquage exact de la vis, la référence produit et l'état de serrage ne sont pas sélectionnés. Les précharges de 70 % de charge de preuve étudiées dans le rapport M6 doivent rester des scénarios de sensibilité tant que la tête n'est pas qualifiée.

## 4. Décision et limites

- L'enveloppe existante est un proxy, pas une vis ISO 7380-1 exacte.
- L'aire projetée tête/capuchon est corrigée dans le présent écran.
- Une future enveloppe CAO devra respecter le diamètre extérieur maximal Ø10,5 mm, la hauteur de tête maximale 3,3 mm et les limites d'empreinte ISO 7380-1.
- La face d'appui réelle, la chargeabilité réduite de la tête, la matière du capuchon, la précharge, le couple, l'accès à l'outil, l'arrachement du taraudage, la fatigue et le desserrage restent à vérifier.

**Décision :** aucune vis choisie, aucune précharge ou capacité d'appui approuvée. `ROB-02` reste `BLOCKED`. Aucune fabrication, mise en charge ou opération n'est autorisée.

## 5. Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_head_screen_v1.py
python3 -m pytest -q tests/test_mecanum_iso7380_m6_head_screen_v1.py
```

Artefacts : `simulation/results/compact_v2_mecanum_iso7380_m6_head_screen_v1.json`, `simulation/results/compact_v2_mecanum_iso7380_m6_head_bearing_pressure_v1.csv`, `tests/test_mecanum_iso7380_m6_head_screen_v1.py`.

## 6. Références

- ISO 7380-1:2022, *Fasteners — Button head screws with reduced loadability — Part 1: Hexagon socket button head screws*, notamment §1 et Tableau 1 : https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf
- pgb-Europe, exemple de vis ISO 7380-1 M6×20 classe 010.9 et avertissement sur la chargeabilité réduite : https://www.pgb-europe.com/en-gb/207865/button-screw-010-9-iso7380-1-m6x20
