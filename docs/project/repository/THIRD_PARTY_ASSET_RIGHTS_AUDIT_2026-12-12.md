<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit des droits des ressources tierces — 12 décembre 2026

## 1. Objet et portée

Cet audit prépare une éventuelle publication publique du dépôt `vehicle-parking-robot`. Il identifie les ressources externes copiées localement, leurs dérivés visuels et les éléments dont la provenance ou les conditions de redistribution ne sont pas suffisamment établies.

Il s'agit d'un **triage documentaire**, pas d'un avis juridique ni d'une preuve de titularité. L'absence de notice de licence ne vaut pas autorisation. L'attribution d'une source et la possibilité de consulter un fichier en ligne ne suffisent pas à autoriser sa copie, sa modification ou sa redistribution.

Inventaire réalisé dans le dépôt local le 12 décembre 2026 : quatre photos de référence, un rapport PDF NHTSA, trois images annotées et quatre planches composites qui réutilisent les références photo. Les liens externes présents dans les documents de recherche ont également été recensés; ils restent majoritairement des références textuelles et non des fichiers téléchargés.

## 2. Résultat exécutif

**Le dépôt n'est pas encore prêt pour une publication publique sans réserve concernant ses médias de référence.** Les photographies d'inspection et leurs dérivés doivent être placés en attente de permission ou remplacés par des ressources dont les droits sont établis.

| Classe | Ressources | Conclusion |
|---|---|---|
| Rouge — autorisation non établie / restrictions identifiées | Photo IAAI, photo Extraljuskungen, photo Cardoc, rapport NHTSA et sa figure extraite, annotations et planches qui les intègrent | Ne pas republier dans un dépôt public tant que les droits ne sont pas clarifiés. |
| Orange — référence uniquement | Fiche Copart de l'Elantra SE 2025 | L'image d'inspection n'a pas été téléchargée; le dépôt contient seulement un lien et une note d'inaccessibilité. |
| Vert — production du projet observée | Deux planches de variantes d'échappement et planches de rendu CAO inspectées | Images générées à partir des modèles/rendus du projet; aucun cliché tiers visible dans les planches examinées. Cela ne constitue pas une licence globale pour tous les rendus. |
| Bleu — sources citées sans copie locale identifiée | Pages de spécifications, catalogues de pièces, documentation de service, brevet, brochures et pages constructeur citées dans les documents | Conserver des citations et résumés factuels; ne pas incorporer leurs photos, schémas, manuels ou catalogues sans vérifier leurs conditions. |

## 3. Ressources locales nécessitant une autorisation ou une clarification

### 3.1 Photographie IAAI — Elantra SEL Sport 2025

Fichier : `assets/references/underbody_photos/2025_elantra_sel_sport_undercarriage_iaai.jpg`.

Le manifeste indique une image hébergée sur `vis.iaai.com`; la page intermédiaire de référence est BidMotors. Les conditions IAA consultées indiquent que les photos et images du service font partie du contenu protégé détenu par IAA, ses affiliés, partenaires ou concédants. Elles limitent l'usage à des fins personnelles/informatives et interdisent notamment la redistribution de copies ou la création de dérivés sans autorisation écrite préalable. La page consultée indique une révision du 19 janvier 2022; les conditions applicables au compte et à la juridiction d'origine doivent être confirmées auprès d'IAA.

**Décision de triage :** aucune autorisation de republier cette photographie dans GitHub n'est enregistrée. Traiter le fichier original, l'image annotée et les planches qui l'intègrent comme non redistribuables en l'état.

Sources :
- Image CDN IAAI : https://vis.iaai.com/resizer?height=1200&imageKeys=42703025~SID~B151~S1~I154~RW2576~H1932~TH0&width=1600
- Page de l'annonce relais : https://bidmotors.bg/en/hyundai-elantra-sel-sport-2025-kmhlm4dg8su868416
- Conditions IAA : https://ca.iaai.com/policies/terms-of-use

### 3.2 Photographie de plaque de protection — Extraljuskungen

Fichier : `assets/references/underbody_photos/cn7_front_underbody_skidplate_reference.jpg`.

Le manifeste identifie une image du CDN Abicart et la page produit Extraljuskungen qui présente une plaque de protection pour Hyundai Elantra 2021–2026. Les conditions de vente consultées ne donnent pas de licence de redistribution des photographies. Le pied de page du site affiche une mention © Extraljuskungen.com, mais cette mention ne suffit pas à établir que l’entreprise détient les droits sur cette photographie particulière; le photographe ou l’ayant droit exact reste à confirmer.

**Décision de triage :** droits photographiques non établis; demander une autorisation écrite au titulaire de l'image avant redistribution, ou remplacer la photo par une prise de vue propre ou une illustration originale.

Sources :
- Image CDN : https://cdn.abicart.com/shop/2836/art36/h9247/221369247-origpic-9fd28b.jpg
- Page produit : https://www.extraljuskungen.com/skid-plate/skid-plate-steel-engine-hyundai-elantra-2021-2026
- Conditions consultées : https://www.extraljuskungen.com/terms-conditions

### 3.3 Photographie atelier — Cardoc / atelier partenaire

Fichier : `assets/references/underbody_photos/cn7_front_underbody_workshop_reference.jpg`.

La source enregistrée est une page de présentation d'un atelier Cardoc, avec un fichier hébergé sur `image.cardoc.co.kr`. La page consultée ne fournit pas de licence de réutilisation de cette photographie. L'auteur de la prise de vue et les droits éventuels de l'atelier, de Cardoc ou d'un contributeur ne sont pas établis dans le dépôt.

**Décision de triage :** provenance technique identifiée, mais titulaire et permission de redistribution inconnus. Demander l'autorisation au photographe/atelier et à Cardoc si nécessaire; à défaut, retirer la photo des versions publiques et la remplacer.

Sources :
- Image CDN : https://image.cardoc.co.kr/v1/images/018ff5b5-5368-707e-8000-0000007eac8f
- Page atelier : https://repair.cardoc.co.kr/shops/017e70bd-d3c4-7000-8000-000000000983/showcases/018ff5b7-76cf-7001-8000-000000011df9
- Site Cardoc : https://cardoc.co.kr/

### 3.4 Rapport NHTSA et photographie de la figure 21

Fichiers :
- `assets/references/underbody_photos/nhtsa_2021_elantra_sel_fuel_system_test_report.pdf`
- `assets/references/underbody_photos/2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg`

Le PDF est le rapport `301-KAR-21-003`, « Safety Compliance Testing for FMVSS 301R », portant sur une Hyundai Elantra 2021. Sa page de couverture indique qu'il a été préparé par **Applus+ IDIADA KARCO Engineering, LLC.** La page de documentation identifie les auteurs Noah Partida et Steven Matsusaka, le contrat `DTNH22-16-D-00029` et NHTSA comme organisme parrain. Le rapport précise que des copies sont disponibles auprès de NHTSA, mais aucune licence permissive de redistribution ou mention de domaine public n'a été identifiée dans le document inspecté.

Le fait qu'un rapport soit hébergé sur un site gouvernemental ne suffit pas à conclure que chaque élément est une œuvre fédérale libre de droits. La règle 17 U.S.C. §105 vise les œuvres préparées par des agents ou employés fédéraux dans le cadre de leurs fonctions; le rapport local attribue expressément la préparation à une société contractante. La situation contractuelle et les droits sur les photographies doivent donc être clarifiés avant republication.

**Décision de triage :** ne pas redistribuer le PDF complet ni la photographie extraite de la figure 21 (ni ses annotations/planches) tant qu'une autorisation ou une base de réutilisation vérifiée n'est pas disponible. Pour l'instant, citer le rapport et décrire les informations factuelles nécessaires sans recopier ses pages ni ses photographies.

Sources :
- Définition de « work of the United States Government », 17 U.S.C. §101 : https://uscode.house.gov/us/usc/119-134/t17/s101/
- Rapport NHTSA : https://static.nhtsa.gov/odi/ctr/9999/TRTR-647378-2021-001.pdf
- 17 U.S.C. §105 : https://uscode.house.gov/uscode/text/17/105
- NHTSA, laboratoires d'essais sous contrat : https://www.nhtsa.gov/vehicle-manufacturers/compliance-test-laboratories

### 3.5 Référence Copart — aucune image locale

La fiche Copart de l'Elantra SE 2025 (lot 70725496) est référencée dans `reference_catalog.json`, mais la photo « Undercarriage (1) » n'a pas été récupérée; la tentative locale a retourné un placeholder générique. Il n'existe donc pas de photographie Copart locale à retirer ou à attribuer.

Les informations de copyright Copart indiquent que le contenu du service est protégé et qu'une réutilisation au-delà de l'usage personnel non commercial nécessite un accord écrit. Son accord spécifique « Image and Data License » prévoit une licence limitée à certains usages de marketing de véhicules Copart et interdit notamment la modification, la combinaison et la création de dérivés.

**Décision de triage :** conserver le lien de référence seulement; ne pas récupérer ou intégrer la photographie sans licence écrite correspondant à l'usage du projet.

Sources :
- Fiche de lot : https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south
- Copyright Copart : https://www.copart.com/content/us/en/copyright
- Accord Image and Data License : https://www.copart.com/Content/US/EN/buyer/Sales/Image-and-Data-License-Agreement

## 4. Dérivés visuels concernés

Les fichiers suivants réutilisent visiblement au moins une des photographies tierces identifiées ci-dessus :

- `assets/references/underbody_photos/annotated/2025_elantra_sel_sport_undercarriage_iaai_annotated.jpg`
- `assets/references/underbody_photos/annotated/cn7_front_underbody_workshop_reference_annotated.jpg`
- `assets/references/underbody_photos/annotated/2021_elantra_sel_rear_underbody_fuel_tank_nhtsa_annotated.jpg`
- `assets/references/underbody_photos/underbody_reference_contact_sheet.jpg` (quatre références)
- `assets/references/underbody_photos/underbody_annotated_evidence_board.jpg` (trois photographies annotées)
- `assets/references/underbody_photos/underbody_photo_to_cad_comparison_v1.jpg`
- `assets/references/underbody_photos/underbody_photo_to_cad_comparison_v1_1.jpg`

Les annotations, recadrages, planches comparatives et ajouts de légendes ne font pas disparaître les droits sur les photographies de départ. L'usage d'une photographie dans un composite demeure soumis à la permission nécessaire pour la photographie source.

## 5. Ressources inspectées comme productions du projet

Les planches suivantes ont été ouvertes et contrôlées visuellement. Elles montrent des exports/rendus des modèles du projet, sans photographie externe visible :

- `assets/references/exhaust_variants/exhaust_variants_comparison_v1.jpg` — générée par `cad/vehicle/builders/build_exhaust_option_variants.py` à partir des vues de scène produites par le générateur.
- `assets/references/exhaust_variants/exhaust_robot_clearance_comparison_v1.jpg` — comparaison de modèles et vues de rendu du projet.
- `assets/renders/mechanical-validation/cad_mechanism_reference_board.jpg` — planche de rendus CAO du robot.
- Les aperçus de validation mécanique consultés montrent des vues CAO du projet, pas des photographies téléchargées.

Cette vérification visuelle porte sur les éléments cités, pas sur chaque rendu ou animation du dépôt. Les rendus restent exclus de toute licence globale automatique dans `LICENSES/README.md`; il faut contrôler individuellement leurs matériaux, logos, modèles et éventuelles ressources embarquées avant de les licencier.

## 6. Sources documentaires citées sans copie locale identifiée

Les documents techniques contiennent des liens vers des pages constructeur Hyundai, Toyota et Honda, des catalogues de pièces, de la documentation de service CN7, une brochure, des pages d'information produit et une publication de brevet. L'inventaire local a relevé 48 URL distinctes dans les documents et manifests consultés.

Pour ces références, le dépôt conserve principalement des liens et des synthèses factuelles rédigées pour le projet. Aucun second PDF de manuel constructeur ou fichier de brevet n'a été repéré dans `assets/references/` au moment de l'audit. Cela ne constitue pas une vérification juridique exhaustive de chaque URL ni de chaque phrase :

- garder les références bibliographiques et les liens;
- reformuler les données utiles plutôt que copier des paragraphes, illustrations ou tableaux complets;
- ne pas committer des manuels d'atelier, catalogues complets, brochures ou éclatés OEM téléchargés sans autorisation;
- distinguer explicitement une donnée constructeur, un constat photographique, une hypothèse de géométrie et un paramètre de modèle.

## 7. Actions avant une publication publique

1. Obtenir les autorisations écrites pour les photos IAAI, Extraljuskungen et Cardoc, ainsi que pour les dérivés les contenant; ou remplacer ces médias par des photos originales prises avec les droits nécessaires ou des diagrammes entièrement originaux.
2. Clarifier les droits du rapport NHTSA et de la figure 21 auprès de NHTSA et/ou d'Applus+ IDIADA KARCO; en l'absence de réponse, ne pas distribuer le PDF ni son image extraite.
3. Préparer une version publique nettoyée qui exclut les ressources non autorisées. Ne pas supprimer les copies de travail de la branche locale tant qu'une décision explicite de conservation/suppression n'a pas été prise.
4. Ajouter au registre la preuve, la date, le titulaire, l'étendue (repo public, présentation, vidéo, usage commercial) et la durée de toute autorisation obtenue.
5. Vérifier les autres médias et exports qui n'ont pas fait l'objet d'une revue individuelle avant de leur appliquer une licence ouverte.

## 8. État de l'exécution

Cet audit n'a supprimé, déplacé, compressé, recadré ni modifié aucune photographie, vidéo, animation ou PDF. Il a ajouté un rapport d'audit et un registre. Aucune permission n'a été demandée ou reçue au cours de cette opération. Aucun commit ni push n'a été effectué.

*Note : ce document constitue un état de diligence raisonnable à la date du 12 décembre 2026. Il doit être mis à jour si une autorisation est obtenue, si un fichier est remplacé ou si les conditions des fournisseurs changent.*
