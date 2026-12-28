# Compact V2 — sensibilité de l'accès à la clé L ISO 2936 à la tolérance angulaire du coude

**Date :** 28 décembre 2026  
**Statut :** `ISO2936_L_KEY_ANGLE_TOLERANCE_SWEEP_COMPLETE_NO_INTERFERENCE`  
**Décision :** l'enveloppe de clé L de 4 mm déjà évaluée à 90° a été rejouée aux deux limites d'angle de coude indiquées par ISO 2936:2014, soit 89° et 92°. Les 144 configurations (8 vis × 6 orientations × 3 angles) ne présentent aucune intersection volumique positive. La proximité de surface échantillonnée minimale descend à 1,752 mm à 92°. Cet écran ne valide ni la clé commerciale ni son usage opérateur.

## 1. Base normative et cas évalués

ISO 2936:2014 Figure 1 indique un angle nominal de 90° avec tolérance `+2°/−1°`. Le balayage utilise donc :

| Cas | Angle de coude | Déviation au nominal |
|---|---:|---:|
| Limite basse | 89° | −1° |
| Nominal | 90° | 0° |
| Limite haute | 92° | +2° |

Chaque clé conserve la taille AF4, l'enveloppe radiale maximale `e = 4,53 mm`, la petite branche minimale `l2 = 27 mm`, la grande branche standard minimale `l1 = 70 mm` et le rayon intérieur minimal `r = 4 mm`. L'orientation de la clé dans l'empreinte M6 est balayée de 60° en 60°, soit six orientations.

## 2. Construction des variantes angulaires

Le maillage circulaire enveloppe la section hexagonale de rayon `e_max/2 = 2,265 mm`. Pour chaque angle, l'arc de coude est reconstruit et le vecteur tangent de la branche longue est tourné du même angle. Le point de sortie axial de la petite branche reste calé sur la projection `l2` minimale, et la longueur droite de centreline de la branche longue est conservée au niveau géométrique de référence.

Cette construction permet d'isoler l'influence angulaire dans une enveloppe de maintenance. Elle ne remplace pas le dessin d'un fabricant : la géométrie est un tube circulaire balayé, non une barre hexagonale tordue avec ses vrais rayons, chanfreins et tolérances dimensionnelles combinées.

## 3. Obstacles et méthode

Chaque configuration est testée contre 147 maillages proxies par coin : 16 maillages du châssis, 13 keep-outs sous caisse (y compris masqués), 16 enveloppes réducteur/contrôleur et les pièces locales du coin.

Les recouvrements AABB sont affinés par booléen Blender `INTERSECT / Exact`. Les obstacles situés à moins de 3 mm selon les boîtes sont également contrôlés par proximité BVH échantillonnée dans les deux sens (sommets outil vers triangles obstacle, puis sommets obstacle vers triangles outil). La distance BVH n'est pas un minimum analytique continu.

## 4. Résultats globaux

| Angle de coude | Configurations | Recouvrements AABB candidats | Booléens Exact | Volumes positifs > 10⁻⁶ mm³ | Distance BVH minimale |
|---:|---:|---:|---:|---:|---:|
| 89° | 48 | 78 | 78 | 0 | 2,037 mm |
| 90° | 48 | 78 | 78 | 0 | 1,942 mm |
| 92° | 48 | 78 | 78 | 0 | 1,752 mm |
| **Total** | **144** | **234** | **234** | **0** | **1,752 mm** |

Les 144 maillages outil sont fermés/manifold. Les 234 recouvrements de boîtes sont tous résolus par Exact sans volume positif. Les proximités les plus serrées concernent le coin `Front | 13`, près de `KEEP_OUT_front_under_cover_left`, pour l'orientation 60° (ainsi que l'orientation équivalente 120°/240°/300° selon la symétrie). La limite 92° est la plus proche du keep-out dans le balayage.

## 5. Contrôle de répétabilité avec le cas nominal précédent

Les 48 cas à 90° sont comparés au rapport de l'écran nominal `compact_v2_mecanum_iso2936_actual_L_key_access_v1.json`. Pour chacun des huit coins et six orientations, les nombres de recouvrements AABB, les booléens Exact, les classifications d'interférence et les distances BVH enregistrées concordent à `1e-6 mm`.

Cette comparaison protège le nominal contre une régression introduite par le nouveau paramétrage angulaire. Elle ne transforme pas l'écran en validation physique.

## 6. Limites et décision

- La section reste une enveloppe circulaire conservative, pas le profil hexagonal ou le modèle fabricant exact.
- L1 et L2 sont maintenus avec une construction de centreline paramétrique ; les interactions exactes entre tolérances dimensionnelles et angulaires du produit ne sont pas calculées.
- Six orientations dans l'empreinte sont testées, mais aucun désalignement de l'empreinte, défaut d'entrée, rotation de la vis, flexion de la clé ou mouvement du véhicule n'est simulé.
- Les boîtiers véhicule, châssis et keep-outs restent des proxies ; la distance de surface BVH est échantillonnée.
- La poignée, la main, le swing, l'espace de rotation de serrage, la capacité torsionnelle de la clé et les conditions de maintenance réelles sont absents.

**Décision :** l'enveloppe nominale de clé L reste sans interférence volumique dans les proxies pour 89°, 90° et 92°, avec une proximité échantillonnée minimale de 1,752 mm. `tool_access_accepted=false` est conservé ; aucune sélection d'outil, de vis, de précharge, de capacité structurelle, de fabrication ou d'opération chargée. `ROB-02` reste `BLOCKED`.

## 7. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.py
python3 -m pytest -q tests/test_mecanum_iso2936_L_key_bend_angle_tolerance_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.json`
- Cas AABB/Exact : `simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.csv`
- Tests : `tests/test_mecanum_iso2936_L_key_bend_angle_tolerance_v1.py`
- Référence nominale : `docs/mechanical/compact-v2-mecanum-iso2936-actual-l-key-access-v1.md`

## 8. Référence normative

ISO 2936:2014, Figure 1 — clé coudée hexagonale, angle `90° +2°/−1°`, et Tableau 1 pour les dimensions de la taille AF4. Aperçu consulté : https://cdn.standards.iteh.ai/samples/60231/56e194b3f7c64d1d87944eb1ed6e2e49/ISO-2936-2014.pdf


## Raffinement de la section transversale polygonale

Le contrôle à tube circulaire a été repris avec une section polygonale à 12 sommets construite sur AFmax 4,00 mm et sur-coins max 4,53 mm. Les résultats et la comparaison des minima par angle sont consignés dans `docs/mechanical/compact-v2-mecanum-iso2936-l-key-polygon-section-tolerance-v1.md`. Les minima BVH restent proches du tube circulaire (écart <0,002 mm par angle), sans intersection positive dans les 144 cas.
