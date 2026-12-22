<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Base de charge véhicule — protocole d'identification et de mesure V1

Date : 20 décembre 2026  
Statut : **registre de préparation ; aucune charge réelle du véhicule n'est encore vérifiée.**

## 1. Objet et règle de sécurité

Ce document sépare les données publiées, les mesures à effectuer et les hypothèses historiques. Il constitue le point d'entrée obligatoire avant toute mise à jour du dimensionnement des plateformes, bras, verrous, pivots ou sous-châssis.

Une maquette 3D, une masse à vide publiée ou une estimation commerciale ne valide ni la masse maximale en charge, ni les charges par essieu, ni les charges à chaque roue. Aucun calcul de résistance ou scénario de levage ne doit traiter les hypothèses historiques comme des données mesurées.

## 2. Référence véhicule provisoire

- Candidat de travail : Hyundai Elantra SE 2025, spécification États-Unis ; variante/VIN non confirmés.
- Hyundai USA publie pour la gamme une masse à vide de 2 725 à 2 868 lb, soit environ 1 236 à 1 301 kg.
- Cette plage est une masse à vide publiée pour la gamme présentée ; elle n'est pas le GVWR et ne donne pas les charges réelles par essieu ou par roue.
- GVWR, GAWR avant et GAWR arrière : **inconnus pour le véhicule exact** tant que l'étiquette de certification du véhicule n'a pas été relevée.
- Charges statiques aux quatre roues : **non mesurées**.

La référence officielle consultée et le manuel doivent être conservés avec la variante, le marché, la date et la page exacts. Les valeurs génériques de manuel ne doivent pas être mélangées à la fiche d'une finition différente.

## 3. Hypothèses historiques — conservées uniquement pour traçabilité

| Paramètre | Ancienne valeur | Statut actuel |
|---|---:|---|
| Masse véhicule | 1 600 kg | Hypothèse de scénario, non vérifiée |
| Répartition avant/arrière | 60/40 | Hypothèse, non mesurée |
| Facteur dynamique | 1,5 | Hypothèse, à justifier par cas de charge |
| Partage défavorable entre deux bras | 60/40 | Hypothèse, à remplacer par modèle de contact/mesure |

Ces paramètres ne doivent pas être remplacés automatiquement par la masse à vide publiée : le véhicule réel en condition d'utilisation peut embarquer occupants, carburant, équipements et charge. À l'inverse, le GVWR n'est pas une charge statique réellement appliquée aux quatre roues.

## 4. Données à relever sur le véhicule exact

1. Identification : VIN (à conserver dans le dossier privé de mesure), année-modèle, finition, marché, motorisation, roues/pneus montés.
2. Étiquette de certification : GVWR, GAWR avant, GAWR arrière, références d'homologation et éventuelles limites complémentaires.
3. Conditions de pesée : véhicule à niveau, pneus à pression spécifiée, état du carburant, occupants, bagages/équipements, température et date.
4. Pesée simultanée des quatre roues avec quatre plateformes étalonnées, coplanaires et de capacité suffisante. Une pesée par essieu seule ne permet pas de connaître le déséquilibre gauche/droite.
5. Répéter la mesure après repositionnement du véhicule ; enregistrer résolution, certificat/identifiant des balances et incertitude.
6. Relever séparément l'empattement et les voies réelles si le centre de gravité longitudinal ou les réactions latérales sont calculés.

Le CSV `cad/reports/vehicle/vehicle_four_corner_weighing_template_v1.csv` est un formulaire vierge. Ne pas remplir les cases avec des estimations tirées de la CAO.

## 5. Exploitation des mesures

- Masse pesée : somme des quatre charges de roue, avec unités et incertitude.
- Charge essieu avant : roue avant gauche + roue avant droite.
- Charge essieu arrière : roue arrière gauche + roue arrière droite.
- Vérifier séparément GVWR, GAWR avant et GAWR arrière depuis l'étiquette constructeur ; ne pas déduire ces limites des pesées.
- Centre de gravité longitudinal : peut être estimé à partir des réactions d'essieux et de l'empattement, si la pesée est réalisée sur un plan horizontal et dans un état connu. Le centre de gravité en hauteur exige une méthode dédiée (par exemple pesée sur plan incliné contrôlé) ou une donnée constructeur ; il ne découle pas d'une pesée plane seule.
- Les charges de dimensionnement du robot doivent ensuite intégrer les positions de contact réelles, les tolérances de synchronisation, les cas de freinage/virage/pente/obstacle, les transferts dynamiques et les modes de défaillance. Les facteurs ne doivent pas être choisis arbitrairement.

## 6. Portes de validation

| Porte | Entrée requise | Statut |
|---|---|---|
| Variante véhicule | VIN/finition/marché confirmés | BLOQUÉE |
| GVWR/GAWR | Photo/relevé de l'étiquette de certification | BLOQUÉE |
| Charges aux quatre roues | Pesée simultanée étalonnée | BLOQUÉE |
| Centre de gravité | Méthode et mesures dédiées | BLOQUÉE |
| Cas dynamiques | Profil d'utilisation et hypothèses justifiées | BLOQUÉE |
| Répartition robot/bras | Géométrie de contact et modèle validés | BLOQUÉE |

Tant que ces portes ne sont pas levées, les anciennes charges peuvent uniquement servir à reproduire des études de sensibilité historiques. Elles ne constituent pas une base approuvée pour FEA, fabrication, déplacement chargé ou levage.

## 7. Sources de référence

- Hyundai USA — Elantra SE 2025 : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se
- Manuel propriétaire Hyundai Elantra 2025 — sections relatives aux dimensions, poids et étiquette de certification : https://ownersmanual.hyundai.com/full_webhelp/NE1a/2025/en_US/idc2c9fcc8bf5.html

La fiche du véhicule réellement mesuré et son étiquette de certification priment sur les valeurs génériques de gamme.
