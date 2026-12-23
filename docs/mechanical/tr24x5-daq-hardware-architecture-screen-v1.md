<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — architecture matérielle DAQ et cahier des charges fournisseur v1

**Date :** 23 décembre 2026  
**Statut :** pré-architecture documentaire ; aucun matériel sélectionné, aucun achat, aucun essai physique autorisé.

## 1. Objectif et périmètre

L'architecture doit acquérir simultanément la charge, les couples de deux branches, les signaux électriques du groupe moteur, les positions, les quatre vitesses de rotation, les températures et les états logiques. Elle complète le protocole synchronisé v1 et son validateur qualité des données brutes.

Le besoin minimum conserve les valeurs cibles précédentes : neuf voies analogiques rapides à 1 kS/s, décalage d'ouverture analogique ≤100 µs, quatre codeurs avec capture matérielle cible ≥100 kHz, neuf températures à ≥10 Hz et huit états logiques avec erreur d'horodatage cible ≤1 ms. Ces valeurs sont des objectifs à démontrer, pas des performances obtenues.

La configuration analogique maximale prévoit 14 voies rapides : cinq transducteurs en pont (trois réactions/forces et deux couples de vis) et jusqu'à neuf entrées en tension conditionnée (VBUS, IBUS, deux déplacements, deux couples facultatifs et trois courants de phase facultatifs).

## 2. Architecture candidate A — NI CompactDAQ

Le candidat matériel le plus concret pour consultation est un châssis **NI cDAQ-9179** relié au PC par USB 3.0. Il offre 14 emplacements et l'interface NI indique qu'il gère le timing, la synchronisation et le transfert des modules C Series. NI documente aussi le support Linux des CompactDAQ USB ; la version exacte d'Ubuntu et du pilote installée sur le PC doit néanmoins être validée avant toute commande.

### 2.1 Répartition des modules

| Fonction | Modèle candidat | Qté | Capacité | Utilisation prévue |
|---|---|---:|---:|---|
| Châssis | cDAQ-9179 | 1 | 14 emplacements | 7 occupés, 7 libres |
| Ponts de jauges | NI-9237 | 2 | 8 ponts | 5 utilisés, 3 libres |
| Tensions différentielles | NI-9220 | 1 | 16 voies ±10 V simultanées | 4 obligatoires + 5 facultatives |
| Compteurs/codeurs | NI-9361 | 2 | 4 codeurs A/B/Z | 4 utilisés |
| Températures | NI-9213 | 1 | 16 thermocouples | 9 utilisés |
| Entrées logiques corrélées | NI-9423 | 1 | 8 entrées 24 V | 8 utilisées |

Total : **7 modules dans 14 emplacements**. Il reste sept emplacements pour extension et remplacement de modules.

### 2.2 Pourquoi deux NI-9237

Chaque NI-9237 offre quatre entrées de pont simultanées, 24 bits et jusqu'à 50 kS/s par voie. Deux modules procurent huit entrées de pont pour les deux cellules de réaction, la cellule de référence actionneur et les deux transducteurs de couple. Les trois voies restantes forment une petite réserve. La compatibilité des capteurs exacts (résistance de pont, sensibilité mV/V, excitation, connectique et shunt) est à confirmer avec leurs fabricants.

### 2.3 Pourquoi un NI-9220

Le NI-9220 fournit 16 entrées différentielles ±10 V simultanées, 16 bits et jusqu'à 100 kS/s par voie. Le plan utilise quatre voies obligatoires (tension bus conditionnée, courant bus conditionné et deux déplacements), puis jusqu'à cinq voies facultatives (couple moteur, couple de sortie réducteur et trois courants de phase conditionnés).

Le seul numéro de variante conservé comme candidat actif sur la page NI consultée est **782615-02** ; les autres variantes répertoriées sont en statut Mature. Le numéro exact reste à confirmer avec NI au devis. Les mesures VBUS/IBUS et phase ne doivent jamais être raccordées directement à un bus de puissance : elles nécessitent des transducteurs ou conditionneurs isolés, dimensionnés en tension, courant, bande passante, surcharge et isolation.

### 2.4 Pourquoi deux NI-9361

Chaque NI-9361 dispose de huit lignes numériques. NI précise qu'un codeur de position avec A, B et index Z consomme trois lignes ; un module prend donc au plus deux codeurs avec index. Il faut deux modules pour les quatre codeurs ENC-M, ENC-G, ENC-L et ENC-R. Le fabricant spécifie un débit de signal d'entrée maximal de 1 MHz, mais la fréquence d'entrée réelle doit être calculée à partir du nombre d'impulsions/tour et du régime maximal des codeurs. La fréquence d'actualisation des valeurs position/vitesse et le fonctionnement simultané des quatre axes doivent être confirmés.

### 2.5 Pourquoi NI-9213 et mode rapide

Le NI-9213 offre 16 entrées thermocouple, résolution 24 bits, conversion multiplexée et 75 S/s en mode haute vitesse pour toutes les voies ; le mode haute résolution est limité à 1 S/s pour toutes les voies. Le mode haute vitesse est donc nécessaire pour la cible de 10 Hz. Il faut conserver les décalages de scan par voie, vérifier l'exact débit effectif avec neuf capteurs, la compensation de soudure froide et les gradients thermiques du bornier.

Cette solution est une branche thermocouple. Si le montage final impose des PT100/PT1000, il faudra substituer un module RTD adapté et refaire le calcul des emplacements et fréquences. Une température de carter ne doit pas être présentée comme une température d'enroulement ; cette dernière n'est mesurable que par un capteur moteur intégré pris en charge par son constructeur.

### 2.6 Pourquoi NI-9423 et non NI-9425

Le NI-9423 est présenté comme une entrée numérique corrélée 8 voies, compatible 24 V, avec synchronisation et déclenchement corrélés. Il est retenu comme candidat pour les huit états logiques. Le NI-9425, bien qu'il offre 32 entrées 24 V, est classé par NI parmi les modules numériques série et NI précise qu'il ne réalise pas les opérations de compteur dans un châssis CompactDAQ. Il ne convient donc pas comme remplacement direct lorsque l'acquisition numérique corrélée est exigée.

Les huit signaux sont DRIVE-ENABLE, DRIVE-FAULT, BRAKE-COMMAND, BRAKE-FEEDBACK, LOCK-FEEDBACK, retour auxiliaire E-STOP, GUARD-INTERLOCK et CYCLE-MARKER. Les niveaux électriques réels sont à contrôler ; une adaptation isolée peut être nécessaire. L'entrée E-STOP ne doit être qu'une observation par contact auxiliaire et ne doit jamais modifier le circuit de sécurité.

## 3. Synchronisation : ce qui reste à prouver

Le châssis gère le timing des modules, mais la seule présence d'une horloge commune ne prouve pas que le système final atteint les cibles de déphasage avec les modules et filtres retenus.

Le fournisseur devra fournir et/ou mesurer :
- l'écart d'ouverture des conversions entre les deux NI-9237 et le NI-9220 ;
- l'alignement entre analogique, thermocouples, compteurs et entrées numériques ;
- le délai de groupe et les filtres appliqués par chaque module ;
- le comportement des données lorsque le buffer déborde ou que des échantillons sont perdus ;
- la latence entre un événement physique et son horodatage exporté.

Le seuil de 100 µs est un critère d'acceptation à démontrer sur configuration complète, pas une propriété supposée à partir des seules fiches produit.

## 4. Alternatives à demander en parallèle

### DEWESoft SIRIUS — alternative intégrée

Le manuel SIRIUS V26-1 annonce, selon le module, des ADC DualCore 24 bits à 200 kHz par voie, une synchronisation analogique/numérique/CAN à l'échelle de la microseconde et des entrées universelles adaptées notamment aux ponts, tensions, courants, thermocouples et RTD. Le manuel décrit également le module STGM-DB avec huit connecteurs analogiques STG, huit compteurs ou 24 entrées numériques et huit sorties numériques.

Cette piste peut réduire le nombre de familles de modules. DEWESoft doit toutefois produire une configuration précise démontrant l'acquisition simultanée des 14 voies analogiques, quatre codeurs A/B/Z, neuf températures et huit événements. Il faut aussi confirmer si ces ressources sont utilisables simultanément dans la même configuration.

### HBK QuantumX — alternative universelle

La documentation MX840B décrit huit voies universelles, ADC 24 bits, jusqu'à 40 kS/s par voie, et la connexion de ponts, PT100/PT1000, thermocouples, tension et courant. La documentation système QuantumX mentionne la synchronisation Ethernet IEEE 1588/PTPv2 pour les configurations compatibles.

HBK doit établir le nombre exact de modules, l'allocation des entrées analogiques face aux codeurs et les extensions numériques nécessaires. L'architecture n'est pas encore dimensionnée.

## 5. Budget de données et export

À titre de planification, 14 voies analogiques à 1 kS/s stockées en doubles 64 bits, quatre valeurs codeurs à 1 kHz, neuf températures à 10 Hz, huit états logiques à 1 kHz et une base de temps commune représentent environ **0,58 Go par heure**, avant les métadonnées et fichiers natifs. Une réserve de **2 Go disponibles par heure d'essai** est demandée. Ce chiffre sera remplacé par un essai de débit sur le logiciel et le format natif réellement proposés.

Exigences :
- conserver le fichier natif constructeur en lecture seule ;
- exporter un format documenté (CSV ou format ouvert) ;
- conserver compteur entier, temps monotone, ID horloge, UTC, unité, mise à l'échelle et calibration ID ;
- calculer le SHA-256 du fichier natif et des exports ;
- séparer données brutes, exports, données filtrées et résultats dérivés ;
- fournir une API ou un outil exploitable depuis Python sous Linux.

## 6. Cahier des charges fournisseur

Le fichier `simulation/inputs/mechanical-design/tr24x5_daq_supplier_requirement_matrix_v1.csv` contient 23 exigences. Les points bloquants couvrent le nombre de voies, la simultanéité, les codeurs, les températures, les entrées logiques corrélées, les drivers Ubuntu, l'isolation et l'étalonnage.

Une consultation doit demander aux trois fabricants (NI, DEWESoft, HBK) :
1. une nomenclature matérielle détaillée avec références de connectique et câbles ;
2. une matrice de compatibilité exacte châssis/modules/OS ;
3. un rapport de synchronisation ou une démonstration sur le nombre réel de voies ;
4. la configuration des capteurs et conditionneurs avec excitation ;
5. le format natif, l'export et l'API Linux ;
6. le prix détaillé, la licence, l'étalonnage, la garantie, le service et la livraison à Cotonou.

Aucune demande n'a été envoyée et aucune disponibilité locale n'est supposée.

## 7. Compatibilité du PC de travail

L’hôte inspecté est Ubuntu 26.04.1 LTS avec noyau 7.0.0-48-generic. La matrice NI Linux Device Drivers 2026 Q4 répertorie Ubuntu 22.04 et 24.04, mais pas Ubuntu 26.04. L’option CompactDAQ reste donc bloquée pour la machine actuelle tant que NI n’a pas confirmé par écrit la compatibilité ou qu’un hôte officiellement pris en charge n’est pas défini.

## 8. Frontière de sécurité

L'acquisition est un système de mesure seulement. Le DAQ ne doit pas commander le frein, la serrure mécanique, les protections, ni l'arrêt d'urgence. Les dispositifs d'arrêt, interverrouillages, butées, retenue indépendante et circuits de sécurité doivent fonctionner sans PC, logiciel DAQ ou réseau. Les signaux de sécurité ne sont observés que par des contacts auxiliaires dont l'utilisation est validée par le responsable sécurité.

**Conclusion :** l'option CompactDAQ fournit une architecture de référence chiffrée en nombre d'emplacements et de voies. SIRIUS et QuantumX sont maintenus comme solutions concurrentes pour consultation. Aucun fournisseur, châssis, module, capteur ou logiciel n'est sélectionné et aucun test n'est autorisé.

## Sources techniques officielles consultées

- [NI cDAQ-9179 — 14 emplacements, USB 3.0](https://www.ni.com/en/shop/hardware/compactdaq-chassis/model-cdaq-9179)
- [NI-9237 — entrée pont 4 voies, simultanée, 24 bits](https://www.ni.com/en/shop/hardware/strain--pressure--and-force/model-ni-9237)
- [NI-9220 — 16 voies différentielles, ±10 V, 100 kS/s/voie](https://www.ni.com/en/shop/hardware/voltage/model-ni-9220)
- [NI — nombre de codeurs par NI-9361](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z0000015CruSAE)
- [NI — fréquence d'entrée maximale NI-9361](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA0VU00000022dd0AA)
- [NI-9213 — spécifications thermocouples](https://download.ni.com/support/manuals/374916a_02.pdf)
- [NI-9423 — entrées numériques corrélées 24 V](https://www.ni.com/en/shop/hardware/digital-i-o/model-ni-9423)
- [NI — prise en charge CompactDAQ sous Linux](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z000000kJH8SAM)
- [DEWESoft SIRIUS Technical Reference Manual V26-1](https://downloads.dewesoft.com/manuals/dewesoft-sirius-manual-en.pdf)
- [HBK QuantumX MX840B](https://www.hbm.com/en/2129/quantumx-mx840b-8-channel-universal-amplifier/)


## Mise à jour du 23 décembre 2026 — hôte Ubuntu et architectures alternatives

La vérification du PC a établi Ubuntu 26.04.1 LTS / noyau 7.0.0-48-generic. La matrice NI Linux Drivers 2026 Q4 consultée liste Ubuntu 22.04 et 24.04, pas 26.04 ; le cDAQ-9179 ne peut donc pas être considéré comme pris en charge sur le poste actuel sans confirmation écrite NI.

Une comparaison distincte, `docs/mechanical/tr24x5-linux-daq-alternatives-v1.md`, ajoute DEWESoft SIRIUS XHS avec openDAQ comme candidat prioritaire à consulter et trois LabJack T8 comme alternative budgétaire. Le XHS peut accueillir 3 × XHS-UNI pour 24 voies analogiques (23 planifiées), et l'option SuperCounter annonce huit canaux compteur avec trois signaux A/B/Z chacun. L'enregistrement simultané des quatre codeurs et huit événements numériques, ainsi que le skew inter-domaines, doit être confirmé par Dewesoft. openDAQ documente Linux x86/x64 et Python ; Ubuntu 26.04.1 et Python 3.14.4 n'ont pas encore été testés ni certifiés dans le projet. Trois T8 sont à 4 200 USD de matériel sur la base des prix publics consultés, mais requièrent horloge externe et vérification de skew entre appareils. Aucun matériel n'est sélectionné et aucune commande n'est autorisée.
