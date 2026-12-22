<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Comparaison des roulements flottants sous charges signées V2

**Statut : comparaison du critère de charge radiale minimale sur les réactions corrigées V3. Aucun roulement n'est sélectionné ; les résultats ne remplacent pas les calculs ISO 281, de sécurité statique, de lubrification et de montage.**

## 1. Objet

Cette étude reprend les réactions des deux supports extérieurs issues du balayage signé V2, après correction des forces coniques au diamètre moyen et avec les largeurs de face réelles de la V3. Elle compare quatre candidats : SKF NU202 ECP, N204 ECP, NU204 ECP et 6204.

Pour chaque cas de charge et partage 50/50, 60/40 ou 70/30, la réaction radiale minimale observée sur l'un ou l'autre support extérieur, parmi toutes les configurations de signes balayées, est comparée à la charge minimale catalogue estimée.

## 2. Données catalogue employées

| Référence | d × D × B | C dynamique | C0 statique | kr | Vitesse de référence | Flottement |
|---|---:|---:|---:|---:|---:|---|
| SKF NU202 ECP | 15×35×11 mm | 12,5 kN | 10,2 kN | 0,15 | 22 000 tr/min | interne |
| SKF N204 ECP | 20×47×14 mm | 28,5 kN | 22 kN | 0,12 | 17 000 tr/min | interne |
| SKF NU204 ECP | 20×47×14 mm | 28,5 kN | 22 kN | 0,15 | 17 000 tr/min | interne |
| SKF 6204 | 20×47×14 mm | 13,5 kN | 6,55 kN | 0,025 | 32 000 tr/min de référence | externe, par coulissement d'une bague dans ce montage |

Les capacités et facteurs proviennent des références catalogue utilisées dans les études antérieures du dépôt. La variante exacte à commander, son jeu interne, les tolérances et les dessins cotés doivent être confirmés auprès du fabricant avant achat.

À 1 504,893 tr/min, les formules SKF reprises dans les scripts donnent :

| Référence | Charge minimale estimée |
|---|---:|
| NU202 ECP | 58,82 N |
| N204 ECP | 85,57 N |
| NU204 ECP | 106,96 N |

Pour le 6204, le minimum dépend de la viscosité cinématique de l'huile de base à la température réelle de fonctionnement. Quelques valeurs au régime V3 :

| Viscosité d'huile de base à chaud | Minimum estimé 6204 |
|---:|---:|
| 46 cSt | 47,30 N |
| 68 cSt | 61,38 N |
| 100 cSt | 79,38 N |
| 125 cSt | 92,11 N |
| 150 cSt | 104,01 N |

La viscosité nominale ISO VG à 40 °C n'est pas une valeur à injecter automatiquement dans cette formule : la viscosité de l'huile de base à la température du roulement doit être déterminée.

## 3. Résultats — cas 420 kg, SF=2

Réaction minimale d'un des deux roulements extérieurs sur toutes les orientations testées :

| Partage gauche/droite | Réaction minimale | NU202 58,82 N | N204 85,57 N | NU204 106,96 N | 6204 : viscosité maximale estimée |
|---:|---:|---|---|---|---:|
| 50/50 | 72,79 N | Passe, ratio 1,238 | Échec, 0,851 | Échec, 0,681 | 87,8 cSt |
| 60/40 | 58,09 N | Échec, 0,988 | Échec, 0,679 | Échec, 0,543 | 62,6 cSt |
| 70/30 | 43,40 N | Échec, 0,738 | Échec, 0,507 | Échec, 0,406 | 40,4 cSt |

Le NU202 ne satisfait donc le critère minimal pour 420 kg que dans le cas de partage égal et selon les orientations modélisées. Dès 60/40, sa marge disparaît. Le 6204 peut passer à 50/50 avec une huile de base dont la viscosité chaude ne dépasse pas environ 87,8 cSt ; à 60/40, la limite descend à 62,6 cSt ; à 70/30, elle tombe sous 46 cSt.

## 4. Résultats — cas 720 kg, SF=2

| Partage gauche/droite | Réaction minimale | NU202 58,82 N | N204 85,57 N | NU204 106,96 N | 6204 : viscosité maximale estimée |
|---:|---:|---|---|---|---:|
| 50/50 | 105,84 N | Passe, 1,800 | Passe, 1,237 | Échec marginal, 0,990 | 154,0 cSt |
| 60/40 | 84,45 N | Passe, 1,436 | Échec marginal, 0,987 | Échec, 0,790 | 109,7 cSt |
| 70/30 | 63,06 N | Passe faible, 1,072 | Échec, 0,737 | Échec, 0,590 | 70,8 cSt |

Le NU202 est le seul candidat à rouleaux qui passe les trois répartitions dans ce balayage, mais le partage 70/30 ne laisse qu'environ 7,2 % de marge. Le N204 échoue de peu même en 60/40. Le NU204 est légèrement sous son minimum dès 50/50 et plus nettement sous-chargé si le partage est déséquilibré.

Pour le 6204, le cas 720 kg/70-30 passe à 68 cSt de viscosité de base, mais échoue à 100 cSt. Cette marge est étroite et ne résout pas le problème mécanique du siège coulissant.

## 5. Cas analytique défavorable

| Partage | Réaction minimale | NU202 ratio | N204 ratio | NU204 ratio | Limite viscosité 6204 |
|---:|---:|---:|---:|---:|---:|
| 50/50 | 128,99 N | 2,193 | 1,507 | 1,206 | 207,1 cSt |
| 60/40 | 102,91 N | 1,750 | 1,203 | 0,962 | 147,6 cSt |
| 70/30 | 76,84 N | 1,306 | 0,898 | 0,718 | 95,2 cSt |

## 6. Lecture des quatre architectures

### NU202 ECP

Il a le seuil minimal le plus bas des trois roulements à rouleaux étudiés, et son déplacement axial est interne. Il ne nécessite donc pas une bague extérieure volontairement coulissante dans le carter. En contrepartie, il impose deux portées d'arbre Ø15 × 11 mm, des logements Ø35 mm, des épaulements spécifiques et une refonte des entretoises. Le raccordement Ø22/Ø15 du concept monobloc est déjà identifié comme point critique. La marge de charge devient insuffisante à 420 kg dès un partage 60/40.

### N204 ECP

Il conserve l'enveloppe 20×47×14 mm et le flottement axial interne. Sa formule de minimum de charge est plus favorable que celle du NU204, mais il ne passe pas le cas 420 kg, échoue de très peu en 720 kg à 60/40, et échoue à 70/30. Son orientation de brides et les appuis de logement requis diffèrent de la géométrie NU204 existante.

### NU204 ECP

Il conserve l'enveloppe et la logique de montage actuelles, avec une capacité catalogue supérieure à celle du 6204. Son seuil de charge minimale est cependant le plus élevé des deux cylindriques 20×47×14 comparés : il échoue dans les scénarios MuJoCo 420 et 720 kg sur les réactions V2 retenues.

### 6204

Il présente le minimum de charge le plus bas si la viscosité de l'huile de base en service est modérée. Sa capacité dynamique (13,5 kN) et statique (6,55 kN) est toutefois inférieure à celles des NU204/N204. Surtout, il ne possède pas de flottement axial interne : une bague doit coulisser dans son logement ou une cartouche doit se déplacer. Le risque de fluage, fretting, usure, coincement et perte de rigidité doit être traité. Un ajustement libre H7/H8 ne constitue pas à lui seul une solution validée.

## 7. Conclusion provisoire

Le balayage corrigé ne permet pas encore de sélectionner un roulement. Il montre toutefois que la charge minimale seule ne donne pas de réponse robuste :

- le NU202 est le candidat axialement le plus simple à faire flotter, mais son critère minimal échoue à 420 kg dès 60/40 et sa marge reste faible à 720 kg/70-30 ;
- le N204 et le NU204 ne passent pas les configurations 420 kg et présentent des déficits à 720 kg lorsque le partage se déséquilibre ;
- le 6204 peut satisfaire les minima à certaines viscosités, mais son montage coulissant externe reste un risque de conception non résolu.

La prochaine décision exige de mieux établir la répartition de charge entre les deux cassettes, de fixer le lubrifiant et la température réelle, puis de calculer durée de vie ISO 281, sécurité statique, rigidité, ajustements, course thermique et protections contre le fluage/fretting. Aucun changement CAO ne doit être effectué avant fermeture de ces interfaces.

## 8. Limites

- Les réactions proviennent d'un balayage de signes sur les forces coniques V3 corrigées au diamètre moyen ; les engrenages CAO n'ont pas de dents ni de contact réel.
- Les répartitions 50/50, 60/40 et 70/30 sont des sensibilités paramétriques, pas des mesures du partage des charges.
- Les seuils de charge minimale sont des critères fabricant simplifiés ; ils ne valident ni durée de vie, ni sécurité statique, ni lubrification.
- La viscosité 6204 est la viscosité de base réelle à chaud ; elle n'est pas déduite d'une classe ISO VG seule.
- Les capacités C/C0/Pu sont rapportées à titre de comparaison. Aucune analyse ISO 281 complète, fiabilité, contamination, durée de vie graisse, échauffement ou validation fournisseur n'est effectuée.
- Le montage coulissant 6204 reste sans conception anti-creep/fretting ni validation de course et de raideur.
- Aucun roulement, arbre ou carter n'a été fabriqué ou testé. Aucun véhicule n'a été soulevé.

## 9. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_signed_floating_bearing_candidates_v1.py`
- Résultats JSON : `simulation/results/tr24x5_signed_floating_bearing_candidates_v1/tr24x5_signed_floating_bearing_candidates_v1.json`
- Synthèse des cas : `simulation/results/tr24x5_signed_floating_bearing_candidates_v1/signed_bearing_load_case_summary_v1.csv`
- Vérification des roulements à rouleaux : `simulation/results/tr24x5_signed_floating_bearing_candidates_v1/signed_cylindrical_roller_checks_v1.csv`
- Sensibilité de viscosité 6204 : `simulation/results/tr24x5_signed_floating_bearing_candidates_v1/signed_6204_viscosity_checks_v1.csv`
- Tests : `tests/test_tr24x5_signed_floating_bearing_candidates_v1.py`
- Réactions signées source : `simulation/results/tr24x5_nu202_signed_bevel_loads_v2/tr24x5_nu202_signed_bevel_loads_v2.json`

## 10. Références catalogue

- SKF NU202 ECP/C3 : https://www.skf.com/us/productinfo/productid-NU%20202%20ECP%2FC3
- SKF NU204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP
- SKF N204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP
- SKF 6204 : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204

---

## 11. Note de version — modèle de partage supersédé

Cette comparaison est conservée comme trace historique du premier écran signé. Ses répartitions 50/50, 60/40 et 70/30 étaient des sensibilités paramétriques et ne doivent plus servir de base au dimensionnement du partage des efforts.

Pour les comparaisons reposant sur l'excentricité de la charge et les frottements indépendants des deux filetages, utiliser désormais :

- `docs/mechanical/tr24x5-loadshare-floating-bearing-candidates-v2.md`
- `simulation/experiments/mechanical-design/screen_tr24x5_loadshare_floating_bearing_candidates_v2.py`
- les réactions corrigées de `tr24x5_nu202_loadshare_bevel_loads_v3.json`

Les données catalogue doivent toujours être confirmées et aucun roulement n'est sélectionné par la V2.
