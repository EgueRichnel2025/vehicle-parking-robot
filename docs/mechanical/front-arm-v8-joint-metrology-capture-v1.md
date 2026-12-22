<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — fiche de collecte métrologique et import contrôlé

**Date :** 15 décembre 2026  
**Statut :** modèle de collecte et importeur ajoutés ; les relevés réels restent à effectuer.

## Fichiers

- Classeur de saisie : `V8_joint_metrology_capture_template.xlsx` (livrable téléchargeable depuis la conversation).
- CSV de saisie de référence : `cad/reports/robot/front_arm_v8_joint_metrology_capture_template_v1.csv`.
- CSV de contexte : `cad/reports/robot/front_arm_v8_joint_metrology_context_capture_template_v1.csv`.
- JSON de contexte alternatif : `cad/reports/robot/front_arm_v8_joint_metrology_context_template_v1.json`.
- Importeur : `simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_capture_import_v1.py`.

Le classeur a trois onglets : `Guide`, `Saisie` et `Contexte`. L'onglet `Saisie` prévoit 81 lignes : trois lectures par chacune des 27 caractéristiques. Les valeurs, stations réellement observées et métadonnées de mesure sont vides par défaut. `Station proposée` est une suggestion d'étiquetage, pas une station mesurée ni une coordonnée X.

## Comment remplir le classeur

1. Dans `Contexte`, renseigner l'identification/provenance des pièces, description de couture, condition de mesure, opérateur et date. Écrire explicitement `non identifiée` ou `non documentée` lorsque l'information est réellement inconnue.
2. Dans `Saisie`, pour chaque ligne, renseigner la station réellement repérée, la lecture en mm, la méthode, l'identifiant de l'instrument, sa résolution et l'incertitude élargie. Les trois observations d'une caractéristique doivent partager une méthode/instrument/résolution/incertitude cohérents, car le schéma actuel stocke une seule fiche de métadonnées par caractéristique.
3. Pour les dimensions et rayons de la section RHS ainsi que la section de poche de selle, reprendre les mêmes trois noms de station dans toutes les lignes d'une même section. Les coordonnées longitudinales exactes seront relevées séparément après choix des datums ; ne pas convertir `front/mid/rear` en valeurs X supposées.
4. Pour les jeux d'extrémité, relever `left/center/right`. Pour les cordons, `section_A/B/C` doivent désigner trois sections réellement observées et repérées. Ne jamais estimer une racine masquée ou inaccessible.
5. Exporter `Saisie` en CSV UTF-8 (délimiteur virgule ou point-virgule accepté) avec les en-têtes inchangés. Exporter `Contexte` de la même manière, ou renseigner le JSON de contexte alternatif.

## Import

Depuis la racine du dépôt, en adaptant les chemins des deux exports :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_capture_import_v1.py \
  --csv /chemin/vers/Saisie.csv \
  --context /chemin/vers/Contexte.csv
```

Le script lit le modèle métrologique existant sans l'écraser et écrit un nouveau candidat :

- `cad/reports/robot/front_arm_v8_joint_metrology_input_imported_v1.json`
- `cad/reports/robot/front_arm_v8_joint_metrology_import_validation_v1.json`

L'importeur rejette les clés inconnues, les lignes manquantes/en trop, les stations réelles manquantes ou dupliquées, les valeurs incompatibles avec le type de dimension, les métadonnées contradictoires et le contexte incomplet. Les champs non renseignés restent `not_measured`; aucun nombre par défaut n'est généré. Les nombres signés (offset de couture et convexité) peuvent être négatifs. Les décimales à virgule sont prises en charge lorsque le CSV utilise un séparateur point-virgule.

## Limites et sécurité

La fiche n'attribue aucune tolérance et ne constitue pas un plan de contrôle qualité homologué. Les instruments, méthodes, incertitudes et datums doivent être sélectionnés/confirmés par le responsable métrologie compétent. Pour l'épaisseur RHS, employer une méthode adaptée et autorisée ; ne pas découper ou meuler une pièce porteuse. Mesurer les jeux sur un assemblage à blanc non chargé, sans forcer. Une racine de soudure inaccessible reste non mesurée.

Un import complet donne au mieux `measurements_complete_pending_engineering_review`. Il ne signifie ni fit accepté, ni autorisation FEA, ni qualification de soudure, ni libération de fabrication, ni autorisation de levage ou de mouvement télescopique sous charge véhicule.
