<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Hyundai Elantra SE 2025 — audit des sources techniques du soubassement

- **Date de recherche :** 1 janvier 2027
- **Véhicule cible :** Hyundai Elantra SE 2025, États-Unis, 2.0 L essence (configuration de travail ; VIN/build non encore identifié)
- **Statut :** `PUBLIC_SOURCE_AUDIT_COMPLETE_OEM_BODY_REPAIR_DATA_NOT_YET_ACQUIRED`
- **Portée :** disponibilité des documents, points d'appui OEM, familles de composants sous caisse et prochaines preuves à obtenir.

## 1. Conclusion exécutive

Des sources officielles gratuites permettent déjà d'établir des informations de sécurité et de topologie :

- le manuel interactif Hyundai 2025 CN7 décrit les positions de cric comme des plaques soudées au cadre, avec deux encoches, placées près de la roue concernée ;
- le même manuel répertorie explicitement les conduites de carburant, le cadre, le plancher et l'échappement parmi les éléments sous caisse ;
- un bulletin technique Hyundai de mai 2025, publié dans la base NHTSA, décrit une procédure de dépose du réservoir qui nécessite de séparer et soutenir l'échappement arrière ;
- Hyundai indique que les manuels Body Repair sont accessibles via son portail officiel TechInfo, rubrique `Service Information > Body`.

**Aucune de ces sources gratuites ne fournit un plan 3D coté complet du soubassement SE, des coordonnées XYZ installées de chaque organe, une épaisseur de paroi exploitable ou une capacité de charge de points de support pour notre robot.** Les illustrations de maintenance et les éclatés de pièces ne doivent pas être transformés en mesures.

La prochaine preuve documentaire prioritaire est le dossier Hyundai TechInfo applicable au VIN exact : Shop Manual CN7 2025 (2.0L MPI, marché US), Body Repair Manual (BRM), procédures de levage/support et plans de dimensions/points de contrôle. L'accès est soumis à compte/abonnement ; aucun achat n'a été effectué ni autorisé par cette recherche.

## 2. Sources officielles gratuites — résultats vérifiés

### 2.1 Manuel propriétaire interactif Hyundai 2025 — CN7, anglais US

URL : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/owner.html

Page `Changing tires` : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id661305bc6a8.html

Constats publiés par Hyundai :
- le cric doit être placé au point désigné du cadre le plus proche de la roue à remplacer ;
- les points sont des plaques soudées au cadre avec deux encoches ;
- le manuel interdit l'appui sur tout autre endroit ;
- le texte contient des avertissements de sécurité relatifs au véhicule soutenu par un cric.

**Limite d'utilisation :** il s'agit de points de levage d'urgence pour le cric d'origine. Le manuel ne donne ni coordonnées cotées, ni dimensions des plaques, ni réaction admissible ou qualification pour une charge robotisée. Ils ne sont pas nos points de prise en charge des pneus et ne doivent pas servir de valeur de dimensionnement.

Page `Exterior care`, sous-section `Underbody maintenance` : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id2d99da8e77d.html

Le manuel cite explicitement les conduites de carburant, le cadre, le plancher et le système d'échappement parmi les éléments sous caisse. Il mentionne aussi les trous de drainage des bords inférieurs de portes, bas de caisse et membres de cadre.

**Limite d'utilisation :** cette page confirme les familles de composants et les zones qui demandent inspection/entretien ; elle ne fournit aucune géométrie, hauteur, section ou position d'installation.

### 2.2 Bulletin technique Hyundai 25-FL-003H — réservoir de carburant

URL officielle NHTSA (document Hyundai Motor America) : https://static.nhtsa.gov/odi/tsbs/2025/MC-11018892-0001.pdf

- Date : mai 2025.
- Modèles concernés dans le bulletin : Elantra CN7, CN7N et CN7A ; pour la CN7, millésimes 2021–2025, véhicules produits du 12 septembre 2020 au 4 décembre 2024, VIN commençant par `KMH`.
- La procédure de remplacement du réservoir demande de déposer deux fixations de bride du silencieux arrière, de séparer l'échappement, puis de le soutenir avec un support de pont avant d'abaisser le réservoir.
- Le bulletin cite le réservoir 31150-AA500FFF et le joint d'échappement selon la variante.

**Utilité projet :** identifie une zone arrière où réservoir, échappement, fixations et accès de service interagissent. Cette séquence doit être prise en compte dans l'analyse d'encombrement et de maintenance.

**Limites :** vérifier l'applicabilité par VIN/date de production ; procédure d'entretien, pas plan dimensionnel. Les photos et étapes ne donnent pas de coordonnées XYZ ou de volumes cotés.

### 2.3 Position officielle Hyundai sur les composants structurels

URL : https://www.hyundaitechinfo.com/external/files/positioning_statements/Structural%20Components.pdf

La déclaration Hyundai du 22 juin 2023 cite parmi les composants structurels les frame rails, carrier mounts, front side member et rear side member. Elle renvoie au Body Repair Manual applicable pour les procédures de remplacement.

**Limite :** cette position ne donne pas les nuances d'acier, épaisseurs, propriétés mécaniques ou carte de matériaux de l'Elantra SE 2025. Aucun matériau ne sera assigné sur cette base.

### 2.4 Portail officiel Hyundai TechInfo

URL : https://www.hyundaitechinfo.com/

La page publique indique que le contenu concerne les véhicules Hyundai vendus aux États-Unis et annonce les Shop Manuals, Electrical Troubleshooting Manuals et Technical Service Bulletins. La page d'inscription propose des comptes Public et Independent Repair Facility.

La déclaration Hyundai sur les composants structurels précise que les Body Repair Manuals sont disponibles dans `Service Information > Body` sur ce portail.

Document d'information tarifaire repéré : https://www.hyundaitechinfo.com/external/files/HyundaiTechInfo_Service_Information_Subscriptions.pdf

**Avertissement tarifaire :** le PDF tarifaire accessible porte une référence de 2021. Il ne doit pas être utilisé comme prix actuel ; vérifier les tarifs et les conditions affichés au moment de l'inscription. Aucun abonnement n'a été acheté.

## 3. Sources secondaires — pistes, pas autorités dimensionnelles

| Source | Information repérée | Usage permis | Usage interdit |
|---|---|---|---|
| I-CAR, fiche 2025 Hyundai Elantra : https://rts.i-car.com/prm-10010.html | Inventaire de pièces structurelles et disponibilité de procédures OEM de remplacement partiel pour certaines zones | Identifier les thèmes de carrosserie à retrouver dans le BRM | Déduire des dimensions ou matériaux détaillés |
| HyundaiPartsDeal, Under Cover 2025 Elantra Gas : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/under_cover.html | Deux vues catalogue ; pièce 29110-AA000 répertoriée pour 2.0L MPI avec note `Vehicle package - Sports` | Piste pour rechercher la bonne pièce et le bon éclaté | Attribuer la pièce à la SE sans contrôle VIN/fitment ; récupérer des cotes depuis l'image |
| Manuel CN7 reproduit par un site tiers : https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html | Procédure textuelle de dépose du cache inférieur avant | Indexer le chapitre exact à comparer au Shop Manual | Traiter le miroir comme source OEM indépendante ou utiliser des couples/dimensions sans contrôle direct Hyundai |
| Catalogue Body Repair Manual CN7 : https://cargeometry.org/hyundai/1076-hyundai-elantra-cn7-20212027-body-repair-manual.html | Annonce d'un manuel CN7 2021–2027 avec contrôle dimensionnel structurel | Piste pour reconnaître le livrable à obtenir | Considérer la fiche commerciale ou ses échantillons comme preuve acceptée |

Les catalogues de pièces montrent l'existence et les variantes d'assemblages, mais pas leurs coordonnées installées. Toute référence est à vérifier par VIN, usine, code d'émissions, date de production et finition.

## 4. Dossier Hyundai à récupérer en priorité

Après accès autorisé à Hyundai TechInfo, rechercher et archiver le contenu exact applicable au véhicule :

1. **Shop Manual — General Information / Hoist & Jack** : points de levage, support de pont et restrictions d'appui.
2. **Shop Manual — Engine and Transaxle / Under Cover** : cache moteur inférieur, attaches, variante et procédure.
3. **Shop Manual — Fuel System / Fuel Tank** : enveloppe du réservoir, attaches, conduites et séquence de dépose.
4. **Shop Manual — Exhaust System** : tuyau avant, catalyseur, silencieux central/arrière, écrans et supports selon code d'émissions.
5. **Shop Manual — Front & Rear Suspension** : sous-châssis avant, bras inférieurs, barre stabilisatrice, essieu arrière à torsion et ancrages.
6. **Body Repair Manual — Body Dimensions / Underbody / Measuring Points** : dimensions de carrosserie, points de contrôle, datums et coordonnées structurelles.
7. **Body Repair Manual — Materials / Welding / Sectioning** : carte des matériaux, zones et méthodes de réparation applicables.
8. **VIN/EPC build-specific** : identifiants de pièces, usine, code d'émissions et options installées pour l'exemplaire de référence.

Les documents téléchargés devront conserver leur titre, numéro de publication/révision, date, marché, motorisation, variante, pages et provenance. Un document CN7 générique ou hybride ne sera pas automatiquement affecté à la SE 2.0L.

## 5. Relevé physique à effectuer en parallèle

Même avec le BRM, il faudra vérifier l'exemplaire réel ou un véhicule strictement identique. Le relevé devra inclure :

- identité exacte du véhicule (VIN conservé dans le dossier restreint, sans l'exposer dans les rapports publics), date de production, usine, motorisation et code d'émissions ;
- quatre centres de roues et repère physique commun ;
- positions tridimensionnelles des surfaces basses, bords et points de fixation de chaque protection ;
- contours et hauteurs locales du sous-châssis, du carter/protection avant, du tunnel d'échappement, des écrans, du réservoir et des éléments de suspension ;
- dégagements latéraux autour des roues, bas de caisse et plaques de cric ;
- état de charge, pression des pneus, hauteur de caisse et condition de suspension au moment du relevé ;
- instrument, résolution, étalonnage, répétabilité, incertitude et photographies liées à chaque station.

Une vue photographique seule peut aider à identifier une pièce et sa zone, mais ne produit pas une hauteur Z. Une homographie calibrée au plan des roues ne supprime pas la parallaxe des composants situés à d'autres hauteurs. Les cotes cachées doivent provenir d'une mesure 3D appropriée, d'un plan OEM coté ou d'une CAO fiable.

## 6. Conséquences et limites pour le modèle actuel

- La référence véhicule reste l'Elantra SE 2025 US 2.0L, mais le VIN/build exact n'est pas encore enregistré.
- Les 25 volumes de la scène `vehicle_underbody_components_v1_1.gltf` restent des enveloppes de risque qualitatives ; cette recherche n'ajoute aucune coordonnée ni ne déplace/redimensionne de géométrie.
- La garde au sol minimale officielle reste une valeur globale, non une surface horizontale libre continue.
- Les points de cric OEM sont des repères d'entretien ; ils ne définissent pas une interface de prise en charge des pneus par les plateformes.
- Les matériaux, épaisseurs de tôle, charges admissibles et tolérances restent `UNKNOWN/MISSING` tant qu'une preuve propre au build n'a pas été obtenue et revue.
- `VEH-04`, `ROB-02` et `MOB-01` ne sont pas débloqués par cet audit documentaire.

## 7. Références principales

- Hyundai TechInfo : https://www.hyundaitechinfo.com/
- Hyundai Owner's Manual CN7 2025 US — Changing tires : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id661305bc6a8.html
- Hyundai Owner's Manual CN7 2025 US — Exterior care / Underbody maintenance : https://ownersmanual.hyundai.com/full_webhelp/cn7/2025/en_us/id2d99da8e77d.html
- Hyundai TSB 25-FL-003H (NHTSA) : https://static.nhtsa.gov/odi/tsbs/2025/MC-11018892-0001.pdf
- Hyundai Motor America — Structural Components : https://www.hyundaitechinfo.com/external/files/positioning_statements/Structural%20Components.pdf
- I-CAR — 2025 Hyundai Elantra : https://rts.i-car.com/prm-10010.html
- HyundaiPartsDeal — 2025 Elantra Under Cover : https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/under_cover.html

