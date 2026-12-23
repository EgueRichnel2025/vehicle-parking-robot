# TR24×5 — registre des masses des composants du portique d'essai

**Statut :** `PARTIAL_COMPONENT_MASS_REGISTER_NO_COMPLETE_ASSEMBLY_MASS_NO_RELEASE`  
**Périmètre :** portique d'essai du système de levage à deux vis TR24×5 (charpente fixe, ensemble mobile, transmission, actionnement et instrumentation).

Ce registre sépare les masses théoriques calculées, les hypothèses de modèle, les masses de candidats catalogue et les masses inconnues. Il ne prétend pas connaître la masse totale de l'équipement.

## 1. Masses déjà disponibles

| Sous-ensemble | Quantité / périmètre | Masse | Statut |
|---|---|---:|---|
| Membres RHS/SHS du portique (traverse, montants, grille de base) | 1 | 42.55–90.46 kg | THEORETICAL_GEOMETRY_27_SECTION_COMBINATIONS |
| Chariot mobile du mécanisme testé | 1 | 15.00 kg | MODEL_ASSUMPTION_NOT_MEASURED |
| Rouleaux du mécanisme testé | 6 | 1.20 kg | MODEL_ASSUMPTION_NOT_MEASURED |
| Suiveurs du mécanisme testé | 2 | 0.90 kg | MODEL_ASSUMPTION_NOT_MEASURED |
| Vis TR24×5 | 2 | 3.94 kg | THEORETICAL_SOLID_ENVELOPE |
| Arbre transversal de synchronisation | 1 | 1.03 kg | THEORETICAL_SOLID_SHAFT_GEOMETRY |
| Arbre d'entrée du train central | 1 | 0.37 kg | THEORETICAL_SOLID_SHAFT_GEOMETRY_OVERLAP_REVIEW |

### Clarification des 17,1 kg

La masse de 17,1 kg utilisée dans le modèle de partage de charge correspond au sous-ensemble mobile du mécanisme de levage simulé : 15,0 kg de corps `lift_carriage` + 6 rouleaux × 0,20 kg + 2 suiveurs × 0,45 kg. Elle ne correspond pas au chariot horizontal de réglage excentré dessiné sur le portique; la masse de ce dernier reste inconnue.

## 2. Candidats catalogue — options alternatives

| Composant | Candidat | Quantité d'architecture | Masse enregistrée | Statut |
|---|---|---:|---:|---|
| Transmission mécanique | Arbre d'entrée du train central | 1 | 0.37 kg | THEORETICAL_SOLID_SHAFT_GEOMETRY_OVERLAP_REVIEW |
| Entraînement | Moteur MOONS' / Applied Motion Products SM0602GSL-KCY-BNV avec frein | 1 | 2.00 kg | MANUFACTURER_CANDIDATE_NOT_SELECTED |
| Entraînement | Moteur MOONS' / Applied Motion Products SM0803GSL-KCY-BNV avec frein | 1 | 3.40 kg | MANUFACTURER_CANDIDATE_NOT_SELECTED |
| Entraînement | Réducteur candidat AB090 | 1 | 6.40 kg | CATALOGUE_CANDIDATE_NOT_SELECTED |
| Entraînement | Réducteur candidat PLE040 | 1 | 0.40 kg | CATALOGUE_CANDIDATE_NOT_SELECTED |
| Entraînement | Réducteur candidat PLE060 | 1 | 0.90 kg | CATALOGUE_CANDIDATE_NOT_SELECTED |
| Entraînement | Réducteur candidat PLE080 | 1 | 2.20 kg | CATALOGUE_CANDIDATE_NOT_SELECTED |

Les masses moteur et réducteur sont des valeurs de candidats. Il ne faut pas additionner les options moteur entre elles, ni les réducteurs entre eux. Aucun moteur ou réducteur n'est choisi ; les compatibilités couple, vitesse, frein, interface et thermique restent ouvertes.

## 3. Composants identifiés mais sans masse enregistrée

| Sous-ensemble | Quantité connue | Masse | Information manquante |
|---|---:|---:|---|
| SKF 7204 BEGAP | 6 | À renseigner | Trois paires DB/O: deux vis et une paire centrale d'arbre transversal V3. |
| SKF NU 204 ECP | 5 | À renseigner | Cinq roulements flottants radiaux selon la nomenclature préliminaire. |
| SKF 6204 | 1 | À renseigner | Un roulement de positionnement d'arbre d'entrée, architecture à confirmer avec le réducteur. |
| Capteurs du plan d'instrumentation (cellules, couples, codeurs, positions, températures) | 13 | À renseigner | Nombre de canaux du planning: 3 cellules d'effort + 2 couples + 2 codeurs + 2 positions + 4 températures. |
| Engrenages coniques, moyeux, clavettes et accouplements | À relever | À renseigner | Les efforts de denture sont étudiés séparément; masses physiques des roues et interfaces non consolidées dans ce registre. |
| Écrous TR24×5, porte-écrous et interfaces de chariot | 2 | À renseigner | Deux voies de vis dans l'architecture; masse des écrous et porte-écrous non enregistrée. |
| Chariot horizontal de réglage excentré, rails, blocs et verrouillage | 1 | À renseigner | Le chariot de réglage de la ligne de charge est représenté par une enveloppe CAO de 170×190×64 mm; rails, patins et verrouillage restent conceptuels. |
| Actionneur, tige, siège sphérique et plateau de chargement | 1 | À renseigner | Les volumes CAO sont des enveloppes conceptuelles; aucun modèle commercial sélectionné. |
| Cartouches, carters, couvercles, supports et logements de paliers | À relever | À renseigner | Packaging et interfaces non calculés ni nomenclaturés en masse. |
| Variateur, alimentation, résistance de freinage et câblage puissance | À relever | À renseigner | Références de variateurs documentaires; masse et accessoires non enregistrés. |
| Éprouvette, sièges, adaptateurs et outillage de réaction | À relever | À renseigner | La pièce d'essai est une enveloppe de packaging; aucune masse réelle assignée. |
| Oreilles/platines de pied, goussets, raidisseurs, boulons et ancrages | À relever | À renseigner | Les trois topologies de pied restent non sélectionnées; aucune pièce d'ancrage n'est dimensionnée. |
| Métal de soudure, carters, protections, câbles, capteurs de température auxiliaires et fixations | À relever | À renseigner | Aucun métré ou pesage consolidé; à détailler sur la future nomenclature d'exécution. |

La nomenclature préliminaire des paliers comporte 6 SKF 7204 BEGAP, 5 SKF NU 204 ECP et 1 SKF 6204. Les masses unitaires fabricant ne sont pas encore reprises. Le plan d'instrumentation compte 13 canaux d'appareils : 3 cellules d'effort, 2 transducteurs de couple, 2 codeurs, 2 mesures de position et 4 températures. Les masses et supports de ces appareils restent à obtenir.

## 4. Sous-total partiel — à ne pas confondre avec la masse totale

**64.62 à 112.53 kg** pour les seuls éléments listés comme inclus dans le sous-total : charpente candidate + groupe mobile du mécanisme de levage simulé + deux enveloppes de vis + barre principale d'arbre transversal V3.

Partial known-mass subtotal only: frame member alternatives + modelled mobile carriage components + two screw envelopes + cross shaft. Excludes motor-input shaft due overlap ambiguity, all motor/reducer candidate masses, bearing masses, gear masses, instrumentation, actuator, housings, joints, fixtures and auxiliaries. Not the total mass of the rig.

## 5. État de complétude

- Lignes d'inventaire : 26 ; lignes sans masse : 13.
- Candidats moteur : 2 ; candidats réducteur : 4.
- Roulements identifiés : 12 ; masse fabricant non saisie.
- Canaux d'instrumentation : 13 ; masses non saisies.
- Masse complète du portique d'essai : inconnue ; aucun pesage réel disponible.

## 6. Décision et suite

Le registre permet maintenant de distinguer les éléments connus, les variantes candidates et les masses manquantes sans les confondre. La suite consiste à verrouiller les références physiques, obtenir les masses fabricant, mesurer les pièces non cataloguées, créer les volumes CAO manquants et relever les centres de gravité. Enfin, il faudra peser les sous-ensembles puis l'équipement assemblé.

Aucune masse totale, aucun centre de gravité global, aucune capacité structurelle et aucune masse d'ancrage ne sont libérés. Aucun achat, perçage, fabrication ou chargement n'est autorisé par ce registre.

Générateur : `simulation/experiments/mechanical-design/build_tr24x5_component_mass_inventory_v1.py`
JSON : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.json`
CSV : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.csv`
