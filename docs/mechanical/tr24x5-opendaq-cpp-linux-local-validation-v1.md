<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — validation locale C++ openDAQ 3.40.3

**Date :** 23 décembre 2026  
**Hôte :** Ubuntu 26.04.1 LTS / x86_64  
**Statut :** `OPENDAQ_CPP_REFERENCE_STREAM_PASS`  
**Périmètre :** compilation et exécution d'un petit client C++ contre le module de référence openDAQ. Aucun matériel DAQ physique n'a été connecté.

## 1. Résumé

Le SDK C++ openDAQ 3.40.3 officiel a été récupéré sous forme de paquet Debian amd64, vérifié par SHA-256, puis extrait dans le cache utilisateur. Aucun `apt install`, `dpkg -i`, `sudo` ou changement de bibliothèque système n'a été effectué.

Une application C++17 a été compilée localement avec GCC 15.2 et CMake 4.2.3. Elle a chargé les modules depuis le chemin d'extraction, découvert les appareils de référence, connecté `daqref://device0`, trouvé les signaux `AI0` et `AI1`, puis lu des échantillons Float64 depuis `AI0`.

La dernière exécution du lanceur reproductible a lu 86 échantillons, tous finis, sur l'intervalle observé [-5, +5]. La quantité lue varie avec le moment de lecture d'un flux continu ; les critères vérifiés sont la connexion, l'existence du signal et la réception de données finies.

## 2. Paquet SDK officiel

| Élément | Valeur |
|---|---|
| Paquet | `opendaq` |
| Version | 3.40.3 |
| Architecture | amd64 |
| Fichier | `opendaq-3.40.3-x86_64-linux-gcc-13-release.deb` |
| Taille | 56 058 210 octets |
| SHA-256 attendu | `46c178b1bb1022646bd6f123e0a58d41726fe1c8a6fd9f439d95fd7bdf79287b` |
| SHA-256 obtenu | identique — PASS |
| Extraction | `~/.cache/opendaq-validation/cpp-sdk-3.40.3/prefix/opt/opendaq` |

Le paquet contient les headers C++, les bibliothèques partagées, les exports CMake et les modules, dont `libref_device_module-64-3.module.so`. Il a été extrait avec `dpkg-deb -x` dans le cache utilisateur, sans installation système.

La version du SDK C++ est **3.40.3**. Le test Python effectué auparavant utilisait le binding **3.40.4** ; les deux environnements et bibliothèques sont restés distincts.

## 3. Environnement et chaîne de compilation

| Élément | Valeur |
|---|---|
| Ubuntu | 26.04.1 LTS |
| Noyau | 7.0.0-48-generic |
| Architecture | x86_64 |
| GCC / G++ | 15.2.0 |
| CMake | 4.2.3 |
| glibc | 2.43 |
| Standard C++ | C++17 |
| Cible CMake SDK | `daq::opendaq` |

La configuration `openDAQConfig.cmake` s'est chargée correctement avec les dépendances `fmt`, `tsl-ordered-map`, `date` et `xxHash` résolues depuis le préfixe extrait.

La compilation locale du client a réussi contre le SDK publié `gcc-13-release`, à l'aide de G++ 15.2. L'exécutable ELF x86-64 a un RUNPATH vers le répertoire `lib` du SDK. La vérification `ldd` ne signale pas de bibliothèque manquante.

L'application s'exécute avec `LD_LIBRARY_PATH` explicitement non défini. Le répertoire des modules est fourni à `daq::Instance()` via `OPENDAQ_MODULES_DIR`.

## 4. Résultat du test C++

Le programme a exécuté les opérations suivantes :

1. création de `daq::Instance` avec le répertoire des modules ;
2. énumération des appareils disponibles ;
3. confirmation des deux références `daqref://device0` et `daqref://device1` ;
4. connexion à `daqref://device0`, nom local `RefDev0` ;
5. détection de `AI0` et `AI1` via l'énumération récursive des signaux ;
6. création d'un `StreamReader` avec valeur Float64, domaine Int64 et événements ignorés ;
7. lecture de données sur `AI0` et contrôle de la finitude des valeurs.

**Dernière exécution reproductible :**

| Mesure | Résultat |
|---|---:|
| Appareils de référence requis trouvés | 2 / 2 |
| Appareil connecté | `RefDev0` |
| Signaux | `AI0`, `AI1` |
| Type de valeur | Float64 |
| Échantillons lus sur `AI0` | 86 |
| Valeurs finies | 86 / 86 |
| Minimum / maximum observés | -5 / +5 |
| Statut | `OPENDAQ_CPP_REFERENCE_STREAM_PASS` |

La découverte a également listé des périphériques audio miniaudio du poste et un simulateur openDAQ local. Cela confirme que le gestionnaire de modules peut charger plusieurs modules du paquet ; ces périphériques ne sont pas des capteurs du banc.

## 5. Reproduction

Le projet est autonome dans :

- `simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/main.cpp`
- `simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/CMakeLists.txt`
- `simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/run_smoke.sh`

Lanceur :

```bash
simulation/experiments/mechanical-design/opendaq_cpp_reference_smoke_v1/run_smoke.sh
```

Par défaut, le lanceur utilise le SDK extrait ici :

```text
~/.cache/opendaq-validation/cpp-sdk-3.40.3/prefix/opt/opendaq
```

Pour un autre emplacement, définir `OPENDAQ_SDK_PREFIX`. Le répertoire de compilation par défaut est également placé dans le cache utilisateur ; aucun artefact CMake n'est généré dans le dépôt.

Le résultat structuré de la dernière exécution est :

`simulation/results/tr24x5_opendaq_cpp_smoke_v1/tr24x5_opendaq_cpp_smoke_v1.json`

## 6. Portée et limites

### Validé

- intégrité du paquet SDK officiel par checksum ;
- extraction privée du SDK C++ ;
- découverte et chargement des modules openDAQ 3.40.3 ;
- compilation d'un client C++17 avec G++ 15.2 ;
- liaison vers le SDK C++ ;
- chargement du module de référence et lecture d'un flux synthétique ;
- exécution sans `LD_LIBRARY_PATH` ajouté.

### Non validé

- compilation complète du SDK openDAQ depuis ses sources ;
- certification écrite DEWESoft spécifique à Ubuntu 26.04.1 ;
- présence, découverte et acquisition depuis un SIRIUS XHS physique ;
- acquisition simultanée analogique / compteurs / entrées numériques ;
- décalage temporel cross-domain, précision, étalonnage et incertitude ;
- comportement réel des capteurs et performances de mesure du banc TR24×5.

La compilation prouve que le client C++ construit avec le SDK binaire fonctionne sur le poste. Elle ne prouve pas que le transport Linux ou les fonctionnalités spécifiques du SIRIUS XHS sont activés ou supportés sur cet OS.

**Conclusion :** le chemin logiciel C++ openDAQ et le flux de référence synthétique fonctionnent sur le PC du projet. SIRIUS XHS reste un candidat à consulter, sans sélection définitive. Aucun achat, câblage, essai physique, chargement ou autorisation de sécurité n'en découle. La DAQ reste strictement un système de mesure, indépendant des arrêts d'urgence, freins, verrous et interverrouillages.

## 7. Sources officielles

- Release openDAQ 3.40.3 : https://github.com/openDAQ/openDAQ/releases/tag/v3.40.3
- Portail officiel de téléchargement SDK : https://docs.opendaq.com/
- Dépôt et code source openDAQ : https://github.com/openDAQ/openDAQ
- Documentation développeur openDAQ : https://docs.opendaq.com/manual/

## 8. Nouvelle porte d'intégration : firmware et réseau SIRIUS XHS

La vérification documentaire Dewesoft ajoute deux exigences distinctes au smoke test du SDK.

### Firmware côté appareil

Dewesoft indique dans l'annonce DewesoftX 2025.3 du 19 décembre 2025 que le firmware des plateformes DAQ récentes inclut le support natif openDAQ et que SIRIUS XHS est livré avec un firmware compatible openDAQ. La page produit confirme la conformité openDAQ du XHS et l'accès depuis des clients Linux, C++ ou Python.

Cependant, le catalogue officiel Drivers and Firmware liste aussi un paquet distinct intitulé **SIRIUS XHS openDAQ firmware upgrade package** (publication affichée au 1 avril 2026). Dewesoft le décrit comme adapté à des cas d'intégration spécifiques, avertit qu'il peut ne pas convenir à toutes les configurations et recommande de contacter son support avant de l'utiliser. La page précise que tous les amplificateurs SIRIUS-XHS sortis sont couverts par cette release, avec quelques limitations mineures sur XHS-UNI. Le champ de version du catalogue est vide.

Les deux informations ne sont pas contradictoires : le support natif openDAQ est annoncé comme présent sur les firmwares récents livrés d'origine, tandis que le firmware distinct répond à des usages spécialisés. Il ne faut donc **ni supposer qu'une mise à jour spéciale est toujours obligatoire, ni flasher ce paquet sans validation de Dewesoft**. Pour notre architecture à trois tranches XHS-UNI et SuperCounter, la version de firmware d'usine, le besoin éventuel du paquet spécialisé et la portée exacte des limitations XHS-UNI doivent être confirmés par écrit pour les références matérielles exactes.

### Transport et pare-feu

Le manuel réseau Dewesoft pour les appareils openDAQ indique le socle suivant :

| Transport/service | Règle documentée | Rôle |
|---|---|---|
| UDP 5353 / mDNS | Multicast sortant vers 224.0.0.251 (IPv4) et FF02::FB (IPv6), réponses entrantes permises | Découverte openDAQ |
| TCP 7420 | Sortant vers l'adresse du serveur cible | Configuration et streaming natifs openDAQ par défaut |
| TCP 4840 | Sortant vers l'adresse du serveur OPC UA | Seulement si OPC UA est utilisé |
| TCP 22 | Sortant vers le serveur | Configuration avancée, scripts ou transfert de fichiers, non nécessaire pour le smoke test standard |

Le même manuel précise que le SIRIUS XHS connecté en USB fonctionne comme périphérique réseau **RNDIS** et utilise les mêmes protocoles que la connexion réseau. L'USB ne doit donc pas être traité comme une liaison USB DAQ conventionnelle qui contournerait la configuration IP et les règles réseau.

Pour un futur essai matériel, utiliser un segment DAQ isolé et limiter les règles aux adresses du PC et de l'appareil ; ne pas ouvrir globalement ces ports sur tous les réseaux. La liste de ports provient du manuel Dewesoft et reste à confirmer par le fabricant pour le client SDK Linux précis et le firmware effectivement livré.

### Ce que ces informations ne démontrent pas

- Aucun SIRIUS XHS n'a été connecté au poste pendant nos tests ; aucun scan mDNS, connexion TCP 7420, test GLAN, USB/RNDIS ou streaming matériel n'a été exécuté.
- Le fait que notre SDK client fonctionne avec le module de référence ne valide ni le firmware ni la compatibilité d'un amplificateur matériel.
- Le fonctionnement de l'API C++ sous Ubuntu 26.04.1 ne constitue pas une déclaration de support contractuel de cette distribution par Dewesoft.
- Les limites fonctionnelles XHS-UNI pour l'acquisition de ponts, thermocouples, compteurs et DI ne sont pas encore détaillées par le fournisseur.

### Conditions avant de lever la porte fournisseur

1. Identifier la référence, la révision matérielle, le numéro de série et la version firmware exacte de chaque tranche XHS-UNI et du SuperCounter proposés.
2. Demander à Dewesoft si le firmware standard livré expose déjà l'API openDAQ nécessaire, ou si la mise à niveau spécialisée est indiquée pour cette configuration ; obtenir les notes de version et les restrictions XHS-UNI.
3. Obtenir une confirmation écrite du support openDAQ sur Ubuntu 26.04.1 avec notre client SDK C++ 3.40.3 et le binding Python 3.40.4.
4. Faire confirmer le transport conseillé (GLAN ou USB/RNDIS), la découverte mDNS, les ports nécessaires et la configuration IP/pare-feu.
5. Seulement lorsqu'un appareil sera disponible et que le fournisseur aura approuvé la configuration, exécuter un essai de découverte, de lecture native continue, de perte de paquets, puis de synchronisation analogique/compteurs/DI.

Aucun firmware n'a été téléchargé, installé ou modifié sur un appareil. Aucune demande n'a été envoyée au fournisseur. Le test physique reste non effectué.

## 9. Sources officielles complémentaires

- DewesoftX 2025.3, annoncé le 19 décembre 2025 — support openDAQ natif dans le firmware des plateformes récentes : https://dewesoft.com/blog/dewesoftx-2025-3-released
- Catalogue Drivers and Firmware — paquet de mise à niveau spécifique SIRIUS XHS openDAQ et restrictions XHS-UNI : https://dewesoft.com/download/drivers-and-firmware
- Manuel Dewesoft — ports réseau et pare-feu des appareils openDAQ, y compris SIRIUS XHS USB/RNDIS : https://manual.dewesoft.com/x/setupmodule/devices/network-and-firewall-rules-for-use-of-dewesoft-devices
- Produit SIRIUS XHS — conformité openDAQ et transport GLAN/USB : https://dewesoft.com/products/sirius-xhs
