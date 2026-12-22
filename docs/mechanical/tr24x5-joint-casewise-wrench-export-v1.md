<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — torseurs de jonction cohérents par cas de charge

**Date :** 22 décembre 2026  
**Statut :** `CASEWISE_WRENCH_EXPORT_VALIDATED_EQUILIBRIUM_NO_CONNECTION_DESIGN`  
**Décision :** `USE_AS_CASEWISE_LOAD_INPUT_PACKAGE_FOR_ENGINEERING_REVIEW_ONLY_NO_STRUCTURAL_RELEASE`

## 1. Pourquoi cet export est nécessaire

Le registre d'interfaces V2 contient des maxima indépendants de résultante de force et de résultante de moment. Ces deux maxima ne se produisent pas nécessairement dans le même cas. Les additionner ou les présenter comme un torseur simultané serait incorrect.

Le nouvel export conserve chaque cas complet, chaque interface et chaque extrémité de membre. Une ligne CSV porte ensemble :

- le vecteur de force global `Fx, Fy, Fz` en N ;
- le vecteur de moment global `Mx, My, Mz` en N·mm ;
- le cas exact et ses paramètres ;
- le point de référence FEM ;
- pour une extrémité de poutre, le point physique de cette extrémité et le déport rigide correspondant.

Les efforts des deux côtés d'une jonction interne sont conservés séparément. Ils ne sont pas convertis arbitrairement en charges de boulons, soudures ou plaques.

## 2. Couverture exportée

| Élément | Quantité |
|---|---:|
| Cas complets calculés | 1 458 |
| Interfaces | 8 |
| Lignes de torseurs | 20 412 |
| Jonctions internes | 4, chacune avec les actions de tous ses membres connectés |
| Réactions de sol | 4 appuis, chacun avec sa réaction par cas |

Le balayage reprend les profils candidats du calcul poutres, les deux idéalisations d'appui (`fixed` / `pinned`), les excentricités `ex = −120, 0, +120 mm`, la sensibilité transversale `ey = −50, 0, +50 mm` et les multiplicateurs `1,0 / 1,5 / 2,0`. Ces multiplicateurs sont des sensibilités du modèle, pas des coefficients réglementaires de combinaison ou de sécurité.

## 3. Deux points de réduction : référence FEM et extrémité physique

Pour un bras rigide `r` entre le nœud de référence et l'extrémité physique :

`F_reference = F_physique`

`M_reference = M_physique + r × F`

Le CSV contient les deux torseurs. Les moments sont convertis de N·m vers N·mm pour être cohérents avec les coordonnées en millimètres. La vérification du transport porte sur chaque ligne de membre :

| Contrôle | Résidu maximal |
|---|---:|
| Position physique − référence − déport | 0 mm |
| Force de référence − force physique | 0 N |
| Moment transporté | 1,75 × 10⁻¹⁰ N·mm |

Le signe d'action d'extrémité du solveur est conservé. Pour appliquer une charge au corps libre d'un assemblage, il faut choisir le côté de coupe correct et respecter action–réaction.

## 4. Équilibre aux nœuds internes

Pour chaque cas, les actions d'extrémité des membres raccordés sont additionnées au même nœud de référence FEM. Les résidus maximaux sur les 5 832 groupes interface/cas internes sont :

| Contrôle | Résidu maximal |
|---|---:|
| Force globale | 9,33 × 10⁻¹⁰ N |
| Moment global | 2,54 × 10⁻¹¹ N·m |

Les quatre réactions de plancher sont exportées séparément ; elles ne sont pas incluses dans la somme des actions de nœuds internes.

## 5. Enveloppes de référence et simultanéité

| Interface | Résultante de force maximale | Résultante de moment maximale |
|---|---:|---:|
| Jonction haute gauche / droite | 9,229 kN | 1,464 kN·m |
| Jonction montant–base gauche / droite | 13,843 kN | 0,927 kN·m |
| Chacun des quatre appuis de sol | 13,853 kN | 0,645 kN·m |

Ces colonnes donnent les maxima indépendants. Pour connaître le moment qui accompagne une force maximale — ou la force qui accompagne un moment maximal — le résumé JSON conserve les deux torseurs concurrents complets avec leur `case_index`, le rôle du membre, le point et les autres paramètres du cas.

À la jonction montant–base, les actions de membre sont distinctes : montant, demi-traverse avant et demi-traverse arrière. Il ne faut pas remplacer ces trois actions par un unique effort de dimensionnement sans définir le corps libre et la topologie de liaison.

## 6. Fichiers

- Exporteur : `simulation/experiments/mechanical-design/export_tr24x5_joint_casewise_wrenches_v1.py`
- CSV normalisé : `simulation/results/tr24x5_joint_casewise_wrenches_v1/tr24x5_joint_casewise_wrenches_v1.csv`
- Résumé et contrôles : `simulation/results/tr24x5_joint_casewise_wrenches_v1/tr24x5_joint_casewise_wrenches_v1.json`
- Fiche d'entrées mise à jour : `simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json`
- Tests : `tests/test_tr24x5_joint_casewise_wrenches_v1.py`

Reproduction :

```bash
python3 simulation/experiments/mechanical-design/export_tr24x5_joint_casewise_wrenches_v1.py
python3 simulation/experiments/mechanical-design/audit_tr24x5_connection_local_fea_readiness_v1.py
pytest -q tests/test_tr24x5_joint_casewise_wrenches_v1.py
```

## 7. Limites

Cet export est un paquet de charges du modèle poutres 3D avec bras rigides. Il ne fournit ni combinaison réglementaire de charges, ni résistance de liaison, ni capacité de platine/soudure/boulon/ancrage, ni comportement local de paroi mince, contact ou béton. Les profils restent des candidats non retenus et les conditions d'appui `fixed` / `pinned` sont des idéalisations.

Le précontrôle reste bloquant tant que la topologie, les profils, les matériaux, les détails d'assemblage, le support, les combinaisons de charges et la formulation de la FEA locale ne sont pas définis. **Aucune fabrication ni mise en charge n'est autorisée à partir de cet export.**
