<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — prévalidation locale openDAQ / Python 3.14

**Date :** 23 décembre 2026  
**Machine :** richnel-HP-Laptop-15-dw4xxx  
**Statut :** prévalidation ABI réussie ; installation/import Python non terminés ; compilation source non exécutée.

## 1. Objectif et périmètre

Vérifier sans modifier l'installation système si l'environnement Ubuntu du projet peut recevoir le binding Python openDAQ, puis préparer un build SDK isolé. Cette opération est uniquement logicielle. Aucun appareil DAQ SIRIUS XHS n'était connecté et aucun pilote matériel n'a été validé.

## 2. Environnement observé

| Élément | Valeur |
|---|---|
| OS | Ubuntu 26.04.1 LTS |
| Architecture | x86_64 |
| Noyau | 7.0.0-48-generic |
| Python système | 3.14.4 |
| GCC | 15.2.0 |
| CMake | 4.2.3 |
| glibc | 2.43 |
| En-têtes Python | /usr/include/python3.14 présents |
| libusb | runtime et paquet de développement présents |
| Ninja | exécutable non trouvé |
| lld / mono | exécutables non trouvés |
| Générateur CMake | Unix Makefiles disponible |

Le dépôt du projet était propre avant et après le préflight.

## 3. Vérification du binding Python

Un environnement virtuel a été créé sous `/tmp/opendaq-local-sdk-validation-20261223/venv`. La commande `pip index versions opendaq` a identifié la version publiée 3.40.4.

L'installation binaire `opendaq==3.40.4` a fait sélectionner explicitement le wheel :

`opendaq-3.40.4-cp314-cp314-manylinux_2_28_x86_64.whl`

Le diagnostic `pip debug --verbose` de l'environnement Python 3.14.4 contient ce tag dans ses tags compatibles :

`cp314-cp314-manylinux_2_28_x86_64`

La machine expose glibc 2.43, au-dessus de la base manylinux 2.28 indiquée par le wheel.

### Résultat

- **Résolu par pip :** oui, un artefact CPython 3.14 / Linux x86_64 compatible a été identifié.
- **Téléchargement intégral :** non. Le transfert a progressé très lentement ; il a été interrompu avant la récupération complète du wheel.
- **Installation du binding :** non.
- **`import opendaq` :** non testé ; le module est absent de l'environnement virtuel.
- **Découverte du simulateur ou d'un appareil réel :** non testée.

La présence d'un wheel correspondant aux tags ne prouve pas à elle seule que toutes ses bibliothèques dynamiques se chargent correctement sur cet hôte. Un test d'import reste obligatoire.

## 4. Compilation du SDK depuis les sources

La documentation du dépôt openDAQ décrit le build Linux via CMake et un preset GCC. Les prérequis documentés comprennent Git, CMake, Ninja et Python. CMake 4.2.3 et GCC 15.2.0 sont disponibles localement, mais l'exécutable Ninja manque.

Le clone Git / téléchargement de l'archive source a été tenté dans le répertoire temporaire. Le transfert réseau étant anormalement lent, il a été interrompu avant obtention d'un arbre source complet. Aucune configuration CMake, compilation C++ ou construction des bindings depuis les sources n'a donc été exécutée.

Aucun paquet système n'a été installé et aucune commande `sudo` n'a été utilisée. Le Python système n'a pas été modifié ; seule la version de pip à l'intérieur du venv temporaire a été mise à jour.

## 5. Décision technique

Le support d'un wheel CPython 3.14 pour Linux x86_64 est **confirmé au niveau du catalogue de paquets et des tags ABI**. Il ne faut pas encore déclarer Ubuntu 26.04.1 validé pour openDAQ : le chargement du module, le SDK source et l'intégration matérielle restent non testés.

| Porte de validation | État |
|---|---|
| Identité de l'hôte et versions | PASS |
| Tag wheel CPython 3.14 / x86_64 / manylinux 2.28 | PASS |
| Wheel complet téléchargé et installé | NOT_RUN — transfert incomplet |
| Import Python openDAQ | NOT_RUN |
| Simulation / streaming logiciel | NOT_RUN |
| Build du SDK C++ depuis les sources | NOT_RUN — source non récupérée |
| Découverte SIRIUS XHS sous Linux | NOT_RUN — matériel absent |
| Acquisition synchronisée analogique / compteurs / DI | NOT_RUN |
| Confirmation écrite Dewesoft Ubuntu 26.04.1 | PENDING |

## 6. Étape suivante

Reprendre dans cet ordre lorsque le transfert réseau permet une installation complète :

1. récupérer `opendaq==3.40.4` dans le venv isolé ;
2. vérifier `import opendaq`, les bibliothèques partagées et la version ;
3. exécuter un exemple avec le simulateur logiciel openDAQ ;
4. installer Ninja uniquement après accord explicite sur les modifications de la machine, puis configurer et compiler le SDK source dans un nouveau répertoire isolé ;
5. tester la découverte et l'acquisition du SIRIUS XHS sur le matériel réel ;
6. obtenir la confirmation écrite du fournisseur pour Ubuntu 26.04.1 et la configuration d'acquisition simultanée.

**Conclusion :** prévalidation ABI positive, mais validation logicielle et matérielle incomplète. Le SIRIUS XHS demeure un candidat à consulter, pas un matériel sélectionné ou approuvé.
  
## 7. Sources

- Dépôt openDAQ et guide de compilation : https://github.com/openDAQ/openDAQ
- Options CMake openDAQ : https://github.com/openDAQ/openDAQ/blob/main/CMake-Options.md
- Paquet Python openDAQ 3.40.4 : https://pypi.org/project/opendaq/3.40.4/
- Portail documentaire et téléchargements openDAQ : https://docs.opendaq.com/


## 8. Reprise du test — statut PyPI, réseau et stratégie de build

La fiche PyPI officielle de `opendaq 3.40.4` déclare des wheels construits et testés pour Python 3.8–3.14, Windows 64 bits et Linux x86_64 sur manylinux_2_28 (glibc ≥2.28). Le wheel CPython 3.14 de notre hôte est exactement :

- fichier : `opendaq-3.40.4-cp314-cp314-manylinux_2_28_x86_64.whl` ;
- taille publiée : 46 407 836 octets ;
- SHA-256 attendu : `6d490ed99f96bb219ed8615f0465eae0757628dafb73a7a2f1c861ce57dcb11d`.

L'hôte satisfait le seuil glibc avec la version 2.43. La compatibilité annoncée par le fournisseur au niveau de la plateforme Linux x86_64 est donc plus forte qu'une simple correspondance de tags ; cela ne certifie toutefois pas séparément Ubuntu 26.04.1 ni le pilote SIRIUS XHS.

Le téléchargement direct depuis files.pythonhosted.org a été repris. Le réseau a limité le débit ; seulement 7 516 160 octets sur 46 407 836 ont été reçus avant l'arrêt contrôlé du transfert. Le partiel est conservé pour reprise dans :

`~/.cache/opendaq-validation/opendaq-3.40.4-cp314-cp314-manylinux_2_28_x86_64.whl.part`

Des plages HTTP parallèles, un autre point de présence Fastly et plusieurs miroirs PyPI ont été testés. Ils n'ont pas fourni d'accélération exploitable. Le téléchargement n'est pas complet, le SHA-256 n'est pas validé, le paquet n'est pas installé et aucun import n'a été tenté.

La documentation officielle CMake indique que `OPENDAQ_GENERATE_PYTHON_BINDINGS` est désactivé par défaut. Le preset `package` l'active, mais active également les bindings C/C#, les modules client/serveur, référence/simulateur, audio et plusieurs protocoles. Les tests des bindings Python nécessitent en plus OPC UA, streaming natif et WebSocket ainsi que plusieurs modules. Il ne faudra donc pas lancer aveuglément toute la configuration CI/package pour un simple smoke test. La stratégie de build source devra retenir GCC, Python, les bindings Python et le module de référence, en réduisant les modules et tests non nécessaires. Ninja, lld et mono ne sont pas présents ; aucune installation système n'a été lancée.

Le guide PyPI prévoit un smoke test initial avec `opendaq.Instance()` puis l'énumération de `instance.available_devices`. Pour le module de référence, la documentation donne les chaînes `daqref://device0` et `daqref://device1`. Ce sera le premier test après installation ; il ne remplacera pas la découverte du matériel réel.

**Décision :** le support générique CPython 3.14/Linux x86_64 est confirmé par la publication officielle ; l'essai d'installation sur cette machine reste bloqué par le téléchargement incomplet. Aucun import, simulateur local, build C++ ou test matériel n'est déclaré réussi.

### Sources officielles complémentaires

- PyPI openDAQ 3.40.4 — plateformes, Python 3.14, quick start et tailles/checksums : https://pypi.org/project/opendaq/3.40.4/
- README openDAQ — prérequis et build Ubuntu : https://github.com/openDAQ/openDAQ
- Options CMake — bindings Python, modules et dépendances des tests : https://github.com/openDAQ/openDAQ/blob/main/CMake-Options.md
- Presets CMake — preset `package` et modules activés : https://github.com/openDAQ/openDAQ/blob/main/CMakeBasePresets.json

  
## 9. Smoke test Python et flux de référence — réussi

Le wheel complet n'a pas été téléchargé, mais l'index ZIP distant a permis une extraction sélective des composants du paquet officiel 3.40.4 nécessaires au runtime Python et au module de référence. Chaque membre extrait a passé le contrôle CRC de l'archive. Les composants placés dans le venv isolé sont le binding `opendaq.cpython-314-x86_64-linux-gnu.so`, les bibliothèques `libopendaq`, `libdaqcoreobjects`, `libdaqcoretypes`, `libcopendaq`, le wrapper Python et `libref_device_module`. Le venv réutilise le NumPy système en lecture seule ; aucun paquet système n'a été installé.

Les tests ont été exécutés avec `LD_LIBRARY_PATH` non défini :
- import `opendaq` réussi, version rapportée 3.40.4 ;
- création de `opendaq.Instance()` réussie ;
- découverte de `Device 0 / daqref://device0` et `Device 1 / daqref://device1` ;
- connexion à `daqref://device0`, appareil local `RefDev0` ;
- deux canaux (`RefCh0`, `RefCh1`) et signaux (`AI0`, `AI1`) détectés ;
- lecture `StreamReader` en `Float64` sur `AI0` : 775 échantillons sur l'exécution reproductible, tous finis, dans l'intervalle observé [-5, +5].

Le script reproductible, sans dépendance matérielle, se trouve dans `simulation/experiments/mechanical-design/smoke_test_opendaq_python314_v1.py`. Il s'exécute avec :

```bash
$HOME/.cache/opendaq-validation/venv/bin/python \
  simulation/experiments/mechanical-design/smoke_test_opendaq_python314_v1.py
```

L'évidence structurée est dans `simulation/results/tr24x5_opendaq_python314_smoke_v1/tr24x5_opendaq_python314_smoke_v1.json`.

### Interprétation et limites

Il s'agit d'un test logiciel de référence avec des signaux synthétiques, et non d'un essai avec une DAQ physique. La procédure démontre que le binding Python 3.14, le noyau openDAQ et le module de référence fonctionnent sur le poste sans `LD_LIBRARY_PATH` ajouté. Elle ne prouve pas une installation pip complète : le wheel de 46 407 836 octets n'est pas entier, son SHA-256 global n'a pas été validé, et seuls les composants nécessaires au smoke test ont été extraits. Le partiel de 7 516 160 octets demeure dans `~/.cache/opendaq-validation/`.

Le SDK C++ n'a toujours pas été compilé depuis les sources : le transfert du code source est incomplet, et Ninja / lld / mono ne sont pas installés. La confirmation DEWESoft spécifique à Ubuntu 26.04.1, la découverte du SIRIUS XHS réel, l'acquisition cross-domain analogique/compteurs/DI et ses performances restent ouvertes.

**Statut actualisé :** `OPENDAQ_PYTHON_REFERENCE_STREAM_PASS`. Smoke test Python et flux synthétique passés ; compilation source, intégration matérielle et certification hôte non validées. Aucun appareil physique, achat, câblage ou essai mécanique n'est concerné ni autorisé par ce résultat.
