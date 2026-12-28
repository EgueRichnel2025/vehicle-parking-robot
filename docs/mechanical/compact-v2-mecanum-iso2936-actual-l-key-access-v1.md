# Compact V2 — contrôle de l'accès avec une vraie clé mâle coudée ISO 2936 de 4 mm

**Date :** 28 décembre 2026  
**Statut :** `ISO2936_L_KEY_SWEEP_COMPLETE_NO_INTERFERENCE`  
**Décision :** l'enveloppe d'une clé coudée de 4 mm conforme aux dimensions minimales ISO 2936:2014 a été balayée sur les huit vis M6 de la scène V4, pour les six orientations permises par la symétrie hexagonale. Les 48 cas passent le contrôle volumique Exact. La proximité de surface échantillonnée minimale est de 1,942 mm. Il s'agit d'un écran géométrique sur les proxies du véhicule, pas d'une validation d'outil, de montage ou de service.

## 1. Dimensions de la clé retenues

Pour la taille nominale 4 mm, le Tableau 1 d'ISO 2936:2014 donne :

| Paramètre | Nominal | Limite utilisée |
|---|---:|---:|
| Largeur sur plats AF | 4,00 mm | 3,95–4,00 mm |
| Largeur sur angles | 4,53 mm max. | 4,53 mm |
| Grande branche `l1`, série standard | 74 mm | 70 mm minimum (0/−4) |
| Petite branche `l2` | 29 mm | 27 mm minimum (0/−2) |
| Rayon intérieur du coude `r` | — | `r ≥ s`, donc 4 mm minimum |
| Angle entre branches | 90° | +2°/−1° |

La géométrie la plus courte a été retenue pour `l1` et `l2`, avec le rayon intérieur minimal. La section hexagonale est remplacée par son cercle circonscrit de rayon `e_max/2 = 2,265 mm`, qui enveloppe les angles de la clé et surestime son encombrement radial.

## 2. Construction de l'enveloppe L

Chaque outil temporaire est construit dans le repère local du coin, coaxial à l'axe de la vis M6 :

- extrémité courte introduite de 2,26 mm dans l'empreinte, profondeur maximale ISO 7380-1 ;
- branche courte jusqu'au coude, dont la position est déduite de `l2 = 27 mm` ;
- coude à 90° avec rayon intérieur de 4 mm (rayon de centreline `4 + 2,265 = 6,265 mm`) ;
- grande branche jusqu'à la longueur extérieure minimale `l1 = 70 mm` ;
- enveloppe cylindrique circulaire balayée le long de la trajectoire, plus conservative qu'une section hexagonale réelle.

Les six orientations `0°, 60°, 120°, 180°, 240°, 300°` correspondent aux six orientations de la clé compatibles avec la symétrie de l'empreinte hexagonale. Un outil est calculé pour chacune des huit vis, soit **48 cas**.

## 3. Obstacles et méthode

Chaque orientation est contrôlée contre 147 maillages par coin, comprenant :

- 16 maillages de châssis proxy ;
- 13 enveloppes de dégagement sous caisse (y compris masquées) ;
- 16 enveloppes réducteur/contrôleur ;
- les pièces maillées locales du coin, hors vis testée et composants sources remplacés.

Les recouvrements de boîtes englobantes détectent les paires candidates ; chaque paire est ensuite contrôlée avec un booléen Blender `INTERSECT / Exact`. Pour les objets dont les boîtes sont à moins de 3 mm, une proximité supplémentaire est évaluée dans les deux sens : sommets de la clé vers triangles obstacles, puis sommets obstacles vers triangles de la clé avec BVH. Cette distance est échantillonnée, pas un minimum analytique continu.

## 4. Résultats

| Indicateur | Résultat |
|---|---:|
| Coins / vis | 8 / 8 |
| Orientations par vis | 6 |
| Cas évalués | 48 |
| Obstacles par cas | 147 |
| Recouvrements AABB candidats | 78 |
| Booléens Exact exécutés | 78 |
| Intersections positives > 10⁻⁶ mm³ | 0 |
| Maillages d'outil fermés/manifold | 48 / 48 |
| Distance sommet-surface échantillonnée minimale | **1,942 mm** |

Les 78 recouvrements AABB se produisent sur les six orientations du coin `Front | 13` et concernent des enveloppes de sous-caisse. Les 78 booléens Exact donnent un volume d'intersection nul. Le minimum BVH de 1,942 mm est mesuré entre l'enveloppe de la clé et `KEEP_OUT_front_under_cover_left` pour les orientations 60°, 120°, 240° et 300° du même coin. Les orientations 0° et 180° donnent 6,235 mm dans cet écran.

## 5. Correction de l'écran axial simplifié précédent

L'écran précédent comparait une longueur droite de 25 mm à la longueur externe disponible sur la petite branche ISO 2936 minimale, soit `27 − 2,26 − 0,10 = 24,64 mm`. L'écart de 0,36 mm avait été interprété à tort comme une incompatibilité. Le corridor de 25 mm représente un volume libre ; il n'exige pas que la clé le remplisse sur toute sa longueur.

Surtout, `l2` est la dimension totale de la petite branche coudée, incluant la zone du coude représentée dans la Figure 1. Le contrôle pertinent est donc l'enveloppe L complète, avec sa branche longue transversale. Le présent balayage évalue cette forme et ne trouve pas d'interférence volumique nominale. Le précédent corridor cylindrique reste un écran séparé, pas un motif de rejet de la clé L.

## 6. Limites et décision

- Le profil réel est une enveloppe circulaire autour de la section hexagonale ; les chanfreins, tolérances du fournisseur, torsion du barreau et déformation élastique ne sont pas modélisés.
- Le coude est un arc constant à 90°, avec rayon intérieur minimal ; le rayon exact et la forme d'un outil acheté peuvent différer.
- Seules les six orientations symétriques et la pose nominale sont étudiées ; les tolérances de position, l'angle d'entrée réel, les déformations et le débattement des roues/suspensions ne sont pas vérifiés.
- L'enveloppe de clé ne contient ni poignée, ni main, ni espace de rotation/swing, ni environnement de maintenance réel. Le couple transmissible par la clé n'est pas vérifié.
- Les composants du véhicule et keep-outs restent des proxies ; une proximité de surface échantillonnée n'est pas une preuve continue.

**Décision :** la géométrie simplifiée d'une clé L ISO 2936 de 4 mm passe l'écran nominal de non-interférence, avec 1,942 mm de proximité de surface échantillonnée minimale. `tool_access_accepted=false` est conservé : le véritable outil, la manipulation, l'espace de rotation, les tolérances et la maintenance véhicule ne sont pas validés. Aucune vis, précharge, capacité structurelle, fabrication ou opération chargée n'est approuvée. `ROB-02` reste `BLOCKED`.

## 7. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_actual_L_key_access_v1.py
python3 -m pytest -q tests/test_mecanum_iso2936_actual_L_key_access_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_actual_L_key_access_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso2936_actual_L_key_access_v1.json`
- Cas AABB/Exact : `simulation/results/compact_v2_mecanum_iso2936_actual_L_key_access_v1.csv`
- Test : `tests/test_mecanum_iso2936_actual_L_key_access_v1.py`

## 8. Référence normative

ISO 2936:2014, *Assembly tools for screws and nuts — Hexagon socket screw keys*, Figure 1 et Tableau 1 : dimensions AF/e/l1/l2, rayons de coude et angle. Aperçu consulté : https://cdn.standards.iteh.ai/samples/60231/56e194b3f7c64d1d87944eb1ed6e2e49/ISO-2936-2014.pdf


## Tolérance angulaire du coude

Le contrôle nominal 90° a été étendu aux limites 89° et 92° selon ISO 2936:2014 Figure 1. Le rapport détaillé du balayage 144 cas est `docs/mechanical/compact-v2-mecanum-iso2936-l-key-bend-angle-tolerance-v1.md` ; les 48 cas à 90° reproduisent l'écran nominal antérieur.
