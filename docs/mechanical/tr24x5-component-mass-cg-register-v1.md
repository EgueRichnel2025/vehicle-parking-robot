# TR24×5 — registre des masses et centres de gravité V1

## Objet et portée

Ce registre relie les masses déjà inventoriées à des coordonnées physiques uniquement lorsque la géométrie et le repère sont traçables. Il sépare explicitement les centres de gravité calculés des centres d'enveloppes de packaging CAO. Il ne ferme pas la masse ni le CG de l'ensemble du banc.

## Repère

Le repère `PORTAL_GLOBAL_XYZ_MM` reprend celui du modèle spatial du portique : X transversal, Y profondeur, Z vertical. L'origine est au centre du portique en plan; le plan de contact au sol est à z=5 mm dans le modèle structural.

## Résultat du portique tubulaire

Les quatre familles de membres ont les centres de gravité géométriques suivants dans le cadre V2 :

| Groupe | CG X (mm) | CG Y (mm) | CG Z (mm) | Masse candidate min–max (kg) |
|---|---:|---:|---:|---:|
| Deux longerons de base (`base_x`) | 0 | 0 | 35 | 11,56–23,55 |
| Deux traverses de base (`base_y`) | 0 | 0 | 35 | 7,51–15,31 |
| Deux montants (`column`) | 0 | 0 | 600 | 15,19–38,25 |
| Traverse supérieure (`crosshead`) | 0 | 0 | 1 100 | 8,29–13,34 |

Sur les 27 combinaisons de profilés évaluées (162 états incluant les conditions aux limites et les excentricités de charge), le CG des seuls tubes varie de X≈0 mm, Y=0 mm et Z=314,312 à 541,981 mm. Les masses correspondantes vont de 42,548 à 90,455 kg. Les extrêmes sont dus aux répartitions de masse différentes entre base, montants et traverse supérieure; ils ne représentent pas une tolérance de fabrication ni une masse de portique sélectionnée.

Cas de variante qui encadrent le CG vertical :

- CG Z minimal : traverse `RHS_80x60x4`, montants `SHS_60x60x4`, base `SHS_80x80x5`.
- CG Z maximal : traverse `RHS_100x80x5`, montants `SHS_100x100x6`, base `SHS_50x50x4`.

Aucune de ces sections n'est déclarée sélectionnée par ce registre. Les longerons longitudinaux sont maintenant centrés à Y=±300 mm et les traverses transversales couvrent Y=±325 mm.

## Centroïdes candidats des arbres intégrés

La transformation V2 du module place deux centroïdes géométriques candidats dans le repère du portique :

| Sous-ensemble | CG candidat X, Y, Z (mm) | Base |
|---|---:|---|
| Paire d'enveloppes de vis TR24×5 | (−72,435 ; 0 ; 140) | Enveloppe cylindrique pleine, transformée par Rz(+90°) et translation (−100, +220, +128) mm |
| Barre principale d'arbre transversal V3 | (163 ; 0 ; 140) | Barre pleine Ø18 × 516,5 mm, masse théorique 1,032 kg |
| Enveloppe d'arbre d'entrée | (238 ; 0 ; 140) | Centre d'une enveloppe de criblage Ø20 × 150 mm; pas le CG de la pièce réelle étagée |

Ces coordonnées servent au packaging V2 seulement. Elles n'incluent pas les engrenages, paliers, carters, moyeux, accouplements ou retenues et ne constituent pas le CG global du banc.

## Éléments sans CG physique établi

Le groupe mobile de 17,1 kg appartient au mécanisme de levage simulé, pas au chariot horizontal de réglage du banc. Son CG local est calculé dans l'audit complémentaire. Le chariot de réglage du portique reste de masse et de CG physiques inconnus.

Les CG locaux des vis et de la barre transversale sont transformés dans le layout V2 par rotation de 90° en plan. Les 280 mm des appuis métrologiques sont suivant X et les 440 mm entre vis suivant Y; ces deux espacements sont perpendiculaires. Le CG global du banc reste inconnu en raison des masses et interfaces incomplètes. Voir l'audit complémentaire.

Les moteurs et réducteurs sont encore des candidats. Les boîtes de la CAO sont des enveloppes bilatérales de packaging, pas l'implantation validée d'une architecture entraînement unique. Les paliers, capteurs et carters ne disposent pas encore d'une masse et d'une position physique consolidées. Les engrenages, accouplements, écrous, actionneur, platines, soudures, protections, câbles, ancrages et outillages restent incomplets ou absents de la nomenclature de masse.

Les 14 marqueurs CAO sont exportés à part avec le statut `PACKAGING_ENVELOPE_CENTER_NOT_COMPONENT_CG`; ils ne sont pas utilisés pour calculer le CG de pièces physiques.

## Audit complémentaire des sous-ensembles et repères

`tr24x5-local-cg-coordinate-audit-v1.md` établit le CG local du mécanisme de levage testé à 17,1 kg et les CG géométriques des arbres dans le repère candidat du portique. Il confirme que 280 mm et 440 mm sont perpendiculaires et coexistent après la transformation V2. Le chariot de réglage horizontal du banc demeure de masse et de CG inconnus.

## Décision d'ingénierie

Les CG des groupes de tubes peuvent être réutilisés pour le poids propre du portique V2 dans les limites du modèle de profilés idéalisés. Les CG transformés de la paire de vis et de la barre transversale sont des données de packaging candidat, pas un CG global validé. Ne pas annoncer une masse ou un CG global du banc, ne pas transférer ces valeurs au dimensionnement des ancrages, et ne pas considérer ce registre comme une libération de fabrication ou d'essai.

## Reproductibilité

Générateur : `simulation/experiments/mechanical-design/build_tr24x5_component_mass_cg_register_v1.py`.

Résultats JSON/CSV/MD : `simulation/results/tr24x5_component_mass_cg_register_v1/`.

Vérification V2 la plus récente : 67 tests ciblés passés couvrant la CAO V2, l'intégration du module, les centres de gravité, l'inventaire massique, le poids propre, le modèle structural et les réactions aux quatre pieds.
