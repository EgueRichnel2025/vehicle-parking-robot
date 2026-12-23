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
