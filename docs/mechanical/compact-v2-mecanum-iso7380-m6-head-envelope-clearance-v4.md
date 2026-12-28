# Compact V2 — dégagements de l'enveloppe de tête M6 ISO 7380-1 V4

**Date :** 28 décembre 2026  
**Statut :** `ISO7380_V4_HEAD_ENVELOPE_CLEARANCE_SCREEN_COMPLETE`  
**Décision :** l'enveloppe cylindrique maximale Ø10,5 × 3,3 mm de tête M6 est évaluée sur les huit coins dans une scène dérivée V4. L'écran de pose nominale ne trouve pas d'intersection positive parmi 64 paires booléennes exactes. La géométrie est un proxy conservateur d'encombrement et non un modèle produit ISO exact.

## 1. Scène et enveloppe étudiées

Scène candidate : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend`.

La V4 est dérivée de la V3 et remplace uniquement les enveloppes de vis M6. La V3 source reste inchangée. Huit vis proxies conservent l'engagement cible de 10 mm et reçoivent une tête cylindrique d'encombrement maximal :

| Paramètre | Enveloppe V4 |
|---|---:|
| Diamètre de tête maximal | 10,50 mm |
| Hauteur de tête maximale | 3,30 mm |
| Diamètre minimal de face d'appui de référence | 9,26 mm |
| Hexagone maximal sur plats | 4,095 mm |
| Profondeur maximale d'empreinte | 2,26 mm |
| Paroi nominale restante sous empreinte dans l'enveloppe max | 1,04 mm |

Le profil bombé réel ISO 7380-1 est remplacé par un cylindre de diamètre maximal. C'est une enveloppe d'encombrement, pas une géométrie de produit ni une preuve de surface d'appui réelle. Les filets, tolérances et marques de classe restent absents.

## 2. Obstacles inclus

Contrôle sur chacun des huit coins, dans la pose nominale enregistrée :

- 16 maillages de base du châssis proxy ;
- 13 enveloppes sous caisse, y compris celles masquées dans la vue ;
- 16 enveloppes de réducteurs/contrôleurs ;
- pièces adjacentes de chaque coin, dont le monobloc candidat.

Les anciens arbres, moyeux et monoblocs remplacés par les candidats correspondants sont exclus des obstacles de collision afin de ne pas tester les pièces contre leurs propres remplaçants. Les interfaces intentionnelles restent évaluées séparément dans l'étude de construction V4.

## 3. Résultats

| Indicateur | Résultat |
|---|---:|
| Coins contrôlés | 8/8 |
| Paires détectées par recouvrement AABB | 64 |
| Booléens `INTERSECT / Exact` exécutés | 64 |
| Intersections positives > 10⁻⁶ mm³ | 0 |
| Volume positif maximal | 0 mm³ |
| Distance sommet-surface minimale vis/pièces adjacentes | 8,695 mm |
| Distance sommet-surface minimale capuchon/pièces adjacentes | 3,506 mm |
| Distance échantillonnée minimale à la base proxy | 30,371 mm |
| Distance échantillonnée minimale aux enveloppes réducteur/contrôleur | 75,371 mm |
| Distance échantillonnée minimale aux keep-outs sous caisse | 767,856 mm |

Les distances sont calculées entre sommets et triangles des maillages opposés ; elles ne sont pas des minima analytiques continus. Le contrôle booléen Exact ne couvre que les maillages et la pose enregistrée.

## 4. Pression moyenne de face d'appui — correction liée à ISO 7380-1

Le balayage de charge de ce script réutilise maintenant la face d'appui minimale `dw,min = 9,26 mm` et le passage central Ø6,5 mm, soit une aire annulaire de 34,1629 mm², au lieu de l'ancienne surface calculée avec le diamètre extérieur complet Ø10 mm. À titre de sensibilité, pour 2 kN, la traction nominale M6 vaut 99,39 MPa et la pression moyenne projetée tête/capuchon vaut 58,54 MPa. À 5 kN, la pression moyenne atteindrait 146,36 MPa.

Ces chiffres sont des moyennes géométriques uniformes, pas des contraintes locales ni des capacités admissibles. L'effort externe ajouté à la vis suppose que celle-ci reprend 100 % de la charge axiale ; aucune charge de service n'est définie. L'aire de filetage, la rigidité du joint, la précharge et le matériau du capuchon ne sont pas validés.

## 5. Limites et décision

- Aucun déplacement, débattement de suspension, braquage, déformation, empilage de tolérances ou accès réel d'outil n'est simulé.
- Les enveloppes châssis, sous caisse, réducteur et contrôleur ne sont pas une CAO OEM complète.
- Le profil ISO 7380-1 exact, son contact bombé et la tenue ultime réduite de la tête ne sont pas représentés par le cylindre d'encombrement.
- La classe de vis, le fabricant, le revêtement, le lubrifiant, la précharge, le couple, le matériau du capuchon et la charge de service ne sont pas sélectionnés.
- Aucun calcul FEA, essai de charge, inspection de filet ou essai de desserrage n'est réalisé.

**Décision :** écran d'encombrement nominal uniquement ; aucune acceptation véhicule, approbation de capacité, libération structurelle, fabrication ou opération chargée. `ROB-02` reste `BLOCKED`.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.py
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.py
python3 -m pytest -q tests/test_mecanum_iso7380_m6_head_screen_v1.py tests/test_mecanum_iso7380_m6_head_envelope_v4.py tests/test_mecanum_iso7380_m6_head_envelope_clearance_v4.py
```

Artefacts :
- construction V4 : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.py` ;
- audit dégagements V4 : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.py` ;
- résultat JSON : `simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.json` ;
- balayage CSV : `simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.csv` ;
- tests : `tests/test_mecanum_iso7380_m6_head_envelope_v4.py`, `tests/test_mecanum_iso7380_m6_head_envelope_clearance_v4.py`.


## Accès axial à l'outil

Un écran complémentaire de corridor droit pour un embout hexagonal AF4 sur 25 mm est consigné dans `docs/mechanical/compact-v2-mecanum-iso7380-m6-tool-access-v1.md`. Il ne détecte aucune intersection volumique exacte parmi 13 paires AABB candidates sur huit coins, mais son faible jeu d'insertion et l'absence de poignée/porte-embout interdisent de conclure à un accès opérateur ou à une aptitude réelle au serrage.


## Limite d'accès à l'outil

Le corridor droit AF4 de 25 mm ne garantit pas une clé L ISO 2936 au minimum de longueur. Le tableau 1 d'ISO 2936:2014 donne une branche courte nominale de 29 mm avec limite 0/−2, soit 27 mm minimum. Après une insertion maximale de 2,26 mm et la garde de 0,10 mm, seuls 24,64 mm restent disponibles à l'extérieur. Voir `docs/mechanical/compact-v2-mecanum-iso7380-m6-tool-access-v1.md` pour le contrôle dédié ; la branche nominale a 1,64 mm de réserve avant prise en compte du rayon de coude.
