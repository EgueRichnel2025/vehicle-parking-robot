# TR24×5 — registre des masses et centres de gravité V1

## Objet et portée

Ce registre relie les masses déjà inventoriées à des coordonnées physiques uniquement lorsque la géométrie et le repère sont traçables. Il sépare explicitement les centres de gravité calculés des centres d'enveloppes de packaging CAO. Il ne ferme pas la masse ni le CG de l'ensemble du banc.

## Repère

Le repère `PORTAL_GLOBAL_XYZ_MM` reprend celui du modèle spatial du portique : X transversal, Y profondeur, Z vertical. L'origine est au centre du portique en plan; le plan de contact au sol est à z=5 mm dans le modèle structural.

## Résultat du portique tubulaire

Les quatre familles de membres ont les centres de gravité géométriques suivants :

| Groupe | CG X (mm) | CG Y (mm) | CG Z (mm) | Masse candidate min–max (kg) |
|---|---:|---:|---:|---:|
| Deux longerons de base (`base_x`) | 0 | 0 | 35 | 11,56–23,55 |
| Deux traverses de base (`base_y`) | 0 | 0 | 35 | 6,82–13,89 |
| Deux montants (`column`) | 0 | 0 | 600 | 15,19–38,25 |
| Traverse supérieure (`crosshead`) | 0 | 0 | 1 100 | 8,29–13,34 |

Sur les 27 combinaisons de profilés évaluées (162 états incluant les conditions aux limites et les excentricités de charge), le CG des seuls tubes varie de X≈0 mm, Y=0 mm et Z=320,790 à 547,005 mm. Les masses correspondantes vont de 41,855 à 89,042 kg. Les extrêmes sont dus aux répartitions de masse différentes entre base, montants et traverse supérieure; ils ne représentent pas une tolérance de fabrication ni une masse de portique sélectionnée.

Cas de variante qui encadrent le CG vertical :

- CG Z minimal : traverse `RHS_80x60x4`, montants `SHS_60x60x4`, base `SHS_80x80x5`.
- CG Z maximal : traverse `RHS_100x80x5`, montants `SHS_100x100x6`, base `SHS_50x50x4`.

Aucune de ces sections n'est déclarée sélectionnée par ce registre.

## Éléments sans CG physique établi

Le chariot complet de 17,1 kg reste une hypothèse de masse (chariot 15 kg, six rouleaux 1,2 kg, deux suiveurs 0,9 kg). Son CG réel n'est pas défini. Le centre CAO `(0, 0, 965) mm` est seulement celui de l'enveloppe du chariot en position neutre.

Les masses et CG locaux des vis sont maintenant calculés dans le repère `SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM`. Toutefois, les axes du module détaillé sont espacés de 440 mm, contre 280 mm dans le portique CAO; cette différence de distance interdit un raccordement par transformation rigide. Les axes Y du module et Z du portique diffèrent aussi en orientation. Aucun CG global du banc n'est donc attribué. Voir l'audit complémentaire.

Les moteurs et réducteurs sont encore des candidats. Les boîtes de la CAO sont des enveloppes bilatérales de packaging, pas l'implantation validée d'une architecture entraînement unique. Les paliers, capteurs et carters ne disposent pas encore d'une masse et d'une position physique consolidées. Les engrenages, accouplements, écrous, actionneur, platines, soudures, protections, câbles, ancrages et outillages restent incomplets ou absents de la nomenclature de masse.

Les 14 marqueurs CAO sont exportés à part avec le statut `PACKAGING_ENVELOPE_CENTER_NOT_COMPONENT_CG`; ils ne sont pas utilisés pour calculer le CG de pièces physiques.

## Audit complémentaire des sous-ensembles et repères

`tr24x5-local-cg-coordinate-audit-v1.md` établit le CG local du mécanisme de levage testé à 17,1 kg, le CG local de la paire de vis et documente l'incompatibilité géométrique d'entraxe. Le chariot de réglage horizontal du banc demeure de masse et de CG inconnus.

## Décision d'ingénierie

Les CG des groupes de tubes peuvent être réutilisés pour le poids propre du portique dans les limites du modèle de profilés idéalisés. Ne pas annoncer une masse ou un CG global du banc, ne pas transférer ces valeurs au dimensionnement des ancrages, et ne pas considérer ce registre comme une libération de fabrication ou d'essai.

## Reproductibilité

Générateur : `simulation/experiments/mechanical-design/build_tr24x5_component_mass_cg_register_v1.py`.

Résultats JSON/CSV/MD : `simulation/results/tr24x5_component_mass_cg_register_v1/`.

Vérification ciblée au moment de création : 23 tests passés sur le registre CG, l'inventaire de masse, le modèle de poids propre et l'enveloppe de réactions des quatre pieds.
