<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — enveloppes de torseurs aux interfaces v1

## Objet

Ce dossier extrait, sans recalculer ni recombiner les efforts, les cas critiques par canal d'action aux huit interfaces du portique : deux raccords traverse–montant, deux raccords montant–base et quatre réactions de pieds. Il s'appuie sur l'export casewise existant et conserve les cas de charge et les vecteurs simultanés.

## Contenu

Le générateur `simulation/experiments/mechanical-design/build_tr24x5_interface_action_envelope_v1.py` lit les 20 412 lignes de l'export source, vérifie ses dimensions et ses contrôles numériques amont, puis produit :

- `simulation/results/tr24x5_interface_action_envelope_v1/tr24x5_interface_action_envelope_v1.json` : synthèse complète par interface et canal ;
- `simulation/results/tr24x5_interface_action_envelope_v1/tr24x5_interface_action_envelope_v1.csv` : deux enregistrements par canal, maximum de résultante de force et maximum de résultante de moment, soit 28 lignes pour 14 canaux.

Chaque enregistrement contient le cas, la section candidate, la condition d'appui, les sensibilités d'excentricité, le multiplicateur de sensibilité, le point de référence et les six composantes du torseur simultané.

## Règles d'interprétation

1. Le maximum de force et le maximum de moment peuvent survenir dans des cas différents. Chaque enregistrement conserve le vecteur concomitant de l'autre grandeur dans son propre cas ; ne pas construire un torseur artificiel en combinant les deux maxima.
2. Les canaux d'une même interface restent distincts. Ne pas additionner des maxima provenant de membres, d'extrémités ou de cas différents.
3. Les lignes TOP et BASE_COLUMN sont des actions d'extrémité d'élément du modèle poutre. Pour les appliquer à une platine ou un gousset, définir le solide libre et utiliser correctement l'action-réaction ; le signe n'est pas automatiquement celui de la charge appliquée au connecteur.
4. Les lignes FOOT sont des réactions globales de support au nœud de référence. Elles ne sont ni des efforts de boulon d'ancrage, ni une capacité de scellement, ni une vérification du béton.
5. Les multiplicateurs 1,0 / 1,5 / 2,0 sont des sensibilités du modèle. Ils ne sont pas des coefficients réglementaires ni des facteurs de sécurité.

## Limites et statut

Ce dossier ne définit aucune combinaison réglementaire, rigidité de liaison, résistance de platine, gousset, diaphragme, soudure, boulon, ancrage ou béton. Il ne calcule ni contrainte locale coque/solide, ni fatigue, ni critère de service. Les sections candidates restent non sélectionnées.

Le statut `CASEWISE_INTERFACE_ENVELOPES_EXTRACTED_NO_CONNECTION_RESISTANCE_CHECK` signifie uniquement que les enveloppes ont été extraites avec leurs références de cas et leurs vecteurs concomitants. Il ne vaut pas validation structurale, sélection d'architecture, autorisation FEA locale, fabrication ou chargement.
