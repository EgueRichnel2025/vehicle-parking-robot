<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — comparaison des DAQ compatibles Linux et pré-architecture SIRIUS XHS v1

**Date :** 23 décembre 2026  
**Statut :** comparaison documentaire ; aucune DAQ sélectionnée, aucun devis demandé ou envoyé, aucun achat ni essai physique autorisé.

## 1. Décision de présélection

La matrice NI Linux Drivers 2026 Q4 consultée ne liste pas Ubuntu 26.04, alors que le poste du projet utilise Ubuntu 26.04.1 LTS et le noyau 7.0.0-48-generic. Le CompactDAQ reste donc une possibilité conditionnée à une confirmation écrite NI ou à l'utilisation d'un hôte pris en charge.

La solution la plus prometteuse à demander en configuration est **DEWESoft SIRIUS XHS avec le SDK openDAQ**. Le SIRIUS XHS combine des tranches analogiques XHS-UNI et une option SuperCounter, et le constructeur déclare l'appareil compatible openDAQ. Le SDK openDAQ fournit une voie logicielle Linux x86/x64 et des liaisons Python. Cela évite de dépendre du pilote NI-DAQmx pour la voie logicielle retenue.

Ce point ne signifie pas que la compatibilité exacte avec Ubuntu 26.04.1 / Python 3.14.4 est déjà certifiée : le SDK n'a pas encore été construit sur la machine et le constructeur doit confirmer cette combinaison. La présélection porte sur une demande de configuration fournisseur, pas sur un choix d'achat.

## 2. Besoin conservé

Le cahier des charges reprend le protocole d'acquisition précédent :
- 9 voies analogiques rapides minimales à 1 kS/s ;
- extension jusqu'à 14 voies analogiques rapides ;
- objectif de décalage d'ouverture analogique ≤100 µs ;
- quatre codeurs incrémentaux A/B/Z, avec capture matérielle cible ≥100 kHz ;
- neuf voies de température à ≥10 Hz ;
- huit événements logiques, avec cible d'horodatage ≤1 ms.

Ces chiffres sont des objectifs d'architecture, pas des performances mesurées. Les voies courant de phase PWM, si elles sont conservées, demandent une fréquence calculée à partir de la fréquence de commutation réelle du variateur ; 1 kS/s n'est pas une fréquence suffisante pour reconstruire les formes d'onde PWM.

## 3. Option A — DEWESoft SIRIUS XHS + openDAQ

### 3.1 Architecture analogique préliminaire

Le SIRIUS XHS utilise des modules analogiques en tranches. La XHS-UNI comporte huit voies. Une configuration de trois tranches donne 24 entrées analogiques ; le plan actuel affecte 23 entrées et en garde une en réserve.

| Tranche | Voies prévues | Affectation |
|---|---:|---|
| XHS-UNI 1 | 8 | LC-L, LC-R, LC-ACT, TC-L, TC-R, VBUS, IBUS, POS-E |
| XHS-UNI 2 | 8 | POS-Z, TC-M, TC-G, I-PHASE-U/V/W, TEMP-MOTOR-CASE, TEMP-MOTOR-WINDING |
| XHS-UNI 3 | 7 + 1 réserve | TEMP-DRIVE, TEMP-GEARBOX, TEMP-L/R-BEARING, TEMP-L/R-NUT, TEMP-AMBIENT, réserve |

Le calcul est de 5 voies pont, 4 voies conditionnées de base, 5 voies rapides facultatives et 9 voies thermiques, soit 23 voies utilisées sur 24. Les deux couples facultatifs TC-M et TC-G peuvent nécessiter une entrée pont ou une entrée tension selon la sortie du transducteur finalement choisi ; cette allocation doit être revue lorsque les capteurs exacts seront connus.

La XHS-UNI indique des mesures de tension, des ponts complets/demi/quarts de pont de 120 Ω et 350 Ω, et l'utilisation d'adaptateurs DSI pour thermocouples et RTD. Les LVDT et courants externes nécessitent leurs accessoires ou conditionneurs appropriés. Il faut donc demander la nomenclature détaillée des adaptateurs DSI-TH/DSI-RTD et le brochage complet.

### 3.2 Synchronisation analogique

La fiche constructeur annonce un délai de synchronisation des tranches de ±1 µs par rapport à l'horloge de référence. Cela est favorable par rapport à l'objectif inter-voies analogiques de 100 µs, mais ne prouve pas à lui seul le décalage complet analogique–compteur–numérique. Dewesoft devra fournir une démonstration avec trois tranches, SuperCounter, entrées d'état et filtres réellement configurés.

Le mode analogique haute dynamique est annoncé jusqu'à 2 MS/s avec ADC 24 bits, tandis que le mode haute bande passante annonce jusqu'à 15 MS/s en 16 bits. Ces maxima de fiche produit ne sont pas des fréquences à appliquer sans justification au banc : on conserve 1 kS/s comme minimum actuel pour la mesure générale, et on déterminera le régime des voies PWM à partir du variateur exact.

### 3.3 Codeurs et entrées d'état

L'option SuperCounter dispose de huit canaux et chaque compteur peut utiliser A, B et Z. Le plan prévoit :
- 4 compteurs pour les quatre codeurs, donc 12 lignes A/B/Z ;
- 8 lignes pour les états DRIVE-ENABLE, DRIVE-FAULT, BRAKE-COMMAND, BRAKE-FEEDBACK, LOCK-FEEDBACK, E-STOP auxiliaire, GUARD-INTERLOCK et CYCLE-MARKER.

La description produit annonce jusqu'à 24 entrées numériques et 8 sorties numériques lorsque les entrées compteur sont configurées comme E/S numériques. Le plan consommerait donc 20 lignes d'entrée sur 24, quatre restant théoriquement disponibles.

**Point bloquant :** le fournisseur doit confirmer que les quatre codeurs A/B/Z et les huit entrées de statut peuvent être enregistrés simultanément dans une même configuration, sans mode exclusif ou partage de ressources caché. Il faut également obtenir le brochage du connecteur LEMO 1B 7 broches, les tensions d'entrée autorisées et la disponibilité d'une option de déclenchement variable.

Les entrées standards sont décrites en logique 3,3 V TTL/CMOS (LOW <0,8 V, HIGH >2 V) avec protection continue ±25 V. L'option de déclenchement variable est annoncée pour une plage de −2 à +50 V. Une protection ±25 V ne signifie pas qu'une sortie 24 V industrielle est automatiquement compatible avec toutes les configurations et conditions de surtension : le fournisseur doit approuver l'interface exacte. Utiliser une interface isolée et adaptée pour les états de commande 24 V si nécessaire.

Le compteur dispose d'une base de temps 150 MHz, d'une précision annoncée de 0,5 ppm typique / 2 ppm maximum, d'une bande passante de 15 MHz, d'un échantillonnage jusqu'à 5 MS/s et d'une résolution 32 bits. Ces caractéristiques de compteur doivent être mises en relation avec le type de sortie du codeur, le PPR et le câblage réel avant sélection.

### 3.4 Excitation et capteurs

La XHS-UNI annonce une excitation programmable de 0,15 à 24 V et une limite de courant de 100 mA ; la documentation produit fait également état d'une limite de puissance de 800 mW par canal dans la configuration concernée. Le fournisseur devra confirmer les limites applicables au mode pont choisi et aux cinq capteurs simultanés, avec leurs résistances et tensions d'excitation réelles. Ne pas traiter la limite maximale par canal comme une autorisation d'utiliser simultanément cette puissance sur toutes les voies.

Pour les neuf températures, la XHS-UNI peut être équipée d'adaptateurs DSI-TH ou DSI-RTD. Le choix dépendra du capteur prévu pour les carters, les paliers, les écrous, l'ambiance et la sonde intégrée du moteur. Ne pas confondre température de carter et température d'enroulement.

## 4. Logiciel Linux et openDAQ sur le PC du projet

L'environnement observé localement le 23 décembre 2026 est :
- Ubuntu 26.04.1 LTS ;
- noyau 7.0.0-48-generic ;
- Python 3.14.4 ;
- GCC 15.2.0 ;
- CMake 4.2.3 ;
- bibliothèque runtime libusb disponible.

Le dépôt openDAQ documente Linux x86/x64, GCC 7+, CMake 3.24+ et les bindings/outils Python. Le GCC et CMake locaux satisfont les minima généraux du dépôt. Cela ne suffit pas à garantir que le binding Python fonctionne sous Python 3.14, ni que la version exacte d'Ubuntu est certifiée par Dewesoft.

La prochaine vérification logicielle sera un build isolé du SDK openDAQ dans un répertoire de test, suivi d'un test de détection matériel seulement si un appareil est disponible. Aucun pilote NI n'a besoin d'être installé pour ce chemin openDAQ ; l'acquisition reste conditionnée à la prise en charge officielle du matériel/transport par le SDK.

## 5. Option B — trois LabJack T8, alternative moins chère

Un LabJack T8 dispose de huit voies analogiques qui sont échantillonnées simultanément, avec entrées isolées et jusqu'à 40 kS/s par canal suivant la résolution/configuration. Trois T8 fourniraient 24 voies analogiques. Le prix public consulté est de 1 400 USD par unité, soit **4 200 USD de matériel** pour trois unités.

Ce total n'inclut pas les alimentations/accessoires nécessaires, la distribution d'horloge externe, l'excitation des ponts, les transducteurs, les conditionneurs, les câbles, l'étalonnage, les frais de transport ou de douane vers le Bénin. Ce n'est donc pas un budget complet.

LabJack documente un mode stream à horloge externe permettant de synchroniser plusieurs appareils T-Series. Cependant, aucune tolérance garantie de décalage d'ouverture entre trois T8 n'est établie dans cette pré-étude. Il faudra une démonstration du fournisseur et une mesure de skew sur trois unités.

Le T8 offre sept compteurs matériels et des fonctions quadrature, mais l'affectation exacte de quatre codeurs avec index Z et de huit événements numériques simultanés doit être confirmée par LabJack. La chaîne d'excitation des ponts est aussi moins intégrée qu'un amplificateur de jauges dédié. C'est une alternative intéressante pour un budget à chiffrer, mais l'architecture est plus distribuée et complexe à étalonner.

## 6. Autres solutions conservées

### NI CompactDAQ

L'architecture cDAQ-9179 documentée précédemment reste techniquement intéressante, mais la matrice NI Linux Drivers 2026 Q4 consultée liste Ubuntu 22.04 et 24.04, pas Ubuntu 26.04. Elle ne doit pas être choisie pour le poste actuel sans confirmation écrite NI ou changement d'hôte.

### LabJack T7

Le T7 est affiché à 570 USD et constitue un outil à bas coût pour vérifier des capteurs ou enregistrer un sous-ensemble. Il n'est pas adapté au banc complet : ses entrées analogiques ne sont pas simultanément échantillonnées comme sur T8 et le produit documente trois paires quadrature, insuffisantes pour quatre codeurs complets dans le plan retenu.

### DEWESoft SIRIUS X / OBSIDIAN

SIRIUS X offre une plateforme embarquée Linux/DewesoftRT et openDAQ, intéressante pour une architecture analogique. Toutefois, la matrice consultée ne documente pas la même option SuperCounter intégrée que le XHS. Un matériel compteur séparé demanderait une synchronisation indépendante à démontrer. Ce n'est donc pas retenu comme solution complète de référence à ce stade.

## 7. Comparaison synthétique

| Solution | Linux / Python | Analogique simultané | Codeurs | Points bloquants | Coût public |
|---|---|---|---|---|---:|
| NI cDAQ-9179 | Ubuntu 26 non listé par NI | Oui, selon modules | 4 A/B/Z avec 2 NI-9361 | OS, skew inter-modules | Devis |
| SIRIUS XHS + openDAQ | Linux x86/x64 SDK, Python ; Ubuntu 26/Python 3.14 à confirmer | 24 voies avec 3 tranches XHS-UNI | 4 A/B/Z sur 8 SuperCounter en principe | mode mixte compteurs/DI, sync cross-domain, compatibilité host | Devis |
| 3 × LabJack T8 | LJM Linux/Python ; binaire Python 3.14 à tester | 24 voies, huit simultanées par T8 | allocation quatre ABZ + 8 DI à confirmer | skew multi-appareils, DIO-EF, excitation | 4 200 USD matériel |
| 1 × LabJack T7 | LJM Linux/Python | Pas simultané | 3 paires quadrature annoncées | hors spécification du banc complet | 570 USD |

Le SIRIUS XHS est le meilleur candidat à demander en configuration technique ; trois T8 constituent une piste de comparaison budgétaire. Aucune de ces solutions n'est encore sélectionnée.

## 8. Questions à envoyer aux fabricants

Le registre `tr24x5_linux_daq_vendor_questions_v1.csv` contient 21 questions pour Dewesoft, LabJack et NI. Les questions bloquantes demandent notamment :
1. confirmation de la configuration des trois tranches XHS-UNI et de l'option SuperCounter dans le même châssis ;
2. démonstration des quatre codeurs A/B/Z et huit entrées d'état simultanées ;
3. mesure du skew analogique / compteurs / entrées numériques ;
4. confirmation de l'excitation simultanée des cinq ponts ;
5. fréquence effective et précision des neuf voies thermiques ;
6. prise en charge openDAQ et Python 3.14 sur Ubuntu 26.04.1 ;
7. prix total, licences, accessoires, calibration, garantie et transport à Cotonou.

Aucune demande fournisseur n'a encore été envoyée et aucune disponibilité ou livraison au Bénin n'est présumée.

## 9. Frontière de sécurité

Le système DAQ est un appareil de mesure. Il ne doit pas être utilisé comme automate de sécurité, arrêt d'urgence, contrôleur de frein, commande de verrou ou interverrouillage de protecteur. Ces fonctions doivent être autonomes, conçues et vérifiées indépendamment. Les signaux d'état de sécurité ne peuvent être observés que via des sorties auxiliaires compatibles, sans charger ni modifier les chaînes de sécurité.

**Aucun matériel sélectionné. Aucun achat ni essai physique autorisé.**

## 10. Sources officielles

- NI Linux Drivers 2026 Q4 — matrice de compatibilité : https://www.ni.com/en/support/documentation/compatibility/26/ni-linux-device-drivers-2026-q4-compatibility.html
- DEWESoft SIRIUS XHS — produit, SuperCounter et openDAQ : https://dewesoft.com/products/sirius-xhs
- DEWESoft SIRIUS XHS — spécifications : https://dewesoft.com/products/sirius-xhs/tech-specs
- openDAQ SDK — Linux x86/x64, prérequis de compilation et Python : https://github.com/openDAQ/openDAQ
- LabJack T8 — entrées simultanées, isolation et prix public : https://labjack.com/products/t8
- LabJack T-Series — fréquences d'acquisition : https://support.labjack.com/docs/a-1-1-stream-data-rates-t-series-datasheet
- LabJack T-Series — modes de synchronisation multi-appareils : https://support.labjack.com/docs/3-2-2-special-stream-modes-t-series-datasheet
- LabJack — note d'application ponts de jauges : https://support.labjack.com/docs/bridge-circuits-app-note
- LabJack LJM — exigences Linux : https://support.labjack.com/docs/what-are-the-system-requirements-ljm-user-s-guide
- LabJack T7 — produit et prix public : https://labjack.com/products/labjack-t7


## 11. Prévalidation locale openDAQ / Python 3.14 — 23 décembre 2026

Le test sur l'hôte Ubuntu 26.04.1 confirme que pip 26.3.1 sélectionne pour `opendaq==3.40.4` le wheel `cp314-cp314-manylinux_2_28_x86_64`. Le tag est présent dans les tags compatibles du venv Python 3.14.4 et la machine utilise glibc 2.43. C'est une preuve de compatibilité au niveau de la résolution ABI, pas une preuve d'import ou de fonctionnement.

Le transfert du wheel n'a pas abouti à une récupération complète ; le binding n'a donc pas été installé et `import opendaq` n'a pas été validé. Le transfert de la source a également été interrompu avant obtention d'un arbre complet. Le build C++ depuis les sources n'a pas été lancé. Ninja n'est pas installé ; aucun paquet système n'a été ajouté. Le compte rendu complet est dans `tr24x5-opendaq-python314-local-preflight-v1.md`.

**Statut :** tag CPython 3.14 résolu ; installation/import, simulateur, build source, découverte SIRIUS XHS et acquisitions cross-domain encore non vérifiés. Ubuntu 26.04.1 n'est pas déclaré officiellement pris en charge. Le candidat SIRIUS XHS n'est pas sélectionné.


### Prévalidation openDAQ reprise — 23 décembre 2026

La publication PyPI 3.40.4 annonce explicitement des wheels construits et testés pour Python 3.8–3.14 sur Linux x86_64 manylinux_2_28 (glibc ≥2.28). Le wheel Python 3.14 local correspond au tag attendu et notre glibc 2.43 satisfait le seuil générique. L'installation reste inachevée : le fichier fait 46 407 836 octets, et 7 516 160 octets seulement ont été téléchargés avant arrêt contrôlé pour cause de débit réseau très faible. Le partiel est conservé sous `~/.cache/opendaq-validation/` pour reprise. Le SHA-256 attendu est `6d490ed99f96bb219ed8615f0465eae0757628dafb73a7a2f1c861ce57dcb11d`; il ne sera contrôlé qu'à réception intégrale.

La documentation CMake indique que les bindings Python sont désactivés par défaut ; le preset `package` les active avec de nombreux modules additionnels. Une configuration source limitée sera préférable pour le smoke test. Le README liste Ninja, lld et mono parmi ses outils Linux de build ; ils ne sont pas présents. Aucun paquet système n'a été installé. Le premier test après installation consistera à créer `opendaq.Instance()` et énumérer `available_devices`, où le guide PyPI prévoit les appareils de référence `daqref://device0` et `daqref://device1`.

**Statut actualisé :** compatibilité générique Python/Linux documentée ; installation/import sur le poste, simulateur local, build source, compatibilité Ubuntu 26.04.1 confirmée par DEWESoft et acquisition réelle SIRIUS XHS toujours non validés. Le candidat DAQ n'est pas sélectionné.


### Mise à jour après smoke test openDAQ Python 3.14 — 23 décembre 2026

Le test logiciel openDAQ 3.40.4 a désormais réussi sur Ubuntu 26.04.1 / Python 3.14.4 : import du binding, création d'instance, découverte des deux appareils de référence, connexion à `daqref://device0` et lecture de 775 échantillons Float64 finis sur le signal synthétique `AI0`. Le test s'exécute sans `LD_LIBRARY_PATH` ajouté. Le script et son résultat JSON sont conservés dans le dépôt.

Le runtime a été obtenu par extraction sélective, contrôlée par CRC, des bibliothèques centrales et du module de référence à partir du wheel officiel. **Ce n'est pas une installation pip complète** : le wheel intégral et son SHA-256 global n'ont pas été vérifiés. Les données lues sont synthétiques, aucun matériel réel n'était connecté.

Cette avancée valide le binding Python et le chemin de lecture logiciel de référence sur cet hôte. Elle ne valide pas le build du SDK C++ depuis les sources, le pilote SIRIUS XHS, Ubuntu 26.04.1 par DEWESoft, les codeurs, les entrées DI ou la synchronisation cross-domain. Le candidat SIRIUS XHS reste non sélectionné et aucune mesure du banc n'a été faite.


### Validation C++ native openDAQ — 23 décembre 2026

Une seconde validation locale a été exécutée avec le SDK C++ openDAQ 3.40.3 officiel (paquet Debian amd64, 56 058 210 octets). Son SHA-256 a été vérifié avant extraction dans `~/.cache/opendaq-validation/cpp-sdk-3.40.3/` ; aucun paquet système n'a été installé.

Un client C++17 lié à la cible CMake `daq::opendaq` a été compilé avec G++ 15.2 / CMake 4.2.3. Son exécutable fonctionne sans `LD_LIBRARY_PATH` ajouté. Il a trouvé `daqref://device0` et `daqref://device1`, connecté `RefDev0`, détecté `AI0` / `AI1` et lu 86 échantillons Float64 finis sur `AI0` avec le module de référence. Le statut est `OPENDAQ_CPP_REFERENCE_STREAM_PASS`.

Le code reproductible, son CMake, le lanceur et le JSON sont dans `simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/` et `simulation/results/tr24x5_opendaq_cpp_smoke_v1/`. Le rapport complet est `tr24x5-opendaq-cpp-linux-local-validation-v1.md`.

Cette validation concerne un client C++ construit contre le SDK binaire publié, pas une recompilation du SDK depuis ses sources. Les résultats sont des données synthétiques du module de référence ; ils ne démontrent pas la découverte du SIRIUS XHS physique, ni la prise en charge de tous ses modes sur Ubuntu 26.04.1, ni le skew analogique/compteurs/DI. Le C++ 3.40.3 et le Python 3.40.4 sont conservés dans des préfixes distincts. Aucun matériel DAQ n'est sélectionné ou acheté.

## 13. Porte fournisseur supplémentaire — firmware XHS et réseau openDAQ

Le support natif openDAQ est annoncé par Dewesoft pour les firmwares des plateformes DAQ récentes depuis DewesoftX 2025.3 (annonce du 19 décembre 2025), et le produit SIRIUS XHS est annoncé comme compatible openDAQ sous Linux, C++ et Python. Le catalogue Dewesoft liste néanmoins un paquet de mise à niveau **SIRIUS XHS openDAQ firmware** spécialisé, publié le 1 avril 2026. Le fabricant indique qu'il ne convient pas à toutes les configurations, recommande l'avis du support et mentionne quelques limitations sur XHS-UNI. Aucune version précise n'est affichée sur la fiche du paquet.

Pour les trois tranches XHS-UNI envisagées, une question de sélection est donc ajoutée : confirmer la version standard livrée d'usine, dire si le paquet spécial est nécessaire pour notre combinaison précise et détailler les limitations sur XHS-UNI / SuperCounter / entrées requises. Le paquet de firmware n'a pas été téléchargé ni flashé. Aucun contact Dewesoft n'a été lancé.

Le manuel réseau Dewesoft indique pour les clients openDAQ : UDP 5353 multicast mDNS pour la découverte, TCP 7420 pour la configuration et le streaming natifs, TCP 4840 si OPC UA est utilisé. Il traite le SIRIUS XHS en USB comme un périphérique réseau RNDIS utilisant les mêmes protocoles. Un futur essai devra donc valider l'interface GLAN ou USB/RNDIS, l'adressage et les règles de pare-feu sur un segment DAQ isolé. Ces ports sont une base documentaire du manuel Dewesoft, pas une preuve de connexion depuis notre Ubuntu.

Le registre fournisseur est maintenant passé à **21 questions** (13 Dewesoft, 5 LabJack, 3 NI). DS-11 à DS-13 ajoutent les confirmations firmware usine/spécialisé, limitations XHS-UNI et transport/ports réseau Linux. Toutes les questions restent `OPEN`; aucune demande n'est envoyée. Le smoke test SDK de référence reste réussi, mais la sélection DAQ attend toujours les preuves fournisseur et un essai sur le matériel physique.

Aucun firmware ne doit être modifié avant confirmation écrite du fabricant et identification certaine de la référence matérielle. La DAQ demeure un appareil de mesure indépendant de toutes les fonctions de sécurité.
