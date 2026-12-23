<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — feuille de route restante du dossier mécanique

**Référence :** 23 décembre 2026  
**Périmètre du décompte :** conception mécanique et validation du banc d'essai double vis TR24×5, et non l'ensemble des logiciels ou sous-systèmes du robot de parking.

## État actuel

Les pré-études géométriques des trois interfaces, le modèle portique, le registre d'interfaces, l'export des torseurs cohérents, les comparaisons de topologies/procédés, la recherche fournisseur et l'avant-métré sont disponibles. Les enveloppes de torseurs par canal ont été extraites pour les huit interfaces, avec conservation des cas et des vecteurs simultanés. Le formulaire de relevé atelier/dalle définit les preuves à collecter ; aucun relevé réel n'a été fourni et son audit demeure incomplet. Les demandes fournisseurs ne sont pas envoyées et aucune offre locale ou certification de lot n'est confirmée.

Un registre des actions et scénarios candidats a été créé : quinze familles d'actions et dix situations candidates. Il reste vierge et l'audit bloque la combinaison des charges.

Un registre de provenance des paramètres moteur/transmission/cycle consolide 42 paramètres et leurs sources historiques. Il sépare hypothèses, résultats dérivés, paramètres MJCF non calibrés, cibles génériques et données inconnues ; aucune valeur n'est promue en mesure réelle.

Une fiche fournisseur et d'essai du groupe moteur–variateur–réducteur–distribution–frein est préparée. Elle contient 44 champs essentiels à renseigner, un questionnaire fournisseur et un gabarit d'acquisition synchronisée de 40 colonnes, encore sans mesure.

Un premier écran documentaire de deux servomoteurs 48 V et deux variateurs compatibles est disponible, avec 32 points de comparaison couple/vitesse. La fiche SM0803 a depuis été corrigée selon le dessin exact Rev A1 : 19,2 A RMS nominaux, vitesse mécanique maximale 3 900 tr/min et couple statique de frein 4,0 N·m selon le dessin et le manuel MBDV Rev B. Le manuel Rev A donne encore 3,2 N·m pour le groupe SM0803 ; cette divergence doit être confirmée par écrit. Le moteur demande 21,7 A RMS au calage continu, au-dessus des 20 A continus du variateur candidat : l’association moteur-variateur n’est donc pas encore validée.

Un second écran compare quatre réducteurs planétaires 4:1 (Neugart PLE040/060/080 et APEX AB090) sur quatre cas de charge historiques, avec 16 lignes reproductibles. Il distingue explicitement les couples continus et cycliques Neugart, et ne convertit pas le couple nominal AB090 en couple continu. Le PLE060 est priorisé pour une configuration fournisseur grâce à son couple continu catalogue de 23 N·m et à une entrée de serrage Ø19 mm disponible ; le montage sur l’arbre SM0803 Ø19 h6 et la bride restent non vérifiés. Aucune sélection n’est faite : la cinématique réelle de distribution, les pertes en aval, les charges d’arbre, la durée de vie et le cycle thermique doivent être établis.

Un dossier de configuration fournisseur Neugart PLE060 est maintenant préparé mais non envoyé. Il contient 15 questions principales et 36 lignes de demande, un brouillon de courrier, les données moteur corrigées et un audit automatisé. Le catalogue PLE 05/2026 distingue pour le PLE060 4:1 un couple continu de 23 N·m, cyclique de 38 N·m, maximal de 60 N·m et d’arrêt d’urgence de 80 N·m ; les quatre valeurs restent séparées. Le service life de 20 000 h nécessite une configuration NCP d’application. Aucun code article TDF, adaptateur moteur, CAD d’ensemble ou rapport NCP spécifique n’est généré. Le cycle temporel approuvé manque toujours.

Un profil cinématique de référence a été généré à 100 Hz pour deux variantes (smoothstep cubique historique et profil quintique à accélération nulle aux extrémités), soit 4 602 échantillons. La référence reproduit 8 s de montée, 7 s sans mouvement placées en haut uniquement pour la trace, puis 8 s de descente. Le profil quintique demande environ 3 202 tr/min au moteur pour le rapport 4:1, au-dessus de 3 000 tr/min nominaux ; le profil historique reste à environ 2 562 tr/min. Le tableau de cadence 1–40 cycles/h sépare les 7 s de non-mouvement de référence des attentes inter-cycle supplémentaires. L’audit du jeu de données passe, mais tous les canaux de couple, courant, tension, température et frein/verrou restent inconnus ; aucune mesure ou charge NCP n’est produite.

## Étapes restantes

| Nº | Étape | Résultat attendu | Dépendance / statut |
|---:|---|---|---|
| 1 | Ajustage géométrique des raccords | Pré-études des trois interfaces | Pré-études réalisées ; joints non dimensionnés |
| 2 | Sélection des profilés et matériaux réels | Références, rayons, tolérances et nuances confirmés | Consultation préparée ; offres, certificats et mesures manquants |
| 3 | Choix des architectures de liaison | Topologie et procédé par interface | Comparaison qualitative réalisée ; choix suspendu aux données réelles |
| 4 | Dimensionnement détaillé des liaisons | Platines, goussets, soudures, boulons et ancrages calculés | Enveloppes de torseurs préparées ; charges de calcul, matériaux, détails d'assemblage et données de dalle/atelier manquants |
| 5 | Combinaisons de charges et critères | Cas de calcul et critères de service justifiés | Actions, paramètres et candidats d'entraînement tracés ; base normative, données réelles, simultanéités et revue indépendante manquantes |
| 6 | Modèles locaux coques/solides | FEA locale vérifiée et revue indépendante | Préflight bloqué par les entrées manquantes |
| 7 | Vérification globale intégrée | Stabilité, flambement, fatigue, rigidité et déformations | Après définition et vérification des joints |
| 8 | Dossier de fabrication | Plans, nomenclature, tolérances et contrôles | Après revue de conception |
| 9 | Prototype instrumenté et essais | Essais progressifs et corrélation | Après fabrication autorisée |
| 10 | Revue finale et libération | Revue indépendante et décision contrôlée | Toutes les étapes précédentes |

**Décompte : 9 grandes étapes restent après la pré-étude géométrique.** Les registres et l'écran fournisseur préparent les étapes 2 et 5 ; ils ne constituent ni une sélection de matériel, ni une base de calcul approuvée, ni des mesures.

Le protocole d’acquisition synchronisée v1 est maintenant préparé : cartographie de 35 canaux, modes statique et cycle complet, cible de 1 kHz pour les voies analogiques rapides, codeurs ≥100 kHz, températures ≥10 Hz, modèle CSV V2 avec temps monotone et horloge DAQ, matrice M0–M6 et liste de 25 points bloquants. L’audit confirme que les gabarits restent vides et que tous les essais sont non autorisés. Le capteur ±5 N·m historique n’est plus considéré comme une gamme universelle pour le cycle complet : un cas séparé à 10,9816 N·m agrégé paire de vis n’a pas de répartition de branche mesurée. Une gamme ±20 N·m est seulement un candidat de discussion, pas un choix de capteur.

Le préflight FEA reste bloqué. Aucun calcul local ne doit démarrer tant que les données d'ingénierie requises ne sont pas disponibles et examinées. Aucune fabrication ni aucun chargement ne sont autorisés par ces documents.


## Progression du 23 décembre 2026 — qualité des données DAQ

Un validateur logiciel des futurs exports CSV bruts a été ajouté. Il contrôle le schéma V2, l'identité unique de l'essai et de l'horloge DAQ, le compteur d'échantillons, le temps monotone, la régularité temporelle, les horodatages avec fuseau, les valeurs numériques finies, les drapeaux de saturation/perte/invalidité et la présence des références d'étalonnage. Dix tests utilisent uniquement des fixtures synthétiques. L'exécution sur le gabarit V2 réel retourne volontairement `EMPTY_NO_MEASUREMENTS` : aucune mesure n'est disponible. Un passage de ce contrôle ne validera ni l'étalonnage, ni l'incertitude, ni la sécurité, ni le dimensionnement. La sélection de la DAQ, les essais physiques et toutes les autorisations restent bloqués.


## Progression du 23 décembre 2026 — architecture du système d'acquisition

Une architecture candidate NI CompactDAQ est dimensionnée en modules et emplacements : châssis cDAQ-9179 (14 slots), 2×NI-9237 (8 ponts disponibles, 5 employés), 1×NI-9220 (16 tensions conditionnées, 9 planifiées au maximum), 2×NI-9361 (4 codeurs A/B/Z), 1×NI-9213 (16 thermocouples, mode rapide requis) et 1×NI-9423 (8 entrées logiques corrélées), soit 7 slots utilisés et 7 libres. Le NI-9425 a été écarté de la configuration de référence car NI le classe comme module numérique série et indique qu'il ne fait pas les opérations de compteur dans cDAQ ; le NI-9423 est le candidat retenu pour les événements corrélés, sous réserve de démonstration de l'horodatage. DEWESoft SIRIUS et HBK QuantumX restent deux alternatives à consulter. Le cahier des charges contient 23 exigences dont 14 bloquantes. Audit documentaire réussi et 13 tests spécifiques réussis. Les skew analogique ≤100 µs, la synchronisation multi-module, la fréquence réelle des compteurs, la mesure température, les niveaux de signaux et la compatibilité avec la version Ubuntu installée restent à prouver. Aucun fournisseur ou matériel n'est sélectionné, aucun devis n'est demandé/envoyé, aucun achat ni essai n'est autorisé.


## Progression du 23 décembre 2026 — interfaces électriques DAQ et codeurs

La cartographie de câblage et d'interfaces affecte les 35 canaux existants à des entrées logiques provisoires. Elle distingue les ponts mV/V du NI-9237, les entrées différentielles conditionnées ±10 V du NI-9220, les codeurs A/B/Z du NI-9361, les thermocouples du NI-9213 et les entrées 24 V sinking du NI-9423. Les signaux VBUS/IBUS exigent des transducteurs isolés et mis à l'échelle ; le bus candidat 48 V ne peut pas être raccordé directement à l'entrée ±10 V. Les courants de phase PWM ne sont pas acceptés à 1 kS/s pour l'analyse de forme d'onde RMS/crête.

Un calcul reproductible compare cinq résolutions PPR sur sept cas de vitesse (35 lignes). À 3 900 tr/min moteur et 1 024 PPR, chaque entrée A/B reçoit 66,56 kHz et le comptage X4 vaut 266 240 counts/s, soit 6,656 % de la limite de signal NI-9361 de 1 MHz. À 8 192 PPR, A/B vaut 532,48 kHz ; 16 384 PPR dépasse 1 MHz dans ce cas. Deux NI-9361 restent nécessaires pour quatre codeurs avec index Z (deux codeurs A/B/Z par module). Le SKU 783407-01 est 0–5 V / six compteurs ; le SKU 783407-02 est 0–24 V / huit compteurs : le choix dépend des codeurs réels.

Le budget d'excitation NI-9237 a été explicité. L'excitation interne est limitée à 150 mW par module ; pour un exemple théorique de quatre ponts complets de 350 Ω, 3,3 V donne ~124,46 mW, tandis que 5 V donne ~285,71 mW et dépasse la limite. Aucune résistance de pont ni tension nominale n'est encore connue pour les capteurs à acheter ; ces valeurs ne sont que des exemples de budget.

Un blocage hôte est maintenant prouvé par inspection locale : l'ordinateur courant est Ubuntu 26.04.1 LTS / noyau 7.0.0-48-generic, alors que la matrice NI Linux Device Drivers 2026 Q4 consultée ne liste que Ubuntu 22.04 et 24.04. La compatibilité du CompactDAQ avec cet hôte n'est pas établie. Il faut obtenir une confirmation écrite NI ou prévoir un hôte pris en charge avant sélection.

L'analyse de l'interface produit 35 canaux, 35 cas de fréquence codeur et 12 cas hypothétiques d'excitation. Tous les modèles de capteurs, câbles, brochages définitifs, conditionneurs, variantes de modules, étalonnages et autorisations restent bloqués. Aucun essai physique, achat, câblage ou chargement n'est autorisé.


## Progression du 23 décembre 2026 — alternatives DAQ pour Ubuntu 26.04

La comparaison inclut NI CompactDAQ, DEWESoft SIRIUS XHS + openDAQ, trois LabJack T8, un LabJack T7 et SIRIUS X. Le SIRIUS XHS devient le candidat prioritaire pour une demande de configuration, car il combine sur le papier trois tranches analogiques de huit voies (24 total, 23 planifiées), huit SuperCounter (quatre codeurs A/B/Z prévus) et une capacité annoncée jusqu'à 24 entrées numériques. Le plan mixte de quatre codeurs et huit événements doit toutefois être confirmé par le fournisseur, de même que la synchronisation analogique/compteurs/DI et l'interface électrique. openDAQ documente Linux x86/x64 et les bindings Python ; les GCC 15.2/CMake 4.2.3 locaux dépassent ses prérequis généraux, mais le build sur Ubuntu 26.04.1 et le binding Python 3.14.4 restent à tester et ne sont pas certifiés dans cette étude.

Trois LabJack T8 offriraient 24 entrées analogiques à échantillonnage simultané par appareil. Au tarif public consulté de 1 400 USD chacun, le sous-total matériel est 4 200 USD, hors distribution d'horloge externe, excitation, accessoires, conditionneurs, câbles, étalonnage et transport/douane. La synchronisation multi-appareils est documentée en mode horloge externe mais l'écart temporel réel entre trois unités et l'allocation de quatre codeurs ABZ plus huit DI restent non validés. Le T7 à 570 USD reste un outil auxiliaire/sous-ensemble et non la DAQ complète.

La configuration NI CompactDAQ actuelle n'est pas supportée de façon documentée sur le poste Ubuntu 26.04.1 : la matrice NI Linux Drivers 2026 Q4 consultée n'énumère que 22.04 et 24.04. Le nouveau registre comporte 18 questions fournisseur pour Dewesoft, LabJack et NI. Aucune demande n'a été envoyée, aucun devis reçu, aucun fournisseur ou matériel sélectionné. Le statut de sortie est `LINUX_DAQ_ALTERNATIVES_SCREEN_AUDITED_NO_SELECTION` ; 16 tests ciblés passent. Aucun achat, étalonnage ni essai physique n'est autorisé.


## Progression du 23 décembre 2026 — prévalidation locale openDAQ / Python 3.14

Sur le poste Ubuntu 26.04.1 x86_64, pip 26.3.1 sélectionne le wheel openDAQ 3.40.4 `cp314-cp314-manylinux_2_28_x86_64`. Le tag figure dans la liste des tags compatibles de Python 3.14.4 et l'hôte utilise glibc 2.43. La compatibilité du wheel est donc positive au niveau de la résolution ABI, mais le téléchargement complet a été interrompu en raison d'un transfert réseau très lent : le module n'est pas installé et aucun import n'a été exécuté.

La compilation du SDK depuis les sources n'a pas démarré : le clone/archive n'a pas été récupéré complètement et Ninja est absent. Aucune dépendance système n'a été installée ; le dépôt du projet reste isolé de la prévalidation. Le rapport `tr24x5-opendaq-python314-local-preflight-v1.md` conserve les commandes, les résultats et les portes restantes.

Les tests d'import, de simulateur, le build C++, la découverte matérielle SIRIUS XHS et l'acquisition analogique/compteurs/DI restent à effectuer. Cette prévalidation ne certifie pas Ubuntu 26.04.1 côté Dewesoft et ne sélectionne pas la DAQ. Aucun achat, câblage ou essai physique n'est autorisé.


## Progression du 23 décembre 2026 — documentation de compatibilité openDAQ Python 3.14 et blocage réseau

La page PyPI openDAQ 3.40.4 annonce des roues construites et testées pour Python 3.8–3.14 sous Linux x86_64 manylinux_2_28 (glibc ≥2.28). Le PC projet est sous glibc 2.43 : le support générique annoncé couvre donc son ABI, sans constituer une certification DEWESoft de la distribution Ubuntu 26.04.1 ou du matériel SIRIUS XHS.

Le wheel CPython 3.14 exact fait 46 407 836 octets (SHA-256 attendu : `6d490ed99f96bb219ed8615f0465eae0757628dafb73a7a2f1c861ce57dcb11d`). Le réseau de la machine n'a permis de télécharger que 7 516 160 octets avant arrêt contrôlé. Le partiel est conservé dans `~/.cache/opendaq-validation/` pour reprise ; l'empreinte, l'installation et l'import ne sont pas encore validés. Les essais de miroirs et téléchargements par plages n'ont pas amélioré le débit.

La documentation CMake confirme que les bindings Python sont désactivés par défaut. Le preset `package` active aussi de nombreux modules, bindings et protocoles non indispensables à un smoke test. Ninja, lld et mono sont absents ; aucune installation système n'a été tentée. Une configuration ciblée devra activer les bindings Python et le module de référence sans lancer inutilement les tests complets de l'écosystème.

Le test Python prévu après installation est `opendaq.Instance()` puis l'énumération de `instance.available_devices`. Le guide PyPI donne les appareils de référence `daqref://device0` et `daqref://device1`. À ce jour, aucun import, streaming simulé, build C++ ou test matériel n'a réussi ou été déclaré. Le candidat SIRIUS XHS n'est pas sélectionné ; la DAQ ne commande aucune fonction de sécurité et aucun essai physique n'est autorisé.


## Progression du 23 décembre 2026 — smoke test openDAQ Python 3.14 réussi

Sur Ubuntu 26.04.1 / Python 3.14.4, l'import de openDAQ 3.40.4, la création d'une instance et la découverte des références `daqref://device0` / `daqref://device1` réussissent. Le runtime a été extrait de manière sélective du wheel officiel (membres contrôlés CRC) dans un venv isolé ; le wheel complet n'a pas été téléchargé ni installé par pip. Le smoke test s'exécute sans `LD_LIBRARY_PATH` ajouté.

Connexion à `daqref://device0` : `RefDev0`, deux canaux `RefCh0` / `RefCh1`, signaux `AI0` / `AI1`. Le `StreamReader` Float64 a retourné 775 échantillons finis, plage observée [-5, +5], sur un signal synthétique du module de référence. Script reproductible : `simulation/experiments/mechanical-design/smoke_test_opendaq_python314_v1.py`. Résultat : `simulation/results/tr24x5_opendaq_python314_smoke_v1/tr24x5_opendaq_python314_smoke_v1.json`.

Cette preuve valide le binding et un flux logiciel simulé sur le poste, pas le SDK C++ compilé depuis les sources ni le transport Linux du SIRIUS XHS réel. Le wheel complet et son SHA-256 global restent non validés ; la compilation C++ est encore bloquée par le téléchargement source incomplet et l'absence d'outils de build complémentaires. La confirmation écrite DEWESoft Ubuntu 26.04.1, la synchronisation analogique/compteurs/DI, les mesures, l'étalonnage et les essais physiques restent à faire. Aucun matériel DAQ n'est sélectionné ou connecté ; aucune autorisation de câblage, chargement ou essai mécanique n'est accordée.


## Progression du 23 décembre 2026 — validation C++ openDAQ 3.40.3

Le SDK C++ officiel 3.40.3 (paquet Debian amd64) a été téléchargé, vérifié par SHA-256 `46c178b1bb1022646bd6f123e0a58d41726fe1c8a6fd9f439d95fd7bdf79287b`, puis extrait dans le cache utilisateur sans installation système. Un client C++17 a été compilé avec G++ 15.2 / CMake 4.2.3, lié à `daq::opendaq`, puis exécuté sans `LD_LIBRARY_PATH` ajouté.

Le test a découvert `daqref://device0` et `daqref://device1`, connecté `RefDev0`, détecté `AI0` / `AI1` et lu 86 échantillons Float64 finis sur `AI0` via `StreamReader`, plage observée [-5, +5]. Résultat `OPENDAQ_CPP_REFERENCE_STREAM_PASS`. Les sources, CMake et le lanceur sont dans `simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/`; l'évidence JSON est dans `simulation/results/tr24x5_opendaq_cpp_smoke_v1/`.

Le test C++ complète le smoke test Python openDAQ 3.40.4 antérieur. Ces deux validations concernent uniquement les modules logiciels de référence, avec deux versions séparées du SDK. Elles ne prouvent pas l'acquisition sur le SIRIUS XHS réel, les performances cross-domain analogique/compteurs/DI, l'étalonnage ou la précision de mesure. Aucun matériel n'est sélectionné ou connecté ; aucun essai mécanique, câblage ou chargement n'est autorisé.

## Progression du 23 décembre 2026 — firmware SIRIUS XHS et transport réseau openDAQ

La documentation officielle Dewesoft nuance la compatibilité matérielle qui suit les smoke tests SDK : depuis DewesoftX 2025.3, les plateformes récentes et le SIRIUS XHS sont annoncés avec firmware compatible openDAQ. Un paquet de mise à niveau spécialisé SIRIUS XHS openDAQ figure cependant au catalogue depuis le 1 avril 2026 ; son usage est réservé à certains scénarios, le fabricant recommande de contacter le support et note quelques limitations XHS-UNI. Il faut obtenir une confirmation écrite de la version livrée d'usine et du besoin éventuel de ce firmware spécial pour la configuration exacte à trois tranches XHS-UNI. Aucun firmware n'a été téléchargé ou flashé.

Le manuel réseau openDAQ Dewesoft documente UDP 5353 multicast mDNS pour la découverte, TCP 7420 pour la configuration/streaming natifs, et TCP 4840 uniquement si OPC UA est utilisé. Il indique aussi que le SIRIUS XHS sur USB travaille comme périphérique réseau RNDIS, avec les mêmes protocoles. Le futur essai devra donc valider le transport GLAN ou USB/RNDIS, l'adressage IP et le pare-feu sur un segment DAQ isolé. Aucun test réseau avec appareil physique n'est encore réalisé.

Le registre fournisseur passe à 21 questions : DS-11 firmware livré / firmware spécialisé, DS-12 limitations XHS-UNI, DS-13 réseau openDAQ/Linux. Les 21 questions restent ouvertes ; aucune demande n'a été envoyée. Les tests openDAQ Python et C++ de référence sont réussis, mais aucun SIRIUS XHS physique n'est connecté et aucune sélection, acquisition réelle, étalonnage ou synchronisation cross-domain n'est validée.


## Progression du 23 décembre 2026 — réconciliation géométrique intégrée des interfaces

Les trois études géométriques indépendantes (traverse haute–montant, montant–traverse de base, pied–sol) sont maintenant réconciliées dans un même audit. La jointure exige la continuité de la section du montant entre les interfaces haute et basse et la continuité de la traverse de base jusqu'au pied. Elle produit 45 combinaisons continues à partir des 15 variantes hautes, 9 variantes montant–base et 3 variantes pied–sol.

L'audit identifie 30 combinaisons avec interférence d'enveloppe au raccord montant–base, 15 où la traverse de base pénètre sous le plan de référence du sol, 45 avec recouvrement de l'enveloppe visuelle de pied et 45 où les repères d'ancrage restent dans l'enveloppe du membre longitudinal. Ces derniers exigeraient des pénétrations de paroi qui ne sont ni définies ni acceptables comme simples marqueurs CAO. Les valeurs sont des intersections de boîtes extérieures nominales, pas des contacts ou interférences de matière réelle.

Le rapport, le CSV et le générateur sont dans simulation/results/tr24x5_bench_integrated_fitup_v1/ et simulation/experiments/mechanical-design/audit_tr24x5_bench_integrated_fitup_v1.py. Cinq tests spécifiques passent. Aucun profilé ou assemblage n'est sélectionné ; les matériaux réels, tolérances/rayons, mesures d'atelier/dalle, détails de liaison, combinaisons de charges et revue indépendante restent manquants.

**Suite logique :** reprendre d'abord l'architecture géométrique du pied et la localisation des ancrages à partir d'un relevé réel de la dalle et des membres, puis harmoniser les coupes des raccords haut et bas avec les profils réellement obtenus. Ne pas lancer la FEA locale, percer ou fabriquer tant que ces entrées ne sont pas établies.


## Progression du 23 décembre 2026 — zones libres et exclusion des anciens repères d'ancrage

La fiche atelier/dalle a été relue : le statut reste UNSURVEYED et aucun des champs géométriques, béton, armatures ou réseaux de la dalle n'est renseigné. Il n'est donc pas possible de choisir une position d'ancrage ou de redessiner une platine réelle.

Un écran géométrique a été ajouté dans simulation/experiments/mechanical-design/screen_tr24x5_foot_anchor_clearance_windows_v1.py. Il soustrait les enveloppes extérieures d'une traverse transversale et de deux longerons de l'empreinte visuelle héritée de 160×650 mm. Deux couloirs latéraux centraux restent libres par section candidate : largeur brute 55/50/40 mm et longueur 490/480/460 mm pour SHS 50×50×4, SHS 60×60×4 et SHS 80×80×5. Les deux anciens marqueurs (0, ±275 mm) sont à l'intérieur des enveloppes des deux membres croisés dans les trois variantes : ils ne sont ni des trous ni des positions d'ancrage utilisables.

Le rapport SVG, CSV, JSON et Markdown se trouve dans simulation/results/tr24x5_foot_anchor_clearance_windows_v1/. Six tests spécifiques passent. Ces couloirs ne prouvent pas qu'un ancrage peut y être installé : diamètre, rondelle, produit, distances minimales, épaisseur réelle de platine, béton, rives, ferraillage, réseaux et efforts combinés ne sont pas connus.

**Suite logique :** comparer des architectures de pied qui déplacent les zones de fixation hors des enveloppes des profilés (oreilles/ailes extérieures, platine continue adaptée, ou appuis distincts), sans fixer de trous ni de dimensions avant le relevé de dalle et la définition du produit d'ancrage. Le choix restera suspendu à ces données et à une revue indépendante.


## Progression du 23 décembre 2026 — comparaison des architectures de pied

Trois familles de fixation ont été comparées sans dimensionnement : oreilles latérales extérieures, platine continue sous la grille et appuis indépendants. Pour chacune, le chemin d'effort, les atouts, les risques de flexion/prying, les questions d'accessibilité et les vérifications requises sont explicités. Aucune note pondérée n'est calculée, car le relevé de dalle reste `UNSURVEYED` (0/16 champs de dalle renseignés), les réactions simultanées par appui ne sont pas consolidées pour le dimensionnement du pied et aucun produit d'ancrage n'est choisi.

L'écran des fenêtres latérales précédentes reste limité à 40–55 mm bruts avant les distances d'arête et l'enveloppe réelle d'installation. Aucun trou, axe, épaisseur de platine ou dimension d'oreille/sabot n'est défini. Les trois concepts restent non sélectionnés ; perçage, achat, fabrication et chargement restent interdits. Cinq tests spécifiques à la comparaison et six tests de l'écran géométrique passent.

**Suite logique :** compléter le relevé réel de dalle et d'atelier, puis consolider les enveloppes de réactions simultanées aux quatre appuis. Les interfaces cotées ne pourront être développées qu'après ces deux entrées et devront passer une revue indépendante.


## Progression du 23 décembre 2026 — enveloppe simultanée des réactions aux quatre pieds

Un extracteur dédié a dépouillé le balayage du portique spatial 3D existant. Il conserve les **162 états** de référence à 7 063,2 N (81 avec appuis articulés idéalisés `pinned`, 81 avec appuis encastrés idéalisés `fixed`) et les quatre vecteurs de réaction complets dans chaque état, soit **648 lignes pied/état**. L'équilibre vertical des quatre réactions avec la charge appliquée passe dans les 162 états à 10⁻⁶ N. Les états 1,5× et 2,0× restent des sensibilités et ne sont pas interprétés comme des facteurs réglementaires.

Pour chacun des quatre pieds, l'enveloppe de réaction verticale du balayage principal est de 1,315–2,217 kN en `pinned` et de 1,244–2,287 kN en `fixed`. Les résultantes maximales de force par pied sont respectivement 2,246 et 2,320 kN. Le moment résultant maximal en `fixed` atteint 317,1 N·m ; il s'agit de la réaction du blocage rotationnel idéal, pas directement d'une demande d'ancrage. Les moments sont nuls par construction en `pinned`.

Les 18 cas d'excentricité transversale ±50 mm sont conservés séparément : ils utilisent un seul jeu de sections de référence et un couple nodal équivalent, sans modélisation du support physique d'actionneur. Leur enveloppe verticale indicative va de 0,823 à 2,738 kN (`fixed`) et de 0,998 à 2,554 kN (`pinned`). Ils ne sont pas mélangés aux 162 états principaux.

Aucun poids propre, tare, masse mobile, effort d'entraînement, frottement, transitoire, arrêt d'urgence ou blocage n'est inclus. Les profilés restent des variantes non sélectionnées ; les platines, soudures, ancrages, contacts et la dalle ne sont pas modélisés. Les extrema composante par composante ne doivent pas être recombinés en une charge fictive : les vecteurs simultanés et leur identifiant de cas sont conservés dans le JSON/CSV. La comparaison ne sélectionne ni profil, ni pied, ni ancrage et n'autorise aucune fabrication ou mise en charge. Six tests d'extraction et 31 tests ciblés (réactions, modèle portique, comparaison des pieds) passent.

**Suite logique :** établir les masses réelles et les scénarios de charge approuvés avec leurs simultanéités, puis construire un modèle de pied intégrant contact, platine et ancrages sur la base d'un relevé de dalle, avant revue indépendante.


## Progression du 23 décembre 2026 — ajout du poids propre des membres au portique V2

L'avant-métré physique des membres est désormais utilisé dans le modèle poutres 3D V2 avec déports rigides. Le solveur accepte un chargement gravitaire linéique optionnel et construit les vecteurs de charges cohérents d'Euler–Bernoulli, transformés à travers les déports rigides jusqu'aux nœuds de référence. La voie de calcul historique reste inchangée lorsque l'option de poids propre n'est pas activée.

Le balayage croise 27 combinaisons de profils, deux conditions idéalisées `pinned`/`fixed` et trois positions d'excentricité X, soit 162 états. Avec une densité théorique de 7 850 kg/m³, la masse des seuls membres rectilignes varie de 41,85 à 89,04 kg (poids de 410,5 à 873,2 N), soit 5,8 à 12,4 % de la charge utile historique de 7 063,2 N. La réaction verticale combinée, poids propre compris, s'étend de 1,405 à 2,485 kN par pied dans cet ensemble de cas. L'équilibre vertical et l'équilibre global force/moment passent sur les 162 états ; 33 tests ciblés couvrant le poids propre, le modèle V2 et l'extraction des réactions passent.

Les masses restent théoriques : seuls les membres RHS/SHS sont comptés. Plaques, oreilles, goussets, renforts, métal de soudure, fixations, moteurs, réducteurs, vis, écrous, chariot, capteurs, câbles, supports d'actionneur, fixtures et accessoires restent exclus. Le cas 720 kg est historique et non nominal. La dalle, le contact, les ancrages et les assemblages réels ne sont pas modélisés. Aucune section ni masse réelle n'est déclarée et aucune fabrication ou mise en charge n'est autorisée.

**Suite logique :** créer l'inventaire massique des éléments omis et leurs centres de gravité, puis le rapprocher des masses catalogue confirmées et d'une pesée réelle du bâti assemblé.


## Progression du 23 décembre 2026 — inventaire massique partiel des composants

Le premier registre V1 comportait 25 lignes; il est depuis passé à 26 lignes afin de séparer le chariot de réglage du banc du sous-ensemble mobile de levage. Il distingue les masses théoriques de profilés, les hypothèses de mécanisme mobile, les masses calculées des vis et arbres, les options moteur/réducteur issues des écrans catalogue et les composants dont la masse manque encore.

La masse de mécanisme de **17,1 kg** a été clarifiée : elle représente uniquement le groupe mobile de levage simulé, composé du corps `lift_carriage` de 15,0 kg, de six rouleaux de 0,20 kg et de deux suiveurs de 0,45 kg. Elle n'est pas la masse du chariot horizontal de réglage du banc, ni celle du portique ou de toute la transmission. Le registre contient aussi une masse théorique de 1,971 kg par vis TR24×5 (deux vis) et 1,032 kg pour la barre principale Ø18 × 516,5 mm de l'arbre transversal V3. L'arbre d'entrée estimé à 0,370 kg par l'enveloppe V3 reste hors du sous-total partiel en raison d'une frontière d'interface non clarifiée.

Les options moteur M400/M750 et quatre options de réducteur restent alternatives et non sélectionnées. Douze roulements sont identifiés mais leurs masses unitaires ne sont pas renseignées. Le planning instrument compte 13 canaux d'appareils, eux aussi sans masse fournisseur.

Le sous-total partiel initial V1 était de 63,89–111,08 kg. Après intégration V2 des longerons à Y=±300 mm et mise à jour de l'arbre V3, il est maintenant de 64,62–112,53 kg; il couvre uniquement les membres tubulaires selon les variantes, le groupe mobile simulé, les deux enveloppes de vis et la barre d'arbre transversale. Il ne constitue pas une masse totale : l'actionneur, les moteurs/réducteurs, les engrenages, les roulements, les capteurs, les carters, les ancrages, l'outillage et les accessoires ne sont pas inclus. Treize lignes restent sans masse et aucun centre de gravité global n'est défini. Sept tests ciblés de registre passent.

**Suite logique :** figer les frontières physiques et références commandables, obtenir les masses fabricant manquantes, calculer les masses CAO des pièces conçues, puis déterminer les centres de gravité et organiser la pesée des sous-ensembles réels.


## Progression du 23 décembre 2026 — CG locaux et réconciliation des repères

Le CG du groupe mobile de 17,1 kg a été extrait des inerties du modèle MuJoCo : à la position basse, `(-0,205 ; 0 ; 119,508) mm`, puis `Z=159,508 mm` après 40 mm de levée. Ce groupe rassemble le corps `lift_carriage`, six rouleaux et deux suiveurs du mécanisme testé. Il ne s'agit pas du chariot horizontal de réglage excentré du banc, dont la masse et le CG restent inconnus.

La paire de vis détaillée possède un CG géométrique d'enveloppe de `(-220 ; -27,565 ; 12) mm` dans son repère source. Le calcul pondère le noyau Ø18,5 mm et la partie filetée assimilée à un cylindre Ø24 mm. Les masses restent une approximation pleine et non une masse fabricant.

Cette première comparaison V1 a ensuite été corrigée : les 280 mm sont la portée des appuis métrologiques suivant X et les 440 mm sont l'écartement des vis suivant Y après rotation du module. Ils sont perpendiculaires et coexistent dans la transformation candidate V2; la maquette V2 utilise maintenant la longueur réelle d'enveloppe détaillée de 620 mm. Le CG global reste ouvert en raison des masses et interfaces manquantes.

Le registre de masse a été corrigé pour distinguer le mécanisme testé et le chariot de réglage du banc; une ligne supplémentaire sans masse a été ajoutée pour ce dernier. L'estimation de l'arbre d'entrée est actualisée à 0,370 kg selon l'enveloppe 150 mm de l'écran V3, sans être intégrée au sous-total. Vingt-sept tests ciblés passent après mise à jour.

**Suite logique V1 (remplacée par l'implantation V2) :** réconcilier les dimensions et repères avant calcul de CG global. Cette étape est maintenant avancée par la transformation candidate V2; le débord de plaque de 15 mm par côté et le chemin d'effort restent à résoudre.


## Progression du 23 décembre 2026 — intégration V2 du module dans le portique

La divergence apparente entre les entraxes est résolue par l'orientation réelle des sous-ensembles : les 280 mm correspondent à l'écartement des deux appuis métrologiques suivant X, alors que les 440 mm correspondent à l'écartement des deux vis suivant Y après rotation du module. Une transformation rigide candidate est définie : rotation de +90° autour de Z, puis translation `(-100, +220, +128) mm`. Les axes des vis deviennent parallèles à X, séparés de 440 mm suivant Y; l'arbre transversal devient parallèle à Y.

Une nouvelle maquette V2 a été générée en Blender 5.2.6 (BLEND, GLB, rendu PNG et manifeste JSON). Les deux vis sont représentées horizontalement selon les axes du module V3; les quatre pieds de sa plaque sont aux coordonnées transformées `(±355, ±300, 68) mm`. Les longerons du portique ont été déplacés de Y=±270 à Y=±300 mm et les traverses de base passent à une portée physique de 650 mm, afin de porter les quatre pieds de 42 mm sur des longerons de 50 mm. Le modèle poutres 3D V2 a reçu le même changement de coordonnées; le poids propre est en cours de recalcul.

La plaque du module transformée mesure 790×680 mm dans le plan. Elle dépasse l'enveloppe de profondeur nominale de 650 mm de 15 mm de chaque côté, même si les quatre pieds restent dans l'enveloppe des longerons. Ce débord et le chemin d'effort entre cassettes, appuis des cellules et bâti doivent être traités au fit-up; aucune liaison ou résistance n'est validée.

Le CG de la paire d'enveloppes de vis devient `(-72,435 ; 0 ; 140) mm` dans le repère candidat du portique. Celui de la barre transversale V3 est `(163 ; 0 ; 140) mm`. Il s'agit de centroïdes géométriques locaux transformés, pas de la masse ou du CG de l'assemblage complet. La masse de la barre Ø18 est mise à jour à 1,032 kg pour 516,5 mm. Le CG global du banc reste inconnu.

**Suite logique :** résoudre le débord de plaque de 15 mm, vérifier les portées des quatre pieds et détailler le chemin de mesure sans modifier la portée métrologique de 280 mm. Ensuite seulement, finaliser les masses manquantes et les réactions avec le bâti V2 actualisé.


## Progression du 23 décembre 2026 — portique V2, poids propre et réactions aux quatre pieds

La maquette CAO V2 du portique a été générée dans Blender 5.2.6 (BLEND, GLB, PNG et manifeste). Elle applique la transformation candidate du module V3 : rotation de +90° autour de Z, translation `(-100, +220, +128) mm`. Les 280 mm entre appuis métrologiques restent sur X; les axes des deux vis, écartés de 440 mm, sont maintenant sur Y et parallèles à X. Ces dimensions sont orthogonales et non contradictoires.

Les quatre pieds de la plaque du module sont transformés en `(±355, ±300, 68) mm`. Les longerons longitudinaux du portique sont donc déplacés de Y=±270 à Y=±300 mm; les traverses de base atteignent 650 mm de portée physique. Les quatre pieds de 42 mm sont centrés sur des longerons de 50 mm. La plaque du module mesure 790×680 mm et déborde de 15 mm de chaque côté en profondeur au-delà de l'empreinte du portique. En plus, l'enveloppe du réducteur central pénètre de 4 mm dans la plaque de fondation. Ces deux interférences de packaging et le chemin d'effort restent à traiter avant toute liaison détaillée.

Le modèle poutres spatial V2 a été recalculé sur 486 cas et passe les équilibres globaux. Le modèle de poids propre porte 162 cas : masse théorique des seuls tubes 42,55–90,46 kg, poids propre 417,3–887,1 N, CG Z 314,31–541,98 mm. Les sections demeurent des variantes candidates sans choix.

Un nouvel extracteur V2 conserve 162 cas complets avec les réactions simultanées des quatre pieds, soit 648 lignes pied/cas. Il inclut le poids propre des seuls membres RHS/SHS. L'enveloppe verticale combinée est de 1,408 à 2,487 kN par pied; l'équilibre vertical maximal est meilleur que 10⁻⁹ N et les résidus globaux sont également très faibles. Les appuis `pinned` et `fixed` restent idéalisés. Les masses du module, carters, capteurs, actionneur, plaque de base, boulonnerie, soudures, ancrages et le support béton ne sont pas encore intégrés. Ces réactions restent des sorties préliminaires de poutres, pas des efforts d'ancrage ou des charges admissibles.

Le sous-total massique partiel mis à jour est 64,62–112,53 kg (tubes, groupe mobile simulé de 17,1 kg, paire de vis et barre d'arbre V3 de 516,5 mm). Le CG global de l'assemblage reste inconnu. 67 tests ciblés couvrent la CAO V2, l'intégration, les CG locaux, l'inventaire, le poids propre, le modèle structural et l'extraction des réactions, y compris les deux interférences de packaging.

**Suite logique :** résoudre le débord de la plaque de 15 mm, confirmer les surfaces et interfaces réelles des quatre appuis du module, puis intégrer la masse/CG des sous-ensembles physiques. Les assemblages, le contact de plaque, les ancrages et la dalle doivent être dimensionnés séparément et revus avant fabrication ou mise en charge.
