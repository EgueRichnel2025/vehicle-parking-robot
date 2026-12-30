# Compact V2 — écran catalogue d'une bague bronze C93200 pour support inboard Mecanum

**Date :** 30 décembre 2026  
**Statut :** `CONDITIONAL_PLAIN_BUSHING_CATALOG_SCREEN_NOT_DESIGN_APPROVAL`  
**Décision :** la Bunting CBM008012008 est une piste catalogue dimensionnelle à étudier, pas une sélection. Le calcul de pression passe les limites catalogue publiées à 1× et 1,5× sur la charge avant provisoire, mais échoue à 2×. Surtout, la cinématique relative galet/axe/support n'est pas définie dans l'assemblage : les vitesses et le mode de fonctionnement de la bague ne peuvent donc pas encore être validés.

## 1. Objet examiné

La pièce Bunting **CBM008012008** est une bague cylindrique lisse non épaulée, en bronze coulé C93200 (SAE 660), de dimensions nominales **8 × 12 × 8 mm** (alésage × diamètre extérieur × longueur). La fiche de distribution donne notamment une longueur de 8,000 ±0,12 mm, un diamètre extérieur de 12,050 à 12,076 mm et un alésage maximal de 8,025 mm. Le catalogue Bunting donne les limites dimensionnelles d'alésage 7,975–8,025 mm. La version standard répertoriée n'a pas de rainure de lubrification.

Sources :
- Fiche produit distributeur : https://www.applied.com/c-brands/c-bunting-bearings-llc/cbm008012008/Cast-Bronze-C93200-SAE-660-Sleeve-Plain-Metric-Bearing/p/101511149
- Catalogue dimensionnel Bunting, page 28 : https://buntingbearings.com/wp-content/uploads/Product-Catalog-9-24-20.pdf#page=28
- Tableau P/V/PV Bunting : https://buntingbearings.com/pv-data-chart/

Bunting publie pour les bagues lisses métriques C93200 des maxima catalogue de **4 000 psi** en pression, **750 ft/min** en vitesse de surface et **75 000 psi·ft/min** en produit PV. Le fabricant demande de comparer séparément P, V et PV ; PV seul ne confirme pas l'aptitude. Ces maxima ne constituent pas des admissibles de calcul pour ce robot.

## 2. Base de charge et traçabilité

L'audit réutilise :
- le dépistage de contact phase-résolu MuJoCo : 324 cas, 320 avec un galet actif et 4 transferts symétriques à deux galets ;
- le rapport de chemin d'efforts de la scène V3 ;
- l'écran catalogue de roulements de la PR #27.

Les rapports partagent le même SHA-256 de scène : `d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2`. Les charges avant/arrière sont également réconciliées entre les rapports. La scène source n'est pas modifiée.

La réaction avant provisoire est **1 865,96 N par roue** et la réaction arrière **1 243,97 N**. Ce sont des valeurs de modèle véhicule synthétique, pas des mesures sur le véhicule. Dans le cas à un seul galet actif et avec deux bagues symétriques, le modèle attribue **932,98 N par bague avant** et **621,99 N par bague arrière** à 1×.

## 3. Calcul pression / vitesse

Pour une bague lisse, Bunting définit l'aire projetée comme (L × ID), la pression comme (P = F/(L × ID)), la vitesse comme (V = 0,262 × RPM × D) (D en pouces, V en ft/min) et (PV = P × V).

L'écran utilise la surface nominale 8 × 8 mm pour un calcul nominal et une borne conservative basée sur l'alésage minimal 7,975 mm et la longueur minimale 7,88 mm. La seconde est utilisée pour comparer P au maximum catalogue. Les résultats avant sont :

| Multiplicateur de charge | Charge par bague | Pression nominale | Pression avec dimensions minimales | Limite P catalogue |
|---:|---:|---:|---:|---|
| 1,0× | 932,98 N | 14,58 MPa | **14,85 MPa** | Passe le maximum catalogue |
| 1,5× | 1 399,47 N | 21,87 MPa | **22,27 MPa** | Passe le maximum catalogue |
| 2,0× | 1 865,96 N | 29,16 MPa | **29,69 MPa** | **Dépasse** le maximum catalogue (27,58 MPa) |

La limite PV impose ensuite une vitesse maximale conditionnelle d'environ **34,83 ft/min (428 tr/min)** à 1× et **23,22 ft/min (285 tr/min)** à 1,5×, en prenant le diamètre de l'axe actuel pour calculer la vitesse de surface. Ces vitesses ne sont pas des consignes de fonctionnement : elles ne valent que sous l'hypothèse d'un axe tournant dans une bague fixe, avec la charge projetée uniforme et sans désalignement. À 2×, la pression a déjà dépassé le Pmax catalogue, même à vitesse nulle.

Le scénario arrière passe Pmax à ces trois facteurs dans ce filtre élémentaire, mais cela ne résout ni la durée de vie ni les cas d'impact, le désalignement, les charges axiales ou le cycle réel.

## 4. Compatibilité dimensionnelle

- Espace disponible nominal par côté : **8,491 mm**.
- Longueur de bague : 8,000 mm nominale, 8,120 mm au maximum dimensionnel.
- Marge axiale restante : **0,491 mm** nominale, seulement **0,371 mm** avec la longueur maximale.
- Axe actuel : Ø7,88853 mm ; alésage catalogue : 7,975–8,025 mm. La soustraction donne **0,0865–0,1365 mm de jeu diamétral**, mais aucun ajustement arbre/bague n'est choisi ni qualifié.
- OD catalogue de la bague : 12,050–12,076 mm. Il faut un vrai logement cylindrique et son ajustement ; le support intégré PR #26 n'est pas un alésage de logement de précision.

Écran radial simplifié du bossage, depuis la station de support de l'étude HK0810 de la PR #27 :
- un bossage extérieur Ø13,076 mm laisserait 0,5 mm de paroi nominale autour de l'OD maximal de la bague et environ 0,235 mm de garde radiale par rapport à l'enveloppe mesurée du galet ;
- un bossage Ø14,076 mm laisserait 1,0 mm de paroi mais empiéterait d'environ 0,265 mm sur cette enveloppe.

Il s'agit d'une estimation d'enveloppe radiale, pas d'une CAO du logement, d'un booléen 3D ni d'une tolérance de fabrication. La faible paroi du premier cas et l'interférence du second montrent que le logement doit être conçu avec le flasque et le galet, pas ajouté comme une simple poche sans validation.

## 5. Le verrou préalable est cinématique

La scène V3 ne définit que des parentés de transformation entre les objets et leur racine de roue ; ces parentés ne sont pas des liaisons mécaniques. Les rapports identifient aussi l'absence de retenue axiale du pin. Aucun degré de liberté de rotation relative, couplage pin-galet ou solution de retenue n'est approuvé.

Deux topologies sont radicalement différentes :
1. le galet tourne autour d'un axe fixe : le palier doit être placé et dimensionné à l'interface galet–axe ;
2. le galet et son axe tournent ensemble dans un support fixe : une bague inboard peut constituer le palier, mais l'axe doit être solidaire du galet et la bague retenue dans son logement.

Le calcul de vitesse fourni ici suppose uniquement le deuxième cas, à titre conditionnel. Le projet ne permet pas encore de choisir entre ces architectures. Les composantes de réaction radiale et axiale doivent également être résolues suivant le véritable axe du galet avant de qualifier une bague radiale.

## 6. Limites et décision

La bague C93200 est une piste intéressante pour une étude de montage, car son diamètre extérieur et sa longueur sont proches de l'enveloppe supposée. Elle n'est **pas** une solution validée. Il manque notamment :
- topologie de rotation galet/axe/support et vitesse réelle ;
- réaction physique mesurée, spectre dynamique et résultantes radiales/axiales ;
- ajustement et finition de l'axe, tolérance du logement et paroi structurale ;
- retenue axiale et reprise de poussée (la pièce standard est non épaulée) ;
- stratégie de lubrification, pollution, température, oscillation et durée de vie ;
- analyse de contact/structure, FEA convergée et essai instrumenté.

Bunting propose des variantes rainurées huile/graisse et des variantes graphitées ; le modèle standard listé est sans rainure. Aucune stratégie de lubrification n'est retenue ici.

**Aucune bague, aucun axe, logement, matériau ou architecture de support n'est sélectionné.** Aucun achat, modification de CAO, FEA de qualification, fabrication ou mouvement chargé n'est autorisé. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 7. Reproduction

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_c93200_plain_bushing_candidate_v1.py
python3 -m pytest -q tests/test_mecanum_c93200_plain_bushing_candidate_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_c93200_plain_bushing_candidate_v1.py`
- Résultat JSON : `simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.json`
- Sensibilités CSV : `simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.csv`
- Tests : `tests/test_mecanum_c93200_plain_bushing_candidate_v1.py`
