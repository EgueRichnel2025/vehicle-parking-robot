<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — contrôle qualité des données brutes synchronisées v1

**Statut :** outil logiciel de prévalidation ; aucune donnée physique fournie et aucun essai autorisé.

## Objectif

Le protocole d'acquisition v1 définit les capteurs, l'horloge matérielle, les fréquences et la traçabilité attendue. Ce validateur contrôle les fichiers CSV exportés par une future DAQ avant toute analyse mécanique ou thermique.

Commande depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/validate_tr24x5_raw_acquisition_data_v1.py
```

Pour analyser un export :

```bash
python3 simulation/experiments/mechanical-design/validate_tr24x5_raw_acquisition_data_v1.py --input chemin/vers/export.csv --output chemin/vers/rapport.json
```

Le modèle d'entrée reprend l'en-tête de `tr24x5_drive_cycle_measurements_template_v2.csv`. Le validateur n'ajoute aucune mesure au gabarit.

## Contrôles appliqués

- présence des colonnes d'identité, de compteur, de temps monotone et de qualité ;
- identifiant de test et identifiant d'horloge DAQ constants dans un même fichier ;
- compteur entier strictement croissant, détection des trous de séquence ;
- temps monotone strictement croissant et régularité des intervalles autour de leur médiane ;
- horodatage ISO-8601 avec fuseau ;
- valeurs numériques présentes finies (pas de NaN ou d'infini) ;
- drapeaux de saturation, écrêtage, perte d'échantillons, invalidité, dépassement et erreur d'horloge ;
- présence des références d'étalonnage dans les lignes exportées.

Un champ de mesure vide reste vide : le validateur ne l'interpole pas. Les seuils d'intervalle sont un contrôle de cohérence générique ; la fréquence et la tolérance finales doivent être liées à la configuration DAQ effectivement choisie.

## Statuts

- `EMPTY_NO_MEASUREMENTS` : gabarit vide ; le contrôle de qualité échoue volontairement car il n'existe aucune donnée.
- `RAW_DATA_INTEGRITY_PASS` : contrôles logiciels de cohérence satisfaits.
- `RAW_DATA_REVIEW_REQUIRED` : au moins un contrôle de qualité échoue.

Les incohérences structurelles majeures (compteur dupliqué, horloge changeante, temps non monotone, valeur non finie) lèvent une erreur plutôt que de produire un rapport de réussite.

## Limites

Un résultat `RAW_DATA_INTEGRITY_PASS` ne certifie ni l'étalonnage réel des capteurs, ni le budget d'incertitude, ni la synchronisation physique entre convertisseurs, ni la sécurité du banc, ni la conformité du mécanisme. Les drapeaux de saturation et de perte dépendent de l'export DAQ. Les limites électriques pleine échelle doivent être ajoutées lorsque le matériel exact sera choisi.

Les fixtures synthétiques des tests servent uniquement à vérifier le logiciel ; elles ne sont pas des essais du mécanisme. Aucun capteur n'est sélectionné, aucun achat n'est recommandé et aucune donnée expérimentale n'est créée.
