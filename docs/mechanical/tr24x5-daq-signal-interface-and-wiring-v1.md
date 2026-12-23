<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — interface capteurs, câblage et fréquences codeurs v1

**Date :** 23 décembre 2026  
**Statut :** pré-étude d'interfaces et de câblage ; capteurs non sélectionnés ; aucun câblage réel ni essai autorisé.

## 1. Périmètre et règle de conception

Le fichier `tr24x5_daq_sensor_interface_wiring_map_v1.csv` affecte les 35 signaux du protocole à des entrées logiques de l'architecture CompactDAQ candidate. Il définit les types de signaux, l'interface frontale, le conditionnement requis, les fréquences et les données fabricant encore manquantes. Les désignations AI0, DI0, TC0, etc. sont des affectations logiques de travail ; ce n'est pas encore un plan de brochage D-SUB ou un schéma de câblage approuvé.

Aucun capteur n'est acheté ni désigné par une marque/référence. Le type de sortie réel des capteurs détermine la variante du module et le câble final. Il est interdit de déduire une tension, un brochage, une excitation, une gamme ou un facteur d'échelle à partir du seul nom du canal.

## 2. Hôte logiciel — blocage identifié

L'ordinateur de travail a été inspecté directement :

- OS : Ubuntu 26.04.1 LTS ;
- noyau : 7.0.0-48-generic.

La matrice NI Linux Device Drivers **2026 Q4** consultée liste Ubuntu 22.04 et Ubuntu 24.04 (noyaux minimaux 6.8 et 6.17 respectivement). Ubuntu 26.04 ne figure pas dans la matrice. Le CompactDAQ ne peut donc pas être déclaré compatible avec cet hôte actuel. Ce constat n'affirme pas que le matériel ne pourrait jamais fonctionner ; il signifie qu'une compatibilité prise en charge n'est pas documentée pour la version installée. NI doit confirmer par écrit un support 26.04 / noyau 7.x ou le projet devra utiliser un hôte/OS explicitement pris en charge. Ne pas installer ou compiler des pilotes expérimentaux sur la machine de travail comme substitut à une validation fabricant.

## 3. Ponts de jauge — NI-9237

Les voies LC-L, LC-R et LC-ACT sont affectées au premier NI-9237 ; TC-L et TC-R au second. Les canaux AI+/AI− mesurent le pont ; RS+/RS− sont les prises de sense ; EX+/EX− fournissent l'excitation ; les bornes T+/T− concernent TEDS et SC la calibration shunt selon la variante.

Deux familles de connecteurs sont documentées :
- référence 779521-01 : quatre connecteurs RJ-50 ; les câbles sont spécifiques RJ-50 10 broches ;
- références 780264-01 / 780264-02 : variante D-SUB 37 broches avec câblage/breakout compatible.

**Ne jamais brancher un câble RJ-45 standard dans le connecteur RJ-50 du NI-9237** : NI signale que cela endommage le connecteur et peut rendre la calibration shunt inopérante.

L'excitation interne propose 2,5 V, 3,3 V, 5 V ou 10 V, avec une puissance totale limitée à **150 mW par module**. Le module peut réduire automatiquement l'excitation lorsque la puissance demandée par les ponts dépasse cette limite. La puissance doit être calculée à partir de la résistance et du câblage exacts de chaque capteur avant de choisir le niveau. Pour un exemple strictement hypothétique de ponts complets de 350 Ω :
- 4 ponts à 3,3 V : environ 124,46 mW au total, sous la limite ;
- 4 ponts à 5 V : environ 285,71 mW, au-dessus de la limite.

Cela ne signifie pas que nos cellules auront 350 Ω. Pour les demi-ponts et quarts de pont, la résistance équivalente à utiliser dans le calcul est différente. L'excitation externe est une possibilité NI mais doit être conçue et documentée ; elle n'est pas ajoutée au schéma à ce stade.

## 4. Entrées différentielles conditionnées — NI-9220

L'affectation logique de base est :
- AI0 : VBUS mesuré par un transducteur isolé ;
- AI1 : IBUS mesuré par un transducteur de courant isolé ;
- AI2 : excentricité POS-E ;
- AI3 : déplacement POS-Z.

Le NI-9220 accepte des entrées différentielles AI+ / AI− / COM dans la plage de mesure ±10 V, avec 16 bits et échantillonnage simultané. La référence active consultée est 782615-02, version D-SUB 37 positions. La version spring-terminal 785188-01 est indiquée Mature / non recommandée pour une nouvelle conception.

Les signaux VBUS et IBUS doivent être mis à l'échelle par des transducteurs isolés adaptés à toute l'enveloppe électrique. **Un bus candidat 48 V ne doit pas être connecté directement à l'entrée ±10 V du NI-9220.** Même règle pour les courants de puissance : ne pas brancher directement un conducteur de puissance, un shunt non conditionné ou une sortie de phase de variateur à ce module.

POS-E et POS-Z nécessitent un transducteur avec sortie conditionnée ; un LVDT brut requiert son excitation/démodulation/conditionnement propre.

TC-M et TC-G peuvent avoir une sortie mV/V ou une sortie tension conditionnée selon le capteur choisi. Si mV/V, les voies de pont libres du NI-9237 doivent être utilisées sous réserve du budget d'excitation ; si sortie ±10 V isolée/conditionnée, NI-9220 peut être utilisé. Le type de sortie n'est pas encore connu, donc aucune allocation finale n'est faite.

Les trois canaux I-PHASE-U/V/W sont facultatifs. Un enregistrement à 1 kS/s n'est pas acceptable pour reconstruire les formes d'onde PWM et en déduire des valeurs RMS/crête. Le taux d'acquisition doit être fixé à partir de la fréquence PWM, de la bande passante du transducteur, du filtrage anti-repliement et des transitoires ; le NI-9220 annonce jusqu'à 100 kS/s/voie, mais cela ne prouve pas à lui seul que cette cadence suffit pour le variateur qui sera choisi.

## 5. Codeurs — NI-9361 et calcul de fréquence

L'affectation est :
- NI-9361-A : ENC-M sur DI0/DI1/DI2 (A/B/Z) et ENC-G sur DI3/DI4/DI5 ;
- NI-9361-B : ENC-L sur DI0/DI1/DI2 et ENC-R sur DI3/DI4/DI5.

Un codeur incrémental avec mesure position/index utilise les signaux A, B et Z. NI indique que huit lignes d'entrée permettent deux codeurs avec A/B/Z par NI-9361 ; quatre codeurs nécessitent donc deux modules. Sans index Z, le nombre de codeurs possible peut être plus grand, mais ce n'est pas le profil de mesure retenu.

Les variantes NI-9361 ont deux plages électriques à distinguer :
- 783407-01 : entrée 0–5 V et six compteurs ;
- 783407-02 : entrée 0–24 V et huit compteurs.

Les deux utilisent un D-SUB mâle 37 broches. Le choix entre les variantes dépend des niveaux de sortie et de la topologie single-ended/différentielle du codeur. Un codeur 5 V TTL, un codeur RS-422 différentiel et un codeur push-pull 24 V ne doivent pas être traités comme interchangeables sans validation NI.

### 5.1 Calcul PPR

La feuille de calcul définit PPR comme le nombre de cycles de la voie A par tour. La fréquence appliquée à chaque entrée A ou B est :

`f_{A/B} = PPR × n_{rpm} / 60`

En décodage quadrature X4, la cadence de comptage est quatre fois cette fréquence. Cette cadence de comptage n'est pas la fréquence électrique d'entrée. NI précise une limite d'entrée de signal de 1 MHz ; au-delà, le comportement peut sortir des spécifications d'entrée.

Pour le candidat moteur documenté, 3 900 tr/min est la vitesse mécanique maximale du moteur (moteur toujours non sélectionné). Avec un codeur de 1 024 PPR :
- fréquence de A ou B : **66,56 kHz** ;
- cadence de comptage X4 : **266 240 counts/s** ;
- utilisation de la limite d'entrée 1 MHz : **6,656 %**.

À 8 192 PPR, le signal A/B serait 532,48 kHz à 3 900 tr/min ; à 16 384 PPR, il serait 1,06496 MHz et dépasserait la limite publiée. Le maximum mathématique sans marge à 3 900 tr/min est environ 15 384 PPR. Ce seuil n'est pas une recommandation de sélectionner un codeur à cette résolution ; la marge, les câbles, les niveaux électriques et le décodeur doivent être vérifiés.

Les vitesses de 3 000 / 3 900 tr/min du moteur, 640,38 tr/min des vis et la plage ±1 000 tr/min des codeurs vis sont des valeurs candidates/historiques de modèle, non des mesures. Le régime réel de la sortie réducteur et de chaque vis doit provenir de la cinématique finale, pas d'une hypothèse de partage.

## 6. Température — NI-9213

Le NI-9213 est un module thermocouple 16 voies avec bornes TC+ et TC− ; les voies sont multiplexées/scannées et partagent une référence COM isolée du châssis. Le mode haute vitesse donne 75 S/s pour tous les canaux ; le mode haute résolution ne donne qu'environ 1 S/s pour tous les canaux. Le mode haute vitesse est donc requis pour l'objectif ≥10 Hz. Le balayage n'est toutefois pas parfaitement simultané : conserver les délais de voie et la base de temps DAQ dans l'export.

Le NI-9213 ne lit pas directement une Pt100/Pt1000 ou une NTC. La voie TEMP-MOTOR-WINDING ne peut y être raccordée que si le fabricant du moteur fournit une thermocouple intégrée ou un signal thermocouple approuvé. Si le moteur fournit une RTD/NTC, une autre carte de mesure ou un conditionneur compatible sera nécessaire. Le thermocouple, son type, les fils d'extension, la compensation de soudure froide et les emplacements physiques restent à définir.

## 7. États numériques — NI-9423

Le NI-9423 dispose de huit entrées logiques à courant absorbé, isolées de la terre au niveau spécifié par NI. Pour les niveaux logiques publiés, l'état ON exige 11–30 V et au moins 3 mA ; OFF est ≤5 V. La plage 5–11 V n'est pas un état logique garanti. Le module doit donc recevoir des sorties sourcing compatibles ou une interface opto-isolée adaptée.

Les entrées DRIVE-ENABLE, DRIVE-FAULT, BRAKE-COMMAND, BRAKE-FEEDBACK, LOCK-FEEDBACK, E-STOP auxiliaire, GUARD-INTERLOCK et CYCLE-MARKER sont des entrées de surveillance. Pour les signaux de sécurité, seules des sorties auxiliaires approuvées et isolées peuvent être observées. Le DAQ ne doit pas être inséré en série dans l'arrêt d'urgence, ni charger ou modifier un circuit de sécurité. L'horodatage du NI-9423 devra être démontré sur la configuration et la tâche DAQ réelles ; sa caractéristique « 1 µs » n'est pas automatiquement l'erreur temporelle de l'ensemble du système.

## 8. Câblage, séparation et dossier à obtenir

Avant de figer les plans de fils, demander pour chaque capteur :
- référence fabricant et fiche technique exacte ;
- schéma de brochage, connecteur, couleurs et câble recommandé ;
- nature du signal, amplitude, polarité, impédance et sortie single-ended/différentielle ;
- excitation, consommation, résistance de pont, sensibilité mV/V et capacité de surcharge ;
- isolation, mise à la terre, blindage, longueur de câble et conditions EMI ;
- plage, bande passante, fréquence maximale, réponse transitoire et certificat d'étalonnage.

Séparer physiquement les câbles de puissance, moteur et variateur des lignes pont, thermocouple et codeur ; appliquer les recommandations de paires torsadées et de blindage du constructeur de chaque capteur/module. Les blindages et références COM doivent suivre un schéma de mise à la terre revu, pas être reliés arbitrairement aux deux extrémités. Les traversées, presse-étoupes, rayon de courbure, flexion répétée et protection mécanique seront définis sur le banc réel.

## 9. Décisions et livrables

Le registre de câblage comporte 35 canaux. Le calculateur crée 35 lignes de comparaison fréquence codeur et 12 cas hypothétiques de budget d'excitation. Les capteurs, connecteurs définitifs, conditionneurs, câbles, brochages et versions d'OS restent non sélectionnés. Le statut de l'étude est `INTERFACE_SCREEN_COMPLETE_SENSOR_AND_HOST_COMPATIBILITY_BLOCKED`.

****Aucun essai physique autorisé.** Aucun achat, calibration, câblage réel, fabrication ou chargement n'est autorisé par cette pré-étude.**

## Sources officielles

- NI-9237 connecteurs RJ-50/D-SUB et excitation 150 mW : https://www.ni.com/docs/en-US/bundle/ni-9237-specs/page/specs.html
- NI-9237 excitation 2,5/3,3/5/10 V et calcul de puissance : https://www.ni.com/docs/en-US/bundle/ni-9237-getting-started/page/overview.html
- Avertissement RJ-45 sur connecteur RJ-50 : https://www.ni.com/docs/en-US/bundle/ni-9237-specs/page/specs.html
- NI-9220 connecteurs et entrées AI+/AI−/COM : https://www.ni.com/docs/en-US/bundle/ni-9220-getting-started/page/overview.html
- NI-9361 nombre de codeurs avec A/B/Z : https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z0000015CruSAE
- NI-9361 limite d'entrée 1 MHz : https://knowledge.ni.com/KnowledgeArticleDetails?id=kA0VU00000022dd0AA
- NI-9361 connexions codeurs single-ended/différentielles : https://www.ni.com/docs/en-US/bundle/ni-9361-getting-started/page/connecting-incremental-encoders.html
- NI-9213 bornes thermocouple : https://www.ni.com/docs/en-US/bundle/ni-9213-getting-started/page/overview.html
- NI-9423 niveaux et bornes : https://www.ni.com/docs/en-US/bundle/ni-9423-specs/page/specs.html
- NI Linux Drivers 2026 Q4 compatibility : https://www.ni.com/en/support/documentation/compatibility/26/ni-linux-device-drivers-2026-q4-compatibility.html
