<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — réception et audit des offres fournisseurs

**Date :** 22 décembre 2026  
**Statut :** `OFFER_INTAKE_AUDIT_ONLY_NO_MATERIAL_SELECTION_OR_APPROVAL`  
**État actuel :** 28 lignes `NOT_SENT`, aucune offre reçue.

## 1. Rôle de cet outil

Le dossier RFQ prépare les demandes de prix. Le présent outil contrôle les réponses une fois qu'elles sont réellement obtenues et saisies dans un tableau d'entrée séparé. Il contrôle quatre points :

1. la réponse commerciale a-t-elle été reçue et datée ?
2. le produit proposé correspond-il à la forme, aux dimensions et à l'épaisseur demandées ?
3. les informations de nuance, propriétés mécaniques, certificat 3.1, coulée/lot et documents source sont-elles renseignées ?
4. les champs commerciaux permettent-ils une comparaison de prix et de livraison ?

Le script ne lit pas les PDF des certificats et ne vérifie pas leur authenticité. Une déclaration de fournisseur peut seulement faire passer une ligne vers une revue indépendante, jamais vers une approbation.

## 2. Fichier d'entrée à compléter

Fichier maître éditable :

`simulation/inputs/mechanical-design/tr24x5_supplier_offer_intake_v1.csv`

Il contient 28 lignes : quatre fournisseurs × sept références. Chaque ligne identifie un fournisseur et une section précise. Il faut conserver cette relation une ligne par combinaison fournisseur-section.

**Ne pas saisir les réponses dans** `simulation/results/tr24x5_supplier_rfq_pack_v1/tr24x5_supplier_rfq_tracking_v1.csv` : ce fichier est le suivi généré du dossier initial, et il peut être régénéré. Le fichier dans `simulation/inputs` est le point de saisie des offres réelles.

### Statuts à maintenir

| Valeur | Quand l'utiliser |
|---|---|
| `NOT_SENT` | La demande n'a pas été transmise |
| `SENT` | La demande a été envoyée, sans réponse exploitable reçue |
| `RECEIVED_PARTIAL` | Une réponse est reçue, mais des renseignements ou pièces manquent |
| `RECEIVED_COMPLETE` | Le fournisseur affirme avoir répondu à toutes les rubriques ; l'audit doit encore vérifier les champs |

Mettre les dates d'envoi et de réponse dans `sent_date` et `response_date`. Inscrire le numéro et la date du devis dans `quote_reference_and_date`.

### Champs de section et matière

- `offered_section_type` : écrire `SHS` ou `RHS`, selon le produit exact offert.
- `offered_outer_dimensions_mm` : format recommandé `80 x 60 mm` ou `100 x 100 mm`.
- `offered_wall_thickness_mm` : valeur mesurée/déclarée en mm, par exemple `4 mm`.
- `offered_member_orientation` : préciser quelle dimension est verticale/horizontale dans l'assemblage, ou noter « à confirmer au plan ». Pour RHS, 80×60 et 60×80 ont la même paire de cotes mais pas nécessairement la même orientation dans le montage.
- `offered_grade` : reprendre exactement la nuance indiquée sur l'offre et le certificat ; ne pas normaliser une désignation vague.
- `offered_product_standard_and_edition` : reprendre le standard et l'édition explicitement indiqués par le fournisseur.
- `dimensional_tolerances`, `external_internal_corner_radii`, `weld_seam_position_and_internal_bead` : retranscrire les données disponibles, ou écrire clairement que le fournisseur ne les donne pas.
- `offered_yield_mpa`, `offered_tensile_mpa`, `offered_cev` : saisir des nombres accompagnés d'unités ou limites déclarées. Le script vérifie la présence de valeurs numériques positives pour Re et Rm, et une valeur CEV numérique non négative ; il ne juge pas leur acceptabilité structurale.
- `certificate_type_and_reference` : type déclaré, numéro du certificat et référence/coulée.
- `heat_lot_traceability` : numéro de coulée, lot ou lien explicite avec les barres proposées.
- `supplier_documents_reference` : noms des fichiers ou pièces source effectivement reçus (par exemple certificat, fiche technique, rapport matière, photo marquage). Ce champ est obligatoire pour atteindre le statut de revue indépendante.
- `offered_impact_result` : valeur et température d'essai si disponibles ; préciser « non fourni » si le fournisseur ne la donne pas.

Les certificats et fiches doivent être examinés dans leur document original, avec correspondance du numéro de coulée/lot et des marquages des barres. Le simple fait d'écrire « 3.1 » dans le CSV n'est pas une vérification.

### Champs commerciaux

Compléter masse au mètre, quantité et longueurs en stock, MOQ, prix par mètre ou par barre, devise, taxes, coût de livraison à Cotonou, base de livraison/Incoterm, délai, état de surface, validité du devis. Conserver le prix dans la devise effectivement offerte ; ne pas mélanger des montants hors taxes et toutes taxes comprises.

Les documents commerciaux peuvent contenir des informations confidentielles. Conserver les originaux dans un emplacement local autorisé et sécurisé ; n'ajouter au dépôt que les références nécessaires et partageables. Ne pas pousser des devis privés sur un dépôt public.

## 3. Exécution

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_supplier_offers_v1.py
pytest -q tests/test_tr24x5_supplier_offer_audit_v1.py
```

Résultats produits :

- `simulation/results/tr24x5_supplier_offer_audit_v1/tr24x5_supplier_offer_audit_v1.csv` : statut calculé ligne par ligne, champs manquants, correspondance de section, contrôles de nuance et certificat ;
- `simulation/results/tr24x5_supplier_offer_audit_v1/tr24x5_supplier_offer_audit_v1.json` : synthèse de toutes les lignes et décisions de contrôle.

L'audit ne modifie jamais le CSV d'entrée. Il est donc possible de corriger une réponse puis de relancer le script sans perdre la saisie.

## 4. Interprétation des statuts techniques

| Statut d'audit | Signification |
|---|---|
| `NOT_SENT` | Aucune demande indiquée comme envoyée et aucune donnée offre saisie |
| `SENT_AWAITING_RESPONSE` | Demande envoyée ; réponse pas encore saisie |
| `DATA_ENTERED_BUT_STATUS_NOT_UPDATED` | Des valeurs ont été saisies alors que la ligne demeure `NOT_SENT` ; corriger le statut |
| `NONMATCHING_OR_UNVERIFIABLE_SECTION` | Forme, dimensions ou épaisseur ne correspondent pas ou ne sont pas lisibles |
| `ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW` | Nuance différente de S355J2H ; ce n'est ni une acceptation ni un rejet automatique |
| `CERTIFICATE_GAP_OR_TRACEABILITY_UNCONFIRMED` | Certificat 3.1, numéro/référence ou traçabilité coulée/lot manquants |
| `TECHNICAL_RESPONSE_HAS_INVALID_NUMERIC_DATA` | Une propriété numérique obligatoire n'est pas exploitable |
| `TECHNICAL_RESPONSE_INCOMPLETE` | Une ou plusieurs rubriques techniques ou références documentaires sont absentes |
| `READY_FOR_INDEPENDENT_ENGINEERING_REVIEW` | Champs déclaratifs complets, section correspondante et certificat 3.1/traçabilité déclarés ; revue des originaux et revue d'ingénierie encore obligatoires |

Une paire de dimensions RHS saisie dans l'ordre inverse est signalée comme `REVERSED_DIMENSION_ORDER_REVIEW_ORIENTATION`. Le contrôle de forme ne choisit pas l'orientation du profil dans le banc.

La complétude commerciale est suivie séparément. Une offre techniquement documentée peut être trop chère ou indisponible. Une offre peu chère n'est pas techniquement acceptable par défaut.

## 5. Portes de décision

Ce script ne sélectionne pas le fournisseur, ne note pas automatiquement les nuances alternatives, ne compare pas les coûts rendus en devise commune et ne donne pas de feu vert à la structure.

Même quand une ligne atteint `READY_FOR_INDEPENDENT_ENGINEERING_REVIEW`, une revue doit vérifier au minimum :
- certificat original, cohérence du numéro de coulée/lot et marquage de la livraison ;
- édition de la norme produit, propriétés garanties, épaisseur et tolérances ;
- géométrie réelle des coins, soudure longitudinale et masse fabricant ;
- correspondance avec le dessin, l'orientation et les besoins de calcul ;
- compatibilité du matériau avec le code de calcul et les conditions d'utilisation qui restent à définir.

Les champs matériau et profilé de `tr24x5_connection_definition_template_v1.json` restent nuls. Le statut le plus avancé que le script peut donner est une préparation à revue indépendante. Il ne peut produire ni sélection matière, ni approbation ingénieur, ni libération structurelle/fabrication, ni autorisation de chargement.
