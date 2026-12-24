<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — relevé des enveloppes d’accès et audit des preuves

**Statut initial :** `NOT_SURVEYED`  
**Périmètre :** accès au montage, aux outils, à l’inspection et à la maintenance des trois concepts de liaison pied–bâti.

## Pourquoi ce registre existe

Les maquettes A/B/C précédentes sont des marqueurs topologiques sans épaisseur, construits autour de sections proxy. Elles permettent une comparaison de principe, mais ne permettent pas de mesurer un dégagement physique ni de démontrer qu’une torche, une clé, un appareil CND ou un opérateur peut atteindre une zone.

Le présent registre fournit donc 21 fiches d’entrée : 7 critères pour chacune des trois architectures. Les champs sont laissés vides tant qu’aucune géométrie réelle, enveloppe d’outil, procédure ou preuve n’est disponible.

## Fichiers

- Modèle d’entrée : `simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_envelope_input_template_v1.json`
- Audit : `simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_envelope_v1.py`
- Résultat : `simulation/results/tr24x5_v3_base_foot_access_envelope_audit_v1/tr24x5_v3_base_foot_access_envelope_audit_v1.json`
- Tests du modèle : `tests/test_tr24x5_v3_base_foot_access_envelope_input_template.py`
- Tests de l’audit : `tests/test_tr24x5_v3_base_foot_access_envelope_audit.py`

## Contenu de chaque fiche

Chaque vérification demande une méthode, une référence de géométrie source, une référence d’outil ou d’équipement, un critère d’accès ou de séquence, l’identité du réviseur, une date et des références de preuve. Les valeurs de dégagement exigé et mesuré/simulé ne doivent être renseignées que si les enveloppes réelles et la base de mesure sont définies.

`NOT_APPLICABLE` exige une justification. `PASS` exige un dossier d’évidence renseigné, un résultat d’obstruction compatible et une base de dégagement définie ou explicitement non requise. Un contrôle incomplet ne peut pas être converti en `PASS`.

## Résultat de référence

Au premier audit du modèle vierge : **0 fiche complète sur 21**. Le statut attendu est `BLOCKED_INCOMPLETE_ACCESS_EVIDENCE`. C’est le résultat honnête tant que les relevés et preuves n’ont pas été fournis.

L’audit vérifie la complétude et la cohérence interne des déclarations ; il ne valide pas indépendamment les documents référencés. Même un accès déclaré `PASS` ne constitue pas une validation structurelle.

## Séquence d’utilisation

1. Dupliquer le modèle d’entrée dans le cadre du relevé réel et conserver une copie vierge de référence.
2. Utiliser les profils métalliques, détails d’assemblage, outils, gabarits et méthodes d’inspection réellement prévus.
3. Ajouter les références aux modèles CAO assemblés, simulations d’enveloppe, procédures et observations datées.
4. Justifier chaque champ non applicable ; ne pas assimiler une valeur inconnue à zéro.
5. Régénérer le rapport et traiter tous les éléments incomplets ou incohérents.

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_envelope_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_access_envelope_input_template.py tests/test_tr24x5_v3_base_foot_access_envelope_audit.py
```

## Limites d’autorisation

Ce registre ne sélectionne aucune architecture et n’autorise ni dimensionnement de liaison, ni FEA structurelle, ni conception d’ancrage, ni fabrication, ni mise en charge. Ces décisions exigent leurs propres données et revues techniques.
