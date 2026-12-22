<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — registre fournisseurs et candidates matière/profilés

**Date de recherche :** 22 décembre 2026  
**Statut :** PRELIMINARY_CATALOGUE_MATCH_NO_LOCAL_QUOTE_NO_MATERIAL_SELECTION  
**Décision :** NO_SUPPLIER_OR_MATERIAL_SELECTED

## 1. Résultat de la recherche

Le modèle mécanique conserve neuf lignes rôle/profil, regroupées en sept sections uniques. Le catalogue fabricant Tata Steel Nederland Tubes, gamme Forcon 355, répertorie ces dimensions et épaisseurs en acier structural creux formé à froid, nuance S355J2H selon EN 10219. Les cellules correspondant aux candidats sont indiquées comme « regularly rolled » dans les tableaux de gamme.

C'est une preuve de correspondance avec une gamme produit industrielle, pas une preuve que ces références sont immédiatement en stock, qu'elles peuvent être exportées vers Cotonou, que le fournisseur accepte la quantité du projet ou que S355J2H est la nuance finale adaptée au banc.

La fiche Forcon 355 publie notamment :
- limite d'élasticité minimale : 355 MPa ;
- résistance à la traction pour 3 mm ≤ T ≤ 40 mm : 470–630 MPa ;
- allongement minimal : 20 % ;
- résilience minimale KV2 : 27 J à −20 °C ;
- CEV maximal : 0,45 ;
- certificat de contrôle EN 10204 type 3.1 annoncé ;
- longueurs usuelles de 6, 12 ou 15 m selon section et usine, avec minimums de commande possibles.

Ces données sont celles d'une fiche de gamme. Les propriétés garanties pour une barre donnée doivent être lues sur le certificat du lot et le numéro de coulée livré.

## 2. Les sept lignes de devis

| Section à coter | Utilisation dans le modèle |
|---|---|
| SHS 50×50×4 | Traverse de base |
| SHS 60×60×4 | Montants et traverses de base |
| SHS 80×80×4 | Traverse supérieure |
| SHS 80×80×5 | Montants et traverses de base |
| SHS 100×100×6 | Montants |
| RHS 80×60×4 | Traverse supérieure |
| RHS 100×80×5 | Traverse supérieure |

**Correction de désignation :** la section carrée 80×80×4 appelée RHS_80x80x4 dans l'ancien modèle est un SHS au sens de la forme de section. Le registre d'approvisionnement la cote comme SHS 80×80×4, sans modifier rétroactivement l'identifiant source du modèle poutres.

Le fichier prêt à compléter est simulation/inputs/mechanical-design/tr24x5_profile_supplier_quote_lines_v1.csv. Les quantités et longueurs restent vides, car elles dépendent de la nomenclature finale et du plan de débit.

## 3. Fournisseur fabricant de référence documentaire

**Tata Steel Nederland Tubes — Forcon 355 / S355J2H**

- Fiche fabricant : https://products.tatasteelnederland.com/sites/producttsn/files/ts-ds-forcon-355-en.pdf
- Page produit : https://products.tatasteelnederland.com/products/tubes/structural-tubes/forcon
- Procédé indiqué : profilés creux structuraux soudés formés à froid.
- Le fabricant indique une conformité EN 10219, un certificat type 3.1 et des longueurs standard dépendant des dimensions et de l'usine.

Le fabricant ne constitue pas à ce stade un fournisseur retenu. La disponibilité d'un distributeur exportant vers le Bénin, le coût logistique, les minimums de commande et le délai restent à confirmer.

## 4. Pistes locales au Bénin

| Fournisseur | Information publique observée | Ce qui reste à confirmer |
|---|---|---|
| SIAB, PK16 Djeffa, route de Porto-Novo | Tubes ronds et carrés, laminés à froid et à chaud, mentionnés dans la gamme publiée | RHS rectangulaires, dimensions, épaisseurs, nuances, norme produit et certificats |
| JLO Mawuton & Fils, Cotonou | Carrés 30/35/50/75 mm ; rectangulaires 70×40, 50×100, 80×40 mm, noir ou galvanisé | Candidats exacts, épaisseur, grade, standard et certificat |
| KODAMA SERVICES Bénin | Tubes carrés et rectangulaires annoncés ; sections et épaisseurs sur demande | Sections exactes, grade structural et certificats ; le S235JR vu sur une page connexe concerne une tôle noire, pas la nuance des tubes |
| Découpe Laser Bénin, Suru Léré Akpakpa | La fiche boutique annonce des tubes carrés de 20×20 à 100×100 mm en stock | Épaisseur, nuance, standard, certificat, RHS rectangulaires et stock daté |

Aucun de ces éléments publics ne confirme un lot précis 50×50×4, 60×60×4, 80×80×4/5, 100×100×6, 80×60×4 ou 100×80×5 accompagné de certificats matière. Le registre conserve donc quatre pistes d'enquête et **zéro fournisseur local qualifié** à la date de cette recherche.

Contacts publiés à utiliser pour demander les offres :
- SIAB : +229 20 24 00 50 / 52 ; siab@siab-benin.com.
- JLO Mawuton & Fils : +229 01 97 82 86 79.
- KODAMA SERVICES : +229 01 97 88 77 68 / +229 01 95 11 82 71 ; kodamaservicess@gmail.com.
- Découpe Laser Bénin : +229 01 90 68 67 67 ; decoupelaserbenin@gmail.com.

## 5. Références normatives et prudence sur les éditions

- **EN 10219-2:2019** est indiquée « Current » par NEN. Elle couvre les tolérances, dimensions et propriétés de sections des tubes structuraux soudés formés à froid. Référence : https://www.nen.nl/en/nen-en-10219-2-2019-en-259130.
- **prEN 10219-1:2026** apparaît comme un projet/draft dans le catalogue DIN Media, et non comme une norme finale publiée sur cette page. Il ne doit pas être cité comme édition finale en vigueur sans vérification officielle ultérieure : https://www.dinmedia.de/en/draft-standard/din-en-10219-1/399780423.
- EN 10219-2 indique des coins intérieurs arrondis pour les SHS/RHS, sans spécifier le profil exact du coin intérieur. Nos modèles CAO à angles vifs restent des enveloppes conceptuelles : demander au fournisseur les rayons extérieur/intérieur et les propriétés de section réelles.
- Le certificat EN 10204 type 3.1 annoncé par le fabricant doit être demandé pour chaque lot fourni, avec identification de coulée/lot et concordance avec les marquages sur les barres.
- Le code de calcul et la juridiction réglementaire du banc n'ont pas encore été fixés. EN 10219 est une spécification de produit pour le profil creux, pas le code de calcul de la structure.

## 6. Contenu obligatoire d'une réponse fournisseur

Pour chaque ligne de devis, demander : désignation exacte, fabricant, norme et édition, nuance et état de livraison, dimensions nominales, tolérances dimensionnelles, épaisseur mesurée/tolérancée, rayons de coins, position du cordon longitudinal et état du cordon intérieur, certificat 3.1 ou équivalent convenu avec traçabilité de coulée, ReH, Rm, résultat d'impact, CEV, longueurs, masse au mètre, quantité minimale, stock réel, prix/mètre, délai, coût de livraison à Cotonou et protection de surface.

Ne pas accepter un simple libellé « tube carré acier », « acier doux » ou « qualité construction » comme preuve de S355J2H ou d'une conformité EN 10219. Ne pas transférer le grade S235JR d'une fiche de tôle vers des tubes sans certificat produit distinct.

## 7. Dossier de consultation fournisseurs préparé

Le dossier prêt à transmettre se trouve dans `docs/mechanical/tr24x5-supplier-rfq-pack-v1.md`. Il contient le message commun de demande de prix, quatre messages personnalisés pour SIAB, JLO, KODAMA et Découpe Laser, les références nettes du modèle et les exigences de réponse.

Le registre de suivi correspondant est généré dans `simulation/results/tr24x5_supplier_rfq_pack_v1/tr24x5_supplier_rfq_tracking_v1.csv` avec 28 lignes (4 fournisseurs × 7 sections). Son statut initial reste `NOT_SENT` : aucun fournisseur n'a été contacté et aucun prix, stock, certificat ou délai n'est enregistré. Le générateur est `simulation/experiments/mechanical-design/build_tr24x5_supplier_rfq_pack_v1.py`.

## 8. Résultat de l'audit automatisé

Le script simulation/experiments/mechanical-design/audit_tr24x5_profile_supplier_register_v1.py valide le contenu du registre et produit simulation/results/tr24x5_profile_supplier_register_v1/tr24x5_profile_supplier_register_v1.json.

Résultat attendu à cette étape : 9 lignes rôle/profil, 7 sections uniques à coter, 9 correspondances catalogue fabricant, 4 fournisseurs locaux à contacter, 0 stock local confirmé, 0 devis reçu et 0 matière/profilé sélectionné.

**Décision :** la recherche catalogue est assez avancée pour lancer les demandes de devis, mais la sélection matière/profilé reste bloquée jusqu'à réception des offres, des certificats réels et de la confirmation du code de calcul applicable. Aucun champ de sélection de la fiche d'entrées structurelles ne doit être remplacé par le candidat S355J2H.

## 9. Réception et contrôle des offres

Un fichier d'entrée distinct, `simulation/inputs/mechanical-design/tr24x5_supplier_offer_intake_v1.csv`, permet d'enregistrer les retours sans modifier le registre fournisseur ni les sorties générées du dossier RFQ. Le contrôleur `simulation/experiments/mechanical-design/audit_tr24x5_supplier_offers_v1.py` vérifie les rubriques déclarées, la forme/dimension/épaisseur, les propriétés numériques, la déclaration 3.1 et la traçabilité coulée/lot.

Son résultat maximal est `READY_FOR_INDEPENDENT_ENGINEERING_REVIEW`. Il ne vérifie pas l'authenticité du certificat, ne sélectionne pas un profilé et ne libère pas la structure. Voir `docs/mechanical/tr24x5-supplier-offer-intake-and-audit-v1.md` pour le protocole de saisie.
