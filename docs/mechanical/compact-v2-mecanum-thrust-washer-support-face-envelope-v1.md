<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 Mecanum — écran d'enveloppe des faces de rondelle de poussée V1

**Date :** 31 décembre 2026  
**Statut :** `WASHER_ENVELOPE_ONLY_ANTI_ROTATION_AND_RETENTION_OPEN`  
**Décision :** conserver uniquement l'enveloppe OD 12,05 / ID 8,10 mm avec épaisseur hypothétique 0,10 ou 0,125 mm pour une étude ultérieure. Ce résultat ne sélectionne ni rondelle, ni support, ni moyen anti-rotation.

## 1. Objet

Cet audit prolonge l'écran de pile de rondelles `compact-v2-mecanum-roller-thrust-washer-stack-screen-v1.md`. Il confronte trois diamètres extérieurs d'enveloppe de rondelle aux faces annulaires des supports proxy et aux dimensions extrêmes de la bague C93200 précédemment étudiée.

Les fonctions restent distinctes : le pin fixe doit être retenu dans son support ; la bague doit être retenue positivement dans le galet ; et le galet/bague tournants doivent transmettre leur poussée axiale à un élément stationnaire. Le présent travail ne ferme que la compatibilité de surfaces projetées et l'enveloppe axiale d'une rondelle théorique.

## 2. Base géométrique re-mesurée

L'audit ouvre la scène candidate indépendante PR #48 et reconstruit les axes par PCA dans le repère local de chaque module. Les inventaires doivent correspondre à 72 galets, 72 pins et 144 extrémités de support réparties sur huit roues.

| Mesure issue des maillages proxy | Résultat |
|---|---:|
| Alignement minimal de l'axe du pin avec l'axe du galet (valeur absolue du produit scalaire) | > 0,9999999999996 |
| Alignement minimal de la normale de face du support avec l'axe du galet | > 0,9999999999996 |
| Décalage maximal d'axe du pin | 0,0000031 mm |
| Décalage maximal de l'axe du support | 0,0000080 mm |
| Épaisseur du support proxy | 2,000 mm nominale |
| Jeu mesuré galet/support sur les 144 extrémités | 0,249915–0,249989 mm |
| Écart maximal au jeu de référence 0,25 mm | 0,000085 mm |

Les chiffres décrivent les maillages d'étude, et non des pièces physiques mesurées. La scène source est hachée avant et après l'audit ; son SHA-256 est inchangé.

## 3. Hypothèses d'enveloppe

L'écran compare :

- diamètre intérieur de rondelle : 8,10 mm ;
- diamètres extérieurs : 11,80 / 12,00 / 12,05 mm ;
- épaisseurs : 0,10 / 0,125 mm, reprises de l'écran de tolérance précédent ;
- jeu par extrémité : 0,25 mm nominal, avec ±0,05 mm pour ce scénario exploratoire ;
- tolérance d'épaisseur : ±0,02 mm par rondelle.

La face de bague utilisée pour le calcul est l'anneau le plus défavorable issu de la plage catalogue déjà référencée : OD minimum 12,05 mm et ID maximum 8,025 mm. La face du support est idéalisée comme un anneau OD 12,00 mm / alésage 8,08853 mm, selon les propriétés du proxy.

Les aires d'intersection sont calculées en 2D comme des recouvrements d'anneaux concentriques. Aucune pression, déformation ou capacité de contact n'est calculée.

## 4. Résultats de recouvrement

| OD d'enveloppe | Rondelle supportée par le support | Couverture de face du support | Couverture de face de bague | Débord radial au-delà du support | Décision géométrique exploratoire |
|---:|---:|---:|---:|---:|---|
| 11,80 mm | 100 % | 93,71 % | 91,12 % | 0 mm | Insuffisant pour le seuil de recouvrement 98 % |
| 12,00 mm | 100 % | 99,76 % | 97,02 % | 0 mm | Bague insuffisamment couverte |
| 12,05 mm | 98,49 % | 99,76 % | 98,50 % | 0,025 mm | Passe les deux seuils exploratoires de 98 % |

L'OD 12,05 mm est le seul des trois enveloppes qui couvre au moins 98 % des deux faces idéalisées. Il dépasse toutefois de 0,025 mm radialement le diamètre extérieur du support proxy ; environ 1,51 % de la face de rondelle n'est donc pas soutenue par cette face annulaire. Le résultat ne permet pas de conclure que ce très faible débord est acceptable sous charge.

Le jeu radial calculé entre l'ID théorique de 8,10 mm et le pin proxy Ø7,88853 mm est d'environ 0,1057 mm par côté. Il s'agit d'une différence nominale de diamètres, sans chaîne de tolérances d'alésage, coaxialité, faux-rond ou dilatation.

## 5. Jeu axial et dégagement entre voisins

Pour l'OD 12,05 mm, les deux épaisseurs conservent un jeu résiduel positif au pire cas selon les tolérances hypothétiques :

| Épaisseur par côté | Jeu résiduel nominal par extrémité | Jeu résiduel minimal par extrémité dans le scénario |
|---:|---:|---:|
| 0,10 mm | environ 0,15 mm | environ 0,08 mm |
| 0,125 mm | environ 0,125 mm | environ 0,055 mm |

Le calcul conservatif voisin utilise une sphère circonscrite à chaque enveloppe de rondelle (OD maximal et épaisseur maximale) pour borner la séparation des centres. La marge minimale calculée sur les huit roues est de 7,770 mm. C'est une borne d'enveloppe conservative entre sites proxy ; ce n'est pas une vérification d'interférence BVH/Boolean de solides de rondelles intégrées, ni une preuve d'accès d'outil ou de mouvement d'installation.

Au total, le CSV trace 864 lignes : 144 extrémités de support × 3 diamètres extérieurs × 2 épaisseurs.

## 6. Décision et portes ouvertes

L'OD 12,05 / ID 8,10 mm est une enveloppe théorique à reprendre, pas une pièce standard choisie. Le support ne comporte toujours aucune poche, languette, méplat, clavette ou autre géométrie anti-rotation pour immobiliser la rondelle. Une rondelle libre peut suivre le galet par frottement et ne constitue donc pas une butée fixe garantie.

Avant toute sélection, il faut définir et vérifier :

1. le support/carrier réel et une capture anti-rotation positive de la rondelle ;
2. le plan fournisseur de la rondelle (dimensions, épaisseur, tolérances, planéité et matière) ;
3. la retenue positive de la bague dans le galet dans les deux directions ;
4. la charge axiale, la vitesse relative et le cycle de service ;
5. la lubrification, l'usure, la température et la méthode de maintenance ;
6. l'accès de service, la séquence de montage et la validation physique de l'assemblage.

**ROB-02 et MOB-01 restent `BLOCKED`.** Aucune capacité de poussée, durée de vie, validation tribologique, FEA, fabrication ou opération chargée n'est autorisée par cet écran.

## 7. Reproduction et artefacts

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_thrust_washer_support_face_envelope_v1.py
python3 -m pytest -q tests/test_mecanum_thrust_washer_support_face_envelope_v1.py
```

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_thrust_washer_support_face_envelope_v1.py`
- JSON : `simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.json`
- CSV : `simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.csv`
- Tests : `tests/test_mecanum_thrust_washer_support_face_envelope_v1.py`
- Scène source indépendante : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend`
- Études amont : `compact-v2-mecanum-pin-axial-retention-thrust-screen-v1.md` et `compact-v2-mecanum-roller-thrust-washer-stack-screen-v1.md`
