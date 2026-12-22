# Demande de clarification technique fournisseur — interface Y100 R1607 / R1622

**Révision :** V1 — 17 décembre 2026  
**État :** projet de demande technique ; non envoyé ; aucune approbation constructeur obtenue.  
**Périmètre :** interface rail/patin, orientation de montage, emploi vertical et protection contre la chute.

> **Règle de lecture :** les références ci-dessous sont des candidates reconstruites à partir des tableaux de commande du catalogue. Elles ne constituent ni une commande validée, ni une confirmation de configuration, ni une autorisation d’emploi pour soulever un véhicule.

## 1. Objet de la demande

Obtenir de Bosch Rexroth ou de son distributeur technique une réponse écrite sur la configuration de guidage linéaire envisagée pour un mécanisme de robot de manutention/positionnement de véhicule. Le mécanisme comporte un déplacement vertical potentiel et pourrait être exposé à une charge liée à un véhicule. Cet emploi peut relever d'une application critique pour la sécurité : aucune aptitude à soulever ou retenir un véhicule ne doit être présumée à partir de la seule compatibilité dimensionnelle d'un rail et d'un patin.

La présente demande vise d'abord à déterminer si le fabricant autorise l'application et l'orientation envisagées. Si l'application n'est pas expressément permise, le composant ne sera pas retenu pour cette fonction.

## 2. Interface candidate à confirmer

| Élément | Référence candidate | Configuration lue dans le catalogue | Statut |
|---|---|---|---|
| Rail | **R1607 803 31**, longueur envisagée **116 mm** | SNS, taille 20, précision H, pièce unique, montage par-dessous selon la table de commande interprétée | Candidate dérivée ; code complet, longueur et disponibilité à confirmer |
| Patin | **R1622 813 20** | SNS, taille 20, classe C1, précision H, joint standard SS, sans chaîne à billes | Candidate dérivée ; code complet et disponibilité à confirmer |

Le catalogue BSHP R999000485, édition 2025-11, indique que la famille R1622 peut être utilisée sur les rails SNS/SNO et décrit l'interchangeabilité des composants dans les limites de classe de précision. Cela soutient une compatibilité de famille/taille/classe, mais ne remplace pas la confirmation de la paire de références complètes par le fournisseur.

**Question 1 — configuration commerciale :** pouvez-vous confirmer que ces deux références complètes correspondent bien aux caractéristiques indiquées, qu'elles constituent une paire approuvée, et que la longueur de rail de 116 mm est commandable ? Merci de fournir les références de commande exactes, les options, la nomenclature et les éventuelles références de remplacement.

## 3. Orientation particulière du patin

Dans la maquette de conception, le patin est représenté avec sa face d'attache tournée de 180° autour de l'axe longitudinal du rail par rapport à l'orientation habituelle. Cette disposition est une hypothèse de packaging CAO. La mention générale du catalogue selon laquelle certains accessoires peuvent être montés par-dessus ou par-dessous dépend du type de patin/accessoire et ne prouve pas que cette orientation précise soit autorisée pour le R1622 813 20.

**Question 2 — montage inversé :** le fabricant autorise-t-il explicitement le montage du R1622 813 20 tourné de 180° autour de l'axe du rail ? Si oui, merci de préciser :

- les faces d'appui et surfaces de fixation autorisées ;
- les orientations de charge autorisées et les éventuelles réductions de capacité ;
- la compatibilité des accessoires, obturateurs, joints et raccords de lubrification ;
- les vis, longueurs d'engagement, couples de serrage et règles de montage ;
- les limites de rigidité, de moment et de durée de vie propres à cette orientation ;
- la référence du plan d'installation ou du document constructeur qui l'autorise.

Si cette orientation n'est pas autorisée ou n'est pas documentée, merci de le confirmer sans ambiguïté.

## 4. Emploi vertical et application liée au levage d'un véhicule

Le catalogue BSHP présente les systèmes à billes comme destinés au guidage et au positionnement. Il indique que les applications critiques pour la sécurité ne sont admises que si elles sont expressément spécifiées et permises dans la documentation applicable. Il comporte également une mise en garde relative au montage vertical/suspendu : une perte ou une rupture de billes peut conduire au détachement du patin ; une protection contre la chute de la charge est donc à prévoir.

**Question 3 — aptitude d'emploi :** le fabricant autorise-t-il cette famille de guidage dans un mécanisme vertical susceptible de participer au levage ou au maintien d'un véhicule routier ? Merci de distinguer clairement :

1. le guidage vertical d'un chariot ;
2. le support d'une charge statique ;
3. le déplacement dynamique de cette charge ;
4. le maintien de la charge au-dessus d'une zone où une personne ou un bien pourrait être exposé ;
5. une fonction de levage/positionnement de véhicule, critique pour la sécurité.

Pour chaque cas autorisé, merci d'indiquer les conditions et limites documentées. Si l'application de levage ou de maintien d'un véhicule est exclue, merci de l'indiquer explicitement. Une capacité nominale de charge ou un calcul de durée de vie ne sera pas interprété comme une autorisation de levage.

## 5. Retenue du patin et protection indépendante contre la chute

Le concept de sécurité étudié comporte deux fonctions distinctes, encore non dimensionnées :

- **Retenue locale du patin :** empêcher la séparation libre du patin et du rail en cas de perte/défaillance des éléments roulants, sans contact parasite pendant la course normale et sans gêner la maintenance.
- **Arrêt secondaire indépendant de la charge :** dispositif mécanique normalement engagé ou à engagement sûr, sur une crémaillère/guide ou un chemin de charge distinct du support primaire du rail, sans dépendance à l'alimentation ou au logiciel.

Ces fonctions sont des exigences de conception préliminaires ; elles ne constituent pas une solution approuvée et aucun effort d'arrêt n'est calculé.

**Question 4 — recommandations constructeur :** quelles mesures de retenue et de protection contre la chute recommandez-vous pour un montage vertical de cette famille ? Existe-t-il un accessoire homologué, un dispositif anti-séparation ou une instruction spécifique de montage ? Quelles défaillances résiduelles la mesure proposée ne couvre-t-elle pas ? Le fabricant exige-t-il un dispositif externe indépendant de retenue de charge ? Merci de fournir les instructions écrites applicables.

## 6. Données de dimensionnement et d'installation à obtenir

Merci de fournir les données officielles et leurs conditions d'utilisation pour la paire confirmée :

- capacités statiques et dynamiques, moments admissibles et directions de charge ;
- règles de combinaison des forces et moments, facteurs de sécurité et limites d'utilisation ;
- méthode et hypothèses du calcul de durée de vie ;
- rigidité, précharge/jeu, précision et tolérances de montage ;
- limites de vitesse, accélération, décélération et fréquence de cycle ;
- type, quantité et périodicité de lubrification ;
- couples de serrage, classes de vis, profondeur d'engagement et exigences de planéité/parallélisme ;
- butées de fin de course, protection contre les contaminants, température et inspection/maintenance ;
- exigences de montage vertical, de transport, de stockage et de remplacement du patin.

Merci de joindre les plans cotés 2D, fichiers STEP correspondant exactement aux références commandables, instructions de montage officielles et fiches techniques applicables.

## 7. Informations du projet qui restent à définir

Les données suivantes ne sont pas encore consolidées et ne doivent pas être supposées par le fournisseur ni par l'équipe de conception : masse du véhicule et masse mobile réelle, répartition de charge entre appuis, centre de gravité, efforts excentrés, efforts transitoires, vitesse, accélération/décélération, course utile, nombre de cycles, durée de vie requise, conditions environnementales, structure et ancrages réels du châssis, ainsi que niveau de performance requis pour les fonctions de sécurité.

Nous sollicitons donc, à ce stade, une **qualification préliminaire d'applicabilité** et la liste exhaustive des paramètres nécessaires à une revue d'application formelle. Aucune sélection finale de rail/patin ne sera faite avant cette revue et la fermeture des données manquantes.

## 8. Texte prêt à transmettre — français

**Objet : Demande de validation technique — R1607 / R1622, montage inversé et application verticale**

Bonjour,

Nous étudions un mécanisme de robot de manutention/positionnement de véhicule intégrant un guidage linéaire vertical potentiel. À partir de votre catalogue BSHP R999000485 (édition 2025-11), nous avons identifié deux références candidates : rail SNS R1607 803 31, longueur envisagée 116 mm, et patin SNS R1622 813 20, taille 20, précision H.

Avant toute sélection, pourriez-vous confirmer par écrit la paire de références exacte et sa disponibilité, puis nous indiquer si le patin R1622 peut être monté avec une rotation de 180° autour de l'axe du rail ? Nous souhaitons également savoir si le guidage est autorisé pour un déplacement vertical et, surtout, pour une fonction susceptible de participer au levage ou au maintien d'un véhicule. Merci de préciser explicitement les usages autorisés et exclus, les limites correspondantes et les documents constructeur applicables.

Enfin, pourriez-vous nous communiquer vos recommandations officielles de retenue du patin et de protection indépendante contre la chute d'une charge en montage vertical, ainsi que les capacités, moments, vitesses, accélérations, conditions de montage, couples de serrage, lubrification et calculs de durée de vie applicables ? Nous souhaiterions recevoir les plans cotés, les fichiers STEP exacts et les instructions de montage/maintenance.

Les données complètes de charge et de dynamique sont encore en cours de définition. Merci de nous indiquer les paramètres indispensables à votre revue d'application. Nous ne considérerons pas une capacité catalogue comme une autorisation de levage sans confirmation écrite explicite du fabricant.

Cordialement,

**Équipe projet — robot de stationnement / manutention de véhicule**

## 9. Ready-to-send text — English

**Subject: Technical application review — R1607 / R1622, reversed block orientation and vertical application**

Dear Technical Support Team,

We are evaluating a vehicle-handling/positioning robot mechanism that may incorporate a vertical linear-guidance axis. Based on your BSHP catalogue R999000485 (2025-11 edition), we identified two preliminary candidate part numbers: SNS rail R1607 803 31, proposed length 116 mm, and SNS runner block R1622 813 20, size 20, accuracy class H.

Before selecting any component, could you please confirm the exact orderable part numbers and the compatibility of this specific pair? We also need written confirmation as to whether the R1622 block may be installed after a 180-degree rotation about the rail's longitudinal axis. Most importantly, please state whether this guide system is permitted for vertical motion and, separately, for any function that may contribute to lifting or holding a road vehicle. Please identify permitted and excluded applications, the applicable limitations, and the controlling manufacturer documentation.

Please also provide your official recommendations for local runner-block retention and independent load drop protection in a vertical installation. We would appreciate the applicable load and moment ratings, speed and acceleration limits, mounting tolerances, fastener requirements and tightening torques, lubrication and maintenance instructions, and service-life calculation method. Please include dimensioned drawings, exact-part STEP files, and the applicable installation instructions.

The complete load and dynamic data are still being established. No approval for vehicle lifting is assumed or implied at this stage. Please identify all parameters required for a formal application review. We will not interpret catalogue load ratings as approval for vehicle lifting unless the manufacturer explicitly confirms that application in writing.

Kind regards,

**Vehicle parking / handling robot project team**

## 10. Documents de référence du dossier

- Catalogue : Bosch Rexroth, *Ball Rail Systems — High Precision BSHP*, R999000485, édition 2025-11. [Copie de consultation du catalogue](https://img.margo24.com/media/knowledge/files/BSHP_R999000485_2025_11_EN_Ball_rail_systems_High_Precision_BSHP.pdf).
- docs/mechanical/front-arm-v5-y100-r1607-r1622-supplier-interface-review-v1.md — revue d'interface et limites de l'interprétation catalogue.
- docs/mechanical/front-arm-v5-y100-fall-protection-requirements-v1.md — exigences préliminaires de protection contre la chute.
- cad/reports/robot/front_arm_v5_y100_supplier_interface_and_fall_protection_v1.json — synthèse machine-readable du statut fournisseur/sécurité.
- cad/reports/robot/front_arm_v5_y100_fall_protection_fmea_v1.csv — pré-analyse des modes de défaillance.

**Critère de clôture :** aucune référence ne passe au statut SUPPLIER_CONFIRMED tant qu'une réponse écrite du fabricant/distributeur n'a pas confirmé la référence complète, l'orientation, l'application, les restrictions et les mesures de sécurité requises. Aucune fabrication, mise en charge ou opération de levage n'est autorisée par ce document.
