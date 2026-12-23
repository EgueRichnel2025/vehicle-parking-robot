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
