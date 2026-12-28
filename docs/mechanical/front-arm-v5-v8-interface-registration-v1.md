# Relevé de l'interface racine V5 et enregistrement du repère V8 — V1

## Objet et statut

Cette note relève la géométrie nominale de la scène Blender V5 et définit une transformation de repères entre le RHS hypothétique V8 et l'enveloppe de la base U V5. Il s'agit d'un enregistrement de coordonnées CAO, pas d'une correspondance de pièces, d'une mesure physique, d'un ajustement accepté ou d'une conception d'adaptateur.

Le générateur reproductible est `simulation/experiments/mechanical-design/survey_front_arm_v5_v8_interface_registration_v1.py`. Le rapport numérique complet est `cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json`.

## Géométrie V5 extraite de la scène

| Élément | Géométrie nominale relevée |
|---|---:|
| Support `Front_Compact_v2_deployed_35` | bossage circulaire facetté Ø34 × 12 mm |
| Centre du bossage | X −1152,000 ; Y −120,000 ; Z 62,000 mm |
| Enveloppe du bossage | X −1169 à −1135 ; Y −137 à −103 ; Z 56 à 68 mm |
| Origine du contrôle racine V5 rangé | X −1152,170 ; Y −120,000 ; Z 62,000 mm |
| Base télescopique | profilé U ouvert, enveloppe 54 × 16 mm, L=186 mm |
| Épaisseur du fond et des joues | 2 mm nominal dans le builder |
| Profil local au contrôle racine | fond X=−186..0, Y=−27..27, Z=0..2 mm ; joues Y=−27..−25 et 25..27, Z=2..16 mm |
| Course de levage | 36 mm ; rangé frame 1, levé frame 16, pivoté frame 34 |

Le centre de l'enveloppe géométrique du profilé U se trouve 8 mm au-dessus du datum racine. Ce n'est pas le centroïde surfacique du U. Le centroïde de la section mince idéale est à environ 3,7317 mm au-dessus du fond.

Le centre du bossage et l'origine racine diffèrent de seulement environ −0,170 mm en X. Cette proximité n'établit pas la fixation.

## Défaut d'interface présent dans la CAO V5

À la pose rangée (frame 1), le fond plein de 2 mm du U traverse le bossage circulaire. Un booléen Blender EXACT indépendant entre les deux maillages donne **890,542257 mm³** d'intersection. L'enveloppe de la zone commune est environ 16,830 × 34,000 × 2,000 mm.

Le builder V5 crée le fond comme une boîte pleine ; aucun alésage, évidement, boulon, palier ou portée d'appui correspondante n'est défini dans ce fond. Le bossage est un volume CAO facetté, mais sa fonction de roulement, son axe fonctionnel, son matériau et sa fixation ne sont pas spécifiés. Cette pénétration est donc un défaut/interface non résolue du modèle, pas une preuve d'assemblage correct. Elle doit être traitée avant de concevoir un nouvel adaptateur.

## Transformation de repères V8 → V5

Convention choisie pour le seul enregistrement géométrique :

- l'origine locale V8, centre de l'enveloppe RHS 76 × 88, est alignée sur le centre de l'enveloppe 54 × 16 du U V5, soit le datum racine +8 mm en Z ;
- l'axe X local V8 est inversé sur l'axe longitudinal négatif du bras V5, pour que la zone V8 X positive se dirige du pivot vers le bras ;
- Y est également inversé ; Z est conservé.

Matrice homogène rangée (frame 1), coordonnées en mm :

```text
[-1  0  0  -1152.170]
[ 0 -1  0   -120.000]
[ 0  0  1     70.000]
[ 0  0  0      1.000]
```

Matrice levée (frame 16) : même orientation, translation Z=106,000 mm. Après pivotement à frame 34, l'axe V8 +X pointe vers le monde −Y :

```text
[ 0  1  0  -1152.170]
[-1  0  0   -120.000]
[ 0  0  1    106.000]
[ 0  0  0      1.000]
```

La position transformée des centres des deux marqueurs M5 des oreilles V8, en pose rangée, est environ `(-1170,170 ; -74,750 ; 95,000) mm` et `(-1170,170 ; -165,250 ; 95,000) mm`. Ces points sont des positions de référence calculées depuis le concept V8, pas des trous ou surfaces V5 existants.

## Pourquoi le montage V8 ne se transfère pas directement

| Paramètre | V8 hypothétique | V5 nominal | Écart / constat |
|---|---:|---:|---|
| Largeur d'enveloppe | 76 mm | 54 mm | −22 mm côté V5 |
| Hauteur d'enveloppe | 88 mm | 16 mm | −72 mm côté V5 |
| Section | RHS fermé | U ouvert | topologie différente |
| Face intérieure d'oreille / flanc V8 | Y=±38 mm | joues U à Y=±25..27 mm | décalage nominal de 11 mm jusqu'à la face extérieure du U |
| Centre de fixation oreille V8 | Z=25 mm relatif au RHS | axe bossage Z=62 mm monde | après enregistrement, centre de trou à Z=95 mm, soit +33 mm au-dessus de l'axe du bossage |

L'enregistrement de repères ne crée donc aucune correspondance de matière. Les oreilles V8 ne peuvent pas être soudées au profilé U V5 comme si celui-ci était le RHS de l'étude. Les indicateurs de soudure et de transfert de charge V8 ne sont pas transférables.

## Décision et prochaine porte

1. **Ne pas concevoir l'adaptateur à partir du RHS V8.**
2. Définir d'abord la fonction du bossage Ø34 : axe, palier/roulement, retenue axiale, boulonnage, portée et réactions attendues.
3. Résoudre le chevauchement de 890,54 mm³ entre bossage et fond du U dans une CAO distincte et contrôlée ; ne pas masquer cette pénétration avec un simple décalage arbitraire.
4. Après clarification de l'interface fonctionnelle, créer un adaptateur V5 dédié à partir du profil U réel, puis vérifier montage, rotation, levage, enveloppe et accès de maintenance.

Aucune architecture d'adaptateur n'est sélectionnée. Aucun calcul de résistance, fatigue, roulement, boulon, soudure, FEA, fabrication, mouvement chargé ou levage de véhicule n'est autorisé par ce relevé.

## Limites

Toutes les dimensions sont extraites de maillages et paramètres de la CAO nominale. Elles ne remplacent ni un relevé physique, ni un plan coté, ni des tolérances. Le booléen prouve l'intersection des deux solides dans cette scène et à cette pose seulement ; il ne permet pas de déduire l'intention de conception. Les matrices sont des transformations de repères, pas des matrices d'assemblage mécaniques.

## Mise à jour de disposition — 27 décembre 2026

Le rapport de disposition `docs/mechanical/compact-v2-v5-v8-interface-disposition-v1.md` réconcilie les études apparues depuis ce relevé : le relief selle/cordons passe un écran d'intersection statique dans une variante V8 séparée, mais les chemins d'installation testés et l'accès latéral restent bloqués. La différence de section V5/V8 demeure non résolue et aucune correspondance physique n'est établie. Ne pas poursuivre un adaptateur V8→V5 sur cette seule transformation de repères.
