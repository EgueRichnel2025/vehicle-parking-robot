# Compact V2 — comparaison cinématique des supports de galets Mecanum

**Date :** 30 décembre 2026  
**Statut :** `KINEMATICS_ALTERNATIVES_SCREENED_NOT_SELECTED`  
**Décision :** trois topologies de rotation sont comparées sur la scène V3 : axe fixe avec bagues bronze internes, axe fixe avec coupelles HK0810 internes, et axe-galet tournant ensemble dans des bagues bronze externes. La géométrie actuelle aligne correctement les axes, mais ne définit aucun joint mécanique. Aucune topologie n'est sélectionnée.

## 1. Pourquoi cette étude

Les audits précédents ont comparé des roulements et bagues dans les enveloppes actuelles, mais la question préalable restait ouverte : **quelle pièce tourne par rapport à quelle autre ?**

Deux cinématiques générales sont possibles :

- **Axe fixe :** le pin est immobilisé dans le porte-roue ; le galet tourne autour du pin sur deux paliers installés dans ses extrémités.
- **Axe tournant :** le pin est verrouillé en rotation avec le galet ; leur ensemble tourne dans deux paliers immobiles dans le porte-roue.

Ces deux topologies donnent un seul degré de liberté de rotation par galet, mais les interfaces de palier, le chemin d'efforts, la retenue et les exigences de surface sont différents.

## 2. Contrôle géométrique de la scène V3

Scène inspectée en lecture seule :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`

Le script de contrôle calcule les axes principaux des maillages dans le repère de chaque racine de roue. Il rapproche chaque galet de son pin et des deux enveloppes de cartouche correspondantes.

| Contrôle | Résultat |
|---|---:|
| Galets / pins / enveloppes de supports | 72 / 72 / 144 |
| Produit scalaire absolu minimal axe galet–pin | 0,9999999999996 |
| Décalage maximal de l'axe pin–galet | 0,0000031 mm |
| Produit scalaire absolu minimal axe galet–support | 0,9999999999996 |
| Décalage coaxial maximal des supports | 0,0000080 mm |
| Écart maximal des stations de support aux métadonnées | 0,0000014 mm |
| Contraintes mécaniques Blender détectées sur galets/pins/supports | 0 |
| Retenues axiales de pins déclarées | 0 |

La scène fournit donc des **axes géométriquement cohérents**, pas une liaison mécanique. Les objets sont parentés à une racine de roue pour les transformations ; aucun joint fixe ou pivot n'est défini. Les maillages sont toujours marqués comme proxies d'étude, non physiques et non libérés. Le SHA-256 de la scène est identique avant et après l'audit : `d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2`.

## 3. Base de charge commune

Les rapports source utilisent la même scène et les mêmes réactions provisoires :

- Avant : **1 865,96 N par roue**.
- Arrière : **1 243,97 N par roue**.
- Contact phase-résolu : 324 cas, dont 320 avec un galet actif et 4 transferts symétriques à deux galets.
- Cas nominal de comparaison : un galet actif, deux supports symétriques, soit **932,98 N par support avant** à 1×.

Les facteurs 1×, 1,5× et 2× sont des sensibilités, non un spectre de mission. Les charges ne sont pas mesurées et le contact MuJoCo est un modèle rigide statique. Aucune réaction axiale réelle ni vitesse de galet validée n'est disponible.

## 4. Topologie A — axe fixe et deux bagues bronze C93200 internes

Deux bagues Bunting CBM008012008 (C93200 / SAE 660, 8 × 12 × 8 mm nominal) seraient logées dans des sièges cylindriques aux deux extrémités du galet. Les bagues tournent avec le galet ; leur alésage glisse sur le pin fixe.

**Cinématique :**
- Pin → porte-roue : fixe.
- Galet → pin : pivot.
- Pas de couplage torsionnel pin–galet requis.
- Le pin fixe doit néanmoins être retenu axialement dans les deux flasques.

**Enveloppe interne estimée :**
- Longueur de galet : 25,993 mm.
- Deux bagues : 8,000 mm chacune nominalement ; 8,120 mm au maximum catalogue.
- Longueur centrale restante entre les deux bagues : **9,993 mm nominale**, **9,753 mm** à la longueur maximale des bagues.
- Rayon extérieur du profil de galet à l'extrémité : 8,034 mm.
- Paroi radiale théorique autour de l'OD maximal de la bague (12,076 mm) : **1,996 mm**.

La paroi de 1,996 mm est une soustraction d'enveloppes, pas une vérification de contrainte ou de rigidité. Le galet actuel ne contient aucun alésage cylindrique de précision Ø12 ni épaulement d'appui : il faudrait ajouter deux sièges internes réels et vérifier leur circularité, leur longueur, leur retenue et leur résistance.

**Pression catalogue C93200, cas avant par support :**

| Sensibilité de charge | Pression conservative | Maximum catalogue P = 27,58 MPa |
|---:|---:|---|
| 1× | 14,85 MPa | Sous le maximum |
| 1,5× | 22,27 MPa | Sous le maximum |
| 2× | 29,69 MPa | Dépasse |

La limite PV donne une vitesse de surface maximale conditionnelle d'environ 34,83 ft/min à 1× et 23,22 ft/min à 1,5× (environ 428 et 285 tr/min au diamètre de pin actuel). Ce ne sont pas des consignes : la vitesse relative réelle, la lubrification, la température et le cycle ne sont pas connus. Le standard catalogue est sans rainure ; aucune lubrification n'est retenue.

### Écran de flexion du pin pour le chemin interne

Un calcul de poutre séparé considère le pin supporté aux stations externes actuelles ±14,247 mm et les deux réactions de palier appliquées uniformément sur la largeur des bagues, près des extrémités du galet. Pour la largeur maximale 8,12 mm, la contrainte de flexion idéale est d'environ **102,8 / 154,2 / 205,6 MPa** à 1× / 1,5× / 2×.

Ce modèle de deux bandes chargées n'est pas directement interchangeable avec l'ancien écran de charge uniforme sur toute la longueur du galet (150 / 225 / 300 MPa). Les deux représentent des formes de charge distinctes ; aucune n'est une FEA ou un admissible matière.

## 5. Topologie B — axe fixe et deux coupelles INA HK0810 internes

Cette variante conserve le pin fixe et le pivot du galet, mais remplace les bagues lisses par deux coupelles à aiguilles HK0810 installées dans les extrémités du galet.

**Enveloppe interne estimée :**
- Deux coupelles de 10 mm : 20 mm axialement.
- Longueur centrale restante : **5,993 mm**.
- Paroi radiale géométrique à l'OD nominal 12 mm : **2,034 mm**.
- Station de centre des coupelles depuis le milieu du galet : ±7,997 mm.

Le HK0810 a un alésage sous rouleaux Fw 8 mm, un OD de 12 mm et une largeur de 10 mm. Sa capacité statique de base est C0r = 3 950 N, mais Schaeffler demande un facteur statique S0 = C0/P0 ≥ 3 pour les coupelles à aiguilles HK.

| Sensibilité | Réaction par coupelle | S0 = C0/P0 | Filtre S0 ≥ 3 |
|---:|---:|---:|---|
| 1× | 932,98 N | 4,234 | Passe |
| 1,5× | 1 399,47 N | 2,822 | Échoue |
| 2× | 1 865,96 N | 2,117 | Échoue |

Le fabricant répertorie aussi Pu = 510 N comme limite de fatigue ; cette valeur doit être incluse dans un calcul de durée de vie avec le spectre, la vitesse et les cycles réels. Le produit est fourni sans lubrifiant ni étanchéité. Il s'agit d'un roulement radial uniquement ; la poussée axiale exige une solution distincte.

Le montage direct impose une piste d'arbre durcie et rectifiée. Le pin actuel Ø7,8885 mm est inférieur de 0,1115 mm au Fw de 8 mm et n'est pas une piste de 8 mm qualifiée : matière, h6, circularité IT3, parallélisme IT3, Ra 0,2 μm et dureté nominale ≥670 HV ne sont pas spécifiés. La bague intérieure optionnelle listée dans la fiche (alésage 5 mm) ne correspond pas au pin actuel.

### Écran de flexion du pin pour deux bandes HK0810

Avec la même hypothèse de réactions uniformément réparties sur les bandes internes de 10 mm, la contrainte idéale vaut environ **121,0 / 181,5 / 242,0 MPa** à 1× / 1,5× / 2×. C'est un écran de poutre distinct, sans admissible matière ni validation de l'arbre.

## 6. Topologie C — pin et galet tournent ensemble dans deux bagues externes

Le galet et le pin seraient solidaires en torsion et tourneraient comme un seul ensemble. Deux bagues C93200 resteraient fixes dans le porte-roue, aux deux supports externes.

**Cinématique :**
- Pin → galet : fixe, couplage torsionnel positif obligatoire.
- Ensemble pin–galet → porte-roue : pivot dans les bagues externes.
- La retenue axiale de l'ensemble tournant doit être définie.

**Conséquence d'une bague externe de 8,12 mm :**
- Espace disponible le long de l'axe : 8,491 mm.
- Marge restante à longueur maximale : **0,371 mm**.
- Station de support : ±17,307 mm.
- Portée entre appuis : **34,613 mm**, soit +6,12 mm.
- Longueur de pin pour conserver 1 mm de dépassement par extrémité : **36,613 mm**, soit +6,12 mm.

Le logement extérieur reste difficile : le rapport catalogue précédent donne environ 0,235 mm de garde à l'enveloppe du galet avec une paroi de bossage de 0,5 mm ; une paroi de 1 mm empiète d'environ 0,265 mm sur cette enveloppe. Le support intégré actuel n'est pas un alésage cylindrique de précision pour un OD12,076.

Avec la portée accrue, la flexion du pin passe, dans l'écran de poutre uniformément répartie, à environ **209,2 MPa** à 1× (borne de charge ponctuelle centrale : **335,0 MPa**). À 2×, les deux sensibilités deviennent environ 418,5 et 670,1 MPa. Ce calcul ne couvre pas le couplage pin–galet, les concentrations locales ni la résistance des bossages.

## 7. Comparaison synthétique

| Critère | A — C93200 interne | B — HK0810 interne | C — C93200 externe, pin tournant |
|---|---|---|---|
| Pin par rapport au porte-roue | Fixe | Fixe | Tournant |
| Galet par rapport au pin | Pivot | Pivot | Solidaire |
| Interface de rotation | Bagues dans le galet | Coupelles dans le galet | Bagues fixes dans le carrier |
| Couplage torsionnel pin–galet | Non | Non | Obligatoire |
| Longueur centrale restante dans le galet | 9,75 mm min. | 5,99 mm | Pas de sièges internes |
| Paroi radiale théorique au siège interne | 1,996 mm | 2,034 mm | Non applicable |
| Portée externe du pin | 28,493 mm | 28,493 mm | 34,613 mm |
| P max / S0 | P dépasse à 2× | S0 passe seulement à 1× | P dépasse à 2× |
| Verrou principal | Sièges internes + ajustement | Piste durcie/rectifiée + S0 | Couplage positif + seat externe/portée accrue |

## 8. Orientation de la prochaine étude

Pour une prochaine **étude géométrique seulement**, la topologie A (pin fixe, bagues bronze internes) est la première piste à dessiner : elle évite le couplage torsionnel pin–galet, conserve la portée externe actuelle du pin et laisse davantage de longueur centrale dans le galet que le HK0810. Cela ne sélectionne pas la bague : le scénario 2× dépasse déjà le maximum catalogue P, les charges sont provisoires et les sièges internes ne sont pas conçus.

La topologie B reste une alternative si un vrai chemin de piste d'arbre et un spectre de charge permettent de satisfaire le calcul de durée de vie et le critère S0. La topologie C préserve l'idée de paliers externes, mais augmente la portée/longueur du pin et nécessite une liaison pin–galet positive ainsi qu'un logement rigide dans le porte-roue.

**Aucune topologie n'est sélectionnée.** Toutes exigent une retenue axiale et une reprise de poussée distinctes, des ajustements arbre/logement, des matériaux et finitions spécifiés, une lubrification, un spectre mesuré de charges/vitesses, une analyse de contact/structure et un essai instrumenté.

`ROB-02` et `MOB-01` restent `BLOCKED`. Aucun roulement, bague, axe, couplage, admissible, fabrication ou mouvement chargé n'est approuvé.

## 9. Artefacts et reproduction

- Audit Blender en lecture seule : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_roller_support_kinematics_v1.py`
- Résultat JSON : `simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json`
- Contrôle individuel des 72 assemblages de galet : `simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.csv`
- Tests : `tests/test_mecanum_roller_support_kinematics_v1.py`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_roller_support_kinematics_v1.py
python3 -m pytest -q tests/test_mecanum_roller_support_kinematics_v1.py
```

Sources catalogue :
- Bunting CBM008012008 : https://www.applied.com/c-brands/c-bunting-bearings-llc/cbm008012008/Cast-Bronze-C93200-SAE-660-Sleeve-Plain-Metric-Bearing/p/101511149
- Catalogue dimensionnel Bunting : https://buntingbearings.com/wp-content/uploads/Product-Catalog-9-24-20.pdf#page=28
- Limites P/V/PV Bunting : https://buntingbearings.com/pv-data-chart/
- INA HK0810 (Schaeffler) : https://medias-at.schaeffler.com/en/p/pdf/381626?timezone=America%2FLos_Angeles&unit=Metric
- Règles de conception Schaeffler : https://medias.schaeffler.com.au/en/knowledge-center/rolling-bearings/drawn-cup-needle-roller-bearings
