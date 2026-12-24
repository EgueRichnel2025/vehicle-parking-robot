<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — revue d’accès montage et inspection

**Statut :** `QUALITATIVE_ACCESS_REVIEW_OPEN_NO_GEOMETRIC_CLEARANCE_PROOF_NO_SELECTION`  
**Décision :** aucune architecture retenue.

## Objet

Cette grille prépare une revue comparative des trois familles de liaison pied–bâti déjà représentées par des maquettes CAO schématiques : semelle continue (A), sièges locaux et cassette (B), sabot démontable à joues (C).

Elle couvre 7 points pour chaque option : séquence d’assemblage, accès de soudage, accès aux outils de boulonnage, inspection visuelle, contrôle non destructif, maintenance/démontage et protection anticorrosion. Les 21 vérifications restent ouvertes.

## Limite essentielle

Les maquettes utilisent des surfaces sans épaisseur et des membres proxy. Elles ne prouvent pas les dégagements physiques, la portée d’un outil, la faisabilité d’une position de soudage, la couverture CND ou la possibilité de maintenance. Aucun score ni classement n’est donc produit.

## Conditions de clôture

Il faudra disposer des sections réelles et de leurs épaisseurs, des détails de connexion proposés, des enveloppes d’outils, des séquences de montage, des méthodes d’inspection et des procédures de protection anticorrosion et de maintenance. Les interfaces doivent ensuite être vérifiées sur une géométrie assemblée avec tolérances et jeux explicitement définis.

## Fichiers

- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_access_review_v1.py`
- Registre JSON : `simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json`
- Grille Markdown : `simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.md`
- Tests : `tests/test_tr24x5_v3_base_foot_access_review.py`

Régénération :

```bash
python3 simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_access_review_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_access_review.py
```

## Suite — relevé vérifiable des enveloppes d’accès

Les 21 contrôles ouverts disposent maintenant d’un modèle d’entrée et d’un audit de complétude dédiés. Voir `docs/mechanical/tr24x5-v3-base-foot-access-envelope-input-v1.md`. Le modèle vierge donne `0/21` fiche complète et bloque la revue tant que les outils, géométries et preuves réelles ne sont pas renseignés.

## Revue géométrique conservatrice

La suite de la grille est maintenant outillée par `docs/mechanical/tr24x5-v3-base-foot-access-geometry-audit-v1.md`. Le nouveau relevé accepte des enveloppes AABB d’accès et d’obstacle, leurs sources et le seuil de dégagement. Le résultat initial reste bloqué sur 21/21 contrôles incomplets ; aucune dimension de tool ou de section n’a été supposée.
