<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — interférences entre bras mobiles et entraînements Mecanum

**Statut :** `BLOCKED_ARM_SWEEP_INTERSECTS_MECANUM_DRIVE` pour le chemin de bras compact V2 historique à faible hauteur.  
**Date :** 24 décembre 2026.  
**Portée :** toutes les images 1 à 181 de l'animation des huit bras, comparées aux 176 maillages des entraînements Mecanum des deux robots.

## Défaut de validation précédent

Le balayage de déploiement compact V2 déjà présent dans le dépôt contrôlait les enveloppes des bras contre les AABB des obstacles sous caisse du véhicule. Il ne comparait pas les bras aux roues et aux organes de traction de leur propre robot. La scène pouvait donc passer son ancien contrôle sous caisse tout en contenant une collision avec les roues motrices.

## Résultat du nouvel audit

Le nouvel audit a réouvert la scène de packaging Mecanum et échantillonné les 181 images. Les 24 maillages de bras (beam, slide, pad pour les différents coins) sont comparés aux 176 maillages de l'entraînement (arbre, neuf galets par roue, flasques, manchon et axes).

| Mesure | Résultat |
|---|---:|
| Première image avec candidat AABB | 4 |
| Dernière image avec candidat AABB | 178 |
| Maximum de paires candidates AABB dans une image | 244 |
| Total des paires AABB sur 181 images | 18 220 |
| Paires AABB à chacun des keyframes 31 / 76 / 91 / 106 / 151 | 84 |
| Intersections Boolean Exact positives à chacun de ces keyframes | 72 |
| Volume d'intersection exact maximal à ces keyframes | 5 539,134 mm³ |
| Intersections positives exactes cumulées sur ces cinq keyframes | 360 |

Les images 1 et 181, où les bras sont repliés, ne présentent pas de candidat AABB. Les poses intermédiaires de pivotement, d'extension et de retour en revanche présentent des intersections exactes. Le conflit ne peut donc pas être résolu par le seul contrôle de la pose repliée.

## Conséquence

Le bras à faible hauteur traverse l'enveloppe de ses propres roues Mecanum lorsque la cinématique le fait pivoter latéralement. Ajouter des dégagements au seul longeron ne corrige pas cette collision : le chemin de mouvement doit changer. Une option candidate consiste à lever temporairement le pivot et le bras au-dessus du sommet des roues avant le pivotement, puis à abaisser le pad une fois sorti de l'enveloppe de la roue. Cette nouvelle séquence est explorée dans `compact-v2-mecanum-pivot-lift-arm-path-study-v1.md`.

Cet audit identifie les intersections dans les maquettes actuelles. Il ne choisit pas le pivot, la course, l'actionneur ou la structure qui corrigerait le défaut.

## Fichiers et reproduction

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_arm_sweep_interference_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_arm_sweep_interference_v1/compact_v2_mecanum_arm_sweep_interference_v1.json`
- Paires exactes : `simulation/results/compact_v2_mecanum_arm_sweep_interference_v1/compact_v2_mecanum_arm_sweep_interference_pairs_v1.csv`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_arm_sweep_interference_v1.py
```

Les volumes sont ceux des maillages proxies du modèle, pas une mesure physique ou un calcul de déformation. Le chemin de bras historique reste bloqué pour tout mouvement chargé.
