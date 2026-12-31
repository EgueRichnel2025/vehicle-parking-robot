<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 Mecanum — continuité géométrique des faces de support de rondelle V1

**Date :** 31 décembre 2026  
**Statut :** `SUPPORT_FACE_CONTINUITY_GEOMETRY_AUDITED_ANTI_ROTATION_FEATURE_AND_CARRIER_STRENGTH_OPEN`  
**Périmètre :** audit en lecture seule des 144 faces annulaires de support dans la scène candidate du carrier traversant. Aucune géométrie de rondelle, goupille ou épaulement n'a été ajoutée à la scène.

## 1. Objet

Les études précédentes avaient évalué les enveloppes annulaires de la rondelle et comparé des concepts de capture anti-rotation par goupilles. La présente étude vérifie où se trouvent réellement les faces de support sur les carriers partagés, leur continuité géométrique nominale, leur proximité avec les enveloppes de cartouche, et la sensibilité du résultat à la tolérance de planéité numérique.

Elle ne transforme pas le carrier géométrique en pièce structurelle qualifiée. Les 16 objets sont des maillages d'étude intégrés par booléens ; leur topologie ne démontre ni un procédé de fabrication, ni une liaison résistante, ni un ancrage au châssis.

## 2. Scène et inventaire

Scène auditée :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend`

| Famille | Quantité |
|---|---:|
| Racines de roue | 8 |
| Carriers latéraux partagés | 16 |
| Références géométriques de support intégrées | 144 |
| Enveloppes de cartouche correspondantes | 144 |
| Faces de support auditées | 144 |
| Sites par carrier | 9 |
| Motifs de goupilles examinés | 7 |
| Diamètres d'épaulement comparés | 2 |
| Lignes de scénarios | 2 016 |

Chaque carrier contient les géométries de plaque latérale, de racines de support intégrées et de monobloc araignée, percées pour les neuf axes de galets. Les objets source de support sont masqués dans cette scène et utilisés comme références géométriques. Les faces visibles ont été recherchées directement dans le maillage du carrier, et non déduites uniquement de l'objet source masqué.

### Topologie des carriers

Les 16 maillages de carrier sont chacun composés d'une seule composante connexe, sans arête non-manifold et sans bord libre. Les 144 sites se répartissent exactement à neuf par carrier.

C'est un résultat topologique sur les maillages numériques. Il ne prouve pas que la plaque, les racines et le monobloc peuvent être fabriqués ou assemblés comme un seul élément, ni qu'une liaison mécanique réelle transmet les réactions au châssis.

## 3. Mesure des faces annulaires

Le repère de chaque face est reconstruit à partir des anneaux de référence des supports. Les rayons mesurés sur les 144 sites sont :

| Mesure | Étendue |
|---|---:|
| Diamètre extérieur mesuré | environ 12,00005–12,00012 mm |
| Diamètre intérieur mesuré | environ 8,08840–8,08847 mm |
| Rayon extérieur | 6,000027–6,000061 mm |
| Rayon intérieur | 4,044199–4,044233 mm |

L'alignement normal des polygones coplanaires sélectionnés est très proche du plan de référence (minimum du produit scalaire absolu : 0,9999993). Cependant, la triangulation booléenne n'utilise pas un découpage identique sur tous les sites : le nombre de polygones coplanaires reconnus varie de 8 à 48 par site.

La somme des polygones retenus pour cette vérification ne recouvre pas toujours toute la face. Son aire minimale/maximale est donc conservée dans le JSON comme **sous-ensemble polygonal diagnostique**, et ne doit pas être interprétée comme l'aire complète de contact ou comme une perte réelle de surface. La couverture principale ci-dessous repose sur une méthode de rayons échantillonnés.

## 4. Échantillonnage de la face et sensibilité à la tolérance

La méthode projette une grille de points sur l'anneau de référence, avec un pas de 0,20 mm et une marge de 0,05 mm à l'intérieur des bords. Un rayon est lancé depuis 0,02 mm au-dessus du plan nominal vers le maillage du carrier. La distance du point d'impact au plan de référence est ensuite comparée à trois seuils :

| Tolérance numérique de plan | Couverture minimale observée | Sites atteignant au moins 98 % |
|---:|---:|---:|
| 0,002 mm | 22,76 % | 72 / 144 |
| 0,005 mm | 71,94 % | 128 / 144 |
| 0,010 mm | 100 % | 144 / 144 |

La médiane de couverture est de 99,80 % à 0,002 mm et de 100 % aux deux seuils supérieurs. Le résiduel maximal de tous les impacts est d'environ 0,00670 mm. Les 144 anneaux de référence restent à moins de 0,000060 mm de leur enveloppe de cartouche correspondante sur les 96 points de bord contrôlés par site.

**Interprétation importante :** les 144 sites atteignent le seuil de couverture de 98 % uniquement lorsque le résiduel de plan de 0,010 mm est accepté. À 0,005 mm, 16 sites restent sous ce seuil ; à 0,002 mm, 72 sites restent sous ce seuil. La valeur de 0,010 mm est un seuil d'analyse exploratoire et non une tolérance de fabrication, une spécification de planéité ou une tolérance d'assemblage approuvée.

La méthode vérifie des points échantillonnés et un résiduel géométrique au maillage. Elle ne mesure pas la planéité d'une pièce physique, l'état de surface, le voile sous charge, la pression de contact ou la conformité à un plan contrôlé.

## 5. Compatibilité de l'enveloppe de rondelle et des goupilles

L'enveloppe utilisée demeure ID 8,10 / OD 12,05 mm. Le diamètre extérieur mesuré de la face support reste nominalement 12,00 mm ; le manque radial par rapport à la rondelle vaut environ **0,02494 mm**. Le support actuel ne couvre donc pas le bord extérieur de cette enveloppe.

Deux diamètres de support sont comparés dans les 2 016 lignes de scénario :

- OD 12,00 mm : géométrie actuelle du carrier ; la rondelle théorique déborde de 0,025 mm radialement ;
- OD 12,10 mm : hypothèse d'épaulement élargi ; elle apporte environ 0,025 mm de marge radiale nominale.

Les sept motifs de goupilles du rapport anti-rotation précédent sont réévalués sur les 144 sites, en tenant compte du résiduel de plan à 0,010 mm et des seuils d'aires projetées de 98 % :

| Motif | Résultat sur épaulement théorique OD 12,00 | Résultat sur épaulement théorique OD 12,10 |
|---|---|---|
| SINGLE_DOWEL_0.40_0.50 | Ne passe pas l'écran complet | Passe les seuils géométriques |
| SINGLE_DOWEL_0.50_0.60 | Ne passe pas l'écran complet | Passe les seuils géométriques |
| DUAL_DOWEL_0.35_0.45 | Ne passe pas l'écran complet | Passe de très peu la couverture de bague |
| DUAL_DOWEL_0.40_0.50 | Ne passe pas l'écran complet | Échoue au seuil de couverture de face de bague |
| TRIPLE_DOWEL_0.20_0.30 | Ne passe pas l'écran complet | Passe les seuils géométriques |
| TRIPLE_DOWEL_0.25_0.35 | Ne passe pas l'écran complet | Passe de peu les seuils géométriques |
| TRIPLE_DOWEL_0.30_0.40 | Ne passe pas l'écran complet | Échoue au seuil de couverture de face de bague |

Cinq motifs respectent les seuils idéalisés sur les 144 sites uniquement avec l'hypothèse d'épaulement OD 12,10 mm. Cela ne signifie pas que ces motifs sont mécaniquement admissibles ou sélectionnés.

Les couvertures sont calculées par recouvrement d'anneaux concentriques, en déduisant de façon conservative l'aire totale des trous de rondelle. Elles ne simulent pas les contacts solides avec jeux, les pressions locales, les tolérances de position, ni les efforts appliqués aux goupilles.

## 6. Décision

L'audit confirme que les faces de support sont présentes dans les carriers numériques et que les anneaux de référence restent proches des enveloppes de cartouche. Il révèle aussi une dépendance mesurable à la tolérance de plan : le seuil de 0,010 mm est nécessaire pour atteindre le seuil échantillonné de 98 % sur les 144 sites. L'OD actuel de support demeure insuffisant de 0,02494 mm radialement pour l'enveloppe OD 12,05 mm de rondelle.

L'épaulement OD 12,10 mm est uniquement une hypothèse dimensionnelle. Il n'a pas été ajouté au maillage. Aucun trou de rondelle, aucune goupille, aucune rondelle et aucun épaulement élargi n'ont été construits dans la scène auditée.

Les éléments suivants restent nécessaires avant toute sélection :

1. construire une scène candidate indépendante avec l'épaulement élargi et un ou plusieurs motifs de goupilles ;
2. vérifier par booléens les solides, les perçages, les ligaments de matière, les arêtes et la topologie des 16 carriers ;
3. obtenir le plan réel de rondelle et ses tolérances, sa matière, sa dureté, sa planéité et son état de surface ;
4. définir les tolérances de position, la hauteur et le diamètre des goupilles, le jeu de trous, le montage et la maintenance ;
5. calculer cisaillement et flexion des goupilles, matage des trous, fatigue et transfert de couple avec efforts mesurés ;
6. vérifier la retenue axiale de la bague dans le galet dans les deux directions ;
7. démontrer l'ancrage du carrier au châssis et le chemin d'effort réel, puis valider par essais physiques instrumentés.

**ROB-02 et MOB-01 restent `BLOCKED`.** Aucun carrier, support, épaulement, motif de goupilles, roulement, matériau ou rondelle n'est sélectionné. Aucune FEA, capacité de poussée, durée de vie, fabrication ou opération chargée n'est autorisée par cet audit.

## 7. Reproduction et artefacts

Depuis la racine du dépôt :

    blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_washer_support_face_continuity_v1.py
    python3 -m pytest -q tests/test_mecanum_washer_support_face_continuity_v1.py

- Script : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_washer_support_face_continuity_v1.py`
- JSON (avec les 144 fiches individuelles) : `simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.json`
- CSV (2 016 scénarios, avec métriques de face par site) : `simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.csv`
- Tests : `tests/test_mecanum_washer_support_face_continuity_v1.py`
- Carrier source : `docs/mechanical/compact-v2-mecanum-through-pin-carrier-screen-v1.md`
- Écran d'enveloppe de face précédent : `docs/mechanical/compact-v2-mecanum-thrust-washer-support-face-envelope-v1.md`
- Écran conceptuel anti-rotation : `docs/mechanical/compact-v2-mecanum-thrust-washer-dowel-anti-rotation-v1.md`

