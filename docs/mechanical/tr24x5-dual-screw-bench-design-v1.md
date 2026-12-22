<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — avant-projet du banc instrumenté de partage de charge des deux vis

**Date :** 22 décembre 2026  
**Statut :** `PRELIMINARY_METROLOGY_RANGE_SCREEN_ONLY_NO_TEST_FRAME_OR_LIFT_RELEASE`  
**Objet :** mesurer simultanément les deux réactions d'appui et les deux couples de vis sur un banc autonome, puis confronter ces mesures au modèle statique V4.

> Ce document est une spécification métrologique préliminaire. Il ne constitue ni un plan de construction du bâti, ni une note de calcul structurel, ni une autorisation d'essai sous charge. Les valeurs 420 kg et 720 kg sont des scénarios de calcul du projet, pas des charges d'essai approuvées.

## 1. Pourquoi ce banc

Le modèle V4 montre que la répartition du couple entre les deux vis TR24×5 dépend de l'excentricité et du frottement propre à chaque filetage. Les coefficients actuels (μ = 0,08 à 0,16) sont des sensibilités hypothétiques. Ils n'ont pas été mesurés sur la vis, l'écrou et la lubrification réellement prévus.

Le banc doit fournir, dans une même fenêtre temporelle :

1. la réaction verticale gauche ;
2. la réaction verticale droite ;
3. le couple transmis à la vis gauche, après le renvoi de réduction ;
4. le couple transmis à la vis droite, après le renvoi de réduction ;
5. la vitesse réelle de chaque vis et l'excentricité réelle de la charge.

Une mesure du seul courant moteur, du seul couple moteur ou d'une seule cellule de charge ne permet pas de démontrer le partage des deux branches.

## 2. Enveloppe numérique ayant servi au choix des plages

Le calculateur `screen_tr24x5_dual_screw_bench_instrumentation_v1.py` a évalué directement **5 474 points** : deux masses de référence (420 et 720 kg), 391 excentricités entre −97,5 et +97,5 mm par pas de 0,5 mm, et sept paires de coefficients de frottement gauche/droite.

| Grandeur | Enveloppe calculée | Cas dimensionnant |
|---|---:|---|
| Réaction verticale minimale d'un appui | 709,263 N | 420 kg, bord du pneu, μ = 0,08 / 0,08 |
| Réaction verticale maximale d'un appui | 6 074,983 N | 720 kg, excentricité opposée au côté mesuré |
| Somme maximale des réactions | 7 230,951 N | 720 kg + masse de mécanisme supposée centrée de 17,1 kg |
| Force externe maximale appliquée par le vérin | 7 063,200 N | 720 kg × 9,81 m/s² |
| Couple individuel minimal d'une vis | 0,1671 N·m | 420 kg, bord du pneu, frottement faible |
| Couple individuel maximal d'une vis | 2,1919 N·m | 720 kg, excentricité −97,5 mm, μ gauche/droite = 0,16 / 0,08 |
| Couple total maximal de la paire | 2,6090 N·m | cas de partage de couple dimensionnant |
| Vitesse de vis de référence | 640,38 tr/min | pointe du profil V3 antérieur |
| Moment de charge externe autour du milieu des appuis | 688,662 N·m | 720 kg à 97,5 mm d'excentricité |

Le modèle de support conserve une portée de 280 mm (appuis à ±140 mm), une largeur de pneu de 195 mm et une masse de mécanisme centrée de 17,1 kg. La somme des réactions inclut cette masse de mécanisme ; la force du vérin représente uniquement la charge utile appliquée. La différence doit être rapprochée de la tare réelle du montage pendant l'essai.

Ces valeurs sont des sorties d'un modèle statique rigide à deux appuis. Elles n'incluent pas les chocs, l'accélération, le jeu, les défauts d'alignement, la déformation du bâti, une erreur de montage ou une défaillance. Elles ne sont donc pas des charges admissibles.

## 3. Architecture physique proposée

### 3.1 Disposition générale

Construire un banc fermé de type portique, avec un plateau de support du module et un vérin de chargement vertical à position latérale réglable. Le véhicule complet est exclu de ce premier banc : la charge est appliquée par un poinçon/plateau d'essai rigide qui reproduit la ligne de force et l'excentricité dans le plan considéré.

```text
                 TRAVERSE HAUTE DU PORTIQUE
        ┌──────────────────────────────────────────┐
        │       vérin / actionneur de chargement    │
        │                    │                     │
        │                [LC-ACT]                  │
        │                    │                     │
        │       chariot de positionnement e        │
        │          −120 mm  ...  +120 mm           │
        │                    │                     │
        │          rotule / siège auto-aligneur    │
        │                    ↓ F                   │
        │             plateau de charge            │
        └────────────────────┬─────────────────────┘
                             ↓
                 pièce de contact simulée

             appui gauche             appui droit
              [LC-L]                    [LC-R]
                 │                         │
          support cassette ── V3 ── support cassette
                 │                         │
             [TC-L]                      [TC-R]
                 │                         │
             vis TR24×5                 vis TR24×5
                 └──── arbres / renvois ───┘

          bâti bas, semelle et ancrages à calculer
```

Le dessin ci-dessus est un schéma fonctionnel, pas une géométrie cotée.

### 3.2 Introduction de la charge

Le vérin doit pousser verticalement au travers d'une rotule ou d'un siège auto-aligneur. Son chariot latéral règle l'excentricité de la ligne de force par rapport au milieu des deux appuis. La position doit être mesurée par une règle linéaire ou un encodeur, et non déduite des graduations d'un rail non étalonné.

La course de réglage proposée est au moins ±120 mm pour couvrir l'enveloppe ±97,5 mm avec une marge de positionnement. Un verrouillage mécanique du chariot est nécessaire pendant chaque mesure. Le vérin et le chariot ne doivent pas introduire de composante latérale ou de couple parasite non mesuré.

### 3.3 Chemin de mesure

Les cellules LC-L et LC-R sont montées en compression, chacune en série avec son propre chemin de réaction. Une selle rigide et des interfaces auto-aligneuses limitent les charges latérales et les moments sur les cellules. Le montage doit conserver la position réelle du point de support et ne pas modifier la cinématique de la cassette.

Les capteurs TC-L et TC-R sont insérés dans le chemin de transmission de chaque vis, après le renvoi de réduction latéral et avant la vis TR24×5. Un capteur placé uniquement à l'arbre moteur mesure une grandeur en amont des rapports et des pertes ; il ne remplace pas la mesure du couple effectivement transmis à chaque vis.

LC-ACT mesure séparément la force appliquée par le vérin. Elle permet de contrôler l'équilibre global après correction de la tare du plateau, du poinçon et des pièces mobiles. Elle ne remplace pas les deux cellules de réaction.

## 4. Spécification préliminaire des capteurs

Les plages ci-dessous sont les choix candidats issus de l'enveloppe numérique ; le fournisseur devra confirmer la précision réelle, les charges parasites admissibles, les surcharges, les vitesses maximales, les raccordements et la possibilité d'étalonnage traçable.

| Repère | Mesure | Plage candidate | Exigence métrologique cible |
|---|---|---:|---|
| LC-L | Réaction verticale gauche | 0–10 kN, compression | Incertitude élargie combinée cible ≤1,0 % de la lecture dans la plage d'utilisation ; cellule et montage étalonnés |
| LC-R | Réaction verticale droite | 0–10 kN, compression | Même référence et performances que LC-L ; appairage et étalonnage dans le montage |
| LC-ACT | Force totale de l'actionneur | 0–10 kN, compression | Incertitude élargie combinée cible ≤1,0 % de la lecture ; tare du plateau mesurée |
| TC-L | Couple vis gauche | −5 à +5 N·m | Exactitude cible ≤0,05 % FS ; résolution ≤0,001 N·m ; étalonnage dans les deux sens |
| TC-R | Couple vis droite | −5 à +5 N·m | Même référence et performances que TC-L ; étalonnage dans les deux sens |
| ENC-L/R | Vitesse et sens de chaque vis | au moins ±1 000 tr/min | Encodeur incrémental ≥1 024 impulsions/tour par vis, lecture du sens, compteur matériel |
| POS-E | Excentricité du vérin | au moins −120 à +120 mm | Résolution ≤0,1 mm ; zéro vérifié au milieu des deux appuis |
| POS-Z | Déplacement du coin/chariot | 0–50 mm minimum, à confirmer | Résolution ≤0,01 mm ; mesure sur la pièce mobile réelle |
| TEMP | Écrous et paliers | 0–100 °C minimum de plage | Quatre voies minimum : écrou gauche/droit et palier extérieur gauche/droit |

Utilisation du plein-échelle candidate dans le cas calculé : environ 60,75 % pour chaque cellule d'appui à 6,075 kN, 70,63 % pour la cellule de référence à 7,063 kN, 43,84 % pour un capteur de couple à 2,192 N·m, et 64,04 % pour la plage de vitesse à 640,38 tr/min. Le plus petit effort de support calculé est 0,709 kN ; il faut donc vérifier que la précision annoncée du capteur reste suffisante à ce niveau, pas seulement au plein-échelle.

La cible de précision des capteurs de couple doit être vérifiée sur toute la plage 0,167–2,192 N·m. À ±5 N·m, une exactitude de 0,05 % FS correspond à ±0,0025 N·m. Si le capteur proposé n'atteint pas cette performance, il faudra recalculer l'incertitude sur la part de couple ; ne pas masquer la dégradation par un simple affichage avec davantage de décimales.

Les surcharges admissibles, la limite de rupture et la plage de vitesse doivent être obtenues par écrit du fabricant. Les capacités de mesure 10 kN et ±5 N·m ne sont ni des capacités structurelles ni des limites de sécurité du banc.

## 5. Acquisition et synchronisation

Prévoir au minimum :

- six voies analogiques acquises simultanément : LC-L, LC-R, LC-ACT, TC-L, TC-R et POS-Z ;
- une voie de position numérique POS-E (ou voie analogique supplémentaire si le capteur retenu l'exige) ;
- deux compteurs matériels d'encodeur, un par vis, avec capture au moins 100 kHz ;
- quatre voies de température au minimum ;
- une fréquence d'échantillonnage analogique de 1 000 échantillons/s par voie pour ce programme quasi-statique, avec filtre anti-repliement adapté ;
- une base de temps commune et des horodatages cohérents entre forces, couples, encodeurs, excentricité et températures ;
- acquisition brute non filtrée conservée, puis statistiques de fenêtre calculées séparément.

La fréquence de 1 kHz est une exigence d'acquisition pour suivre les variations pendant les fenêtres stabilisées. Elle ne transforme pas le protocole en qualification aux chocs ou aux transitoires rapides. Les essais dynamiques, les inversions, les blocages et les défauts devront faire l'objet d'une spécification séparée.

Les entrées de pont de jauges doivent disposer de l'excitation, du conditionnement, de l'isolation et du filtrage adaptés aux capteurs réellement retenus. Une interface 24 bits annoncée par le fournisseur ne garantit pas à elle seule 24 bits utiles ; demander le bruit, la résolution effective, la dérive thermique et les spécifications de la chaîne complète.

## 6. Tare, étalonnage et traçabilité

Avant le premier chargement :

1. enregistrer les références exactes, numéros de série, certificats et dates d'étalonnage de LC-L, LC-R, LC-ACT, TC-L et TC-R ;
2. étalonner chaque cellule de charge dans son montage de compression représentatif, en contrôlant l'effet des appuis et des excentricités parasites ;
3. faire vérifier les deux cellules d'appui ensemble, car l'objectif est de comparer leur différence autant que leur somme ;
4. étalonner chaque capteur de couple dans les deux sens, sur plusieurs points couvrant au moins la plage d'utilisation calculée ;
5. contrôler les deux encodeurs par rapport à une référence tachymétrique ; vérifier le sens de rotation ;
6. vérifier POS-E à zéro et à plusieurs positions positives/négatives connues ; vérifier POS-Z contre une référence dimensionnelle ;
7. identifier les voies de température, vérifier les jonctions et documenter l'emplacement réel des sondes ;
8. mesurer séparément la tare du plateau, de la rotule, des adaptateurs et des parties mobiles supportées par les cellules ;
9. enregistrer les zéros immédiatement avant et après chaque série pour détecter la dérive.

L'identifiant d'étalonnage de chaque capteur doit être associé à chaque ligne de données. L'analyseur `analyze_tr24x5_dual_screw_loadshare_measurements_v1.py` signale les identifiants manquants et n'infère pas les coefficients μ à partir des couples mesurés.

## 7. Séquence d'essai proposée

Aucune séquence chargée ne commence avant que le bâti, les ancrages, le vérin, la pièce de contact, les dispositifs de retenue et les limites de charge aient été dimensionnés et revus indépendamment.

| Étape | Contenu | Porte avant de continuer |
|---|---|---|
| 0 | Inspection du bâti, protections, butées, arrêt d'urgence, câblage, étalonnages | Revue sécurité documentée et contrôle à vide |
| 1 | Zéro des capteurs et vérification des signes/horodatages | Toutes les voies cohérentes et non saturées |
| 2 | Rotation à vide, très basse vitesse puis paliers autorisés | Absence de collision, bruit, échauffement ou désynchronisation |
| 3 | Charge faible, centrée, contrôlée par le responsable du banc | Revue des réactions, couples, vitesses et écarts d'équilibre |
| 4 | Augmentation progressive par paliers uniquement autorisés | Validation formelle de chaque palier avant le suivant |
| 5 | Excentricités positives et négatives sélectionnées | Contrôle de stabilité du chariot et du moment appliqué |
| 6 | Répétitions à état thermique comparable | Vérification de la répétabilité et de la dérive |
| 7 | Analyse comparée au modèle | Revue des incertitudes, écarts et hypothèses avant toute modification du modèle |

Les positions 0, ±28, ±56, ±84 et ±97,5 mm peuvent servir de points de comparaison numérique. Elles ne sont pas des ordres d'essai. Les paires μ = 0,08 à 0,16 sont des hypothèses de sensibilité ; on ne doit pas tenter de les créer en modifiant arbitrairement la lubrification. Les coefficients réellement mesurés sur chaque vis doivent être associés à l'essai, ou laissés absents.

## 8. Protections et limites de sécurité

- Portique, semelle, ancrages, traverse, chariot excentré, vérin, rotule, platine et fixations doivent faire l'objet d'un calcul séparé avec les efforts combinés et le moment excentré. Le moment de 688,7 N·m est une sollicitation de référence issue du modèle, pas une capacité requise finale ni une charge de preuve.
- Vérifier flambement des montants et du vérin, flexion/torsion de la traverse, glissement/renversement de la base, fatigue, rigidité et rétention des pièces en cas de rupture.
- Installer des butées mécaniques indépendantes, un limiteur de force/couple, des protections de rotation et de pincement, un arrêt d'urgence et une zone d'exclusion.
- Ne jamais compter sur le logiciel, le capteur de charge ou sa surcharge admissible pour arrêter mécaniquement une défaillance.
- L'opérateur doit commander le banc à distance de la zone dangereuse. Aucune personne ne se place sous le plateau chargé ou dans l'alignement des arbres, vis, accouplements ou éléments susceptibles d'être éjectés.
- Aucun véhicule n'est utilisé sur ce premier banc. Aucun levage de véhicule n'est autorisé par ce document.
- Les essais de preuve du bâti et des accessoires relèvent d'une procédure distincte, préparée et supervisée par une personne compétente.

## 9. Fichiers créés et reproductibilité

- Calcul des plages et des 5 474 points : `simulation/experiments/mechanical-design/screen_tr24x5_dual_screw_bench_instrumentation_v1.py`
- JSON d'exigences : `simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json`
- Enveloppe détaillée : `bench_sensor_range_envelope_v1.csv`
- Tableau instrument : `bench_instrumentation_schedule_v1.csv`
- Tests : `tests/test_tr24x5_dual_screw_bench_instrumentation_v1.py`
- Fiche de mesures synchronisées : `simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv`
- Analyse des futures mesures : `simulation/experiments/mechanical-design/analyze_tr24x5_dual_screw_loadshare_measurements_v1.py`

Recalcul :

```bash
python3 simulation/experiments/mechanical-design/screen_tr24x5_dual_screw_bench_instrumentation_v1.py
```

Vérification :

```bash
python3 -m pytest -q tests/test_tr24x5_dual_screw_bench_instrumentation_v1.py
```

**Conclusion :** le premier banc doit d'abord être un dispositif métrologique autonome, capable de comparer les deux forces et les deux couples en temps réel. Les plages candidates de 10 kN pour les trois cellules de force et de ±5 N·m pour les deux capteurs de couple couvrent l'enveloppe statique actuelle avec une utilisation de plein-échelle inférieure à 71 %. Le dimensionnement physique du bâti, les surcharges admissibles, le choix des références commerciales et l'autorisation de charge restent ouverts.
