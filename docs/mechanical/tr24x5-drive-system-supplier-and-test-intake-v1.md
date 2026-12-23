<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — fiche fournisseur et protocole de caractérisation du groupe moteur v1

**Statut :** intake vierge — aucune référence moteur, variateur, réducteur ou frein sélectionnée ; aucun essai physique déclaré.

## 1. Objectif et périmètre

Les études précédentes ont défini une enveloppe cinématique de travail, mais elles ne comprennent pas les courbes constructeur d'un moteur réel, les limites du variateur, les inerties de transmission, les pertes mesurées ni le cycle réel. Cette fiche rassemble les informations à demander aux fournisseurs et les mesures à collecter sur un groupe moteur–variateur–réducteur–distribution–frein complet.

Le périmètre correspond à une cassette de roue entraînant deux vis TR24×5. La quantité finale de moteurs, la tension du bus et l'architecture de distribution restent à confirmer.

## 2. Données constructeur obligatoires

### Moteur

Demander la référence exacte et la révision de la fiche technique, pas seulement une désignation commerciale. Il faut le couple continu selon la vitesse, le couple de pointe et sa durée admissible, la courbe couple-vitesse pour la tension et le variateur spécifiés, le courant, la constante de couple, la force contre-électromotrice, les résistances/inductances, l'inertie rotorique, les limites thermiques, le refroidissement, l'indice IP, l'orientation de montage, les codeurs et le frein éventuel.

Une puissance nominale seule ne démontre pas que le moteur peut fournir le couple requis à toute la vitesse. Les zones continues et de pointe doivent être distinguées, et la durée des pics doit être vérifiée.

### Variateur et alimentation

Obtenir le modèle exact, la compatibilité moteur, la plage réelle du bus continu, les courants continus et de pointe avec durée, les réglages de limitation, les limites de vitesse, les interfaces d'encodeur, les protections, le déclassement thermique et les dispositions de régénération. Documenter le traitement de l'énergie en descente et en arrêt, y compris le besoin éventuel d'une résistance de freinage et ses limites.

La tension candidate historique de 48 V n'est pas un bus confirmé. La tension minimale/maximale batterie en charge doit être donnée avec le BMS, les câbles, protections et limites du variateur.

### Réducteur et distribution

Pour le réducteur, obtenir le rapport exact, les couples continu et de pointe, la vitesse maximale d'entrée/sortie, l'efficacité selon vitesse/charge/température/sens, les inerties, le jeu, la rigidité torsionnelle, les charges radiales/axiales, les limites thermiques, le lubrifiant et la durée de vie.

Pour l'étage commun vers les deux vis, fournir la géométrie CAO, nombres de dents ou poulies, rapport réel, capacité de couple, rendement, précharge de courroie ou détails d'engrènement, inertie, rigidité, jeux et tolérance de synchronisation. Ne pas assimiler le rapport global 2:1 d'une étude antérieure à un rapport construit.

### Frein et maintien de la charge

Documenter séparément frein moteur, frein de service, verrouillage mécanique et comportement en perte d'alimentation. Il faut distinguer couple statique de maintien, énergie et fréquence d'arrêts dynamiques, temps d'engagement/libération et procédure de déverrouillage. Le couple électromagnétique du moteur ou le seul variateur ne doit pas être présenté comme un dispositif indépendant de maintien sûr.

## 3. Cycle de service et vérification thermique

Le cycle doit définir, avec une même base temporelle, montée, accélération, vitesse stabilisée, décélération, verrouillage/maintien, descente, freinage, attente et arrêt d'urgence. Pour chaque segment : durée, vitesse, couple/charge, courant, état du frein et conditions de refroidissement.

Le couple thermique équivalent et la vitesse moyenne doivent être calculés à partir du diagramme temporel réel, puis comparés aux courbes couple-vitesse du moteur exact. Schneider Electric rappelle explicitement que le dimensionnement d'un servomoteur demande le couple thermique équivalent et la vitesse moyenne du mécanisme, dérivés du diagramme de cycle, à comparer aux courbes du moteur.

Le balayage historique 1 à 40 cycles/h n'est pas une exigence d'exploitation. Le scénario temporel de référence est désormais explicité comme 8 s montée + 7 s non-mouvement (emplacement au sommet choisi uniquement pour la trace, état non défini) + 8 s descente. Les scénarios 1 à 40 cycles/h ajoutent une attente inter-cycle supplémentaire après ces 23 s ; ils restent des sensibilités. Une trace analytique cinématique à 100 Hz, en smoothstep cubique historique et profil quintique comparatif, est disponible dans simulation/results/tr24x5_operating_cycle_v1/. Ses canaux de couple, courant, tension, température, frein et verrou sont vides : elle n'est pas une mesure ni un fichier de charge NCP. Le maintien supposé moteur désactivé n'est pas validé. Aucune classe de service S1/S2/S3/... n'est attribuée ici : demander la déclaration de service du fabricant et la confronter au cycle réel.

## 4. Données d'essai physique

Le fichier CSV de mesure prévoit un enregistrement synchronisé par échantillon ou fenêtre : vitesse moteur et sortie réducteur, vitesses gauche/droite des vis, couples aux emplacements instrumentés, tension et courant bus, courants de phase, températures moteur/variateur/réducteur/paliers, état du frein et verrou, charge, excentricité, références d'étalonnage, incertitudes et fichier brut.

L'acquisition brute devra conserver les horodatages communs. Les moyennes de fenêtres stables ne remplacent pas les transitoires d'accélération, d'arrêt, d'inversion ou de freinage. Les valeurs doivent être interprétées avec les points de mesure et rapports de transmission réellement documentés.

La fiche reste vierge et le test_status est NOT_PERFORMED. Tout essai physique nécessite au préalable une procédure approuvée, une analyse de risques, un montage protégé, des limites de charge vérifiées, des capteurs adaptés et un responsable compétent. Aucun essai de charge n'est autorisé par le présent document.

## 5. Écran de références normatives — pas une sélection

| Référence | Portée publiée par l'organisme | Limite de l'écran |
|---|---|---|
| IEC 60034-1:2026 | Machines électriques tournantes — caractéristiques assignées et performances ; édition 15 publiée le 13 mars 2026 | IEC exclut les machines destinées aux véhicules routiers et ferroviaires, traitées par IEC 60349 ; classification de l'application à confirmer |
| IEC 61800-1:2021 | Systèmes d'entraînement à vitesse variable DC basse tension | À examiner si le système retenu est un entraînement DC dans son domaine |
| IEC 61800-2:2021 | Systèmes d'entraînement à vitesse variable AC | IEC exclut explicitement les applications de traction et véhicules électriques |
| IEC 61800-5-1:2022 | Exigences de sécurité électrique, thermique et énergétique des systèmes d'entraînement | IEC exclut les BDM/CDM de traction et véhicules électriques ; la version corrigée intègre les corrigenda jusqu'en décembre 2025 |

Ces textes sont des pistes de dépouillement technique. Le système est un actionneur de levage intégré à un projet de robot de parking ; il faut déterminer formellement si l'application est une machine de levage stationnaire, un équipement embarqué ou un autre type de système, et vérifier les exigences nationales béninoises et les normes produit pertinentes. Aucune norme de calcul ou de sécurité n'est déclarée applicable par ce registre.

## 6. État initial

L'audit initial attend 44 champs essentiels, tous vides. Le CSV fournisseur est un questionnaire de demande d'information. Le CSV de mesures ne contient que son en-tête : zéro ligne expérimentale. Les quatre références IEC sont marquées NOT_ASSESSED.

## 7. Sources externes consultées

- IEC, IEC 60034-1:2026 — https://webstore.iec.ch/en/publication/89961
- IEC, IEC 61800-1:2021 — https://webstore.iec.ch/en/publication/62104
- IEC, IEC 61800-2:2021 — https://webstore.iec.ch/en/publication/62105
- IEC, IEC 61800-5-1:2022 — https://webstore.iec.ch/en/publication/62103
- Schneider Electric, How Cycle time and Load are calculated for BSH Servo Motors? — https://www.se.com/in/en/faqs/FA383690/

## 8. Fichiers

- Intake JSON : simulation/inputs/mechanical-design/tr24x5_drive_system_supplier_and_test_intake_v1.json
- Demande fournisseur CSV : simulation/inputs/mechanical-design/tr24x5_drive_vendor_data_request_v1.csv
- Gabarit mesures CSV V1 : simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v1.csv
- Gabarit mesures CSV V2 avec temps monotone : simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv
- Protocole acquisition synchronisée : simulation/inputs/mechanical-design/tr24x5_synchronized_acquisition_protocol_v1.json
- Cartographie canaux : simulation/inputs/mechanical-design/tr24x5_acquisition_channel_map_v1.csv
- Liste de préparation avant essai : simulation/inputs/mechanical-design/tr24x5_pretest_readiness_checklist_v1.csv
- Matrice de préparation M0–M6 : simulation/inputs/mechanical-design/tr24x5_acquisition_test_matrix_v1.csv
- Audit acquisition : simulation/experiments/mechanical-design/audit_tr24x5_synchronized_acquisition_protocol_v1.py
- Définition cycle cinématique : simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json
- Trace de référence analytique : simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_kinematic_trace_v1.csv
- Audit de trace : simulation/experiments/mechanical-design/audit_tr24x5_operating_cycle_v1.py
- Audit : simulation/experiments/mechanical-design/audit_tr24x5_drive_system_supplier_and_test_intake_v1.py
- Résultat : simulation/results/tr24x5_drive_system_supplier_and_test_intake_v1/tr24x5_drive_system_supplier_and_test_intake_audit_v1.json
- Tests : tests/test_tr24x5_drive_system_supplier_and_test_intake_v1.py

## 9. Décisions maintenues fermées

Aucun moteur, contrôleur, réducteur, rapport, architecture de maintien, cycle ou standard applicable n'est sélectionné. Aucun dimensionnement final, calcul local, fabrication ou chargement ne peut être déduit de ces gabarits.

Le registre d'audit comporte 44 champs essentiels à renseigner. La fiche demande aussi un cycle temporel complet avec accélération, maintien, descente, attente et arrêts.
Aucune sélection de moteur, variateur, réducteur, rapport ou frein n'est effectuée dans cette version.
