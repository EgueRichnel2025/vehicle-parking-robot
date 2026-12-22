<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Comparaison des paliers flottants d'arbre transversal : NU204 vs 6204

**Statut : étude préliminaire de candidat. Le SKF 6204 n'est pas sélectionné et aucun changement CAO n'est autorisé sur cette seule base.**

## 1. Question étudiée

Les deux roulements NU204 ECP d'extrémité de l'arbre transversal V3 ne satisfont pas l'estimation SKF de charge radiale minimale dans les cas MuJoCo 420 et 720 kg. Cette étude compare un roulement à rouleaux cylindriques NU204 avec un roulement rigide à billes 6204, en conservant la paire centrale 7204 DB/O comme ensemble de localisation axiale.

Le 6204 est traité comme palier radial flottant : une de ses bagues doit pouvoir coulisser axialement dans son logement ou sur son arbre, selon le montage final. Les réactions utilisées sont celles du criblage poutre V3, aux stations X = −420 et −20 mm.

## 2. Données catalogue reprises

| Paramètre | SKF NU204 ECP | SKF 6204 |
|---|---:|---:|
| Alésage d | 20 mm | 20 mm |
| Diamètre extérieur D | 47 mm | 47 mm |
| Largeur B | 14 mm | 14 mm |
| Capacité dynamique C | 28,5 kN | 13,5 kN |
| Capacité statique C0 | 22 kN | 6,55 kN |
| Facteur de charge minimale kr | 0,15 | 0,025 |
| Vitesse de référence | 17 000 tr/min | 32 000 tr/min |
| Vitesse limite catalogue | — | 20 000 tr/min |

Les dimensions d'encombrement sont identiques, mais les capacités catalogue du 6204 sont nettement plus faibles. Ces valeurs ne constituent pas une vérification de durée de vie.

## 3. Méthode de charge minimale 6204

Pour le roulement rigide à billes, l'estimation SKF utilisée est :

`Frm = kr × (ν × n / 1000)^(2/3) × (dm / 100)^2`

avec :
- `kr = 0,025` pour le 6204 considéré ;
- `n = 1 504,893 tr/min`, vitesse maximale issue du modèle ;
- `dm = (d + D)/2 = 33,5 mm` ;
- `ν` : viscosité cinématique de l'huile de base à la température réelle de fonctionnement, en cSt.

La viscosité nominale ISO VG à 40 °C ne suffit donc pas à conclure : il faut connaître la viscosité effective à la température de service. La formule NU204 est différente et dépend ici du facteur `kr`, de la vitesse et du diamètre moyen.

## 4. Réactions et viscosité maximale compatible avec le critère

| Cas | Réaction gauche | Réaction droite | Minimum NU204 | Viscosité de base maximale 6204* |
|---|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 67,85 N | 66,49 N | 106,96 N | 76,7 cSt |
| MuJoCo 720 kg, SF=2 | 98,66 N | 96,67 N | 106,96 N | 134,4 cSt |
| Analytique bras défavorable | 120,23 N | 117,81 N | 106,96 N | 180,8 cSt |
| MuJoCo 720 kg, damping 0,02 | 192,84 N | 188,95 N | 106,96 N | 367,3 cSt |

*La limite de viscosité est la plus faible des deux bagues : au-delà, au moins une extrémité ne satisfait plus l'estimation de charge minimale 6204.*

Le NU204 échoue au critère dans les deux cas MuJoCo nominaux. Le 6204 donne une charge minimale estimée plus faible. À 68 cSt, il passe de peu dans le cas 420 kg (environ 1,08 fois le minimum sur la bague la moins chargée) et avec davantage de marge dans le cas 720 kg. À 100 cSt, le cas 420 kg échoue ; à 150 cSt, le cas 720 kg échoue également.

## 5. Point critique : la bague coulissante

Le problème principal n'est pas seulement la capacité C/C0 ou la formule de charge minimale. Un palier flottant à billes nécessite un coulissement axial maîtrisé d'une bague pour absorber la dilatation et les tolérances axiales. Un ajustement trop libre peut permettre le fluage de la bague, générer du fretting, user le logement, augmenter les vibrations et détériorer la précision radiale.

Il faudra donc définir avant toute intégration :
- quelle bague coulisse et sur quelle pièce ;
- l'ajustement de la bague fixe et celui de la bague mobile ;
- le maintien axial et la course de dilatation requise ;
- une stratégie anti-fluage compatible avec le coulissement ;
- les matériaux, températures, tolérances, rigidité du carter et lubrification.

Aucun ajustement ni dispositif anti-fluage n'est dimensionné dans cette étude.

## 6. Conclusion provisoire

1. Le 6204 est un candidat à examiner, car son estimation de charge minimale est sensiblement inférieure à celle du NU204 à la vitesse calculée.
2. Il n'est pas encore sélectionnable : ses capacités C et C0 sont plus faibles et sa durée de vie n'a pas été calculée.
3. La température et la viscosité réelle de l'huile de base doivent être connues pour appliquer correctement la formule.
4. Le montage flottant, le coulissement axial et le risque de fluage/fretting sont des points de conception bloquants.
5. La CAO V3 et les poches de roulements restent inchangées jusqu'à la validation du montage.

## 7. Limites

- Réactions issues d'un modèle poutre idéal, non mesurées.
- Charge axiale supposée nulle sur le palier flottant ; la paire centrale 7204 reste l'ensemble de localisation.
- Aucun calcul ISO 281 de durée de vie, fiabilité, contamination ou lubrification.
- Aucune étude d'ajustements, dilatation thermique, anti-fluage ou rigidité du logement.
- Aucune fabrication ni validation physique.
- Les résultats sont un criblage préliminaire, pas une approbation fabricant ni une recommandation de montage final.

## 8. Fichiers de résultats

- `simulation/results/tr24x5_crossshaft_floating_bearings_v1/tr24x5_crossshaft_floating_bearings_v1.json`
- `simulation/results/tr24x5_crossshaft_floating_bearings_v1/bearing_candidate_comparison_v1.csv`
- `simulation/results/tr24x5_crossshaft_floating_bearings_v1/6204_minimum_load_viscosity_sweep_v1.csv`


## Correctif géométrique — scène Blender V3

L'audit a d'abord examiné le champ JSON de dimensions de la barre centrale, qui indique Ø18 mm. Une extraction directe de la scène Blender révèle que des portées distinctes Ø20 × 14 mm sont également présentes aux quatre stations de roulement. Les deux portées extérieures correspondent donc nominalement à l'enveloppe 20 × 47 × 14 mm du 6204. Il n'existe pas de manque diamétral de 2 mm au niveau des portées représentées.

Cette découverte ne constitue pas une validation de montage : les objets Ø20 sont des maillages séparés superposés à la barre Ø18. La scène ne définit pas leur continuité matérielle ni leur procédé de liaison. Les tolérances des portées et le montage serré de la bague intérieure ne sont pas spécifiés. Les épaulements Ø28 et entretoises OD25 présentent par ailleurs des jeux axiaux positifs à expliquer, et le carter est toujours une enveloppe de packaging sans alésage glissant détaillé.

Le rapport corrigé est `docs/mechanical/tr24x5-floating-bearing-mount-audit-v1.md`. L'étude 6204 reste donc ouverte sur les ajustements, la retenue axiale et le coulissement de la bague extérieure.


## Mise à jour — ajustements de siège et charge inversée

Le criblage complémentaire `simulation/experiments/mechanical-design/screen_tr24x5_6204_seat_fit_v1.py` applique les limites SKF du 6204 et les écarts ISO 286 :
- portée d'arbre Ø20 j6 : 19,996 à 20,009 mm, ce qui donne un ajustement de transition allant jusqu'à 17 µm d'interférence ou 4 µm de jeu face à l'alésage 6204 ;
- option k5 : 2 à 19 µm d'interférence, mais la réduction du jeu radial interne doit alors être contrôlée et une classe de jeu supérieure au normal peut être nécessaire ;
- logement Ø47 H7 : 0 à 34 µm de jeu diamétral ;
- logement Ø47 H8 : 0 à 48 µm de jeu diamétral.

Les réactions d'extrémité restent sous 0,05 C du 6204 (seuil 675 N), de sorte que j6 est l'option standard de départ pour la charge tournante légère sur la bague intérieure. Aucun ajustement final n'est libéré.

La réversibilité levage/abaissement peut entraîner une charge alternée ou de direction indéterminée sur la bague extérieure. Le montage 6204 à bague extérieure coulissante demande donc une stratégie anti-fluage validée ou une cartouche flottante antirotation. Voir `docs/mechanical/tr24x5-radial-floating-bearing-alternatives-v1.md`.


## Candidat N204 ECP — premier audit de montage

L'étude `docs/mechanical/tr24x5-n204-floating-mount-compatibility-v1.md` confirme que le N204 ECP est le candidat le plus prometteur à détailler : même enveloppe nominale 20 × 47 × 14 mm, déplacement axial interne, minimum estimé 85,57 N au régime V3. Il reste insuffisamment chargé à 420 kg mais passe 720 kg avec une marge modeste.

Les portées Ø20 et entretoises OD25 sont présentes nominalement dans la scène V3. En revanche, le carter ne comporte pas d'épaulements usinés conformes à l'intervalle SKF Dₐ = 43–43,5 mm, et les jeux actuels de retenue doivent être redessinés. Le point fort de l'architecture est que les deux bagues peuvent être maintenues dans leurs sièges pendant que le déplacement axial se produit dans le roulement lui-même. Fit j6/M7 restent des pistes de tableau SKF, pas des tolérances de fabrication libérées.
