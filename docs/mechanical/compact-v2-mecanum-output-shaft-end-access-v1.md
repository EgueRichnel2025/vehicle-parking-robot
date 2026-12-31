# Compact V2 Mecanum — accessibilité des extrémités d'arbres de sortie (V1)

**Date : 31 décembre 2026**  
**Statut : extrémités d'arbres en retrait dans les enveloppes voisines ; aucune portée de retenue externe démontrée.**

## 1. Objet et continuité

Cette étude suit l'écran d'accès à la retenue des bagues intérieures 62/22. Elle vérifie où se terminent réellement les huit arbres continus Ø22 de la scène de logement 62/22, par rapport aux enveloppes gearbox et aux plaques de carrier adjacentes. L'objectif est de vérifier si un écrou, un circlip ou un collier externe pourrait être ajouté sans revoir l'architecture des pièces voisines.

Scène inspectée en lecture seule :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend`

Le script `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_output_shaft_end_access_v1.py` rouvre la scène, mesure les boîtes englobantes monde des arbres et voisins, contrôle la topologie et réalise des booléens EXACT entre chaque arbre et ses deux plaques carrier. La scène source conserve la même empreinte SHA-256 avant et après.

## 2. Résultats géométriques

Les huit arbres sont des cylindres continus Ø22 × 98 mm environ, fermés/manifold, sans épaulement, gorge, filetage, alésage axial ou autre détail usiné de retenue dans le maillage étudié.

Pour chaque arbre :

- L'extrémité INBOARD est en retrait d'environ **13,000 mm** à l'intérieur de la boîte englobante de l'enveloppe gearbox.
- L'extrémité OUTBOARD est en retrait d'environ **2,371 mm** à l'intérieur de la boîte englobante de la plaque carrier la plus externe.
- Les **16 booléens exacts arbre/plaque carrier** ne trouvent aucune intersection volumique positive ; les seize plaques sont fermées/manifold. Cela confirme que l'arbre passe dans les ouvertures du carrier plutôt que dans sa matière, sans démontrer le jeu radial, l'accès d'outil ou l'assemblage.
- L'enveloppe gearbox est un proxy ouvert/non-manifold (6 composantes, 24 arêtes non-manifold et 24 arêtes de bord sur l'objet représentatif). Son retrait INBOARD est donc une mesure AABB seulement, pas une preuve de collision solide ou de blocage réel.

Les deux extrémités de l'arbre sont ainsi en retrait dans les enveloppes voisines. Du côté OUTBOARD, l'extrémité se termine dans l'épaisseur axiale de la plaque carrier, environ 2,371 mm avant sa face extérieure nominale ; du côté INBOARD, elle se termine dans la zone de l'enveloppe gearbox. L'existence d'un passage coaxial ne signifie pas qu'une portée accessible pour un dispositif de retenue soit présente.

## 3. Décision d'architecture

**Ne pas ajouter un écrou, un circlip, une gorge ou un collier comme retrofit sur la géométrie actuelle.** Aucun des deux bouts d'arbre ne dépasse au-delà de l'enveloppe voisine, et le maillage ne comporte aucune fonction usinée de retenue. Un filetage axial ou un taraudage ne sont pas présents non plus.

La retenue des bagues intérieures doit être conçue conjointement avec :

1. la géométrie finale de l'arbre (épaulement, portée, filetage ou autre solution, à étudier) ;
2. l'accès réel à l'extrémité OUTBOARD à travers/au-delà du carrier ;
3. le raccordement de l'extrémité INBOARD à la gearbox et sa séquence de montage ;
4. les ajustements des bagues, la chaîne de tolérances et le chemin des efforts axiaux.

Cette étude n'impose aucune solution et n'autorise pas de modifier la scène source.

## 4. Limites

- L'arbre Ø22 × 98 mm est un proxy CAO simplifié, pas un plan de pièce ni une définition de matière.
- L'enveloppe gearbox non-manifold est mesurée par AABB uniquement ; sa topologie interdit d'utiliser son booléen comme preuve d'interférence solide.
- Les booléens arbre/carrier indiquent l'absence d'intersection volumique nominale avec la matière des carriers, mais ne valident ni le jeu radial, ni l'alignement, ni la concentricité, ni l'accès d'un outil.
- Aucune séquence d'insertion, tolérance, charge, vitesse, durée de vie, matériau, traitement, FEA, assemblage physique ou essai sous charge n'est défini.
- `ROB-02` et `MOB-01` restent `BLOCKED`. Aucune sélection d'achat, fabrication ou opération chargée n'est autorisée.

## 5. Artefacts

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_output_shaft_end_access_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json`
- Tests : `tests/test_mecanum_output_shaft_end_access_v1.py`
