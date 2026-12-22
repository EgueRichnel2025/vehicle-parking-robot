<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — plan de relevé de la traverse porte-rails V1

**Statut : plan de capture préparé ; relevé physique non commencé.**  
**Blocage : le robot n'a pas encore de châssis physique à mesurer.** Les données CAO restent des enveloppes nominales, pas une section fabriquée.

## 1. Pourquoi ce document existe

Le concept Y100 place deux pieds fixes de rails sur la traverse transversale `Front_Compact_v2_deployed_06`. Le relevé métrologique V5 déjà présent dans le dépôt cible le longeron gauche ; il ne décrit pas cette traverse porte-rails. Ce document complète le protocole sans dupliquer ni modifier son formulaire `front_arm_v5_chassis_interface_metrology_input_v1.json`.

La traverse Y100 est actuellement un bloc CAO de présentation. Son profil réel (tube, barre pleine, tôle pliée, profilé ouvert, assemblage soudé ou autre), son épaisseur, sa matière, ses raccordements et les droits d'attache sont inconnus. Il serait incorrect d'en déduire une selle, une bride, un motif de boulons ou des cordons.

## 2. Référence CAO à retrouver — pas une cible dimensionnelle physique

| Référence dans la scène Y100 | Valeur nominale CAO |
|---|---:|
| Objet support | `Front_Compact_v2_deployed_06` |
| Bornes X | −1110 à −1050 mm |
| Bornes Y | −185 à +185 mm |
| Bornes Z | 12 à 48 mm |
| Plan supérieur du proxy | Z = 48 mm |
| Centre nominal du rail A | X = −1099 ; Y = −170 mm |
| Centre nominal du rail B | X = −1099 ; Y = −70 mm |
| Entraxe nominal des rails | 100 mm |
| Empreinte du pied adaptateur conceptuel | 22 × 24 mm |
| Empreinte du rail proxy | 20 × 20 mm |
| Transition verticale nominale | 8 mm (Z48 vers Z56) |

Les positions Y=−170/−70 mm sont des coordonnées monde de la scène et non des repères gravés sur une pièce. La transformation entre le repère du modèle et le repère du futur châssis physique devra être mesurée et consignée avant de localiser les deux plages d'appui.

![Schéma de principe du relevé Y100](../../assets/diagrams/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.svg)

## 3. Repères et identification avant toute mesure

Identifier la révision exacte du châssis fabriqué, son échantillon, son opérateur et ses conditions de mesure. Photographier la traverse entière, les deux extrémités, le dessous, les liaisons aux longerons et la zone du porte-pivot.

Proposer des repères physiques d'inspection, à confirmer sur la pièce :

- **A** : face supérieure réelle, candidate comme surface de mesure ;
- **B** : face longitudinale latérale réelle ;
- **C** : face d'extrémité transversale réelle.

Ces lettres sont des repères de relevé, pas des datums de fabrication. Documenter l'origine, l'orientation, la transformation CAO/physique et toute incertitude d'alignement. Ne pas supposer que le châssis fabriqué reprend exactement le zéro ou l'orientation de Blender.

## 4. Mesures à capturer

| Zone | Données à enregistrer | Pourquoi |
|---|---|---|
| Section — trois stations | Type de section, largeur extérieure X, hauteur Z, rayons d'angle réellement présents | Distinguer barre, tube, profilé ouvert, tôle ou assemblage ; préparer une représentation fidèle |
| Parois — trois stations | Épaisseur de chaque face, uniquement si section creuse | Aucune épaisseur ne peut être déduite du bloc plein CAO |
| Face supérieure | Planéité locale, pente transversale, rectitude/voilage entre stations | Vérifier la géométrie réelle des surfaces potentiellement accessibles |
| Plage A et plage B | Longueur disponible X, largeur disponible Y, planéité et niveau Z local | Déterminer l'espace réellement disponible à chacun des deux futurs appuis |
| Environnement de chaque plage | Dégagement au-dessus, au-dessous, côté intérieur et extérieur ; distances aux bords, joints et soudures | Vérifier l'accès d'inspection, de montage et d'outillage sans présumer une fixation |
| Relations globales | Écart de hauteur entre les deux plages, torsion de la traverse, distances aux longerons et à la plaque porte-pivot | Vérifier la cohérence spatiale des références et l'enveloppe globale |
| Traçabilité | Matière/grade et preuve, procédé de fabrication, révision, photos, instruments, résolution, incertitude élargie | Rendre les mesures auditables et permettre une revue indépendante |
| Autorisations | Perçage, soudage, serrage par bride, trous existants | Distinguer ce qui est physiquement mesurable de ce qui est autorisé |

Pour chaque caractéristique dimensionnelle, consigner trois observations ou plus, la méthode, l'identifiant de l'instrument, sa résolution et l'incertitude élargie. La résolution n'est pas l'incertitude. Pour une section creuse, mesurer séparément chaque face et chaque station ; pour une barre pleine, laisser les épaisseurs de paroi non applicables au lieu d'inventer des valeurs. Pour un profilé ouvert ou un assemblage complexe, joindre un contour coté ou un scan contrôlé : largeur/hauteur seules ne suffisent pas à reconstruire sa topologie.

## 5. Séquence de capture proposée

1. Confirmer qu'un châssis physique existe et relever sa référence/révision. Tant que ce n'est pas le cas, le dossier reste à l'état `NOT_STARTED_NO_PHYSICAL_ROBOT_CHASSIS`.
2. Photographier les datums A/B/C proposés, les confirmer et enregistrer le repère physique. Photographier aussi les deux plages correspondant aux appuis A/B.
3. Mesurer la section à trois stations : proche de l'appui A, entre les appuis et proche de l'appui B. Les Y nominaux CAO −170/−120/−70 mm servent seulement d'étiquettes de correspondance ; ils ne doivent pas être utilisés comme coordonnées physiques sans transformation validée.
4. Relever les deux plages de support et leurs dégagements. Cartographier également les soudures, joints, trous, nervures, bords et obstacles proches.
5. Identifier la matière par preuve traçable et obtenir une décision écrite sur les procédés d'attache permis/interdits. `unknown` n'est pas une permission.
6. Faire vérifier les mesures, photos, instruments, incertitudes et correspondance CAO/physique par une seconde personne compétente avant toute géométrie de support.

Ne pas percer, meuler, souder, démonter ou charger le châssis pour faciliter cette capture. Les mesures d'épaisseur par ultrasons requièrent un appareil adapté et étalonné pour le matériau et la géométrie réellement rencontrés.

## 6. Fichiers de capture

- Formulaire structuré vierge : `cad/reports/robot/front_arm_v5_y100_crossmember_survey_template_v1.json`.
- Tableau de terrain vierge : `cad/reports/robot/front_arm_v5_y100_crossmember_survey_capture_v1.csv`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.svg`.
- Concept de référence : `docs/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.md`.
- Formulaire distinct du longeron : `cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json`.

Le formulaire est volontairement entièrement vide : aucune dimension nominale CAO n'y est recopiée comme mesure. Les champs de permission d'attache sont à `unknown` et les autorisations structurelles restent `false`.

## 7. Porte de sortie — aucun berceau généré à ce stade

Le dossier de capture ne devient exploitable qu'après fabrication/acquisition du châssis, relevé physique complet et revue des preuves. Même alors, il donnera une géométrie d'interface mesurée, pas une capacité structurelle. La suite devra encore établir les cas de charge et leurs combinaisons, les réactions entre appuis, la résistance/rigidité de la traverse, les attaches, les rails et patins réels, la transmission et les fonctions indépendantes de verrouillage et de protection anti-chute.

**Décision actuelle : Y100 reste un comparateur de packaging ; aucun berceau, appui porteur, matériau, boulon, soudure, charge admissible ou chemin de charge n'est approuvé. Aucune FEA, fabrication, mouvement chargé ou levage de véhicule n'est autorisé.**
